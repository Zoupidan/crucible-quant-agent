"""反问应答节点（challenge）：对当轮胜出候选做"入场/出场位置反问"并回测验证。

两阶段进化的阶段2（用户拍板方向）：
  - 拿到策略（阶段1产物）后，反问"有没有更好的入场/出场位置"；
  - 入场反问：同一信号加 entry_confirm（突破确认/回踩确认）变体；
  - 出场反问：同一结构下 tp/sl/trail 网格变体；
  - 全部回测，按"胜率×期望"择优，把更优变体写回候选文件（下一轮 strategy 直接继承），
    实现"反问→应答→验证→择优"闭环。纯信息+候选注入，不做任何筛选/门禁。
"""
import os
import sys
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

log = logging.getLogger("challenge")

from config import D_BACKTESTS, D_EVOLUTION, D_STRATEGIES, VALIDATE_RULE
from state import now_iso, read_json, write_json_atomic
import json
import factor_combo
import params
import population
import regime_eval
from worker import execute

# 反问变体生成预算（防爆炸，每轮最多这么多）
MAX_VARIANTS = 40
_MAX_HOLD_BY_TF = {"5m": 144, "15m": 96, "1h": 72, "4h": 36, "1d": 24}
_BARS_PER_DAY_BY_TF = {"1m": 1440.0, "5m": 288.0, "15m": 96.0, "30m": 48.0, "1h": 24.0, "4h": 6.0, "1d": 1.0}

# D-001/D-003/D-028 宪法双门禁：反问对象与变体落库的统一硬约束（R3：每周至少1笔=52/年）
TPY_GATE = float(VALIDATE_RULE.get("min_trades_per_year", 52))

# 【DEF-2 修复 2026-09-12】E_GATE 改由 config.VALIDATE_RULE["min_expectancy_r"] 单一真源派生。
#   旧硬编码 0.15 与终审门禁 4（0.20R）长期分裂：[0.15, 0.20) 区间的候选在反问端被当作
#   "合格可反问/可落库"，白烧反问回测预算，却在终审必杀（目标函数与门禁互相打脸）。
#   方向选择：抬软门对齐硬门（0.15 → 0.20），绝不下调终审门禁（D-003 漏斗只收紧）。
# ⚠️ D-129：本常量保留为 **level 0 基线**（既有测试/文档/漏斗台账引用它）。
#   **比较处一律用 `_e_gate()`**（运行时生效值），否则放宽阶梯第 4 级推进后
#   `0.15 <= E < 0.20` 的候选仍会死在这一步，永远流不到终审门（HANDOFF §10 P0-2 Level 4）。
E_GATE = float(VALIDATE_RULE["min_expectancy_r"])


def _hyp_tag(r):
    """D-154：保留定向假设标签 `[HYP-DIRECTED] hyp_xxx: `，便于逐条追踪；无则空串。"""
    try:
        import hypothesis_registry as _hr
        hid = _hr.extract_directed_hyp_id(r)
    except Exception as e:  # noqa: BLE001
        log.warning("challenge: hyp_id 解析失败: %s", e)
        hid = ""
    return f"[HYP-DIRECTED] {hid}: " if hid else ""


def _log_directed_eliminated(cyc, candidates, improved, e_gate):
    """D-154：定向假设候选在 challenge 未产出改进 → 记丢弃（stage=challenge）带 hyp_id 与指标。"""
    try:
        import hypothesis_registry as _hr
        import trials_ledger as _tl
    except Exception as e:  # noqa: BLE001
        log.warning("challenge: 定向淘汰记账模块不可用: %s", e)
        return 0
    kept = {_vkey(b) for b in improved or []}
    n = 0
    for c in candidates or []:
        hid = _hr.extract_directed_hyp_id(c)
        if not hid or _vkey(c) in kept:
            continue
        why = (f"challenge:hyp_id={hid} sharpe={c.get('sharpe')} E={_expected_payoff(c)} "
               f"trades={c.get('trades')} e_gate={e_gate}")
        log.info("[HYP-DIRECTED-ELIM] cycle=%s %s", cyc, why)
        if _tl.record_discard(cyc, _tl.key_of(c), why, stage="challenge"):
            n += 1
    return n


def _e_gate():
    """E 门阈值的**运行时生效值**。

    唯一真源是 `relax_ladder.effective("min_expectancy_r")`，本函数只做委托
    （`regime_eval.effective_min_expectancy_r` 是那一份实现，`optimize._e_gate`
    也走同一条路 ⇒ 两个节点不各写一份）。level 0 ⇒ 逐值等于 `E_GATE`。
    """
    return regime_eval.effective_min_expectancy_r()

