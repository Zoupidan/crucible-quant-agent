"""学习节点：向 LLM 收集量化因子资产卡片 (FactorCard) 与因子组合模式 → 知识库条目。

因子中台特性：
1. 学习方向：聚焦纯函数因子公式、时序算子 (ts_rank/ts_corr/ts_std)、订单流微观结构与状态门控。
2. 数据契约：每个条目携带标准 factor_meta 元数据规范 (公式/因子类型/数据依赖/适用状态/失效条件)。
3. 标的池契约：适配 Binance USDT-M 混合永续池（Crypto + TradFi 股票/ETF/大宗商品按 30 日成交额动态排序）5m/15m/1h/4h 周期。
"""
import json
import os
import re
import time
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import D_EVOLUTION, D_KNOWLEDGE_ENTRIES, D_SIGNALS_CUSTOM, D_STRATEGIES
import config
import llm
from state import now_iso, read_json, slugify, write_json_atomic

IMPLEMENT_QUEUE = D_EVOLUTION / "implement_queue.json"
#: 因子池目录（进货的"仓库"）与采购单
SIGNALS_DIR = Path(D_SIGNALS_CUSTOM)
PROCUREMENT_FILE = D_EVOLUTION / "procurement.json"
log = logging.getLogger("learn")

FACTOR_TOPICS = [
    "WorldQuant 101 与 Crypto/TradFi 混合永续量价因子表达式构建 (ts_rank, ts_corr, ts_std, ts_mean)",
    "订单流微观结构因子：CVD 动量与背离、主动买卖量不平衡、冰山单吸收",
    "跨市场状态自适应因子：Crypto 24/7 波动率挤压与趋势爆发、TradFi 开盘跳空与日内动量持续性",
    "多因子加权合成与正交化：连续因子标准化与滚动 z-score 加权组合模式",
    "离散因子投票共识：多指标法定人数 (quorum) 过滤与假突破规避",
    "非线性状态门控机制：基于波动率/动量状态的开仓条件门控",
    "因子信息系数 (IC / Rank IC) 衰减与换手率优化策略",
    "非对称高盈亏比因子的出场机制设计：动态跟踪止损与宽止盈空间协同",
]

FALLBACK_FACTOR_CONCEPTS = [
    {
        "name": "Alpha101_RankResidual_v1",
        "family": "价量动量",
        "idea": "基于价格收益率排名的残差动量因子，捕捉趋势启动初期的非对称拉升",
        "formula": "ts_rank(close - ts_delay(close, 5), 10) / (ts_std(close, 10) + 1e-6)",
        "signal_ref": "alpha101_006_v1",
        "market_state": "trend_up, vol_expand",
        "invalidation": "窄幅横盘震荡或均值回归主导阶段",
        "factor_type": "continuous",
        "direction_prior": 1,
        "data_dependency": ["closes", "highs", "lows", "volumes"],
        "suitable_timeframes": ["5m", "15m", "1h"],
        "params": [{"name": "lookback", "default": 10, "low": 5, "high": 30}],
        "markets": ["crypto"],
    },
    {
        "name": "CVD_Absorption_Reversal_v1",
        "family": "订单流微观结构",
        "idea": "价格创新低但主动买入量激增（被动吸收卖单），捕捉恐慌底部的反转拐点",
        "formula": "ts_delta(cvd_norm, 5) * (low == ts_min(low, 20))",
        "signal_ref": "cvd_absorption_reversal_v1",
        "market_state": "trend_down, vol_expand",
        "invalidation": "单边强趋势持续放量杀跌",
        "factor_type": "hybrid",
        "direction_prior": 1,
        "data_dependency": ["closes", "highs", "lows", "volumes", "taker_delta", "cvd_norm"],
        "suitable_timeframes": ["5m", "15m"],
        "params": [{"name": "lookback", "default": 20, "low": 10, "high": 60}],
        "markets": ["crypto"],
    },
    {
        "name": "Vol_Squeeze_Breakout_Factor_v1",
        "family": "波动率状态",
        "idea": "布林带压缩后带宽由极窄转扩张，配合价格突破方向入场",
        "formula": "(close - ts_mean(close, 20)) / (ts_std(close, 20) + 1e-6) * (ts_std(close, 20) / ts_mean(close, 20) < 0.015)",
        "signal_ref": "squeeze_breakout_trigger_v1",
        "market_state": "vol_squeeze",
        "invalidation": "持续高波动拉锯",
        "factor_type": "continuous",
        "direction_prior": 1,
        "data_dependency": ["closes", "highs", "lows", "volumes"],
        "suitable_timeframes": ["15m", "1h"],
        "params": [{"name": "window", "default": 20, "low": 10, "high": 50}],
        "markets": ["crypto"],
    },
]


