"""D-064 观测口径单一真源（stats layer）。

**为什么存在**（事故链实证 2026-09-25 → 09-27）：
同一份事实（终审拒因 / 结构停滞 / token 账本）被 **7 个消费端各自实现读取**，
每修一个，其余 N-1 个继续说不同的谎：

  · D-063 改了 notify.py 的告警面 → 日报仍报 108/107/96（2000 轮前的历史累计）；
  · daily_report 读 `controlled.json` 的 `reason` 键 → **该键从不存在**
    （control.py 写的是 `why`）⇒ 47/47 候选恒为"未通过"，细分拒因全靠 LLM 编；
  · 早报把 control 节点的"邻点稳健性对照"（verdict=overfit）讲成**终审判决**——
    张冠李戴，两者是完全不同的门。

本模块是**唯一**允许实现这些口径的地方。消费端只许调用，不得自建判据。
契约由 tests/test_stats_contract.py 机械锁死（新增第二份实现即红）。

口径三分（喂 LLM 前就消除歧义，不指望 LLM 自觉）：
  1. `active_stagnation()` —— 近窗口**活跃**停滞（接 D-063 墓碑 + 24h 滚动）
  2. `tombstoned_families()` —— 历史累计 + 已墓碑（**仅供审计引用，不得当战况**）
  3. `candidate_outcomes_24h()` —— control 对照结论（**不是终审**），字段语义写死
"""
import json
import logging
import time
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger("stats")

ROLLING_WINDOW = 24          # 与 notify.format_stagnation_banner 同口径
STUCK_THRESHOLD = 3          # 被拒次数达此值才算"停滞结构"
HISTORY_HINT_MAX = 6         # 历史累计摘要最多列几条


