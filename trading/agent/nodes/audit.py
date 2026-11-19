"""D-004 supervisor 每日批量审计节点（低频、意图验收 + 因子池健康治理）。

分工制度（D-004）：worker 干批量活；supervisor 做正常 QA 与治理——
  1) 确定性安全轨检查：
     - 不碰禁区代码
     - 数据真实可信与标的合规性（PIT 当轮授权标的，真源 universe.select_for_cycle）
     - 成本口径真实 (2x taker)
     - 因子池健康与治理：低质量因子筛选 (|IC| < 0.005) 与高相关 (|rho| > 0.85) 因子去重治理
  2) supervisor LLM 对照价值观判 verdict + 下达 ceo_controls 与 ceo_orders
  3) 记录到 evolution/daily_audit.json
"""
import hashlib
import json
import logging
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from config import CRYPTO_TFS, D_BACKTESTS, D_EVOLUTION, FORBIDDEN_FILES
import ceo_controls
import factors
import llm
import notify
import population
import template_breaker
from state import read_json, today_str, write_json_atomic

log = logging.getLogger(__name__)

AUDIT_FILE = D_EVOLUTION / "daily_audit.json"
HOTFIX_FILE = D_EVOLUTION / "audit_hotfixes.json"
KEEP_AUDIT = 60
KEEP_HOTFIX = 50
RECENT_CYCLES = 4

HOTFIX_KEYWORDS = (
    "修复", "热修", "同步", "部署", "TypeError", "报错", "错误",
    "缺失", "不匹配", "bug", "Bug", "BUG", "回滚", "漏",
)


def _record(rec: Dict[str, Any]) -> None:
    recs = read_json(AUDIT_FILE, [])
    rec["at"] = today_str()
    recs.append(rec)
    write_json_atomic(AUDIT_FILE, recs[-KEEP_AUDIT:])


def _state_edge_recent(state: Dict[str, Any], top: int = 12) -> List[str]:
    """聚合最近回测携带的 state_edge。"""
    cyc = state.get("cycle", 1)
    agg: Dict[str, Dict[str, Any]] = {}
    for c in range(max(1, cyc - RECENT_CYCLES), cyc + 1):
        p = D_BACKTESTS / f"c{c:03d}" / "done.json"
        if not p.exists():
            continue
        for r in read_json(p, {}).get("results", []):
            se = r.get("state_edge") or {}
            if not se:
                continue
            for st, v in se.items():
                if not isinstance(v, dict) or not v.get("trades"):
                    continue
                d = agg.setdefault(st, {"trades": 0, "wins": 0, "pf_sum": 0.0, "avg_sum": 0.0, "occ": 0})
                d["trades"] += int(v.get("trades", 0))
                d["wins"] += int(round((v.get("win_rate") or 0) * int(v.get("trades", 0))))
                d["pf_sum"] += float(v.get("profit_factor") or 0)
                d["avg_sum"] += float(v.get("avg_trade") or 0)
                d["occ"] += 1
    lines = []
    for st, d in sorted(agg.items(), key=lambda kv: -kv[1]["trades"]):
        occ = max(1, d["occ"])
        lines.append(
            f"{st}: n={d['trades']} 胜率≈{d['wins']/max(1,d['trades']):.0%} "
            f"PF均≈{d['pf_sum']/occ:.2f} avg均≈{d['avg_sum']/occ:.4f}"
        )
    return lines[:top] if lines else ["（近几轮无 state_edge）"]