def _existing_names() -> List[str]:
    names = []
    if D_KNOWLEDGE_ENTRIES.exists():
        for p in D_KNOWLEDGE_ENTRIES.glob("*.json"):
            try:
                names.append(json.loads(p.read_text(encoding="utf-8")).get("name", ""))
            except (OSError, json.JSONDecodeError):
                pass
    return [n.lower() for n in names if n]


def _similar(name: str, existing: List[str]) -> bool:
    toks = set(name.lower().split())
    for ex in existing:
        ex_toks = set(ex.split())
        inter = toks & ex_toks
        if toks and ex_toks and len(inter) / max(1, min(len(toks), len(ex_toks))) >= 0.6:
            return True
    return False


def _bigrams(text: str) -> set:
    """中文/英文通用的字符二元组集合（中文没有空格，按词切分会失效）。"""
    s = re.sub(r"\s+", "", str(text or "").lower())
    return {s[i:i + 2] for i in range(len(s) - 1)}


def _topic_similar(topic: str, recent: List[str], threshold: float = 0.5) -> bool:
    """选题是否与近期已研究主题高度重合（二元组 Jaccard）。

    D-130f（2026-11-03 实测）：`learn` 原先只按**因子名**去重，选题本身没有任何近期去重
    ⇒ 同一主题族被反复挖掘（4 小时内 5 次、主题几乎相同、合计 754s），产物又因名字相似
    被丢弃。这里只判断"要不要再挖一次"，不改任何生成质量参数。
    """
    a = _bigrams(topic)
    if not a:
        return False
    for r in recent:
        b = _bigrams(r)
        if b and len(a & b) / max(1, len(a | b)) >= threshold:
            return True
    return False


def _recent_topics(limit: int = 10) -> List[str]:
    """知识库里最近用过的研究主题（按 cycle 升序、去重后取尾部）。"""
    items = []
    if D_KNOWLEDGE_ENTRIES.exists():
        for p in D_KNOWLEDGE_ENTRIES.glob("*.json"):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                t = str(d.get("topic") or "").strip()
                if t:
                    items.append((int(d.get("cycle") or 0), t))
            except (OSError, json.JSONDecodeError, ValueError):
                continue
    items.sort()
    out: List[str] = []
    for _c, t in items:
        if t not in out:
            out.append(t)
    return out[-limit:]


# ---------------------------------------------------------------- 进货（业务线）
# 设计（2026-11-07 验收方裁定）：「因子生产属于业务（进货），归 CEO 管」，
# 不再走 self_improve 的改码日闸（D-060 是研发闸门，不是业务闸门）。
# 链路：pool_inventory（库存/缺口）→ procurement_decision（是否进货，CEO 体检可见）
#       → learn 按采购单挖卡 → try_register_factor（校验后入池）。

def _defaults(params) -> Dict[str, Any]:
    out = {}
    for p in params or []:
        if isinstance(p, dict) and p.get("name"):
            out[str(p["name"])] = p.get("default")
    return out


def try_register_factor(entry: Dict[str, Any]):
    """把卡片里的可执行代码**校验后**入池（写文件 + 登记 registry.json）。

    三道闸全部复用 `signal_sandbox` 的既有实现（不另写一套）：
    ① `compile_signal`：受限命名空间编译 + AST 检查；
    ② `runtime_guard_check`：前视读取护栏（多段前缀试跑）；
    ③ `validate_output`：长度恰为 bar 数、值只能是 -1/0/1。
    任一不过 ⇒ 不入池，返回原因（可追溯）。
    """
    import signal_sandbox as sb
    name = str(entry.get("name") or "").strip()
    code = entry.get("code")
    if not name or not isinstance(code, str) or not code.strip():
        return False, "无 code"
    try:
        fn = sb.compile_signal(code)
    except Exception as e:  # noqa: BLE001
        return False, "编译失败 %s" % str(e)[:100]
    n = 1200
    closes, highs, lows, volumes, delta, cvd = sb._synthetic(n)
    p = _defaults(entry.get("params"))
    ok, why = sb.runtime_guard_check(code, closes, highs, lows, volumes, delta, cvd, params=p)
    if not ok:
        return False, "前视护栏 %s" % str(why)[:100]
    try:
        out = fn(closes, highs, lows, volumes, delta, cvd, dict(p))
    except Exception as e:  # noqa: BLE001
        return False, "运行失败 %s" % str(e)[:100]
    ok, why = sb.validate_output(out, n)
    if not ok:
        return False, "输出契约 %s" % str(why)[:100]
    path = SIGNALS_DIR / (name + ".py")
    try:
        path.write_text(code if code.endswith("\n") else code + "\n", encoding="utf-8")
        reg = sb.load_registry()
        reg[name] = {
            "file": name + ".py", "params": entry.get("params") or [],
            "sig_args": 7, "market_state": entry.get("market_state", ""),
            "invalidation": entry.get("invalidation", ""),
            "rationale": str(entry.get("idea") or "")[:200],
            "at": now_iso(), "cycle": int(entry.get("cycle") or 0),
            "gate": "learn_forge",
        }
        sb._save_registry(reg)
    except Exception as e:  # noqa: BLE001
        return False, "落盘失败 %s" % str(e)[:100]
    return True, ""


