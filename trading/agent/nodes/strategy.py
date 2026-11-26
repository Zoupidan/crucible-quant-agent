"""假设生成节点：因子中台组合提案 + 知识库 + 种群变异 + LLM 提案 + 网格多样性。

【核心演化架构（2026-08-30 因子中台改造）】：
1. 标的严格限定：以 BTCUSDT 专注（单标的硬约束）。
2. 组合策略优先：优先提出 factor_combo（多因子加权合成 / 投票共识 / 状态门控）。
3. 注入因子库与因子评价元数据（IC / Rank IC / 状态依赖 IC / 相关性）。
4. 兼容 D-012 自创因子插件通道 (new_signal) 经沙箱三道门注册。
"""
import config
from config import (CRYPTO_TFS, D_EVOLUTION, D_KNOWLEDGE, D_KNOWLEDGE_ENTRIES, D_STRATEGIES,
                    KEEP_LESSONS, FROZEN_TEMPLATES)
_INIT_D_KNOWLEDGE = D_KNOWLEDGE
import hashlib
import json
import logging
import os
from pathlib import Path
import random
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

log = logging.getLogger("strategy")


def _degrade(site: str, err: BaseException, action: str, fallback: Any = None,
             **kv: Any) -> Any:
    """D-120：本文件静默降级的**唯一出口**（铁律 14③：显式标来源 + log.warning）。

    方向逐条判读过，**全部只补可见性、不改返回语义**：这些站点是选择面/反馈面，
    而否决权在终审 —— `evolve_gate._factor_code_audit` 会再查一次隔离名单，
    且读不到即 `_audit_unavailable` 硬否决（D-110）⇒ 这里若照 D-110 fail-closed，
    机械生成整面停产而安全方向本已正确。代价认：闸门降级期仍会浪费搜索。

    `fallback` 原样返回（**不改变调用方拿到的值**，否则会把「记一句」变成
    「换类型」——`return _degrade(...)` 若返回 None 会让 `.sort()` 变成 NoneType 崩溃）。
    """
    log.warning("[STRAT-DEGRADED] site=%s action=%s err=%s: %s fallback=%s %s",
                site, action, type(err).__name__, err, repr(fallback)[:80], kv or "")
    return fallback

import ceo_controls
import factor_combo
import llm
import params
import population
import template_breaker
from state import read_json, write_json_atomic

# 多因子假设族集合（D-091）。单一真源在 factor_combo，本行只是**别名**——
# 禁止在本文件另写一份字面量（多副本必然漂移，见 D-090「判据只能有一份实现」）。
MULTIFACTOR_TEMPLATES = factor_combo.MULTIFACTOR_TEMPLATES

# D-091 假设族轮换表：每轮结构预算**固定 8**，按 3/3/2 切给三个族。
# ⚠️ 绝不能「加一个族就加一个槽位」——那会抬高 n_trials、进而抬高 DSR 及格线
#    （expected_max_sr 随 N 单调升），等于靠**抬高及格线**制造出「改进」。
#    本轮是等预算**替换**实验：总结构数不变，只换每族拿到的份额。
# 机械锁：tests/test_families_axis.py::test_family_budget_split_is_constant_total
FAMILY_CYCLE = ("factor_consensus", "factor_combo", "factor_rank")

# D-142 多周期 × 多模板定向增发排程（实测 15m 占 90.4% 算力而 1h/4h 仅 6.0%/1.1% 但胜率/beat_bh 显著更优）：
# 50% 1h / 30% 4h / 20% 15m；模板按 50% factor_consensus / 25% factor_rank / 25% factor_combo 轮转。
_STEER_MULTITF_SCHEDULE: Tuple[str, ...] = (
    "1h", "4h", "1h", "15m", "1h", "4h", "1h", "15m", "1h", "4h",
)
_STEER_TEMPLATE_SCHEDULE: Tuple[str, ...] = (
    "factor_consensus", "factor_rank", "factor_consensus", "factor_combo",
)


def _top_level_spans(text: str) -> List[Tuple[str, int, int]]:
    """扫描文本中所有顶层平衡括号块，返回 [(opener, start, end)]。"""
    spans, stack = [], []
    in_str = esc = False
    for i, c in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c in "[{":
            stack.append((c, i))
        elif c in "]}":
            if not stack:
                continue
            o, s = stack.pop()
            if (o, c) not in (("[", "]"), ("{", "}")):
                stack.clear()
                continue
            if not stack:
                spans.append((o, s, i + 1))
    return spans


def _parse_proposal_array(text: str) -> Optional[List[Dict[str, Any]]]:
    """数组优先的提案解析。"""
    if not text:
        return None
    t = text.replace("```json", " ").replace("```", " ")
    best = None
    for opener, s, e in _top_level_spans(t):
        if opener != "[":
            continue
        try:
            v = json.loads(t[s:e])
        except Exception:  # noqa: BLE001
            continue  # D-120：逐括号块试解析，非降级（失败即换下一块）
        if isinstance(v, list) and (best is None or e - s > best[2] - best[1]):
            best = (v, s, e)
    if best is not None:
        arr = [x for x in best[0] if isinstance(x, dict)]
        return arr or None
    try:
        d = llm.extract_json(t)
    except Exception as e:  # noqa: BLE001
        return _degrade("extract_json_array", e, "treat_as_no_proposal")
    if isinstance(d, dict):
        for k in ("strategies", "specs", "proposals", "combos"):
            if isinstance(d.get(k), list):
                return [x for x in d[k] if isinstance(x, dict)]
        if d.get("new_signal") or d.get("template"):
            return [d]
        return None
    if isinstance(d, list):
        arr = [x for x in d if isinstance(x, dict)]
        return arr or None
    return None


def _spec_has_frozen(s: Dict[str, Any]) -> bool:
    """D-020：spec 顶层或 combo 内层(gate/filter)是否携带冻结基因。"""
    tpl = s.get("template")
    if tpl in FROZEN_TEMPLATES:
        return True
    if tpl == "combo":
        p = s.get("params") or {}
        for side in ("gate", "filter"):
            if ((p.get(side) or {}).get("template")) in FROZEN_TEMPLATES:
                return True
    return False


def spec_key(s: Dict[str, Any]) -> Tuple:
    """D-020 语义去重键=(模板,标的,周期,规范化参数)，忽略 rationale/浮点尾差。"""
    tpl = s.get("template")
    sym = s.get("symbol", "BTCUSDT")
    tf = s.get("tf", "15m")
    p = s.get("params") or {}
    if tpl in MULTIFACTOR_TEMPLATES:
        factors = p.get("factors") or []
        f_tuples = []
        for f in factors:
            if isinstance(f, dict):
                f_name = str(f.get("name", ""))
                f_w = round(float(f.get("weight", 0.0)), 4)
                f_d = int(f.get("direction", 1))
                f_p = json.dumps(f.get("params", {}), sort_keys=True)
                f_tuples.append((f_name, f_w, f_d, f_p))
        f_tuples.sort()
        method = p.get("method", "weighted_score")
        th = round(float(p.get("score_threshold", 0.5)), 4)
        gate = str(p.get("state_gate"))
        sl = round(float(p.get("sl", 0.0)), 4)
        tp = round(float(p.get("tp", 0.0)), 4)
        trail = round(float(p.get("trail", 0.0)), 4)
        # D-091：键必须含**族名**（否则 factor_rank/factor_combo 会互相挤掉）；cq 三族统一入键。
        # v5.0 §2.2.2（陷阱#3）：ATR/追踪激活/入场确认六新键必须入键，否则仅 sl_atr 不同的两候选被判语义重复。
        cq = round(float(p.get("consensus_q", 0.5)), 4)
        _ext = tuple(
            round(float(p.get(k, 0.0) or 0.0), 4)
            for k in (
                "sl_atr", "tp_atr", "trail_atr", "trail_act",
                "confirm_pct", "confirm_max_wait",
                "breakeven_r", "ignore_signal_exit", "max_hold_bars",
            )
        ) + (str(p.get("event_gate") or ""),)
        return (tpl, sym, tf, tuple(f_tuples), method, th, gate, sl, tp, trail, cq, _ext)
    try:
        ps = tuple(sorted((k, round(float(v), 10)) for k, v in p.items()))
    except Exception as e:  # noqa: BLE001
        ps = _degrade("spec_key_sort", e, "json_key",
                      json.dumps(p, sort_keys=True, default=str))
    return (tpl, sym, tf, ps)