# 【T4 修复 2026-09-12 / v5.0 §2.3.1】D-001 非对称赔率显式前置门（反问端）= **车间准入级**。
#   读 workshop_payoff_floor(1.15)，不再与终审门禁 4b（1.50）同值：E 门在数学上无法识别
#   低赔率（WR=60%/Payoff=1.05 → E=+0.23 会放行），故显式赔率门仍必要；但两级漏斗（D-003）
#   要求准入宽于终审——否则"低赔率塌陷"与"尚未爬坡到位的 ATR 原型"被一并掐死在反问入口。
P_FLOOR = float(VALIDATE_RULE.get("workshop_payoff_floor", 1.15))

def _expected_payoff(r):
    """阶段2统一度量：单笔数学期望 E = W * Payoff - (1 - W)。

    阈值口径与终审门禁 4 **完全一致**（E_GATE 由 VALIDATE_RULE["min_expectancy_r"]
    单一真源派生，当前 +0.20R），坚决杜绝高胜率低赔率爆仓陷阱。
    注：E 门是**隐式**赔率约束，无法识别"高胜率+低赔率"组合，赔率须由 _passes_payoff_floor
    显式拦截（T4）。"""
    wr = float(r.get("win_rate", 0.0) or 0.0)
    payoff = float(r.get("payoff_ratio", 0.0) or 0.0)
    if payoff <= 0.0 and abs(float(r.get("avg_loss", 0.0) or 0.0)) > 1e-6:
        avg_w = float(r.get("avg_win", 0.0) or 0.0)
        avg_l = abs(float(r.get("avg_loss", 0.0) or 0.0))
        payoff = (avg_w / avg_l) if avg_l > 1e-6 else 0.0
    if payoff <= 0.0:
        pf = float(r.get("profit_factor", 0.0) or 0.0)
        if pf > 0.0 and 0.0 < wr < 1.0:
            payoff = pf * (1.0 - wr) / wr
    # 若回测输出已包含 net_expected_payoff 且无法算 payoff 时可兜底
    if payoff <= 0.0 and "net_expected_payoff" in r and r["net_expected_payoff"] is not None:
        return round(float(r["net_expected_payoff"]), 4)
    e = wr * payoff - (1.0 - wr)
    return round(e, 4)

def _passes_payoff_floor(r, min_trades=10):
    """【T4 修复 / v5.0】非对称赔率显式地板（反问端**车间准入**前置，1.15 宽于终审 1.50）。

    背景：E = WR×Payoff−(1−WR) 只是**隐式**赔率约束。实测反例
        WR=60%, Payoff=1.05 → E = 0.60×1.05 − 0.40 = +0.23R ≥ 0.20 → E门放行
    与 D-001"极致高盈亏比非对称"（2.5:1~6:1）直接冲突。同一个漏洞终审端已由
    门禁 4b 一票否决；反问端此处做**提前拦截**，避免为塌陷候选烧变体预算。
    v5.0 §2.3.1：本端降为车间准入级（1.15），终审 4b 仍持 1.50 —— 两级漏斗，非同一道门。

    派生口径与 evolve 门禁 4b 同源（阈值分级不同）：
      - 派生复用 population.realized_payoff（payoff_ratio → avg_win/avg_loss →
        profit_factor 换算），搜索端/终审端/反问端三处同源，杜绝各自 fallback 漂移。
      - 样本量守卫（fail-closed，非 fail-open）：⚠ 修正 2026-09-12（红队实证）初版
        trades<min → 放行 是**逃逸通道**（trades=9+Payoff=1.05 可绕过；
        None/'abc'/-5/0 亦全部放行）。本函数所有调用点均已先过
        trades_per_year>=120；实测 191 条真实 tpy>=120 候选**全部**携带
        trades>=10 → "tpy>=120 却 trades<10" 属自相矛盾的畔形记录，
        不可能来自合法回测 → 判 **False（拒绝）**，绝不放行畔形抢奖励。
      - realized_payoff 返回 None（三源赔率全缺）同判 False：tpy>=120 的合法
        候选必有赔率证据，全缺即畔形。与"字段缺失视为不适用"惯例的差别：
        此处缺失发生在**已经过频次门**的上下文中，矛盾性成立；
        无频次证据的候选根本到不了这里。
      - 【口径据实】本函数读**裸字段名**（full 窗口径）；evolve 门禁 4b 优先
        oos_* 口径（oos_trades>=10 方采信，否则退回 full trades>=30）。
        二者**共用同一派生函数但口径不同**（full vs OOS 优先）——本端仅做
        "**前置**粗筛"，终审 4b 的 OOS 判定具最终效力，两道互补非重复。
    """
    try:
        tr = int(r.get("trades", 0) or 0)
    except (TypeError, ValueError):
        return False  # 脏值（'abc'/None 等）→ 畔形记录，拒绝
    if tr < min_trades:
        return False  # 与已通过的 tpy>=120 自相矛盾 → 畔形，拒绝（fail-closed）
    pf = population.realized_payoff(r)
    if pf is None:
        return False  # 有频次证据却三源赔率全缺 → 畔形，拒绝
    return pf >= P_FLOOR