def pool_inventory(cycles: int = 10) -> Dict[str, Any]:
    """因子池库存（CEO 体检可见）：总量/近30天新增/近期复用率/队列积压/采购单。"""
    import signal_sandbox as sb
    reg = sb.load_registry()
    total = len(reg)
    now = time.time()
    new30 = 0
    for e in reg.values():
        f = SIGNALS_DIR / str((e or {}).get("file") or "")
        try:
            if f.exists() and now - f.stat().st_mtime < 30 * 86400:
                new30 += 1
        except OSError:
            continue
    used, n_specs = set(), 0
    try:
        files = sorted(D_STRATEGIES.glob("c*.json"))[-cycles:]
    except OSError:
        files = []
    for p in files:
        try:
            specs = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(specs, list):
            continue
        n_specs += len(specs)
        for s in specs:
            for f in (((s or {}).get("params") or {}).get("factors") or []):
                if isinstance(f, dict) and f.get("name"):
                    used.add(str(f["name"]))
    q = read_json(IMPLEMENT_QUEUE, [])
    pending = sum(1 for x in q if isinstance(x, dict) and x.get("status") == "pending") if isinstance(q, list) else 0
    return {
        "pool_total": total, "new_30d": new30,
        "recent_specs": n_specs, "distinct_factors_used": len(used),
        "usage_ratio": round(len(used) / max(1, total), 3),
        "queue_pending": pending,
        "procurement": read_json(PROCUREMENT_FILE, {}),
    }


def procurement_proposal(inv: Dict[str, Any]) -> Dict[str, Any]:
    """**只出"该不该进货"的账面依据，不做决定**——决定权在 CEO（2026-11-07 验收方裁定）。

    返回 proposal 供 ceo_review 的 prompt 使用；真正写 `procurement.json`
    的是 `ceo_review._apply_ceo_procurement()`（CEO 的判定，source=ceo_review）。
    D-140（CR-2026-11-24-02）：`queue_pending > 0` 只触发容量/积压告警（`capacity_alert`），
    不得再把 `need_hint` / `suggest_want` 设为 True/3（积压时更应先消化队列而非继续进货）。
    """
    reasons = []
    if int(inv.get("new_30d") or 0) == 0:
        reasons.append("近30天因子池无新增")
    if float(inv.get("usage_ratio") or 0) > 0.8:
        reasons.append("因子复用率%.0f%%（>80%%）" % (100 * float(inv.get("usage_ratio") or 0)))
    queue_pending = int(inv.get("queue_pending") or 0)
    capacity_alert = queue_pending > 0
    capacity_reasons = (
        ["实现队列积压%d张（消化积压优先，不触发新因子采购）" % queue_pending]
        if capacity_alert else []
    )
    return {
        "need_hint": bool(reasons),
        "reasons": reasons,
        "suggest_want": 3 if reasons else 0,
        "capacity_alert": capacity_alert,
        "queue_pending": queue_pending,
        "capacity_reasons": capacity_reasons,
    }


def apply_ceo_procurement(result: Dict[str, Any], cycle: int) -> Dict[str, Any]:
    """把 CEO 的 `procurement` 判定落成采购单；缺字段 ⇒ 不进货并留痕。"""
    raw = (result or {}).get("procurement")
    rec = {"at": now_iso(), "cycle": int(cycle), "source": "ceo_review"}
    if not isinstance(raw, dict):
        rec.update({"status": "unanswered", "need": False, "want": 0,
                    "reason": "CEO 未给出 procurement 判定（输出缺字段/被截断）"})
        write_json_atomic(PROCUREMENT_FILE, rec)
        log.warning("CEO 未给出采购判定，本轮不进货（留痕 unanswered）")
        return rec
    need = bool(raw.get("need"))
    try:
        want = int(raw.get("want") or 0)
    except (TypeError, ValueError):
        want = 0
    want = max(0, min(10, want)) if need else 0
    fams = [str(x)[:40] for x in (raw.get("families") or []) if str(x).strip()][:5]
    rec.update({"status": "pending" if (need and want > 0) else "idle",
                "need": need, "want": want, "families": fams,
                "reason": str(raw.get("reason") or "")[:300]})
    write_json_atomic(PROCUREMENT_FILE, rec)
    if rec["status"] == "pending":
        log.warning("CEO 决定进货：%d 张（families=%s，理由：%s）",
                    want, fams, rec["reason"][:60])
    else:
        log.info("CEO 判定本轮不进货：%s", rec["reason"][:80])
    return rec