# ---------------------------------------------------------------------------
# 1. 结构停滞（单一判据：委托 notify，接墓碑 + 滚动窗口）
# ---------------------------------------------------------------------------
def _norm_ledger(structure_reject: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """把 structure_reject 台账归一成 `{fam: {count, last_cyc, last_why, ...}}`。

    为什么需要（实测 2026-09-27：428 条 = **379 dict + 49 int**）：
    `evolve.py:206-212` 的写入端会把非 dict 旧值归一为 dict 并**必写 `last_cyc`**，
    但历史遗留的 49 条 int 值仍在台账里。`notify.filter_active_stagnation` 按 dict
    取键，遇 int 会抛异常；`stats.active_stagnation` 初版用 `except: return []`
    吞掉 —— 那正是本模块要治的病（**静默退化 = 数据说谎而无痕迹**）。

    归一后这些条目变成 `count=N, last_cyc=0`，被"无有效 last_cyc 不可证活跃"
    规则**显式排除**——是明确决策而非崩溃，且 `explain_stagnation_exclusions`
    可把它们的原因报出来（可观测）。
    """
    out: Dict[str, Dict[str, Any]] = {}
    for fam, v in (structure_reject or {}).items():
        if isinstance(v, dict):
            out[fam] = v
        else:
            try:
                out[fam] = {"count": int(v or 0), "last_cyc": 0, "last_why": ""}
            except (TypeError, ValueError):
                out[fam] = {"count": 0, "last_cyc": 0, "last_why": ""}
    return out


def active_stagnation(state: Dict[str, Any], limit: int = 3) -> List[Tuple[str, int]]:
    """近窗口**活跃**的结构停滞 [(fam, count), ...]。

    真源实现在 notify.filter_active_stagnation（D-063 建立的单一判据：
    墓碑排除 + 无 last_cyc 排除 + 24 轮滚动 + banned 排除）。
    本函数**只做委托 + 台账归一**，不复制判据——复制即第二份真源。
    """
    try:
        import notify
    except Exception as e:  # noqa: BLE001
        # D-110：本函数归一后交给 notify；notify 不可导入 ⇒ 结构停滞这一栏
        # **读不出来**，而返回 [] 在消费面读起来就是「无停滞」（静默说谎）。
        log.warning("[STATS-DEGRADED] source=import_notify err=%s: %s "
                    "action=empty_active_stagnation", type(e).__name__, e)
        return []
    try:
        import template_breaker
        banned = template_breaker.banned_templates()
    except Exception as e:  # noqa: BLE001
        # ⚠️ 方向与 `population.py:702` **相反**，故这里不 fail-closed：
        # banned 读不到 ⇒ 熔断族会被算进「活跃停滞」⇒ 报**多**、不报少
        # （多报警是安全方向）。同族的 `population.py:702` 关系到生成面要不要
        # 继续烧试次，那里读不到必须按「全熔断」处理——两处不可互相照抄。
        log.warning("[STATS-DEGRADED] source=template_breaker.banned_templates "
                    "err=%s: %s action=empty_banned_set", type(e).__name__, e)
        banned = set()
    sr = _norm_ledger((state or {}).get("structure_reject") or {})
    cyc = int((state or {}).get("cycle", 0) or 0)
    try:
        return notify.filter_active_stagnation(
            sr, current_cycle=cyc, rolling_window=ROLLING_WINDOW,
            banned_set=banned)[:limit]
    except Exception as e:  # noqa: BLE001
        log.warning("[STATS-DEGRADED] source=notify.filter_active_stagnation err=%s: %s "
                    "action=empty_active_stagnation", type(e).__name__, e)
        return []



def tombstoned_families(state: Dict[str, Any], limit: int = HISTORY_HINT_MAX
                        ) -> List[Dict[str, Any]]:
    """历史累计 + 已墓碑的失败族群（**历史累计值，非 24h**）。

    用途：让观测面能诚实地说"这些族历史上各被拒 N 次，**已封存/已淡出告警视野**"，
    而不是把它们当成今天的战况。

    ⚠️ 口径（D-092）："已封存"**只表示告警/报告/门禁视野的移出**，
    **墓碑本身在生成侧从未停止**；⚠️ **D-096**：原文「机械停止只有 `population.py:701`」是**错引**（该行位于
    `purge_unhealthy_entries`（`population.py:676`）内，该函数在 `agent/` 内**零调用点`）——活的门是 `nodes/strategy.py:154 _normalize`。
    本函数原文写「已停止继演化」是错的，已更正。
    """
    out: List[Dict[str, Any]] = []
    sr = (state or {}).get("structure_reject") or {}
    for fam, v in sr.items():
        if not isinstance(v, dict) or v.get("archived") is not True:
            continue
        out.append({
            "family": fam,
            "count_alltime": int(v.get("count", 0) or 0),
            "last_cyc": v.get("last_cyc"),
            "archived_at_cyc": v.get("archived_at_cyc"),
            "why": str(v.get("last_why", ""))[:120],
        })
    out.sort(key=lambda x: -int(x.get("count_alltime", 0) or 0))
    return out[:limit]


# ---------------------------------------------------------------------------
# 2. 候选结论 24h（**control 对照**，不是终审）
# ---------------------------------------------------------------------------
#: verdict 语义（D-064 钉死）——来自 nodes/control.py 的邻点稳健性对照，
#: **与终审门（evolve_gate：锁定集/DSR/频次）完全无关**。
VERDICT_SEMANTICS = {
    "pass": "邻点稳健性对照通过（≥50% 邻点保持适应度）——非终审放行",
    "overfit": "邻点稳健性对照判刀锋过拟合（<50%）——非终审否决",
    "insufficient": "对照样本不足，无法做相对稳健性检验",
}


def candidate_outcomes_24h(state: Optional[Dict[str, Any]] = None,
                           backtests_dir=None,
                           ) -> Dict[str, Any]:
    """近 24h 候选的 **control 对照** 结论（明确标注非终审）。

    D-064 修掉的断链：`daily_report.py` 读 `item.get("reason")`，而
    `nodes/control.py` 落盘用的是 **`why` 键** —— 该键从不存在，于是
    24h 内 48 个候选 **100% 落进 `{"未通过": 48}`**，细分拒因全靠 LLM 编。
    此处按真源键 `why` 采集，并保留 verdict 三态原样。

    返回：
      {
        "cycles": int, "candidates": int,
        "by_verdict": {verdict: n},
        "reasons": {分类: n},        # 来自 control 的 `why` 原文归类
        "reason_samples": [...],     # 原文样本，供审计核对，禁止 LLM 改写
        "note": "口径说明（写进日报 prompt，杜绝张冠李戴）",
      }
    """
    import config
    bt_dir = backtests_dir or getattr(config, "D_BACKTESTS", None)
    out: Dict[str, Any] = {
        "cycles": 0, "candidates": 0, "by_verdict": {}, "reasons": {},
        "reason_samples": [],
        "ctrl_by_cycle_pass": {},
        "note": ("control 节点『邻点稳健性对照』结论（verdict/why 来自 "
                 "nodes/control.py），**不是终审门（evolve_gate：锁定集/DSR/频次）结论**；"
                 "终审拒因只落在 state.structure_reject 台账里，见 final_gate_rejections"),
    }
    if bt_dir is None:
        # 原代码此处写作 `bt_dir = backtests_dir`，把上一行从 config.D_BACKTESTS
        # 取到的兜底值直接覆盖掉 ⇒ 调用方不传参时本函数恒返回全 0，
        # 观测面呈现为「24h 无候选」，属把「读不出来」报成「没有」。
        log.warning("[STATS-DEGRADED] source=config.D_BACKTESTS err=unset "
                    "action=empty_candidate_outcomes_24h")
        return out
    try:
        cutoff = time.time() - 86400
        _val_slots = max(1, int((getattr(config, "FUNNEL", None) or {}).get("validate_slots", 2) or 2))
        by_v: Dict[str, int] = {}
        by_r: Dict[str, int] = {}
        by_cyc_pass: Dict[int, int] = {}
        # 降级分桶：每类静默丢失单独计数，最终随 note 一并上报（铁律 10）
        n_mtime_err = n_missing = n_badjson = n_badshape = 0
        for p in bt_dir.glob("c*-ctrl"):
            try:
                if p.stat().st_mtime < cutoff:
                    continue
            except OSError as _e:
                # D-002 同类：目录 stat 失败 => 该轮被静默跳过。不计数就等于
                # "该轮不存在"，观测层会少报一轮且无人知晓。
                n_mtime_err += 1
                log.warning("stats.control 目录 stat 失败，跳过该轮：%s (%s: %s)",
                            p, type(_e).__name__, _e)
                continue
            out["cycles"] += 1
            cf = p / "controlled.json"
            if not cf.exists():
                n_missing += 1
                continue
            try:
                data = json.loads(cf.read_text(encoding="utf-8"))
            except Exception as _e:  # noqa: BLE001
                # ⚠️ 这条才是本函数的主要静默面（见 bug_fix_log AUD-R2-02 的用例 2）：
                # `:163` 已把该轮计入 cycles，此处 continue 会让它的候选**无声蒸发**，
                # 最终呈现为「查了 N 轮 / 候选 0 条」——**把"读不出来"报成"没有"**。
                n_badjson += 1
                log.warning("stats.control controlled.json 解析失败，该轮候选未计入："
                            "cycle=%s (%s: %s)", p.name, type(_e).__name__, _e)
                continue
            if not isinstance(data, list):
                n_badshape += 1
                log.warning("stats.control controlled.json 顶层不是 list（类型=%s），"
                            "该轮候选未计入：%s", type(data).__name__, p.name)
                continue
            _cyc_pass = 0
            for item in data:
                if not isinstance(item, dict):
                    continue
                out["candidates"] += 1
                v = str(item.get("verdict", "missing"))
                by_v[v] = by_v.get(v, 0) + 1
                if v == "pass":
                    _cyc_pass += 1
                    continue
                # 真源键是 `why`（control.py:79），不是 `reason`
                why = str(item.get("why") or "").strip()
                if not why:
                    rk = "（对照未给出 why 原文）"
                else:
                    rk = _bucket_reason(why)
                    if len(out["reason_samples"]) < 5:
                        out["reason_samples"].append(
                            {"family": str(item.get("template", "?"))[:40],
                             "symbol": item.get("symbol"), "tf": item.get("tf"),
                             "robustness": item.get("robustness"), "why": why[:160]})
                by_r[rk] = by_r.get(rk, 0) + 1
            if _cyc_pass > 0 and p.name.startswith("c") and p.name.endswith("-ctrl"):
                try:
                    _cnum = int(p.name[1:-5])
                    by_cyc_pass[_cnum] = min(_cyc_pass, _val_slots)
                except ValueError:
                    pass
        out["by_verdict"] = by_v
        out["reasons"] = by_r
        out["ctrl_by_cycle_pass"] = by_cyc_pass
        if n_badjson or n_badshape or n_mtime_err:
            # 部分降级：函数整体跑完了，但有若干轮的候选**没能进来**。
            # 不报就等于把"读不出来"混入"没有候选"，分母也悄悄变小。
            out["_degraded"] = ("partial: badjson=%d, badshape=%d, mtime_err=%d, "
                                "missing_file=%d —— cycles 计数**含**这些轮，"
                                "candidates 则**不含**，故 candidates 为下界而非实数"
                                % (n_badjson, n_badshape, n_mtime_err, n_missing))
            out["note"] = (out["note"] + "｜⚠️ **本节部分降级**：" + out["_degraded"])
    except Exception as _exc:  # noqa: BLE001
        # 铁律 10：静默退化与自建判据同罪，"一律要求 explain_*"。
        # 原实现 `pass` ⇒ 文件畸形时 out 停在初始值 {"candidates":0,...}，
        # 日报/告警/审计会**如实呈现"候选 0 条"且无任何错误**——把"没读到"
        # 报成"确实没有"。这正是 §1.1③ 的翻车形态。
        # 保持不抛（观测层不得反噬主流程），但必须：① log.warning ② 显式标来源。
        out["_degraded"] = ("control_observation_unavailable: %s: %s"
                            % (type(_exc).__name__, _exc))
        out["note"] = (out["note"] + "｜⚠️ **本节降级未采集**："
                       + out["_degraded"] + "——下方 0 值是『没读到』，不是『没有』。")
        # ⚠️ 可见性实测（2026-09-29，勿改注释前先复验）：
        #   grep `control_note` 全 agent/ 树**只有本函数下游那 1 处写入，零读取**；
        #   `daily_report.py:109-111` 逐字段取 by_verdict/control_reasons/
        #   reason_samples，**不取 control_note**。⇒ 本 note 在报表侧**不可见**。
        #   故本降级当前**唯一真正生效的告警通道是下面这行 log.warning**（agent.log）。
        #   要让日报也带上，需要改 `daily_report.py`（禁区，须 guard.grant）——未做。
        log.warning("stats.control 观测降级（下列计数不可用）：%s", out["_degraded"])
    return out


#: `why` 原文 → 稳定分类。**只做可解释的关键词归并，不做语义猜测**；
#: 归不上的走 `其他（见 reason_samples 原文）`，绝不编造细分原因。
_REASON_RULES = (
    # CR-2026-10-20-03：nodes/control.py _classify 的 insufficient 分支 why 原文
    # 以「适应度标度过小(base_f=...)」开头，此前无规则命中而落入「其他」
    # （实测 24h 窗口内 12 条全部误入「其他」）。拆为独立具名桶，
    # 且必须排在「对照异常」之前：该 why 不含「对照异常」，但置于首位
    # 保证具名原因优先于任何泛化关键词，防止未来新增规则时被吞并。
    # 总和守恒不变：各桶计数之和仍等于 insufficient 总数。
    ("适应度标度过小", "适应度标度过小"),
    ("对照异常", "对照执行异常"),
    ("邻点", "邻点稳健性不足(刀锋)"),
    ("样本", "对照样本不足"),
    ("锁定集", "锁定集近邻"),
    ("DSR", "DSR多重检验"),
    ("多重检验", "DSR多重检验"),
    ("夏普", "夏普未达标"),
    ("频次", "交易频次不足"),
    ("笔数", "交易频次不足"),
)


def _bucket_reason(why: str) -> str:
    for kw, label in _REASON_RULES:
        if kw in why:
            return label
    return "其他（见 reason_samples 原文）"


def final_gate_rejections(state: Dict[str, Any], limit: int = 6
                          ) -> List[Dict[str, Any]]:
    """终审门（evolve_gate）真实拒因 —— 此前**从未流向任何观测面**。

    D-064 定位的闭环断点：`evolve_gate` 判出的 why 只进 `state.structure_reject`
    台账；`controlled.json` 里只有 control 的 `why`（语义完全不同），日报读
    更不存在的 `reason`。于是"终审到底卡在哪"从未被任何报告呈现过。

    这里给出**近期活跃**的终审拒因（近窗口、排除墓碑），供日报/审计引用。
    """
    out: List[Dict[str, Any]] = []
    sr = _norm_ledger((state or {}).get("structure_reject") or {})
    cyc = int((state or {}).get("cycle", 0) or 0)

    for fam, v in sr.items():
        if not isinstance(v, dict) or v.get("archived") is True:
            continue
        last_cyc = int(v.get("last_cyc", 0) or 0)
        if last_cyc <= 0:
            continue
        if cyc and (cyc - last_cyc) > ROLLING_WINDOW:
            continue
        why = str(v.get("last_why") or "").strip()
        if not why:
            continue
        out.append({"family": str(fam)[:60],
                    "count_alltime": int(v.get("count", 0) or 0),
                    "last_cyc": last_cyc,
                    "cycles_ago": (cyc - last_cyc) if cyc else None,
                    "why": why[:160]})
    out.sort(key=lambda x: x["cycles_ago"])
    return out[:limit]



# ---------------------------------------------------------------------------
# 3. Token（委托 token_usage；D-064 改读**闭合周期**）
# ---------------------------------------------------------------------------
#: 口径二选一。D-064 起日报/审计必须用 "last_closed"：
#:   "current"      = 当日 08:00 之后到此刻（日报在 08:04 发出时只有 4 分钟，实测失真）
#:   "last_closed"  = 刚结束那个完整周期（08:00→次日 08:00），**日报要报的就是这个**
TOKEN_WINDOW_MODE = "last_closed"


def token_window(window: str = "report_period") -> Dict[str, Any]:
    """Token 账本。`report_period` = **上一个完整日报周期**（08:00→次日 08:00）。

    D-064 事故：`summary()` 默认返回"当日首个 add() 之后到此刻"，而日报实测在
    08:04:31 发出、基线在 08:00:29 建立 ⇒ 拿到的是**新周期头 4 分钟**。
    故此处显式取 `period="last_closed"`，并把窗口边界如实带给消费方。
    `available=False` 时消费方必须显式说"数据不可用"，不得拿 current 冒充。
    """
    out: Dict[str, Any] = {"window": window, "mode": TOKEN_WINDOW_MODE,
                           "calls": 0, "total_tokens": 0, "by_model": {},
                           "window_start": None, "window_end": None,
                           "available": False}
    try:
        import token_usage
        s = token_usage.summary(period=TOKEN_WINDOW_MODE)
    except TypeError:
        # 旧版 token_usage 无 period 参数（回滚兼容）：退回 current 并标注不可信
        try:
            import token_usage
            s = token_usage.summary()
            out["mode"] = "current(legacy,窗口失真)"
        except Exception:  # noqa: BLE001
            return out
    except Exception:  # noqa: BLE001
        return out
    out["available"] = bool(s.get("available", True))
    out["calls"] = int(s.get("calls", 0) or 0)
    out["input"] = int(s.get("input", 0) or 0)
    out["output"] = int(s.get("output", 0) or 0)
    out["cache_read"] = int(s.get("cache_read", 0) or 0)
    out["total_tokens"] = int(s.get("total_tokens", 0) or 0)
    out["window_start"] = s.get("since")
    out["window_end"] = s.get("period_end") or s.get("period_start")
    out["period_key"] = s.get("period")
    bm = {}
    for m, v in (s.get("by_model") or {}).items():
        if not isinstance(v, dict):
            continue
        _in_m = int(v.get("input", 0) or 0)
        _out_m = int(v.get("output", 0) or 0)
        bm[m] = {"calls": int(v.get("calls", 0) or 0),
                 "input": _in_m,
                 "output": _out_m,
                 "cache_read": int(v.get("cache_read", 0) or 0),
                 "tokens": _in_m + _out_m}
    out["by_model"] = bm
    # CR-2026-11-23-04：Token 合计不变量（与 VPS 5c799db 同步）
    _declared_total = int(out["total_tokens"] or 0)
    out["reported_total_tokens"] = _declared_total
    _bm_tokens = sum(int(v.get("tokens", 0) or 0) for v in bm.values())
    _io_tokens = int(out.get("input", 0) or 0) + int(out.get("output", 0) or 0)
    if bm:
        _canon_total = _bm_tokens
        _canon_src = "by_model"
    elif _io_tokens > 0 or _declared_total == 0:
        _canon_total = _io_tokens
        _canon_src = "input+output"
    else:
        _canon_total = None
        _canon_src = None
    if _canon_total is not None:
        if _declared_total != _canon_total:
            log.warning(
                "[TOKEN-INVARIANT] reported total_tokens=%d != %s=%d "
                "(input=%d output=%d) —— 规范化为 %d，差额记入 other_tokens",
                _declared_total, _canon_src, _canon_total,
                out["input"], out["output"], _canon_total)
        out["total_tokens"] = _canon_total
        out["other_tokens"] = max(0, _declared_total - _canon_total)
    else:
        log.warning(
            "[TOKEN-INVARIANT] total_tokens=%d 但无 input/output/by_model 分项 "
            "—— 标记 _total_invariant=unverified", _declared_total)
        out["other_tokens"] = 0
        out["_total_invariant"] = "unverified: 无 input/output/by_model 分项"
    out["cost"] = cost_estimate(out)
    # CR-2026-11-10-03：by_model 含未定价模型时，禁止同时输出
    # available=True 与 cost.usd=null —— 那是自相矛盾的账，消费端
    # （月/周 cap 检查）会据此判定「成本可用 / 未触顶」而通过。
    # 口径：全部未定价 ⇒ available=False；部分未定价 ⇒ available 保留
    # （确有已定价部分）但 cost_status=partial、cap_check=unknown。
    _cost = out["cost"] or {}
    _unknown = list(_cost.get("unknown_models") or [])
    if _unknown:
        out["cost_status"] = _cost.get("cost_status") or "unpriced"
        out["cap_check"] = "unknown"
        if out["cost_status"] == "unpriced" or _cost.get("usd") is None:
            out["available"] = False
        log.warning(
            "[COST-UNPRICED] unknown_models=%s cost_status=%s cap_check=unknown "
            "available=%s usd=%s —— 成本不可完整计价，月/周 cap 判定为 unknown"
            "（不得视为通过）", _unknown, out["cost_status"],
            out["available"], _cost.get("usd"))
    else:
        out["cost_status"] = _cost.get("cost_status") or "priced"
        # CR-2026-11-14-03：此处原写死 "ok" ⇒ 只要没有 unknown_models 就宣告
        # 「未触顶」，连 cost_estimate 自己给出的 partial/unknown 都会被覆盖掉
        # （显式"查无价"的模型正好走这条路，等于成本不可估却静默正常）。
        # 改为跟随 cost_estimate 的判定，读不到则 fail-closed 为 unknown。
        out["cap_check"] = _cost.get("cap_check") or "unknown"
    return out


# ---------------------------------------------------------------------------
# 3b. 成本模型（D-064：日报"算力账本"此前**完全没有成本**，全靠 LLM 编）
# ---------------------------------------------------------------------------
#: OpenCode Go 订阅事实（多源交叉一致：opencode.ai/go、docs/go、APISLAND 2026-09-24 核实）
#: —— 纠正 D-059 期"促销 4x 到期后掉到 $15/月"的**错误推断**：Go 从未按 $15 计费。
GO_PLAN = {
    "subscription_usd": 10.0,     # 实付月费（一次性 $5 首月优惠已于 2026-08-24 取消）
    "monthly_cap_usd": 60.0,      # 每月可用 API 值上限
    "weekly_cap_usd": 30.0,
    "cap_5h_usd": 12.0,
    "asof": "2026-09-27",
    "source": "opencode.ai/go + opencode.ai/docs/go + 第三方 2026-09-24 核实（三源一致）",
}

#: $/1M tokens 挂牌价（= 上面 monthly_cap 的计价基准）。
#: 未知模型一律走 unknown_models 分支，**绝不猜价**——日报必须能说"该模型成本未知"。
PRICE_TABLE = {
    "mimo-v2.6-flash": {"in": 0.14, "out": 0.28, "cache_read": 0.0028},
    "deepseek-v4.1-flash": {"in": 0.30, "out": 1.20, "cache_read": 0.006, "off_peak_mult": 0.5},
    "deepseek-flash": {"in": 0.30, "out": 1.20, "cache_read": 0.006, "off_peak_mult": 0.5},
    "deepseek-v4-flash": {"in": 0.30, "out": 1.20, "cache_read": 0.006, "off_peak_mult": 0.5},
    "deepseek-v4-pro": {"in": 1.32, "out": 3.96, "cache_read": 0.044, "off_peak_mult": 0.5},
}
PRICE_TABLE_ASOF = "2026-11-25"
PRICE_TABLE_SOURCE = "DeepSeek 官方 API 定价 (api-docs.deepseek.com, 含缓存命中与错峰半价) + opencode Zen 价目表"

#: 已知模型但**未核实到挂牌价**者（不是"忘了登记"，而是登记了"查无价"）。
#: CR-2026-11-14-03：无价时必须显式 unsupported + 告警，禁止按 0 计费，
#: 也禁止让 `cost.usd=None` 静默流进消费端（那在日报里读起来像"没花钱"）。
#: 与 `unknown_models`（价目表漏项）分开记：两者修复动作不同——前者等挂牌，
#: 后者是补本表。（D-140：deepseek-v4.1-flash 已按 DeepSeek 官方 API 价目表转正）
UNPRICED_MODELS: Dict[str, str] = {}


def cost_estimate(tok: Dict[str, Any]) -> Dict[str, Any]:
    """按挂牌价折算窗口内 API 值消耗（含缓存命中与错峰半价），并给出 $60 月上限占用率。

    实付仍是订阅制，此处算的是"消耗掉了多少 API 值"，用于判断
    额度是否会触顶与对比实付订阅费的经济账。
    """
    out = {"usd": None, "off_peak_usd": None, "cache_saved_usd": None,
           "pricing_basis": None,
           "unknown_models": [], "priced_models": [],
           "monthly_cap_usd": GO_PLAN["monthly_cap_usd"],
           "utilization_note": "消耗API值/60美元月上限", "asof": PRICE_TABLE_ASOF,
           "source": PRICE_TABLE_SOURCE}
    total = 0.0
    total_off_peak = 0.0
    total_saved = 0.0
    known = False
    has_deepseek = False
    by_model = tok.get("by_model") or {}
    top_cache_read = float(tok.get("cache_read", 0) or 0)
    for m, v in by_model.items():
        _key = str(m).lower()
        _short = str(m).split("/")[-1].lower()
        _declared = UNPRICED_MODELS.get(_key) or UNPRICED_MODELS.get(_short)
        if _declared:
            # 显式"查无价"：与"忘了登记"分开记，避免日报把两者混成一句
            # "未知模型"；同时**不**让它落进 unknown_models 的静默面。
            out.setdefault("unpriced_declared", []).append(
                {"model": m, "calls": int(v.get("calls", 0) or 0),
                 "why": _declared})
            continue
        px = PRICE_TABLE.get(_key) or PRICE_TABLE.get(_short)
        if not px:
            out["unknown_models"].append(m)
            continue
        in_tok = float(v.get("input", 0) or 0)
        out_tok = float(v.get("output", 0) or 0)
        cr_tok = float(v.get("cache_read", 0) or 0)
        if cr_tok == 0 and len(by_model) == 1 and top_cache_read > 0:
            cr_tok = top_cache_read
        cache_hit = min(in_tok, cr_tok)
        cache_miss = max(0.0, in_tok - cache_hit)
        cr_px = float(px.get("cache_read", px["in"]))
        c_peak = ((cache_miss / 1e6) * px["in"]
                  + (cache_hit / 1e6) * cr_px
                  + (out_tok / 1e6) * px["out"])
        c_off_peak = c_peak * float(px.get("off_peak_mult", 1.0))
        saved_by_cache = (cache_hit / 1e6) * max(0.0, px["in"] - cr_px)
        total += c_peak
        total_off_peak += c_off_peak
        total_saved += saved_by_cache
        known = True
        if "deepseek" in _short:
            has_deepseek = True
        out["priced_models"].append(
            {"model": m, "usd": round(c_peak, 4),
             "off_peak_usd": round(c_off_peak, 4),
             "cache_read": int(cache_hit),
             "calls": int(v.get("calls", 0) or 0)})
    if not known:
        out["usd"] = None
        # CR-2026-11-14-03：区分"查无价"(unsupported，已核实无挂牌价) 与
        # "未登记"(unpriced，价目表缺项)。两者都必须告警，但绝不允许
        # 静默按 0 计费，也不允许消费端把它读成"成本为 0 / 未触顶"。
        _decl = out.get("unpriced_declared") or []
        out["cost_status"] = "unsupported" if _decl else "unpriced"
        out["cap_check"] = "unknown"
        out["note"] = ("窗口内全部模型均无挂牌价，成本不可估（禁止编造、禁止按 0 计费）"
                       + ("；其中显式查无价：%s" % "、".join(d["model"] for d in _decl)
                          if _decl else ""))
        log.warning("[COST-%s] 无可计价模型：unpriced_declared=%s unknown_models=%s "
                    "⇒ cost.usd=None, cap_check=unknown（不得视为未触顶/通过）",
                    out["cost_status"].upper(),
                    [d["model"] for d in _decl], out["unknown_models"])
        return out
    out["usd"] = round(total, 4)
    out["off_peak_usd"] = round(total_off_peak, 4)
    out["cache_saved_usd"] = round(total_saved, 4)
    out["pricing_basis"] = "deepseek_official_api" if has_deepseek else "listed_price_table"
    out["cost_status"] = "priced"
    out["cap_check"] = "ok"
    _decl = out.get("unpriced_declared") or []
    if out["unknown_models"] or _decl:
        # CR-2026-11-10-03：部分模型无挂牌价 ⇒ 合计只是**下界**，
        # 月/周 cap 不可判，必须显式 unknown（不得当作「未触顶通过」）。
        # CR-2026-11-14-03：显式"查无价"的模型同样拉低为下界——漏掉它会让
        # 有已定价模型时的窗口被判成 priced/ok，把未计价的调用静默吞掉。
        out["cost_status"] = "partial"
        out["cap_check"] = "unknown"
        _names = [str(x) for x in out["unknown_models"]] + [d["model"] for d in _decl]
        out["note"] = ("仅计入已定价模型；%s 成本未知，合计为**下界**"
                       % "、".join(_names))
        log.warning("[COST-PARTIAL] 未计价模型=%s（其中显式查无价=%s）"
                    "⇒ cost.usd=%s 仅为下界，cap_check=unknown（不得视为通过）",
                    _names, [d["model"] for d in _decl], out["usd"])
    return out



# ---------------------------------------------------------------------------
# 4. 汇总：喂给 LLM 之前的**唯一入口**
# ---------------------------------------------------------------------------
def collect(state: Dict[str, Any]) -> Dict[str, Any]:
    """日报/告警/审计共用的观测快照。

    **口径物理分栏，喂给 LLM 之前就分离**（D-064 核心）。
      共 **8 栏**，前 4 栏是战况/背景分栏，⑤~⑧ 是各自独立口径的专项栏：

      | 栏 | 口径 | 归属 |
      |---|---|---|
      | `window_24h` | 滚动 24h 实测（轮次/候选/control 对照/活跃停滞） | 战况 |
      | `final_gate` | 终审门真实拒因（此前从未流向任何观测面） | 战况 |
      | `history_cum` | 历史累计（**不是 24h**，只作背景，且标明已墓碑） | 背景 |
      | `cost_period` | 上一个完整日报周期的算力账（含真实美元成本） | 战况 |
      | `change_governance` | 谁改了禁区、何时、依据（D-064） | 专项 |
      | `cost_curve` | 换手-成本剖面（D-097，台账尾 N 行） | 专项 |
      | `passive_baseline` | 被动基准对照（跑赢买入持有了吗） | 专项 |
      | `llm_health` | LLM 三层失败率（D-103，**进程启动以来**） | 专项 |

      ⚠️ 这张表**必须与下面的字面键一一对应**：本 docstring 曾自称「口径三分」
      却列了四栏、又已有 ⑤~⑦，是同一个 D-071 家族（判据与 docstring 不一致）。
      现在枚举到底，新增栏时必须同时改这张表。⚠️ **D-124 新增 ⑨`trials_daily` 与 ⑩`research_output`**：受**行位锚点约束**（本文件有 20+ 条锚点按行号定位，见 `trials_ledger.py` 末尾同类说明），这两行**没有插进上表**，而是写在文件末尾 `_d124_columns` 的 docstring 里 —— 上表正文与 ⑨⑩ 的定义**都在**，只是不在一处；改栏数时**两处都要看**（这是有意的取舍，不是遗漏）。

    任何消费端都不得跨类取值。日报 prompt 里的分段标题必须与这里的键一一对应。
    """
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    win_start = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - 86400))
    active = active_stagnation(state, limit=3)
    tomb = tombstoned_families(state, limit=HISTORY_HINT_MAX)
    cand = candidate_outcomes_24h(state)
    tok = token_window()
    gate = final_gate_rejections(state, limit=6)
    # CR-2026-10-20-02 / R3（2026-11-18）口径对齐：
    # 同窗同量纲对账——近 24h `c*-ctrl` 每轮经 validate_slots 截断后的预期送审候选数
    # vs `evolution/audit.json` 同批轮次的实际终审决策条数（reject/validate/promotion_frozen）。
    _ctrl_by_cyc = cand.get("ctrl_by_cycle_pass") or {}
    _expected_gate = sum(int(v or 0) for v in _ctrl_by_cyc.values())
    _actual_gate, _actual_by_cyc = 0, {}
    _audit_ok = True
    try:
        import config as _cfg
        _ev_dir = getattr(_cfg, "D_EVOLUTION", None)
        _audit_file = (_ev_dir / "audit.json") if _ev_dir is not None else None
        if _audit_file is not None and _audit_file.exists():
            _arecs = json.loads(_audit_file.read_text(encoding="utf-8"))
            if isinstance(_arecs, list):
                _gate_actions = {"reject", "validate", "promotion_frozen"}
                _min_acyc = None
                if len(_arecs) >= 1000:
                    _cycs = [int(r["cycle"]) for r in _arecs
                             if isinstance(r, dict) and r.get("cycle") is not None]
                    _min_acyc = min(_cycs) if _cycs else None
                if _min_acyc is not None and _ctrl_by_cyc:
                    _ctrl_by_cyc = {c: v for c, v in _ctrl_by_cyc.items() if c >= _min_acyc}
                    _expected_gate = sum(int(v or 0) for v in _ctrl_by_cyc.values())
                for _rec in _arecs:
                    if not isinstance(_rec, dict) or _rec.get("action") not in _gate_actions:
                        continue
                    _rc = _rec.get("cycle")
                    if _rc is not None and int(_rc) in _ctrl_by_cyc:
                        _actual_by_cyc[int(_rc)] = _actual_by_cyc.get(int(_rc), 0) + 1
                _actual_gate = sum(min(_actual_by_cyc.get(c, 0), int(v or 0))
                                   for c, v in _ctrl_by_cyc.items())
    except Exception as _ge:  # noqa: BLE001
        _audit_ok = False
        log.warning("[STATS-DEGRADED] source=evolution/audit.json err=%s: %s "
                    "action=fallback_gate_gap_accounting", type(_ge).__name__, _ge)
    if not _audit_ok:
        _pass_n = int(cand["by_verdict"].get("pass", 0) or 0)
        _validated = int((state or {}).get("validated_count", 0) or 0)
        control_to_gate_gap = max(0, _pass_n - (len(gate) + _validated))
    else:
        control_to_gate_gap = max(0, _expected_gate - _actual_gate)
    if control_to_gate_gap > 0:
        log.warning("control_pass 未进入终审：expected_24h=%d, actual_audit_24h=%d, "
                    "gap=%d, 候选样本=%s",
                    _expected_gate, _actual_gate, control_to_gate_gap,
                    [{"family": s.get("family"), "symbol": s.get("symbol"),
                      "tf": s.get("tf")}
                     for s in cand.get("reason_samples", [])][:10])
    return {
        "cycle": (state or {}).get("cycle", 0),
        "generation": (state or {}).get("generation", 0),
        "validated_count": (state or {}).get("validated_count", 0),
        "population_size": len((state or {}).get("population") or []),
        "generated_this_cycle": len((state or {}).get("generated") or []),

        # ---- ① 滚动 24h 实测 ----
        "window_24h": {
            "start": win_start, "end": now,
            "cycles_tested": cand["cycles"],
            "candidates": cand["candidates"],
            "by_verdict": cand["by_verdict"],
            "verdict_semantics": VERDICT_SEMANTICS,
            "control_reasons": cand["reasons"],
            "reason_samples": cand["reason_samples"],
            "control_note": cand["note"],
            "active_stagnation": [{"family": f, "rejected_times": n} for f, n in active],
            "active_stagnation_note": "近 24 轮仍在被拒的结构 = 真实当前病灶",
        },

        # ---- ② 终审门真实拒因（新增，此前完全缺失） ----
        "final_gate": {
            "recent_rejections": gate,
            "note": ("终审门（evolve_gate：锁定集近邻/DSR/频次/成本安全轨）真实拒因，"
                     "取自 state.structure_reject 台账的近 24 轮活跃条目。"
                     "这才是『候选为什么被最终否决』的答案。"),
            "empty": not gate,
            "control_to_gate_gap": control_to_gate_gap,
            "control_to_gate_gap_note": (
                "近24h control pass 数超出终审条目数(rejections+validated)的差额；"
                ">0 表示 control pass 未进入终审（漏斗断裂可见性，CR-2026-10-20-02）"),
        },

        # ---- ③ 历史累计（**非 24h**，只作背景） ----
        "history_cum": {
            "tombstoned_families": tomb,
            "note": ("历史累计被拒次数 + 已封存（archived 墓碑，D-063；"
                     "**仅移出告警/门禁视野，生成侧未停止**）。"
                     "**这些数字不是过去24h的战况**，是历史背景，不得当今日成绩汇报。"),
        },

        # ---- ④ 算力账（上一个完整日报周期，非滚动 24h） ----
        "cost_period": {
            "window": tok.get("window_start"),
            "window_end": tok.get("window_end"),
            "available": tok.get("available"),
            "calls": tok.get("calls", 0),
            "input_tokens": tok.get("input", 0),
            "output_tokens": tok.get("output", 0),
            "cache_read": int(tok.get("cache_read", 0) or 0),
            "cache_hit_pct": (round(100.0 * int(tok.get("cache_read", 0) or 0) / int(tok.get("input", 0) or 0), 1)
                              if int(tok.get("input", 0) or 0) > 0 else None),
            "total_tokens": tok.get("total_tokens", 0),
            "by_model": tok.get("by_model", {}),
            "cost": tok.get("cost", {}),
            "cost_status": tok.get("cost_status", "unknown"),
            "cap_check": tok.get("cap_check", "unknown"),
            "plan": GO_PLAN,
            "note": ("窗口=上一个完整日报周期（08:00→次日08:00），非滚动24h。"
                     "成本按 DeepSeek 官方 API 定价（峰值/错峰半价/缓存命中）+ 挂牌价折算，实付月费为订阅费。"),
        },

        # ---- ⑤ 改码治理面（D-064：谁改了禁区、什么时候、依据是什么） ----
        "change_governance": change_governance(),

        # ---- ⑥ 换手-成本剖面（D-097：候选池的 Sharpe 分布其实是**成本曲线**） ----
        # 刻意与 ①~④ 物理分栏：这是**历史累计**（台账尾 N 行），不是 24h 战况。
        # walrus 让 digest 只读一次台账，且不引入跨调用的全局缓存
        # （全局缓存会让第二次 collect() 拿到上一次的账本，＝静默过期读数）。
        "cost_curve": (curve := cost_curve_digest()),
        "cost_curve_summary": _summarize_cost_curve(curve),
        # ⚠️ 必须传 curve，两个理由：(1) 无参调用会**自己再读一遍台账**，
        # 违背上一段 walrus 注释的初衷；(2) 无参调用早期恒输出「不可读」，
        # 而本 digest 在生产上是 available=True —— 见 explain_cost_curve
        # docstring 的 2026-09-30 更正。
        "cost_curve_note": explain_cost_curve(curve),

        # ---- ⑦ 被动基准对照（跑赢「什么都不做、拿住不动」了吗） ----
        # 同样与 ①~④ 物理分栏：历史累计（台账尾 N 行），不是 24h 战况。
        # 不重算基准——`backtest_lib.py:2088-2090` 早就为每条试次算好了，
        # 2026-09-30 之前只是没落盘；此处只读那一列，**不引入第二套口径**。
        # 覆盖不足时 explain_* 会显式说「没记」，不得被读成「测了没赢」。
        "passive_baseline": (pb := passive_baseline_digest()),
        "passive_baseline_summary": _summarize_passive_baseline(pb),
        "passive_baseline_note": explain_passive_baseline(pb),

        # ---- ⑧ LLM 腿健康度（D-103；此前只交付了函数，**未进任何汇报链路**） ----
        # §9 #5b 的未闭项：计数口径一直都在（`llm.py:50` / `ocexec.py:26` / `ocserver.py:28`），
        # 缺的从来不是计数器而是**没人播报** ⇒ 交付了 digest 却没人调 = 死代码。
        # 同样与 ①~④ 物理分栏：口径是**进程启动以来**，不是 24h，不是历史累计。
        # ⚠️ 必须传 lh 给 summary/explain：零参调用会再读一次进程内计数器
        # （`llm.py:50` 是可变全局量），摘要会与上面这栏不是同一时刻的快照。
        "llm_health": (lh := llm_health_digest()),
        "llm_health_summary": llm_health_summary(lh),
        "llm_health_note": explain_llm_health(lh), **_d124_columns(),  # D-124: ⑨⑩（见文件末尾）
    }


