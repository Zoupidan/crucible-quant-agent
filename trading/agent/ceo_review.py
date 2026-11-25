"""CEO 每日系统评估（2026-09-18 用户裁定新增）。

每日早 8 点日报触发点串联运行：
  1. 收集近 24h 体检材料（回报分布、产出漏斗、Worker 失败遥测、成本、审计拒绝、经验教训）；
  2. CEO（supervisor 档，深度推理）审查材料，定位 bug / 异常，产出结构化修复指令；
  3. 仅 P0/P1 且指令具体的条目写入 `evolution/audit_hotfixes.json`（status=pending）
     —— 即"授权修复并下发指令"：self_improve 执行层消费队列，经护栏
     （禁区哈希 / 快照 / py_compile / 回滚）完成修复并自动 git commit。

边界（刻意收窄）：
- 本模块只"评估 + 下单"，绝不直接改代码；一切修复走 self_improve 既有护栏。
- 每日一次（挂日报触发点天然限频）；单次最多下发 3 条；与 pending 队列按任务文本查重。
- 评估留痕落 `evolution/ceo_review_latest.json`（审计可溯）。
"""
import datetime
import json
import logging
import os
from pathlib import Path
import time

import llm
from config import D_EVOLUTION, FORBIDDEN_FILES
from state import load, read_json, write_json_atomic

log = logging.getLogger("ceo_review")

_IMPORT_D_EVOLUTION = D_EVOLUTION
HOTFIX_FILE = os.path.join(str(D_EVOLUTION), "audit_hotfixes.json")
REVIEW_FILE = os.path.join(str(D_EVOLUTION), "ceo_review_latest.json")
ORDERS_FILE = os.path.join(str(D_EVOLUTION), "ceo_orders.json")
MAX_ORDERS_PER_REVIEW = 3
MAX_REVIEWS_PER_DAY = 2
EMERGENCY_COOLDOWN_S = 6 * 3600
STALE_QUARANTINE_ORDER_S = 6 * 3600
CORE_ACTIVE_TEMPLATES = frozenset({"factor_combo", "factor_rank", "factor_consensus"})
_QUARANTINE_INTENT_KEYWORDS = (
    "quarantine_template", "quarantine", "隔离", "禁用", "冻结", "暂停", "ban", "disable", "pause"
)
_FORBIDDEN_BRIEF = ", ".join(FORBIDDEN_FILES[:8])


def _parse_order_ts(order):
    """解析 ceo_orders.json 条目时间戳（秒）。仅含日期时按当日 00:00；无法解析返回 (None, False)。"""
    if not isinstance(order, dict):
        return None, False
    for key in ("created_at_ts", "ts", "timestamp"):
        v = order.get(key)
        if v is not None and not isinstance(v, bool):
            try:
                return float(v), False
            except (TypeError, ValueError):
                pass
    for key in ("created_at", "at"):
        raw = str(order.get(key) or "").strip()
        if not raw:
            continue
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.datetime.strptime(raw[:19], fmt).timestamp(), False
            except ValueError:
                pass
        try:
            d = datetime.date.fromisoformat(raw[:10])
            return datetime.datetime.combine(d, datetime.time.min).timestamp(), True
        except ValueError:
            pass
    return None, False


