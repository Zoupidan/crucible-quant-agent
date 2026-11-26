"""优化节点：锁定达标候选 → 因子权重置信域二次修复 (|Δw| <= 0.1) + 参数孤岛稳定性检验 (±15% 扰动 Sharpe 衰减 <= 25%)。

因子中台特性：
- 消费 analyze.json 中的诊断建议与成败特征分离度。
- 因子权重微调严格限定在置信域内 (|Δw_i| <= 0.1, L1 归一化 sum w_i = 1.0)。
- 强制参数孤岛稳定性检验：检验 ±15% 参数扰动下 Sharpe 衰减是否 <= 25%，脆弱参数及时截断/回滚。
- 【D-084 2026-09-29】**标的随父候选透传**：变体在父候选自己的 symbol 上复测。
  本行原为「严格锁定 BTCUSDT 单标的」——那是 FIXED 模式时代的契约，生产自 2026-09-19
  翻 PIT（D-082 实测 systemd `UNIVERSE_MODE=PIT`，UNIVERSE_N=10）后已不成立：
  族键不含 symbol + 函数体写死 BTCUSDT ⇒ 每个非 BTC 候选的参数被搬到另一种币重跑，
  实测 c3222 E +0.278→−0.170、c3224 E +0.464→−0.260。故改为随父透传，
  并把 symbol 纳入族键。**单标的约束从未被放宽，只是被移到了它本该在的层级
  （config.UNIVERSE_MODE / universe.active_symbols），不再是评价脊柱里的硬编码。**
"""
import copy
import logging
import math
import os
import sys
from typing import Any, Dict, List, Optional, Set, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

log = logging.getLogger("optimize")

from config import CODE_VERSION, D_BACKTESTS, D_EVOLUTION, FUNNEL, VALIDATE_RULE
from state import now_iso, read_json, write_json_atomic
import json
import factors
import factor_combo
import params
import population
import regime_eval
from worker import execute


# 【DEF-2/T4 修复 2026-09-12】门禁阈值改由 config.VALIDATE_RULE 单一真源派生。
#   旧实现：_net_expected_payoff docstring 与两处落库判据硬编码 0.15，与终审门禁 4（0.20R）
#   长期分裂 → [0.15,0.20) 区间候选白烧优化预算却被终审必杀。
#   方向选择：抬软门对齐硬门（0.15 → 0.20），绝不下调终审门禁（D-003 漏斗只收紧）。
# ⚠️ D-129：本常量保留为 **level 0 基线**（既有测试/文档引用它）。
#   **比较处一律用 `_e_gate()`**（运行时生效值），否则放宽阶梯第 4 级推进后
#   `0.15 <= E < 0.20` 的候选仍会死在落库门/前置门，永远流不到终审门。
E_GATE = float(VALIDATE_RULE["min_expectancy_r"])


def _e_gate():
    """E 门阈值的**运行时生效值**（委托 `regime_eval.effective_min_expectancy_r`）。

    与 `challenge._e_gate` 走**同一条路**（唯一实现 = `relax_ladder.effective("min_expectancy_r")`），
    两个节点不各写一份；level 0 ⇒ 逐值等于 `E_GATE`。
    """
    return regime_eval.effective_min_expectancy_r()

# 【T4 修复 / v5.0 §2.3.1】D-001 非对称赔率显式前置门（优选端）= **车间准入级**：
#   读 workshop_payoff_floor(1.15)，不再复用终审 payoff_ratio_floor(1.50)。E 门是隐式赔率
#   约束，识别不了 WR=60%/Payoff=1.05（E=+0.23 会放行）式塌陷，故显式门仍必要；但两级漏斗
#   （D-003）要求准入宽于终审，否则 ATR 原型族在搜索入口即被掐死、毫无爬坡空间。
P_FLOOR = float(VALIDATE_RULE.get("workshop_payoff_floor", 1.15))


def _passes_payoff_floor(r, min_trades=10):
    """【T4 修复 / v5.0】非对称赔率显式地板（优选端**车间准入**前置，1.15 宽于终审 1.50）。

    派生复用 population.realized_payoff（payoff_ratio → avg_win/avg_loss → profit_factor
    换算），与搜索端/终审端/反问端同源，杜绝各自 fallback 漂移。
    ⚠ 样本量守卫（fail-closed，非 fail-open）：修正 2026-09-12（红队实证）初版
      trades<min → 放行 是**逃逸通道**（trades=9+Payoff=1.05 可绕过；None/'abc'/0 亦放行）。
      本函数全部调用点均已先过 trades_per_year>=120（前置(0) 与落库(3)），
      实测 191 条真实 tpy>=120 候选全部携带 trades>=10 → "tpy>=120 却 trades<10"
      属自相矛盾畔形记录 → 判 False 拒绝；realized_payoff=None 同拒绝。
    【口径据实】读**裸字段名**（full 窗口径）；evolve 门禁 4b 优先 oos_* 口径。
      共用同一派生函数但口径不同 → 本端前置粗筛，终审 4b 具最终效力。
    """
    try:
        tr = int(r.get("trades", 0) or 0)
    except (TypeError, ValueError):
        return False  # 脏值 → 畔形，拒绝
    if tr < min_trades:
        return False  # 与已通过的 tpy>=120 矛盾 → 畔形，拒绝（fail-closed）
    pf = population.realized_payoff(r)
    if pf is None:
        return False
    return pf >= P_FLOOR


def _trust_region_weights(orig_factors: List[Dict[str, Any]], target_idx: int, delta: float) -> List[Dict[str, Any]]:
    """严格将因子权重调整约束在置信域内 (|Δw_i| <= 0.1, w_i >= 0.05, L1 归一化 sum w_i = 1.0)。"""
    factors_list = copy.deepcopy(orig_factors)
    k = len(factors_list)
    if k == 0:
        return factors_list
    orig_w = [float(f.get("weight", 1.0 / k)) for f in factors_list]
    tot_orig = sum(orig_w) or 1.0
    orig_w = [w / tot_orig for w in orig_w]

    delta = max(-0.1, min(0.1, float(delta)))
    new_w = list(orig_w)
    new_w[target_idx] = max(0.05, min(orig_w[target_idx] + 0.1, orig_w[target_idx] + delta))

    diff = new_w[target_idx] - orig_w[target_idx]
    other_indices = [j for j in range(k) if j != target_idx]
    if other_indices:
        rem_tot = sum(orig_w[j] for j in other_indices)
        for j in other_indices:
            if rem_tot > 1e-6:
                new_w[j] = max(0.05, orig_w[j] - diff * (orig_w[j] / rem_tot))
            else:
                new_w[j] = max(0.05, orig_w[j] - diff / len(other_indices))

    tot = sum(new_w)
    if tot > 1e-6:
        new_w = [w / tot for w in new_w]

    # 严格二次截断：确保 |new_w[i] - orig_w[i]| <= 0.1001 且 new_w[i] >= 0.05
    for i in range(k):
        new_w[i] = max(0.05, min(orig_w[i] + 0.1, max(orig_w[i] - 0.1, new_w[i])))
    tot = sum(new_w)
    if tot > 1e-6:
        new_w = [round(w / tot, 4) for w in new_w]

    rounding_diff = round(1.0 - sum(new_w), 4)
    if abs(rounding_diff) > 1e-5:
        max_idx = max(range(k), key=lambda idx: new_w[idx])
        new_w[max_idx] = round(new_w[max_idx] + rounding_diff, 4)

    for i, f in enumerate(factors_list):
        f["weight"] = new_w[i]
    return factors_list