def _is_dual_gated(r, cycle=None, logger=None):
    """宪法三重门禁：多因子族 ∧ TPY>=120 ∧ E>=生效E门 ∧ 实绩赔率>=P_FLOOR。

    不满足者不配消耗反问回测预算（终审必杀的候选提前在源头拦截，
    杜绝为 TPY=15 的低频伪策略或 Payoff=1.05 的低赔率塌陷策略白跑 40 个变体）。

    D-091：族判定从 `== "factor_combo"` 放宽到族集合。**门限三项逐字未动** ——
    新族与旧族同尺；若新族被更松的条件放进反问回测，那才是真问题。

    【D10 2026-10-31 入口门禁接线】**E 判据**改为"有条件内标签且 `inner_n>=生效地板`
    时用 `inner_E`（条件内数学期望），否则 fail-open 回旧口径 `_expected_payoff(r)`"。
    实现**不在本文件另写一份** —— 统一走 `regime_eval.entry_e_gate`
    （与 `optimize.py` 的入口门禁**同一套实现**，DoD §3A「不得各写一份」）。

    三条硬约束：
      · **TPY / Payoff 判据一字未动**（仍是 `trades_per_year>=120` 与全样本实绩赔率
        ≥ `P_FLOOR`）；
      · **level 0 阈值**（`120 / 0.20 / 1.15`；v5.0 赔率门改车间级）；D-129 起 E 门与样本地板读
        `relax_ladder.effective()` 的**运行时生效值**（level 0 逐值等于原常量）——
        放宽阶梯推进后本门禁与终审门仍同源，不会把候选拦在半路；
      · **无侧车时行为与改前逐项相同**：侧车缺失/损坏/cycle 不符/classifier 不符/
        `inner_n` 不足 ⇒ fail-open 走旧口径 + warning；`cycle=None`（单测调用）
        ⇒ 完全不碰侧车、不打任何日志，判定与改前**逐项相同**。

    每候选打一行 `[REGIME-GATE-ENTRY]`（含 cycle 号 / inner_n / inner_E /
    判定=PASS|FAIL|LEGACY / 原因），由 `regime_eval.log_entry` 统一格式化。
    """
    if r.get("template") not in factor_combo.MULTIFACTOR_TEMPLATES:
        return False
    try:
        tpy = float(r.get("trades_per_year", 0.0) or 0.0)
    except (TypeError, ValueError):
        return False
    _e_pass, _info = regime_eval.entry_e_gate(r, cycle,
                                               legacy_e=_expected_payoff(r),
                                               node="challenge")
    _payoff_ok = _passes_payoff_floor(r)
    _gate_ok = bool(tpy >= TPY_GATE and _e_pass and _payoff_ok)
    if cycle is not None:
        regime_eval.log_entry(_info, gate_pass=_gate_ok, logger=logger or log)
    return _gate_ok

def _passes_tpy_gate(r):
    """变体落库频次门：TPY>=120（template/E 门由调用点分别执行）。"""
    try:
        return float(r.get("trades_per_year", 0.0) or 0.0) >= TPY_GATE
    except (TypeError, ValueError):
        return False

def _wxpf(r):
    """向后兼容别名：直接返回 Net Expected Payoff E。"""
    return _expected_payoff(r)

def _vkey(r):
    """反问配对键：(template, symbol, tf)。变体只允许与同标的同周期候选竞争，
    防止 combo 模板下 A 标的变体被当作 B 标的候选的'改进'注入。"""
    return (r["template"], r["symbol"], r.get("tf", "15m"))