def _extract_quarantined_templates(order):
    """识别模板隔离类指令及其覆盖的核心活跃模板集合。返回 (is_quarantine_order, set_of_templates)。"""
    if not isinstance(order, dict):
        return False, set()
    task_str = str(order.get("task") or "")
    task_low = task_str.lower()
    params = order.get("params") if isinstance(order.get("params"), dict) else {}
    action = str(params.get("action") or params.get("kind") or order.get("kind") or "").strip().lower()
    explicit_qt = (
        action == "quarantine_template"
        or "quarantine_template" in task_low
        or str(order.get("type") or "").strip().lower() == "quarantine_template"
    )
    has_intent = explicit_qt or any(kw in task_low for kw in _QUARANTINE_INTENT_KEYWORDS)
    if not has_intent:
        return False, set()

    targets = set()
    for tpl in CORE_ACTIVE_TEMPLATES:
        if tpl in task_low:
            targets.add(tpl)
    for k in ("template", "templates", "target", "targets"):
        val = params.get(k)
        if isinstance(val, str):
            vl = val.strip().lower()
            if vl in ("all", "*", "all_templates"):
                targets.update(CORE_ACTIVE_TEMPLATES)
            else:
                for tpl in CORE_ACTIVE_TEMPLATES:
                    if tpl in vl:
                        targets.add(tpl)
        elif isinstance(val, (list, tuple, set)):
            for item in val:
                il = str(item or "").strip().lower()
                if il in ("all", "*", "all_templates"):
                    targets.update(CORE_ACTIVE_TEMPLATES)
                elif il in CORE_ACTIVE_TEMPLATES:
                    targets.add(il)
    if explicit_qt and not targets:
        if any(tok in task_low for tok in ("全部", "所有", "all", "*")):
            targets.update(CORE_ACTIVE_TEMPLATES)
    is_tpl_q = explicit_qt or bool(targets)
    return is_tpl_q, targets


def triage_ceo_orders(orders_file=None, now=None):
    """清理/驳回自杀式（同时隔离全部核心模板）或 >6h 过期的模板隔离待办单。"""
    path = orders_file or ORDERS_FILE
    orders = read_json(path, [])
    if not isinstance(orders, list):
        return {"rejected": 0, "stale_rejected": 0, "suicidal_rejected": 0, "total": 0}
    now_ts = time.time() if now is None else float(now)
    today_date = datetime.date.fromtimestamp(now_ts).isoformat()
    changed = False
    stale_rejected = 0
    suicidal_rejected = 0
    active_quarantines = []

    def _reject_order(o, reason_text):
        o["status"] = "rejected"
        o["rejected_at"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now_ts))
        o["rejected_by"] = "ceo_review_triage"
        o["reject_reason"] = reason_text

    # 1) 过滤并驳回 >6h 过期的 pending 模板隔离单
    for o in orders:
        if not isinstance(o, dict) or o.get("status") != "pending" or o.get("task") == "board_request":
            continue
        is_qt, tpls = _extract_quarantined_templates(o)
        if not is_qt:
            continue
        ts_val, date_only = _parse_order_ts(o)
        is_stale = False
        if ts_val is not None:
            if date_only:
                order_date = datetime.date.fromtimestamp(ts_val).isoformat()
                is_stale = order_date < today_date
            else:
                is_stale = (now_ts - ts_val) > STALE_QUARANTINE_ORDER_S
        if is_stale:
            _reject_order(o, "自动驳回：模板隔离指令已过期(>6h)，防止死锁或误触发紧急复评")
            stale_rejected += 1
            changed = True
            continue
        active_quarantines.append((o, tpls))

    # 2) 检测并驳回自杀式全核心模板隔离（单条覆盖全部，或其余 pending 隔离单合力覆盖全部）
    survivors = []
    for o, tpls in active_quarantines:
        if tpls >= CORE_ACTIVE_TEMPLATES:
            _reject_order(o, "自动驳回：禁止同时隔离全部核心活跃模板(factor_combo/factor_rank/factor_consensus)")
            suicidal_rejected += 1
            changed = True
        else:
            survivors.append((o, tpls))

    union_tpls = set()
    for _, tpls in survivors:
        union_tpls.update(tpls)
    if survivors and union_tpls >= CORE_ACTIVE_TEMPLATES:
        for o, _ in survivors:
            _reject_order(o, "自动驳回：多条待执行指令合力隔离全部核心活跃模板(自杀式死锁)")
            suicidal_rejected += 1
            changed = True

    if changed:
        write_json_atomic(path, orders)
        log.warning("CEO订单分诊自动驳回 %d 条异常模板隔离单(stale=%d, suicidal=%d) -> %s",
                    stale_rejected + suicidal_rejected, stale_rejected, suicidal_rejected, path)
    return {
        "rejected": stale_rejected + suicidal_rejected,
        "stale_rejected": stale_rejected,
        "suicidal_rejected": suicidal_rejected,
        "total": len(orders),
    }