def refresh_selection_surface(names, tf: str = "15m",
                              symbol: str = "BTCUSDT") -> Dict[str, Any]:
    """把新入池因子送进 **factor_eval 选择面**（`evolution/factor_eval.json`）。

    为什么必须做：`strategy._candidate_factor_pool()` 在 `active_factors` 非空时
    **只认这份清单**，注册表只是空选面时的兜底 ⇒ 新因子只写 registry 不进选择面
    = 永远不会被选到（instrument_registry 已把 `factor_eval` 登记为"孤儿模块"）。

    只评估**新入池的这几个**（全量 846 个约 9.3 分钟，不能进主链路），
    过 IC 门限的并入 active，按 |IC| 排序、按 `ACTIVE_MAX_FACTORS` 截断。
    """
    names = [str(n) for n in (names or []) if n]
    if not names:
        return {"evaluated": 0, "added": 0}
    try:
        import factor_eval as fe
        import data
    except Exception as e:  # noqa: BLE001
        log.warning("选择面刷新不可用: %s", e)
        return {"evaluated": 0, "added": 0, "error": str(e)[:80]}
    try:
        rows, _note = data.get_bars(symbol, tf, window=config.window_rows(tf))
    except Exception as e:  # noqa: BLE001
        log.warning("选择面刷新取数失败: %s", e)
        return {"evaluated": 0, "added": 0, "error": "bars"}
    if not rows:
        return {"evaluated": 0, "added": 0, "error": "no_bars"}
    evals = fe.evaluate_registry_factors(rows, tf=tf, factors=names)
    ic_thr = float(getattr(fe, "ACTIVE_IC_THRESHOLD", 0.02))
    ok = [e for e in evals if e.get("ok") and abs(float(e.get("ic") or 0.0)) >= ic_thr]
    # 未过 IC 门限（含评估失败）的才算"弱"；过线但被 max_active 挤掉的**不算**，
    # 否则它们会被永久记进 skipped_weak、再也不重评（2026-11-07 实测 3/8 被误记）。
    _ok_names = {str(e.get("factor")) for e in ok}
    weak = [str(e.get("factor")) for e in evals if str(e.get("factor")) not in _ok_names]
    path = D_EVOLUTION / "factor_eval.json"
    try:
        report = read_json(path, {})
        if not isinstance(report, dict):
            report = {}
        active = [x for x in (report.get("active_factors") or []) if isinstance(x, dict)]
        have = {str(x.get("factor")) for x in active}
        added = 0
        for e in ok:
            key = str(e.get("factor"))
            if key in have:
                continue
            active.append({k: e.get(k) for k in
                           ("factor", "ic", "ir", "ic_chunks", "turnover",
                            "win_rate", "spread", "active_rate", "n_bars")})
            have.add(key)
            added += 1
        active.sort(key=lambda x: -abs(float(x.get("ic") or 0.0)))
        active = active[:int(getattr(fe, "ACTIVE_MAX_FACTORS", 25))]
        # added 以**最终落在名单里**为准：过线但被 cap 挤掉的不能算新增。
        _final = {str(x.get("factor")) for x in active}
        added = sum(1 for e in ok if str(e.get("factor")) in _final)
        report.update({"active_factors": active,
                       "active_factor_count": len(active),
                       "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                       "refreshed_by": "learn.forge"})
        write_json_atomic(path, report)
        log.info("选择面刷新: 评估%d 新增%d 活跃%d", len(evals), added, len(active))
        return {"evaluated": len(evals), "added": added, "active": len(active),
                "weak": weak}
    except Exception as e:  # noqa: BLE001
        log.warning("选择面写回失败: %s", e)
        return {"evaluated": len(evals), "added": 0, "error": str(e)[:80]}


#: 被评估过但未达 IC 门限的因子（避免每轮重复评估；只保留最近 500 个）
_SKIP_KEY = "skipped_weak"


def digest_selection_surface(limit: int = 8) -> Dict[str, Any]:
    """消化库存：把注册表里**还没进选择面**的因子分批评估，IC 达标的并入 active。

    CEO 体检（2026-11-07）的结论是"库存 849、30 天新增 0、复用率 2.5% ⇒ 不缺但
    **消化不足**"—— 所以即使不进货，也要持续把存量因子送进选择面。
    每轮 learn 评估 `limit` 个（默认 8）；未达标的进 `skipped_weak` 不再重复。
    """
    try:
        import signal_sandbox as sb
    except Exception as e:  # noqa: BLE001
        return {"candidates": 0, "added": 0, "error": str(e)[:60]}
    reg = sb.load_registry()
    path = D_EVOLUTION / "factor_eval.json"
    report = read_json(path, {})
    if not isinstance(report, dict):
        report = {}
    active = {str((x or {}).get("factor", "")).split("@")[0]
              for x in (report.get("active_factors") or []) if isinstance(x, dict)}
    skipped = {str(x) for x in (report.get(_SKIP_KEY) or [])}
    todo = [n for n in sorted(reg) if n not in active and n not in skipped][:max(1, int(limit))]
    if not todo:
        return {"candidates": 0, "added": 0}
    res = refresh_selection_surface(todo, tf="15m")
    report = read_json(path, {}) or {}
    # 只把**未过 IC 门限**的记进 skipped；过线但被 cap 挤掉的每轮仍会重评（它们很可能是候补）。
    _weak = {str(x).split("@")[0] for x in (res.get("weak") or [])}
    new_skip = [n for n in todo if n in _weak]
    if new_skip:
        report[_SKIP_KEY] = sorted(skipped | set(new_skip))[-500:]
        write_json_atomic(path, report)
    log.info("库存消化: 评估%d 新增%d 弱者%d", len(todo), res.get("added", 0), len(new_skip))
    return {"candidates": len(todo), "added": res.get("added", 0),
            "skipped": len(new_skip)}


def _pick_topic(state: Dict[str, Any]) -> str:
    """由审计意见、因子池缺口与近期教训动态确定下一个研究主题。

    D-130f：带**近期主题去重**——返回 "" 表示"本轮没有新方向可挖"，调用方应跳过，
    而不是把同一主题再挖一遍（实测同一主题族 4 小时内被挖 5 次、合计 754s）。
    """
    fallback = FACTOR_TOPICS[(state.get("cycle", 1) - 1) % len(FACTOR_TOPICS)]
    recent = _recent_topics()
    # 采购单优先（业务线，**CEO 的判定**）：只有 CEO 明确 need=True 才挖。
    try:
        _proc = read_json(PROCUREMENT_FILE, {})
    except Exception:  # noqa: BLE001
        _proc = {}
    if (isinstance(_proc, dict) and _proc.get("source") == "ceo_review"
            and _proc.get("status") == "pending" and _proc.get("need")):
        _want = int(_proc.get("want") or 0)
        _fams = "、".join(str(x) for x in (_proc.get("families") or []))[:60]
        _topic = ("CEO 采购单：补齐因子池缺口 %d 张%s；每个因子必须给出可直接执行的 signal 代码"
                  % (_want, ("，目标家族：" + _fams) if _fams else ""))
        if not _topic_similar(_topic, recent):
            log.info("learn 按 CEO 采购单挖掘: %s", _topic[:70])
            return _topic[:80]
    # D-131：analyze 给出的 next_topic 是真消费（不是 prompt 装饰）——
    # 只要它不与近期主题重复就直接采用，省掉一次选题 LLM 往返。
    try:
        import analyze as _an
        _acts = _an.load_active_actions(state.get("cycle", 1))
        _nt = (_acts.get("next_topic") or {}).get("topic")
        if _nt and not _topic_similar(_nt, recent):
            log.info("learn 采用 analyze(next_topic): %s", str(_nt)[:60])
            return str(_nt)[:80]
    except Exception as e:  # noqa: BLE001 —— 动作读不到不影响选题
        log.warning("analyze 动作读取失败(%s)，跳过 next_topic 消费", e)
    avoid = ""
    if recent:
        avoid = ("\n\n**不要与以下近期已研究过的主题重复**（语义相同或高度相近都不行）：\n"
                 + "\n".join(f"- {t}" for t in recent[-6:]))
    ctx_parts = []
    try:
        audit = read_json(D_EVOLUTION / "daily_audit.json", [])
        if isinstance(audit, list) and audit:
            last = audit[-1]
            for k in ("observations", "recommendations"):
                ctx_parts += [str(x)[:120] for x in (last.get(k) or [])[:3]]
    except Exception:
        pass
    try:
        lessons = read_json(D_EVOLUTION / "lessons.json", [])
        ctx_parts += [f"教训: {l.get('text', '')[:100]}" for l in lessons[-4:]]
    except Exception:
        pass

    if not ctx_parts:
        return "" if _topic_similar(fallback, recent) else fallback

    prompt = (
        f"你是量化因子中台研究主管。当前因子知识库已有 {len(_existing_names())} 条资产条目。\n"
        "近期审计意见与进化教训如下：\n"
        + "\n".join(f"- {p}" for p in ctx_parts[:8])
        + avoid
        + "\n\n请针对 Binance USDT-M 混合永续池（Crypto 24/7 订单流与波动率 + TradFi 股票/ETF/大宗商品开盘跳空与日内持续性），选出**下一个最值得挖掘与构建**的量化因子或组合研究主题。\n"
        '只输出 JSON: {"topic":"主题短语","why":"一句话依据"}'
    )
    try:
        # 预算说明（2026-09-11 c1122 复盘修复）：worker 档 `deepseek/deepseek-v4-flash`
        # 是带内联思维链的推理模型。原 max_tokens=200 必然被推理吃光、在吐出 JSON 前
        # 被截断 → 本函数**每次都异常**并静默回落到固定 fallback 主题，
        # "因子中台研究主管"这层选题智能实际从未生效（与 4-Worker 同源缺陷）。
        # 实测该模型需 ≥3000 才能稳定产出 JSON。
        out = llm.chat_json([{"role": "user", "content": prompt}], max_tokens=3000, light=True)
        if isinstance(out, dict) and out.get("topic"):
            topic = str(out["topic"])[:80]
            if not _topic_similar(topic, recent):
                return topic
            # 一次重试：明确告知与近期重复，要求换方向
            retry = prompt + ("\n\n上一版选题与近期主题重复，已被否决。"
                              "必须给出一个与上面所有主题都不同的新方向。")
            out2 = llm.chat_json([{"role": "user", "content": retry}], max_tokens=3000, light=True)
            if isinstance(out2, dict) and out2.get("topic"):
                topic2 = str(out2["topic"])[:80]
                if not _topic_similar(topic2, recent):
                    return topic2
            return ""
    except Exception:
        pass
    return fallback


def normalize_entry_params(raw: Any) -> tuple:
    """把 LLM 返回的 `params` 收敛成 AGENTS 铁律 7 要求的 `[{name,default,low,high},...]`。

    D-098：LLM 偶尔把 `params` 写成**单个对象**而不是数组（同轮实测 4/4 条全中）。
    铁律 7 已写明「异形数据击穿渲染」，但**写入侧此前零校验**（`c.get("params", [])` 原样落盘），
    而唯一的消费方 `factor_combo` 的那一处 `for p_info in entry["params"]` 迭代 dict 时
    拿到的是**字符串键**，`p_info.get("name")` 抛 `AttributeError` 又被 `except Exception: pass` 吞掉
    ⇒ 参数默认值被**静默**丢弃。故在**唯一的写入口**收敛，**不留**第二种写法。

    返回 `(params, repaired_count, dropped_count)`：
      - dict          → 包成 `[dict]`（`repaired`）
      - list          → 丢掉非 dict 元素（`dropped`）
      - dict 的 list  → 丢掉值不是 dict/list 的元素
      - 其余/None     → `[]`
    `[]` 是**合法值**（铁律 7 允许省略），不算修复。
    """
    if isinstance(raw, dict):
        return [raw], 1, 0
    if isinstance(raw, list):
        out = [x for x in raw if isinstance(x, dict)]
        if out and len(out) == len(raw):
            return out, 0, 0
        if out:
            return out, 0, len(raw) - len(out)
        return [], 0, len(raw)
    return [], 0, 0


def enqueue_cards(entries, cycle, limit=3, cap=40):
    """把本轮新增的因子卡片放进 `self_improve` 的实现队列（D-130h）。

    背景（2026-11-03 实测）：知识库 2,267 张卡片里，只有 12 个名字最终被实现成因子
    （`agent/signals_custom` 854 个中的 0.5%），而 spec 里引用这些名字的次数是 **0**。
    卡片写完没人消费 ⇒ `learn` 等于装饰（单次 150s）。这里把"要实现的卡"显式交给
    `self_improve`（它有写码工具环与禁区守卫），实现成功后由它回写 `status=implemented`。
    """
    if not entries:
        return 0
    q = read_json(IMPLEMENT_QUEUE, [])
    if not isinstance(q, list):
        q = []
    have = {str(x.get("name")) for x in q if isinstance(x, dict)}
    n_added = 0
    added = []
    for e in list(entries)[:limit]:
        name = str(e.get("name") or "").strip()
        if not name or name in have:
            continue
        q.append({
            "name": name,
            "formula": e.get("formula", ""),
            "family": e.get("family", ""),
            "params": e.get("params") or [],
            "market_state": e.get("market_state", ""),
            "invalidation": e.get("invalidation", ""),
            "source_cycle": cycle,
            "status": "pending",
        })
        have.add(name)
        n_added += 1
        added.append(e)
    if added:
        try:
            import tickets_adapters as _ta
            if _ta.shadow_enabled():
                for _e in added:
                    _nm = str(_e.get("name") or "").strip()
                    if _nm:
                        _ta.shadow_factor(_nm, cycle, formula=_e.get("formula"),
                                          family=_e.get("family"), params=_e.get("params") or [],
                                          market_state=_e.get("market_state"),
                                          invalidation=_e.get("invalidation"), source_cycle=cycle)
        except Exception:  # noqa: BLE001 —— 影子双写失败不影响主流程
            pass
    pending = [x for x in q if not (isinstance(x, dict) and x.get("status") == "implemented")]
    done = [x for x in q if isinstance(x, dict) and x.get("status") == "implemented"][-5:]
    write_json_atomic(IMPLEMENT_QUEUE, pending[-cap:] + done)
    return n_added


def run(state: Dict[str, Any], ctx: str) -> Dict[str, Any]:
    topic = _pick_topic(state)
    if not topic:
        # D-130f：没有新方向就不挖——重复挖掘既烧生成预算又只产出被名字去重丢掉的卡片。
        return {
            "node": "learn",
            "next": "knowledge",
            "digest": "跳过：近期已研究过同主题（不重复挖掘，未消耗生成预算）",
            "added": [],
            "source": "skipped",
            "params_repaired": 0,
            "params_dropped": 0,
        }
    prompt = (
        f"你是量化因子中台研究员。当前研究主题：{topic}。\n"
        "方法论立场：构建适配 **Binance USDT-M 混合永续池（Crypto + TradFi 股票/ETF/大宗商品，5m/15m/1h/4h）** 的高质量量化因子卡片 (FactorCard)，兼顾 24/7 加密订单流/波动率相变与 TradFi 开盘跳空/日内持续性特征。\n"
        "每个因子必须具备清晰的数学/逻辑公式、明确的市场状态依赖 (market_state)、失效条件 (invalidation) 与先验方向。\n\n"
        "给出 3~4 个具体可实现为纯函数的因子卡片资产，每个条目包含：\n"
        "- name: 简短名称 (英文/拼音标识，如 Alpha101_006_v1)\n"
        "- family: 因子家族 (如 价量动量 / 订单流微观结构 / 波动率状态 / 均值反转)\n"
        "- formula: 数学或算子表达式 (如 ts_rank(close - ts_delay(close, 5), 10) / ts_std(close, 10))\n"
        "- idea: 原理与经济学生效逻辑\n"
        "- market_state: 适用市场状态 (trend_up, trend_down, vol_expand, vol_squeeze 中的一个或多个)\n"
        "- invalidation: 失效条件与对抗场景\n"
        "- factor_type: continuous | discrete | hybrid\n"
        "- direction_prior: 1 (正向) | -1 (反向) | 0 (双向)\n"
        "- data_dependency: 所需字段列表 (如 [\"closes\", \"highs\", \"lows\", \"volumes\", \"taker_delta\", \"cvd_norm\"])\n"
        "- suitable_timeframes: 适用周期列表 ([\"5m\", \"15m\", \"1h\"])\n"
        "- params: 参数列表，**必须是 JSON 数组**，元素为对象 "
        "[{\"name\":\"L\",\"default\":32,\"low\":8,\"high\":96,\"is_int\":true}]；"
        "无参数写 []（不要写成单个对象）\n"
        # 2026-11-07：进货入池要求——直接给可执行代码，由沙箱三道闸校验后入池。
        # 只要公式、不给代码，卡片就只能躺在库里（实测 2267 张仅 12 个被实现）。
        "- code: **可直接执行的完整 Python 代码**（字符串，换行用 \\n），只含一个函数：\n"
        "  `def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):`\n"
        "  · 纯函数：禁止 import、IO、网络、随机、时间；只能读 p 里的参数；\n"
        "  · **禁止未来数据**：循环到 i 时只能访问 <=i 的元素（不能用 i+1 或整体统计）；\n"
        "  · 返回与 len(closes) 等长的 list，元素只能是 -1 / 0 / 1；\n"
        "  · 所有参数都要从 p 读取，缺省值见 params 字段。\n"
        "- markets: [\"crypto\"]\n\n"
        "输出 JSON: {\"concepts\": [...]}"
    )

    concepts: Optional[List[Dict[str, Any]]] = None
    source = "llm"

    try:
        # 2026-11-07：卡片现在要带**可执行代码**（≈60~100 行/张），2200 装不下；
        # supervisor 档（180s 超时）比 worker 档（90s）更能容下 8k 输出。
        res = llm.chat_json([{"role": "user", "content": prompt}],
                            max_tokens=8000, tier="supervisor")
        if isinstance(res, dict):
            concepts = res.get("concepts") or res.get("factors") or res.get("strategies") or []
        concepts = [c for c in (concepts or []) if isinstance(c, dict) and c.get("name")]
        if not 1 <= len(concepts) <= 8:
            raise ValueError(f"bad count {len(concepts)}")
    except Exception:
        concepts, source = FALLBACK_FACTOR_CONCEPTS, "fallback"

    existing = _existing_names()
    added, skipped = [], 0
    new_entries = []
    into_pool, forge_failed = [], []
    params_repaired, params_dropped = 0, 0

    for c in concepts:
        c_name = str(c.get("name", "未命名")).strip()
        if _similar(c_name, existing):
            skipped += 1
            continue

        params, n_rep, n_drop = normalize_entry_params(c.get("params", []))
        params_repaired += n_rep
        params_dropped += n_drop

        # 封装标准 FactorCard 元数据契约
        factor_meta = {
            "asset_type": "factor_card",
            "factor_type": c.get("factor_type", "continuous"),
            "formula": str(c.get("formula") or c.get("idea", "")),
            "signal_ref": c.get("signal_ref"),
            "data_dependency": c.get("data_dependency", ["closes", "highs", "lows", "volumes"]),
            "suitable_timeframes": c.get("suitable_timeframes", ["5m", "15m", "1h"]),
            "status": "candidate",
            "direction_prior": int(c.get("direction_prior", 1)),
            "eval_profile": {
                "ic_mean": None,
                "rank_ic": None,
                "turnover": None,
                "quantile_spread": None,
            },
        }

        entry = {
            "name": c_name,
            "family": c.get("family", "未分类"),
            "idea": c.get("idea", ""),
            "market_state": c.get("market_state", "未标注"),
            "invalidation": c.get("invalidation", "未标注"),
            "factor_meta": factor_meta,
            "params": params,
            "code": str(c.get("code") or ""),
            "markets": ["crypto"],
            "topic": topic,
            "cycle": state.get("cycle", 1),
            "source": source,
            "at": now_iso(),
        }

        path = D_KNOWLEDGE_ENTRIES / f"c{state.get('cycle', 1):03d}-{slugify(entry['name'])}.json"
        write_json_atomic(path, entry)
        existing.append(c_name.lower())
        added.append(c_name)
        new_entries.append(entry)
        # 进货入池（业务线）：有可执行代码就过沙箱三道闸，过了直接进因子池。
        if entry.get("code"):
            _ok, _why = try_register_factor(entry)
            if _ok:
                into_pool.append(c_name)
            else:
                forge_failed.append("%s(%s)" % (c_name, str(_why)[:40]))

    # D-130h：把本轮新增卡片交给 self_improve 去实现（否则卡片写完没人消费）。
    queued = enqueue_cards(new_entries, state.get("cycle", 1))
    # 进货闭环：新因子必须进选择面，否则注册了也不会被选中。
    _sel = {"added": 0}
    if into_pool:
        _sel = refresh_selection_surface(into_pool, tf="15m")
    else:
        # 不进货时也要"消化库存"：分批把存量因子送进选择面（CEO 体检的结论：
        # 库存 849 但复用率 2.5% ⇒ 不缺、消化不足）。
        _sel = digest_selection_surface(limit=8)
    state["knowledge_count"] = len(existing)
    # D-098 铁律 10：params 被修正/丢弃**必须出现在 digest 里**，不许静默改数据。
    params_note = ""
    if params_repaired or params_dropped:
        params_note = (f"，params规整 {params_repaired} 处"
                       f"{'（对象→数组）' if params_repaired else ''}"
                       f"{'、丢弃非对象元素 ' + str(params_dropped) + ' 个' if params_dropped else ''}")
    return {
        "node": "learn",
        "next": "knowledge",
        "digest": (f"主题[{topic}] 沉淀{len(added)}个因子资产卡片({source})，跳过{skipped}个，"
                   f"进货入池{len(into_pool)}张/失败{len(forge_failed)}张，"
                   f"选择面新增{_sel.get('added', 0)}个，"
                   f"入实现队列{queued}张，因子知识库累计{state['knowledge_count']}条"
                   f"{params_note}: {', '.join((into_pool or added)[:5])}"),
        "added": added,
        "into_pool": into_pool,
        "forge_failed": forge_failed,
        "queued": queued,
        "source": source,
        "params_repaired": params_repaired,
        "params_dropped": params_dropped,
    }