def _grid_variants(base_spec, r):
    """对候选生成入场/出场位置变体（参数化反问）。"""
    tpl = r["template"]
    sym = r["symbol"]
    tf = r.get("tf", "15m")
    base = params.normalize(tpl, r["params"])
    variants = []

    # 1. 入场变体：加确认（突破确认 0.2%~1.0%，等待 2~8 根）
    for cp in (0.002, 0.005, 0.01):
        p = dict(base)
        p["confirm_pct"] = cp
        p["confirm_max_wait"] = 6
        variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p,
                         "rationale": f"入场确认{cp:.1%}@{sym}"})
    # 2. 出场变体：tp/sl/trail 网格（只在候选本身有 tp/sl 时才有意义）
    has_risk = any(k in base for k in ("tp", "sl", "trail"))
    if has_risk:
        base_tp = float(base.get("tp") or 0.0)
        base_sl = float(base.get("sl") or 0.0)
        for tp in (0.015, 0.02, 0.03, 0.05):
            for sl in (0.01, 0.015, 0.02):
                p = dict(base)
                # D-136（N1）：切固定坐标系必须连根清 ATR 三键——撮合层按
                # backtest_lib:1406-1408「ATR>0 即覆盖」会把本网格的 tp/sl 整段
                # 静默劫持（网格空转 + 混血 spec）。
                for _ak in ("sl_atr", "tp_atr", "trail_atr"):
                    p.pop(_ak, None)
                p["tp"] = tp
                p["sl"] = sl
                variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p,
                                 "rationale": f"出场网格 tp{tp:.1%}/sl{sl:.1%}@{sym}"})
        # trail 开关 (保证 trail >= 0.012 防微止损陷阱)
        for tr in (0.012, 0.02):
            p = dict(base)
            # D-136（N1）：同上，固定坐标系分支不得残留 ATR 三键。
            for _ak in ("sl_atr", "tp_atr", "trail_atr"):
                p.pop(_ak, None)
            p["trail"] = tr
            p["trail_act"] = 0.005
            variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p,
                             "rationale": f"trail{tr:.1%}@{sym}"})
    # 2b. 【v5.0 §2.2.3】ATR 自适应非对称出场原型族（**无条件**生成：ATR 出场不依赖候选
    #   是否已有百分比 tp/sl，故不放进 has_risk 分支）。与百分比网格并存择优；四原型 =
    #   标准非对称 / 追踪奔跑 / 紧止损凸性 / 宽幅波段。键已在 OPTIONAL_BOUNDS 白名单内。
    #   【D-135 返工（终审怀疑 #2）】切 ATR 原型 ⇒ **纯 ATR 化**：update 前清除原型
    #   ATR 轴未覆盖的全部出场键（固定 sl/tp/trail、未定义的 ATR 键、trail_act）。
    #   旧实现 p.update(_atr_exit) 直接叠在含固定键的 base 上 ⇒ 畸形混血
    #   {tp,sl,trail,trail_act,sl_atr,tp_atr}（VPS c15034/c15046 实证）：撮合层 sl/tp
    #   走 ATR、trail 回落固定 1.8%，且静态 trail_act 短路 backtest_lib 的动态 1R 缓冲。
    #   原型 dict 本身就是该变体出场键的唯一真源——不在 dict 里的键一律清除；
    #   atr_trail_runner 由此自动无 tp_atr（「上不封顶靠 ATR 追踪奔跑」语义）。
    #   各变体均独立从 base 出发（p = dict(base) 浅拷贝、值全为标量），此处 pop 只作用于
    #   本分支的 p，不串染上方百分比出场网格与 #3 确认+放宽TP 组合（它们各自 dict(base)）。
    for _name, _atr_exit in (
        ("atr_asym_standard", {"sl_atr": 1.5, "tp_atr": 4.5}),
        ("atr_trail_runner", {"sl_atr": 1.5, "trail_atr": 2.0}),
        ("atr_tight_convex", {"sl_atr": 1.0, "tp_atr": 3.5, "trail_atr": 1.2}),
        ("atr_wide_swing", {"sl_atr": 2.0, "tp_atr": 6.0}),
    ):
        p = dict(base)
        for _k in ("sl", "tp", "trail", "trail_act", "sl_atr", "tp_atr", "trail_atr"):
            if _k not in _atr_exit:
                p.pop(_k, None)
        p.update(_atr_exit)
        variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p,
                         "rationale": f"ATR原型{_name}@{sym}"})
    # 3. 组合：确认 + 更优出场（如果候选本身有 tp/sl）
    if has_risk and base_tp > 0:
        p = dict(base)
        # D-136（N1）：本条写出固定 tp/sl ⇒ 必须与 ATR 三键互斥（否则撮合层走 ATR，
        # 「放宽 TP」一次都不生效）。
        for _ak in ("sl_atr", "tp_atr", "trail_atr"):
            p.pop(_ak, None)
        p["confirm_pct"] = 0.005
        p["confirm_max_wait"] = 6
        p["tp"] = min(base_tp * 1.5, 0.08)
        p["sl"] = min(base_sl * 0.8, 0.02) if base_sl > 0 else 0.015
        variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p,
                         "rationale": f"确认+放宽TP@{sym}"})
    return variants[:MAX_VARIANTS]