def change_governance(limit: int = 8) -> Dict[str, Any]:
    """写码守卫的裁决摘要 + 待裁定的禁区提案（D-064：让日报/审计能如实回答
    「禁区最近被谁改过？自愈层撞过几次墙？有哪些提案待裁定？」）。

    ⚠️ D-117：① `available` 原先**先置 True 再读** ⇒ 任一读取抛异常即返回
    「available=True + 三个空列表」的**假干净证明**（改：全部读成才置位）；②
    `read_json` 对文件不存在/损坏同回默认值 ⇒ [] 读不出「不知道」，故加 sources。"""
    out: Dict[str, Any] = {"available": False, "guard": {}, "recent_decisions": [],
                           "pending_zone_proposals": [],
                           "note": "改码治理面：禁区授权与自愈改码裁决留痕"}
    # D-117 方向：三次读取全部成功才落 out（中途失败不留「可用的空读数」）。
    # 另：sources 记录三个来源文件的事实，让 [] 读不出成「没有」（铁律 14③②）。
    try:
        import guard
    except Exception as e:  # noqa: BLE001
        return _gov_unavailable(out, e, "guard 不可导入")
    out["sources"] = _gov_sources(guard)
    try:
        _gov_assign(out, guard, limit)
    except Exception as e:  # noqa: BLE001
        return _gov_unavailable(out, e, "守卫读取失败")
    return out