def _structure_stagnation(state: Dict[str, Any]) -> List[str]:
    """结构停滞审计视图（D-064）。

    原实现取**全时累计 top8**且不标时效 ⇒ 审计报告每天呈现同一批 2000 轮前的旧账
    （实测 108/107/96，距今 1799/2278/1946 轮），读者无从判断新鲜度。
    现按口径分两栏：**近窗口活跃**（门禁依据）与**历史累计·已封存**（仅背景），
    每条附 `N轮前`，让"陈旧"这件事本身可见。
    """
    lines = []
    tb = template_breaker.digest()
    if tb and "暂无" not in tb:
        lines.append("模板熔断台账:")
        lines.extend(f"  {x}" for x in tb.splitlines())

    st = state.get("structure_reject") or {}
    cyc = int(state.get("cycle", 0) or 0)
    active: List[Any] = []
    tomb: List[Any] = []
    for fam, v in st.items():
        if not isinstance(v, dict):
            continue
        n = int(v.get("count", 0) or 0)
        last = str(v.get("last_why", ""))[:80]
        last_cyc = int(v.get("last_cyc", 0) or 0)
        ago = (cyc - last_cyc) if (cyc and last_cyc) else None
        row = (n, str(fam), last, ago)
        if v.get("archived") is True:
            tomb.append(row)
        elif last_cyc > 0 and cyc > 0 and (cyc - last_cyc) <= 24:
            active.append(row)
        else:
            tomb.append(row)

    if active:
        lines.append("结构停滞·近24轮活跃（当前病灶，门禁依据）:")
        for n, fam, last, ago in sorted(active, key=lambda x: -x[0])[:8]:
            lines.append(f"  {fam} ×{n}（{ago}轮前）" + (f" {last}" if last else ""))
    if tomb:
        lines.append("结构停滞·历史累计（已封存/超窗口，仅背景，非当前战况；生成侧未停止）:")
        for n, fam, last, ago in sorted(tomb, key=lambda x: -x[0])[:6]:
            tail = "%s轮前" % ago if ago is not None else "无时间戳"
            lines.append(f"  {fam} ×{n}（{tail}）" + (f" {last}" if last else ""))
    if not active and not tomb:
        lines.append("（暂无结构停滞记录）")
    return lines



def _factor_pool_health_check(state: Dict[str, Any]) -> List[str]:
    """因子池健康度检查与高相关 (|rho| > 0.85) 去重治理检测。

    ⚠️ D-122（2026-10-01）：本函数此前把 `factor_eval.json` 的 `high_correlation_pairs`
    **原样取前 4 条**当作「因子池的共线性问题」报给 CEO。真机实测（2026-10-01 04:36 产物，
    `evolution/factor_eval.json`）：**32 对全部发生在已判 `dropped_redundant`/
    `dropped_inactive` 的因子之间，活跃池内部 0 对** ⇒ CEO 日报与告警据此下达了
    「每簇保留一个代表、组合层加同簇互斥与权重上限」等**指向已下线测试夹具**
    （`causal_test_plugin_v1~v8` 8 份克隆，占 32 对里的 28 对）的处置。
    ⇒ 修法是**按池成员身份分区 + 披露分母**，**不是加阈值**
    （AGENTS.md §1.2：不得拿拟合阈值当门禁；§9 #1：继续调门禁是错的方向）。

    同源第二处：`except Exception: pass` 把「读不到」渲染成「活跃因子 0 个、无共线对」
    ⇒ 改为 fail-loud 披露不可得（D-117：空 ≠ 读不到），且**不**把缺读数写成 0。
    """
    lines = []
    eval_file = D_EVOLUTION / "factor_eval.json"
    low_ic_factors = []
    high_corr_pairs = []          # (f1, f2, rho)：保留名字，渲染时才格式化
    active_names = set()
    off_names = set()
    active_factor_count = 0
    read_err = ""

    if not eval_file.exists():
        read_err = "factor_eval.json 不存在"
    else:
        try:
            eval_data = json.loads(eval_file.read_text(encoding="utf-8"))
            factors_list = []
            if isinstance(eval_data, list):
                factors_list = eval_data
            elif isinstance(eval_data, dict):
                # ⚠️ D-122：认识不出来的形状 ≠ 空的因子池。若上游把 `active_factors`
                # 改名，本函数会静默报「活跃因子 0 个」⇒ 一个键都没认出来就判不可得。
                _KNOWN = {"active_factors", "factors", "active_factor_count",
                          "evaluated_count", "high_correlation_pairs",
                          "redundant_pairs", "dropped_redundant", "dropped_inactive"}
                if not (_KNOWN & set(eval_data)):
                    raise ValueError("factor_eval.json 形状无法识别（已识别键: %s）"
                                     % sorted(eval_data)[:6])
                factors_list = eval_data.get("active_factors") or eval_data.get("factors") or []
                high_corr = eval_data.get("high_correlation_pairs") or eval_data.get("redundant_pairs") or []
                for p in high_corr:
                    if isinstance(p, dict):
                        f1 = p.get("f1") or p.get("factor_a")
                        f2 = p.get("f2") or p.get("factor_b")
                        rho = p.get("rho", 0.0) or p.get("correlation", 0.0)
                        if f1 and f2:
                            high_corr_pairs.append((str(f1), str(f2), float(rho)))
                    elif isinstance(p, (list, tuple)) and len(p) >= 3:
                        high_corr_pairs.append((str(p[0]), str(p[1]), float(p[2])))
                for key in ("dropped_redundant", "dropped_inactive"):
                    for x in (eval_data.get(key) or []):
                        if isinstance(x, dict):
                            nm = x.get("factor") or x.get("name")
                            if nm:
                                off_names.add(str(nm))

            active_factor_count = len(factors_list)
            for ev in factors_list:
                if isinstance(ev, dict):
                    fname = ev.get("factor") or ev.get("name", "?")
                    active_names.add(str(fname))
                    ic = float(ev.get("ic", 0.0) or 0.0)
                    rank_ic = float(ev.get("rank_ic", 0.0) or 0.0)
                    if abs(ic) < 0.005 and abs(rank_ic) < 0.005:
                        low_ic_factors.append(f"{fname}(IC={ic:.3f},RankIC={rank_ic:.3f})")
        except Exception as e:  # noqa: BLE001 —— 读不到 ≠ 读到了空（D-117）
            read_err = "%s: %s" % (type(e).__name__, e)
            log.warning("[FACTOR-POOL-READ-FAIL] factor_eval 不可判(%s): %s", read_err, eval_file)

    if read_err:
        # 方向=D-117：**读不到只披露**，绝不渲染成「池空了」/「无高相关对」。
        lines.append("🚨 因子池监控不可得: %s —— 本栏无读数（既不是「活跃因子 0 个」，"
                     "也不是「无高相关对」）" % read_err)
        return lines

    # 读取 CEO 控制面当前暂停因子
    paused_f = ceo_controls.load_controls().get("factor_paused") or []
    lines.append(f"因子池监控: 在册活跃因子≈{active_factor_count}个, 当前已暂停因子{len(paused_f)}个 ({', '.join(paused_f[:5]) if paused_f else '无'})")
    if low_ic_factors:
        lines.append(f"低信息系数预警: {', '.join(low_ic_factors[:4])}")
    if high_corr_pairs:
        in_pool, off_pool, unknown = [], [], []
        for p in high_corr_pairs:
            if p[0] in active_names and p[1] in active_names:
                in_pool.append(p)
            elif p[0] in off_names or p[1] in off_names:
                off_pool.append(p)
            else:
                unknown.append(p)

        def _fmt(ps: List[Tuple[str, str, float]]) -> str:
            return "; ".join("%s ↔ %s (|rho|=%.3f>0.85)" % (a, b, r) for a, b, r in ps[:4])

        if in_pool:
            lines.append(f"高相关共线性对·活跃池内 {len(in_pool)} 对 (|rho|>0.85): {_fmt(in_pool)}"
                         f" (建议去重/暂停次优因子)")
        if off_pool:
            lines.append(f"高相关共线性对·涉及已下线因子 {len(off_pool)} 对"
                         f"（冗余/低活跃下线时已处置，活跃池内 {len(in_pool)} 对）"
                         f" —— 不对已下线因子重复下达去重/暂停处置")
        if unknown:
            lines.append(f"⚠ 高相关共线性对·口径不明 {len(unknown)} 对：涉及的因子既不在活跃池、"
                         f"也不在已下线两桶，无法判定是否需要处置: {_fmt(unknown)}")

    return lines