def _evolution_dir():
    """动态解析 evolution 目录，同时兼容 patch ceo_review.D_EVOLUTION 与 config.D_EVOLUTION。"""
    if D_EVOLUTION != _IMPORT_D_EVOLUTION:
        return Path(D_EVOLUTION)
    import config as _cfg
    return Path(getattr(_cfg, "D_EVOLUTION", D_EVOLUTION))


def load_engineering_briefs(path=None, top=3):
    """只读加载 engineering_briefs.json 最新 top 条简报。

    支持 list 或 {"briefs": [...]} 两种顶层格式；文件不存在静默返回 []，
    JSON 损坏或结构异常显式记录 log.warning 并返回 []。
    """
    target = Path(path) if path is not None else (_evolution_dir() / "engineering_briefs.json")
    try:
        raw_text = target.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except OSError as e:
        log.warning("读取工程简报失败(%s): %s", target, e)
        return []

    try:
        parsed = json.loads(raw_text)
    except (ValueError, TypeError) as e:
        log.warning("工程简报 JSON 解析失败(%s): %s", target, e)
        return []

    if isinstance(parsed, list):
        items = parsed
    elif isinstance(parsed, dict) and isinstance(parsed.get("briefs"), list):
        items = parsed["briefs"]
    else:
        log.warning("工程简报格式异常(%s): 期望 list 或 {'briefs': [...]}", target)
        return []

    valid = [x for x in items if isinstance(x, dict)]
    if top is not None and int(top) > 0:
        valid = valid[-int(top):]

    out = []
    for row in valid:
        raw_notes = row.get("ceo_action_notes")
        if isinstance(raw_notes, list):
            notes = [str(n).strip()[:160] for n in raw_notes if str(n or "").strip()][:5]
        elif isinstance(raw_notes, str) and raw_notes.strip():
            notes = [raw_notes.strip()[:160]]
        else:
            notes = []
        out.append({
            "id": str(row.get("id") or "").strip(),
            "at": str(row.get("at") or "").strip(),
            "title": str(row.get("title") or "").strip(),
            "summary": str(row.get("summary") or "").strip()[:300],
            "ceo_action_notes": notes,
            "next_roadmap": str(row.get("next_roadmap") or "").strip()[:220],
        })
    return out


def format_engineering_briefs(briefs):
    """将工程简报列表格式化为紧凑文本块；为空时返回空串。"""
    if not briefs:
        return ""
    lines = []
    for b in briefs:
        if not isinstance(b, dict):
            continue
        bid = str(b.get("id") or "?").strip()
        title = str(b.get("title") or "").strip()
        at = str(b.get("at") or "").strip()
        head = f"- [{bid}] {title}" + (f" ({at})" if at else "")
        lines.append(head.strip())
        if b.get("summary"):
            lines.append(f"  摘要: {b['summary']}")
        notes = b.get("ceo_action_notes") or []
        if notes:
            lines.append("  CEO注意: " + "; ".join(str(n) for n in notes))
        if b.get("next_roadmap"):
            lines.append(f"  后续路线: {b['next_roadmap']}")
    return "\n".join(lines)


def _engineering_briefs_digest(top=3):
    """返回最新 top 条工程升级简报文本块（供每日 CEO 评估 prompt 注入）。"""
    briefs = load_engineering_briefs(top=top)
    body = format_engineering_briefs(briefs)
    if not body:
        return ""
    return (
        "【近期平台工程升级简报（最新已落地能力与路线，勿对已上线改动重复下修复单）】\n"
        + body
    )


def _tail_jsonl_counts(path, keys, max_lines=400):
    """统计 jsonl 尾部若干行中指定事件键的出现次数（容错：坏行跳过）。"""
    counts = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[-max_lines:]
    except OSError:
        return counts
    for ln in lines:
        try:
            rec = json.loads(ln)
        except (ValueError, TypeError):
            continue
        ev = str(rec.get("event") or rec.get("status") or "")
        step = str(rec.get("step_name") or rec.get("step") or "?")
        for k in keys:
            if k in ev:
                counts[f"{step}:{k}"] = counts.get(f"{step}:{k}", 0) + 1
    return counts