# ---------------------------------------------------------------------------
# D-097 换手-成本剖面：候选池的 Sharpe 分布到底是什么形状
# ---------------------------------------------------------------------------


def _fee_bps_x2() -> float:
    """年成本 = 往返次数/年 × 单边费率 × 2（铁律 4：常规回测 1.6 bps/边）。

    从 `config.FEE_BPS` 取值而非写死：口径变了本函数自动跟随，
    不重演 D-071「判据与 docstring 脱钩」。
    """
    try:
        import config
        return float(getattr(config, "FEE_BPS", 0.0) or 0.0) * 2.0
    except Exception as e:  # noqa: BLE001
        # D-110：**0.0 在这里是「测出来的成本」而不是「没测到成本」**——
        # 它会让换手-成本剖面读成「这个池子几乎不花钱」，与实测结论
        # （D-097：候选池的 Sharpe 是一条成本曲线）正好相反。必须留痕。
        log.warning("[STATS-DEGRADED] source=config.FEE_BPS err=%s: %s "
                    "action=fee_bps_x2_is_zero", type(e).__name__, e)
        return 0.0


def _ledger_tail(max_lines: int) -> list:
    """读台账尾部 `max_lines` 行（D-097 换手剖面的唯一数据源）。"""
    from collections import deque
    import trials_ledger
    buf = deque(maxlen=int(max_lines))
    with open(trials_ledger.ledger_path(), encoding="utf-8") as f:
        for ln in f:
            s = ln.strip()
            if s:
                buf.append(s)
    return list(buf)