def _symbol_compliance_check(state: Dict[str, Any]) -> List[str]:
    """标的授权审计（D-055 同源化，2026-09-23 Q049 根修）。

    回测按**当轮**授权集 universe.select_for_cycle(c) 核算（与 spec 生成、
    backtest 门控同一真源）；种群按 PIT 排程并集 universe.legal_symbols()
    核算（population 条目无 cycle 字段，取最宽授权面）。宇宙不可得 = 审计
    不可判，fail-loud 报行，不静默放行。

    原实现硬编码“仅 BTCUSDT”：在 UNIVERSE_MODE=PIT（2026-09-19 drop-in 翻闸）
    下与授权真源背离，2026-09-19~09-23 连续 5 天每日误报（偏离计数
    90/83/146/139/137，alarm 两条破坏性处置建议即源于此）。
    """
    import universe as _universe  # 函数内导入：与 backtest/strategy 同口径，避免模块级顺序依赖
    violations = []
    cyc = state.get("cycle", 1)
    auth_by_cycle = {}
    for c in range(max(1, cyc - RECENT_CYCLES), cyc + 1):
        try:
            auth_by_cycle[c] = set(_universe.select_for_cycle(int(c)))
        except Exception as e:  # noqa: BLE001 —— 宇宙不可得 = 审计不可判
            violations.append(f"c{c} 授权集不可得，无法判定标的合规"
                              f"({type(e).__name__}): {e}")
    for c, authorized in sorted(auth_by_cycle.items()):
        p = D_BACKTESTS / f"c{c:03d}" / "done.json"
        if not p.exists():
            continue
        for r in read_json(p, {}).get("results", []):
            sym = r.get("symbol")
            if sym and "error" not in r and sym not in authorized:
                violations.append(
                    f"c{c} 发现未授权标的回测: {r.get('template')}@{sym}"
                    f"（当轮授权 {sorted(authorized)}）")
    try:
        legal = set(_universe.legal_symbols())
    except Exception as e:  # noqa: BLE001
        legal = None
        violations.append(f"排程并集不可得，种群标的合规无法判定"
                          f"({type(e).__name__}): {e}")
    if legal is not None:
        for e_ in population.load():
            sym = (e_.get("spec") or {}).get("symbol")
            if sym and sym not in legal:
                violations.append(f"种群中发现排程外标的: {e_.get('key')}")

    if violations:
        return ([f"标的违规警报: 发现 {len(violations)} 处未授权标的"
                 f"（真源 select_for_cycle/legal_symbols）"] + violations[:3])
    return ["标的合规性: 100% 均在当轮授权标的内（PIT 真源 select_for_cycle）"]