def _separation_aware_variants(base_spec, r, sep):
    """基于成败特征分离度生成智能出场变体：ΔMFE→TP方向，ΔMAE→SL方向。

    核心逻辑（来自c1103-c1105实证）：
    - ΔMFE > 0.003：盈利单MFE显著高于亏损单→当前TP偏紧，利润空间未充分展开→放宽TP+启用追踪
    - ΔMAE < -0.002：亏损单MAE更深→止损触发后逆向波动更大→收紧SL或推迟SL激活
    - 胜率<45%：入场假阳性率高→尝试提高score_threshold收紧入场

    D-136（N1）：策略 A/B/C 按 ΔMFE/ΔMAE 生成的是**固定** tp/sl/trail（含 trail_act），
    属固定坐标系分支 ⇒ 必须与 ATR 键互斥（撮合层按 backtest_lib:1406-1408「ATR>0 即
    覆盖」会把这三条整段静默劫持，反问应答通道空转）。策略 D 只改 score_threshold，
    不涉出场坐标系，故不做任何清除。
    """
    if not sep or sep.get("n_total", 0) < 200:
        return []

    tpl = r["template"]
    sym = r["symbol"]
    tf = r.get("tf", "15m")
    base = params.normalize(tpl, r["params"])
    base_tp = float(base.get("tp", 0.04))
    base_sl = float(base.get("sl", 0.02))
    base_trail = float(base.get("trail", 0.015))
    base_th = float(base.get("score_threshold", 0.5))
    d_mfe = float(sep.get("delta_mfe", 0.0))
    d_mae = float(sep.get("delta_mae", 0.0))
    n_win = int(sep.get("n_win", 0))
    n_total = int(sep.get("n_total", 0))
    win_rate = n_win / max(1, n_total)

    variants = []

    # 策略A：ΔMFE>0.003 → 放宽止盈让利润奔跑 + 启用追踪止损锁利
    if d_mfe > 0.003:
        for tp_mult in (1.4, 1.7, 2.0):
            for trail in (0.015, 0.02, 0.025):
                p = dict(base)
                # D-136（N1）：固定坐标分支（策略 A）⇒ 清 ATR 三键，见函数 docstring。
                for _ak in ("sl_atr", "tp_atr", "trail_atr"):
                    p.pop(_ak, None)
                p["tp"] = max(0.01, min(0.15, round(base_tp * tp_mult, 4)))
                p["trail"] = trail
                p["trail_act"] = max(0.005, round(base_tp * tp_mult * 0.3, 4))
                variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p,
                                 "rationale": f"ΔMFE={d_mfe:+.4f}>0放宽TP×{tp_mult}"})

    # 策略B：ΔMAE<-0.002 → 收紧止损，减少逆向磨损
    if d_mae < -0.002:
        for sl_mult in (0.7, 0.8, 0.85):
            p = dict(base)
            # D-136（N1）：固定坐标分支（策略 B）⇒ 清 ATR 三键。
            for _ak in ("sl_atr", "tp_atr", "trail_atr"):
                p.pop(_ak, None)
            p["sl"] = max(0.005, min(0.08, round(base_sl * sl_mult, 4)))
            variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p,
                             "rationale": f"ΔMAE={d_mae:+.4f}<0收紧SL×{sl_mult}"})

    # 策略C：低胜率+高ΔMFE → 同时放宽TP+收紧SL（拉大盈亏比结构）
    if win_rate < 0.45 and d_mfe > 0.003 and n_total >= 500:
        p = dict(base)
        # D-136（N1）：固定坐标分支（策略 C）⇒ 清 ATR 三键。
        for _ak in ("sl_atr", "tp_atr", "trail_atr"):
            p.pop(_ak, None)
        p["tp"] = max(0.01, min(0.15, round(base_tp * 1.8, 4)))
        p["sl"] = max(0.005, min(0.08, round(base_sl * 0.75, 4)))
        p["trail"] = 0.02
        p["trail_act"] = 0.008
        variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p,
                         "rationale": f"低胜率{win_rate:.0%}+高ΔMFE={d_mfe:+.4f}拉大盈亏比"})

    # 现代波段出场变体（D-143）：屏蔽反向噪声脉冲 + 保本护盾 + 时间止损（继承底座SL/TP坐标系不混血）
    if d_mfe > 0.0 or win_rate < 0.45:
        p_be1 = dict(base)
        p_be1["ignore_signal_exit"] = 1
        p_be1["breakeven_r"] = 1.0
        variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p_be1,
                         "rationale": f"现代出场 ignore_sig+BE=1.0R@{sym}"})

        p_be2 = dict(base)
        p_be2["ignore_signal_exit"] = 1
        p_be2["breakeven_r"] = 1.5
        p_be2["max_hold_bars"] = _MAX_HOLD_BY_TF.get(tf, 72)
        variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p_be2,
                         "rationale": f"现代出场 ignore_sig+BE=1.5R+time@{sym}"})

    # 策略D：低胜率 → 收紧入场门槛（score_threshold上调）
    if win_rate < 0.45 and n_total >= 500:
        for d_th in (0.05, 0.10, 0.15):
            p = dict(base)
            p["score_threshold"] = max(0.1, min(1.5, round(base_th + d_th, 3)))
            variants.append({"template": tpl, "symbol": sym, "tf": tf, "params": p,
                             "rationale": f"胜率{win_rate:.0%}偏低收紧入场threshold+{d_th}"})

    return variants[:14]  # 限制变体预算