def _factor_combo_neighborhood(base_params: Dict[str, Any], max_variants: int = 80,
                                analysis_feedback: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """针对 factor_combo 模板生成因子权重置信域邻域 (+-0.1)、门限调优与出场微调，并附带 +-15% 稳定性探测变体。"""
    variants: List[Dict[str, Any]] = []
    
    # 1. 基准配置（必须保留对照）
    base = copy.deepcopy(base_params)
    variants.append(copy.deepcopy(base))

    factors_list = base.get("factors") or []
    if not factors_list:
        return [base]

    k = len(factors_list)

    # 2. 因子权重置信域邻域搜索：每维因子权重 +-0.1 并做严格 L1 归一化
    for idx in range(k):
        for delta in (-0.1, 0.1):
            p = copy.deepcopy(base)
            p["factors"] = _trust_region_weights(base["factors"], idx, delta)
            variants.append(p)

    # 3. 门限调优 (score_threshold +-0.1, +-0.2)
    cur_th = float(base.get("score_threshold", 0.5))
    for delta in (-0.2, -0.1, 0.1, 0.2):
        new_th = round(max(0.1, min(1.5, cur_th + delta)), 3)
        p = copy.deepcopy(base)
        p["score_threshold"] = new_th
        variants.append(p)

    # 4. 状态门控微调 (state_gate 择优)
    # vol_squeeze 已被实证排除(c1012: 7个vol_squeeze gate策略全部亏损, PF 0.22-0.89;
    # c1020: vol_squeeze环境占58%但PF仅2.009, 系统性拖累组合夏普)
    all_gates = [None, "vol_expand", "trend_up", "trend_down"]
    cur_gate = base.get("state_gate")
    for g in all_gates:
        if g != cur_gate:
            p = copy.deepcopy(base)
            p["state_gate"] = g
            variants.append(p)

    # 5. 出场参数调优 (sl +-0.005, tp +-0.01, trail +-0.005)
    #    D-136（N1）：ATR 底座进入本段若不清 ATR 键，撮合层按 backtest_lib:1406-1408
    #    100% 静默劫持固定微调（百分比网格空转 —— 产出的 sl/tp/trail 一次都不生效）；
    #    底座缺固定键时按回退基线 0.02/0.04/0.015 生成，**不对 0 做乘法**
    #    （不出 max(0.005, 0*mult) 这类残废变体）。base_* 三行取值刻意保持原样
    #    （dict.get 的缺省值就是回退基线），本段只在写出前清 ATR 三键。
    base_sl = float(base.get("sl", 0.02))
    base_tp = float(base.get("tp", 0.04))
    base_trail = float(base.get("trail", 0.015))

    for d_sl in (-0.005, 0.005):
        p = copy.deepcopy(base)
        for _ak in ("sl_atr", "tp_atr", "trail_atr"):
            p.pop(_ak, None)
        # 【边界漂移修复】sl 上限对齐 params.OPTIONAL_BOUNDS (0.005~0.15)。
        #   旧 clamp 0.10 使 base_sl>0.10 的候选的 +0.005 微调被压回 0.10
        #   （真实跳变可达 -0.05），邻域语义失效且无法探索 0.10~0.15。
        p["sl"] = max(0.005, min(0.15, round(base_sl + d_sl, 4)))
        variants.append(p)

    for d_tp in (-0.01, 0.01, 0.02):
        p = copy.deepcopy(base)
        for _ak in ("sl_atr", "tp_atr", "trail_atr"):
            p.pop(_ak, None)
        p["tp"] = max(0.01, min(0.20, round(base_tp + d_tp, 4)))
        variants.append(p)

    for d_tr in (-0.005, 0.005):
        p = copy.deepcopy(base)
        # D-136（N1）：切固定坐标系必须连根清 ATR 三键，否则撮合层仍走 ATR
        # ⇒ 本变体的 trail 调整一次都不生效（网格空转）。
        for _ak in ("sl_atr", "tp_atr", "trail_atr"):
            p.pop(_ak, None)
        # 【边界漂移修复】trail 上限对齐 params.OPTIONAL_BOUNDS (0.012~0.10)。
        #   旧 clamp 0.05 使 base_trail>0.05 的候选（如 trend_down 5m 组合实测 0.08）
        #   的 ±0.005 微调被压回 0.05（真实跳变 -0.03），邻域语义失效且无法探索 0.05~0.10。
        p["trail"] = max(0.012, min(0.10, round(base_trail + d_tr, 4)))
        variants.append(p)

    # 5b. 【v5.0 §2.2.3】ATR 自适应非对称出场原型族（与上方百分比微调**并存择优**）。
    #   百分比出场把止损/止盈钉死在固定幅度，波动率 regime 切换时几何失真；ATR 倍数
    #   让出场随当期波动自缩放。四原型 = 标准非对称 / 追踪奔跑 / 紧止损凸性 / 宽幅波段。
    #   键已在 params.OPTIONAL_BOUNDS 白名单内（§2.2.2），故能活过 normalize() 与去重键。
    #   【D-135 返工（终审怀疑 #2）】切 ATR 原型 ⇒ **纯 ATR 化**：update 前清除原型
    #   ATR 轴未覆盖的全部出场键（固定 sl/tp/trail、未定义的 ATR 键、trail_act）。
    #   旧实现 p.update(_atr_exit) 直接叠在含固定键的 base 上 ⇒ 畸形混血
    #   {tp,sl,trail,trail_act,sl_atr,tp_atr}（VPS c15034/c15046 实证）：撮合层 sl/tp
    #   走 ATR、trail 回落固定 1.8%，且静态 trail_act 短路 backtest_lib 的动态 1R 缓冲。
    #   原型 dict 本身就是该变体出场键的唯一真源——不在 dict 里的键一律清除；
    #   atr_trail_runner 由此自动无 tp_atr（「上不封顶靠 ATR 追踪奔跑」语义）。
    #   各变体均独立从 base 出发（copy.deepcopy），此处 pop 只作用于本分支的 p，不串染
    #   上方百分比微调网格与下方 ±15% 孤岛探测（它们各自 deepcopy(base)，base 原样）。
    for _name, _atr_exit in (
        ("atr_asym_standard", {"sl_atr": 1.5, "tp_atr": 4.5}),
        ("atr_trail_runner", {"sl_atr": 1.5, "trail_atr": 2.0}),
        ("atr_tight_convex", {"sl_atr": 1.0, "tp_atr": 3.5, "trail_atr": 1.2}),
        ("atr_wide_swing", {"sl_atr": 2.0, "tp_atr": 6.0}),
    ):
        p = copy.deepcopy(base)
        for _k in ("sl", "tp", "trail", "trail_act", "sl_atr", "tp_atr", "trail_atr"):
            if _k not in _atr_exit:
                p.pop(_k, None)
        p.update(_atr_exit)
        variants.append(p)

    # 6. 参数孤岛稳定性探测变体：对关键连续参数施加 +-15% 扰动
    #    D-136（N1）：底座启用 ATR 出场时，扰动对象必须是该底座**实际持有的** ATR 键
    #    （±15% + round 4），且不得写回固定 sl/tp —— 否则产出 ATR∧Fixed 混血，
    #    撮合层仍走 ATR ⇒ 探测空转（事故 3）。底座无 ATR 键时原固定口径逐字不变。
    _atr_on = any(float(base.get(_k) or 0.0) > 0 for _k in ("sl_atr", "tp_atr", "trail_atr"))
    for mult in (0.85, 1.15):
        p_probe = copy.deepcopy(base)
        if _atr_on:
            # D-136（N1）：探测的是 ATR 坐标 ⇒ 混血底座继承来的固定三键也必须清掉，
            # 否则本探针自己就会产出一条 ATR∧Fixed 并存 spec（自造混血）。
            for _fk in ("sl", "tp", "trail"):
                p_probe.pop(_fk, None)
            for _ak in ("sl_atr", "tp_atr", "trail_atr"):
                _av = p_probe.get(_ak)
                if _av:
                    p_probe[_ak] = round(float(_av) * mult, 4)
        else:
            p_probe["sl"] = max(0.005, round(base_sl * mult, 4))
            p_probe["tp"] = max(0.01, round(base_tp * mult, 4))
        p_probe["_island_probe_mult"] = mult
        variants.append(p_probe)

    # 7. 融合 analyze 节点反馈（若有）
    # 阈值校准说明（c1021-c1035 实测数据范围）：
    #   delta_mae 实测 -0.003 ~ -0.001（负值 = 亏损单 MAE 更大，止损过松导致逆向磨损深）
    #   delta_mfe 实测 +0.001 ~ +0.005（正值 = 盈利单 MFE 更大，止盈有空间放宽）
    #   win_rate 实测 0.30 ~ 0.40（偏低，需收紧入场门槛）
    if analysis_feedback:
        sep = analysis_feedback.get("feature_separation") or {}
        n_total = int(sep.get("n_total", 0) or 0)
        n_win = int(sep.get("n_win", 0) or 0)
        win_rate = n_win / max(1, n_total)

        # ΔMAE < 0 说明亏损单逆向磨损更深 → 收紧止损（阈值 -0.0005 对齐实际数据）
        # 按 |ΔMAE| 幅度自适应缩放：0.001→×0.9, 0.002→×0.85, 0.003→×0.8, ≥0.004→×0.75
        d_mae_val = sep.get("delta_mae", 0.0)
        if d_mae_val < -0.0005:
            sl_mult = max(0.75, 0.95 + d_mae_val * 50.0)
            p_tight = copy.deepcopy(base)
            p_tight["sl"] = max(0.005, round(base_sl * sl_mult, 4))
            variants.append(p_tight)
        # ΔMFE > 0.002 说明盈利单有利润空间 → 放宽止盈 + 追踪止损
        # 按 ΔMFE 幅度自适应缩放：0.002→×1.2, 0.003→×1.3, 0.004→×1.4, ≥0.005→×1.5
        d_mfe_val = sep.get("delta_mfe", 0.0)
        if d_mfe_val > 0.002:
            tp_mult = min(1.5, 1.0 + d_mfe_val * 100.0)
            trail_mult = max(0.85, 1.0 - d_mfe_val * 30.0)
            p_wide = copy.deepcopy(base)
            p_wide["tp"] = round(base_tp * tp_mult, 4)
            p_wide["trail"] = max(0.012, round(base_trail * trail_mult, 4))
            variants.append(p_wide)
        # 胜率 < 40% 时收紧入场门槛（score_threshold 上调）
        if win_rate < 0.40 and n_total >= 100:
            cur_th = float(base.get("score_threshold", 0.5))
            for d_th in (0.05, 0.10, 0.15):
                p = copy.deepcopy(base)
                p["score_threshold"] = max(0.1, min(1.5, round(cur_th + d_th, 3)))
                variants.append(p)

        # 8. 消费 entry_optimization 推荐的具体阈值/出场调整
        #    分析节点的 entry_optimization 字段包含具体的参数调优建议
        #    (如"降低score_threshold从0.75至0.70"、"threshold=0.65")，
        #    直接解析生成对齐变体，避免仅依赖通用 win_rate 启发式。
        import re
        entry_opts = analysis_feedback.get("entry_optimization") or []
        cur_th = float(base.get("score_threshold", 0.5))
        for opt_text in entry_opts:
            if not isinstance(opt_text, str):
                continue
            # Pattern: "threshold=X.XX" or "score_threshold=X.XX"
            for m in re.finditer(r'(?:score_)?threshold\s*=\s*(0\.\d+)', opt_text):
                try:
                    suggested = float(m.group(1))
                    if abs(suggested - cur_th) > 0.01:
                        p = copy.deepcopy(base)
                        p["score_threshold"] = max(0.1, min(1.5, round(suggested, 3)))
                        variants.append(p)
                except ValueError:
                    pass
            # Pattern: "从A.BB降至C.DD" / "从A.BB提升至C.DD" / "从0.75→0.70"
            for m in re.finditer(r'从\s*(0\.\d+)\s*(?:降至|→|到)\s*(0\.\d+)', opt_text):
                try:
                    suggested = float(m.group(2))
                    if abs(suggested - cur_th) > 0.01:
                        p = copy.deepcopy(base)
                        p["score_threshold"] = max(0.1, min(1.5, round(suggested, 3)))
                        variants.append(p)
                except ValueError:
                    pass

    # 去重
    seen: Set[str] = set()
    uniq: List[Dict[str, Any]] = []
    for v in variants:
        # 去除临时 probe 标签用于 key 计算
        probe_tag = v.pop("_island_probe_mult", None)
        key = params.jsonable_key(v)
        if key not in seen:
            seen.add(key)
            if probe_tag is not None:
                v["_island_probe_mult"] = probe_tag
            uniq.append(v)
            if len(uniq) >= max_variants:
                break

    return uniq


def _check_overfit_metrics(candidate: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    """极端指标过拟合检测：过滤胜率/PF异常高但样本量不足的虚假策略。

    真实市场中，胜率>90%或PF>10几乎不可能（除高频做市外）。
    若检测到极端值且交易笔数不足，返回 (False, details)。

    检测规则（基于c1064-c1136实证）：
    - 胜率>95%：无论样本量，真实交易不可能维持
    - 胜率>90%且交易<500笔：小样本高胜率过拟合
    - PF>30且交易<300笔：极端PF过拟合
    - PF>10且胜率>85%且交易<200笔：组合过拟合
    """
    wr = float(candidate.get("win_rate", 0.0) or 0.0)
    pf = float(candidate.get("profit_factor", 0.0) or 0.0)
    trades = int(candidate.get("trades", 0) or 0)

    reasons = []

    # 规则1：胜率>95%一律标记（真实交易不可能）
    if wr > 0.95:
        reasons.append(f"胜率{wr:.1%}>95%，真实市场不可能")

    # 规则2：高胜率+小样本
    if wr > 0.90 and trades < 500:
        reasons.append(f"胜率{wr:.1%}+仅{trades}笔，小样本高胜率过拟合")

    # 规则3：极端PF+小样本
    if pf > 30 and trades < 300:
        reasons.append(f"PF={pf:.1f}>30+仅{trades}笔，极端PF过拟合")

    # 规则4：组合过拟合（高PF+高胜率但样本不足）
    if pf > 10 and wr > 0.85 and trades < 200:
        reasons.append(f"PF={pf:.1f}>10+胜率{wr:.1%}+仅{trades}笔，组合过拟合")

    is_valid = len(reasons) == 0
    details = {
        "is_valid": is_valid,
        "win_rate": round(wr, 4),
        "profit_factor": round(pf, 2),
        "trades": trades,
        "reasons": reasons,
    }
    return is_valid, details


def _selection_sharpe_cap(results: List[Dict[str, Any]],
                          min_n: int = 8,
                          alpha: float = 0.01) -> Optional[float]:
    """**多重检验零假设**给出的样本内夏普可信上限（D-071）。

    为什么要上限：同一轮做 N 次回测再取最优，**"样本内夏普很高"本身
    可能就是噪声极值**——纯零假设下 N 次抽样的最大值期望随 N 增长。
    若不校正，任何"取最高"的准则都在系统性地挑选**噪声尖峰**。

    本函数**不引入任何拟合阈值**，用 DSR（Deflated Sharpe）式的解析上限：
    零假设下"夏普尺度为 sigma"时，N 次抽样最大值的 alpha 分位约为
    `sigma * sqrt(2*ln(N/alpha))`。
    **为什么用尺度(sigma)而不用尾部 quantile**：小样本估不出尾部 ——
    实测 N=5 时 0.2% 分位就是样本最小值，故任何 quantile 规则在零假设下
    超越率高达 0.52~0.98（目标 0.01）。SD 是**尺度**参数，N=5 即可估。
    本函数实测校准：零假设下超越率 0.000~0.009（目标 0.01）。

    ⚠️ **本上限只作观测，不作拦截**（调用点已注明理由）。生产实测该上限
    中位数 3.5~4.7（alpha=0.01），与实测的 IS→OOS 悬崖 2.3 不符 ⇒ 没有任何
    有原则的规则能复现那个悬崖，硬设阈值即为拟合。
    """
    vals = []
    for r in results:
        if not isinstance(r, dict) or "error" in r:
            continue
        v = r.get("is_sharpe", r.get("sharpe"))
        if isinstance(v, (int, float)):
            vals.append(float(v))
    n = len(vals)
    if n < min_n:
        return None
    mu = sum(vals) / n
    var = sum((v - mu) ** 2 for v in vals) / (n - 1)
    sd = var ** 0.5
    if sd <= 0:
        return None
    return round(sd * math.sqrt(2.0 * math.log(max(2.0, n) / alpha)), 4)


def _verify_island_stability(candidate: Dict[str, Any], all_results: List[Dict[str, Any]],
                             decay_threshold: float = 0.25,
                             max_neighbor_dist: float = 0.15,
                             min_neighbor_samples: int = 3) -> Tuple[bool, float, Dict[str, Any]]:
    """检验参数孤岛稳定性：检验**真邻点**下 Sharpe 衰减是否 <= 25%。

    若衰减 > 25%，说明该参数点位于脆弱针尖（刀刃过拟合），返回 (False, decay, details)。

    ════════ D-071（2026-09-28，生产实测修正）════════════════════════════════
    原实现只排除了"参数完全相同"的那一条，于是把**同批次里所有其它候选**
    都当成了本候选的"参数扰动"。实测后果：
      · "扰动夏普均值"实际等于**全批次均值**；而批次中位夏普为 -0.82
        ⇒ `decay = (base - batch_avg)/base` 恒在 1.0~1.5 ⇒ **恒判不稳定**。
      · 生产 243 条 controlled 记录中，242 条 `is_stable=false`。
    ⇒ 这不是稳健性检验，是"候选 vs 批次平均"的比较。

    修正：**只承认真正的参数邻点**——键集合一致（结构相同）且
    `params.numeric_distance ≤ max_neighbor_dist`。同批次里若没有这样的候选，
    **返回"无数据"**（按既有约定 `is_stable=True`，即不因缺数据而指控），
    并在 details 里写明 `reason`，绝不把"没测到"报成"测了不合格"。

    ════════ D-071b（同日，生产第一批数据又抓到我自己的疏漏）══════════════════
    首版把 `max_neighbor_dist` 取 **0.25**（比 docstring 声称的 ±15% 宽）。
    生产 c3028 实测：`n_pert=26 / n_same_family_in_batch=27` ⇒ **27 个同族候选里
    26 个被当成"真邻点"**，`decay=1.5582` —— **几乎就是原来那个 bug**，
    只是多了一层距离过滤。距离 0.25 对 `factor_combo`（十来个数值叶子）太松：
    两个独立搜索点很容易在"平均相对变化"上小于 0.25，却在关键参数上差很多。
    ⇒ 收紧为 **0.15**，与本函数 docstring 的"±15%"**严格对应**；
    并加 `min_neighbor_samples`：**邻点样本不足 3 个时判"无数据"** ——
    1~2 个样本撑不起一个衰减判据，不该用它给候选定罪。
    ═════════════════════════════════════════════════════════════════════════
    """
    base_sharpe = float(candidate.get("sharpe", 0.0) or 0.0)
    if base_sharpe <= 0:
        return True, 0.0, {"reason": "base_sharpe_non_positive"}

    # 寻找该候选家族邻域内的**真参数邻点**回测结果
    cand_tpl = candidate.get("template")
    cand_sym = candidate.get("symbol", "BTCUSDT")
    cand_tf = candidate.get("tf", "15m")
    cand_params = candidate.get("params") or {}

    pert_sharpes: List[float] = []
    n_same_family = 0
    for r in all_results:
        if r.get("template") != cand_tpl or r.get("symbol", "BTCUSDT") != cand_sym or r.get("tf", "15m") != cand_tf:
            continue
        n_same_family += 1
        p = r.get("params") or {}
        if p == cand_params:
            continue
        # D-071：必须是**真邻点**（结构相同 + 数值距离够近）才算扰动样本
        try:
            dist = params.numeric_distance(cand_params, p)
        except Exception:  # noqa: BLE001 — 距离算不出就当结构不同，不算邻点
            dist = None
        if dist is None or dist > max_neighbor_dist:
            continue
        sh = float(r.get("sharpe", 0.0) or 0.0)
        pert_sharpes.append(sh)

    if len(pert_sharpes) < min_neighbor_samples:
        # D-071b：真邻点样本不足 ⇒ 无从判衰减。**明确写清"没测到"**，
        # 不得让"没测到"被读成"测了且不合格"（原实现正是在这里把全批次均值
        # 当邻点均值，导致恒判不稳定；D-071 首版又把距离阈值放得太松，
        # 27 个同族候选里 26 个被当成邻点，几乎重犯同一个错）。
        return True, 0.0, {"reason": ("no_true_neighbor_samples" if not pert_sharpes
                                      else "too_few_true_neighbors"),
                            "n_true_neighbors": len(pert_sharpes),
                            "min_neighbor_samples": min_neighbor_samples,
                            "n_same_family_in_batch": n_same_family,
                            "max_neighbor_dist": max_neighbor_dist}

    # 计算邻域平均扰动夏普与最大衰减
    avg_pert_sharpe = sum(pert_sharpes) / len(pert_sharpes)
    decay = max(0.0, (base_sharpe - avg_pert_sharpe) / max(base_sharpe, 1e-6))
    is_stable = decay <= decay_threshold

    details = {
        "base_sharpe": round(base_sharpe, 4),
        "avg_pert_sharpe": round(avg_pert_sharpe, 4),
        "decay": round(decay, 4),
        "n_pert": len(pert_sharpes),
        "n_same_family_in_batch": n_same_family,
        "is_stable": is_stable,
    }
    return is_stable, decay, details


def _net_expected_payoff(r: Dict[str, Any]) -> float:
    """计算净期望收益 E = W * Payoff - (1 - W)。

    阈值口径与终审门禁 4 完全一致（E_GATE 由 VALIDATE_RULE["min_expectancy_r"]
    单一真源派生，当前 +0.20R）。注：E 门是**隐式**赔率约束，低赔率组合须由
    _passes_payoff_floor 显式拦截（T4）。"""
    wr = float(r.get("win_rate", 0.0) or 0.0)
    payoff = float(r.get("payoff_ratio", 0.0) or 0.0)
    if payoff <= 0.0 and abs(float(r.get("avg_loss", 0.0) or 0.0)) > 1e-6:
        payoff = float(r.get("avg_win", 0.0) or 0.0) / abs(float(r.get("avg_loss", 0.0) or 0.0))
    if payoff <= 0.0:
        pf = float(r.get("profit_factor", 0.0) or 0.0)
        if pf > 0.0 and 0.0 < wr < 1.0:
            payoff = pf * (1.0 - wr) / wr
    if payoff <= 0.0 and "net_expected_payoff" in r and r["net_expected_payoff"] is not None:
        return round(float(r["net_expected_payoff"]), 4)
    return round(wr * payoff - (1.0 - wr), 4)


def run(state: Dict[str, Any], ctx: str) -> Dict[str, Any]:
    cyc = state.get("cycle", 1)
    results = read_json(D_BACKTESTS / f"c{cyc:03d}" / "done.json", {}).get("results", [])
    ok = [r for r in results if "error" not in r and "profit_factor" in r]
    if not ok:
        return {"node": "optimize", "next": "control",
                "digest": "无有效回测结果,跳过邻域优化", "optimized": []}

    # 消费 analyze 节点输出的分析建议与成败特征分离度
    analysis_path = D_EVOLUTION / f"c{cyc:03d}-analysis.json"
    analysis_data = read_json(analysis_path, {})

    # 0. D-001/D-003/D-028 三重门禁前置：只优化满足 (多因子族, TPY>=120,
    #    E>=E_GATE, 实绩赔率>=P_FLOOR) 的候选——终审必杀的候选不再消耗置信域/邻域
    #    回测预算（算力零浪费）。非多因子族的 params.neighborhood 单因子
    #    分支同步根除（D-003）。
    #    D-091：门禁条件从"族名相等"放宽到"属于多因子族集合"。**门限本身不动**
    #    （TPY/E/赔率三项逐字保留）⇒ 新族走的是与旧族**同一把尺子**。
    #    ⚠️ 代价是诚实的：族种类变多 ⇒ 试验总数上升 ⇒ DSR 及格线随之自涨
    #      （`derive_dsr_inputs` 从全局试验台账取 n_trials）。这**不是**可以通过
    #      门禁设计绕掉的成本，只能靠新族真的找到更好的结构来挣回。
    # D-155a：定向假设候选在 optimize 各淘汰点只记账（stage=optimize），判据一字未动。
    import directed_elim as _tl
    for r in ok:
        if r.get("template") not in factor_combo.MULTIFACTOR_TEMPLATES:
            _tl.record_directed_elim(cyc, r, "optimize", "gate=non_multifactor", logger=log)
    ok = [r for r in ok if r.get("template") in factor_combo.MULTIFACTOR_TEMPLATES]
    for r in ok:
        r["net_expected_payoff"] = _net_expected_payoff(r)
        r["_fitness"] = population.fitness(r)
    # 【D10 2026-10-31 入口门禁接线】E 判据改为"有条件内标签且 `inner_n>=30` 时用
    #   `inner_E`（条件内数学期望），否则 fail-open 回旧口径 `_net_expected_payoff(r)`"。
    #   实现**不在本文件另写一份** —— 统一走 `regime_eval.entry_e_gate`
    #   （与 `challenge.py` 的入口门禁**同一套实现**，DoD §3A「不得各写一份」）。
    #   **TPY(>=120) / E(>=0.20R) 两项判据一字未动**；Payoff 门 v5.0 起读车间级 1.15（原 2.0）。
    #   逐候选求值 E（而不是靠 `and` 短路）是为保证**每个候选都有一行**
    #   `[REGIME-GATE-ENTRY]` 判定行；无侧车时判定结果与改前**逐项相同**。
    _tpy_gate = float(VALIDATE_RULE.get("min_trades_per_year", 52))
    _gated = []
    for r in ok:
        _tpy_ok = float(r.get("trades_per_year") or 0.0) >= _tpy_gate
        _e_pass, _info = regime_eval.entry_e_gate(
            r, cyc, legacy_e=float(r.get("net_expected_payoff") or 0.0), node="optimize")
        _payoff_ok = _passes_payoff_floor(r)
        _gate_ok = bool(_tpy_ok and _e_pass and _payoff_ok)
        regime_eval.log_entry(_info, gate_pass=_gate_ok, logger=log)
        if _gate_ok:
            _gated.append(r)
        else:
            _tl.record_directed_elim(
                cyc, r, "optimize",
                "gate=entry_triple tpy_ok=%s e_pass=%s payoff_ok=%s" % (_tpy_ok, _e_pass, _payoff_ok),
                logger=log)
    ok = _gated
    if not ok:
        return {"node": "optimize", "next": "control",
                "digest": "无满足三重门禁(TPY>=%.0f,E>=%.2fR,Payoff>=%.2f)的factor_combo候选,跳过优化" % (_tpy_gate, _e_gate(), P_FLOOR),
                "optimized": []}

    # 1. 相对适应度排名与家族槽位分配（对齐单笔净数学期望 E >= E_GATE）
    fmap = factors.load()
    # 【D-084 标的透传】族键**必须含 symbol**。
    #   旧实现键为 (template, tf)，而 PIT 模式（config.UNIVERSE_MODE="PIT"，D-082）
    #   下同 (factor_combo, 5m) 格里混着 10 个不同标的 ⇒ 选出的"最强成员"被压成
    #   BTCUSDT 复测（见下方 sym 行）。实测 c3222 BNBUSDT E=+0.278 → BTC E=−0.170，
    #   c3224 XRPUSDT E=+0.464 → BTC E=−0.260：每轮白烧 0.4~0.7R 的期望值，
    #   且 optimized.json 恒空 ⇒ 门4 0 通过是**搬运产物**，不是策略无 edge。
    families: Dict[Tuple[str, str, str], List[Dict[str, Any]]] = {}
    for r in ok:
        families.setdefault((r["template"], r.get("symbol", "BTCUSDT"),
                             r.get("tf", "15m")), []).append(r)

    bests = [max((r["_fitness"] for r in rs), default=0) for rs in families.values()]
    max_best = max(bests) or 1e-9

    # ── 区域新颖度偏好（2026-09-12，依据 ARCHITECTURE_REVIEW §11）──────────────
    # 为什么需要：`optimize` 的置信域微调 |Δw|≤0.1 ⇔ param_distance≈0.0250，
    # 而**终审门区域防重阈值 eps=0.06** ⇒ 其产出到达终审门时**结构性必然**
    # 被判「锁定集近邻区域已测过」。结果是漏斗末段每轮都在打磨已烧过的区域
    # （终审门 7/8 的拒因正是这一条；台账 706 次区域记账 vs 仅 140 次真正评估过锁定集）。
    #
    # 处置**不是**放松区域防重（L1-4/C 为一桩实测事故立的硬约束；且"花锁定集预算
    # 打磨未验证家族的 ±0.1 权重"本就是 D-001 要防的参数过拟合），
    # 而是**让漏斗自己感知区域新颖度**：对已被烧过的家族降权，
    # 使末段优先打磨尚未消耗过锁定集预算的家族。
    # **不改任何门禁，只改"打磨谁"。** 用惩罚而非硬过滤 ⇒ 全部烧过时优雅退化。
    _regions = state.get("locked_tested_regions") or {}
    _eps = 0.06
    _penalty = float(FUNNEL.get("burned_region_penalty", 0.5))

    def _region_burned(_r) -> bool:
        """该候选是否会被终审门的区域防重拦下（**与 evolve 同一判据**）。"""
        try:
            _spec = {"template": _r["template"], "symbol": _r.get("symbol", "BTCUSDT"),
                     "tf": _r.get("tf", "15m"), "params": _r.get("params") or {}}
            _nk = params.niche_key_of(_spec)
            for _p in (_regions.get(_nk) or []):
                if params.is_micro_neighbor(_r["template"], _spec["params"], _p,
                                            threshold=_eps):
                    return True
        except Exception:  # noqa: BLE001 —— 判定不可得时按"未烧"处理（不惩罚）
            return False
        return False

    fam_scores: Dict[Tuple[str, str, str], float] = {}
    fam_burned: Dict[Tuple[str, str, str], bool] = {}
    _no_penalty: Dict[Tuple[str, str, str], float] = {}
    for fam, rs in families.items():
        rel = max(r["_fitness"] for r in rs) / max_best
        fsc = factors.family_factor(fmap, fam[0], fam[2]) / 100.0
        _base = 0.7 * rel + 0.3 * fsc
        _no_penalty[fam] = _base
        _best = max(rs, key=lambda x: x["_fitness"])
        fam_burned[fam] = _region_burned(_best)
        fam_scores[fam] = _base * _penalty if fam_burned[fam] else _base
    _slots = FUNNEL.get("optimize_slots", 4)
    top_fams = sorted(fam_scores, key=fam_scores.get, reverse=True)[:_slots]
    # D-155a：落选家族里的定向候选（slot 竞争淘汰）+ 入选家族的定向父 hyp_id 透传给变体
    _fam_hyp: Dict[Tuple[str, str, str], str] = {}
    _top_set = set(top_fams)
    for fam, rs in families.items():
        _fbest = max(rs, key=lambda x: x["_fitness"])
        for r in rs:
            hid = _tl.directed_hyp_id(r)
            if not hid:
                continue
            if fam not in _top_set:
                _tl.record_directed_elim(
                    cyc, r, "optimize",
                    "gate=slot rank_score=%.4f slots=%s" % (fam_scores.get(fam, 0.0), _slots),
                    logger=log)
            elif r is _fbest:
                _fam_hyp[fam] = hid
            else:
                _tl.record_directed_elim(
                    cyc, r, "optimize",
                    "gate=family_best_only fitness=%.4f best_fitness=%.4f"
                    % (r["_fitness"], _fbest["_fitness"]), logger=log)

    # ── 漏斗台账（stage=optimize）：让"新颖度偏好是否真的改变了打磨对象"可直读 ──
    # 只追加、失败不阻塞（与 challenge 的台账同一文件、同一格式）。
    try:
        _would = sorted(_no_penalty, key=_no_penalty.get, reverse=True)[:_slots]
        _rec = {
            "cycle": cyc, "stage": "optimize",
            "families_total": len(families),
            "families_burned": sum(1 for v in fam_burned.values() if v),
            "top_fams": [list(f) for f in top_fams],
            "top_fams_burned": sum(1 for f in top_fams if fam_burned.get(f)),
            "top_fams_if_no_penalty": [list(f) for f in _would],
            "top_fams_burned_if_no_penalty": sum(1 for f in _would if fam_burned.get(f)),
            "penalty": _penalty,
            "at": now_iso(),
        }
        with open(D_EVOLUTION / "funnel_ledger.jsonl", "a", encoding="utf-8") as _f:
            _f.write(json.dumps(_rec, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass

    # 2. 对每个入选家族的最强成员展开置信域二次修复与参数孤岛探测
    #    （tpl 恒为 factor_combo：单因子 neighborhood 分支已按 D-003 根除）
    variants, lineage = [], []
    for fam in top_fams:
        tpl, sym, tf = fam
        r = max(families[fam], key=lambda x: x["_fitness"])
        # 【D-084 标的透传】变体在**父候选自己的标的**上复测。
        #   旧行 `sym = "BTCUSDT"  # 严格限定单标的 BTCUSDT` 是 FIXED 模式遗留：
        #   2026-09-19 翻 PIT（D-082 确认生产 systemd 实为 PIT）时只改了生成侧，
        #   评价脊柱没跟。于是 BNB/XRP/… 上调好的权重·阈值·出场被原样搬到另一种币
        #   重跑 —— 实测 c3222 父 E=+0.278→−0.170、c3224 父 E=+0.464→−0.260。
        #   那 0.4~0.7R 的差是**换标的**吃掉的，不是变体扰动吃掉的：把父参数
        #   原样作为基准变体同样拿到负 E。参数扰动只是表象。

        neigh = _factor_combo_neighborhood(r.get("params", {}), max_variants=60, analysis_feedback=analysis_data)

        for p in neigh:
            # 清理辅助 tag
            clean_p = {k: v for k, v in p.items() if not k.startswith("_")}
            variants.append({
                "template": tpl,
                "symbol": sym,
                "tf": tf,
                "params": clean_p,
                # D-155a：定向父候选的标签透传给变体，下游 optimize/control 淘汰点才能按 hyp_id 记账
                "rationale": ((f"[HYP-DIRECTED] {_fam_hyp[fam]}: " if fam in _fam_hyp else "")
                              + f"因子置信域优化@{sym}@{tf}"),
            })
            lineage.append((tpl, sym, tf))

    # 去重
    seen: Set[Tuple] = set()
    uniq_v, uniq_l = [], []
    for v, l in zip(variants, lineage):
        k = (v["template"], v["symbol"], v["tf"], params.jsonable_key(v["params"]))
        if k not in seen:
            seen.add(k)
            uniq_v.append(v)
            uniq_l.append(l)

    outdir = D_BACKTESTS / f"c{cyc:03d}-opt"
    res = execute(uniq_v, outdir)
    # D-132：同 challenge——变体不并入主侧车就会被入口门判成 label_missing。
    try:
        import backtest as _bt
        _items = _bt._regime_eval_v2(res, cyc, outdir)
        if _items:
            _merged = regime_eval.merge_sidecar_items(cyc, _items)
            log.info("[regime_eval] optimize 变体标签并入主侧车 %d 条 (cycle=%s)", _merged, cyc)
    except Exception as e:  # noqa: BLE001 —— 侧车合并失败不得阻断优化主链路
        log.warning("[regime_eval] optimize 变体标签合并失败 cycle=%s: %s: %s",
                    cyc, type(e).__name__, e)

    # 落库三重门控：多因子族 ∧ TPY>=120 ∧ E>=E_GATE ∧ 实绩赔率>=P_FLOOR
    # （旧实现无频次/模板门控，低频或单因子变体可经 optimized.json 流入 control/evolve；
    #  T4 再补显式赔率门，封堵 E 门无法识别的低赔率塌陷结构）
    best: Dict[Tuple, Dict[str, Any]] = {}
    # D-129：本轮 E 门取**运行时生效值**（一次读定，整轮同尺；level 0 == E_GATE）
    _e_gate_now = _e_gate()
    for r in res:
        if "error" in r or "profit_factor" not in r:
            continue
        if r.get("template") not in factor_combo.MULTIFACTOR_TEMPLATES:
            continue
        if float(r.get("trades_per_year") or 0.0) < _tpy_gate:
            _tl.record_directed_elim(cyc, r, "optimize",
                                     "gate=variant_tpy tpy_gate=%s" % _tpy_gate, logger=log)
            continue
        r["net_expected_payoff"] = _net_expected_payoff(r)
        if float(r.get("net_expected_payoff") or 0.0) < _e_gate_now:
            _tl.record_directed_elim(cyc, r, "optimize",
                                     "gate=variant_e e_gate=%s" % _e_gate_now, logger=log)
            continue
        if not _passes_payoff_floor(r):
            _tl.record_directed_elim(cyc, r, "optimize",
                                     "gate=variant_payoff p_floor=%s" % P_FLOOR, logger=log)
            continue
        f = population.fitness(r)
        lk = (r["template"], r.get("symbol", "BTCUSDT"), r.get("tf", "15m"))
        if lk not in best or f > best[lk]["fitness"]:
            best[lk] = {**r, "fitness": f, "lineage_key": str(lk)}

    # 3. 双重稳定性过滤：参数孤岛稳定性 + 极端指标过拟合检测
    # ─────────────────────────────────────────────────────────────────────
    # D-071 观测项（**只测量、不拦截**）：多重检验上限
    # 生产实测 r(IS 夏普, OOS 夏普) = **-0.6754**（n=243，置换检验 p=0.000），
    # 且 5 个混淆因子已逐一排除（窗口长度 52 vs 52 笔、degradation 自洽 243/243、
    # 无 sharpe cap、组内去中心后仍 -0.683、collider 不成立）：
    #   IS ≤ 2.3 的候选 OOS **98~100% 为正**（均值 +1.74）
    #   IS ≥ 2.6 的候选 OOS **0~23% 为正**（均值 -0.38）
    # ⇒ 纯"取最高 IS"的准则在系统性地挑选噪声尖峰。
    #
    # ⚠️ **但本处不据此拒任何候选**，理由是实测得来的，不是谦辞：
    #   我先试过"单次 |夏普| 的 (1-1/N) 分位"作上限（实测中位 2.415，恰好落在
    #   悬崖 2.3 附近，看着像独立验证）—— **该规则是错的**：它取的是单次抽样的
    #   分位，不是"最大值超过它的概率"，零假设下实测超越率 0.52（目标 0.01）。
    #   改用正确的 DSR 式 `sigma*sqrt(2*ln(N/alpha))` 后校准良好（超越率
    #   0.000~0.009），但在真实数据上给出 **3.5~4.7**，与悬崖 2.3 不符。
    #   ⇒ **没有任何有原则的规则能复现 2.3**；拿 2.3 当阈值就是拿 243 条
    #   单一 symbol 的样本去拟合，正是本项目反复犯的错。
    #   故：**只把上限算出来、写进 digest 与产物，供人与后续轮次观测**；
    #   真正的把关交给终审门（`evolve_gate` 用的是真实 OOS/DSR/锁定集检验）。
    #   反过拟合的职责本就不该由"搜索阶段看 IS 大小"来承担。
    is_cap = _selection_sharpe_cap(res)
    n_above_cap = 0
    if is_cap is not None:
        n_above_cap = sum(
            1 for o in best.values()
            if isinstance(o.get("is_sharpe", o.get("sharpe")), (int, float))
            and float(o.get("is_sharpe", o.get("sharpe"))) > is_cap)

    stable_optimized = []
    n_overfit_filtered = 0
    for o in sorted(best.values(), key=lambda x: x["fitness"], reverse=True):
        # 3a. 极端指标过拟合检测（先于孤岛稳定性，快速过滤虚假策略）
        is_valid_metrics, overfit_details = _check_overfit_metrics(o)
        o["overfit_check"] = overfit_details
        if not is_valid_metrics:
            # 过拟合策略：降级惩罚并标记，不直接丢弃（保留审计痕迹）
            o["overfit_filtered"] = True
            o["fitness"] = round(o["fitness"] * 0.3, 4)  # 重惩罚：过拟合比脆弱孤岛更严重
            n_overfit_filtered += 1

        # 3b. 参数孤岛稳定性过滤：验证 ±15% 扰动 Sharpe 衰减 <= 25%
        is_stable, decay, details = _verify_island_stability(o, res, decay_threshold=0.25)
        o["island_stability"] = details
        if is_stable:
            stable_optimized.append(o)
        else:
            # 脆弱参数孤岛处理：截断降级或标记
            o["fragile_island"] = True
            o["fitness"] = round(o["fitness"] * 0.7, 4)  # 施加脆弱参数惩罚
            stable_optimized.append(o)

    optimized = stable_optimized[:10]
    # D-155a：择优截断（top-10）之外的定向候选记账；截断判据未动
    for o in stable_optimized[10:]:
        _tl.record_directed_elim(cyc, o, "optimize",
                                 "gate=top10_truncate fitness=%s" % o.get("fitness"), logger=log)
    write_json_atomic(outdir / "optimized.json", optimized)
    if is_cap is not None:
        # 观测面（不拦截）：本轮 IS 夏普多重检验上限 + 有多少候选落在上限之上。
        # 有了它，"选中的 IS 夏普是否已无法与噪声极值区分"才成为**可查**的问题，
        # 而不是像 2026-09-28 之前那样只能靠人工普查产物才发现。
        write_json_atomic(outdir / "selection_noise_cap.json", {
            "noise_cap_is_sharpe": is_cap,
            "n_candidates": len(best),
            "n_above_cap": n_above_cap,
            "rule": "sigma_hat*sqrt(2*ln(N/alpha)), alpha=0.01（DSR 式）",
            "enforced": False,
            "note": ("只测量不拦截：无有原则的规则能复现实测的 IS→OOS 悬崖 2.3，"
                     "拿 2.3 当阈值即为拟合。反过拟合由终审门真实 OOS/DSR/锁定集负责。"),
            "code_version": CODE_VERSION,
        })
    n_pass = sum(1 for o in optimized if population.fitness(o) > 0
                 and not o.get("fragile_island") and not o.get("overfit_filtered"))

    cap_txt = ("噪声上限=%s/超限%d" % (is_cap, n_above_cap)) if is_cap is not None \
        else "噪声上限=NA(样本不足)"

    # 【D-084 2026-09-29】"择优 0 个(稳健 0, …)" 是 **0/0**：
    #   它把"评估过并全否"和"根本没评估出东西"印成同一个读数。生产实测
    #   `择优0个(稳健0,…)` 出现在 E 全部塌陷（变体被搬到 BTCUSDT 复测）的那些轮次里，
    #   而**变体的 E 分布正是当场就能暴露该塌陷的信号**——例如 c3224 那轮父候选
    #   E=+0.464，塌陷后变体 E ∈ [-0.217, -0.002]，一眼可辨；
    #   但因为只印了 0/0，这条信息从未进入日志。
    #   ⇒ 全否时补印实测 E 分位（不是推断：直接取本轮 `res` 的真实 E 字段）。
    #   ⚠️ 本模块**没有 logging**（`grep logging` 零命中）⇒ digest 是本节点唯一的
    #     输出通道（生产那行 `[optimize] … 择优0个(…)` 即由 graph 层打印）。
    #     所以诊断文字**只能写进 digest**：加 `log.warning` 会静默丢失并炸 NameError。
    e_all: List[float] = []
    for r in res:
        if "error" in r or r.get("template") not in factor_combo.MULTIFACTOR_TEMPLATES:
            continue
        try:
            e_all.append(float(_net_expected_payoff(r)))
        except Exception:  # noqa: BLE001 —— 缺字段的变体不参与统计，不阻断
            continue
    if not optimized and e_all:
        srt = sorted(e_all)
        _lo, _hi = srt[0], srt[-1]
        _med = srt[len(srt) // 2]
        cap_txt += ("，**全否**：变体 E min=%.4f/中位=%.4f/max=%.4f(n=%d，门限=%.2f)"
                    % (_lo, _med, _hi, len(srt), _e_gate_now))
    return {
        "node": "optimize",
        "next": "control",
        "digest": (f"置信域优化锁{len(top_fams)}家族,生成{len(uniq_v)}变体,"
                   f"择优{len(optimized)}个(稳健{n_pass},过拟合过滤{n_overfit_filtered},"
                   f"{cap_txt},孤岛稳定性检验完成)"),
        "optimized": optimized,
    }