def _write_directives(report: Dict[str, Any]) -> None:
    """审计层(CEO)将建议写成硬指令。"""
    path = D_EVOLUTION / "audit_directives.json"
    recs = read_json(path, [])
    recs.append({
        "cycle": report.get("cycle"),
        "at": today_str(),
        "verdict": report.get("verdict"),
        "recommendations": report.get("recommendations") or [],
        "observations": report.get("observations") or [],
    })
    write_json_atomic(path, recs[-20:])


def _write_hotfixes(report: Dict[str, Any]) -> None:
    recs = read_json(HOTFIX_FILE, [])
    existing = {
        str(r.get("task", "")).strip()
        for r in recs if r.get("status") == "pending"
    }
    for rec in (report.get("recommendations") or []):
        text = str(rec).strip()
        if not text:
            continue
        if not any(kw in text for kw in HOTFIX_KEYWORDS):
            continue
        if text in existing:
            continue
        tid = hashlib.md5(text.encode("utf-8")).hexdigest()[:12]
        recs.append({
            "id": f"h{report.get('cycle', '?')}-{tid}",
            "cycle": report.get("cycle"),
            "at": today_str(),
            "task": text,
            "status": "pending",
            "source": "audit",
        })
        existing.add(text)
    write_json_atomic(HOTFIX_FILE, recs[-KEEP_HOTFIX:])


def _has_pending_hotfixes() -> bool:
    return any(r.get("status") == "pending" for r in read_json(HOTFIX_FILE, []))


def _save_ceo_orders(report: Dict[str, Any], orders: Any) -> bool:
    if not isinstance(orders, list):
        return False
    existing = {r.get("id") for r in ceo_controls.load_orders()}
    new_orders = []
    for i, o in enumerate(orders):
        if not isinstance(o, dict) or not o.get("task"):
            continue
        tid = hashlib.md5(str(o["task"]).encode("utf-8")).hexdigest()[:10]
        oid = f"c{report.get('cycle', '?')}-{i}-{tid}"
        if oid in existing:
            continue
        existing.add(oid)
        new_orders.append({
            "id": oid,
            "cycle": report.get("cycle"),
            "at": today_str(),
            "task": str(o["task"])[:300],
            "priority": str(o.get("priority", "normal"))[:20],
            "status": "pending",
            "source": "ceo",
        })
    if new_orders:
        ceo_controls.save_orders(ceo_controls.load_orders() + new_orders)
    return bool(new_orders)


def _forbidden_events() -> List[str]:
    """禁区触碰检测（2026-09-15 修复：查 changed 不查 why）。

    旧实现是 why 字段子串匹配"禁区"，后果有二（c1703 实测）：
    1) 把 2026-09-09 的 self_rollback 文案（c1096/c1116，changed=None）
       当成本周期越权上报；
    2) 尾 50 窗口抖动：同一文件多两次追加，结果 1 条变 0 条。
    新实现只认 changed 里的文件名命中 FORBIDDEN_FILES 基名。
    changed 由 self_improve 写（md5 差集取 basename）；rollback/回滚类记录
    changed 为空/None 时不计入 —— 若未来回滚也需留痕，应由写口补
    changed，而非由读口猜 why。
    """
    forbidden = {os.path.basename(str(f)) for f in (FORBIDDEN_FILES or [])}
    events = []
    for path in (D_EVOLUTION / "self_evolution.json", D_EVOLUTION / "audit.json"):
        for r in read_json(path, [])[-50:]:
            ch = r.get("changed") or []
            if isinstance(ch, str):
                ch = [ch]
            hit = [c for c in ch if os.path.basename(str(c)) in forbidden]
            if hit:
                events.append(
                    "%s c%s %s 改动禁区文件: %s"
                    % (path.name, r.get("cycle"), r.get("action"), ",".join(hit)))
    return events[:5]