def _normalize(proposal: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """D-003 硬边界：合法出线模板**集合** = 多因子假设族（D-091：原为单模板 factor_combo）。

    单因子内置模板、沙箱插件名、双组件 combo、rotation 一律在入口拒绝——
    单因子仅具备弱预测性，严禁作为独立策略（终审按单因子杀）。
    插件与新信号通道由各自的 factor_combo 包装器调用本函数；
    插件名只允许作为组合因子（factors[i].name）出现。
    已熔断（template_breaker）与冻结（FROZEN_TEMPLATES）模板因不再进入
    单因子分支而天然根除。
    ⚠️ 三个族是**结构上不同**的假设，不是同一假设的三个旋钮——放行它们
    才算恢复假设轴；若只有单模板，这道锁就是 `validated_count=0` 的直接原因（D-079 §47）。"""
    if not isinstance(proposal, dict):
        return None
    template = proposal.get("template")
    if template not in MULTIFACTOR_TEMPLATES:
        return None
    if ceo_controls.is_paused(template):
        return None

    # 宪法硬约束 C1：单标的硬约束，严格锁定 BTCUSDT
    symbol = "BTCUSDT"
    # 只做空白归一（LLM 会吐 " 15m "）——**不做大小写折叠**：'1M' 与 '1m' 是
    # 不同周期，折叠等于又一次静默改写成别的周期。实测：' 15m ' 曾因未 strip
    # 被整条拒绝，而改前它被改写成的结果恰好就是 15m，属本补丁自引入的回归。
    tf = str(proposal.get("tf", "15m")).strip()
    # 2026-09-14 修复（静默重贴标签 / 假设-执行解耦）：
    # 原实现为  if tf not in ("5m","15m","1h","4h"): tf = "15m"  —— 会把不被接受的
    # 周期**静默改写**成 15m 后继续回测。后果：LLM 提议的是 1m 假设，拿回的是 15m
    # 的成绩单，搜索假设与被执行对象解耦，反馈回路被污染；digest 遥测还会把
    # 「该结构连续被拒 N 次」记在一个**从未真跑过**的周期上。
    # 这与下方 template_breaker.is_banned 分支的「防残缺组合洗白」是同一违例：
    # 不接受即**整条拒绝**，绝不改写成另一个周期继续跑。
    # 周期集合的单一真源是 config.CRYPTO_TFS（2026-09-13 立为不变量，见
    # nodes/self_improve.py 执行器协议第 2 条）；本处**不预设 1m 的去留**
    # （那属宪法 D-001 的 CEO 裁定权），只从真源派生，杜绝硬编码漂移。
    if tf not in CRYPTO_TFS:
        log.warning("_normalize: 周期 %s 不在单一真源 CRYPTO_TFS=%s 内，整条提案拒绝"
                    "（拒绝而非改写，防假设-执行解耦）", tf, CRYPTO_TFS)
        return None

    # 因子组合模板 (factor_combo) 规范化
    p = proposal.get("params", {})
    if not isinstance(p, dict):
        return None
    factors_raw = p.get("factors")
    if not isinstance(factors_raw, list) or not factors_raw:
        return None
    norm_factors = []
    unknown_factors = []
    # D-062：烧透区域因子名单（进程内按 cycle 缓存，本轮至多读一次 state.json）
    try:
        burned, _burned_keys = _burned_regions()
    except Exception as e:  # noqa: BLE001 —— 台账不可读时**不得**误杀生成（优雅退化放行）
        burned = _degrade("burned_regions_ledger", e, "exclusion_off", {})
    for f in factors_raw:
        if not isinstance(f, dict) or not f.get("name"):
            continue
        fname = str(f["name"]).strip()
        # T3 硬门（2026-09-12）：因子存在性校验。
        # 生成层是幻觉的唯一入口 —— LLM 会编造 `taker_exhaustion_climax_v1`
        # 这类不存在（或 `_v1_v1` 双后缀拼接错误）的因子名。不在册的因子在
        # 回测层必然报错（factor_combo.compute_factor_series 抛 ValueError），
        # 若放任其流到那里，浪费整轮算力且会固化成"历史候选"污染回填。
        # 此处做**机械**存在性判断（含 _v1 归一化与双后缀纠正），不做模糊匹配，
        # 也不做质量判断 —— 质量交给养蛊竞争。
        if not factor_combo.factor_exists(fname):
            unknown_factors.append(fname)
            continue
        if ceo_controls.is_paused(fname):
            continue
        if template_breaker.is_banned(fname):
            # D-003 裁决（2026-09-06 主控终局工单）：熔断裁决对象是"信号身份"，
            # banned 模板名不得借组合因子名偷渡回流——整条提案拒绝（不允许
            # 丢弃 banned 因子后以残缺组合洗白）。"组合中 rsi 有价值"的旧诉求
            # 由合并通道承接：思路注册为沙箱因子后作为 factor_combo 组件出线。
            return None
        # D-062（2026-09-25 用户令「彻底解决磨洋工」）：烧透区域物理排除。
        # 该因子所在区域近邻复验已达上限（region_max_visits）⇒ 守卫必拒；
        # 生成端提前整条拒绝 = 不浪费锁定集预算。**整条拒绝而非静默剔除因子**——
        # 静默剔除会使"搜索假设"与"被执行对象"解耦（D-003 明令禁止，与上方
        # banned 分支的防残缺组合洗白同一原则）。
        # 口径与 evolve_gate._region_is_dup 逐字对齐：守卫拦什么，这里就拦什么。
        if burned and fname.split("@")[0] in burned:
            return None
        try:
            w = max(0.0001, float(f.get("weight", 0.5)))
        except (ValueError, TypeError) as e:
            w = _degrade("factor_weight", e, "neutral_weight", 0.5)
        d = 1 if int(f.get("direction", 1)) >= 0 else -1
        fparams = f.get("params", {}) if isinstance(f.get("params"), dict) else {}
        norm_factors.append({
            "name": fname,
            "weight": w,
            "direction": d,
            "params": fparams,
        })
    if not norm_factors:
        # T3：一个都不在册 → 整条拒绝。不因"丢弃未知因子后还剩别的"而放行，
        # 与 template_breaker.is_banned 的"防残缺组合洗白"同一原则。
        if unknown_factors:
            try:
                _log_strategy_reject(unknown_factors)
            except Exception as e:  # noqa: BLE001
                # D-114：拒绝**本身**照走（仍 return None，方向不变），但拒绝记录
                # 曾随这一次异常一起消失 ⇒ 事后无法回答「为什么这条被拒」。
                log.warning("[REJECT-LOG] 拒绝理由落账失败：%d 个未在册因子（%s）"
                            "——本条仍按 T3 拒绝，仅理由未留痕：%s: %s",
                            len(unknown_factors),
                            ",".join(str(x) for x in unknown_factors[:5]),
                            type(e).__name__, e)
        return None
    # L1 权重归一化
    tot_w = sum(f["weight"] for f in norm_factors)
    if tot_w > 1e-6:
        for f in norm_factors:
            f["weight"] = round(f["weight"] / tot_w, 4)

    method = p.get("method", "weighted_score")
    if method not in ("weighted_score", "voting"):
        method = "weighted_score"
    score_th = float(p.get("score_threshold", 0.5))
    score_th = max(0.1, min(2.0, round(score_th, 4)))
    state_gate = proposal.get("state_gate") if proposal.get("state_gate") in ("vol_squeeze", "vol_expand", "trend_up", "trend_down") else p.get("state_gate")
    if state_gate not in ("vol_squeeze", "vol_expand", "trend_up", "trend_down"):
        state_gate = None

    norm_p: Dict[str, Any] = {
        "factors": norm_factors,
        "method": method,
        "score_threshold": score_th,
        "state_gate": state_gate,
    }
    # v5.0 §2.2.2（陷阱#2/#3）：出场键白名单 = params.OPTIONAL_BOUNDS 单一真源，
    # ATR/追踪激活/入场确认六新键不再被静默丢弃；夹紧复用 params._clamp（D-090 禁第二份实现）。
    # 有意收敛：tp 上界由本处旧字面量 0.25 → 表内 0.20，与 params.normalize 同口径。
    for _ok, (_lo, _hi, _t) in params.OPTIONAL_BOUNDS.items():
        if _ok in p:
            norm_p[_ok] = params._clamp(p[_ok], _lo, _hi, _t is int)
    if template == "factor_consensus" and "consensus_q" in p:
        norm_p["consensus_q"] = params._clamp(p["consensus_q"], 0.05, 1.0, False)
    _eg = proposal.get("event_gate") if isinstance(proposal.get("event_gate"), str) else p.get("event_gate")
    if isinstance(_eg, str) and _eg in getattr(params, "VALID_EVENT_GATES", ()):
        norm_p["event_gate"] = _eg

    # D-137（A4）：出场坐标系互斥的**唯一入口保证**。撮合层 `backtest_lib:1406-1408`
    # 在 ATR 键 > 0 时**无条件覆盖**固定 sl/tp/trail ⇒ 并存时固定侧永不生效。此前只在
    # 各生成通道「切换坐标系时 pop」；对**继承型**通道（亲本变异 / 交叉 / 用户任务）
    # 没有任何保证——生产实测 `strategies/c15142.json` 有 **10 条 ATR∧Fixed 并存**
    # （全部 15m、同一亲本、rationale「主因子 vol_squeeze_expansion_v1…」）。
    # **行为等价**：被删的键在撮合层本就不被读取 ⇒ 不改任何回测结果；只让 spec_key /
    # 去重不再把「两个行为完全相同的 spec」当成两条（否则生态位与试验数平白翻倍）。
    if any(norm_p.get(_k) for _k in ("sl_atr", "tp_atr", "trail_atr")):
        for _fk in ("sl", "tp", "trail"):
            norm_p.pop(_fk, None)

    # 因果 4 元组补全与提炼
    hypo = str(proposal.get("microstructural_hypothesis") or proposal.get("rationale") or "").strip()
    if not hypo:
        factor_names = "+".join(f["name"] for f in norm_factors)
        hypo = f"{factor_names} 因子合成驱动，微观量价动量与流动性吸收假说"
    falsify = str(proposal.get("falsification_boundary") or "").strip()
    if not falsify:
        sl_desc = f"SL={norm_p.get('sl', 0.02):.1%}"
        falsify = f"微观量价动量失衡方向逆转或触及单调止损线({sl_desc})"

    return {
        # D-091：必须回写**进来时的族名**。硬写 "factor_combo" 会把已放行的
        # factor_rank/factor_consensus 静默重贴标签 ⇒ 提出的族与被回测的对象解耦
        # （与 D-003 对 tf / banned 因子的两处禁令同一条原则）。`template` 就是
        # 通过上面那道锁的局部变量，不存在未定义路径。
        "template": template,
        "symbol": symbol,
        "tf": tf,
        "microstructural_hypothesis": hypo,
        "state_gate": state_gate,
        "falsification_boundary": falsify,
        "params": norm_p,
        "rationale": str(proposal.get("rationale", ""))[:200] or hypo[:200],
    }


# ── D-028 移动止损带（2026-09-12 根因修复）────────────────────────────────
# 背景：prompt 与 params.OPTIONAL_BOUNDS 允许 trail ∈ [0.012, 0.10]，但全部 7 处
# 生成路径此前一律硬编码 trail ∈ {0.015, 0.018, 0.020} —— 恰是旧规则
# "trail >= sl" 的**最小合法值**（即 trail == sl）。
#
# 实测（BTCUSDT 15m，恒定多头探针，5 年样本；见
# docs/FINDING_2026-09-12_TRAILING_STOP_PAYOFF_ROOT_CAUSE.md）：
#
#   trail   tp     trail/tp  赔率    追踪/止盈命中比
#   0.018  0.054     0.33    1.54    2763 : 226  (12.2 : 1)
#   0.030  0.054     0.56    2.05     706 : 340  ( 2.1 : 1)
#   0.050  0.054     0.93    3.05     111 : 370  ( 0.3 : 1)
#   0.080  0.054     1.48    2.90       0 : 370
#
# **真正的机理是 trail 与 tp 的关系**：trail 远小于 tp 时，移动止损在价格回吐
# trail 幅度时就把赢家砍掉，止盈几乎不可达（命中比 12:1），实绩赢幅≈trail 而非 tp。
# 故合意区间是 trail/tp ≳ 0.6（最优约 0.9~1.5），绝对下限由 D-028 的 1.2% 提到 3.0%。
_TRAIL_BAND: Tuple[float, ...] = (0.035, 0.050, 0.080, 0.060)


def _pick_trail(sl: Any, idx: int, tp: Any = None) -> float:
    """按轮转索引选取移动止损（D-028 根因修复）。

    下限 = `max(0.030, sl, 0.55×tp)`，取 `_TRAIL_BAND` 轮转值，夹到
    `OPTIONAL_BOUNDS` 上限 0.10 内。

    三条约束的来源（均为实测，见上方表）：
      1. `>= 0.030`  ：旧 0.012 地板只保证"非微小"，不足以让利润奔跑；
      2. `>= sl`     ：移动止损不得比初始止损更紧（否则逻辑不自洽）；
      3. `>= 0.55×tp`：**关键**——trail/tp 过低时止盈被移动止损抢跑，
                       实绩赢幅塌缩到 ≈trail（实测命中比 12:1，赔率 1.54）。

    ⚠️ **参数域内部冲突（已记录，未擅自改 bounds）**：`params.OPTIONAL_BOUNDS` 允许
    `sl ∈ [0.005, 0.15]`、`tp ∈ [0.01, 0.20]`（v5.0 下界上调），而 `trail ∈ [0.012, 0.10]`。因此当
    `sl > 0.10` 或 `tp > 0.1818` 时，上述下限**在参数域内不可满足**，函数只能返回
    上界 0.10（此时 trail < sl）。生成器侧通过只用 `sl ∈ {0.012,0.015,0.018}` 规避，
    并由 `tests/test_signal_state_and_trail_band.py` 的
    `test_generator_stays_inside_satisfiable_parameter_domain` 机械锁死。
    彻底解法需放宽 trail 上限（会改变 `params._factor_combo_distance` 的出场维跨度、
    进而影响去重判定），属独立变更，见问题台账。
    """
    base = _TRAIL_BAND[idx % len(_TRAIL_BAND)]
    try:
        s = float(sl or 0.0)
    except (TypeError, ValueError):
        # D-120：按 bar 调用 ⇒ 逐次 warning 会刷屏（D-112 噪声比沉默更糟）。
        # 取 0.0 是**中性**值：下方 floor=max(0.030, s, 0.55*t) 仍抬到 0.03 地板，
        # 不会把止损放宽成「不设损」。方向不变，只声明。
        s = 0.0
    try:
        t = float(tp or 0.0)
    except (TypeError, ValueError):
        # D-120：同上（逐 bar 调用，不逐次告警）；0.0 经 0.55*t 后不抬高地板。
        t = 0.0
    floor = max(0.030, s, 0.55 * t)
    return round(min(0.10, max(floor, base)), 4)


# ── D-001 非对称出场几何带（2026-09-12 根因修复续）─────────────────────────
# 与 `trail` 同一类缺陷：`sl`/`tp` 同样被硬编码在**允许域的低分位**。
# `params.OPTIONAL_BOUNDS` 允许 sl∈[0.005,0.15]、tp∈[0.01,0.20]（v5.0），但全部生成路径
# 只发 sl∈{0.012,0.015,0.018}、tp∈{0.048,0.054,0.060} —— **tp 仅落在 22~28 分位**。
#
# 实测（BTCUSDT 15m，方向持续化后的几何，精细扫描 45 组）：
#   sl=0.018 tp=0.054（旧硬编码）      : E ≈ +0.075~0.158，赔率 2.18~2.70 → 过不了 E>=0.20
#   sl=0.018 tp=0.096 trail=0.080      : **E=+0.2544** 赔率 3.90 WR 0.256 TPY 131  ✓ 过门
#   sl=0.018 tp=0.084 trail=0.080      : **E=+0.2150** 赔率 3.86 WR 0.250 TPY 154  ✓ 过门
#   sl=0.018 tp=0.108 trail=0.080      : **E=+0.2468** 赔率 4.11 WR 0.244 TPY 124  ✓ 过门
#   sl=0.014 tp=0.132 trail=0.080      : **E=+0.2470** 赔率 5.33 WR 0.197 TPY 141  ✓ 过门
#   仅限 D-001 文中 TP<=7.5% 时最大 E≈+0.172 → **单靠几何永远过不了门**
# **9/45 组三元门全过（TPY>=120 ∧ E>=0.20R ∧ 赔率>=2.0），全部落在 tp∈[0.084,0.132]；
#   沿用旧 tp=0.054 时 0/45。**
#
# 合规性：D-001 的赔率设计要求是 **2.5:1 ~ 6:1**，而 `tp = sl × 设计赔率`。
# sl=0.018 配 tp=0.096 即 5.33:1，**在 D-001 赔率带内**。D-001 文中
# "TP = 4.5%~7.5%" 只对应赔率 2.5~4.2，与其自身 6:1 上界并不自洽 ——
# 本带以**赔率带**（`tp/sl ∈ [2.5, 6.0]`）为准，并由单测机械锁死。
_EXIT_GEOMETRY_BAND: Tuple[Tuple[float, float], ...] = (
    (0.018, 0.055),   # 3.06:1
    (0.018, 0.084),   # 4.67:1  ← 实测可行（E=+0.2150）
    (0.018, 0.096),   # 5.33:1  ← 实测最优（E=+0.2544）且 TPY 131
    (0.015, 0.075),   # 5.00:1
    (0.015, 0.080),   # 5.33:1
    (0.016, 0.090),   # 5.63:1
    (0.018, 0.108),   # 6.00:1  ← 实测可行（E=+0.2468）
    (0.020, 0.100),   # 5.00:1
)

EXIT_RATIO_LO = 2.5
EXIT_RATIO_HI = 6.0


def _pick_exit(idx: int) -> Tuple[float, float]:
    """按轮转索引选取 (sl, tp)，设计赔率恒在 D-001 的 2.5:1~6:1 带内。

    旧实现把 sl/tp 写死在 0.018/0.054（tp 仅 25 分位），而实测的 9 个可行点
    全部需要 tp∈[0.084,0.132] —— 生成器不探索 tp，搜索就永远到不了可行域。
    """
    return _EXIT_GEOMETRY_BAND[idx % len(_EXIT_GEOMETRY_BAND)]


# ── D-135 返工（终审怀疑 #1）：ATR 自适应出场变体的**单一出口** ──────────────
# 审计实测（VPS 22 轮 c15028..c15049）：worker_pipeline 每轮产出 2 条 ATR 种子
# （telemetry `atr_exits:2`），但 strategies/c{N}.json 17/21 轮 atr_specs==0——
# 三处断路：① 本文件主生成通道 100% 固定百分比；② combos 的 insert(0) 系统性
# 插队，把 ATR 提案挤向后排；③ analyze 防饿死恢复按纯位置切片，处决后排整批。
# 纯 ATR 坐标系三键与 worker_pipeline._ATR_DEFAULTS / R2 侧同一约定（1.5/4.5/2.0）；
# **必须不写固定 sl/tp/trail**——backtest_lib:1406-1408 的激活语义是 ATR 键>0 即
# 覆盖固定键，但固定键残留会污染 spec_key 去重（params.py:163 六键元组）、
# params._factor_combo_distance 距离维与 optimize 交叉维（审计怀疑 #2 的教训：
# 「固定键是污染源」）。各通道按索引交替纳入：条数不加、槽位不动（DSR 及格线不动）。
_ATR_EXIT_VARIANT: Dict[str, float] = {"sl_atr": 1.5, "tp_atr": 4.5, "trail_atr": 2.0}


def _atr_exit_variant() -> Dict[str, float]:
    """D-135 返工（终审怀疑 #1）：返回一份**新的**纯 ATR 出场键。

    每次新建 dict——调用方 `params.update(_atr_exit_variant())` 之后不得再写
    固定 sl/tp/trail，两套坐标系并存于同一 spec = 审计怀疑 #2 点名的污染源。

    【D-136（2026-11-13，工单 N2 已闭环）】上句「不得并存」的射程 = **切换或写出
    出场坐标系的每一个出口**：本文件两条生成通道、worker_pipeline._mechanic_harden、
    optimize/challenge 的坐标系切换点。**不含** passthrough 变体（只改权重/阈值/
    门控/入场确认的那类）——它们原样继承底座坐标系，若底座本身是历史混血 spec 则
    原样带走（生成端已不产出混血；见宪法 §96 §4①）。同时解除了 tf×ATR 的同余相位
    锁死（N3-Plus）：`_grid_pool` 逐 tf 5/5、`_synthesize` 逐 tf 1/1。"""
    return dict(_ATR_EXIT_VARIANT)


# D-001 非对称出场基线 + D-003 多因子共振预设：网格只展开 factor_combo，
# 已熔断模板（rsi_reversion/liquidity_grab）与单因子预设根除，不再进入发射路径。
_GRID_PRESETS: List[Dict[str, Any]] = [
    {   # 波动率相变 + 主动 Delta 脉冲 + alpha101 动量（3因子加权, 3:1 非对称）
        "factors": [
            {"name": "squeeze_breakout_trigger_v1", "weight": 0.40, "direction": 1, "params": {}},
            {"name": "delta_thrust_breakout_v1", "weight": 0.35, "direction": 1, "params": {}},
            {"name": "alpha101_012_v1", "weight": 0.25, "direction": 1, "params": {}},
        ],
        "method": "weighted_score", "score_threshold": 0.65,
        "state_gate": "vol_expand", "sl": 0.018, "tp": 0.096, "trail": 0.080,
    },
    {   # 机构吸收 + CVD 吸收反转（2因子, 4:1 非对称）
        "factors": [
            {"name": "institutional_absorption_v1", "weight": 0.5, "direction": 1, "params": {}},
            {"name": "cvd_absorption_reversal_v1", "weight": 0.5, "direction": 1, "params": {}},
        ],
        "method": "weighted_score", "score_threshold": 0.62,
        "state_gate": "vol_expand", "sl": 0.015, "tp": 0.075, "trail": 0.060,
    },
    {   # 波动收缩态吸收反转（c2105 诊断：vol_squeeze 是全样本唯一 PF>1 的状态，
        # 但旧网格 4 条预设的 state_gate 只覆盖 vol_expand/trend_up —— 门控与
        # 实测最优状态错配，搜索无法在最优状态上探索；此条即补该门控。
        # 因子名全部取自既有预设（在册），唯一变量是 state_gate。
        "factors": [
            {"name": "institutional_absorption_v1", "weight": 0.40, "direction": 1, "params": {}},
            {"name": "cvd_absorption_reversal_v1", "weight": 0.35, "direction": 1, "params": {}},
            {"name": "atr_pinbar_reject_v1", "weight": 0.25, "direction": 1, "params": {}},
        ],
        "method": "weighted_score", "score_threshold": 0.62,
        "state_gate": "vol_squeeze", "sl": 0.015, "tp": 0.080, "trail": 0.060,
    },
    {   # Taker 极值脉冲 + 波动扩张动量 + ATR pinbar 拒绝（3因子投票共识）
        "factors": [
            {"name": "taker_climax_thrust_v1", "weight": 0.40, "direction": 1, "params": {}},
            {"name": "vol_expansion_momentum_v1", "weight": 0.35, "direction": 1, "params": {}},
            {"name": "atr_pinbar_reject_v1", "weight": 0.25, "direction": 1, "params": {}},
        ],
        "method": "voting", "score_threshold": 0.50,
        "state_gate": "trend_up", "sl": 0.015, "tp": 0.080, "trail": 0.050,
    },
    {   # 流动性缺口引擎 + 挤压 CVD 突破 + alpha101_053（3因子加权, 3:1 非对称）
        "factors": [
            {"name": "liquidity_gap_engine_v1_v1", "weight": 0.45, "direction": 1, "params": {}},
            {"name": "squeeze_cvd_breakout_v1", "weight": 0.30, "direction": 1, "params": {}},
            {"name": "alpha101_053_v1", "weight": 0.25, "direction": 1, "params": {}},
        ],
        "method": "weighted_score", "score_threshold": 0.68,
        "state_gate": "vol_expand", "sl": 0.018, "tp": 0.108, "trail": 0.065,
    },
]


def _grid_pool() -> List[Tuple[str, str, str, Dict[str, Any]]]:
    """单标的 BTCUSDT 网格预设池（D-003：仅多因子族；D-091：三族轮转，**池大小不变**）。

    旧实现硬编码 rsi_reversion/liquidity_grab 等单因子预设（其中两个已被
    template_breaker 熔断），靠 active_templates() 运行时过滤兜底——现在从
    预设字典层面根除：网格 = 多因子组合 × 周期 × 阈值微调。

    ⚠️ 三族**平分同一批槽位**而不是各拿一份网格：网格是 `expand` 阶段的结构预算，
      平分才是等预算替换；各拿一份 = 试验数 ×3 ⇒ DSR 及格线自涨（同
      `_synthesize_factor_combos` 的同一条理由）。"""
    pool: List[Tuple[str, str, str, Dict[str, Any]]] = []
    for p_idx, preset in enumerate(_GRID_PRESETS):
        # 周期集合的单一真源是 config.CRYPTO_TFS（2026-09-13 不变量）：
        # 此处不预设任何周期的去留（属宪法 D-001 的 CEO 裁定权），只从真源
        # 派生，杜绝与 config 的第二份硬编码副本发生静默漂移。
        for tf_idx, tf in enumerate(CRYPTO_TFS):
            for th_idx, th_delta in enumerate((0.0, 0.03)):
                p = dict(preset)
                th = round(preset["score_threshold"] + th_delta, 4)
                fam = FAMILY_CYCLE[len(pool) % len(FAMILY_CYCLE)]
                if fam == "factor_rank":
                    # 秩分数恒在 [-1,1]；阈值 >1 恒不触发 = 零信号 = 必被 E1 杀。
                    th = round(max(0.05, min(1.0, th)), 4)
                p["score_threshold"] = th
                # D-136（N3-Plus）：出场坐标系相位改为 (预设序 + tf序 + 阈值序)%2。
                # 旧式 len(pool)%2 在「tf×2 + 阈值」的步进下（每预设 8 条、8 为偶数
                # ⇒ 相位按预设重置），ATR 恒落在 th_idx=1 的条目上 ⇒ 坐标系与阈值
                # 完全共线（ATR ⟺ th_delta=0.03，「ATR 更好」与「高阈值更好」不可
                # 分辨）。新式下每个 (预设,tf) 单元恰 1 条 ATR + 1 条固定 ⇒ 严格
                # 50/50，且与 tf 维、阈值维都正交。
                # 池大小不变（条目只换坐标系，不新增），条目顺序维度与返回类型不变，
                # DSR 及格线不动。pop 掉 preset 自带的固定 sl/tp/trail——两坐标系
                # 并存是审计怀疑 #2 点名的污染源（见 _atr_exit_variant 注释）。
                if (p_idx + tf_idx + th_idx) % 2 == 1:
                    for _fx in ("sl", "tp", "trail"):
                        p.pop(_fx, None)
                    p.update(_atr_exit_variant())
                pool.append((fam, "BTCUSDT", tf, p))
    return pool


GRID = _grid_pool()


AUTH_SIDECAR_SUFFIX = ".auth.json"


def _resolve_symbols(cycle: int, site: str = "") -> List[str]:
    """U5 授权集**单次解析**唯一出口（R4 终审 §8-6）。

    为什么必须只有一次：本文件原先在 `_expand_by_universe`(:540) 与
    `_apply_spec_cap`(:558) 各调一次 `select_for_cycle`。生产实测（c13853）
    两阶段跨进程且 `agent.env` 在中间被改（22:13:58 生成 → 22:16:10 env 改 →
    22:16:11 门控），生成端看到 2 标的（含 ZEC）、门控端看到 3 标的授权
    （BTC/ETH/LINK）⇒ 丢弃 11/22 但仍入了台账。收敛为一次解析后，
    同一轮内不可能出现两个不同授权集。

    `site` 非空 = 走了兜底自解析（生产路径必须显式传 `syms`），留痕可见。
    """
    import universe as _universe
    syms = list(_universe.select_for_cycle(cycle))
    if site:
        log.warning("[STRAT-DEGRADED] site=%s action=resolve_symbols_fallback "
                    "cycle=%s syms=%d（生产路径必须显式传 syms）",
                    site, cycle, len(syms))
    return syms


def _write_auth_sidecar(cycle: int, syms: List[str]) -> Path:
    """授权集侧车 `strategies/cNNNN.auth.json`：**写后抛**（R4 §8-4）。

    为什么不能写进 `strategies/cNNNN.json`（R4 实测三处契约破坏）：
      · `strategy.py:2078` 写的是 list，`worker.py:282-287` 直接 `len()`/`group_shards()`
        ⇒ dict 会让回测崩；
      · `challenge.py:371-373` `if not isinstance(specs, list): specs = []`
        ⇒ **无 log 静默清空全部主池 spec**。
    故授权记录只能放**独立侧车**，且侧车名不匹配 `evolve.py` 的裁剪 pattern
    `c\\d+\\.json` ⇒ 永不被裁（R4 实测 `re.match` 返回 None）。

    失败语义（R4 §8-4）：fp 不一致时 **先落新 fp（`prev_fp` 存旧值）再抛**。
    "首次写赢 + 只抛不写"会永久卡死——重试 / 重启 / self_improve 三条路径都读到
    旧 fp ⇒ 无限 raise，只能手工删侧车。写后抛保证第二次同 fp 不再抛。
    """
    fp = hashlib.sha1(",".join(sorted(syms)).encode("utf-8")).hexdigest()[:12]
    p = getattr(config, "D_STRATEGIES", D_STRATEGIES) / f"c{cycle:03d}{AUTH_SIDECAR_SUFFIX}"
    prev = None
    try:
        if p.exists():
            prev = read_json(p)
    except Exception as e:  # noqa: BLE001
        prev = _degrade("sidecar_read", e, "按缺失处理", None)
    prev_fp = prev.get("fp") if isinstance(prev, dict) else None
    if prev_fp == fp:
        return p
    write_json_atomic(p, {
        "cycle": cycle, "symbols": sorted(syms), "fp": fp,
        "prev_fp": prev_fp, "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    })
    if prev_fp:
        raise RuntimeError(
            "授权集在 strategy 阶段变更（cycle=%s）：已存 fp=%s %s → 新 fp=%s %s。"
            "已落盘新侧车后抛出（R4 写后抛）；若为部署/env 预期变更，"
            "下一轮读到同一 fp 即不再抛。"
            % (cycle, prev_fp, prev.get("symbols"), fp, sorted(syms)))
    return p


def _expand_by_universe(specs: List[Dict[str, Any]], cycle: int,
                        syms: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """U5 接线（#37二，2026-09-18）：spec 的**标的维度**由宇宙唯一真源 `universe.py` 赋值。

    本函数是主流程里 `universe.select_for_cycle()` / `universe.expand()` 的**唯一接线点**：

    · **FIXED（默认，未翻闸）**：`select_for_cycle` → `active_symbols()` →
      `config.UNIVERSE_FIXED = ["BTCUSDT"]`；`expand(s, symbols=["BTCUSDT"])` 是
      `retarget(s, "BTCUSDT")` —— 而 `_normalize`（本文件 :157 宪法硬约束 C1）本就把
      symbol 锁为 "BTCUSDT" ⇒ 浅拷贝逐字段相同 ⇒ **逐字节等价**（放开前行为不变，
      由 tests/test_universe_wiring.py 的 JSON 逐字节断言锁定）。
    · **PIT**：`select_for_cycle(cycle)` → 当前点时桶的全部标的（`UNIVERSE_CYCLE_BUDGET`
      默认 0 = 全量 10）。每条结构 spec 展开成 10 条带标的 spec，下游
      `evolve_pop.py:308/_load_rows(spec["symbol"], …)` 等按 spec.symbol 实读各标的 bars。
      排程缺失/损坏/过期在 universe 层抛 `UniverseError`（响亮，绝不静默回落单标的）。

    展开必须发生在语义去重（spec_key 含 symbol）**之前**，否则同结构不同标的会被误并。
    """
    import universe as _universe
    if syms is None:
        syms = _resolve_symbols(cycle, site="_expand_by_universe")
    return [_e for _s in specs for _e in _universe.expand(_s, symbols=syms)]


def _apply_analysis_actions(specs: List[Dict[str, Any]], cycle: int):
    """D-131：消费 analyze 的机器动作（此前只把分析文本塞进 prompt，等于没消费）。

    · `quarantine_factor` / `quarantine_family`：命中则丢弃该 spec（按目标计数留痕）；
    · `weight_adjust`：命中因子时给权重 ±delta（|delta|≤0.1），再归一化到总和 1；
    · 读不到动作或不命中 ⇒ **行为完全不变**（fail-open，只在日志里说明）。
    返回 `(kept_specs, stats)`；stats 进 digest，保证"消费了多少"可见。
    """
    stats = {"dropped": 0, "adjusted": 0, "quarantined": 0}
    try:
        import analyze as _an  # 同目录模块（nodes 包按顶层模块加载）
        acts = _an.load_active_actions(cycle)
    except Exception as e:  # noqa: BLE001 —— 读不到动作不得改变生成行为
        log.warning("analyze 动作读取失败(%s: %s)，本轮不消费", type(e).__name__, e)
        return specs, stats
    quarantines = [a for a in (acts.get("quarantine") or []) if isinstance(a, dict)]
    q_fac = {a["target"] for a in quarantines if a.get("kind") == "quarantine_factor"}
    q_fam = {a["target"] for a in quarantines if a.get("kind") == "quarantine_family"}
    deltas = [a for a in (acts.get("weight_adjusts") or []) if isinstance(a, dict)]
    # 权限分层（2026-11-03 定）：analyze 是分析岗，**没有资格直接停掉整个生成模板**。
    # 模板级隔离 ⇒ 转 CEO 层裁定（ceo_controls 队列），不即时生效；
    # 因子/家族级隔离 + ±0.1 调权属局部动作，可即时消费。
    tpl_names = {str(s.get("template") or "") for s in specs}
    q_tpl = {t for t in q_fam if t in tpl_names}
    q_fam = q_fam - q_tpl
    if q_tpl:
        try:
            import ceo_controls
            pending = {str(o.get("task")) for o in ceo_controls.pending_orders()}
            for t in sorted(q_tpl):
                task = f"隔离模板 {t} 50 轮（analyze 建议；模板级变更须 CEO 裁定）"
                if task not in pending:
                    ceo_controls.append_order(task, {"template": t, "cycles": 50}, priority=1)
            stats["ceo_proposed"] = len(q_tpl)
            log.info("analyze 模板级隔离转 CEO 裁定: %s (cycle=%d)", ",".join(sorted(q_tpl)), cycle)
        except Exception as e:  # noqa: BLE001 —— 上送失败不得改变本轮生成行为
            log.warning("模板级隔离转 CEO 裁定失败(%s: %s)，本轮不隔离", type(e).__name__, e)
    if not q_fac and not q_fam and not deltas:
        return specs, stats
    kept: List[Dict[str, Any]] = []
    dropped_specs: List[Dict[str, Any]] = []
    for s in specs:
        params = s.get("params") or {}
        facs = [f for f in (params.get("factors") or []) if isinstance(f, dict)]
        names = {str(f.get("name")) for f in facs if f.get("name")}
        fams = {str(f.get("family")) for f in facs if f.get("family")}
        # 目标的真实形状有三种：因子名 / 因子家族 / 模板名（analyze 实测给的是
        # `quarantine_family: factor_combo`，那是模板，不是家族字段）
        if ((names & q_fac) or (fams & q_fam)
                or (str(params.get("state_gate") or "") in q_fam)):
            stats["dropped"] += 1
            dropped_specs.append(s)
            continue
        if deltas and facs:
            changed = False
            for f in facs:
                for a in deltas:
                    if str(f.get("name")) == str(a.get("factor")):
                        base = float(f.get("weight", 0.0) or 0.0)
                        f["weight"] = max(0.0, min(1.0, base + float(a.get("delta") or 0.0)))
                        changed = True
            if changed:
                total = sum(float(f.get("weight", 0.0) or 0.0) for f in facs) or 1.0
                for f in facs:
                    f["weight"] = round(float(f.get("weight", 0.0) or 0.0) / total, 4)
                stats["adjusted"] += 1
        kept.append(s)
    # 防饿死（D-132b 收紧到 50%）：实测隔离目标会命中大量共用因子的 spec，
    # 12 个因子就能砍掉 100/120 个 spec。分析岗可以剪枝，**但最多剪一半**——
    # 它的输入在变体门禁修好之前还是失真的，不能让一次误判把搜索面砍到近乎归零。
    floor_n = max(1, int(0.5 * len(specs)))
    if dropped_specs and len(kept) < floor_n:
        # D-135 返工（终审怀疑 #1）：恢复**不得按纯位置切**——dropped_specs 保留
        # specs 原始顺序，而 run() 里 combos 曾用 insert(0) 系统性占据头部，纯位置
        # 切片 dropped_specs[:k] 只救前半截（固定百分比），排在尾部的 worker_pipeline
        # ATR 提案整批被处决（c15048 实测：specs=40 保留 20 条，落盘 0 条 ATR）。
        # 改为**首尾交错取样**：任何通道都不因排在尾部而被系统性牺牲。
        # fail-safe 方向不变：只回填、不清空；need ≤ len(dropped_specs) 恒成立
        #（floor_n ≤ 0.5·len(specs)），恢复数恰为 need，floor 承诺不缩水。
        _need = floor_n - len(kept)
        restore: List[Dict[str, Any]] = []
        _lo, _hi, _front = 0, len(dropped_specs) - 1, True
        while len(restore) < _need and _lo <= _hi:
            restore.append(dropped_specs[_lo if _front else _hi])
            if _front:
                _lo += 1
            else:
                _hi -= 1
            _front = not _front
        kept.extend(restore)
        stats["dropped"] -= len(restore)
        stats["capped"] = len(restore)
        log.warning("analyze 隔离动作会清空整批(specs=%d)，已保留 %d 条防饿死 (cycle=%d)",
                    len(specs), len(restore), cycle)
    stats["quarantined"] = len(q_fac) + len(q_fam)
    if stats["dropped"] or stats["adjusted"]:
        log.info("analyze 动作消费: 隔离%d条 ⇒ 丢弃%d个spec, 权重调整%d个spec (cycle=%d)",
                 stats["quarantined"], stats["dropped"], stats["adjusted"], cycle)
    return kept, stats


def _apply_spec_cap(specs: List[Dict[str, Any]], cycle: int,
                    syms: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """spec 条数上限（#42·二 结构饿死整改，2026-09-19）：cap = UNIVERSE_STRUCT_CAP × 本轮标的数。

    旧 `specs = _uniq[:20]` 是**绝对条数**上限：PIT 下 1 条结构经 _expand_by_universe
    展开成 10 条带标的 spec ⇒ cap 只容 2 条结构，第 3+ 结构（轮换/变异/兜底）
    按插入序被砍 ⇒ **结构维度饿死**（U5 接线引入的功能回归）。

    · FIXED（UNIVERSE_FIXED=["BTCUSDT"]）⇒ 本轮 1 标的 ⇒ cap=20，与旧行为**逐字节恒等**；
    · PIT 10 标的 ⇒ cap=200。上限值由闸门 10 实测调档（改 config.UNIVERSE_STRUCT_CAP，不返工代码）。

    ⛔ 与 UNIVERSE_CYCLE_BUDGET（每轮搜索的标的数）是两个旋钮，不许混用。
    截断永不静默：无论是否截断，每 cycle 落一行 total_specs / cap / kept / 覆盖结构数。
    """
    import universe as _universe
    if syms is None:
        syms = _resolve_symbols(cycle, site="_apply_spec_cap")
    n_syms = len(syms)  # 与 _expand_by_universe 同一份解析结果（R4 §8-6：一次解析、显式传参）
    base = int(getattr(config, "UNIVERSE_STRUCT_CAP", 20))
    cap = base * max(1, n_syms)
    total = len(specs)
    if total <= cap:
        kept = list(specs)
    else:
        # D-142: 多周期共存且触发截断时按 (tf, 结构批) 轮转取样，防止头部 15m 提案挤死 1h/4h；
        # 单周期仍严格走 specs[:cap] 保持逐字节等价（test_fixed_cap_identity）。
        tf_order: List[str] = []
        by_tf: Dict[str, List[List[Dict[str, Any]]]] = {}
        tf_struct_idx: Dict[Tuple[str, Tuple[Any, ...]], int] = {}
        for s in specs:
            tf = str(s.get("tf") or "15m")
            if tf not in by_tf:
                tf_order.append(tf)
                by_tf[tf] = []
            sk = (tf, spec_key({**s, "symbol": ""}))
            idx = tf_struct_idx.get(sk)
            if idx is None:
                idx = len(by_tf[tf])
                tf_struct_idx[sk] = idx
                by_tf[tf].append([s])
            else:
                by_tf[tf][idx].append(s)
        if len(tf_order) <= 1:
            kept = specs[:cap]
        else:
            kept = []
            cursors = {tf: 0 for tf in tf_order}
            while len(kept) < cap:
                progressed = False
                for tf in tf_order:
                    cur = cursors[tf]
                    batches = by_tf[tf]
                    if cur >= len(batches):
                        continue
                    batch = batches[cur]
                    cursors[tf] = cur + 1
                    progressed = True
                    rem = cap - len(kept)
                    if rem <= 0:
                        break
                    kept.extend(batch[:rem])
                    if len(kept) >= cap:
                        break
                if not progressed:
                    break
    n_struct = len({spec_key({**s, "symbol": ""}) for s in kept})
    log.info("spec 条数上限：total_specs=%d cap=%d kept=%d 覆盖结构=%d "
             "(UNIVERSE_STRUCT_CAP=%d × %d 标的, cycle=%d)%s",
             total, cap, len(kept), n_struct, base, n_syms, cycle,
             " —— 截断生效，勿静默" if total > cap else "")
    return kept


def _fallback_specs(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    if not GRID:
        return []
    picks = [GRID[(state.get("generation", 1) * 13 + i * 17) % len(GRID)] for i in range(12)]
    specs = []
    for template, symbol, tf, extra in picks:
        s = _normalize({"template": template, "symbol": symbol, "tf": tf,
                        "params": dict(extra), "rationale": "穷举网格"})
        if s and s not in specs:
            specs.append(s)
    return specs


# 静态优质因子库兜底（与 strategy prompt 的常用因子库一致）：保证冷启动/
# 隔离环境下组合包装器（插件轮换/新信号）始终有正交互补因子可用。
_FALLBACK_FACTOR_POOL = [
    "squeeze_breakout_trigger_v1", "delta_thrust_breakout_v1",
    "institutional_absorption_v1", "cvd_absorption_reversal_v1",
    "taker_climax_thrust_v1", "vol_expansion_momentum_v1",
    "cvd_squeeze_ignition_v1", "alpha101_012_v1", "alpha101_053_v1",
]

_STRUCTURAL_BUILTIN_FACTORS: Tuple[str, ...] = (
    "funding_crowding",
    "funding_momentum",
    "session_open_drift",
    "btc_lead_lag",
    "pair_spread_zscore",
    "oi_price_divergence",
    "basis_mean_reversion",
)
_MAX_HOLD_BY_TF: Dict[str, int] = {"5m": 144, "15m": 96, "1h": 72, "4h": 36, "1d": 24}
_BREAKEVEN_R_BAND: Tuple[float, ...] = (1.0, 1.2, 1.5)


def _resolve_knowledge_dir() -> Path:
    if D_KNOWLEDGE != _INIT_D_KNOWLEDGE:
        return D_KNOWLEDGE
    return getattr(config, "D_KNOWLEDGE", D_KNOWLEDGE)


def _research_briefs_digest(top: int = 3) -> str:
    """D-143：读取 knowledge/research_briefs.json 前 top 条假设，注入策略探索提示词。"""
    try:
        path = _resolve_knowledge_dir() / "research_briefs.json"
        if not path.exists():
            return ""
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return _degrade("research_briefs_read", e, "empty", "")
    if isinstance(raw, dict):
        items = None
        for k in ("briefs", "hypotheses", "items", "entries"):
            if isinstance(raw.get(k), list):
                items = raw[k]
                break
        if items is None:
            items = [raw] if raw else []
    elif isinstance(raw, list):
        items = raw
    else:
        return ""
    lines: List[str] = []
    for item in items[:max(1, top)]:
        if isinstance(item, str):
            txt = item.strip()
            if txt:
                lines.append(f"- [研究简报] {txt[:180]}")
            continue
        if not isinstance(item, dict):
            continue
        title = str(
            item.get("hypothesis") or item.get("title") or item.get("idea")
            or item.get("thesis") or item.get("name") or item.get("summary") or ""
        ).strip()
        summary = str(item.get("summary") or item.get("rationale") or item.get("mechanism") or "").strip()
        factors = item.get("factors") or item.get("suggested_factors") or []
        tf_hint = str(item.get("tf") or "").strip()
        parts: List[str] = []
        if title:
            parts.append(title[:100])
        if summary and summary != title:
            parts.append(summary[:100])
        if isinstance(factors, list) and factors:
            parts.append("因子=" + "+".join(str(x) for x in factors[:4]))
        if tf_hint:
            parts.append(f"周期={tf_hint}")
        if parts:
            lines.append("- [研究简报] " + " | ".join(parts)[:200])
    if not lines:
        return ""
    return "【🔬 外部研究简报（优先转化为多因子/波段假设）】\n" + "\n".join(lines)


# ── 组合/存活期修复（2026-09-16）：第一梯队 + 失败案例复用 ──────────────────
# 动机（生产实测）：
#   · factor_eval.json 是 dict schema（含 active_factors/dropped_*），而
#     _factor_metadata_digest 的评价分支只读 list ⇒ 永不命中，LLM 永远看不到
#     IC/IR/turnover/active ⇒ 组合时无"存活"概念、无视评估；
#   · ComboArchitect（worker_pipeline.py，禁区不可改）只收因子名，不收评估与
#     失败台账 ⇒ 均匀抽样 + 失忆重复是结构性必然；
#   · 结构失效知识（struct-*.json）与拒绝台账只进 legacy prompt，不进 pipeline。
# 处置（只改本文件，禁区零触碰）：
#   · 本段提供"第一梯队"（按 |IC| 排序的活跃因子）与"失败案例"（拒绝台账 +
#     结构失效 + 审计指令）的统一口径；
#     - LLM 路径：拼入传给 pipeline 的 distilled_rules（进 pipeline 的唯一通道）
#       与 legacy prompt，要求 LLM 自选因子 + 自述 why + 点名避开的失败；
#     · 机械路径（_synthesize）：按 |IC| 加权抽样替代均匀抽样，命中已知失效
#       组合直接重抽，rationale 写明选择依据（CEO/审计可读）。
_TENURE_FIRST_TIER_N = 10


def _eval_active_entries() -> List[Dict[str, Any]]:
    """读 factor_eval.json 的活跃因子条目（兼容 dict/list 双 schema）。"""
    try:
        eval_f = D_EVOLUTION / "factor_eval.json"
        if not eval_f.exists():
            return []
        eval_data = json.loads(eval_f.read_text(encoding="utf-8"))
        if isinstance(eval_data, dict):
            lst = eval_data.get("active_factors", []) or []
        elif isinstance(eval_data, list):
            lst = eval_data
        else:
            return []
        return [e for e in lst if isinstance(e, dict)]
    except Exception as e:  # noqa: BLE001
        return _degrade("eval_active_entries", e, "return_empty", [])


def _tenure_first_tier_names(n: int = _TENURE_FIRST_TIER_N) -> List[str]:
    """第一梯队：活跃因子按 |IC| 降序取前 n（基名，去掉 @tf 后缀）。"""
    entries = _eval_active_entries()
    try:
        entries.sort(key=lambda e: abs(float(e.get("ic") or 0.0)), reverse=True)
    except Exception as e:  # noqa: BLE001
        _degrade("tenure_first_tier_sort", e, "keep_file_order")
    out: List[str] = []
    for e in entries[:max(1, n)]:
        fn = e.get("factor") or e.get("name") or ""
        base = str(fn).split("@")[0].strip()
        if base and base not in out:
            out.append(base)
    return out


def _tenure_digest_for_prompt(top: int = _TENURE_FIRST_TIER_N) -> str:
    """第一梯队评价块：名次/IC/IR/turnover/active，供 LLM 自选时做存活依据。"""
    entries = _eval_active_entries()
    if not entries:
        return ""
    try:
        entries.sort(key=lambda e: abs(float(e.get("ic") or 0.0)), reverse=True)
    except Exception as e:  # noqa: BLE001
        _degrade("tenure_digest_sort", e, "keep_file_order")
    lines = ["【因子存活第一梯队（按|IC|排序，组合优先从中挑选主因子）】"]
    for i, e in enumerate(entries[:max(1, top)], 1):
        try:
            fn = str(e.get("factor") or e.get("name") or "")
            ic = float(e.get("ic") or 0.0)
            ir = float(e.get("ir") or 0.0)
            to = float(e.get("turnover") or 0.0)
            act = float(e.get("active_rate") or 0.0)
            lines.append(
                f"T{i} {fn}: IC={ic:.4f}, IR={ir:.2f}, turnover={to:.3f}, active={act:.3f}")
        except Exception as e:  # noqa: BLE001
            _degrade("tenure_digest_row", e, "drop_row")
    return "\n".join(lines)


def _known_failed_factor_sets(limit: int = 8) -> List[frozenset]:
    """已知失效组合的因子集合（struct-*.json 最近 limit 个，供机械路径避让）。"""
    sets: List[frozenset] = []
    try:
        if not D_KNOWLEDGE_ENTRIES.exists():
            return sets
        sfiles = sorted(D_KNOWLEDGE_ENTRIES.glob("struct-*.json"),
                        key=lambda q: q.stat().st_mtime, reverse=True)[:max(1, limit)]
        for p in sfiles:
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                ev = d.get("evidence") or {}
                fs = ev.get("factors") or []
                if len(fs) >= 2:
                    sets.append(frozenset(str(x).split("@")[0] for x in fs))
            except Exception as e:  # noqa: BLE001
                # D-114：单个 struct-* 读不出来 = 该条失效史缺席避让清单，
                # 点名文件，否则「为什么又重提这个组合」无从追。
                log.warning("[FAILED-SETS] 失效组合清单单项读取失败 %s：%s: %s"
                            "——该条未进避让清单", p.name, type(e).__name__, e)
                continue
    except Exception as e:  # noqa: BLE001
        # D-114：**返回空集与「没有失效史」不可区分** ⇒ 调用方会重提
        # 已经失败过的因子组合，烧掉试次预算。方向选择（不照抄 D-110 的
        # fail-closed）：空集会让机械避让面直接消失、生成吞吐归零，代价高于
        # 重提几个已知坏组合；故此处**显式化而非改方向**。
        log.warning("[FAILED-SETS] 失效组合清单整体不可读：%s: %s"
                    "——本轮按「无失效史」处理，会重提已失败组合", type(e).__name__, e)
    return sets


def _combo_failure_block(state: Dict[str, Any]) -> str:
    """组合尝试史块（D-061）：拒侧 + 已pass侧 + 审计指令（非空才渲染，由调用方拼装）。

    worker_pipeline.py 属禁区不可改 ⇒ 本函数经 _llm_combo_self_select_block 拼进
    distilled_rules 喂 pipeline 四步；legacy prompt 同样拼入——双通道同一份摘要。
    """
    parts: List[str] = []
    try:
        rj = _structure_reject_digest(state)
    except Exception as e:  # noqa: BLE001
        rj = _degrade("combo_reject_digest", e, "section_missing", "")
    if rj:
        parts.append("【⛔ 组合失败台账（同族禁止再提，必须换因子/换结构）】\n" + rj)
    try:
        pa = _tried_pass_digest(state)
    except Exception as e:  # noqa: BLE001
        pa = _degrade("combo_pass_digest", e, "section_missing", "")
    if pa:
        parts.append("【✅ 已 pass 台账（以下已终审通过在位：勿重复同构，只做正交增量）】\n" + pa)
    try:
        au = _audit_directives_digest()
    except Exception as e:  # noqa: BLE001
        au = _degrade("combo_audit_directives", e, "section_missing", "")
    if au:
        parts.append("【📋 审计层组合指令】\n" + au)
    return "\n\n".join(parts)


def _llm_combo_self_select_block(state: Dict[str, Any]) -> str:
    """LLM 自选组合上下文：第一梯队 + 失败案例 + 自述 why 的硬要求。

    同时喂给 worker pipeline（经 distilled_rules，禁区外唯一入口）与 legacy
    prompt。LLM 必须：①从因子库自选（优先第一梯队主因子 + 正交互补）；
    ②在 rationale 中自述每个因子的选择理由（IC/IR/存活/互补性）；
    ③点名本次避开的失败案例（台账族或 struct 组合），否则视为未读失败。
    """
    tenure = _tenure_digest_for_prompt()
    fail = _combo_failure_block(state)
    req = (
        "【组合自选纪律（必须执行）】\n"
        "1. 因子必须你自己从【可用底层因子库】中挑选，优先用第一梯队作主因子（T1~T5），"
        "配 1~2 个不同家族的正交互补因子（能流/波动率/动量/反转至少跨 2 个家族）；\n"
        "2. 每个提案的 rationale 必须写清：主因子为什么选它（引用其 IC/IR/turnover）、"
        "配角提供什么正交增益、以及本次具体避开了哪条失败案例（台账族名或 struct 因子组合）；\n"
        "3. 命中【已知组合结构失效】或失败台账同族的组合一律视为废案，不要提交。"
    )
    blocks = [b for b in (tenure, fail, req) if b]
    return "\n\n".join(blocks)


def _sorted_paused_digest(raw: str) -> str:
    """对 ceo_controls.paused_digest() 返回的无序 set 文本按字母排序，消除跨轮/跨进程抖动。"""
    if not raw:
        return ""
    items = sorted({x.strip() for x in str(raw).split(",") if x.strip()})
    return ", ".join(items)


def _ceo_directives_block(top_paused: int = 8, top_notes: int = 5) -> str:
    """D-061（2026-09-23 用户令）：CEO 层治理面 → worker 提示词（distilled_rules 通道）。

    来源 = ceo_controls.paused_digest()（暂停名单）+ notes_digest()（备注）。
    缺口修复：此前这两段**只进 legacy prompt**（worker pipeline 成功时 legacy 不被
    使用 ⇒ worker 四步看不见 CEO 手动暂停名单）。现补齐 distilled_rules 通道，
    worker 与 legacy 双通道同口径。封顶（paused 8 行 / notes 5 行、每行 ≤120 字）防膨胀。

    ⚠ 语义边界（第一性原理）：CEO"调整 worker 提示词"的**安全实现**是写治理段
    （结构化 surface：ceo_orders / audit_directives / ceo_paused / notes），
    由代码保证注入每个 worker prompt；**不**改写 worker_pipeline.py 硬编码底稿
    （禁区 + prompt↔config 漂移正是 2026-09-13 事故同类根因 + 免版本审计）。
    自愈闭环：反复打磨同族 → structure_reject 台账 → audit/self_improve 检测 →
    CEO 裁定（orders/hotfix）→ 指令面更新 → 下一轮 prompt 自动携带。
    """
    parts: List[str] = []
    try:
        pa = _sorted_paused_digest(ceo_controls.paused_digest())
        if pa:
            lines = [l[:120] for l in pa.splitlines() if l.strip()][:top_paused]
            if lines:
                parts.append("【🚫 CEO 暂停名单（禁止出现在提案中）】\n" + "\n".join(lines))
    except Exception as e:  # noqa: BLE001
        _degrade("ceo_paused_digest", e, "governance_block_dropped")
    try:
        nt = ceo_controls.notes_digest()
        if nt:
            lines = [l[:120] for l in nt.splitlines() if l.strip()][:top_notes]
            if lines:
                parts.append("【📝 CEO 备注（方向性要求）】\n" + "\n".join(lines))
    except Exception as e:  # noqa: BLE001
        _degrade("ceo_notes_digest", e, "governance_block_dropped")
    return "\n\n".join(parts)


MIN_HEALTHY_POOL = 24


def _candidate_pool_scored(cycle: Optional[int] = None) -> Tuple[List[str], Dict[str, float]]:
    """带评分的候选池：活跃因子按 |IC| 降序（第一梯队在前），其余补位评分为 0。

    只约束机械采样器；LLM 路径仍可自由提名（探索自由保留）。
    D-139：非烧透健康池低于 MIN_HEALTHY_POOL(24) 时，按 Epoch(cycle//10) 确定性顺序
    从真实注册表补齐至 24 个（严格剔除暂停、隔离与烧透因子），消除 35→9 饿死。
    """
    ordered: List[str] = []
    scores: Dict[str, float] = {}
    for e in sorted(_eval_active_entries(),
                    key=lambda x: abs(float(x.get("ic") or 0.0)), reverse=True):
        fn = str(e.get("factor") or e.get("name") or "").split("@")[0].strip()
        if fn and fn not in scores and not ceo_controls.is_paused(fn):
            ordered.append(fn)
            try:
                scores[fn] = abs(float(e.get("ic") or 0.0))
            except Exception:  # noqa: BLE001
                # D-120：按池内每个因子调用（可达数百次/轮）⇒ 声明而不逐次告警。
                # 0.0 = 该因子评分缺失（仍留在池里、排在末位），方向不变。
                scores[fn] = 0.0
    for f in ceo_controls.get_factor_priority():
        if f not in scores and not ceo_controls.is_paused(f):
            ordered.append(f)
            scores[f] = 0.0
    # 评分池为空时才回退注册表（绝不饿死搜索）；非空时不再掺入 800+ 未评估因子。
    if not ordered:
        try:
            import signal_sandbox
            for k in signal_sandbox.load_registry():
                if k not in scores and not ceo_controls.is_paused(k):
                    ordered.append(k)
                    scores[k] = 0.0
        except Exception as e:  # noqa: BLE001
            _degrade("registry_fallback", e, "pool_stays_empty")
    for f in _FALLBACK_FACTOR_POOL:
        if f not in scores and not ceo_controls.is_paused(f):
            ordered.append(f)
            scores[f] = 0.0
    try:
        import signal_sandbox
        _q = signal_sandbox.quarantined_names()
        if _q:
            ordered = [f for f in ordered if str(f).split("@")[0] not in _q]
            for q in list(scores):
                if str(q).split("@")[0] in _q:
                    scores.pop(q, None)
    except Exception as e:  # noqa: BLE001
        _degrade("quarantine_filter", e, "quarantined_may_reenter")
    try:
        _burned, _bk = _burned_regions()
        if _burned:
            _before_b = len(ordered)
            ordered = [f for f in ordered if str(f).split("@")[0] not in _burned]
            for _bf in list(scores):
                if str(_bf).split("@")[0] in _burned:
                    scores.pop(_bf, None)
            if len(ordered) != _before_b:
                log.info("_candidate_pool_scored: 烧透区域剔除 %d 个因子（%d→%d，烧透区域 %d 片）",
                         _before_b - len(ordered), _before_b, len(ordered), len(_bk))
    except Exception as e:  # noqa: BLE001
        _degrade("burned_regions_scored", e, "d062_exclusion_off")
    if len(ordered) < MIN_HEALTHY_POOL:
        try:
            import signal_sandbox
            _q2 = signal_sandbox.quarantined_names()
            _burned_fb, _ = _burned_regions()
            _cyc = cycle if cycle is not None else _BURNED_CACHE.get("cycle")
            _epoch = int(_cyc or 0) // 10
            _cands = []
            for k in sorted(signal_sandbox.load_registry()):
                _kn = str(k).split("@")[0]
                if k not in scores and not ceo_controls.is_paused(k) \
                        and _kn not in (_q2 or ()) and _kn not in (_burned_fb or ()):
                    _cands.append(k)
            if _cands:
                _rot = (_epoch * MIN_HEALTHY_POOL) % len(_cands)
                _cands = _cands[_rot:] + _cands[:_rot]
                _need = MIN_HEALTHY_POOL - len(ordered)
                for k in _cands[:_need]:
                    ordered.append(k)
                    scores[k] = 0.0
        except Exception as e:  # noqa: BLE001
            _degrade("registry_nonburned_fallback", e, "pool_below_min_healthy")
    return ordered, scores


def _sample_tenure_weighted(rng: random.Random, ordered: List[str],
                            scores: Dict[str, float], k: int) -> List[str]:
    """按 |IC| 加权不放回抽样：权重 = 1 + 20*|IC|（T1≈2.0，尾部≈1.3，池外=1.0）。

    保留探索：权重比最大约 2:1，第一梯队优先但不垄断；8 个组合中约 5~6 个落
    在梯队内，2~3 个自然流向池外新因子（与"第一梯队优先、兼顾探索"一致）。
    """
    cand = [f for f in ordered]
    picked: List[str] = []
    for _ in range(min(k, len(cand))):
        weights = [1.0 + 20.0 * max(0.0, float(scores.get(f) or 0.0)) for f in cand]
        tot = sum(weights) or 1.0
        r = rng.random() * tot
        acc, idx = 0.0, 0
        for j, w in enumerate(weights):
            acc += w
            if r <= acc:
                idx = j
                break
        picked.append(cand.pop(idx))
    return picked


# 因子类别前缀 → 中文类别名（用于 prompt 分组展示，仅影响可读性不影响判据）
_FACTOR_CLASS_HINTS = (
    ("cvd", "CVD能流"), ("absorb", "吸收"), ("taker", "Taker脉冲"),
    ("delta", "Delta推力"), ("squeeze", "挤压相变"), ("vol_", "波动率"),
    ("alpha101", "Alpha101"), ("atr", "ATR形态"), ("orderflow", "订单流"),
    ("iceberg", "冰山"), ("funding", "资金费率"), ("regime", "状态"),
    ("momentum", "动量"), ("reversion", "反转"), ("breakout", "突破"),
)


_EPOCH_CACHE: Dict[Tuple[Any, ...], Dict[str, Any]] = {}


def _factor_pool_digest(per_class: int = 6, burned_override: Optional[Any] = None) -> str:
    """从**真实注册表**动态生成 prompt 中的可用因子清单（T3, 2026-09-12）。

    为什么必须动态：旧实现硬编码 9 个因子名，而注册表实测是**数百**个量级（会漂，不写死数字）。
    LLM 视野被限死在 1% 的白名单内，超出即编造（实测历史种群 4 条候选引用了
    taker_exhaustion_climax_v1 / taker_exhaustion_snapback_v1_v1 等不存在名字，
    直接导致 T2 回填失败）。此处注入真实全集的分组采样，让 LLM 从可选项里挑，
    而不是从记忆里猜。
    """
    try:
        import factor_combo
        known = sorted(factor_combo.known_factor_names_cached())
    except Exception as e:  # noqa: BLE001
        known = _degrade("registry_digest", e, "static_fallback_pool",
                         sorted(_FALLBACK_FACTOR_POOL))
    if not known:
        known = sorted(_FALLBACK_FACTOR_POOL)
    # D-099：过滤**之前**的全库规模——原先只取过滤后的 `len(known)` 却标成「全库共」，标签与实现相反（D-071），且落在 LLM prompt 上。
    n_registry_total = len(known)

    # D-062（2026-09-25 用户令）：烧透区域因子**不列进** LLM 可见清单。
    # 「不给选项就不选」——prompt 摘要只是软提示，物理上移除才是闭环。
    # 同时列出被移除的名字，让 LLM 知道"为什么这些不在清单里"（避免它凭记忆补回来）。
    if burned_override is not None:
        _burned = burned_override
    else:
        try:
            _burned, _bk = _burned_regions()
        except Exception as e:  # noqa: BLE001
            _burned = _degrade("burned_prompt_filter", e, "hidden_list_off", {})
    if _burned:
        _hidden = sorted(n for n in known if str(n).split("@")[0] in _burned)
        if _hidden:
            known = [n for n in known if str(n).split("@")[0] not in _burned]   # 保序
    else:
        _hidden = []

    # 按类别归组；未匹配任何 hint 的归入"其它"
    groups: Dict[str, List[str]] = {}
    for nm in known:
        cls = "其它"
        for pref, label in _FACTOR_CLASS_HINTS:
            if nm.startswith(pref):
                cls = label
                break
        groups.setdefault(cls, []).append(nm)

    # 稳定抽样（步长取样，非随机 —— 保证 prompt 可复现，便于对照实验）
    lines = []
    for cls in sorted(groups, key=lambda c: (-len(groups[c]), c)):
        pool = groups[cls]
        step = max(1, len(pool) // per_class)
        picked = pool[::step][:per_class]
        lines.append(f"- {cls}({len(pool)}个可选): " + ", ".join(picked))
    lines.append(f"（全库共 {n_registry_total} 个真实注册因子" + (f"，扣除已封存区域后本轮可用 {len(known)} 个" if _hidden else "") + f"；以上为每类采样，写清单外的名字会被生成层硬门直接拒绝）")
    if _hidden:
        lines.append("⛔ 以下因子所在区域锁定集近邻复验已达上限"
                     f"（{len(_hidden)} 个，本轮物理移除，禁止提名）："
                     + ", ".join(_hidden[:12])
                     + ("…" if len(_hidden) > 12 else "")
                     + " —— 想用其思路请先注册**正交新因子**（新因子名 = 新区域，预算独立）")
    return "\n".join(lines) + "\n"


def epoch_pool_and_delta(state: Optional[Dict[str, Any]] = None,
                         per_class: int = 6) -> Tuple[str, List[str]]:
    """按 epoch = cycle // 10 冻结可用真实因子库快照，并实时计算 Δ_burned 增量黑名单。"""
    try:
        burned_now, _ = _burned_regions(state)
    except Exception as e:  # noqa: BLE001
        burned_now = _degrade("epoch_burned_regions", e, "empty_burned", {})
    cyc_raw = state.get("cycle") if isinstance(state, dict) else None
    cyc = int(cyc_raw or _BURNED_CACHE.get("cycle") or 1)
    epoch = cyc // 10
    key = (epoch, int(per_class), str(getattr(config, "D_STATE", "")), str(D_EVOLUTION))
    snap = _EPOCH_CACHE.get(key)
    if snap is None:
        if len(_EPOCH_CACHE) >= 8:
            _EPOCH_CACHE.pop(next(iter(_EPOCH_CACHE)))
        burned_epoch = frozenset(burned_now.keys())
        pool_str = _factor_pool_digest(per_class=per_class, burned_override=burned_epoch)
        snap = {"burned_epoch": burned_epoch, "pool_str": pool_str}
        _EPOCH_CACHE[key] = snap
    delta_burned = sorted(set(burned_now.keys()) - snap["burned_epoch"])
    return snap["pool_str"], delta_burned


def _log_strategy_reject(unknown: List[str]) -> None:
    """T3：把生成层因幻觉因子名而拒绝的提案记入审计台账（观测性，非门禁）。

    复用 evolve._audit 的 D_EVOLUTION/audit.json 既有模式，保持审计面单一。
    """
    try:
        import time as _t
        path = D_EVOLUTION / "audit.json"
        recs = read_json(path, [])
        recs.append({
            "action": "strategy_factor_reject",
            "unknown_factors": unknown[:20],
            "n_unknown": len(unknown),
            "at": _t.strftime("%Y-%m-%d %H:%M:%S"),
        })
        write_json_atomic(path, recs[-1000:])
    except Exception as e:  # noqa: BLE001
        _degrade("log_strategy_reject", e, "reject_ledger_lost")


_CVD_CLASS_FACTORS = {
    "cvd_absorption_reversal_v1", "cvd_squeeze_ignition_v1", "squeeze_cvd_breakout_v1",
}


def _cvd_non_discriminative() -> bool:
    """检查最近教训中 CVD 分离度是否持续 ≈0（非判别因子判定）。"""
    try:
        lessons = read_json(D_EVOLUTION / "lessons.json", [])
        recent_cvd = []
        for l in lessons[-15:]:
            text = l.get("text", "")
            if "ΔCVD=" in text:
                import re
                m = re.search(r"ΔCVD=([+-]?\d+\.\d+)", text)
                if m:
                    recent_cvd.append(float(m.group(1)))
        if len(recent_cvd) >= 3:
            return all(abs(v) < 0.0005 for v in recent_cvd[-5:])
    except Exception as e:
        _degrade("cvd_discriminative", e, "cvd_class_not_excluded")
    return False


def _candidate_factor_pool() -> List[str]:
    """组合因子池：factor_eval（**选择面**）→ CEO 优先级 → [选择面为空时] 沙箱注册表 → 静态优质因子库。

    ★ 2026-09-12 架构审查 P0-①：**这是 D3 的真正修复**。

    旧实现把**全量注册表（848 个）无条件追加**进池，而生成器用
    `rng.sample(pool, k)`（见 `_synthesize_factor_combos`）做的正是
    **均匀随机抽样** ⇒ **池内排序毫无意义**，`factor_eval` 的评估结果被完全旁路
    （实测：846 个因子均匀抽样，其中仅 5 个有评估）。
    也就是说，"接线 factor_eval"单独做并不能修好 D3 —— 必须先让排序/筛选
    对消费端**真正有效**。

    而 `factor_eval.json` 的语义本就是**选择面**：`governance.py` 与
    `signal_sandbox.py` 的注释均如此表述（"选择面（factor_eval.json）"），
    `ceo_controls.max_active_factors = 25` 亦印证"活跃因子应当有上限"。

    现改为：**活跃因子非空时，它就是搜索面**；注册表降级为"选择面为空"时的兜底
    （评估未跑/全部未达标 ⇒ 绝不饿死搜索）。于是 IC 评估成为**准入闸门**，
    而不是一份没人消费的排序表。

    **探索性不受损**：本池只约束**机械采样器**；LLM 提案路径
    （`strategy.py` 的 LLM 提案）仍可自由提名任意因子，只受 `factor_exists` /
    熔断 / 隔离名单约束。故"质量闸门"与"探索自由"各自保留。
    """
    pool: List[str] = []
    cvd_filtered = _cvd_non_discriminative()
    selection_surface_used = False
    try:
        eval_f = D_EVOLUTION / "factor_eval.json"
        if eval_f.exists():
            eval_data = json.loads(eval_f.read_text(encoding="utf-8"))
            f_list = eval_data.get("active_factors") if isinstance(eval_data, dict) else eval_data
            for entry in f_list or []:
                fn = entry.get("factor") or entry.get("name") if isinstance(entry, dict) else None
                if fn:
                    fn_base = str(fn).split("@")[0]
                    if fn_base not in pool and not ceo_controls.is_paused(fn_base):
                        pool.append(fn_base)
            selection_surface_used = bool(pool)
    except Exception as e:
        _degrade("factor_eval_read", e,
                 "selection_surface_empty_falls_back_to_full_registry")
    for f in ceo_controls.get_factor_priority():
        if f not in pool and not ceo_controls.is_paused(f):
            pool.append(f)
    if not selection_surface_used:
        # 兜底：选择面为空 → 回退全量注册表。**绝不饿死搜索**（fail-open 的边界仅此一处）。
        try:
            import signal_sandbox
            for k in signal_sandbox.load_registry():
                if k not in pool and not ceo_controls.is_paused(k):
                    pool.append(k)
        except Exception as e:
            _degrade("registry_fallback", e, "pool_stays_empty")
        for sf in _STRUCTURAL_BUILTIN_FACTORS:
            if sf in pool or ceo_controls.is_paused(sf):
                continue
            try:
                if factor_combo.factor_exists(sf):
                    pool.append(sf)
            except Exception as e:  # noqa: BLE001
                _degrade("structural_factor_pool", e, "skip_structural_factor", factor=sf)
    for f in _FALLBACK_FACTOR_POOL:
        if f not in pool and not ceo_controls.is_paused(f):
            pool.append(f)
    if cvd_filtered:
        pool = [f for f in pool if f not in _CVD_CLASS_FACTORS]
    # 已隔离因子（前视事故）在本池**第一层排除**；
    # ⚠️ D-120 更正：本池**不是最后一道闸** —— 终审
    # `evolve_gate._factor_code_audit` 会再查一次，且读不到隔离名单即硬否决（D-110）。
    # 即便 factor_eval / factor_priority 等选择面残留旧名，也不允许再被组合出线
    # （c1122 补漏：隔离必须同时覆盖选择面，否则被隔离因子会被重新组合进新策略——
    #  实测 taker_exhaustion_snapback_v1_v1 曾因 factor_eval 残留而继续出线）。
    try:
        import signal_sandbox
        _q = signal_sandbox.quarantined_names()
        if _q:
            pool = [f for f in pool if str(f).split("@")[0] not in _q]
    except Exception as e:  # noqa: BLE001
        _degrade("quarantine_filter", e, "quarantined_may_reenter")
    # D-062（2026-09-25）：烧透区域因子从**机械生成池**剔除。
    # 机械合成（_synthesize_factor_combos）不经 LLM，prompt 摘要对它无效；
    # 这是 108/107/96 次重复生产的机械侧根源。台账不可读时优雅退化（不误杀）。
    try:
        _burned, _bk = _burned_regions()
        if _burned:
            _before = len(pool)
            pool = [f for f in pool if str(f).split("@")[0] not in _burned]
            _after = len(pool)
            if _after != _before:
                log.info("_candidate_factor_pool: 烧透区域剔除 %d 个因子（%d→%d，烧透区域 %d 片）",
                         _before - _after, _before, _after, len(_bk))
    except Exception as e:  # noqa: BLE001
        _degrade("burned_regions", e, "d062_exclusion_off")
    if len(pool) < 2:
        try:
            import signal_sandbox
            _q2 = signal_sandbox.quarantined_names()
            _burned_fb, _ = _burned_regions()
            for k in sorted(signal_sandbox.load_registry()):
                _kn = str(k).split("@")[0]
                if k not in pool and not ceo_controls.is_paused(k) \
                        and _kn not in (_q2 or ()) and _kn not in (_burned_fb or ()) \
                        and (not cvd_filtered or _kn not in _CVD_CLASS_FACTORS):
                    pool.append(k)
        except Exception as e:  # noqa: BLE001
            _degrade("registry_nonburned_fallback", e, "pool_below_2")
    return pool


def _synthesize_factor_combos(state: Dict[str, Any], max_combos: int = 8) -> List[Dict[str, Any]]:
    """因子中台核心：从注册表与优先级因子池合成多因子组合策略。

    2026-09-16 组合/存活期修复②：均匀抽样 → |IC| 加权 + 已知失效重抽。

    D-091：把假设族也纳入中台。
    ⚠️ **D-093 更正（实测推翻 D-091 §53）**：「8 槽 3/3/2」**只描述本函数内部**，
      不是每轮总结构数——全仓按 `max_combos=8` 调的只有一处；实测每轮总结构
      **39~52**（均值 43.7）、族分布 **58.8/24.0/17.2**（台账 `C-2026-09-30-07`），
      且 `factor_combo` 另有**不参与族轮转**的独占路径 `_mutate_speciated_population`。
    ⚠️ **不要**「加一个族就加一个槽位」：`derive_dsr_inputs` 的 `n_trials` 是**全局**的，
      槽位↑ ⇒ 试验数↑ ⇒ `expected_max_sr`↑ ⇒ **及格线自己抬高**，看起来像改进。
      该纪律**仍成立**，但它当初保护的「总结构数 8」是**错的**（实际 39~52）。
    ⚠️ 残留混淆：`tf`/`method` 仍由 `i%4` 决定，与族号 `i%3` 不完全正交。
    """
    ordered, _scores = _candidate_pool_scored(cycle=state.get("cycle"))
    candidate_factors = ordered or _candidate_factor_pool()
    _failed_sets = _known_failed_factor_sets()

    if len(candidate_factors) < 2:
        return []


    combos: List[Dict[str, Any]] = []
    gen = state.get("generation", 1)
    rng = random.Random(gen * 31 + state.get("cycle", 1))

    # 周期集合的唯一真源是 config.CRYPTO_TFS（2026-09-13 立为不变量，见本文件 _normalize）。
    # 此处原自带第二份清单 ["1m","5m","15m","1h"]：既漏掉 4h（在 CRYPTO_TFS 内），
    # 又会在 1m 退出后继续生成必然被 _normalize 拒绝的提案（D-052，2026-09-18）。
    tfs = ["15m"] + [t for t in CRYPTO_TFS if t != "15m"]
    # c1045验证: vol_squeeze策略超额Sharpe-9.494(回撤-96%),是假突破重灾区
    # 成功策略集中在vol_expand门控或无门控,据此调整门控权重分布
    gates = ["vol_expand", "vol_expand", "trend_up", "trend_down", None]


    for i in range(max_combos):
        family = FAMILY_CYCLE[i % len(FAMILY_CYCLE)]
        k_count = 2 if (i % 2 == 0 or len(candidate_factors) < 3) else 3
        # 2026-09-16：|IC| 加权抽样（替代 rng.sample 均匀抽样）+ 命中已知失
        # 效组合时重抽（最多 3 次），避免机械重复生产 struct-*.json 已证伪的组合。
        sample_factors: List[str] = []
        for _try in range(4):
            cand_pick = _sample_tenure_weighted(
                rng, candidate_factors, _scores, k=min(k_count, len(candidate_factors)))
            if not cand_pick:
                break
            if frozenset(s.split("@")[0] for s in cand_pick) not in _failed_sets:
                sample_factors = cand_pick
                break
            sample_factors = cand_pick
        if not sample_factors:
            continue
        
        if len(sample_factors) == 2:
            weights = [0.5, 0.5] if i % 3 == 0 else [0.6, 0.4]
        else:
            weights = [0.4, 0.3, 0.3]

        factors_spec = []
        for idx, fname in enumerate(sample_factors):
            direction = 1 if (idx % 2 == 0 or not fname.startswith("alpha101_004")) else -1
            factors_spec.append({
                "name": fname,
                "weight": weights[idx],
                "direction": direction,
                "params": {},
            })

        tf = tfs[i % len(tfs)]
        gate = gates[i % len(gates)]
        method = "weighted_score" if i % 4 != 3 else "voting"
        score_th = 0.65 if method == "weighted_score" else 0.5

        # D-136（N3-Plus）：出场坐标系相位 = (tf 序号 + 轮内序号 + 轮次奇偶) 的跨维相位。
        # 旧式 i%2 与 i%len(tfs)=i%4 同相（gcd(2,4)=2）⇒ 5m(i=0,4)/1h(i=2,6) 恒走固定
        # 百分比、15m/4h 恒走 ATR（真机 21 轮实测 5m 0/358、1h 0/111 ATR 占比 0.0%，
        # 47.6% 轮次 atr_specs==0 = 事故 2 的同余共振）。新式 max_combos=8 时每个 tf 恰
        # 出现 2 次且 _round_idx 奇偶相反 ⇒ 四周期各自恰 1 条纯 ATR + 1 条固定百分比
        #（严格 1:1 正交）；_cyc_parity 让相邻轮次相位自动翻转。条数不加、槽位不动
        #（max_combos 不变 ⇒ DSR 及格线不动）。
        _exit_params: Dict[str, Any] = {}
        _tf_idx = i % len(tfs)
        _round_idx = i // len(tfs)
        _cyc_parity = int(state.get("cycle") or 0) % 2
        if (_tf_idx + _round_idx + _cyc_parity) % 2 == 1:
            _exit_params.update(_atr_exit_variant())
        else:
            _exit_params["sl"] = _pick_exit(i)[0]
            _exit_params["tp"] = _pick_exit(i)[1]
            _exit_params["trail"] = _pick_trail(_pick_exit(i)[0], i, _pick_exit(i)[1])

        spec = {

            "template": family,
            "symbol": "BTCUSDT",
            "tf": tf,
            "params": {
                "factors": factors_spec,
                "method": method,
                "score_threshold": score_th,
                # D-091：consensus_q 只对 factor_consensus 有意义；另两族带同名字段是
                # 无害的（compute_signals 按 family 分派时只有 consensus 读它），
                # 但**不为它单独占参数预算**——三族共用同一 BOUNDS 白名单。
                "consensus_q": (0.35, 0.5, 0.65, 0.8)[(i // len(FAMILY_CYCLE)) % 4],
                "state_gate": gate,
                **_exit_params,
            },
            "rationale": (
                f"D-001多因子中台合成[{family}]: {'+'.join(sample_factors)}|gate={gate or 'none'}|payoff=3:1"
                f"|tenure_rank={[(ordered.index(s) + 1) if s in ordered else '-' for s in sample_factors]}"
            ),
        }

        norm_s = _normalize(spec)
        if norm_s and norm_s not in combos:
            combos.append(norm_s)
        if len(combos) >= max_combos:
            break

    return combos


def _steer_consensus_15m(
    state: Dict[str, Any],
    max_specs: int = 6,
    tfs: Optional[Sequence[str]] = None,
    templates: Optional[Sequence[str]] = None,
) -> List[Dict[str, Any]]:
    """定向增发通道：支持多周期与多假设族排程，默认保持 15m + factor_consensus 向后兼容。"""
    if max_specs <= 0:
        return []
    tfs_list = [str(t) for t in tfs] if tfs else ["15m"]
    tpl_list = [str(t) for t in templates] if templates else ["factor_consensus"]
    ordered, _scores = _candidate_pool_scored(cycle=state.get("cycle"))
    candidate_factors = ordered or _candidate_factor_pool()
    if _cvd_non_discriminative():
        _non_cvd = [f for f in candidate_factors if str(f).split("@")[0] not in _CVD_CLASS_FACTORS]
        if len(_non_cvd) >= 2:
            candidate_factors = _non_cvd
    _non_banned = [f for f in candidate_factors if not template_breaker.is_banned(str(f).split("@")[0])]
    if len(_non_banned) >= 2:
        candidate_factors = _non_banned
    _failed_sets = _known_failed_factor_sets()
    if len(candidate_factors) < 2:
        return []

    specs: List[Dict[str, Any]] = []
    gen, cyc = int(state.get("generation", 1) or 1), int(state.get("cycle", 1) or 1)
    rng = random.Random(gen * 37 + cyc + 7)
    gates = ("vol_expand", "trend_up", "trend_down", "vol_squeeze", None)
    consensus_qs = (0.50, 0.65, 0.75, 0.50)
    _feasible_exits = (_EXIT_GEOMETRY_BAND[1], _EXIT_GEOMETRY_BAND[2], _EXIT_GEOMETRY_BAND[6])
    _swing_exits = ((0.025, 0.075), (0.030, 0.090), (0.025, 0.100))
    _cyc_parity, _used_fsets, _used_combos, _pair_pool = cyc % 2, set(), set(), []
    for _a in range(len(candidate_factors)):
        for _b in range(_a + 1, len(candidate_factors)):
            _pair = [candidate_factors[_a], candidate_factors[_b]]
            if frozenset(s.split("@")[0] for s in _pair) not in _failed_sets:
                _pair_pool.append(_pair)
    if _pair_pool:
        _rot = (cyc * max_specs) % len(_pair_pool)
        _pair_pool = _pair_pool[_rot:] + _pair_pool[:_rot]
    _triple_pool: Optional[List[List[str]]] = None
    _multidim = len(tfs_list) > 1 or len(tpl_list) > 1
    _prod_multitf_eg = tfs is not None and tuple(tfs) == _STEER_MULTITF_SCHEDULE
    _event_gates = ("session_open", "funding_extreme", "pair_divergence", "vol_breakout")

    for i in range(max_specs):
        tf = tfs_list[i % len(tfs_list)]
        _phase = i // len(tfs_list) if len(tfs_list) > 1 else 0
        tpl = tpl_list[(i + _phase) % len(tpl_list)]
        k_count = 2 if (i % 3 != 2 or len(candidate_factors) < 3) else 3
        sample_factors: List[str] = []
        for _try in range(12):
            cand_pick = _sample_tenure_weighted(
                rng, candidate_factors, _scores, k=min(k_count, len(candidate_factors)))
            if not cand_pick:
                break
            _fs = frozenset(s.split("@")[0] for s in cand_pick)
            if _fs not in _failed_sets and _fs not in _used_fsets:
                sample_factors = cand_pick
                break
            if _fs not in _used_fsets and not sample_factors:
                sample_factors = cand_pick
        if not sample_factors or frozenset(s.split("@")[0] for s in sample_factors) in _used_fsets:
            sample_factors = []
            for _pair in _pair_pool:
                if frozenset(s.split("@")[0] for s in _pair) not in _used_fsets:
                    sample_factors = list(_pair)
                    break
        if not sample_factors and len(candidate_factors) >= 3:
            if _triple_pool is None:
                _triple_pool = []
                _cap_f = candidate_factors[:14]
                for _a in range(len(_cap_f)):
                    for _b in range(_a + 1, len(_cap_f)):
                        for _c in range(_b + 1, len(_cap_f)):
                            _tri = [_cap_f[_a], _cap_f[_b], _cap_f[_c]]
                            if frozenset(s.split("@")[0] for s in _tri) not in _failed_sets:
                                _triple_pool.append(_tri)
            for _tri in _triple_pool:
                if frozenset(s.split("@")[0] for s in _tri) not in _used_fsets:
                    sample_factors = list(_tri)
                    break
        if not sample_factors and _multidim:
            for _pair in _pair_pool:
                _fs = frozenset(s.split("@")[0] for s in _pair)
                if (_fs, tf, tpl) not in _used_combos:
                    sample_factors = list(_pair)
                    break
        if not sample_factors:
            continue
        _fs_picked = frozenset(s.split("@")[0] for s in sample_factors)
        _used_fsets.add(_fs_picked)
        _used_combos.add((_fs_picked, tf, tpl))

        if len(sample_factors) == 2:
            weights = [0.5, 0.5] if (i + (i // 4)) % 2 == 0 else [0.6, 0.4]
        else:
            weights = [0.4, 0.3, 0.3]

        _contrast_dir = ((i + _phase + _cyc_parity) % 2 == 1)
        factors_spec = []
        for idx, fname in enumerate(sample_factors):
            direction = -1 if (idx == 1 and (_contrast_dir or fname.startswith("alpha101_004"))) else 1
            factors_spec.append({
                "name": fname,
                "weight": weights[idx],
                "direction": direction,
                "params": {},
            })

        gate = gates[(i + _phase) % len(gates)]
        cq = consensus_qs[i % len(consensus_qs)]
        _exit_params: Dict[str, Any] = {}
        # D-142: 优先 >=50% ATR 动态出场（2/3 ATR, 1/3 固定波段）；1h/4h 放宽波段止盈止损间距。
        if (i + _cyc_parity) % 3 != 0:
            if tf in ("1h", "4h"):
                _exit_params.update({"sl_atr": 2.0, "tp_atr": 6.0, "trail_atr": 2.5})
            else:
                _exit_params.update(_atr_exit_variant())
        else:
            if tf in ("1h", "4h"):
                _ex = _swing_exits[(i // 2) % len(_swing_exits)]
            else:
                _ex = _feasible_exits[(i // 2) % len(_feasible_exits)]
            _exit_params["sl"] = _ex[0]
            _exit_params["tp"] = _ex[1]
            _exit_params["trail"] = _pick_trail(_ex[0], i, _ex[1])
        # D-143: 现代波段出场（屏蔽反向噪声脉冲 + 保本护盾 + 周期缩放时间止损）与纯ATR/固定出场交替并存
        if (i + _cyc_parity) % 2 == 1:
            _exit_params["ignore_signal_exit"] = 1
            _exit_params["breakeven_r"] = _BREAKEVEN_R_BAND[(i // 2) % len(_BREAKEVEN_R_BAND)]
            _exit_params["max_hold_bars"] = _MAX_HOLD_BY_TF.get(tf, 72)

        _score_th = 0.50 if tpl == "factor_rank" else 0.65
        _params: Dict[str, Any] = {
            "factors": factors_spec,
            "method": "weighted_score",
            "score_threshold": _score_th,
            "state_gate": gate,
            **_exit_params,
        }
        if tpl == "factor_consensus":
            _params["consensus_q"] = cq
        if _prod_multitf_eg and (i % 4 == 3):
            _params["event_gate"] = _event_gates[(i // 4) % len(_event_gates)]

        _cq_tag = f"|cq={cq}" if tpl == "factor_consensus" else ""
        spec = {
            "template": tpl,
            "symbol": "BTCUSDT",
            "tf": tf,
            "params": _params,
            "rationale": (
                f"D-142定向增发[{tpl}@{tf}]: {'+'.join(sample_factors)}"
                f"|gate={gate or 'none'}{_cq_tag}"
            ),
        }
        norm_s = _normalize(spec)
        if norm_s and norm_s not in specs:
            specs.append(norm_s)
    return specs


def _mutate_speciated_population(state: Dict[str, Any], max_parents: int = 5) -> List[Dict[str, Any]]:
    """分小生境亲本变异。"""
    pop = population.load()
    if not pop:
        return []
    try:
        _burned_mut, _ = _burned_regions(state)
    except Exception as e:  # noqa: BLE001
        _burned_mut = _degrade("burned_regions_mutate", e, "no_parent_burn_filter", {})
    by_niche: Dict[str, List[Dict[str, Any]]] = {}
    for e in pop:
        nk = params.niche_key_of(e["spec"])
        if _spec_has_frozen(e["spec"]):
            continue
        if _burned_mut:
            _fnames = [str(f.get("name") or "").split("@")[0]
                       for f in ((e.get("spec") or {}).get("params") or {}).get("factors") or []
                       if isinstance(f, dict)]
            if any(fn in _burned_mut for fn in _fnames):
                continue
        by_niche.setdefault(nk, []).append(e)

    parents = []
    for nk, members in by_niche.items():
        members.sort(key=lambda x: x.get("composite_fitness", x.get("fitness", 0.0)), reverse=True)
        parents.append(members[0])

    parents.sort(
        key=lambda x: (
            1 if (x.get("spec", {}).get("template") == "factor_consensus"
                  and x.get("spec", {}).get("tf") == "15m") else 0,
            1 if x.get("spec", {}).get("template") == "factor_consensus" else 0,
            1 if x.get("spec", {}).get("tf") == "15m" else 0,
            x.get("composite_fitness", x.get("fitness", 0.0)),
        ),
        reverse=True,
    )
    selected_parents = []
    _seen_parent_fsets = set()
    for _p in parents:
        _pf = frozenset(
            str(f.get("name") or "").split("@")[0]
            for f in ((_p.get("spec") or {}).get("params") or {}).get("factors") or []
            if isinstance(f, dict) and f.get("name")
        )
        if _pf and _pf in _seen_parent_fsets:
            continue
        if _pf:
            _seen_parent_fsets.add(_pf)
        selected_parents.append(_p)
        if len(selected_parents) >= max_parents:
            break

    specs = []
    for e in selected_parents:
        tpl = e["spec"]["template"]
        if tpl in MULTIFACTOR_TEMPLATES:
            base_p = dict(e["spec"]["params"])
            factors_list = [dict(f) for f in base_p.get("factors", [])]
            if factors_list:
                idx = random.randint(0, len(factors_list) - 1)
                factors_list[idx]["weight"] = max(0.1, factors_list[idx].get("weight", 0.5) + random.choice([-0.1, 0.1]))
                tot = sum(f["weight"] for f in factors_list)
                for f in factors_list:
                    f["weight"] = round(f["weight"] / tot, 4)
            base_p["factors"] = factors_list
            # D-091：阈值上界按族。factor_rank 的分数恒在 [-1,1]（秩线性映射），
            # 沿用 1.5 上界等于允许 0.5~1.0 的全零激活区间 ⇒ 必然零信号 ⇒ 被 E1 杀掉。
            _th_hi = 1.0 if tpl == "factor_rank" else 1.5
            base_p["score_threshold"] = max(0.1, min(_th_hi, base_p.get("score_threshold", 0.5) + random.choice([-0.05, 0.05])))
            if tpl == "factor_consensus":
                _cq = float(base_p.get("consensus_q", 0.5)) + random.choice([-0.1, 0.1])
                base_p["consensus_q"] = round(max(0.05, min(0.95, _cq)), 4)
            s = _normalize({"template": tpl, "symbol": "BTCUSDT",
                            "tf": e["spec"].get("tf", "15m"), "params": base_p,
                            "rationale": f"因子组合亲本变异@{params.niche_key_of(e['spec'])}"})
            if s and s not in specs:
                specs.append(s)
        else:
            # D-003 硬边界：非多因子族亲本（历史单因子残留）不再发射
            # 单因子变体——只允许多因子族亲本进入分生境变异（D-091：三族均可，
            # 且**保留父代的族**：变异是族内搜索，跨族改写是另一个函数的事）。
            continue
    return specs


def _exit_caliber_counts(items) -> Dict[str, int]:
    """出场坐标系三分类计数（**互斥完备**）：`atr` / `fixed` / `none`。

    口径单一真源：本函数同时服务跟踪行的**输入侧**与**输出侧**，
    这样「ATR 提案被结构过滤吃掉」才可测（输入 atr>0 且输出 atr==0）。
    ATR 判定取「任一 ATR 键 > 0」，与 `normalize` 的互斥保证、撮合层
    `backtest_lib:1406-1408` 的激活语义同源（D-137 A4）。
    """
    n = {"atr": 0, "fixed": 0, "none": 0}
    for s in items:
        p = (s or {}).get("params") or {}
        if any(p.get(_k, 0) for _k in ("sl_atr", "tp_atr", "trail_atr")):
            n["atr"] += 1
        elif any(_k in p for _k in ("sl", "tp", "trail")):
            n["fixed"] += 1
        else:
            n["none"] += 1
    return n


def _filter_structurally_degenerate(specs, min_co=None, cycle=None, channel_stats=None):
    """剔除**结构性退化**的组合。与 `combo_structure` 同判据、同 MIN_CO。

    退化定义（**只用定义式，不做启发式判断**）：

    * **E1 零激活配重**：组合内某因子在样本内**激活 0 次**（从不产生信号）
      ⇒ 名义多因子、实质单因子 —— 而 D-003 明确禁止单因子独立出线，
      此类组合属**形式合规、实质违规**。
    * **E3 / E4 且共激活 ≥ MIN_CO**：因子对**恒反向**（相互抵消，净信号趋零）
      或**恒同向**（完全冗余，无信息增益）。

    **不**据 E2（无共激活）剔除 —— "不共振"本身不等于退化，可能只是各自择时。

    因子序列按 (名称, symbol, tf) 缓存，20 个候选通常只需算 ~30 个因子（约 20 秒）。
    任何异常都按"不剔除"处理（绝不因核验失败而饿死搜索）。

    D-137（A1 零轮归因）：新增 `channel_stats`（各生成通道的产出数）。
    非空 ⇒ **即使 `dropped` 为空也写一行**——「本轮什么都没产出」正是零轮归因
    最需要的那一行，而旧实现只在有剔除时落账，于是零轮永远查无实据。
    """
    try:
        import combo_structure as _cs
    except Exception as e:  # noqa: BLE001
        return _degrade("combo_structure_import", e, "structural_filter_off", specs)
    # MIN_CO 的**单一真源**在 factor_eval（与选择器同一常量）；取不到才回退默认值。
    _min_co = min_co
    if _min_co is None:
        try:
            import factor_eval as _fe
            _min_co = int(_fe.STRUCT_MIN_CO)
        except Exception as e:  # noqa: BLE001
            _min_co = _degrade("struct_min_co", e, "use_literal_default", 50)
    _min_co = int(_min_co)
    _rows_cache: Dict[Any, Any] = {}
    _sig_cache: Dict[Any, Any] = {}

    def _rows(symbol="BTCUSDT", tf="15m"):
        """本节点用的行窗口：与 worker / 终审**同口径**（config.window_rows 单一真源）。
        窗口在数据边界施加，此处不再自行截断。"""
        sym = str(symbol or "BTCUSDT").strip().upper() or "BTCUSDT"
        rk = (sym, tf)
        if rk not in _rows_cache:
            try:
                import data as _data
                r, _note = _data.get_bars(sym, tf,
                                          window=config.window_rows(tf))
                _rows_cache[rk] = r
            except Exception as e:  # noqa: BLE001
                _rows_cache[rk] = _degrade("combo_rows", e, "no_rows", [])
        return _rows_cache[rk]

    def _series(name, tf, symbol="BTCUSDT"):
        sym = str(symbol or "BTCUSDT").strip().upper() or "BTCUSDT"
        ck = (name, sym, tf)
        if ck not in _sig_cache:
            try:
                import factor_combo as _fc
                r = _rows(sym, tf)
                s = _fc.compute_factor_series(
                    {"name": name, "weight": 1.0, "params": {"_symbol": sym, "_tf": tf}}, r,
                    [float(x["close"]) for x in r], [float(x["high"]) for x in r],
                    [float(x["low"]) for x in r], [float(x["volume"]) for x in r])
                _sig_cache[ck] = s if s and len(s) == len(r) else None
            except Exception as e:  # noqa: BLE001
                _sig_cache[ck] = _degrade("combo_series", e, "no_series", None)
        return _sig_cache[ck]

    out, dropped = [], []
    for s in specs or []:
        fs = (s.get("params") or {}).get("factors") or []
        tf = s.get("tf") or "15m"
        spec_sym = str(s.get("symbol") or "BTCUSDT").strip().upper() or "BTCUSDT"
        if s.get("template") not in MULTIFACTOR_TEMPLATES or len(fs) < 2:
            out.append(s)
            continue          # 单因子/单模板不属本过滤范围（其命运由 D-045 先验决定）
        series, ok = [], True
        for f in fs:
            fname = str(f.get("name") or "")
            eval_sym = spec_sym if (fname == "btc_lead_lag" and spec_sym != "BTCUSDT") else "BTCUSDT"
            ser = _series(fname, tf, symbol=eval_sym)
            if ser is None:
                ok = False
                break
            series.append(ser)
        if not ok:
            out.append(s)
            continue          # 无法核验 ⇒ 不剔除
        n = len(series[0])
        act = [sum(1 for x in ser if x != 0) for ser in series]
        tags = []
        if any(a == 0 for a in act):
            tags.append("E1_零激活配重")
        for i in range(len(series)):
            for j in range(i + 1, len(series)):
                a, b = series[i], series[j]
                co = same = 0
                for t in range(min(len(a), len(b))):
                    x, y = a[t], b[t]
                    if x != 0 and y != 0:
                        co += 1
                        if x == y:
                            same += 1
                if co >= _min_co and co > 0:
                    ag = same / co
                    if ag == 0.0:
                        tags.append("E3_恒反向")
                    elif ag == 1.0:
                        tags.append("E4_完全冗余")
        if tags:
            dropped.append((s, sorted(set(tags))))
        else:
            out.append(s)

    if dropped or channel_stats is not None:
        # ⚠️ 只在**真实轮次**（cycle 为正整数）写台账。
        # 动机（本轮真实踩到）：我用手工/分析方式调用本函数做检验时，会把
        # "in=10/out=7" 这类**检验行**写进同一台账，而它与真实轮次的行**无法区分** ——
        # 我因此误判"过滤器未生效"（其实读的是部署前写的旧文件）。
        # 故：cycle 非正整数 ⇒ 视为检验调用，不落台账（保持台账只含生产事实）。
        # D-136 审计轨迹补齐：backtests/c*.json 有滚动清理，历史轮次的坐标系分布会丢；
        # 此处复用既有写入点（零新增 I/O，免疫闸门 15）。
        # D-137（A1 + A3）：① 跟踪行改**三分口径**（atr / fixed / none 互斥完备，
        # 旧 fixed_out = 「非 ATR」把「一个出场键都没有」也算进去，标签失真）；
        # ② 带 `channels`（各生成通道产出数）时即使无剔除也落一行 ⇒ 零轮可归因；
        # ③ 同时记**输入侧**三分类（atr_in/fixed_in/none_in）⇒「ATR 提案被结构过滤
        # 吃掉」与「生成端根本没产出 ATR」从此可区分（零轮归因的直接判据）；
        # ④ `exit_caliber` 标记口径版本（旧行无此键，回看按它或 `at` 截断）。
        _cal_in = _exit_caliber_counts(specs or [])
        _cal_out = _exit_caliber_counts(out)
        if isinstance(cycle, int) and cycle > 0:
            try:
                import json as _json
                from state import now_iso as _now
                with open(D_EVOLUTION / "funnel_ledger.jsonl", "a", encoding="utf-8") as _fh:
                    _fh.write(_json.dumps({
                        "cycle": cycle, "stage": "strategy_struct_filter",
                        "in": len(specs or []), "out": len(out),
                        "dropped": len(dropped),
                        "atr_in": _cal_in["atr"], "fixed_in": _cal_in["fixed"],
                        "none_in": _cal_in["none"],
                        "atr_out": _cal_out["atr"], "fixed_out": _cal_out["fixed"],
                        "none_out": _cal_out["none"],
                        "exit_caliber": "atr_fixed_none_v2",
                        "channels": channel_stats or {},
                        "tags": sorted({t for _s, ts in dropped for t in ts}),
                        "samples": [[f.get("name") for f in
                                     ((ss.get("params") or {}).get("factors") or [])]
                                    for ss, _ts in dropped[:3]],
                        "min_co": _min_co, "at": _now(),
                    }, ensure_ascii=False) + "\n")
            except Exception as e:  # noqa: BLE001
                _degrade("funnel_ledger_append", e, "filter_audit_row_lost")
    return out


def _plugin_rotation_specs(state: Dict[str, Any], cap: int = 6) -> List[Dict[str, Any]]:
    """插件轮换通道（D-012/D-019）：已注册插件的确定性生态位轮换。

    D-003 硬边界裁定：插件名绝不发射 template=插件名 的单因子独立 spec。
    evolve 终审的豁免判定键 template=="rotation" 是跨品种横截面轮动模板
    专用（worker 分片、CPCV/逐笔复检豁免），把插件 spec 打 rotation 标记
    会被 worker 误路由到横截面回测——因此插件轮换一律包装为 factor_combo：
    插件作为主因子（携带轮换参数）+ 正交互补因子。"""
    if cap <= 0:
        return []
    try:
        import signal_sandbox
        reg = signal_sandbox.load_registry()
    except Exception as e:
        return _degrade("registry_load", e, "rotation_channel_off", [])
    names = [n for n in sorted(reg) if not ceo_controls.is_paused(n)]
    try:
        _burned_rot, _ = _burned_regions(state)
        if _burned_rot:
            _non_burned = [n for n in names if str(n).split("@")[0] not in _burned_rot]
            if _non_burned:
                names = _non_burned
    except Exception as e:  # noqa: BLE001
        _degrade("burned_regions_rotation", e, "rotation_keep_all")
    if not names:
        return []
    pool = _candidate_factor_pool()
    tfs = ["15m", "1h", "5m", "4h"]
    pairs = [(n, tf) for n in names for tf in tfs]
    gen = max(1, int(state.get("generation", 1)))
    off = (((gen * cap) % len(pairs)) // len(tfs)) * len(tfs)
    specs = []
    for k in range(min(cap, len(pairs))):
        name, tf = pairs[(off + k) % len(pairs)]
        bounds = (reg.get(name) or {}).get("params") or []
        p = {b["name"]: b.get("default", b["low"]) for b in bounds}
        if bounds:
            b = bounds[(gen // 3 + k) % len(bounds)]
            frac = (0.25, 0.5, 0.75)[gen % 3]
            v = float(b["low"]) + frac * (float(b["high"]) - float(b["low"]))
            p[b["name"]] = int(round(v)) if b.get("is_int") else round(v, 6)
        # D-003 组合包装：插件主因子 + 正交互补因子
        complements = [f for f in pool if f != name][:2]
        if not complements:
            continue
        raw_w = [0.5, 0.3, 0.2][:1 + len(complements)]
        tot = sum(raw_w) or 1.0
        factors_spec = [{"name": name, "weight": raw_w[0] / tot, "direction": 1, "params": dict(p)}]
        for j, cname in enumerate(complements):
            factors_spec.append({"name": cname, "weight": raw_w[j + 1] / tot,
                                 "direction": 1 if j % 2 == 0 else -1, "params": {}})
        gate = ("vol_expand", "trend_up", "trend_down", None)[k % 4]
        # D-091：族按 k 轮转，**不新增条目**（插件轮换有独立配额，加族=加配额=抬高及格线）。
        _fam = FAMILY_CYCLE[k % len(FAMILY_CYCLE)]
        # D-135 返工（终审怀疑 #1）：最小接入——按 k 给纯 ATR 出场变体，
        # 不写固定 sl/tp/trail（污染源，见 _atr_exit_variant 注释）。条数不变。
        # D-136（N3-Plus）：相位改按**目标周期自身的序号** (off+k)%len(tfs) 与 generation
        # 的奇偶 —— 旧式 k%2 在 len(pairs)%4==0 时把 ATR 恒钉在 tf 索引 1/3（1h/4h），
        # 与 gen/cap 无关。新式每轮仍 2/4 周期，但奇偶轮互换 ⇒ 跨两代覆盖全部四周期。
        _exit_params: Dict[str, Any] = {}
        if (tfs.index(tf) + gen) % 2 == 1:
            _exit_params.update(_atr_exit_variant())
        else:
            _exit_params["sl"] = _pick_exit(k)[0]
            _exit_params["tp"] = _pick_exit(k)[1]
            _exit_params["trail"] = _pick_trail(_pick_exit(k)[0], k, _pick_exit(k)[1])
        s = _normalize({"template": _fam, "symbol": "BTCUSDT", "tf": tf,
                        "params": {"factors": factors_spec, "method": "weighted_score",
                                   "score_threshold": 0.65, "state_gate": gate,
                                   **_exit_params},
                        "rationale": f"插件轮换@注册结构再探索(D-012)[{_fam}]: {name} 组合包装(D-003)"})
        if s and s not in specs:
            specs.append(s)
    return specs


def _register_new_signals(state: Dict[str, Any], proposals: List[Dict[str, Any]],
                          quota: int = 4, tag: Optional[str] = None) -> Tuple[List[Dict[str, Any]], List[str], List[str]]:
    """D-012 新信号提案通道：沙箱三道门注册。

    D-003 硬边界：新信号注册成功后不再发射 template=插件名 的 2 条独立
    单因子 spec，而是作为 factor_combo 主因子（携带 defaults/variant 两组
    参数）+ 正交互补因子包装出线；无互补因子时只注册不出线（诚实为零）。"""
    import signal_sandbox
    new_specs, registered, rejected = [], [], []
    pool = _candidate_factor_pool()
    for prop in proposals:
        if not isinstance(prop, dict):
            continue
        ns = prop.get("new_signal")
        if not isinstance(ns, dict):
            continue
        if len(registered) >= quota:
            rejected.append(f"{ns.get('name', '?')}: 配额已满(每轮{quota}个)")
            continue
        entry, key_or_why = signal_sandbox.register(
            str(ns.get("name", "")), str(ns.get("code", "")),
            ns.get("params") or [],
            meta={"market_state": ns.get("market_state", ""),
                  "invalidation": ns.get("invalidation", ""),
                  "rationale": ns.get("rationale", ""),
                  "formula": ns.get("formula", ""),
                  "factor_type": ns.get("factor_type", "continuous"),
                  "cycle": state.get("cycle", 1)})
        if entry is None:
            rejected.append(f"{ns.get('name', '?')}: {key_or_why}")
            continue
        registered.append(key_or_why)
        tf = ns.get("tf") if ns.get("tf") in CRYPTO_TFS else "15m"
        defaults = {p["name"]: p.get("default", p["low"]) for p in entry["params"]}
        variant = dict(defaults)
        if entry["params"]:
            p0 = entry["params"][0]
            variant[p0["name"]] = (float(p0["low"]) + float(p0["high"])) / 2
        complements = [f for f in pool if f != key_or_why][:2]
        if not complements:
            continue
        for prm in (defaults, variant):
            factors_spec = [{"name": key_or_why, "weight": 0.5, "direction": 1,
                             "params": dict(prm)}]
            for j, cname in enumerate(complements):
                factors_spec.append({"name": cname, "weight": 0.3 if j == 0 else 0.2,
                                     "direction": 1 if j % 2 == 0 else -1, "params": {}})
            # D-091：同插件轮换，族按序号轮转而非新增条目（quota 固定 4）。
            _fam = FAMILY_CYCLE[len(new_specs) % len(FAMILY_CYCLE)]
            # D-135 返工（终审怀疑 #1）：最小接入——按序号交替给纯 ATR 出场变体
            #（奇数号），不写固定 sl/tp/trail（污染源，见 _atr_exit_variant 注释）。
            _ns_i = len(new_specs)
            _exit_params: Dict[str, Any] = {}
            if _ns_i % 2 == 1:
                _exit_params.update(_atr_exit_variant())
            else:
                _exit_params["sl"] = _pick_exit(_ns_i)[0]
                _exit_params["tp"] = _pick_exit(_ns_i)[1]
                _exit_params["trail"] = _pick_trail(_pick_exit(_ns_i)[0], _ns_i,
                                                    _pick_exit(_ns_i)[1])
            spec = _normalize({"template": _fam, "symbol": "BTCUSDT", "tf": tf,
                               "params": {"factors": factors_spec, "method": "weighted_score",
                                          "score_threshold": 0.65, "state_gate": "vol_expand",
                                          **_exit_params},
                               "rationale": f"新注册因子结构[{_fam}]: {key_or_why}"})
            if spec and spec not in new_specs:
                new_specs.append(spec)
    if rejected:
        try:
            lessons = read_json(D_EVOLUTION / "lessons.json", [])
            for r in rejected[:2]:
                prefix = f"({tag})" if tag else ""
                lessons.append({"text": f"c{state.get('cycle', 1)} 新信号被拒{prefix}: {r[:180]}"})
            write_json_atomic(D_EVOLUTION / "lessons.json", lessons[-KEEP_LESSONS:])
        except Exception as e:
            _degrade("reject_lesson_write", e, "reason_lost")
    return new_specs, registered, rejected


# ─────────────────────────────────────────────────────────────────────────────
# D-062（2026-09-25 用户令「彻底把磨洋工问题解决了」）：烧透区域**物理排除**
#
# 事故链（真机证据 2026-09-25）：
#   · structure_reject 427 条，头三名 108/107/96，拒因**全部**是
#     「锁定集近邻区域已测过(防预算透支)」——守卫没坏，拒得对。
#   · 但 `state["locked_region_nb_visits"]` 实测**空表（0 条）**，而
#     `locked_tested_regions` 有 635 条 ⇒ evolve_gate 走迁移规则「按历史条目数
#     保守计」，近邻复验 ≥ region_max_visits(3) 即拦。
#   · 于是**生成端从来看不到"这片区域已烧透"**：prompt 里的失败台账是
#     structure_reject 摘要（软提示），而真正的烧透名单在 locked_tested_regions
#     里，**两者之间没有任何通道**。软提示挡不住 8 轮工具环的复利——108 次里
#     前 3 次被记为"已测"，后 105 次是纯浪费。
#
# 处置（第一性：不放松任何门禁，只让生成端与守卫共享同一份烧透账）：
#   ① `_burned_regions()` 从 locked_tested_regions 推导烧透区域 → 因子维度映射，
#      口径与 evolve_gate._region_is_dup **逐字对齐**（含 nb_visits 缺失时的迁移规则）。
#   ② `_normalize()` 加硬门：因子命中烧透名单 ⇒ **整条提案拒绝**（不静默剔除因子——
#      静默剔除会让搜索假设与被执行对象解耦，D-003 禁止）。
#   ③ `_candidate_factor_pool()` 机械生成池剔除烧透因子。
#   ④ `_factor_pool_digest()` LLM 可见因子清单**不列出**烧透因子（不给选项就不选）。
# 全部在生成端，守卫逻辑（evolve_gate）一字未动。
# ─────────────────────────────────────────────────────────────────────────────
_BURNED_CACHE: Dict[str, Any] = {
    "cycle": None, "sig": None, "disk_mtime_ns": None,
    "from_state": False, "factors": {}, "keys": set(),
}


def _burned_regions(state: Optional[Dict[str, Any]] = None) -> Tuple[Dict[str, str], set]:
    """烧透区域台账 → ({因子名: 首个烧透区域key}, 烧透区域key集合)。

    与 evolve_gate._region_is_dup 同口径：优先专用计数器 `locked_region_nb_visits`，
    缺失时按 `len(locked_tested_regions[nk])` 保守计（该表实测 2026-09-25 为空表）。
    解析覆盖 factor_combo / factor_rank / factor_consensus 及任意 factor_*[ / factor_*: 模板。
    进程内按 (cycle, len(regions), len(nb)) 与 state.json mtime_ns 缓存，绝不跨轮陈旧。
    """
    state_path = getattr(config, "D_STATE", None)
    state_file = (Path(state_path) / "state.json") if state_path is not None else None
    cur_mtime = None
    if state_file is not None:
        try:
            cur_mtime = state_file.stat().st_mtime_ns
        except OSError as e:
            # D-120：stat 不可得（测试沙箱无 state.json）按 None 处理，不阻断缓存路径。
            cur_mtime = None

    if state is not None:
        st = state
    else:
        if cur_mtime is not None and not _BURNED_CACHE.get("from_state") \
                and _BURNED_CACHE.get("disk_mtime_ns") == cur_mtime \
                and _BURNED_CACHE.get("factors") is not None \
                and _BURNED_CACHE.get("cycle") is not None:
            return _BURNED_CACHE["factors"], _BURNED_CACHE["keys"]
        if cur_mtime is None and _BURNED_CACHE.get("from_state") \
                and _BURNED_CACHE.get("factors") is not None \
                and _BURNED_CACHE.get("cycle") is not None:
            return _BURNED_CACHE["factors"], _BURNED_CACHE["keys"]
        try:
            st = read_json(state_file, {}) if state_file is not None else {}
            st = st or {}
        except Exception as e:  # noqa: BLE001
            st = _degrade("state_read", e, "no_burned_regions", {})

    cyc = st.get("cycle")
    nb = st.get("locked_region_nb_visits") or {}
    regions = st.get("locked_tested_regions") or {}
    sig = (cyc, len(regions), len(nb))
    if cyc is not None and _BURNED_CACHE.get("sig") == sig \
            and _BURNED_CACHE.get("factors") is not None \
            and (state is not None or _BURNED_CACHE.get("disk_mtime_ns") == cur_mtime):
        return _BURNED_CACHE["factors"], _BURNED_CACHE["keys"]

    try:
        max_visits = int(config.FUNNEL.get("region_max_visits", 3))
    except Exception as e:  # noqa: BLE001
        max_visits = _degrade("region_max_visits", e, "default_3", 3)
    burned_keys: set = set()
    for nk, hist in regions.items():
        v = nb.get(nk)
        v = int(v) if v is not None else len(hist or [])
        if v >= max_visits:
            burned_keys.add(nk)

    factors: Dict[str, str] = {}
    for nk in burned_keys:
        # 真源格式（params.niche_key_of / evolve_gate._structure_family）：
        #   `factor_combo[a_v1,b_v1|vol_expand]@BTCUSDT@5m`
        #   `factor_rank[a_v1,b_v1|vol_expand]@DOGEUSDT@15m`
        #   `factor_consensus[a_v1,b_v1|vol_expand]@BTCUSDT@15m`
        #   `factor_rank:a_v1+b_v1|gate=all` / `rsi_reversion@BTCUSDT@15m`
        base = nk.split("@", 1)[0]
        if base.startswith("factor_") and "[" in base:
            inner = base.split("[", 1)[1]
            body = inner.split("|", 1)[0].rstrip("]")
            for f in body.replace("+", ",").split(","):
                f = f.strip()
                if f and f != "?":
                    factors.setdefault(f, nk)
        elif base.startswith("factor_") and ":" in base:
            body = base.split(":", 1)[1].split("|", 1)[0]
            for f in body.replace("+", ",").split(","):
                f = f.strip()
                if f and f != "?":
                    factors.setdefault(f, nk)
        else:
            # 单模板 / 单因子：key 本身就是因子名（rsi_reversion / sma_cross），排除 combo[...]
            f = base.strip()
            if f and f != "?" and "[" not in f and ":" not in f:
                factors.setdefault(f, nk)

    _BURNED_CACHE["cycle"] = cyc
    _BURNED_CACHE["sig"] = sig
    _BURNED_CACHE["disk_mtime_ns"] = cur_mtime if state is None else None
    _BURNED_CACHE["from_state"] = state is not None
    _BURNED_CACHE["factors"] = factors
    _BURNED_CACHE["keys"] = burned_keys
    return factors, burned_keys


def _structure_reject_digest(state: Dict[str, Any], top: int = 8) -> str:
    """P6：把模板族被拒台账硬注入 strategy prompt（D-064 加时效与墓碑标注 + Epoch 去抖动）。

    按 epoch_cyc = (cyc // 10) * 10 判定近窗口/超窗口，剔除每轮跳动的 `×N`、`N轮前`
    和 `last_why`，仅按字母序渲染族群名集合，消除跨轮无意义前缀漂移。
    """
    st = state.get("structure_reject") or {}
    if not st:
        return ""
    cyc = int(state.get("cycle", 0) or 0)
    epoch_cyc = (cyc // 10) * 10 if cyc else 0
    hot: List[Tuple[int, str]] = []
    cold: List[Tuple[int, str]] = []
    for fam, v in st.items():
        if not isinstance(v, dict):
            continue
        n = int(v.get("count", 0) or 0)
        if n <= 0:
            continue
        last_cyc = int(v.get("last_cyc", 0) or 0)
        ago = (epoch_cyc - last_cyc) if (epoch_cyc and last_cyc) else None
        row = (n, str(fam)[:56])
        if v.get("archived") is True or (ago is not None and ago > 24):
            cold.append(row)
        else:
            hot.append(row)
    if not hot and not cold:
        return ""

    out = ["【被拒族群·已去抖动家族清单（按字母序）】"]
    if hot:
        hot_fams = sorted({fam for _n, fam in sorted(hot, key=lambda x: (-x[0], x[1]))[:top]})
        out.append("·近窗口仍在被拒（当前热区，必须换结构/组合，勿再微调同族参数）：")
        out.append("  " + ", ".join(hot_fams))
    if cold:
        cold_fams = sorted({fam for _n, fam in sorted(cold, key=lambda x: (-x[0], x[1]))[:top]})
        out.append("·历史封存/超窗口（仅台账留档，不参与门禁与告警；"
                   "**生成侧无机械熔断**，再次提出不会被自动拦截——"
                   "但已累计被拒且早于本窗口，重复劳动风险需你自行判断）：")
        out.append("  " + ", ".join(cold_fams))
    return "\n".join(out)


# ⚠️ **口径更正（D-092）**：本函数 docstring 与输出文案原先写「已停止继演化」，**那是错的**——
# 墓碑（`archived`）只影响告警/报告/提示词面，**生成侧从未被停止**。
# ⚠️ **D-096 更正**：「唯一的机械生成侧停止 = `population.py:701`」是**错引**（**死代码**）——
# 该行位于 `purge_unhealthy_entries`（`population.py:676`）体内，而该函数在 `agent/` 内**零调用点**（仅 `tests/` 2 处）。
# 活的机械生成侧停止是本文件 `_normalize()`（`:154`）：7 条候选路径全过它，体内 5 道**整条提案拒绝**门。
# 故文案只能说"未被拦截"，不能说"已停止"。
# 本块**刻意放在函数之后**：`:1558` 是台账 `C-2026-09-30-05` 的锚点行，
# 在其上方增删任何行都会使该锚点漂移（已实测踩中并回滚修正）。


def _tried_pass_digest(state: Dict[str, Any], top: int = 6) -> str:
    """D-061（2026-09-23 用户令「历史要包含已pass，只放摘要」）：worker 层的"已 pass"侧。

    来源 = template_breaker.active_templates()（在位/已验证模板，终审通过名单）。
    每行 ≤80 字、总量 ≤top 行封顶——摘要不扩账本，杜绝无限膨胀。
    与 _structure_reject_digest（拒侧）合流进 _combo_failure_block ⇒
    经 distilled_rules 喂 worker 四步（禁区外唯一入口），legacy prompt 同吃。
    """
    rows: List[str] = []
    try:
        tpls = template_breaker.active_templates() or []
        for t in tpls[:top]:
            rows.append(f"{str(t)[:70]}（已pass·在位）")
    except Exception as e:  # noqa: BLE001
        _degrade("active_templates", e, "survivor_block_empty")
    if not rows:
        return ""
    return "\n".join(rows)


def _audit_directives_digest() -> str:
    """P7：审计层（CEO）的硬指令回流 strategy。"""
    try:
        recs = read_json(D_EVOLUTION / "audit_directives.json", [])
        if not recs:
            return ""
        lines = []
        for r in recs[-5:]:
            cyc = r.get("cycle", "?")
            for x in (r.get("recommendations") or [])[:3]:
                lines.append(f"[c{cyc}] {str(x)[:200]}")
        return "\n".join(lines) if lines else "（暂无审计层指令）"
    except Exception as e:
        return _degrade("audit_directives", e, "empty", "")


def _prev_state_edge_digest(state: Dict[str, Any]) -> str:
    """P4：读取上一轮 analyze 沉淀的 state_edge 汇总。"""
    try:
        prev = read_json(D_EVOLUTION / f"c{max(1, state.get('cycle', 1) - 1):03d}-analysis.json", {})
        seb = prev.get("_state_edge_summary")
        if not seb:
            return ""
        lines = []
        for k, v in seb.items():
            if isinstance(v, dict) and v.get("trades"):
                lines.append(
                    f"{k}: n={v['trades']} 胜率{v.get('win_rate', 0):.0%} "
                    f"PF={v.get('profit_factor', 0):.2f} 平均单笔={v.get('avg_trade', 0):.4f}"
                )
            else:
                lines.append(f"{k}: n=0")
        return "\n".join(lines) if lines else "（暂无上轮 state_edge 汇总）"
    except Exception as e:
        return _degrade("prev_state_edge", e, "empty", "")


def _factor_metadata_digest(top: int = 15) -> str:
    """提取因子资产库与评价元数据摘要，硬注入生成 prompt。

    ★ 2026-09-12 修复（闭环断裂）：本函数原用
        `for p in list(D_KNOWLEDGE_ENTRIES.glob("*.json"))[-top:]`
    —— **未排序**，取的是**文件系统顺序**的末 15 条；并把每条都渲染成
        `- [因子] {name}({family}): 公式={formula} | 状态={mstate}`
    而 `struct-*`（组合结构失效）条目**不是因子**：它们没有 `factor_meta.formula`，
    内容是 `evidence={tag, tag_meaning, tf, factors, activations, pairs}`。
    后果有两层：
      (a) 410 条中被抽到的概率极低（未排序 ⇒ 无确定性保证）；
      (b) 即便抽到，也只会渲染成 `- [因子] struct-xxxx(组合结构失效): 公式= | 状态=`
          —— **有因果价值的知识被压成一行空话**。
    ⇒ 董事会明确要求"组合之后失败的原因要沉淀成知识"，而知识**写了却用不上**，
      沉淀→回灌→行为改变的闭环在此断裂。

    本版：① 因子条与结构失效条**分列专段**，各自按确定性顺序取；
          ② 结构失效条按其真实字段（tag / tag_meaning / 因子 / 激活数）渲染。
    """
    lines = []
    if D_KNOWLEDGE_ENTRIES.exists():
        # ① 因子类条目：显式排除 struct-*（它们由下面的专段处理），按 mtime 取最近
        cand = [p for p in D_KNOWLEDGE_ENTRIES.glob("*.json")
                if not p.name.startswith("struct-")]
        try:
            cand.sort(key=lambda q: q.stat().st_mtime, reverse=True)
        except Exception as e:  # noqa: BLE001
            _degrade("fact_sort", e, "sort_by_name")
            cand = sorted(cand)
        for p in cand[:top]:
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                name = data.get("name", "")
                family = data.get("family", "")
                fmeta = data.get("factor_meta", {})
                formula = fmeta.get("formula") or data.get("idea", "")
                mstate = str(data.get("market_state", ""))[:30]
                lines.append(f"- [因子] {name}({family}): 公式={formula[:60]} | 状态={mstate}")
            except Exception as e:
                _degrade("fact_row", e, "drop_row")

        # ② ★ 结构失效知识专段：这是"为什么 A+B 还行、+C 反而变差"的直接答案，
        #    必须进 prompt，否则系统只会重复犯同一个组合错误。
        try:
            sfiles = sorted(D_KNOWLEDGE_ENTRIES.glob("struct-*.json"),
                            key=lambda q: q.stat().st_mtime, reverse=True)[:8]
        except Exception as e:  # noqa: BLE001
            _degrade("struct_sort", e, "sort_by_name")
            sfiles = sorted(D_KNOWLEDGE_ENTRIES.glob("struct-*.json"))[:8]
        slines = []
        for p in sfiles:
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                ev = d.get("evidence") or {}
                fs = ev.get("factors") or []
                if not fs:
                    continue
                slines.append("- [结构失效] %s @%s：%s（%s）" % (
                    "+".join(str(x) for x in fs), ev.get("tf") or "?",
                    ev.get("tag") or "?", ev.get("tag_meaning") or ""))
            except Exception as e:
                _degrade("struct_fail_row", e, "drop_row")
        if slines:
            lines.append("")
            lines.append("【已知组合结构失效（这些因子组合同触发时相互抵消或无信息增益，不要再提）】")
            lines.extend(slines)
    eval_file = D_EVOLUTION / "factor_eval.json"
    if eval_file.exists():
        try:
            eval_data = json.loads(eval_file.read_text(encoding="utf-8"))
            # 2026-09-16 成活期修复①：旧分支只读 list schema，而生产文件是 dict
            # （含 active_factors/dropped_inactive/dropped_redundant），导致该分支
            # 永不命中、LLM 永远看不到 IC/IR/turnover/存活梯队 ⇒ 改读 dict schema。
            _elist = (eval_data.get("active_factors", []) if isinstance(eval_data, dict)
                      else (eval_data if isinstance(eval_data, list) else []))
            for ev in _elist[:10]:
                if not isinstance(ev, dict):
                    continue
                fname = ev.get("factor")
                ic = float(ev.get("ic") or 0.0)
                ir = float(ev.get("ir") or 0.0)
                to = float(ev.get("turnover") or 0.0)
                act = float(ev.get("active_rate") or 0.0)
                lines.append(
                    f"- [评价] {fname}: IC={ic:.4f}, IR={ir:.2f}, turnover={to:.3f}, active={act:.3f}")
        except Exception as e:
            _degrade("eval_digest", e, "whole_eval_block_lost")
    # ⚠️ 不能用 `lines[:top]`：因子条数已由上面的 `cand[:top]` 限死，
    # 而此处再切一次会把**追加在因子段之后的结构失效专段整段截掉**
    # （2026-09-12 实测：因子段恰好占满 top=15 行，结构段永远落在 15 行之外）。
    # 这是"插入的代码被既有截断静默丢弃"的典型 —— 必须显式验证最终产物，而非只验证代码在位。
    return "\n".join(lines) if lines else "（暂无因子评价元数据，冷启动推进）"


_STRATEGY_EPOCH_CACHE: Dict[Tuple[Any, ...], Dict[str, Any]] = {}

_COMBO_SELF_SELECT_REQ_STATIC = (
    "【组合自选纪律（必须执行）】\n"
    "1. 因子必须你自己从【可用底层因子库】中挑选，优先用第一梯队作主因子（T1~T5），"
    "配 1~2 个不同家族的正交互补因子（能流/波动率/动量/反转至少跨 2 个家族）；\n"
    "2. 每个提案的 rationale 必须写清：主因子为什么选它（引用其 IC/IR/turnover）、"
    "配角提供什么正交增益、以及本次具体避开了哪条失败案例（台账族名或 struct 因子组合）；\n"
    "3. 命中【已知组合结构失效】或失败台账同族的组合一律视为废案，不要提交。"
)

_R1_STEER_NOTE_STATIC = (
    "【R1 生成侧聚焦指令】\n"
    "- 周期优先级：优先生成 `tf=\"15m\"`（次选 5m / 1h / 4h）；\n"
    "- 结构族优先级：优先使用 `template=\"factor_consensus\"`（带 `consensus_q` 参数 0.35~0.80），"
    "兼顾 `factor_combo` / `factor_rank`；\n"
    "- 严禁提名已烧透区域的因子（见可用因子库移除清单）。"
)


def _strategy_epoch_snapshot(state: Dict[str, Any], cyc: int) -> Dict[str, Any]:
    """按 epoch = cycle // 10 冻结半静态治理快照，供 strategy.run 与 worker_pipeline 共用。"""
    epoch = int(cyc or 1) // 10
    _dk = _resolve_knowledge_dir()
    _rb_path = _dk / "research_briefs.json"
    try:
        _rb_mtime = _rb_path.stat().st_mtime_ns if _rb_path.exists() else None
    except OSError:
        _rb_mtime = None
    key = (epoch, str(D_EVOLUTION), str(getattr(config, "D_STATE", "")),
           str(D_KNOWLEDGE_ENTRIES), str(_dk), _rb_mtime)
    snap = _STRATEGY_EPOCH_CACHE.get(key)
    if snap is not None:
        return snap
    if len(_STRATEGY_EPOCH_CACHE) >= 8:
        _STRATEGY_EPOCH_CACHE.pop(next(iter(_STRATEGY_EPOCH_CACHE)))

    reject_digest = _structure_reject_digest(state)
    pass_digest = _tried_pass_digest(state)
    audit_digest = _audit_directives_digest()
    research_briefs = _research_briefs_digest(top=3)
    try:
        ceo_paused = _sorted_paused_digest(ceo_controls.paused_digest())
    except Exception as e:  # noqa: BLE001
        ceo_paused = _degrade("strategy_epoch_ceo_paused", e, "empty", "")
    try:
        ceo_notes = ceo_controls.notes_digest()
    except Exception as e:  # noqa: BLE001
        ceo_notes = _degrade("strategy_epoch_ceo_notes", e, "empty", "")

    factor_meta_summary = _factor_metadata_digest(top=12)
    factor_meta_summary_note = (
        "\n【已评价因子（优先复用）】:\n" + factor_meta_summary + "\n"
    ) if factor_meta_summary else ""

    council_rules = ""
    try:
        import council_distill
        council_rules = council_distill.format_rules_for_strategy_prompt()
    except Exception as e:
        _degrade("council_distill", e, "governance_rules_absent_from_prompt")

    try:
        tenure_digest = _tenure_digest_for_prompt()
    except Exception as e:  # noqa: BLE001
        tenure_digest = _degrade("strategy_epoch_tenure", e, "empty", "")

    combo_parts: List[str] = []
    if tenure_digest:
        combo_parts.append(tenure_digest)
    if reject_digest:
        combo_parts.append("【⛔ 组合失败台账（同族禁止再提，必须换因子/换结构）】\n" + reject_digest)
    if pass_digest:
        combo_parts.append("【✅ 已 pass 台账（以下已终审通过在位：勿重复同构，只做正交增量）】\n" + pass_digest)
    if audit_digest:
        combo_parts.append("【📋 审计层组合指令】\n" + audit_digest)
    combo_parts.append(_COMBO_SELF_SELECT_REQ_STATIC)
    combo_ctx = "\n\n".join(combo_parts)

    ceo_parts: List[str] = []
    if ceo_paused:
        p_lines = [l[:120] for l in ceo_paused.splitlines() if l.strip()][:8]
        if p_lines:
            ceo_parts.append("【🚫 CEO 暂停名单（禁止出现在提案中）】\n" + "\n".join(p_lines))
    if ceo_notes:
        n_lines = [l[:120] for l in ceo_notes.splitlines() if l.strip()][:5]
        if n_lines:
            ceo_parts.append("【📝 CEO 备注（方向性要求）】\n" + "\n".join(n_lines))
    ceo_block = "\n\n".join(ceo_parts)

    distilled_rules = ""
    if council_rules:
        distilled_rules = council_rules
    if combo_ctx:
        distilled_rules = (distilled_rules + "\n\n" + combo_ctx) if distilled_rules else combo_ctx
    if ceo_block:
        distilled_rules = (distilled_rules + "\n\n" + ceo_block) if distilled_rules else ceo_block
    if research_briefs:
        distilled_rules = (distilled_rules + "\n\n" + research_briefs) if distilled_rules else research_briefs
    distilled_rules = (distilled_rules + "\n\n" + _R1_STEER_NOTE_STATIC) if distilled_rules else _R1_STEER_NOTE_STATIC

    cvd_warn = ""
    if _cvd_non_discriminative():
        cvd_warn = (
            "⚠️【CVD因子已失效】近期15轮诊断ΔCVD≈0，CVD入场值对胜负无判别力，"
            "严禁将 cvd_absorption_reversal_v1 / cvd_squeeze_ignition_v1 / squeeze_cvd_breakout_v1 "
            "作为主因子（weight>0.3），可作辅助成分但权重≤0.2。\n\n"
        )

    snap = {
        "epoch": epoch,
        "council_rules": council_rules,
        "tenure_digest": tenure_digest,
        "reject_digest": reject_digest,
        "pass_digest": pass_digest,
        "audit_digest": audit_digest,
        "research_briefs": research_briefs,
        "ceo_paused": ceo_paused,
        "ceo_notes": ceo_notes,
        "factor_meta_summary_note": factor_meta_summary_note,
        "cvd_warn": cvd_warn,
        "distilled_rules": distilled_rules,
    }
    _STRATEGY_EPOCH_CACHE[key] = snap
    return snap


def _zero_guard_fallback_specs(cycle: int, syms: List[str]) -> List[Dict[str, Any]]:
    """[STRAT-ZERO-GUARD]：过滤/动作清空候选时合成最多 3 条跨家族非烧透兜底策略。"""
    try:
        import signal_sandbox
        _q = set(signal_sandbox.quarantined_names() or ())
        _reg = signal_sandbox.load_registry() or {}
    except Exception:  # noqa: BLE001
        _q, _reg = set(), {}
    try:
        _burned, _ = _burned_regions()
    except Exception:  # noqa: BLE001
        _burned = {}

    pool_cands, _ = _candidate_pool_scored(cycle=cycle)
    seen = set()
    healthy: List[str] = []
    for raw_name in list(pool_cands) + sorted(_reg) + list(_FALLBACK_FACTOR_POOL):
        fn = str(raw_name).split("@")[0].strip()
        if not fn or fn in seen:
            continue
        if ceo_controls.is_paused(fn) or template_breaker.is_banned(fn):
            continue
        if fn in _q or fn in (_burned or ()):
            continue
        try:
            if not factor_combo.factor_exists(fn):
                continue
        except Exception:  # noqa: BLE001
            continue
        seen.add(fn)
        healthy.append(fn)
    if len(healthy) < 2:
        return []

    by_cls: Dict[str, List[str]] = {}
    for fn in healthy:
        cls = "其它"
        for pref, label in _FACTOR_CLASS_HINTS:
            if fn.startswith(pref):
                cls = label
                break
        by_cls.setdefault(cls, []).append(fn)
    cls_names = sorted(by_cls)
    pairs: List[Tuple[str, str]] = []
    used_sets = set()
    epoch = int(cycle or 1) // 10
    if len(cls_names) >= 2:
        for i in range(len(cls_names)):
            for j in range(i + 1, len(cls_names)):
                ca = by_cls[cls_names[(i + epoch) % len(cls_names)]]
                cb = by_cls[cls_names[(j + epoch) % len(cls_names)]]
                fa, fb = ca[0], cb[0]
                fs = frozenset((fa, fb))
                if fa != fb and fs not in used_sets:
                    used_sets.add(fs)
                    pairs.append((fa, fb))
                if len(pairs) >= 3:
                    break
            if len(pairs) >= 3:
                break
    for i in range(len(healthy)):
        if len(pairs) >= 3:
            break
        for j in range(i + 1, len(healthy)):
            fa, fb = healthy[i], healthy[j]
            fs = frozenset((fa, fb))
            if fs not in used_sets:
                used_sets.add(fs)
                pairs.append((fa, fb))
            if len(pairs) >= 3:
                break

    tpl = next((t for t in ("factor_combo", "factor_consensus", "factor_rank")
                if not ceo_controls.is_paused(t)), "factor_combo")
    tfs = [t for t in ("15m", "1h", "5m") if t in CRYPTO_TFS] or list(CRYPTO_TFS)
    base_specs: List[Dict[str, Any]] = []
    for idx, (fa, fb) in enumerate(pairs[:3]):
        prop = {
            "template": tpl,
            "symbol": "BTCUSDT",
            "tf": tfs[idx % len(tfs)],
            "params": {
                "factors": [
                    {"name": fa, "weight": 0.55, "direction": 1, "params": {}},
                    {"name": fb, "weight": 0.45, "direction": 1, "params": {}},
                ],
                "method": "weighted_score",
                "score_threshold": 0.65,
                "state_gate": ("vol_expand", "trend_up", None)[idx % 3],
                **_atr_exit_variant(),
            },
            "rationale": f"[STRAT-ZERO-GUARD] cycle={cycle} 跨家族非烧透兜底: {fa}+{fb}",
        }
        norm_s = _normalize(prop)
        if norm_s and norm_s not in base_specs:
            base_specs.append(norm_s)
    if not base_specs:
        return []
    expanded = _expand_by_universe(base_specs, cycle, syms=syms)
    out: List[Dict[str, Any]] = []
    seen_keys = set()
    for s in expanded:
        k = spec_key(s)
        if k not in seen_keys:
            seen_keys.add(k)
            out.append(s)
    return out


# P2-4/P2-5（D-145 接续）：registry 的 proposed 假设 → 定向 spec。
# 按 topic/mechanism 关键词映射到现有内置/结构因子；生成时 mark_testing 回填 factors，
# 使 evolve 末尾 sync_cycle 能按因子名把终审结果匹配回假设（validated / falsified）。
_HYPOTHESIS_FACTOR_MAP: Tuple[Tuple[Tuple[str, ...], Tuple[str, ...]], ...] = (
    (("funding", "资金费"), ("funding_crowding", "funding_momentum")),
    (("open interest", "open_interest", " oi ", "oi_", "持仓量"), ("oi_price_divergence", "funding_crowding")),
    (("basis", "基差", "premium", "contango"), ("basis_mean_reversion", "funding_crowding")),
    (("pair", "spread", "cointegrat", "配对", "价差", "stat arb"), ("pair_spread_zscore", "btc_lead_lag")),
    (("lead", "lag", "领先", "spillover"), ("btc_lead_lag", "pair_spread_zscore")),
    (("session", "open drift", "开盘", "intraday", "time-of-day"), ("session_open_drift", "funding_crowding")),
)
MAX_DIRECTED_SPECS_PER_CYCLE = 2
# D-153：续测阈值，与 hypothesis_registry.record_trial_outcome(falsify_after=3) 默认一致
DIRECTED_FALSIFY_AFTER = 3


# D-154：定向 spec 权重与 tf 可配置（主因子权重在前，按因子数截取）
DIRECTED_WEIGHTS: Tuple[float, ...] = (0.6, 0.4, 0.3, 0.2)
DIRECTED_TFS: Tuple[str, ...] = ("1h", "15m", "4h")
DIRECTED_MAX_FACTORS = 3


def _factor_exists(name: str) -> bool:
    """D-154：因子在结构内置集 / SIGNALS / signals_custom 注册表中真实存在（复用 factor_combo 按名查表）。"""
    n = str(name or "").strip()
    if not n:
        return False
    if n in _STRUCTURAL_BUILTIN_FACTORS:
        return True
    try:
        import factor_combo as _fc
        return _fc._load_factor_function(n) is not None
    except Exception as e:  # noqa: BLE001
        log.warning("directed_hypothesis: 因子存在性校验失败 %s: %s", n, e)
        return False


def _own_hypothesis_factors(hyp: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for f in hyp.get("factors") or []:
        s = str(f or "").strip().split("@", 1)[0]
        if s and s not in out and _factor_exists(s):
            out.append(s)
    return out[:DIRECTED_MAX_FACTORS]


def _map_hypothesis_factors(hyp: Dict[str, Any]) -> List[str]:
    text = " " + " ".join(
        str(hyp.get(k) or "") for k in ("topic", "mechanism", "title", "summary")
    ).lower() + " "
    for kws, facs in _HYPOTHESIS_FACTOR_MAP:
        if any(kw in text for kw in kws):
            return [f for f in facs if f in _STRUCTURAL_BUILTIN_FACTORS]
    return []


def _resolve_hypothesis_factors(hyp: Dict[str, Any]) -> Tuple[List[str], str]:
    """D-154：优先假设自身 factors（校验存在）；为空/无效才退回关键词映射。返回 (factors, source)。"""
    own = _own_hypothesis_factors(hyp)
    if len(own) >= 2:
        return own, "own"
    if own and len(own) == 1:
        mapped = [f for f in _map_hypothesis_factors(hyp) if f != own[0]]
        if mapped:
            return [own[0], mapped[0]], "own+map"
    return _map_hypothesis_factors(hyp), "keyword"


def _directed_hypothesis_specs(cycle: int = 0, limit: int = MAX_DIRECTED_SPECS_PER_CYCLE,
                               registry_path: Any = None) -> List[Dict[str, Any]]:
    """从 registry proposed 假设生成 ≤limit 条定向 factor_combo spec 并 mark_testing。

    不做标的展开（每假设 1 条），避免抬高 DSR 的 N。失败显式降级为空列表。
    """
    lim = max(0, min(int(limit or 0), MAX_DIRECTED_SPECS_PER_CYCLE))
    if lim <= 0:
        return []
    try:
        import hypothesis_registry as _hr
        proposed = _hr.next_proposed(limit=10, path=registry_path)
    except Exception as e:  # noqa: BLE001
        return _degrade("directed_hypothesis", e, "no_directed_specs", [])
    tfs = [t for t in DIRECTED_TFS if t in CRYPTO_TFS] or list(CRYPTO_TFS)
    out: List[Dict[str, Any]] = []
    # D-153：续测——testing 且 failures<阈值者优先（按 updated_cycle 从旧到新轮换），其后 proposed。
    # D-151 _busy 只拦"另一条假设"占用同一因子集合，不拦假设自身续测。
    try:
        _testing = [e for e in _hr.load_registry(path=registry_path)
                    if e.get("status") == "testing"]
    except Exception as e:  # noqa: BLE001
        log.warning("directed_hypothesis: testing load failed: %s", e)
        _testing = []
    _busy: Dict[frozenset, str] = {}
    for e in _testing:
        _fs0 = _hr.factor_set_of(e)
        if _fs0 and _fs0 not in _busy:
            _busy[_fs0] = str(e.get("id") or "")
    _thr = DIRECTED_FALSIFY_AFTER
    retest = [e for e in _testing if int(e.get("failures") or 0) < _thr]
    retest.sort(key=lambda e: (int(e.get("updated_cycle") or 0), str(e.get("id") or "")))
    cands = [(e, True) for e in retest] + [(e, False) for e in proposed]
    unmapped: List[str] = []
    for hyp, is_retest in cands:
        if len(out) >= lim:
            break
        hid = str(hyp.get("id") or "")
        if is_retest:
            facs = _own_hypothesis_factors(hyp)
            src = "own"
        else:
            facs, src = _resolve_hypothesis_factors(hyp)
            if len(facs) < 2 and not (len(facs) == 1 and hyp.get("gate")):
                # D-154c：确定性兜底——按机制关键词从主池挑（新入池/冷门优先）
                try:
                    # 冷却/去重须读同一 registry_path（None=线上默认路径，行为不变）
                    _pick = _hr.pick_factors_for(hyp, reg=_hr.load_registry(path=registry_path),
                                                 exists_fn=_factor_exists)
                except Exception as e:  # noqa: BLE001
                    log.warning("directed_hypothesis: pick_factors_for failed for %s: %s", hid, e)
                    _pick = []
                if _pick:
                    facs, src = _pick[:DIRECTED_MAX_FACTORS], "fallback"
        _gate = hyp.get("gate") or ("trend_up" if len(facs) == 1 else None)
        if len(facs) < 1 or (len(facs) == 1 and not _gate):
            if not is_retest:
                unmapped.append(hid)
                try:  # D-154：映射不到有效组合 → data_gap（不可测），不硬塞 funding 对
                    _hr.mark_data_gap(hid, "no_valid_factor_combo", cycle=cycle, path=registry_path)
                except Exception as e:  # noqa: BLE001
                    log.warning("directed_hypothesis: mark_data_gap failed for %s: %s", hid, e)
            continue
        _fs = frozenset(f.lower() for f in facs)
        _owner = _busy.get(_fs)
        if _owner is not None and _owner != hid:
            continue
        # D-154：tf 优先取假设 target_tfs 中可用者，否则轮换 DIRECTED_TFS
        _ttf = [t for t in (hyp.get("target_tfs") or []) if t in tfs]
        tf_sel = _ttf[len(out) % len(_ttf)] if _ttf else tfs[len(out) % len(tfs)]
        if not is_retest:
            # D-154：同因子集合(+tf)已证伪 → 继承证伪，不消耗回测
            try:
                _dup = _hr.combo_falsified_status(facs, tf_sel, path=registry_path, exclude_id=hid)
            except Exception as e:  # noqa: BLE001
                log.warning("directed_hypothesis: combo dedupe failed for %s: %s", hid, e)
                _dup = {}
            if _dup.get("blocked"):
                try:
                    _hr.mark_inherited_falsified(hid, _dup.get("duplicate_of", ""), _dup.get("reason", ""),
                                                 cycle=cycle, path=registry_path)
                except Exception as e:  # noqa: BLE001
                    log.warning("directed_hypothesis: inherit falsified failed for %s: %s", hid, e)
                log.info("directed_hypothesis: %s 合并为 %s (%s)，跳过回测", hid, _dup.get("duplicate_of"), _dup.get("reason"))
                continue
        if _owner is None:
            _busy[_fs] = hid
        _w = list(DIRECTED_WEIGHTS[:len(facs)]) or [1.0]
        _ws = sum(_w) or 1.0
        prop = {
            "template": "factor_combo",
            "symbol": "BTCUSDT",
            "tf": tf_sel,
            "params": {
                "factors": [
                    {"name": f, "weight": round(w / _ws, 4), "direction": 1, "params": {}}
                    for f, w in zip(facs, _w)
                ],
                "method": "weighted_score",
                "score_threshold": 0.65,
                "state_gate": _gate if len(facs) == 1 else (hyp.get("gate") or None),
                **_atr_exit_variant(),
            },
            "rationale": f"[HYP-DIRECTED] {hyp.get('id')}: {str(hyp.get('topic') or '')[:80]}",
            "microstructural_hypothesis": str(hyp.get("mechanism") or hyp.get("topic") or "")[:200],
        }
        try:
            norm_s = _normalize(prop)
        except Exception as e:  # noqa: BLE001
            log.warning("directed_hypothesis: normalize failed for %s: %s", hyp.get("id"), e)
            norm_s = None
        if not norm_s:
            continue
        try:
            _hr.mark_testing(hyp.get("id"), cycle=cycle, path=registry_path, factors=list(facs), tf=tf_sel)
        except Exception as e:  # noqa: BLE001
            log.warning("directed_hypothesis: mark_testing failed for %s: %s", hyp.get("id"), e)
            continue
        out.append(norm_s)
        # D-151：登记待结算；未进入终审者在 evolve→sync_cycle 计前置淘汰失败（按 id）
        try:
            _hr.register_directed_spec(hyp.get("id"), cycle=cycle, path=registry_path,
                                       spec_key=spec_key(norm_s))
        except Exception as e:  # noqa: BLE001
            log.warning("directed_hypothesis: register_directed_spec failed for %s: %s", hyp.get("id"), e)
    if unmapped:
        # D-153：瓶颈类 topic 无可映射结构因子；不硬套、不新增状态，保持 proposed
        log.info("directed_hypothesis: cycle=%s %d 条 proposed 无可映射因子，保持 proposed 跳过: %s",
                 cycle, len(unmapped), ",".join(unmapped[:10]))
    if out:
        log.info("directed_hypothesis: cycle=%s 生成 %d 条定向 spec", cycle, len(out))
    return out


def _apply_hypothesis_budget(specs: List[Dict[str, Any]], cycle: int = 0) -> List[Dict[str, Any]]:
    """P3 anti-DSR hypothesis budget: drop specs whose constituent factors are ALL falsified
    or whose hypothesis/rationale explicitly matches a falsified mechanism (fail-safe guard)."""
    if not specs:
        return list(specs or [])
    try:
        import hypothesis_registry as _hr
        info = _hr.falsified_factors_and_mechanisms() or {}
    except Exception as e:  # noqa: BLE001
        return _degrade("hypothesis_budget", e, "keep_all_specs", list(specs))

    falsified_factors = {
        str(f).split("@")[0].strip().lower()
        for f in (info.get("factors") or ())
        if str(f).strip()
    }
    falsified_mechs = {
        str(m).strip().lower()
        for m in (info.get("mechanisms") or ())
        if str(m).strip()
    }
    if not falsified_factors and not falsified_mechs:
        return list(specs)

    kept: List[Dict[str, Any]] = []
    dropped = 0
    for s in specs:
        if not isinstance(s, dict):
            continue
        p = s.get("params") or {}
        f_list = p.get("factors") or []
        f_names = [
            str(f.get("name") or "").split("@")[0].strip().lower()
            for f in f_list
            if isinstance(f, dict) and str(f.get("name") or "").strip()
        ]
        all_factors_falsified = bool(f_names) and bool(falsified_factors) and all(
            fn in falsified_factors for fn in f_names
        )
        hyp_text = " ".join([
            str(s.get("microstructural_hypothesis") or ""),
            str(s.get("rationale") or ""),
            str(s.get("mechanism") or ""),
        ]).strip().lower()
        mech_hit = bool(hyp_text) and any(
            len(m) >= 6 and m in hyp_text for m in falsified_mechs
        )
        if all_factors_falsified or mech_hit:
            dropped += 1
            continue
        kept.append(s)

    if not kept:
        log.warning(
            "hypothesis_budget: filtering would empty batch (%d specs, cycle=%s), keeping original specs (fail-safe)",
            len(specs), cycle,
        )
        return list(specs)
    if dropped > 0:
        log.info(
            "hypothesis_budget: dropped %d falsified specs (%d -> %d, cycle=%s)",
            dropped, len(specs), len(kept), cycle,
        )
    return kept


def run(state: Dict[str, Any], ctx: str) -> Dict[str, Any]:
    # D-063（2026-09-25 用户令「实现墓碑标记，停止失败族群继演化」）执行点。
    # 为什么挂在 strategy 而不是 evolve：evolve.py 属 20 禁区不可改；而 strategy
    # 在同一 cycle 内**先于** evolve 执行（节点序 strategy→…→evolve），此处把陈旧
    # 失败族群墓碑化（打 archived 标记，**不删数据**）写进 state，evolve 渲染
    # 「结构停滞⚠️」横幅时 filter_active_stagnation 读到 archived 即排除 ⇒
    # 僵尸回声（如 single:sma_cross×18，实际停在 2000+ 轮前）不再冒充当前病灶。
    # 纯观测面治理，不参与任何门禁判定；异常一律吞掉，绝不阻塞本节点。
    try:
        from notify import mark_stale_families_tombstoned, explain_stagnation_exclusions
        _marked = mark_stale_families_tombstoned(state, current_cycle=state.get("cycle", 0), stale_cycles=24)
        if _marked:
            log.info("D-063 墓碑化 %d 个陈旧失败族群（仅移出告警/门禁视野，保审计；生成侧未停止）", _marked)
            _samples = ""
            try:
                _exc = explain_stagnation_exclusions(state.get("structure_reject") or {},
                                                      current_cycle=state.get("cycle", 0), limit=5)
                if _exc:
                    _samples = json.dumps(_exc, ensure_ascii=False)[:400]
                    log.info("D-063 墓碑样本: %s", _samples)
            except Exception as e:  # noqa: BLE001
                _degrade("tombstone_sample_explain", e, "samples_missing")
    except Exception as e:  # noqa: BLE001
        _degrade("d063_tombstone", e, "tombstoning_off")

    try:
        _burned_regions(state)
    except Exception as e:  # noqa: BLE001
        _degrade("burned_regions_refresh", e, "keep_cached")

    cyc_now = int(state.get("cycle", 1) or 1)
    snap = _strategy_epoch_snapshot(state, cyc_now)
    factor_pool_digest, delta_burned = epoch_pool_and_delta(state, per_class=6)
    se_digest = _prev_state_edge_digest(state)
    distilled_rules = snap["distilled_rules"]

    epoch_sections: List[str] = [
        f"【Epoch {snap['epoch']} 半静态环境快照（10轮冻结基座）】",
    ]
    if snap["council_rules"]:
        epoch_sections.append(snap["council_rules"])
    if snap["tenure_digest"]:
        epoch_sections.append(snap["tenure_digest"])
    if snap["reject_digest"]:
        epoch_sections.append(
            f"【⛔ 结构拒绝台账（以下组合族近期被终审反复拒绝，禁止再提同族或仅调参数的变体，必须换因子/换结构）】\n{snap['reject_digest']}"
        )
    if snap["pass_digest"]:
        epoch_sections.append(
            f"【✅ 已 pass 台账（以下模板已终审通过在位：勿重复同构，只做正交增量）】\n{snap['pass_digest']}"
        )
    if snap["audit_digest"]:
        epoch_sections.append(
            f"【📋 审计层指令（每日审计 CEO 下达的方向，优先落实）】\n{snap['audit_digest']}"
        )
    if snap.get("research_briefs"):
        epoch_sections.append(snap["research_briefs"])
    if snap["ceo_paused"]:
        epoch_sections.append(
            f"【🚫 CEO 暂停名单（以下因子/模板已暂停，禁止出现在提案中）】\n{snap['ceo_paused']}"
        )
    if snap["ceo_notes"]:
        epoch_sections.append(f"【📝 CEO 备注】\n{snap['ceo_notes']}")
    if snap["cvd_warn"]:
        epoch_sections.append(snap["cvd_warn"].strip())
    epoch_sections.append(
        "【可用底层因子库（**只能**从以下真实注册因子中选择，写清单外的名字会被生成层硬门直接拒绝）】:\n"
        + factor_pool_digest.rstrip()
        + (snap["factor_meta_summary_note"] if snap["factor_meta_summary_note"] else "")
    )
    epoch_block = "\n\n".join(epoch_sections) + "\n\n"

    tail_sections: List[str] = []
    if delta_burned:
        tail_sections.append(
            f"⛔ 【本 Epoch 新增烧透禁用因子（物理移除，禁止提名）】: {', '.join(delta_burned)}"
        )
    if se_digest:
        tail_sections.append(f"【📉 上轮 state_edge 复盘备忘】\n{se_digest}")
    if ctx and str(ctx).strip():
        tail_sections.append(f"【近期节点运行摘要】\n{str(ctx).strip()}")
    tail_sections.append("请严格按上述【输出格式】生成 3~6 个 BTCUSDT 提案 JSON 数组。")
    tail_block = "\n\n".join(tail_sections)

    prompt = (
        "你是量化多因子组合策略架构师。你的唯一使命：为 **BTCUSDT 永续合约** 构建 **D-001 极致高盈亏比非对称日内敏捷波段策略 (factor_combo)**。\n\n"
        "【核心宪法原则（D-001 / D-026 / D-028）】:\n"
        "1. **单标的与周期**：唯一标的 **BTCUSDT**，周期开放 **5m / 15m / 1h / 4h**（**15m 优先**）敏捷波段周期；\n"
        "2. **非对称大赔率（必须执行，2026-09-12 实测校准）**：**以赔率带为准** —— 设计赔率 `tp/sl` 必须落在 **2.5:1 ~ 6:1**（D-001）。SL 取 1.5%~2.0%，TP = SL × 赔率，即 **约 5.5%~12%**。实测：沿用旧硬编码 tp=0.054 时，45 组几何里三元门 **0 组通过**；tp∈[0.084,0.132] 时 **9 组同时满足** TPY≥52 ∧ E≥+0.20R ∧ 赔率≥1.5（2026-09-12 历史校准基准曾按 TPY≥120/赔率≥2.0 测得最优 sl=0.018 / tp=0.096 / trail=0.080 → E=+0.254、赔率 3.90、TPY 131）。坚决严禁微小止盈！\n"
        "3. **移动止损防陷阱铁律 (D-028, 2026-09-12 根因修复)**：坚决严禁微小追踪止损！实测 trail=1.8%（恰等于 sl，旧规则的最小合法值）在 5 年样本触发 2763 次、占全部出场 72%，把平均盈利从 7.46% 砍到 2.60%，赔率被压到 1.58 —— 而终审赔率地板是 2.0，必杀。真正机理是 **trail 与 tp 的关系**：trail/tp 越低，止盈越被移动止损抢跑（实测命中比 (trail=0.018,tp=0.054) 为 12:1，而 trail=0.05 时为 0.3:1）。**trail 必须 >= max(0.030, sl, 0.55×tp)**，合意区间为 tp 的 0.6~1.5 倍（约 3.5%~8%）；trail == sl 等价于'回吐即离场'，移动止损与初始止损重合就失去了'让利润奔跑'的意义，属自废武功。\n"
        "4. **多因子共振相变**：单因子不可作为独立策略！必须由 2~3 个正交因子组合（状态门控 + Taker能流脉冲 + 动量突破）。\n\n"
        "- 适用状态门控 (state_gate): vol_expand (推荐), trend_up, trend_down, 无门控(默认); vol_squeeze已被验证为假突破重灾区,禁用\n"
        "- 阈值纪律：score_threshold 必须在 0.60~0.75 之间（防过度交易磨损，确保2~3个因子共振才开仓）\n\n"
        + _COMBO_SELF_SELECT_REQ_STATIC + "\n\n"
        + _R1_STEER_NOTE_STATIC + "\n\n"
        + "【输出格式（严格 JSON 数组，只输出 3~6 个 factor_consensus / factor_combo 提案，优先 factor_consensus@15m）】:\n"
        "[\n"
        "  {\n"
        "    \"template\": \"factor_consensus\",\n"
        "    \"symbol\": \"BTCUSDT\",\n"
        "    \"tf\": \"15m\",\n"
        "    \"params\": {\n"
        "      \"factors\": [\n"
        "        {\"name\": \"LiquidityAbsorptionReversion_v1\", \"weight\": 0.40, \"direction\": 1, \"params\": {}},\n"
        "        {\"name\": \"FlowConfirmMomentum_v1\", \"weight\": 0.35, \"direction\": 1, \"params\": {}},\n"
        "        {\"name\": \"alpha101_012_v1\", \"weight\": 0.25, \"direction\": 1, \"params\": {}}\n"
        "      ],\n"
        "      \"method\": \"weighted_score\",\n"
        "      \"score_threshold\": 0.65,\n"
        "      \"consensus_q\": 0.50,\n"
        "      \"state_gate\": \"vol_expand\",\n"
        "      \"sl\": 0.018,\n"
        "      \"tp\": 0.096,\n"
        "      \"trail\": 0.080\n"
        "    },\n"
        "    \"rationale\": \"D-001波动率挤压相变+主动Delta脉冲，3:1非对称高盈亏比日内波段\"\n"
        "  }\n"
        "]\n\n"
        + epoch_block
        + tail_block
    )


    specs: List[Dict[str, Any]] = []
    source = "llm"
    out: Optional[List[Dict[str, Any]]] = None

    # 4-Worker 敏捷量化流水线通道（Max 套餐全面赋能前置质检与专业分工）
    if getattr(config, "WORKER_PIPELINE_ENABLED", True):
        try:
            import worker_pipeline
            pipeline_props = worker_pipeline.run_worker_pipeline(state, distilled_rules=distilled_rules)
            if pipeline_props and isinstance(pipeline_props, list):
                out = pipeline_props
                source = "4_worker_pipeline"
        except Exception as e_wp:
            log.warning("Worker pipeline execution failed, falling back to legacy LLM: %s", e_wp)

    if out is None:
        try:
            raw = llm.chat([{"role": "user", "content": prompt}], max_tokens=4000)
            out = _parse_proposal_array(raw)
            if out is None:
                raise ValueError("proposal array parse failed")
        except Exception as e:
            source = "fallback"
            _degrade("llm_proposal", e, "source_marked_fallback", source)

    # LLM 常规提案规范化
    for prop in (out if isinstance(out, list) else []):
        s = _normalize(prop)
        if s and s not in specs:
            specs.append(s)
    # D-137（A1）：规范化存活数——与 `proposals`（通道原始提案数）对照即可把
    # 「LLM 没产出」与「产出全被 _normalize 拒了」分开（零轮归因的分母）。
    _norm_ok = len(specs)

    # ⓪ 董事会/用户临时指定专项任务
    user_task_file = getattr(config, "D_STRATEGIES", D_STRATEGIES) / "user_tasks.json"
    ns_user_props = []
    user_specs_to_add = []
    if user_task_file.exists():
        try:
            with open(user_task_file, encoding="utf-8") as f:
                user_specs = json.load(f)
            if isinstance(user_specs, list):
                for prop in user_specs:
                    if isinstance(prop, dict) and prop.get("new_signal"):
                        ns_user_props.append(prop)
                        continue
                    if isinstance(prop, dict) and prop.get("directive") == "pause_param_search":
                        days = float(prop.get("days", 7))
                        state["search_pause_until_ts"] = time.time() + days * 86400.0
                        continue
                    s = _normalize(prop)
                    if s and s not in user_specs_to_add:
                        user_specs_to_add.append(s)
            try:  # D134 T7 影子双写：影子期不删 user_tasks（02 §5.2 ③）
                import tickets_adapters as _ta
                _shadow = _ta.shadow_enabled()
                if _shadow:
                    for _p in (user_specs if isinstance(user_specs, list) else []):
                        _txt = _p.get("task") if isinstance(_p, dict) else str(_p)
                        if _txt:
                            _ta.shadow_user_task(_txt)
                if not (_shadow and _ta.mode() == "shadow"):
                    user_task_file.unlink(missing_ok=True)
            except Exception:  # noqa: BLE001 —— 影子失败不影响主流程
                user_task_file.unlink(missing_ok=True)
        except Exception as e:
            _degrade("user_task_channel", e, "operator_instruction_not_applied")

    param_paused = time.time() < float(state.get("search_pause_until_ts", 0) or 0)
    state["param_search_paused"] = bool(param_paused)

    # 1. 因子中台合成通道：生成优质多因子组合策略
    combos = []
    steered = []
    if not param_paused:
        combos = _synthesize_factor_combos(state, max_combos=8)
        # D-135 返工（终审怀疑 #1）：原 insert(0) 把固定百分比 combos 系统性插到
        # 头部，把 worker_pipeline 先行 append 的 ATR 提案挤向后排，再被
        # _apply_analysis_actions 的纯位置切片处决（c15048 实测：日志 atr_exits=2、
        # 落盘 20 条 0 条 ATR）。改为顺序追加：不系统性埋葬任何通道的顺序。
        # （用户指定任务 user_specs_to_add 的置顶是 operator 显式指令通道，
        # 不在本断路范围，保持不动。）
        for s in combos:
            if s not in specs:
                specs.append(s)
        steered = _steer_consensus_15m(
            state,
            max_specs=30,
            tfs=_STEER_MULTITF_SCHEDULE,
            templates=_STEER_TEMPLATE_SCHEDULE,
        )
        for s in steered:
            if s not in specs:
                specs.append(s)

    # 2. 新信号提案沙箱通道
    ns_specs, ns_reg, ns_rej = _register_new_signals(state, out if isinstance(out, list) else [])
    nsu_specs = []
    if ns_user_props:
        nsu_specs, nsu_reg, nsu_rej = _register_new_signals(state, ns_user_props, quota=3, tag="用户指定")
        ns_reg += nsu_reg
        ns_rej += nsu_rej
        for s in nsu_specs:
            if s not in specs:
                specs.insert(0, s)
    for s in ns_specs:
        if s not in specs:
            specs.append(s)

    # 插入用户指定任务置顶
    for s in reversed(user_specs_to_add):
        if s not in specs:
            specs.insert(0, s)
        else:
            specs.remove(s)
            specs.insert(0, s)

    # 3. 插件轮换通道
    rot_specs = _plugin_rotation_specs(state, cap=4)
    for s in rot_specs:
        if s not in specs:
            specs.append(s)

    # 4. 生态位变异
    mut = []
    if not param_paused:
        mut = _mutate_speciated_population(state, max_parents=4)
        for s in mut:
            if s not in specs:
                specs.append(s)

    # 5. 网格兜底
    if len(specs) < 6:
        for s in _fallback_specs(state):
            if s not in specs:
                specs.append(s)
        source = source + "+grid" if source == "llm" else "grid"

    # 5.5 标的维度接线（U5 前置，#37二）：在语义去重**之前**经宇宙唯一真源展开。
    #     FIXED（默认）= 逐字节恒等；PIT = 当前桶全标的。见 _expand_by_universe docstring。
    #     R4 §8-6（2026-10-30）：**一次解析 + 侧车落盘**。原先本函数与 _apply_spec_cap
    #     各调一次 select_for_cycle；两阶段跨进程且 agent.env 中途被改时两侧看到不同
    #     授权集（c13853 实测：门控丢弃 11/22 但 22 行全入台账）。见 _write_auth_sidecar。
    _cycle = int(state.get("cycle", 1))
    _syms = _resolve_symbols(_cycle)
    _write_auth_sidecar(_cycle, _syms)
    specs = _expand_by_universe(specs, _cycle, syms=_syms)

    # 语义去重
    _seen, _uniq = set(), []
    for s in specs:
        k = spec_key(s)
        if k not in _seen:
            _seen.add(k)
            _uniq.append(s)

    # ── 结构合规过滤（2026-09-12，见 ARCHITECTURE_REVIEW §18）──────────────────
    # 动机（生产实测）：活跃因子池**只约束机械采样器**；LLM 提案路径可提名任意因子。
    #   种群 10 个组合中 **9 个含池外因子**，且 **9/9 存在结构失效**
    #   （E4 完全冗余×6 / E3 恒反向×3 / E1 零激活×1）。
    # ⇒ 选择面被绕过 ⇒ 结构退化组合照常进入回测管道，最后只能由 D-045 的结构先验
    #   **事后折减**（credibility 0.35）——**在下游替上游的漏洞买单**。
    #
    # 本过滤把「结构合规」从"事后折减"**前移为入口拦截**，直接落实董事会
    # 「不能为了出线而组合」：结构性退化的组合不进回测，既省算力又让失败可见。
    #
    # ⚠️ 只拦**结构**、不拦**质量**：IC / TPY / E / 赔率等质量门禁一律不在此施加。
    #    探索自由在质量维度上完整保留（LLM 仍可自由提名任意新因子）。
    _before = len(_uniq)
    # D-137（A1 零轮归因）：各生成通道的产出数随结构过滤行一并落盘（复用同一写入点，
    # 不新增 I/O 调用点）。字段语义：proposals=上游通道原始提案数（未 normalize）、
    # normalized=通过 _normalize 的条数、expanded=标的展开后条数、deduped=语义去重后条数。
    _channel_stats = {
        "source": source,
        "proposals": len(out) if isinstance(out, list) else 0,
        "normalized": _norm_ok,
        "combos": len(combos),
        "steered": len(steered),
        "new_signals": len(ns_specs),
        "rotation": len(rot_specs),
        "mutate": len(mut),
        "user": len(user_specs_to_add),
        "expanded": len(specs),
        "deduped": _before,
    }
    _uniq = _filter_structurally_degenerate(_uniq, cycle=state.get("cycle", 1),
                                            channel_stats=_channel_stats)
    if _before != len(_uniq):
        log.info("结构合规过滤：%d → %d 个候选（剔除结构性退化组合，见 funnel 日志）",
                 _before, len(_uniq))
    _uniq = _apply_hypothesis_budget(_uniq, cycle=_cycle)
    specs = _apply_spec_cap(_uniq, cycle=_cycle, syms=_syms)
    # P2-4/P2-5：cap 之后追加 ≤2 条假设定向 spec（不被 cap 挤掉、不做标的展开，N 至多 +2）
    try:
        _seen_k = {spec_key(s) for s in specs}
        for _ds in _directed_hypothesis_specs(cycle=_cycle):
            if spec_key(_ds) not in _seen_k:
                _seen_k.add(spec_key(_ds))
                specs.append(_ds)
    except Exception as e:  # noqa: BLE001
        _degrade("directed_hypothesis_merge", e, "skip_directed_specs")
    # D-131：analyze 的机器动作在此生效（隔离 => 丢弃；权重 => ±0.1 后归一）
    specs, _aa_stats = _apply_analysis_actions(specs, _cycle)
    if not specs:
        specs = _zero_guard_fallback_specs(_cycle, _syms)
        log.warning("[STRAT-ZERO-GUARD] cycle=%d 过滤/动作后 specs=0，合成 %d 条确定性兜底 factor_combo 策略防回测空仓",
                    _cycle, len(specs))

    path = getattr(config, "D_STRATEGIES", D_STRATEGIES) / f"c{_cycle:03d}.json"
    write_json_atomic(path, specs)

    return {
        "node": "strategy",
        "next": "backtest",
        "digest": f"生成{len(specs)}个策略({source},变异{len(mut)},组合{len(combos)},温室0,新信号{len(ns_reg)}个/拒{len(ns_rej)},插件轮换{len(rot_specs)}"
                  + (f",analyze动作隔离{_aa_stats['quarantined']}项/丢弃{_aa_stats['dropped']}个/调权{_aa_stats['adjusted']}个"
                     if (_aa_stats.get("dropped") or _aa_stats.get("adjusted")) else "")
                  + f") → {path.name}: "
                  + "; ".join(f"{s['template']}@{s['symbol']}@{s['tf']}" for s in specs[:6]),
    }