def _collect_materials(state):
    """收集体检材料（全部读现成文件，零网络成本）。返回 dict，序列化后进 prompt。"""
    mats = {}
    # 业务线材料放**最前**：prompt 会截断（material_text[:9000]），放后面会被截掉
    # ——2026-11-07 实测 CEO 因此说"材料未提供 factor_inventory，无法证明库存不足"。
    try:
        try:
            import learn
        except ImportError:  # 手册/测试进程可能只把 agent/ 放进 sys.path
            from nodes import learn
        _inv = learn.pool_inventory()
        mats["factor_inventory"] = _inv
        mats["procurement_proposal"] = learn.procurement_proposal(_inv)
        mats["procurement_last"] = read_json(learn.PROCUREMENT_FILE, {})
    except Exception as e:  # noqa: BLE001
        mats["factor_inventory_error"] = repr(e)[:200]

    evo_dir = _evolution_dir()
    try:
        import hypothesis_registry
        mats["hypothesis_summary"] = hypothesis_registry.registry_summary(
            path=evo_dir / "hypothesis_registry.json"
        )
    except Exception as e:  # noqa: BLE001
        mats["hypothesis_summary_error"] = repr(e)[:200]

    try:
        import portfolio_engine
        mats["portfolio_digest"] = portfolio_engine.portfolio_digest(
            path=evo_dir / "portfolio_report.json"
        )
    except Exception as e:  # noqa: BLE001
        mats["portfolio_digest_error"] = repr(e)[:200]

    try:
        import daily_report
        mats["past_24h_stats"] = daily_report.get_past_24h_stats(state)
    except Exception as e:  # noqa: BLE001
        mats["past_24h_stats_error"] = repr(e)[:200]

    mats["trials_ledger_stats"] = read_json(os.path.join(str(D_EVOLUTION), "trials_ledger_stats.json"), {})
    mats["token_usage"] = read_json("state/token_usage.json", {})
    mats["worker_failures_tail"] = _tail_jsonl_counts(
        os.path.join(str(D_EVOLUTION), "worker_telemetry.jsonl"),
        ["llm_failed", "degraded", "llm_ok_via_fallback"])
    mats["lessons_tail"] = read_json(os.path.join(str(D_EVOLUTION), "lessons.json"), [])[-8:]
    try:
        audit = read_json(os.path.join(str(D_EVOLUTION), "audit.json"), [])
        mats["audit_rejects_tail"] = audit[-12:] if isinstance(audit, list) else audit
    except Exception:  # noqa: BLE001
        mats["audit_rejects_tail"] = "unreadable"

    # 董事会申请（底线变更需董事会批准）：让 CEO 体检时看到待批项，而不是自己改。
    try:
        import board_request
        mats["board_requests"] = board_request.digest()
    except Exception as e:  # noqa: BLE001
        mats["board_requests_error"] = repr(e)[:200]

    # 业务线材料已在函数开头收集（放最前，防被 prompt 截断）。
    mats["cycle_now"] = (state or {}).get("cycle")
    mats["pending_hotfix_queue"] = [
        {"id": r.get("id"), "task": str(r.get("task"))[:120], "status": r.get("status")}
        for r in read_json(HOTFIX_FILE, [])
        if r.get("status") == "pending"
    ]
    return mats


def _dedup_pending(tasks):
    """与 pending 队列查重：task 前 60 字符相同视为重复。"""
    pending = {str(r.get("task"))[:60] for r in read_json(HOTFIX_FILE, [])
               if r.get("status") == "pending"}
    return [t for t in tasks if str(t.get("task", ""))[:60] not in pending]


def _parse_review_record(prev, today_str):
    """解析 ceo_review_latest.json 中的日期、时间戳与本日累计评估次数。"""
    if not isinstance(prev, dict):
        return "", None, 0
    prev_date = str(prev.get("reviewed_date") or str(prev.get("reviewed_at") or "")[:10])
    last_ts = prev.get("reviewed_at_ts")
    if last_ts is not None:
        try:
            last_ts = float(last_ts)
        except (TypeError, ValueError):
            last_ts = None
    if last_ts is None and prev.get("reviewed_at"):
        try:
            last_ts = datetime.datetime.strptime(
                str(prev["reviewed_at"]), "%Y-%m-%d %H:%M:%S"
            ).timestamp()
        except ValueError:
            last_ts = None
    if prev_date == today_str:
        try:
            daily_count = int(prev.get("daily_count") or (0 if prev.get("dry_run") else 1))
        except (TypeError, ValueError):
            daily_count = 0 if prev.get("dry_run") else 1
    else:
        daily_count = 0
    return prev_date, last_ts, daily_count