def _recent_tf_violations(state: Dict[str, Any]) -> List[str]:
    cyc = state.get("cycle", 1)
    viol, seen = [], set()
    for c in range(max(1, cyc - RECENT_CYCLES), cyc + 1):
        for d in (D_BACKTESTS / f"c{c:03d}", D_BACKTESTS / f"c{c:03d}-opt",
                  D_BACKTESTS / f"c{c:03d}-ctrl"):
            for fname in ("done.json", "optimized.json", "controlled.json"):
                p = d / fname
                if not p.exists():
                    continue
                data = read_json(p, {})
                rows = data.get("results", []) if isinstance(data, dict) else data
                for r in rows:
                    tf = r.get("tf")
                    if r.get("error") is None and tf is not None and tf not in CRYPTO_TFS:
                        k = f"c{c}: {r.get('template')}@{r.get('symbol')}@{tf}"
                        if k not in seen:
                            seen.add(k)
                            viol.append(k)
    return viol[:5]


def _extreme_metric_redflags() -> List[str]:
    from config import RED_FLAG_METRICS
    flags = []
    for e in population.load():
        m = e.get("metrics") or {}
        s = abs(float(m.get("is_sharpe") or 0))
        pf = float(m.get("profit_factor") or 0)
        if s > RED_FLAG_METRICS["sharpe_abs"] or pf > RED_FLAG_METRICS["profit_factor"]:
            flags.append(f"{e['key'][:60]} |Sharpe|={s:.2f} PF={pf:.2f}")
    return flags[:5]


def _validated_picture(pop: List[Dict[str, Any]]) -> List[str]:
    lines = []
    for e in population.validated(pop):
        m = e.get("metrics") or {}
        cost = m.get("cost_oos_ratio")
        cost_s = f"成本应力剩{cost:.0%}" if cost is not None else "未测成本"
        exc = m.get("excess_sharpe")
        exc_s = f"超额S={exc:.2f}" if exc is not None else "超额S=?"
        lines.append(f"{e['key']} | 胜率{m.get('win_rate', 0):.0%} 盈亏比{m.get('profit_factor')} "
                     f"换手{m.get('trades_per_year', 0):.0f}单/年 | {cost_s} | {exc_s}")
    return lines


def _instrument_staleness_check() -> List[str]:
    """验收仪器有效性检查（2026-09-12 新增）。

    ## 为什么放进每日审计

    本项目反复出现「**仪器静默失效**」：验证工具不再有效却无人察觉，
    而其（尤其否决性的）结论会被当成事实 —— `positive_control` 写于 F1 之前，
    标定失效后仍给出"管线坏死"的**假阳**，把我引向调门禁的错误方向。

    ⇒ 把"仪器是否还配得上被信任"变成**每日可见的治理项**：
    依赖指纹与上次验收不一致 ⇒ `STALE`（需重新验收）；从未验收 ⇒ `UNVERIFIED`。
    """
    try:
        import instrument_registry as ir
        rows = ir.status()
    except Exception as _e:  # noqa: BLE001 —— 清单不可得不应阻塞审计
        return ["验收仪器清单不可用：%s" % type(_e).__name__]
    out: List[str] = []
    for r in rows:
        if r["state"] == "STALE":
            out.append("⚠ 仪器 %s **需重新验收**：自上次验收已变更 %s"
                       % (r["name"], ", ".join(r["changed_deps"]) or "?"))
        elif r["state"] == "UNVERIFIED":
            out.append("· 仪器 %s 从未验收（既往结论不得引用为证据）" % r["name"])
    n_ok = sum(1 for r in rows if r["state"] == "VERIFIED")
    out.append("已验收且依赖未变：%d/%d" % (n_ok, len(rows)))
    return out