def _is_short_history(r):
    """判定候选是否来自短历史标的（<180 天或等效 <4000 根 1h bar）。"""
    if not isinstance(r, dict):
        return False
    hd = r.get("history_days")
    if hd is not None:
        try:
            return float(hd) < 180.0
        except (TypeError, ValueError):
            pass
    tf = str(r.get("tf") or "15m").strip()
    bpd = _BARS_PER_DAY_BY_TF.get(tf)
    if bpd is None:
        ppy = r.get("ppy")
        try:
            bpd = float(ppy) / 365.25 if ppy and float(ppy) > 0 else 24.0
        except (TypeError, ValueError):
            bpd = 24.0
    for bk in ("n_bars", "bar_count", "bars"):
        bv = r.get(bk)
        if bv is not None:
            try:
                bf = float(bv)
                if bf > 0:
                    days = bf / bpd
                    h1_eq = bf * (24.0 / bpd)
                    return days < 180.0 or h1_eq < 4000.0
            except (TypeError, ValueError):
                pass
    yrs = r.get("years")
    if yrs is not None:
        try:
            yf = float(yrs)
            if yf > 0:
                return yf * 365.25 < 180.0
        except (TypeError, ValueError):
            pass
    return False


def _select_challenge_candidates(ok, limit=6, max_short_history=2):
    """D-143 中段漏斗拓宽（3→6）与多标的多样性/短历史限流。

    - 按 population.fitness(r) 降序打分（原位写入 `_score`）；
    - 第一轮优先取不同 `(symbol, tf)` 对，第二轮每对最多补至 2 条，第三轮耗尽后兜底填满；
    - 存在全历史（>=180天）合格候选时，短历史标的至多占 `max_short_history` 个槽位。
    """
    if not ok or limit <= 0:
        return []
    for r in ok:
        r["_score"] = population.fitness(r)
    ranked = sorted(ok, key=lambda x: x["_score"], reverse=True)
    has_full = any(not _is_short_history(r) for r in ranked)

    selected = []
    picked_ids = set()
    pair_counts = {}
    short_count = 0

    for max_per_pair in (1, 2, limit):
        for r in ranked:
            if len(selected) >= limit:
                break
            rid = id(r)
            if rid in picked_ids:
                continue
            pk = (str(r.get("symbol") or ""), str(r.get("tf") or "15m"))
            if pair_counts.get(pk, 0) >= max_per_pair:
                continue
            is_short = _is_short_history(r)
            if has_full and is_short and short_count >= max_short_history:
                continue
            picked_ids.add(rid)
            pair_counts[pk] = pair_counts.get(pk, 0) + 1
            if is_short:
                short_count += 1
            selected.append(r)
        if len(selected) >= limit:
            break
    return selected