def should_run_emergency_review(state=None):
    """判断今日已完成早间评估后，是否触发日内紧急 CEO 复评。

    硬约束（tracked in evolution/ceo_review_latest.json）：
    - 仅在今日早间评估已完成的前提下启用；
    - 每日总评估上限 MAX_REVIEWS_PER_DAY(2) 次，且距上次评估至少冷却 6 小时；
    - 触发条件（满足其一）：
      1) ceo_orders.json 中待执行的 CEO 模板/策略指令 >= 3 条；
      2) audit_hotfixes.json 中存在未处理的 source="main_error" pending 条目。
    """
    today_str = datetime.date.today().isoformat()
    prev = read_json(REVIEW_FILE, {})
    prev_date, last_ts, daily_count = _parse_review_record(prev, today_str)
    morning_done = ((state or {}).get("last_ceo_review_date") == today_str) or (prev_date == today_str)
    if not morning_done:
        return False
    eff_count = max(daily_count, 1)
    if eff_count >= MAX_REVIEWS_PER_DAY:
        return False
    if last_ts is not None and (time.time() - last_ts) < EMERGENCY_COOLDOWN_S:
        return False

    triage_ceo_orders()
    orders = read_json(ORDERS_FILE, [])
    pending_orders = [
        o for o in (orders if isinstance(orders, list) else [])
        if isinstance(o, dict) and o.get("status") == "pending" and o.get("task") != "board_request"
    ]
    if len(pending_orders) >= 3:
        return True

    hotfixes = read_json(HOTFIX_FILE, [])
    has_main_error = any(
        isinstance(r, dict) and r.get("status") == "pending" and r.get("source") == "main_error"
        for r in (hotfixes if isinstance(hotfixes, list) else [])
    )
    return has_main_error