def _lookahead_audit_check() -> List[str]:
    """前视审计（`audit_lookahead`）：引擎**零前视**性质的机械验证。

    ## 为什么本轮才接上

    该脚本此前**从未被运行过**，原因很具体：它是**模块级可执行**（无 `if __name__
    == "__main__"` 守卫），因此
      · 不能 `import`（导入即执行整段审计、且可能 `sys.exit(1)`）⇒ 没有任何模块调用它；
      · 于是它成了"孤儿清单"里的一员，而它的结论**一直是未知数**。
    2026-09-12 直接以脚本方式运行，**13 项全部通过**，其中包括
    **T9a/T9b：对全部 853 个插件因子做前视索引扫描，全部干净** ——
    这是本项目最重要的反过拟合验证之一，却被闲置至今。
    ⚠️ D-122（2026-10-01）：「853」是**那一轮的历史读数**，不是本函数的属性；
    插件目录会增删（真机实测 2026-10-01 为 854 个 `.py`），故扫描数**每轮由
    `audit_lookahead.py` 实测并在下面那行带出**，本 docstring 与汇总行都**不得**再写死。

    ## 实现

    以**子进程**运行并读退出码（不可 import，理由同上）。失败绝不阻塞审计节点。
    """
    import subprocess
    # audit.py 位于 trading/agent/nodes/ ⇒ agent 目录 = 上两级
    _agent_dir = Path(__file__).resolve().parent.parent
    try:
        p = subprocess.run(
            [sys.executable, str(_agent_dir / "audit_lookahead.py")],
            cwd=str(_agent_dir.parent), capture_output=True, text=True,
            timeout=600)
    except Exception as _e:  # noqa: BLE001 —— 审计跑不起来不应阻塞节点
        return ["前视审计无法执行：%s" % type(_e).__name__]
    out = (p.stdout or "") + (p.stderr or "")
    fails = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("❌")]
    t9a = next((ln.strip() for ln in out.splitlines()
                if "T9a" in ln or "T9b" in ln), "")
    if p.returncode == 0 and not fails:
        # ⚠️ D-122（2026-10-01）：原实现硬编码 "853 因子扫描"（2026-09-12 的插件数），
        # 而**同一条日报下一行**就挂着 T9a 实测的「覆盖 854 个因子」⇒ 同一段自相矛盾，
        # 且硬写的活数字必然随插件增删漂移（AGENTS.md §1.2 / D-071：不得让判据与真读数脱节）。
        # ⇒ 因子扫描数**只从本轮 T9a 实测行取**；取不到就不写数（不许回落到任何陈旧常量）。
        n_scan = ""
        if t9a:
            m = re.search(r"覆盖\s*(\d+)\s*个因子", t9a)
            if m:
                n_scan = " / %s 因子扫描" % m.group(1)
        res = ["✅ 前视审计全部通过（零前视 / 因果性 / 截断口径%s）" % n_scan]
    else:
        res = ["🚨 前视审计未通过（exit=%s，失败项 %d 条）—— **引擎可能引入前视**"
               % (p.returncode, len(fails))]
        res += fails[:5]
    if t9a:
        res.append("　" + t9a)
    return res


def _canary_check() -> List[str]:
    """对抗性金丝雀（`canary.run_canary_suite`）：门禁被人为削弱/短路时能否自曝。

    ## 为什么接进每日审计

    canary 此前从未接线（孤儿清单 ★P0 处置计划要求"接入 audit 节点每日自检"）。
    它与前视审计互补：前视审计验证"引擎没有作弊"，金丝雀验证"门禁还能抓作弊"。

    ## 实现

    直接调用 `run_canary_suite()`（模块有 `__main__` 守卫，可安全 import）。
    任何异常只记告警，绝不阻塞审计节点。

    ⚠️ D-122（2026-10-01）：本函数原样把 `sensitivity`/`specificity` 两个**点估计**
    印在 ✅ 里、不带分母。真机实测该值为 **1.0 / 1.0，而干净金丝雀只有 4 只**
    ⇒ 2026-10-02 CEO 告警把它读成「门禁自曝能力正常」。4 只样本上「特异度 1.0」
    的分辨率只有 1/4，点估计**不构成门禁有效性的证明**。
    ⇒ 修法是**把分母与分辨率印在同一行**；**不**改 ✅/⚠️/🚨 判定、不动 canary 门禁本身
    （小样本不是缺陷，改成告警即 D-112 刷屏）。
    """
    try:
        import canary
        r = canary.run_canary_suite()
    except Exception as _e:  # noqa: BLE001
        return ["金丝雀自检无法执行：%s" % type(_e).__name__]
    if r.get("incident"):
        return ["🚨 金丝雀事故：前视金丝雀逃脱门禁 → %s"
                % ", ".join(r.get("escaped_leaks", []))]
    if r.get("noisy_gate"):
        return ["⚠️ 金丝雀噪声化：干净金丝雀被误杀 → %s"
                % ", ".join(r.get("false_positives", []))]
    n_leak = int(r.get("leak_canaries", 0) or 0)
    n_clean = int(r.get("clean_canaries", 0) or 0)
    return ["✅ 金丝雀自检通过（灵敏度 %s（%d 只前视金丝雀）/ 特异度 %s（%d 只干净金丝雀））"
            "　—— 两者均为点估计、分辨率 1/%d 与 1/%d ⇒ 小样本下不构成「门禁有效」的证明"
            % (r.get("sensitivity"), n_leak, r.get("specificity"), n_clean,
               max(n_leak, 1), max(n_clean, 1))]