def run(state, ctx):
    cyc = state["cycle"]
    # 读取上一轮回测结果（反问对象：本轮的胜出候选）
    prev = read_json(D_BACKTESTS / f"c{cyc:03d}" / "done.json", {})
    results = prev.get("results", [])
    ok = [r for r in results if "error" not in r and "profit_factor" in r]
    if not ok:
        return {"node": "challenge", "next": "optimize",
                "digest": "无可反问候选,跳过", "challenged": 0}

    # D-001/D-003/D-028 三重门禁前置：只反问满足 (factor_combo, TPY>=120,
    # E>=E_GATE, 实绩赔率>=P_FLOOR) 的候选——终审必杀的候选不再生成/回测任何变体（算力零浪费）
    # 【D10】E 判据改由 `regime_eval.entry_e_gate` 统一提供（有条件内标签且
    #   inner_n >= 生效地板时用 inner_E，否则 fail-open 回旧口径）；TPY / Payoff 两项一字未动。
    #   D-129：E 门与地板都是 `relax_ladder.effective()` 的运行时生效值（level 0 逐值不变）。
    ok = [r for r in ok if _is_dual_gated(r, cyc)]
    if not ok:
        return {"node": "challenge", "next": "optimize",
                "digest": "无满足三重门禁(TPY>=%.0f,E>=%.2fR,Payoff>=%.2f,factor_combo)候选,跳过反问" % (TPY_GATE, _e_gate(), P_FLOOR),
                "challenged": 0}

    # 选反问对象：相对排名前列（适应度 + (symbol, tf) 多样性 + 短历史限流），上限 6 个
    candidates = _select_challenge_candidates(ok, limit=6, max_short_history=2)

    # 加载本轮分析数据（成败特征分离度）生成方向感知变体
    analysis = read_json(D_EVOLUTION / f"c{cyc:03d}-analysis.json", {})
    sep = analysis.get("feature_separation") or {}

    variants, seen = [], set()
    for c in candidates:
        for v in _grid_variants(c["template"], c):
            k = (v["template"], v["symbol"], v["tf"], params.jsonable_key(v["params"]))
            if k not in seen:
                seen.add(k)
                variants.append(v)
        # 基于ΔMFE/ΔMAE生成智能出场变体（补充固定网格的盲区）
        for v in _separation_aware_variants(c["template"], c, sep):
            k = (v["template"], v["symbol"], v["tf"], params.jsonable_key(v["params"]))
            if k not in seen:
                seen.add(k)
                variants.append(v)

    if not variants:
        return {"node": "challenge", "next": "optimize",
                "digest": "无有效反问变体,跳过", "challenged": 0}

    outdir = D_BACKTESTS / f"c{cyc:03d}-challenge"
    res = execute(variants, outdir)
    # D-132：变体批也必须打标并并入**本轮主侧车**——主批侧车不含变体，
    # 入口门对变体永远 label_missing ⇒ challenge 结构性零幸存者（实测窗口 150 次）。
    try:
        import backtest as _bt
        _items = _bt._regime_eval_v2(res, cyc, outdir)
        if _items:
            _merged = regime_eval.merge_sidecar_items(cyc, _items)
            log.info("[regime_eval] challenge 变体标签并入主侧车 %d 条 (cycle=%s)", _merged, cyc)
    except Exception as e:  # noqa: BLE001 —— 侧车合并失败不得阻断反思主链路
        log.warning("[regime_eval] challenge 变体标签合并失败 cycle=%s: %s: %s",
                    cyc, type(e).__name__, e)

    # 择优：Net Expected Payoff E（阶段2目标=单笔净数学期望 E >= E_GATE，杜绝微利高损陷阱）
    # 变体落库三重门控：多因子族 ∧ TPY>=120 ∧ E>=E_GATE ∧ 实绩赔率>=P_FLOOR
    # 低频/低赔率变体绝不注入 strategies/done.json/population.json。
    # 【T4】赔率门为显式前置：E 门无法识别 WR=60%/Payoff=1.05 式塌陷（E=+0.23 会放行）。
    best_v = {}
    _n_combo = _n_tpy = _n_e = _n_pf = 0   # 逐级计数（仅观测，不改变行为）
    # D-129：本轮的 E 门取**运行时生效值**（一次读定，整轮同尺；level 0 == E_GATE）
    _e_gate_now = _e_gate()
    for r in res:
        if "error" in r or "profit_factor" not in r:
            continue
        if r.get("template") not in factor_combo.MULTIFACTOR_TEMPLATES:
            continue
        _n_combo += 1
        if not _passes_tpy_gate(r):
            continue
        _n_tpy += 1
        score = _expected_payoff(r)
        if score < _e_gate_now:
            continue
        _n_e += 1
        if not _passes_payoff_floor(r):
            continue
        _n_pf += 1
        key = _vkey(r)
        if key not in best_v or score > best_v[key]["_score"]:
            best_v[key] = {**r, "_score": score}

    improved = []
    for c in candidates:
        b = best_v.get(_vkey(c))
        if b and b["_score"] > _expected_payoff(c) and b["_score"] >= _e_gate_now:
            improved.append(b)

    # ── 漏斗台账（2026-09-12 新增）：让「择优 0 / 注入 0」**可事后直接读出原因** ──
    # 动机（真实教训）：本轮我为回答"为什么 challenge 一个都不择优"做了三次**回溯探针
    # 全部失败**，且失败原因都在探针自身（字典序误取陈旧目录；把 _expected_payoff 的
    # **−1 哨兵**当成真实 E 去比较）。根因是：**逐级过滤的计数只进日志、不落可分析产物**，
    # 而变体回测目录只保留 10 轮。⇒ 改为让节点**自己持久化判据**：
    # 每轮追加一行（含每级剩余数、键匹配数、以及 improved 比较双方的真实 E）。
    # 只追加、失败绝不阻塞主流程。
    try:
        _rec = {
            "cycle": cyc, "stage": "challenge",
            "variants_total": len(res),
            "after_factor_combo": _n_combo,
            "after_tpy": _n_tpy,
            "after_e_gate": _n_e,
            "after_payoff_floor": _n_pf,
            "best_v_keys": len(best_v),
            "candidates": len(candidates),
            "key_matched": sum(1 for c in candidates if _vkey(c) in best_v),
            "improved": len(improved),
            "e_gate": _e_gate_now,
            "cmp": [{"key": list(_vkey(c)),
                     "e_orig": _expected_payoff(c),
                     "e_best": (best_v.get(_vkey(c)) or {}).get("_score")}
                    for c in candidates[:3]],
            "at": now_iso(),
        }
        with open(D_EVOLUTION / "funnel_ledger.jsonl", "a", encoding="utf-8") as _f:
            _f.write(json.dumps(_rec, ensure_ascii=False) + "\n")
    except Exception as _exc:  # noqa: BLE001 —— 台账写入失败不得阻塞反问流程
        # 铁律 10/39：静默退化与自建判据同罪。此处**保持不阻塞**（原设计意图不变），
        # 但必须显式标来源 + log.warning，否则本轮漏斗计数无声消失且事后不可查
        # （D-071 的教训：不可见的退化比不做的退化更贵）。
        log.warning(
            "challenge 漏斗台账写入失败，本轮判据计数不可用：cycle=%s err=%s: %s",
            cyc, type(_exc).__name__, _exc)

    _log_directed_eliminated(cyc, candidates, improved, _e_gate_now)

    # 把更优变体写回候选文件（下一轮 strategy 继承，进入种群竞争）
    if improved:
        path = D_STRATEGIES / f"c{cyc:03d}.json"
        specs = read_json(path, [])
        if not isinstance(specs, list):
            specs = []
        injected = 0
        for b in improved:
            spec = {"template": b["template"], "symbol": b["symbol"],
                    "tf": b.get("tf", "15m"), "params": b["params"],
                    "rationale": _hyp_tag(b) + f"反问应答@{b['symbol']}: 胜率{b.get('win_rate', 0):.0%} 盈亏比{b.get('profit_factor', 0)}"}
            if spec not in specs:
                specs.append(spec)
                injected += 1
        write_json_atomic(path, specs)

        # 消除数据孤岛：注入当轮回测结果 done.json
        done_path = D_BACKTESTS / f"c{cyc:03d}" / "done.json"
        done_data = read_json(done_path, {})
        if done_data is None or not isinstance(done_data, dict):
            done_data = {}
        res_list = done_data.setdefault("results", [])
        for b in improved:
            res_list.append(b)
        done_data["ok"] = len([r for r in res_list if "error" not in r])
        done_data["done"] = True
        write_json_atomic(done_path, done_data)

        # 消除数据孤岛：注入种群资产池 population.json
        pop = population.load()
        for b in improved:
            spec = {
                "template": b["template"],
                "symbol": b.get("symbol", "BTCUSDT"),
                "tf": b.get("tf", "15m"),
                "params": b["params"],
                "rationale": _hyp_tag(b) + f"反问应答@{b.get('symbol', 'BTCUSDT')}: 胜率{b.get('win_rate', 0):.0%} 盈亏比{b.get('profit_factor', 0)}",
            }
            ent = population.entry(spec, b, lineage=f"challenge_c{cyc:03d}", status="candidate", cycle=cyc)
            population.upsert(pop, ent)
        population.save(pop)

    return {
        "node": "challenge", "next": "optimize",
        "digest": (f"反问应答: 候选{len(candidates)}个→变体{len(variants)}个,"
                   f"择优{len(improved)}个(净期望收益E),注入{injected if improved else 0}个"),
        "challenged": len(variants), "improved": len(improved),
    }