def run_ceo_system_review(state=None, force=False, dry_run=False):
    """每日系统评估入口。返回摘要文本；无新单返回简短说明。

    dry_run=True 时只评估与留痕，不写 hotfix 队列（验收用）。
    """
    if state is None:
        state = load()

    today_str = datetime.date.today().isoformat()
    already_today = (state.get("last_ceo_review_date") == today_str)
    is_emergency = False
    if not force and already_today:
        if should_run_emergency_review(state):
            is_emergency = True
            log.warning("CEO系统评估：触发日内紧急复评（满足≥6h冷却且未达每日%d次上限）",
                        MAX_REVIEWS_PER_DAY)
        else:
            return "CEO系统评估：今日已完成，跳过。"

    prev_review = read_json(REVIEW_FILE, {})
    _prev_date, _prev_ts, prev_count = _parse_review_record(prev_review, today_str)
    if already_today and prev_count == 0:
        prev_count = 1
    now_ts = time.time()

    if not dry_run:
        triage_ceo_orders()
    mats = _collect_materials(state)
    material_text = json.dumps(mats, ensure_ascii=False, default=str)[:9000]
    briefs_block = _engineering_briefs_digest(top=3)

    prompt = (
        "你是本量化研究系统的 CEO，执行每日系统体检（bug 审查与修复授权）。\n"
        + (f"{briefs_block}\n\n" if briefs_block else "")
        + "以下是近 24h 的系统体检材料（回报分布 / 产出漏斗 / Worker 失败遥测 / 成本 / 审计拒绝 / 经验教训 / 现有待办队列）：\n"
        f"{material_text}\n\n"
        "任务：根据回报与产出情况，判断系统哪里有 bug 或结构性异常，并下达修复指令。\n"
        "判断标准（从严）：只有【可操作的工程缺陷】才下单（报错、静默失败、数据口径错误、"
        "资源泄漏、统计失效、重复无效劳动等）；策略层面的收益波动、结构停滞属于研究问题，不下单。\n"
        f"硬约束：1) 严禁触碰禁区文件（{_FORBIDDEN_BRIEF} 等）；2) 每条 task 必须是给执行者的具体指令，"
        "含【改什么文件/函数、怎么改、如何验证】；3) 最多 3 条，按 severity 降序取；"
        "4) 已在 pending_hotfix_queue 里的不要重复下单；5) 没有值得修的就返回空 bugs 并在 no_fix_reason 说明。\n"
        "6) **必须就 factor_inventory（因子库存）表态**：库存够不够？近30天新增/近期复用率/"
        "实现队列积压说明什么？要不要进货（补因子）？—— 这是你的业务决策，不是执行层能替你定的。\n\n"
        '只输出 JSON：{"assessment": "3句以内总体判断", '
        '"bugs": [{"id": "CR-<日期>-<序号>", "severity": "P0|P1|P2", '
        '"task": "具体修复指令", "files_hint": "涉及文件"}], '
        '"procurement": {"need": true|false, "want": 0~10, '
        '"families": ["要补的因子家族"], "reason": "进货/不进货的依据（引用库存数字）"}, '
        '"no_fix_reason": "无单原因（bugs 为空时必填)"}'
    )

    # CEO 深度推理会先烧大量 reasoning token；预算不足时正文 JSON 被截断
    # （首验实测 5000 预算 no-valid-JSON）。给足 8000，失败再加码重试一次。
    try:
        result = llm.chat_json([{"role": "user", "content": prompt}],
                               max_tokens=8000, temperature=0.2, tier="supervisor")
    except ValueError:
        log.warning("CEO评估 JSON 解析失败，加码预算重试一次")
        result = llm.chat_json([{"role": "user", "content": prompt}],
                               max_tokens=12000, temperature=0.1, tier="supervisor")
    if not isinstance(result, dict):
        result = {"assessment": f"CEO 输出非 JSON，原文截断: {str(result)[:300]}", "bugs": []}

    # 业务线：CEO 对"要不要进货（补因子）"的判定落成采购单，learn 按单执行。
    # 缺字段 ⇒ 记 unanswered（不进货），不让规则替 CEO 做决定。
    try:
        try:
            import learn
        except ImportError:  # 手册/测试进程可能只把 agent/ 放进 sys.path
            from nodes import learn
        learn.apply_ceo_procurement(result, (state or {}).get("cycle", 0))
    except Exception as e:  # noqa: BLE001
        log.warning("CEO 采购判定落地失败: %s", e)

    bugs = [b for b in (result.get("bugs") or []) if isinstance(b, dict)]
    bugs.sort(key=lambda b: 0 if str(b.get("severity")) == "P0" else 1)
    bugs = bugs[:MAX_ORDERS_PER_REVIEW]
    bugs = _dedup_pending(bugs)

    record = {
        "reviewed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reviewed_date": today_str,
        "reviewed_at_ts": now_ts,
        "daily_count": prev_count if dry_run else (prev_count + 1),
        "review_kind": "emergency" if is_emergency else "daily",
        "cycle": (state or {}).get("cycle"),
        "assessment": result.get("assessment"),
        "bugs_found": result.get("bugs"),
        "no_fix_reason": result.get("no_fix_reason"),
        "orders_dispatched": [],
        "proposals_recorded": [],
        "dry_run": bool(dry_run),
    }

    if bugs and not dry_run:
        import guard as _guard
        try:
            from self_improve import self_improve_scope_check
        except ImportError:
            from nodes.self_improve import self_improve_scope_check

        recs = read_json(HOTFIX_FILE, [])
        dispatched_hotfixes = []
        proposals_appended = 0
        cyc = (state or {}).get("cycle")
        for b in bugs:
            bid = str(b.get("id") or f"CR-{today_str}-{len(recs)+1}")
            rels = _extract_rel_py_files(b)
            blocked = [r for r in rels if _guard.is_forbidden(r) or not self_improve_scope_check(r)[0]]
            if blocked:
                why_msg = f"[{bid}] {str(b.get('task') or '')}"[:400]
                appended_here = 0
                for r in blocked:
                    try:
                        _guard.record_zone_proposal(r, why_msg, cycle=cyc)
                        appended_here += 1
                    except Exception as e:  # noqa: BLE001 —— 提案落盘异常不阻断评估
                        log.warning("CEO禁区提案落盘失败(%s): %s", r, e)
                proposals_appended += appended_here
                record["proposals_recorded"].append({
                    "id": bid,
                    "files": blocked,
                    "severity": str(b.get("severity") or "P1"),
                    "task": str(b.get("task") or "")[:200],
                })
                continue

            rec = {
                "id": bid,
                "task": str(b.get("task"))[:1500],
                "severity": str(b.get("severity") or "P1"),
                "files_hint": str(b.get("files_hint") or "")[:300],
                "allowed_files": rels,
                "source": "ceo_daily_review",
                "status": "pending",
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "created_cycle": cyc,
            }
            recs.append(rec)
            dispatched_hotfixes.append(rec)
            try:  # D134 T7 影子双写（默认 TICKETS_ENABLED=0 ⇒ 不触发）
                import tickets_adapters as _ta
                if _ta.shadow_enabled():
                    _ta.shadow_hotfix(rec)
            except Exception:  # noqa: BLE001 —— 影子失败不影响下发
                pass
            record["orders_dispatched"].append({"id": rec["id"], "severity": rec["severity"],
                                                "task": rec["task"][:200]})
        if dispatched_hotfixes:
            write_json_atomic(HOTFIX_FILE, recs)
            log.info("CEO系统评估下发 %d 条修复指令 -> %s", len(dispatched_hotfixes), HOTFIX_FILE)
        if record["proposals_recorded"]:
            log.info("CEO系统评估转禁区/越权提案 %d 条 -> zone_proposals", len(record["proposals_recorded"]))
            if proposals_appended > 0:
                try:
                    import notify as _notify
                    lines = []
                    for pr in record["proposals_recorded"][:3]:
                        files_s = ", ".join(str(f) for f in (pr.get("files") or []))
                        lines.append(
                            f"- [{pr.get('id')}] ({pr.get('severity')}) {files_s}: {str(pr.get('task') or '')[:100]}"
                        )
                    msg = (
                        f"🚧 CEO 评估转禁区/越权提案 {len(record['proposals_recorded'])} 条（待董事会裁定）\n"
                        + "\n".join(lines)
                    )
                    _notify.board(msg, tag="zone_proposal")
                except Exception as e:  # noqa: BLE001 —— 通知失败显式降级，不阻断评估落盘
                    log.warning("CEO禁区提案董事会通知失败(显式降级,提案已落盘): %s", e)

    write_json_atomic(REVIEW_FILE, record)
    if state is not None:
        state["last_ceo_review_date"] = today_str

    n = len(record["orders_dispatched"])
    m = len(record["proposals_recorded"])
    prop_note = f", 转禁区提案 {m} 条" if m else ""
    summary = (f"CEO系统评估完成: {result.get('assessment', '')[:150]} | "
               f"发现 {len(result.get('bugs') or [])} 项, 下发 {n} 条{prop_note}"
               f"{'(dry_run未实际下单)' if dry_run else ''}"
               f"{'; 无单原因: ' + str(result.get('no_fix_reason'))[:100] if n == 0 and m == 0 else ''}")
    log.info(summary)
    return summary


def _extract_rel_py_files(bug):
    """从 bug 的 files_hint 与 task 提取相对 agent/ 的去重 .py 路径列表。"""
    import re
    raw_hint = bug.get("files_hint")
    if isinstance(raw_hint, list):
        hint_text = " ".join(str(x) for x in raw_hint)
    else:
        hint_text = str(raw_hint or "")
    combined = f"{hint_text} {str(bug.get('task') or '')}"
    matches = re.findall(
        r"(?:trading[\\/])?(?:agent[\\/])?((?:nodes[\\/]|signals_custom[\\/])?[A-Za-z0-9_]+\.py)",
        combined,
    )
    seen = set()
    out = []
    for m in matches:
        norm = m.replace("\\", "/").lstrip("/")
        if norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out