def run(state: Dict[str, Any], ctx: str) -> Dict[str, Any]:
    if state.get("last_audit_date") == today_str():
        return {"node": "audit", "next": "strategy", "digest": "每日审计今日已完成,跳过"}
    cyc = state.get("cycle", 1)

    # 1. 确定性检查
    forbidden = _forbidden_events()
    tf_viol = _recent_tf_violations(state)
    vpic = _validated_picture(population.load())
    fact_top = factors.summary(factors.load(), top=3)
    sym_check = _symbol_compliance_check(state)
    factor_health = _factor_pool_health_check(state)
    instrument_check = _instrument_staleness_check()
    lookahead_check = _lookahead_audit_check()
    canary_check = _canary_check()

    checks = {
        "禁区触碰": forbidden,
        "标的合规性": sym_check,
        "禁区周期(>=1d)混入回测": tf_viol,
        "已验证策略": vpic,
        "因子池健康与治理": factor_health,
        "验收仪器有效性": instrument_check,
        "前视审计(零前视/因果性)": lookahead_check,
        "金丝雀(门禁削弱自曝)": canary_check,
        "极端指标红旗(D-009)": _extreme_metric_redflags(),
        "结构停滞/模板熔断": _structure_stagnation(state),
        "state_edge分状态期望": _state_edge_recent(state),
    }

    actions = read_json(D_EVOLUTION / "audit.json", [])[-12:]
    action_lines = [f"c{r.get('cycle')} {r.get('action')} {r.get('key', '')} {str(r.get('why', ''))[:60]}"
                    for r in actions]
    self_evo = read_json(D_EVOLUTION / "self_evolution.json", [])[-6:]
    self_lines = [f"c{r.get('cycle')} {r.get('action')} "
                  f"{','.join(r.get('changed', [])) or str(r.get('why', ''))[:60]}"
                  for r in self_evo]

    report: Dict[str, Any] = {
        "cycle": cyc, "checks": checks, "actions": action_lines,
        "self_evolution": self_lines, "factors_top": fact_top,
        "verdict": "pass", "value_violations": [], "observations": [],
        "recommendations": [],
    }
    source = "deterministic"

    # 2. supervisor 意图验收与因子池治理下发（接入豆包宏观搜索与全网流动性情报）
    macro_intel: Dict[str, Any] = {}
    try:
        macro_intel = llm.search_macro("BTCUSDT日内微观与宏观流动性研判")
        report["macro_intel"] = macro_intel
    except Exception as e:
        log.warning("CEO 获取豆包宏观搜索情报异常(降级): %s", e)

    prompt = (
        "你是交易研究系统的 supervisor（QA 负责人与量化治理 CEO）。\n"
        "做每日一次的低频批量审计与因子池健康治理：\n"
        "【价值观与硬边界】\n"
        "- 标的授权口径（D-055 同源）：PIT 排程轮转授权，单一真源 universe.select_for_cycle；"
        "确定性检查「标的合规性」已按当轮授权集硬算，只有它列出的才算违规，"
        "勿把授权轮转当作违规扩张。\n"
        "- 因子中台治理：审查因子池健康度，对低质量 (|IC| < 0.005) 或高相关 (|rho| > 0.85) 因子执行暂停/去重治理。\n"
        "- 组合策略优先：优先推进多因子合成 (factor_combo)，杜绝单指标裸冲。\n"
        "- 真实成本底线：2x taker 费率与滑点应力测试。\n\n"
        "【豆包联网搜索与宏观流动性情报】\n"
        + json.dumps(macro_intel, ensure_ascii=False, indent=1) +
        "\n\n【确定性检查（机器硬算）】\n"
        + json.dumps(checks, ensure_ascii=False, indent=1) +
        "\n\n【近24小时系统账本】\n进化动作:\n" + "\n".join(action_lines) +
        f"\n因子top: {fact_top}\n\n"
        "输出 JSON: {\"verdict\":\"pass|review|alarm\","
        "\"value_violations\":[\"偏离记录\"],"
        "\"observations\":[\"因子池与组合观察\"],"
        "\"recommendations\":[\"下一步因子挖掘与组合建议\"],"
        "\"ceo_controls\":{\"focus_symbols\":[\"BTCUSDT\"],\"factor_paused\":[],\"paused\":[],\"exploration_notes\":[\"推进BTCUSDT 15m factor_combo实验\"]},"
        "\"ceo_orders\":[{\"task\":\"给执行总监的具体因子/组合命令\",\"priority\":\"high|normal\"}]}"
    )

    try:
        out = llm.chat_json([{"role": "user", "content": prompt}], max_tokens=1200,
                             tier="supervisor", reasoning="brief")
        if isinstance(out, dict):
            report["verdict"] = str(out.get("verdict") or "pass")[:12]
            report["value_violations"] = [str(x)[:200] for x in out.get("value_violations", [])][:5]
            report["observations"] = [str(x)[:200] for x in out.get("observations", [])][:5]
            report["recommendations"] = [str(x)[:200] for x in out.get("recommendations", [])][:4]
            cc = out.get("ceo_controls")
            if isinstance(cc, dict):
                cc["focus_symbols"] = ["BTCUSDT"]
                # 2026-09-15 修2：系统级熔断措辞收敛 —— 只有 gated_controls()
                # 认识的键才允许写入 paused，LLM 的自由发挥在此被过滤。
                # 原因见 ceo_controls.gated_controls() 注释：此前 "self_evolution_write"
                # 等措辞写入后零个执行点，自以为有熔断实则空文（c1703 实测）。
                cc["paused"] = ceo_controls.gated_controls(
                    cc.get("paused") or [])
                cc.setdefault("factor_paused", [])
                cc.setdefault("exploration_notes", [])
                if macro_intel:
                    cc["macro_intel"] = macro_intel
                cc["updated_by"] = "audit"
                cc["updated_at"] = today_str()
                ceo_controls.save_controls(cc)
                report["ceo_controls"] = cc
            if _save_ceo_orders(report, out.get("ceo_orders")):
                report["ceo_orders"] = out.get("ceo_orders")
            source = "supervisor"
    except Exception as _e:
        # 2026-09-13 审计修复（R4 静默降级）：LLM 不可用时不得伪装成完整审计——
        # verdict 保持确定性结论，但必须显式标注来源与缺失，使下游可观测
        source = "deterministic+llm_unavailable"
        report["verdict"] = "pass"
        report["observations"] = (report.get("observations") or [])[:5] + [
            "⚠ LLM 验收官不可用，本轮仅含确定性检查结果（无意图验收/无 ceo_orders）"]
        report["recommendations"] = (report.get("recommendations") or [])[:4] + [
            "LLM 验收官上一轮不可用，请检查 LLM 通道"]
        log.warning("audit LLM 验收失败(降级为确定性结论): %s: %s", type(_e).__name__, _e)

    # 3. 落账与通知
    _record({k: report[k] for k in ("cycle", "checks", "verdict",
                                    "value_violations", "observations",
                                    "recommendations")})
    _write_directives(report)
    _write_hotfixes(report)

    def _fmt_audit_msg(level: str) -> str:
        ck = report.get("checks") or {}
        head = (f"📋 每日审计 {level} | cycle {cyc} | PIT授权标的合规 | "
                f"禁区{len(ck.get('禁区触碰', []))}/已验证{len(ck.get('已验证策略', []))}")
        obs = [f"· {o}" for o in (report.get("observations") or [])[:3]]
        recs = [f"▶ {r}" for r in (report.get("recommendations") or [])[:2]]
        body = "\n".join(obs + recs) or "（无明细）"
        return f"{head}\n{body}"[:3800]

    if report["verdict"] == "alarm":
        notify.alert_error(_fmt_audit_msg("alarm"))
    elif report["verdict"] == "review":
        notify.send(_fmt_audit_msg("review"), silent=True)

    if report["recommendations"]:
        lessons = read_json(D_EVOLUTION / "lessons.json", [])
        lessons.extend({"text": f"审计治理建议: {r}"} for r in report["recommendations"][:2])
        write_json_atomic(D_EVOLUTION / "lessons.json", lessons[-60:])

    state["last_audit_date"] = today_str()
    hotfix_next = "self_improve" if _has_pending_hotfixes() else "strategy"
    pending_hotfix = len([r for r in read_json(HOTFIX_FILE, []) if r.get("status") == "pending"])

    return {
        "node": "audit",
        "next": hotfix_next,
        "digest": f"每日审计完成(verdict={report['verdict']}, 标的=PIT授权, 因子治理已同步) → {AUDIT_FILE.name}; 热修待执行{pending_hotfix}",
    }