def cost_curve_digest(max_lines: int = 20000) -> Dict[str, Any]:
    """**换手 vs Sharpe 的经验曲线 + 年化交易成本**（D-097 核心观测面）。

    为什么必须存在
    --------------
    D-097 对生产台账的全量普查证明：**候选池的 Sharpe 分布是一条交易成本
    曲线，不是一条技能分布。**

    出厂函数在**生产真台账尾部 2 万行**上的复现读数（2026-09-30，见 D-097）：

        换手十分位  最低档 mean −0.115 / pos 38.0%
                    次低档 mean +0.113 / pos 46.4%   ← 峰值在这
                    第 7 档   mean −0.752  ← **一次相邻反转**
                    第 9 档   mean −3.330 / pos 1.4%
                    最高档    mean −11.309 / pos 0.0% / **max 也是负的 −0.331**
        首末档落差 +31.39；按 tf：5m 年成本 74.92%、15m 54.20%、
        1h 15.39%、4h 10.88%。

    ⚠️ **不要把它说成"单调"**：在**换手**轴上 10 档里有 1 次相邻反转
    （第 6→7 档）。早先按**绝对成交笔数**分箱时是严格单调的，但**成本 ∝ 换手
    不是 ∝ 笔数**（`years` 中位数 1.62 且逐条不同）⇒ 笔数轴不是成本轴。
    正确的说法是**强负相关 + 高换手端全部为负**，不是单调。

    在此之前，**任何观测面都看不到这件事**：台账只记 post-cost 的 Sharpe，
    于是"在赚钱"和"在按 75%/年烧钱"在报表上完全一样。铁律 10 要求观测口径
    单一真源，本函数即该真源；消费端只许委托。

    **分箱是展示口径，不是判据**——刻意不做任何阈值裁决（拿拟合阈值当门禁
    是明令禁止的）。中位数/均值/最大/正例率同时给出，分箱边界不隐藏任何东西。
    """
    out: Dict[str, Any] = {
        "available": False, "n": 0, "by_turnover": [], "by_tf": [],
        "window": "trials_ledger 尾部至多 %d 行" % int(max_lines),
        "full_history": False,
        "note": "换手-成本剖面：候选池的 Sharpe 分布形状（D-097）",
    }
    rows = []
    fee_x2 = _fee_bps_x2()
    try:
        for s in _ledger_tail(max_lines):
            try:
                r = json.loads(s)
            except Exception:  # noqa: BLE001
                continue
            try:
                sh = float(r.get("sharpe"))
            except Exception:  # noqa: BLE001
                continue
            t, y = r.get("trades"), r.get("years")
            try:
                t, y = float(t or 0), float(y or 0)
            except Exception:  # noqa: BLE001
                t, y = 0.0, 0.0
            if not t or not y or y <= 0:
                continue
            rows.append((t / y, sh, r.get("tf"), t / y * fee_x2 / 1e4))
    except Exception as e:  # noqa: BLE001
        out["unavailable_reason"] = "台账不可读：%s: %s" % (type(e).__name__, e)
        return out

    if not rows:
        out["unavailable_reason"] = "台账无可用记录（trades/years 缺失或非法）"
        return out

    out["available"] = True
    out["n"] = len(rows)
    # `n` 是**本窗口**内有效记录数，**不是**历史累计 N（后者由 aggregate() 的
    # Welford 给出）。两者混用就是本项目已犯过的「把一个读数当另一个读数」。
    out["n_is_window_not_history"] = True

    def _agg(sub):
        n = len(sub)
        if not n:
            return None
        shs = sorted(x[1] for x in sub)
        return {
            "n": n,
            "mean_sharpe": round(sum(shs) / n, 4),
            "median_sharpe": round(shs[n // 2], 4),
            "max_sharpe": round(shs[-1], 4),
            "p99_sharpe": round(shs[min(n - 1, int(0.99 * n))], 4),
            "pos_rate": round(100.0 * sum(1 for s in shs if s > 0) / n, 2),
            "mean_turnover_yr": round(sum(x[0] for x in sub) / n, 1),
            "mean_cost_drag": round(sum(x[3] for x in sub) / n, 6),
        }

    # 按换手排序后取十分位 —— 秩分箱，不断言任何阈值
    rows.sort(key=lambda x: x[0])
    q = max(1, len(rows) // 10)
    i = 0
    while i < len(rows):
        chunk = rows[i:i + q]
        a = _agg(chunk)
        if a:
            a["turnover_lo"] = round(chunk[0][0], 1)
            a["turnover_hi"] = round(chunk[-1][0], 1)
            out["by_turnover"].append(a)
        i += q

    tfs: Dict[Any, list] = {}
    for r in rows:
        tfs.setdefault(r[2], []).append(r)
    for tf in sorted(tfs, key=lambda k: -(len(tfs[k]))):
        a = _agg(tfs[tf])
        if a:
            a["tf"] = tf
            out["by_tf"].append(a)
    out["by_tf"] = out["by_tf"][:8]
    return out


def _summarize_cost_curve(d: Dict[str, Any]) -> str:
    """已算好的 digest → 人话。分开是为了 `collect()` 只读一次台账。"""
    if not d.get("available"):
        return explain_cost_curve()
    bins = d.get("by_turnover") or []
    if not bins:
        return explain_cost_curve()
    lo, hi = bins[0], bins[-1]
    best = max(bins, key=lambda b: b.get("mean_sharpe") or 0.0)
    lines = [
        "窗口=%s，n=%s 条（**n 是本窗口数，不是历史累计 N**）" % (d["window"], d["n"]),
        "换手 %d~%d 往返/年：均值 %+.2f，正例率 %.0f%%，年成本 %.1f%%"
        % (lo["turnover_lo"], lo["turnover_hi"], lo["mean_sharpe"],
           lo["pos_rate"], lo["mean_cost_drag"] * 100),
        "峰值档 换手 %d~%d：均值 %+.2f" % (best["turnover_lo"], best["turnover_hi"],
                                          best["mean_sharpe"]),
        "换手 %d~%d：均值 %+.2f，正例率 %.0f%%，年成本 %.1f%%，**该档最大 %+.2f**"
        % (hi["turnover_lo"], hi["turnover_hi"], hi["mean_sharpe"],
           hi["pos_rate"], hi["mean_cost_drag"] * 100, hi["max_sharpe"]),
        "逐 tf 年成本：" + "，".join(
            "%s %.1f%%" % (b["tf"], b["mean_cost_drag"] * 100)
            for b in (d.get("by_tf") or [])),
    ]
    return "\n".join(lines)


def cost_curve_summary(max_lines: int = 20000) -> str:
    """把剖面压成**给日报的一小段人话**（铁律 10：口径在本模块，消费端只渲染）。

    刻意**不**把 `by_turnover` 全表塞进 prompt —— 11 档 × 7 字段会挤占日报预算，
    而日报要回答的问题只有一个："候选池是在赚钱还是在按 X%/年烧钱"。
    取三档（最低换手 / 最优 / 最高换手）+ 逐 tf 年成本，够用且不溢出。
    """
    return _summarize_cost_curve(cost_curve_digest(max_lines=max_lines))


def explain_cost_curve(d: Optional[Dict[str, Any]] = None) -> str:
    """`cost_curve_digest` 的**可读性说明**（铁律 10：静默退化同罪）。

    ⚠️ **2026-09-30 修正一个已上生产的假陈述**（D-071 同类：判据与呈现不一致，
    且正好落在喂给人的文本上）。本函数早先是**无参且无条件**的，恒输出
    「不可读 … 空读数是'没测到'」；而 `collect()` 是**无条件下发**这行注释的，
    生产实测 `cost_curve_digest()` = `available=True`、n=19,259
    ⇒ 日报**同一屏里**前半段在给真实分箱数字、后半段说「没测到」。那不是
    措辞瑕疵，是**在同一份简报里自我否定**。

    现按 `available` 分支：
      · 可读 ⇒ 明说「可读，但 n 只是台账尾部窗口、**不是全史**」
        （`n_is_window_not_history` 是本函数自报的事实，不是我的判断）
      · 不可读 ⇒ 给出 digest 里的**真实** `unavailable_reason`，
        不再硬编码一个可能为假的理由（原先恒写「没有同时带 trades/years 的
        记录」，而真实原因也可能是台账读不出来）
    `d=None` 时现取 digest（与 `cost_curve_summary` 同构）——否则无参调用恒
    判为不可读，等于**没有解释**。
    """
    if d is None:
        d = cost_curve_digest()
    if (d or {}).get("available"):
        return ("换手-成本剖面**可读**（样本 n=%d）。但**这不是全史**：n 只覆盖"
                "台账尾部窗口（n_is_window_not_history=%s）。此时可以说候选池在"
                "高换手端是什么样子，**不能**把它当整段历史，也不要把 n 当总试次数。"
                % (int((d or {}).get("n") or 0),
                   (d or {}).get("n_is_window_not_history")))
    return ("换手-成本剖面不可读：%s。此时**不能**据此断言候选池的成本状况——"
            "空读数是'没测到'，不是'测了合格'。"
            % ((d or {}).get("unavailable_reason") or "原因未给出"))


def passive_baseline_digest(max_lines: int = 20000) -> Dict[str, Any]:
    """**引擎 vs「什么都不做、拿住不动」：同窗口买入持有对照**（铁律 10 唯一观测面）。

    为什么必须存在
    --------------
    `backtest_lib.py:2088-2090` **对每一条试次**都算出了同窗口的买入持有
    基准（`bh_sharpe`）与超额（`excess_sharpe = sharpe - bh_sharpe`，full 窗口，
    与台账里已存的 `sharpe` 同窗口可配对）。但 `trials_ledger.record_results`
    直到 2026-09-30 才把它落盘 ⇒ **此前全史 54,254 条试次，一条都没留下这个数**。

    后果不是"少一列"，而是**「跑赢拿住不动」这个问题系统自己答不了**：它每轮
    算完就扔，任何人想回答都得临时写探针重算一遍，而临时探针是**消费方自建判据**
    （铁律 10 同罪）。本函数是那条自建探针的**正确替代物**。

    口径纪律
    --------
    ① **不重算基准**，只读引擎自己算好的那一列（重算=第二套口径，必然漂）；
    ② **不做任何阈值裁决**——"跑赢率多少算及格"是判断不是测量，本函数只给分布；
    ③ **覆盖不足时必须说"没记"而不是"没赢"**：列是后补的，空读数是数据缺失。

    ⚠️ 本函数读的是**尾部窗口**，不是全史（与 `cost_curve_digest` 同约束），
    且全史没有一条基线 ⇒ 覆盖率会长期从 0 起步，**`coverage_pct` 必须一起读**。
    """
    out: Dict[str, Any] = {
        "available": False, "n": 0, "n_with_baseline": 0, "n_total": 0,
        "coverage_pct": 0.0,
        "window": "trials_ledger 尾部至多 %d 行" % int(max_lines),
        "full_history": False,
        "note": "同窗口买入持有对照：excess_sharpe = sharpe - bh_sharpe"
                "（full 窗口，backtest_lib.py:2090，与已存 sharpe 同窗口配对）",
    }
    rows = []
    total = 0
    try:
        for s in _ledger_tail(max_lines):
            try:
                r = json.loads(s)
            except Exception:  # noqa: BLE001
                continue
            total += 1
            ex = r.get("excess_sharpe")
            if ex is None:
                continue
            try:
                ex = float(ex)
            except (TypeError, ValueError):
                continue
            rows.append((ex, r.get("tf"), r.get("symbol")))
    except Exception as e:  # noqa: BLE001
        out["unavailable_reason"] = "台账不可读：%s: %s" % (type(e).__name__, e)
        return out

    out["n_total"] = total
    out["n_with_baseline"] = len(rows)
    out["coverage_pct"] = round(100.0 * len(rows) / total, 3) if total else 0.0
    if not rows:
        out["unavailable_reason"] = (
            "台账最近 %d 行里**没有任何一条**带 excess_sharpe/bh_sharpe：该列是 "
            "2026-09-30 才补记的，此前由 backtest_lib 算出后直接丢弃。此刻**不能**"
            "据此断言跑赢或跑输「拿住不动」——这是'没记'，不是'测了没赢'。" % total
        )
        return out

    out["available"] = True
    out["n"] = len(rows)

    def _agg(sub):
        n = len(sub)
        if not n:
            return None
        xs = sorted(x[0] for x in sub)
        return {
            "n": n,
            "mean_excess": round(sum(xs) / n, 4),
            "median_excess": round(xs[n // 2], 4),
            "max_excess": round(xs[-1], 4),
            "min_excess": round(xs[0], 4),
            # 「这一格里有多少比例的试次真的跑赢了拿住不动」——不是门禁，是分布
            "beat_rate_pct": round(100.0 * sum(1 for v in xs if v > 0) / n, 2),
        }

    a = _agg(rows)
    if a:
        out["overall"] = a

    for key, name in ((1, "by_tf"), (2, "by_symbol")):
        buckets: Dict[Any, list] = {}
        for r in rows:
            buckets.setdefault(r[key], []).append(r)
        lst = []
        for k, sub in buckets.items():
            b = _agg(sub)
            if b:
                b["name" if name == "by_symbol" else "tf"] = k
                lst.append(b)
        lst.sort(key=lambda x: -(x.get("max_excess") or 0.0))
        out[name] = lst[:8]
    return out


def _summarize_passive_baseline(d: Dict[str, Any]) -> str:
    """已算好的 digest → 人话。分开是为了消费端只读一次台账。"""
    if not d.get("available"):
        return explain_passive_baseline(d)
    lines = [
        "窗口=%s，带基准 %s / 读到 %s 条（覆盖率 %.2f%%——**全史此前一条都没有**，"
        "该列 2026-09-30 才补记）"
        % (d["window"], d["n_with_baseline"], d["n_total"], d["coverage_pct"]),
    ]
    o = d.get("overall") or {}
    if o:
        lines.append(
            "同窗口超额夏普（正=跑赢拿住不动）：均值 %+.3f、中位 %+.3f、"
            "最好 %+.3f、最差 %+.3f，**跑赢比例 %.1f%%**"
            % (o["mean_excess"], o["median_excess"], o["max_excess"],
               o["min_excess"], o["beat_rate_pct"])
        )
    tfs = d.get("by_tf") or []
    if tfs:
        lines.append("逐周期最好超额：" + "，".join(
            "%s %+.3f（跑赢 %.0f%%，n=%d）"
            % (b.get("tf"), b["max_excess"], b["beat_rate_pct"], b["n"])
            for b in tfs))
    syms = d.get("by_symbol") or []
    if syms:
        lines.append("逐标的最好超额（top5）：" + "，".join(
            "%s %+.3f" % (b.get("name"), b["max_excess"]) for b in syms[:5]))
    return "\n".join(lines)


def passive_baseline_summary(max_lines: int = 20000) -> str:
    """压成**给日报的一小段人话**（铁律 10：口径在本模块，消费端只渲染）。"""
    return _summarize_passive_baseline(passive_baseline_digest(max_lines=max_lines))


def explain_passive_baseline(d: Optional[Dict[str, Any]] = None) -> str:
    """`passive_baseline_digest` 的**可读性说明**（铁律 10：静默退化同罪）。

    ⚠️ **2026-09-30 两个缺陷**（都是上线后真机一调就暴露的，不是推演出来的）：
    (1) `d=None` 时早先只做 `(d or {}).get("unavailable_reason")` ⇒ **无参调用
        恒输出「原因未给出」**，而原因明明就在 digest 里。**解释函数解释不出
        原因，等于没解释**。现与 `passive_baseline_summary` 同构，现取 digest。
    (2) 与 `explain_cost_curve` 同一类，且**更要紧**：本列 2026-09-30 才补记，
        覆盖从 **0** 起步。若不按 `available` 分支，`collect()` 一旦开始无
        条件下发本行，**台账刚开始记这列、日报就会开始谎报「不可读」**——
        而那正是本修复要达到的状态。故可读时改说「可读 + 覆盖率必须与结论
        一起读」，空读数才说「没记」。

    两分支都不做阈值裁决（§1.2）：只报覆盖与窗口，不判「跑赢/没跑赢」。
    """
    if d is None:
        d = passive_baseline_digest()
    if (d or {}).get("available"):
        return ("买入持有对照**可读**：%d/%d 条带基准（coverage %.1f%%）。"
                "⚠️ 任何「跑赢/跑输拿住不动」的结论都必须与这个覆盖率一起读；"
                "且 n 只覆盖台账尾部窗口（full_history=%s），不是全史。"
                % (int((d or {}).get("n_with_baseline") or 0),
                   int((d or {}).get("n_total") or 0),
                   float((d or {}).get("coverage_pct") or 0.0),
                   (d or {}).get("full_history")))
    return ("买入持有对照不可读：%s\n"
            "此时**不能**说候选池跑赢/跑输了「什么都不做」——空读数是'没测到'，"
            "不是'测了合格'。"
            % ((d or {}).get("unavailable_reason") or "原因未给出"))


# ── LLM 失败率（§9 #5b，D-103）────────────────────────────────────────────
# ⚠️ **本项的前提已被实测判死**（§9 #5b 原文：「告警不进任何统计口径」⇒ 暗示
# 失败根本没有计数器）。**实际不是**：计数一直都在，只是没人播报：
#   · `llm.py:50      _stats     = {calls, ok, fail, rate_limited, watchdog, truncated}`
#   · `ocexec.py:26   _oc_stats  = {calls, ok, fail}`
#   · `ocserver.py:28 _stats     = {calls, ok, fail, sessions}`
# 且 `llm.py:1040 stats()` 是**公开的聚合适配器**，已把三层并进一个 dict。
# ⇒ 修法是**接线**，不是加计数器；本函数**只委托、不自建判据**（铁律 10）。

_LLM_TIERS = ("llm", "ocexec", "ocserver")


def llm_health_digest() -> Dict[str, Any]:
    """LLM 三层调用计数（唯一观测面）。`available=False` 时**不得**读成「没失败」。

    ⚠️ 静默退化（铁律 10 同罪）：`llm.py:1046-1047` 的聚合器对
    `ocserver` / `ocexec` 的 import 失败是 `except Exception: pass`
    ⇒ **子层会整块消失、且不留任何痕迹**。对「失败率」这种健康指标，那正是
    **fail-open** 方向：层数越少、分母越小，缺失的那层失败**不进分子也不进分母**，
    算出来的失败率反而**偏低**。本函数因此把 `degraded_tiers` 与
    `coverage_complete` 一并报出，并要求摘要层**显式念出**缺哪几层。
    """
    d: Dict[str, Any] = {"available": False, "unavailable_reason": "",
                         "tiers": {}, "degraded_tiers": [], "coverage_complete": False,
                         # ⚠️ 三个计数器全是**进程内**的（`llm.py:50` 等是模块级 dict），
                         # 而本服务有**自回收**（§9 #3：存活 >110 分钟即主动回收、
                         # Restart=always）⇒ 每次重启计数**归零**。
                         # 不写明就会被读成「失败率下降了」——那是重启，不是好转。
                         "window": "since_process_start", "resets_on_restart": True}
    try:
        import llm as _llm
        raw = _llm.stats()
    except Exception as _exc:  # noqa: BLE001 铁律 10：静默退化同罪，必须可见
        d["unavailable_reason"] = "llm.stats() 不可读：%s: %s" % (type(_exc).__name__, _exc)
        return d
    if not isinstance(raw, dict):
        d["unavailable_reason"] = "llm.stats() 返回的不是 dict（%r）" % (type(raw).__name__,)
        return d

    d["tiers"] = {}
    # ⚠️ **我第一版把三层的形状读错了，被自己的判据当场打红**：`llm.stats()`
    # （`llm.py:1040-1048`）的形状**不是**「三个同级的子 dict」——
    # 它是 `s = dict(_stats)` 之后只把 ocserver/ocexec **挂成子 dict**，
    # llm 自身的 counters 在**顶层**。照「`raw[t]` 三层齐取」写，
    # `llm` 层**恒缺**、而判据还会把它报成「退化」——**一个假的降级信号**。
    # ⇒ 判据的形状必须从**被测对象的真实返回**推，不能照名字脑补（§1.1 ④）。
    _core = {k: v for k, v in raw.items() if k not in ("ocserver", "ocexec")}
    if _core:
        d["tiers"]["llm"] = _core
    for t in ("ocexec", "ocserver"):
        if isinstance(raw.get(t), dict):
            d["tiers"][t] = dict(raw[t])
    d["degraded_tiers"] = [t for t in _LLM_TIERS if t not in d["tiers"]]
    d["coverage_complete"] = not d["degraded_tiers"]

    # 只统计**本层自身**的 counters；`watchdog`/`truncated` 无对应分母，不并入 fail。
    tot_calls = tot_fail = 0
    for t, c in d["tiers"].items():
        tot_calls += int(c.get("calls") or 0)
        tot_fail += int(c.get("fail") or 0)
    d["calls"] = tot_calls
    d["fail"] = tot_fail
    d["ok"] = sum(int(c.get("ok") or 0) for c in d["tiers"].values())
    d["fail_rate"] = (tot_fail / tot_calls) if tot_calls else None
    # 分层明细：哪一层的失败在拖后腿，只看合计是看不出来的。
    d["by_tier"] = {
        t: {"calls": int(c.get("calls") or 0), "fail": int(c.get("fail") or 0),
            "ok": int(c.get("ok") or 0),
            "fail_rate": (int(c.get("fail") or 0) / int(c.get("calls") or 0))
            if int(c.get("calls") or 0) else None}
        for t, c in d["tiers"].items()
    }
    d["extra"] = {k: v for k, v in raw.items()
                  if k not in _LLM_TIERS and isinstance(v, (int, float))}
    d["available"] = True
    return d


def llm_health_summary(d: Optional[Dict[str, Any]] = None) -> str:
    """给日报的一小段人话（铁律 10：口径在本模块，消费端只渲染）。

    刻意**不**逐键展开：日报要回答的只有一个问题——「LLM 这条腿今天断没断」。

    `d` 供 `collect()` 把已取好的 digest 传进来：零参调用会**自己再读一遍计数器**，
    那会让同一次 `collect()` 里的 digest 与摘要**不是同一时刻的快照**，
    而计数器是进程内可变全局量（`llm.py:50`）⇒ 摘要可能对不上上面那栏的数。
    零参调用保留兼容（外部/测试可以单独用），但**消费端必须传 d**。
    """
    if d is None:
        d = llm_health_digest()
    if not d.get("available"):
        return "LLM 失败率不可读：%s（空读数不是'没失败'）" % (d.get("unavailable_reason") or "原因未给出")
    head = ("LLM 调用 %d 次 / 失败 %d 次（失败率 %s）。"
            % (d["calls"], d["fail"],
               "%.1f%%" % (100.0 * d["fail_rate"]) if d.get("fail_rate") is not None else "—"))
    tail = ""
    if not d.get("coverage_complete"):
        # 缺层必须念出来：否则读者会把「少了一层」当成「那层没失败」。
        tail = " ⚠️**只覆盖 %d/%d 层，缺 %s** ⇒ 失败率**偏低**，不可当全量。" % (
            len(d["tiers"]), len(_LLM_TIERS), "/".join(d["degraded_tiers"]))
    return head + tail + "（进程启动以来；**服务自回收会归零**，两次读数下降可能是重启）"


def explain_llm_health(d: Optional[Dict[str, Any]] = None) -> str:
    """`llm_health_digest` 的**可读性说明**（铁律 10：静默退化同罪，必须有 explain_*）。

    两个分支都不做阈值裁决（§1.2 不得拿拟合出来的阈值当门禁）：
    只报计数、覆盖与缺层，**不判**「失败率算不算高」。
    """
    if d is None:
        d = llm_health_digest()
    if not (d or {}).get("available"):
        return ("LLM 失败率不可读：%s。此时**不能**说 LLM 腿是好的——"
                "空读数是'没测到'，不是'测了没断'。"
                % ((d or {}).get("unavailable_reason") or "原因未给出"))
    parts = ["LLM 失败率**可读**（计数口径来自 `llm.py:50` / `ocexec.py:26` / "
             "`ocserver.py:28` 三个既有计数器，本模块只委托、不自建判据）。"]
    for t, c in sorted((d or {}).get("by_tier", {}).items()):
        parts.append("%s: %d/%d 失败（%s）" % (
            t, c["fail"], c["calls"],
            "%.1f%%" % (100.0 * c["fail_rate"]) if c.get("fail_rate") is not None else "—"))
    if not (d or {}).get("coverage_complete"):
        parts.append("⚠️**缺层 %s**（`llm.py:1046-1047` 对 import 失败是 "
                     "`except Exception: pass`）⇒ 合计失败率**偏低**，"
                     "不可当全量读。" % "/".join((d or {}).get("degraded_tiers") or []))
    parts.append("本函数**不判**失败率算不算高（§1.2）。")
    if (d or {}).get("resets_on_restart"):
        parts.append("⚠️计数是**进程启动以来**的，服务自回收（§9 #3，>110 分钟）"
                     "会**归零** ⇒ 两次读数下降可能是**重启**，不是好转。")
    return "；".join(parts)


# ---------------------------------------------------------------------------
# D-117：`change_governance` 的出口（**只记来源，不判对错** —— 铁律 10）
# ---------------------------------------------------------------------------
_GOV_SOURCES = (
    ("guard_audit", "AUDIT_FILE"),
    ("operator_authz", "AUTHZ_FILE"),
    ("zone_proposals", "PROPOSAL_FILE"),
)


def _gov_sources(guard_mod) -> Dict[str, Any]:
    """三个来源文件各自**存不存在、多大、最后改于何时**。

    为什么必须有这一栏（D-117）：`state.read_json` 对**文件不存在**与
    **文件损坏**一律返回默认值，`guard.audit_entries()` / `zone_proposals()`
    于是都给 `[]` —— 消费方只能读成「自愈层从未撞禁区 / 没有待裁提案」，
    读不出「**不知道**」。真机 2026-10-01 实测：`evolution/zone_proposals.json`
    **不存在**，而治理面照报 `pending_zone_proposals: 0`。
    本函数**只记来源事实，不做任何判据**（铁律 10：判据仍在 guard 侧）。
    """
    from pathlib import Path
    out: Dict[str, Any] = {}
    for label, attr in _GOV_SOURCES:
        raw = getattr(guard_mod, attr, None)
        try:
            st = Path(str(raw)).stat() if raw is not None else None
        except FileNotFoundError:
            # 缺失是**已知事实**（`exists=False`），不是「读不到」（`exists=None`）——
            # 把两者混同就是我正在修的那个失效，只是下沉了一层。
            out[label] = {"path": str(raw), "exists": False, "bytes": 0,
                          "mtime": None}
            continue
        except Exception as e:  # noqa: BLE001
            out[label] = {"path": str(raw), "exists": None,
                          "error": "%s: %s" % (type(e).__name__, e)}
            continue
        out[label] = {
            "path": str(raw),
            "exists": st is not None,
            "bytes": (st.st_size if st is not None else 0),
            "mtime": (time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime))
                      if st is not None else None),
        }
    return out


def _gov_assign(out: Dict[str, Any], guard_mod, limit: int) -> None:
    """把三次读取**全部取到手**再一次性落 `out`（D-117 的核心动作）。

    任一读取抛异常时 `out` 完全没被改过 —— 上层于是走
    `_gov_unavailable()`，而不是拿着「半份真 + 半份空」出去充可用。
    """
    g = guard_mod.status()
    d = guard_mod.audit_entries(limit)
    z = guard_mod.zone_proposals("pending", limit)
    out["guard"] = g
    out["recent_decisions"] = d
    out["pending_zone_proposals"] = z
    out["available"] = True
    out["note"] = _gov_note(out)


def _gov_note(out: Dict[str, Any]) -> str:
    """人读说明：**空列表必须能与「读不到」区分开**（铁律 14③② 产物写明缺失）。"""
    src = out.get("sources") or {}
    missing = [lbl for lbl, _ in _GOV_SOURCES
               if (src.get(lbl) or {}).get("exists") is not True]
    if not missing:
        return "改码治理面：禁区授权与自愈改码裁决留痕（三个来源文件均在）"
    return ("改码治理面：禁区授权与自愈改码裁决留痕。⚠️ 来源文件缺失/不可读："
            "%s ⇒ 下列空列表**读作「不知道有没有」，不是「没有」**。"
            % "/".join(missing))


def _gov_unavailable(out: Dict[str, Any], exc: BaseException,
                     why: str) -> Dict[str, Any]:
    """fail-closed 出口：**绝不在读取失败时留下 `available=True`**（D-117）。

    方向依据（D-110）：`available` 是这一栏的**可用性断言**。读取失败时
    把它留成 True 再配三个空列表，等于凭空开出一张「禁区没被改过 /
    自愈层没撞墙 / 没有待裁提案」的干净证明。
    ⚠️ 方向**不可照抄**到「来源文件缺失」上：`zone_proposals.json` 常态就是
    不存在（没人提过禁区提案时），把它翻成 `available=False` 等于**永久
    不可用** ⇒ 刷屏比沉默更糟。故缺失走 `sources` + `note` **显式化**。
    铁律 14③ 三件套：① 显式标来源 → `unavailable_reason` ② 产物写明缺失
    → 本函数 + `explain_change_governance` ③ `log.warning`。
    """
    out["available"] = False
    out["unavailable_reason"] = "%s：%s: %s" % (why, type(exc).__name__, exc)
    out["guard"] = {}
    out["recent_decisions"] = []
    out["pending_zone_proposals"] = []
    log.warning("改码治理面不可用（%s ⇒ 本次不报治理结论）：%s: %s",
                why, type(exc).__name__, exc)
    return out


def explain_change_governance(d: Optional[Dict[str, Any]] = None) -> str:
    """`change_governance` 的**可读性说明**（铁律 10：静默降级必须有 explain_*）。

    为什么必须有：这一栏的**空列表**在消费方眼里等于「禁区没被改过 /
    自愈层没撞墙 / 没有待裁提案」，而 `read_json` 对**文件不存在**与
    **文件损坏**同回默认值 ⇒ 空列表分不清「没有」与「不知道」。
    所以本函数第一句就说清是哪种。
    """
    if d is None:
        d = change_governance()
    if not (d or {}).get("available"):
        return ("改码治理面**不可读**：%s。此时**不能**说「禁区没被改过」——"
                "读不到留痕 ≠ 没有留痕。"
                % ((d or {}).get("unavailable_reason") or "原因未给出"))
    src = d.get("sources") or {}
    missing = [lbl for lbl, _ in _GOV_SOURCES
               if (src.get(lbl) or {}).get("exists") is not True]
    parts = ["改码治理面**可读**：近 %d 条守卫裁决 / %d 条待裁禁区提案"
             % (len(d.get("recent_decisions") or []),
                len(d.get("pending_zone_proposals") or []))]
    if missing:
        parts.append("⚠️**来源文件缺失或不可读：%s** ⇒ 对应列表的「空」只能读作"
                     "**「不知道」**，不能读作「没有」" % "/".join(missing))
    return "；".join(parts)


# =============================================================================
# D-124（2026-10-17）「近 N 天」：⑨ 试次级永续日聚合 + ⑩ 产出面
#
# 为什么这一节必须存在 —— 用户 2026-10-17 问「近 30 天产出有没有正收益」，
# 而这个问题当时**结构性不可答**（不是"没记"）：
#   · `evolution/trials_ledger.jsonl` 只剩 **2.23 天 / 37,504 行**（cycle 10768~12271），
#     `_prune()` 口径 MAX=60000/RETAIN=20000 ⇒ 上限 1.2~3.6 天；
#   · 30 天窗口里 **76% 的日子一行明细都没有**，活下来的只有 Welford 的 n/mean/m2
#     —— **有矩，没有"哪一天"**；
#   · 整张台账此前**没有时间列**。
# 本节读的两件事：⑨ `trials_ledger` 在行还活着时累进的**永续日聚合**
# （不随裁剪消失，是"近 N 天"唯一来源）；⑩ 三块**不同口径**的产出面
# （终审动作 / 交付物 / 种群样本外），各带覆盖率。
#
# ⚠️ **本节代码全部追加在文件末尾，正文只在两处做单行内容替换**
# （`:451` 的栏数说明、`:549` 的 `**_d124_columns()`）：本文件有 20+ 条锚点按
# **行号**定位（496/529/560/573/612/660/671/684/707/720/723/759/778/781/926/941/
# 969/1060/1186…），在正文中间插一行会让它们全部漂移 ⇒ `scripts/check_claims.py`
# 当场报违规（D-119：漂移 = 证据失效）。同理，**顶部没有新增 import**
# （`import os` / `Path` 一律在函数内就地导入，与本文件既有的
# `import config` / `import trials_ledger` 风格一致）。
# =============================================================================


def _evolution_file(name):
    """`evolution/` 下某个产物的路径（**路径真源仍是 trials_ledger**，不另写一份）。"""
    from pathlib import Path
    import trials_ledger
    return Path(trials_ledger.ledger_path()).parent / name


def trials_daily_digest(days: int = 30) -> Dict[str, Any]:
    """**近 N 天的试次级读数**（口径：永续日聚合表，**非 24h**、非单轮）。

    口径纪律
    --------
    ① **只有聚合量**：`n` 是必读项——单条试次**不可反推**，本表也不是明细来源；
    ② **不做阈值裁决**：正收益率多少算及格是判断，不是测量（§1.2）；
    ③ **覆盖不足说"没记满"，不说"没赚钱"**：D-124 之前落盘的行**没有 ts**，
       无法按天归属 ⇒ `days_covered` 会长期小于 `days_requested`，这是数据缺口。
    """
    out: Dict[str, Any] = {
        "available": False,
        "window": "最近 %d 天（本地日期，含今日）" % int(days),
        "days_requested": int(days),
        "days_covered": 0,
        "source": "evolution/trials_daily.json（D-124 永续日聚合；写入端在裁剪前累进）",
        "n": 0, "n_sharpe_pos": 0, "pos_rate_pct": None,
        "mean_sharpe": None, "max_sharpe": None, "min_sharpe": None,
        "n_trades_pos": 0, "zero_trade_pct": None,
        "n_with_baseline": 0, "baseline_coverage_pct": None,
        "n_excess_pos": 0, "beat_rate_pct": None,
        "mean_excess": None, "max_excess": None,
        "by_tf": [], "by_template": [],
        "note": ("试次级分布：正 Sharpe 比例、跑赢买入持有比例（该列 2026-09-30 才补记，"
                 "覆盖率必须一起读）、按周期/按族分格。**不是**终审判决，也不是实盘收益。"),
    }
    try:
        import trials_ledger
        snap = trials_ledger.rollup_snapshot(days=int(days))
    except Exception as e:  # noqa: BLE001
        out["unavailable_reason"] = "日聚合表不可读：%s: %s" % (type(e).__name__, e)
        log.warning("[STATS-DEGRADED] source=trials_daily err=%s: %s "
                    "action=unavailable", type(e).__name__, e)
        return out

    if not snap.get("available"):
        out["unavailable_reason"] = (
            "日聚合表不可用（%s）。**这是「没记」，不是「测了没赚」**："
            "D-124 之前落盘的行没有 ts、无法按天归属，该表从 D-124 起才有数据 ⇒ "
            "覆盖率必然从很少几天起步。" % (snap.get("reason") or "原因未给出"))
        return out

    daymap = snap["days"]
    out["available"] = True
    out["days_covered"] = len(daymap)
    ds = sorted(daymap)
    out["window"] = "聚合表内最近 %d 天：%s ~ %s（请求 %d 天）" % (
        len(ds), ds[0], ds[-1], int(days))
    out["updated_at"] = snap.get("updated_at")
    out["days_missing"] = max(0, int(days) - len(ds))

    tot = {k: 0 for k in ("n", "n_sharpe_pos", "sum_sharpe", "n_with_baseline",
                          "n_excess_pos", "sum_excess", "n_trades_pos")}
    mx = {"sharpe": None, "excess": None}
    mn = {"sharpe": None}
    per_tf: Dict[str, Dict[str, float]] = {}
    per_tpl: Dict[str, Dict[str, float]] = {}
    for day in ds:
        b = daymap[day] or {}
        for k in tot:
            v = b.get(k)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                tot[k] += v
        for src, dst in (("max_sharpe", "sharpe"), ("max_excess", "excess")):
            v = b.get(src)
            if isinstance(v, (int, float)):
                mx[dst] = v if mx[dst] is None else max(mx[dst], v)
        v = b.get("min_sharpe")
        if isinstance(v, (int, float)):
            mn["sharpe"] = v if mn["sharpe"] is None else min(mn["sharpe"], v)
        for key, cb in (b.get("by") or {}).items():
            if "|" not in str(key):
                continue
            tpl, tf = str(key).split("|", 1)
            for bucket, name in ((per_tf, tf), (per_tpl, tpl)):
                d = bucket.setdefault(name, {"n": 0, "n_sharpe_pos": 0, "sum_sharpe": 0.0,
                                             "n_with_baseline": 0, "n_excess_pos": 0,
                                             "sum_excess": 0.0, "max_sharpe": None})
                for k in ("n", "n_sharpe_pos", "n_with_baseline", "n_excess_pos"):
                    v = cb.get(k)
                    if isinstance(v, (int, float)):
                        d[k] += v
                for sk in ("sum_sharpe", "sum_excess"):
                    v = cb.get(sk)
                    if isinstance(v, (int, float)):
                        d[sk] += v
                v = cb.get("max_sharpe")
                if isinstance(v, (int, float)):
                    d["max_sharpe"] = v if d["max_sharpe"] is None else max(d["max_sharpe"], v)

    n = int(tot["n"])
    out.update({
        "n": n,
        "n_sharpe_pos": int(tot["n_sharpe_pos"]),
        "pos_rate_pct": round(100.0 * tot["n_sharpe_pos"] / n, 2) if n else None,
        "mean_sharpe": round(tot["sum_sharpe"] / n, 4) if n else None,
        "max_sharpe": mx["sharpe"], "min_sharpe": mn["sharpe"],
        "n_trades_pos": int(tot["n_trades_pos"]),
        "zero_trade_pct": round(100.0 * (n - tot["n_trades_pos"]) / n, 2) if n else None,
        "n_with_baseline": int(tot["n_with_baseline"]),
        "baseline_coverage_pct": (round(100.0 * tot["n_with_baseline"] / n, 2)
                                  if n else None),
        "n_excess_pos": int(tot["n_excess_pos"]),
        "beat_rate_pct": (round(100.0 * tot["n_excess_pos"] / tot["n_with_baseline"], 2)
                          if tot["n_with_baseline"] else None),
        "mean_excess": (round(tot["sum_excess"] / tot["n_with_baseline"], 4)
                        if tot["n_with_baseline"] else None),
        "max_excess": mx["excess"],
    })
    for bucket, name in ((per_tf, "by_tf"), (per_tpl, "by_template")):
        rows = []
        for k, d in bucket.items():
            nn = int(d["n"])
            field = "tf" if name == "by_tf" else "template"
            rows.append({field: k, "n": nn,
                         "pos_rate_pct": round(100.0 * d["n_sharpe_pos"] / nn, 2) if nn else None,
                         "mean_sharpe": round(d["sum_sharpe"] / nn, 4) if nn else None,
                         "max_sharpe": d["max_sharpe"],
                         "beat_rate_pct": (round(100.0 * d["n_excess_pos"] / d["n_with_baseline"], 2)
                                           if d["n_with_baseline"] else None),
                         "n_with_baseline": int(d["n_with_baseline"])})
        rows.sort(key=lambda r: -(r["n"] or 0))
        out[name] = rows[:10]
    return out


def _summarize_trials_daily(d: Dict[str, Any]) -> str:
    if not (d or {}).get("available"):
        return explain_trials_daily(d)
    lines = ["窗口=%s（覆盖 %d/%d 天）" % (d.get("window"), d.get("days_covered", 0),
                                          d.get("days_requested", 0)),
             "n=%s 条试次：Sharpe>0 **%s%%**，均值 %s，最好 %s"
             % (d.get("n"), d.get("pos_rate_pct"), d.get("mean_sharpe"),
                d.get("max_sharpe"))]
    if d.get("n_with_baseline"):
        lines.append("带买入持有基准 %s 条（覆盖 %s%%）：跑赢 **%s%%**，超额均值 %s，最好 %s"
                     % (d.get("n_with_baseline"), d.get("baseline_coverage_pct"),
                        d.get("beat_rate_pct"), d.get("mean_excess"), d.get("max_excess")))
    else:
        lines.append("买入持有对照：**没记**（该列 2026-09-30 才补记）——"
                     "不得读成「测了没赢」")
    return " / ".join(str(x) for x in lines)


def trials_daily_summary(days: int = 30) -> str:
    return _summarize_trials_daily(trials_daily_digest(days))


def explain_trials_daily(d: Optional[Dict[str, Any]] = None) -> str:
    """可读性说明（铁律 10：静默退化同罪）。两个分支**都不做阈值裁决**。"""
    if d is None:
        d = trials_daily_digest()
    if not (d or {}).get("available"):
        return ("「近 N 天」试次级读数不可用：%s。此时**不能**说这段时间没赚钱——"
                "空读数是'没记'，不是'测了没赚'。"
                % ((d or {}).get("unavailable_reason") or "原因未给出"))
    parts = ["试次级读数**可读**（来源=%s；只有聚合量，单条试次不可反推）"
             % (d or {}).get("source")]
    miss = (d or {}).get("days_missing")
    if miss:
        parts.append("⚠️请求 %d 天、聚合表只有 %d 天**有数据**（缺 %d 天）——"
                     "D-124 之前落盘的行没有 ts，无法按天归属，这是数据缺口不是'没产出'"
                     % ((d or {}).get("days_requested"), (d or {}).get("days_covered"), miss))
    zt = (d or {}).get("zero_trade_pct")
    if zt:
        parts.append("其中 %s%% 是 trades==0 的**结构性零**（未成交），不是噪声抽样" % zt)
    parts.append("本函数**不判**正收益率算不算好（§1.2）")
    return "；".join(parts)


def research_output_digest(days: int = 30, max_snapshots: int = 200) -> Dict[str, Any]:
    """**近 N 天的产出面**（三块**不同口径**，各带标签，**不得跨块引用**）。

    ① `gate_actions`  —— 终审动作计数（`evolution/audit.json` 环形 1000 条，按 `at` 过滤）。
       这是"有没有东西通过终审"的**权威**来源：`validate` 计数为 0 就是 0。
    ② `deliverables`  —— 交付目录 `策略产出/` 的最新 mtime 与年龄（**人工可见的产出**）。
    ③ `population_oos` —— `research_archive/snapshots/` 的种群样本外读数，**抽样**
       （`n_sampled`/`n_total_on_disk` 一并给出，抽样必然低估"不同候选数"）。

    ⚠️ 三块**口径不同的东西**：①是动作、②是交付物、③是种群读数。
    把它们混成一句话就是 D-064 那类事故（把邻点对照说成终审判决）。
    """
    import os
    out: Dict[str, Any] = {
        "available": False,
        "window": "最近 %d 天" % int(days),
        "days_requested": int(days),
        "note": ("产出面三块**不同口径**：①终审动作（audit.json，1000 条环形）"
                 "②交付物（策略产出/ 最新 mtime）③种群样本外读数（快照**抽样**）。"
                 "各自带覆盖率，**不得跨块引用**。"),
    }
    ok_any = False

    # ---- ① 终审动作 ----
    gate: Dict[str, Any] = {"available": False}
    try:
        p = _evolution_file("audit.json")
        with open(p, encoding="utf-8") as f:
            recs = json.load(f)
        if not isinstance(recs, list):
            raise ValueError("audit.json 顶层不是 list（%s）" % type(recs).__name__)
        cut = time.time() - 86400 * int(days)
        by_action: Dict[str, int] = {}
        last_validate = None
        in_win = 0
        for r in recs:
            if not isinstance(r, dict):
                continue
            at = str(r.get("at") or "")
            ts = None
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
                try:
                    ts = time.mktime(time.strptime(at[:19], fmt))
                    break
                except Exception:  # noqa: BLE001
                    continue
            if ts is None or ts < cut:
                continue
            in_win += 1
            a = str(r.get("action") or "?")
            by_action[a] = by_action.get(a, 0) + 1
            if a == "validate" and (last_validate is None or at > last_validate):
                last_validate = at
        gate = {"available": True, "n_records_total": len(recs), "n_in_window": in_win,
                "by_action": by_action, "passed": int(by_action.get("validate", 0)),
                "last_validate_at": last_validate,
                "oldest_record_at": str((recs[0] or {}).get("at") or "") if recs else "",
                "ring_note": ("audit.json 是 1000 条**环形**；最老一条早于窗口 ⇒ "
                              "窗口内不截断（若最老一条晚于窗口起点则读数为下限）")}
        ok_any = True
    except Exception as e:  # noqa: BLE001
        gate = {"available": False, "reason": "%s: %s" % (type(e).__name__, e)}
        log.warning("[STATS-DEGRADED] source=audit.json err=%s: %s "
                    "action=gate_actions_unavailable", type(e).__name__, e)
    out["gate_actions"] = gate

    # ---- ② 交付物 ----
    deliv: Dict[str, Any] = {"available": False}
    try:
        import config
        d = config.D_DELIVER
        # 三态（D-117 同一课）：目录不存在 ≠ 目录是空的 ≠ 读不到。
        # `os.walk` 对**不存在的目录**静默返回空 ⇒ 会把「从未交付」渲染成
        # 「目录是空的」，两者在人看来完全不同（本判据第一版就被自己的测试抓到）。
        exists = os.path.isdir(str(d))
        newest, n_files = None, 0
        if exists:
            for root, _dirs, files in os.walk(str(d)):
                for fn in files:
                    n_files += 1
                    try:
                        mt = os.path.getmtime(os.path.join(root, fn))
                    except OSError:
                        continue
                    if newest is None or mt > newest[0]:
                        newest = (mt, os.path.join(root, fn))
        if newest:
            age = (time.time() - newest[0]) / 86400.0
            deliv = {"available": True, "exists": True, "n_files": n_files,
                     "newest_at": time.strftime("%Y-%m-%d %H:%M:%S",
                                                time.localtime(newest[0])),
                     "newest_path": newest[1], "age_days": round(age, 2),
                     "in_window": bool(age <= int(days))}
        else:
            deliv = {"available": True, "exists": exists, "n_files": 0,
                     "newest_at": None, "age_days": None, "in_window": False,
                     "reason": ("交付目录**不存在**（%s）——从未交付或已被清理；"
                                "这是事实，不是读不到" % d) if not exists else
                               ("交付目录存在但**没有任何文件**（%s）" % d)}
        ok_any = True
    except Exception as e:  # noqa: BLE001
        deliv = {"available": False, "reason": "%s: %s" % (type(e).__name__, e)}
        log.warning("[STATS-DEGRADED] source=D_DELIVER err=%s: %s "
                    "action=deliverables_unavailable", type(e).__name__, e)
    out["deliverables"] = deliv

    # ---- ③ 种群样本外读数（抽样） ----
    pop: Dict[str, Any] = {"available": False, "sampled": True}
    try:
        from pathlib import Path
        import archive
        snapdir = Path(str(archive.archive_dir())) / "snapshots"
        entries = []
        with os.scandir(str(snapdir)) as it:
            for de in it:
                if not de.name.startswith("c") or not de.name.endswith(".json"):
                    continue
                try:
                    cyc = int(de.name[1:-5])
                    mt = de.stat().st_mtime
                except (ValueError, OSError):
                    continue
                entries.append((cyc, mt, de.path))
        entries.sort()
        cut = time.time() - 86400 * int(days)
        win = [e for e in entries if e[1] >= cut]
        step = max(1, len(win) // max(1, int(max_snapshots)))
        sel = win[::step][:int(max_snapshots)]
        n_pos_cycles = 0
        bests: List[float] = []
        keys_pos = set()
        n_validated = 0
        n_credible = 0
        for _cyc, _mt, path in sel:
            try:
                with open(path, encoding="utf-8") as f:
                    snap = json.load(f)
            except Exception:  # noqa: BLE001
                continue
            n_validated = max(n_validated,
                              int((snap.get("counts") or {}).get("validated") or 0))
            best = None
            hit = False
            for e in snap.get("population") or []:
                m = (e or {}).get("metrics") or {}
                s = m.get("oos_sharpe")
                if not isinstance(s, (int, float)) or isinstance(s, bool):
                    continue
                if best is None or s > best:
                    best = s
                tr = m.get("oos_trades") or 0
                if s > 0 and tr > 0:
                    hit = True
                    keys_pos.add(str(e.get("key"))[:120])
                    if tr >= 50 and (m.get("oos_total_return") or 0) > 0.2:
                        n_credible += 1
            if hit:
                n_pos_cycles += 1
            if best is not None:
                bests.append(float(best))
        bests.sort()

        def _q(frac):
            if not bests:
                return None
            i = min(len(bests) - 1, int(frac * (len(bests) - 1)))
            return round(bests[i], 3)

        pop = {"available": True, "sampled": True,
               "n_snapshots_total_on_disk": len(entries),
               "n_snapshots_in_window": len(win),
               "n_sampled": len(sel),
               "sampling_note": ("按 cycle 等间隔抽样（step=%d）；快照由同一份实现写出，"
                                 "抽样不影响自述，但**必然低估**不同候选数" % step),
               "cycles_with_positive_oos": n_pos_cycles,
               "cycles_sampled_with_metrics": len(bests),
               "cycle_best_oos_sharpe": {"median": _q(0.5), "p90": _q(0.9),
                                         "max": (round(bests[-1], 3) if bests else None)},
               "n_distinct_positive_oos_keys": len(keys_pos),
               "n_entries_oos_ret_gt20pct_trades_ge50": n_credible,
               "max_validated_count_seen": n_validated}
        ok_any = True
    except Exception as e:  # noqa: BLE001
        pop = {"available": False, "sampled": True,
               "reason": "%s: %s" % (type(e).__name__, e)}
        log.warning("[STATS-DEGRADED] source=research_archive err=%s: %s "
                    "action=population_oos_unavailable", type(e).__name__, e)
    out["population_oos"] = pop
    out["available"] = ok_any
    return out


def _summarize_research_output(d: Dict[str, Any]) -> str:
    if not (d or {}).get("available"):
        return explain_research_output(d)
    bits = []
    g = (d or {}).get("gate_actions") or {}
    if g.get("available"):
        bits.append("近窗口终审动作 %s 条：%s（**通过 validate=%d**）"
                    % (g.get("n_in_window"), g.get("by_action"), g.get("passed", 0)))
        bits.append("最近一次通过：%s" % (g.get("last_validate_at") or "窗口内没有"))
    dl = (d or {}).get("deliverables") or {}
    if dl.get("available"):
        bits.append("交付目录最新一件：%s（%s 天前%s）"
                    % (dl.get("newest_at") or "空", dl.get("age_days"),
                       "，在窗口内" if dl.get("in_window") else "，**窗口内无交付**"))
    p = (d or {}).get("population_oos") or {}
    if p.get("available"):
        cb = p.get("cycle_best_oos_sharpe") or {}
        bits.append("种群快照抽样 %s/%s 轮：含正样本外读数的轮 %s 轮，"
                    "逐轮最好 oos_sharpe 中位 %s / p90 %s / 最大 %s（**抽样**，非全量）"
                    % (p.get("n_sampled"), p.get("n_snapshots_in_window"),
                       p.get("cycles_with_positive_oos"), cb.get("median"),
                       cb.get("p90"), cb.get("max")))
    return " / ".join(str(x) for x in bits)


def research_output_summary(days: int = 30) -> str:
    return _summarize_research_output(research_output_digest(days=days))


def explain_research_output(d: Optional[Dict[str, Any]] = None) -> str:
    """可读性说明（铁律 10）。同样**不做阈值裁决**、不判"这算不算好消息"。"""
    if d is None:
        d = research_output_digest()
    if not (d or {}).get("available"):
        return ("产出面不可读（三块都没读到）：%s。此时**不能**说'这段时间没有产出'——"
                "读不到 ≠ 没有。" % ((d or {}).get("note") or "原因未给出"))
    parts = ["产出面**部分可读**（口径见 note，三块不得跨块引用）"]
    for name, label in (("gate_actions", "终审动作"), ("deliverables", "交付物"),
                        ("population_oos", "种群样本外")):
        blk = (d or {}).get(name) or {}
        if blk.get("available"):
            parts.append("%s：可读" % label)
        else:
            parts.append("%s：**读不到**（%s）——按'不知道'处理，不得读成'没有'"
                         % (label, blk.get("reason") or "原因未给出"))
    p = (d or {}).get("population_oos") or {}
    if p.get("sampled"):
        parts.append("种群块是**抽样**（%s），逐轮最好值是**该轮 10 条里的最大**，"
                     "不是全历史最大，也不能当门槛用" % (p.get("sampling_note") or "等间隔"))
    g = (d or {}).get("gate_actions") or {}
    if g.get("available") and g.get("passed", 0) == 0:
        parts.append("⚠️窗口内 `validate` 计数为 0 —— 这是**动作计数**（权威），"
                     "但它只说明'没通过'，不说明'为什么没通过'（拒因看 final_gate 栏）")
    return "；".join(parts)


def _d124_columns() -> Dict[str, Any]:
    """`collect()` 的第 ⑨⑩ 栏（D-124）。**唯一新增栏的装配点**。

    | 栏 | 口径 | 来源 |
    |---|---|---|
    | `trials_daily` | 近 N 天**试次级**分布（非 24h、非历史累计） | 永续日聚合表（写入端在裁剪前累进） |
    | `research_output` | 近 N 天**产出面**（终审动作 / 交付物 / 种群样本外，三块不同口径） | audit.json + 策略产出/ + research_archive |

    ⚠️ ⑨ 与 ⑩ **口径不同，不得跨栏引用**；两栏都只读一次（`collect()` 用
    `**_d124_columns()` 一次装配完，避免摘要与栏不是同一份快照——D-107 的同一课）。
    """
    td = trials_daily_digest()
    ro = research_output_digest()
    return {
        "trials_daily": td,
        "trials_daily_summary": _summarize_trials_daily(td),
        "trials_daily_note": explain_trials_daily(td),
        "research_output": ro,
        "research_output_summary": _summarize_research_output(ro),
        "research_output_note": explain_research_output(ro),
    }

def objective_floor_digest(max_lines: int = 20000) -> Dict[str, Any]:
    """三条底线（非对称盈亏比 / 高换手 / 周内持仓）在最近试次上的达成情况。

    董事会指令定的**底线**（`docs/design/设计修订01_三条底线与董事会通道.md`）：
    任何放宽阶梯都不得触及；要改必须走 CEO→董事会申请通道。

    判据**不在本函数里写**，一律委托 `objective_floor`（铁律 10：观测口径单一真源）；
    台账读取复用 `_ledger_tail()`，不另发明第二份。

    ⚠️ `payoff_realized` 与 `hold_days` 两列 2026-11-02 才加进台账，存量行没有
    ⇒ 对历史数据 F1 会大量返回 UNKNOWN。**UNKNOWN 不是通过**，摘要里必须分开数。
    """
    import objective_floor as _of

    counts = {"PASS": 0, "FAIL": 0, "UNKNOWN": 0}
    per = {k: {"PASS": 0, "FAIL": 0, "UNKNOWN": 0} for k in _of.FLOORS}
    n = 0
    try:
        rows = _ledger_tail(max_lines)
    except Exception as e:
        return {"available": False, "reason": "台账不可读: %r" % (e,),
                "note": "读不到不等于通过"}

    for row in rows:
        if isinstance(row, str):
            try:
                row = json.loads(row)
            except Exception:
                continue
        if not isinstance(row, dict):
            continue
        n += 1
        r = _of.check(row)
        if r["all_pass"]:
            counts["PASS"] += 1
        elif r["any_fail"]:
            counts["FAIL"] += 1
        else:
            counts["UNKNOWN"] += 1
        for k in _of.FLOORS:
            per[k][r[k]["status"]] += 1

    return {
        "available": n > 0,
        "n_rows": n,
        "counts": counts,
        "per_floor": per,
        "floors": {k: {"label": v["label"], "field": v["field"],
                       "kind": v["kind"], "value": v["value"], "why": v["why"]}
                   for k, v in _of.FLOORS.items()},
        "all_pass_pct": (100.0 * counts["PASS"] / n) if n else None,
        "note": ("UNKNOWN 不计入通过" if counts["UNKNOWN"] else "全部行均可度量"),
    }


def explain_objective_floor(d: Dict[str, Any]) -> str:
    """一行中文解释（供日报/降级简报使用）。"""
    if not d or not d.get("available"):
        return "底线：读不到台账（不等于通过）"
    c = d["counts"]
    pct = d.get("all_pass_pct")
    return ("底线达成 %d/%d%s｜违反=%d｜度量不到=%d"
            % (c["PASS"], d["n_rows"],
               "" if pct is None else "(%.1f%%)" % pct,
               c["FAIL"], c["UNKNOWN"]))
