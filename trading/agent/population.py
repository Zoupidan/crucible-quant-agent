import json, logging  # D-103：本行原为 `import json`；logging 合并同行为**行数守恒**（本文件有台账行号锚点）
import math
from config import D_EVOLUTION, DIVERSITY_CONFIG, FUNNEL, HIGH_FREQ_TPY, RISK_RULE, TEMPLATES, VALIDATE_RULE
import params
import universe
from state import write_json_atomic

# ==============================================================================
# 窗口归属纪律 (Window Attribution Discipline) — P1 选择-验证集污染治本
# ==============================================================================
# 2026-09-12 修复。本模块是**搜索选择面**：fitness() 及其全部乘子构成目标函数，
# 决定哪些候选存活、变异、被送进终审。
#
# 铁律：目标函数**只准读 IS 窗字段**（`is_` 前缀，window == "is"）。
#   · full 窗（win_rate / profit_factor / excess_sharpe …）物理上 = IS + OOS 合并，
#     其中 OOS 段正是终审门禁具名宣称的留出集。读 full ⇒ 搜索在优化留出集上。
#   · OOS 窗（oos_*）是终审专用留出集，**绝不可**成为目标函数的一部分。
#   · LOCKED 段是第二层留出集，只测一次。
#
# 为什么必须"整项移除"而不是"降权"：只要留出集以任何正权重进入目标，
# 搜索就会沿该方向攀爬（w=0.05 的 oos_keep 项即被整项删除）。留出集必须是
# 门禁里的**二元屏障**，不是可攀爬的梯度。
#
# 机械锁：tests/test_selection_window_honesty.py 静态扫描本文件，
# 断言 fitness 调用链内不出现任何 full/oos 字段读取。
# ==============================================================================
POP_FILE = D_EVOLUTION / "population.json"

# 相对适应度权重（D-001：必须跑赢买入持有才有意义；盈亏比/胜率相对排名，不做硬门槛）
# W_OOS 已废除（P1 修复：原 0.05 权重读 oos_sharpe，是纯度最高的选择-验证集污染），
# 其份额在 fitness() 内并入 W_EXC，保持 core 量纲不变。
W_PF, W_WR, W_EXC, W_OOS = 0.40, 0.25, 0.30, 0.05
VALIDATED_BONUS = 0.2   # 终审通过加分（recompute 时保留）
TURN_SCALE = math.log(3.5)   # 兼容保留（旧高斯软偏好尺度，已由阶梯衰减取代）
DD_SOFT = 3.5
EXIT_SOFT = 0.9
EXIT_FLOOR = 0.1
EXIT_EVIDENCE_MIN = 12
EXIT_EVIDENCE_FULL = 60
DIVERSITY_RESERVE_FRAC = float(FUNNEL.get("diversity_reserve_frac", 0.25))

# ---- D-001 换手乘子（v5.0 §2.3.2：单侧阶梯 → 双向驼峰；低频仍重罚，过度换手亦罚）----
# 250~600 为满奖励平台；TPY_GATE=120 仍是 D-001 硬门禁下限（门禁读它，非本乘子）。
TPY_GATE = 120.0


def _lerp_anchors(x, anchors):
    """锚点线性插值（C0 连续，消除阶梯断崖）—— T6 治本修复。

    anchors: 按 x 升序的 [(x, y)]；**y 不要求单调**——_FREQ_ANCHORS 先升后降（v5.0
    双向驼峰），_SAMPLE_ANCHORS / _PAYOFF_ANCHORS 单调递增。端点外 flat clamp，区间内线性。
    用线性（C0）而非三次（C1）：目标是消除断崖——原阶梯在档界有 39~44% 值跳跃，
    ±15% 参数微扰即可让 fitness 翻转，被 control.py 稳健性检验误判为"刀锋过拟合"。
    线性已消除全部不连续；端点 kink 对变异+排名选择面无实质影响，不构成 P4 病态地形。
    """
    xs = [a[0] for a in anchors]
    ys = [a[1] for a in anchors]
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = 0
    while i < len(xs) - 2 and x > xs[i + 1]:
        i += 1
    x0, x1 = xs[i], xs[i + 1]
    y0, y1 = ys[i], ys[i + 1]
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


# v5.0 §2.3.2：双向驼峰——250~600 满奖励平台，低频（违反 D-001）与过度换手（成本侵蚀）两端衰减。
_FREQ_ANCHORS = (
    (0.0,    0.00),
    (40.0,   0.20),
    (120.0,  0.70),
    (250.0,  1.00),
    (600.0,  1.00),
    (900.0,  0.75),
    (1200.0, 0.40),
)


def _freq_penalty(tpy):
    """年化换手乘子 M_freq（v5.0 §2.3.2：单侧阶梯 → 双向驼峰，C0 连续）。

    - TPY <= 0             -> 0.00（僵尸灭绝，原 0.001 地板改为精确归零）
    - 0~40 / 40~120        -> 0.00~0.20 / 0.20~0.70（低频重罚，线性）
    - 120~250              -> 0.70~1.00（120 只是硬门禁下限，不再是满奖励点）
    - 250~600              -> 1.00（机构敏捷平台区，满奖励）
    - 600~900 / 900~1200   -> 1.00~0.75 / 0.75~0.40（过度换手：成本/滑点侵蚀净收益）
    - TPY > 1200           -> 0.40（flat clamp，刷单式伪高频不得霸榜）
    """
    try:
        t = float(tpy or 0.0)
    except (TypeError, ValueError):
        t = 0.0
    return _lerp_anchors(t, _FREQ_ANCHORS)

# 兼容旧名：高斯软偏好已废除，旧调用点统一映射到连续衰减
_turnover_pref = _freq_penalty

def family_name(entry):
    s = entry["spec"]
    return (s.get("template"), s.get("symbol"), s.get("tf"))

def _cost_keep(m):
    """成本韧性乘子（搜索面口径）。

    P1 修复 2026-09-12：历史上读 `cost_oos_ratio` —— 该比率由 cost_sensitivity()
    以 **OOS 窗口**收益算出（stress_oos / base_oos），是纯 OOS 派生量。
    把留出集的成本韧性喂进适应度目标，等于让搜索去攀爬留出集梯度。
    现改读 IS 口径 `cost_is_ratio`（backtest_lib.cost_sensitivity 的 IS 分支产物）。
    `cost_is_ratio` 缺失（未跑成本敏感性 / 历史条目）→ 返回中性 1.0，不惩罚。
    """
    ratio = m.get("cost_is_ratio")
    if ratio is None:
        return 1.0
    return max(0.3, min(1.0, float(ratio)))

def _dd_keep(m):
    """CPPI 阶梯自衰减回撤惩罚乘子 (50%±10% 账户级回撤预算)，搜索面 IS 口径。
    P1 修复 2026-09-12：由 full 窗 `max_drawdown` 改读 IS 窗 `is_max_drawdown`
    （full ⊃ OOS，回撤是搜索者最想"挑好看"的指标 ⇒ 典型选择-验证集污染）。
    v5.0 §2.3.2：high_turnover_asym 档案下整项停用（中性 1.0）——锯齿净值是高换手
    非对称结构的固有形态，软惩罚会把凸性候选整族压死；防爆仓由 evolve_gate Gate 0
    与 RISK_RULE.mdd_retire 统一兜底。旧 CPPI 体原样保留，切档案即回滚。
    """
    if VALIDATE_RULE.get("__active_profile") == "high_turnover_asym":
        return 1.0
    _dd_raw = m.get("is_max_drawdown")
    if _dd_raw is None:
        return 1.0        # 证据不足（无 IS 回撤）→ 不惩罚，交由其余乘子与门禁
    dd = min(abs(float(_dd_raw or 0)), 1.0)
    mdd_retire = float(RISK_RULE.get("mdd_retire", 0.45))
    if dd <= 0.25:
        return 1.0 / (1.0 + 2.0 * dd * dd)
    cushion = max(0.0, (mdd_retire - dd) / max(mdd_retire, 1e-4))
    cppi_scale = (1.0 / (1.0 + 4.0 * (dd - 0.25) ** 2)) * (0.20 + 0.80 * (cushion ** 0.5))
    return max(0.05, cppi_scale)

def _exit_keep(m):
    """出场复盘乘子（搜索面口径）。

    P1 修复 2026-09-12（前任审计指出的**第二处泄漏**）：历史上读 `exit_review`，
    而 exit_review 当时的窗口是 (split, n) —— **纯 OOS 派生字段被直接喂进适应度目标**，
    是比 full 窗口更直接的"把留出集当目标"的反向污染。
    现改读 `is_exit_review`（backtest_lib 以 (warm, split) 产出，见其窗口契约）。
    """
    er = m.get("is_exit_review")
    if not er or not isinstance(er, dict):
        return 1.0
    n = er.get("n") or 0
    if n < EXIT_EVIDENCE_MIN:
        return 1.0
    kinds = er.get("kinds") or {}
    n_sl = kinds.get("sl", 0)
    n_trail = kinds.get("trail", 0)
    n_stop = n_sl + n_trail
    if n_stop <= 0:
        return 1.0
    r_sl = er.get("sl_reversal_rate")
    r_trail = er.get("trail_reversal_rate")
    sum_w = 0.0
    if r_sl is not None:
        sum_w += float(r_sl) * n_sl
    if r_trail is not None:
        sum_w += float(r_trail) * n_trail
    rate = sum_w / n_stop
    w = min(float(n_stop - EXIT_EVIDENCE_MIN) / (EXIT_EVIDENCE_FULL - EXIT_EVIDENCE_MIN), 1.0)
    loss = EXIT_SOFT * rate * w
    return max(EXIT_FLOOR, 1.0 - loss)

def _regime_keep(m):
    """市场状态自适应与抗震荡乘子 (D-010 / O-008)，搜索面 IS 口径。

    P1 修复 2026-09-12：改读 is_k_regime / is_range_pf / is_range_trades。
    另修 None 陷阱：原实现 `if "k_regime" in m: return float(m["k_regime"])` 在
    键存在但值为 None 时抛 TypeError（entry() 用 metrics.get(k) 会把缺键存成 None，
    rotation 候选即此形态）。改判 `is not None`。
    """
    kr = m.get("is_k_regime")
    if kr is not None:
        return float(kr)
    range_pf = m.get("is_range_pf")
    _rt = m.get("is_range_trades")
    if range_pf is not None and _rt is not None and float(_rt) >= 5:
        r_pf = float(range_pf)
        if r_pf < 1.0:
            return 1.0 / (1.0 + (1.0 - r_pf) ** 2)
        return min(1.20, 1.0 + 0.1 * (r_pf - 1.0))
    return 1.0

def _smooth_keep(m):
    """净值曲线平滑度与斜率健康度乘子 (O-009)，搜索面 IS 口径。
    P1 修复 2026-09-12：改读 is_k_smooth / is_equity_r2 / is_pos_slope_ratio，并修
    None 陷阱（键存在值为 None 时原实现抛 TypeError，同 _regime_keep）。
    v5.0 §2.3.2：high_turnover_asym 档案下整项停用（中性 1.0），与 config 三项形态
    地板归零同源——R²/正斜率占比与锯齿型凸性净值系统性冲突。旧体保留供回滚。
    """
    if VALIDATE_RULE.get("__active_profile") == "high_turnover_asym":
        return 1.0
    ks = m.get("is_k_smooth")
    if ks is not None:
        return float(ks)
    r2 = m.get("is_equity_r2")
    if r2 is not None:
        r2_f = float(r2)
        if r2_f > 0:
            _psr = m.get("is_pos_slope_ratio")
            pos_ratio = float(_psr) if _psr is not None else 0.5
            return max(0.40, min(1.20, (r2_f ** 0.5) * (0.6 + 0.4 * pos_ratio)))
        return 0.40
    return 1.0

# v5.0 §2.3.2：赔率软爬坡锚点（1.0 归零 / 1.50 对齐终审新地板 / 5.0 封顶 1.35）。
_PAYOFF_ANCHORS = ((1.0, 0.00), (1.50, 0.85), (2.0, 1.00), (3.0, 1.20), (5.0, 1.35))

def _payoff_keep(m):
    """高盈亏比非对称进攻型奖励乘子 (D-001 / D-011)，搜索面 IS 口径。

    P1 修复 2026-09-12：改读 is_avg_win / is_avg_loss（IS 窗实绩赔率）。
    历史上读 full 窗 avg_win/avg_loss——赔率是 D-001 的第一前提，
    若让搜索在含留出集的 full 窗上攀爬赔率，等于直接优化留出集。
    v5.0 §2.3.2：分段硬编码 → _PAYOFF_ANCHORS 线性插值。payoff<=1.0 归零（原 0.60
    地板让"赚得不如亏得多"仍拿 60% 适应度，是反向激励）；1.50→0.85 对齐终审新地板，
    2.0→1.00，>=5.0 封顶 1.35。硬否决仍归门禁 4b，此处只给方向（D-003 禁死门槛）。
    """
    avg_win = float(m.get("is_avg_win", 0) or 0)
    avg_loss = abs(float(m.get("is_avg_loss", 0) or 0))
    if avg_loss > 1e-6 and avg_win > 0:
        return _lerp_anchors(avg_win / avg_loss, _PAYOFF_ANCHORS)
    return 1.0

def _novelty_keep(m):
    """Novelty Shield: 新生变异体 (g_age <= 5) 适应度温室奖励"""
    g_age = m.get("g_age")
    nov = m.get("novelty")
    if g_age is not None and int(g_age) <= 5 and nov is not None:
        return 1.0 + 0.35 * min(1.0, max(0.0, float(nov)))
    return 1.0


# ── 区域新颖度：让搜索目标与终审门的准入条件**对齐**（2026-09-12）───────────────
# ## 为什么必须加（实测根因，见 ARCHITECTURE_REVIEW §22）
# `evolve._final_gate` 用 `_check_locked_region_duplicate(state, spec, eps=0.06)` 做准入，
# 实测近 3 小时 **7/8 的拒因**都是「锁定集近邻区域已测过(防预算透支)」。
# **而本文件的 `fitness` 对"该区域是否已测过"完全无感知**（上面的 `_novelty_keep`
# 只是新生变异体的温室加成，与区域无关）。
# ⇒ 搜索在优化一个**门禁拒绝承认的目标**：适应度偏好已知表现好的家族，而表现好的
#   家族几乎必然**已被测过** ⇒ 漏斗末端每轮都把"已测区域的候选"送去终审门 ⇒ 被拦；
#   实测 **1460 轮里只有 83 个 factor_combo 因子集真正进过终审门**。
#
# ⇒ 本项把搜索目标与准入门禁**对齐**：落在已测区域（与 `evolve` **同一台账、同一判据、
#   同一 eps**）的候选乘折减系数。**用折减而非硬禁** ⇒ 全部已测时优雅退化，
#   且探索自由在质量维度上完全保留（只改"往哪投注"，不改"能不能出线"）。
_TESTED_REGIONS = None            # 延迟加载：niche_key -> [已测 params...]
_REGION_PEN_CACHE = {}            # 无类型注解：本模块未 import typing（注解在模块级会 NameError）


def _tested_regions():
    """已测区域台账（`state.json` 的 `locked_tested_regions`），延迟加载一次。"""
    global _TESTED_REGIONS
    if _TESTED_REGIONS is None:
        try:
            import state as _state
            _TESTED_REGIONS = (_state.load() or {}).get("locked_tested_regions") or {}
        except Exception:  # noqa: BLE001 —— 台账不可得 ⇒ 视为无已测区域（不惩罚）
            _TESTED_REGIONS = {}
    return _TESTED_REGIONS


def _region_novelty_keep(m):
    """已测区域内的候选 → 折减；否则 1.0。判定与 `evolve` 完全同口径。"""
    try:
        spec = {"template": m.get("template"), "symbol": m.get("symbol", "BTCUSDT"),
                "tf": m.get("tf", "15m"), "params": m.get("params") or {}}
        tpl = spec["template"]
        if not tpl or not (spec["params"].get("factors")):
            return 1.0          # 非因子组合不属本项范围
        ck = "%s|%s|%s|%s" % (tpl, spec["symbol"], spec["tf"], spec["params"])
        if ck in _REGION_PEN_CACHE:
            return (float(FUNNEL.get("burned_region_penalty", 0.5))
                    if _REGION_PEN_CACHE[ck] else 1.0)
        nk = params.niche_key_of(spec)
        hit = False
        for p_past in (_tested_regions().get(nk) or []):
            if params.is_micro_neighbor(tpl, spec["params"], p_past):
                hit = True
                break
        _REGION_PEN_CACHE[ck] = hit
        return float(FUNNEL.get("burned_region_penalty", 0.5)) if hit else 1.0
    except Exception:  # noqa: BLE001 —— 判定不可得 ⇒ 不惩罚（绝不因核验失败饿死搜索）
        return 1.0

def realized_payoff(m):
    """实绩赔率的**单一真源**（DEF-2 修复 2026-09-12）。

    降级链：payoff_ratio → avg_win/|avg_loss| → profit_factor 换算。
    返回 None 表示证据不足（**赔率的三个来源都不可用**）——调用方必须把 None 与
    0.0 区别对待：None = 无法判定（不适用，不惩罚），0.0 = 确实为负/零赔率。

    ⚠️ 语义边界（2026-09-12 修正）：`win_rate` 与 `net_expected_payoff` **不是**
    赔率的来源——前者是 E 公式的另一个因子，后者是 E 本身的直接观测值。
    因此它们的存在**不能**把"证据不足"翻转为"真 0 赔率"。只有赔率的三个
    真实来源（payoff_ratio / avg_win+avg_loss / profit_factor）中出现任意一个
    可解析的数值时，才判定为"有证据"。
    """
    payoff = m.get("payoff_ratio")
    payoff = float(payoff) if payoff is not None else 0.0
    if payoff <= 0.0:
        _aw, _al = m.get("avg_win"), m.get("avg_loss")
        if _aw is not None and _al is not None and abs(float(_al or 0.0)) > 1e-6:
            avg_l = abs(float(_al))
            payoff = float(_aw or 0.0) / avg_l if avg_l > 1e-6 else 0.0
    if payoff <= 0.0:
        _pf, _wr = m.get("profit_factor"), m.get("win_rate")
        if _pf is not None and _wr is not None:
            pf, wr = float(_pf or 0.0), float(_wr or 0.0)
            if pf > 0.0 and 0.0 < wr < 1.0:
                payoff = pf * (1.0 - wr) / wr
    if payoff <= 0.0:
        # 三源皆不可用 → 证据不足。注意：win_rate / net_expected_payoff 不计入
        # "有证据"判定（见上方语义边界说明）。
        has_rate_src = any(m.get(k) is not None
                           for k in ("payoff_ratio", "profit_factor"))
        has_size_src = (m.get("avg_win") is not None and m.get("avg_loss") is not None)
        if not (has_rate_src or has_size_src):
            return None
        return 0.0
    return payoff


def _expectancy_factor(m):
    """净单笔期望调节乘子：E = W * Payoff - (1 - W)，搜索面 IS 口径。

    P1 修复 2026-09-12：改读 is_win_rate / is_payoff_ratio / is_avg_win /
    is_avg_loss / is_profit_factor / is_net_expected_payoff。
    历史上读 full 窗——期望值 E 是终审门禁 4 的直接判据，而搜索面读 full 版
    意味着搜索在优化"门禁将要看的那个数"（含留出集）。

    DEF-2 修复 2026-09-12：阈值改由 VALIDATE_RULE["min_expectancy_r"] 单一真源提供
    （终审门禁 4 / challenge.E_GATE / optimize.E_GATE 与本函数四者同源）。
    方向选择：**抬软门对齐硬门**（0.15 → 0.20），绝不下调终审门禁
    （D-003 要求漏斗只收紧；0.20R 是"高胜率低赔率负偏态爆仓"的唯一机械防线）。
    旧实现给 E∈[0.15,0.20) 部分奖励，而终审必杀 → 白烧算力，二者互相打脸。
    """
    _min_e = float(VALIDATE_RULE.get("min_expectancy_r", 0.20) or 0.20)
    wr = m.get("is_win_rate")
    wr = float(wr) if wr is not None else 0.0
    _nep = m.get("is_net_expected_payoff")
    # 赔率走单一真源（IS 口径字段集合）。
    # 注意：显式排除 net_expected_payoff 作为赔率的输入源——它是 E 本身的直接
    # 观测值，不是赔率；把它塞进 realized_payoff 的兜底链会污染"证据不足"判定。
    payoff = realized_payoff({
        "payoff_ratio": m.get("is_payoff_ratio"),
        "avg_win": m.get("is_avg_win"),
        "avg_loss": m.get("is_avg_loss"),
        "profit_factor": m.get("is_profit_factor"),
        "win_rate": wr if wr else None,
    })
    if payoff is None:
        # 赔率不可得：若回测已直接给出 E（net_expected_payoff），直接采信；
        # 否则证据不足 → 不奖励也不惩罚（不适用）。
        if _nep is None:
            return 1.0
        payoff = 0.0
    if payoff <= 0.0 and _nep is not None:
        e = float(_nep)
    else:
        e = wr * payoff - (1.0 - wr)
    if e < 0.0:
        return 0.10
    elif e < _min_e:
        return 0.50 + 0.50 * (e / _min_e)
    else:
        return min(1.40, 1.0 + 0.20 * (e - _min_e))


# T6（2026-09-12）：原五档阶梯 → 锚点线性插值。
# 锚点取原各档"档首"端点值（N=120 满奖励 → 10 微样本 → 0 可忽略），
# 保持单调递减方向（小样本仍被惩罚），仅消除档位边界处的值断崖（原 44% 跳变）。
_SAMPLE_ANCHORS = [(0.0, 0.01), (10.0, 0.0167), (30.0, 0.20),
                   (60.0, 0.7071), (120.0, 1.0)]


def _sample_penalty(m):
    """样本容量连续衰减乘子 M_sample（LLN 大数定律护栏，T6：阶梯 → 平滑）。

    原五档阶梯在档位边界存在 44% 值断崖（N=60→59: 0.7071→0.3933），现改锚点
    线性插值（见 _lerp_anchors），方向不变（小样本仍被惩罚），仅消除不连续：
      N >= 120  -> 1.0
      N = 60    -> 0.7071
      N = 30    -> 0.20
      N = 10    -> 0.0167
      N = 0     -> 0.01
    指标缺 is_trades 字段视为不适用（rotation 等无逐笔口径），返回 1.0。
    P1 修复 2026-09-12：读 IS 窗 `is_trades`（样本量护栏必须与其余证据同窗）。
    """
    tr = m.get("is_trades")
    if tr is None:
        return 1.0
    try:
        n = float(tr)
    except (TypeError, ValueError):
        return 1.0
    return _lerp_anchors(n, _SAMPLE_ANCHORS)

def fitness(m):
    """D-003 零死门槛相对适应度。

    ============================================================================
    P1 修复 2026-09-12：选择面窗口污染（select-on-validation）治本
    ============================================================================
    修复前：core 权重 W_PF=0.40/W_WR=0.25/W_EXC=0.30 全部读 **full 窗**指标，
    而 full 物理上 = IS + OOS 合并（含终审门禁具名宣称的 "OOS" 窗口 [split, n)）。
    实测 96.4% 权重落在被污染的 full 上；唯一真留出集只有 LOCKED 15%。
    ⇒ 终审用来判"过拟合"的 OOS 窗口，正是搜索阶段已经优化过的窗口。

    修复后：搜索面**只准读 is_ 前缀字段**（window == "is"，见 backtest_lib.FIELD_WINDOW）。
    full / oos / locked 字段一律不可见——留出集必须是门禁里的**二元屏障**，
    绝不能成为目标函数的一部分（否则它就不是留出集）。

    另：删除原 `oos_keep = min(oos_sharpe/is_sharpe, 1.0)` 项（W_OOS=0.05）。
    该项直接读 OOS 夏普，是纯度最高的选择-验证集污染；其权重虽小，
    但梯度方向明确指向"提高留出集表现"，必须整项移除而非降权。
    腾出的 0.05 权重并入 W_EXC（超额收益），保持 core 量纲不变。
    ============================================================================
    """
    pf = min(m.get("is_profit_factor", 0) or 0, 5.0)
    phi = 2.0 / (1.0 + math.exp(-0.8 * max(0.0, pf - 1.0))) - 1.0
    wr = min(m.get("is_win_rate", 0) or 0, 1.0)
    exc_s = max(min(m.get("is_excess_sharpe", 0) or 0.0, 3.0), -2.0)
    exc_norm = (exc_s + 2.0) / 5.0
    # core 权重：W_OOS 已废止，其份额并入 W_EXC（超额夏普 IS 口径）
    core = 2.0 * W_PF * phi + wr * W_WR + exc_norm * (W_EXC + W_OOS)
    tpy = m.get("is_trades_per_year", 0) or 0
    # T6/T7 配套（2026-09-12）：round(...,4) 会把 <5e-5 的 fitness 钉成精确 0.0，
    # 使 control.py 的相对稳健性阈值（0.5*base_f）失效——"低标度"被误判为"刀锋过拟合"。
    # 精度提到 6 位：量化地板从 5e-5 降到 5e-7，仍保留对浮点噪声的抑制。
    return round(core * _freq_penalty(tpy) * _cost_keep(m) * _dd_keep(m) * _exit_keep(m) * _regime_keep(m) * _smooth_keep(m) * _payoff_keep(m) * _novelty_keep(m) * _region_novelty_keep(m) * _expectancy_factor(m) * _sample_penalty(m), 6)

def load():
    try:
        with open(POP_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return []

def save(pop):
    write_json_atomic(POP_FILE, pop)

def key_of(spec):
    return f"{spec['template']}@{spec.get('symbol', 'CROSS')}@{spec.get('tf', '1d')}:{spec['params']}"

def niche_key_of(spec):
    return params.niche_key_of(spec)

def upsert(pop, entry):
    k = entry["key"]
    for i, e in enumerate(pop):
        if e["key"] == k:
            pop[i] = entry
            return pop
    pop.append(entry)
    return pop

def compute_novelty_scores(pop, archive=None, k_nn=None):
    if k_nn is None:
        k_nn = DIVERSITY_CONFIG.get("k_nn", 3)
    ref_pool = (pop + (archive or []))[:300]
    if len(ref_pool) <= 1:
        return {e["key"]: 1.0 for e in pop}

    scores = {}
    for target in pop:
        t_spec = target["spec"]
        t_tpl = t_spec.get("template")
        t_nk = niche_key_of(t_spec)
        t_params = t_spec.get("params", {})

        dists = []
        for other in ref_pool:
            if other["key"] == target["key"]:
                continue
            o_spec = other["spec"]
            o_tpl = o_spec.get("template")
            o_nk = niche_key_of(o_spec)
            o_params = o_spec.get("params", {})

            if t_nk == o_nk:
                d = params.param_distance(t_tpl, t_params, o_params)
            else:
                d = 1.0 + (0.2 if t_tpl != o_tpl else 0.0)
            dists.append(d)

        dists.sort()
        k_nearest = dists[:k_nn] if len(dists) >= k_nn else dists
        scores[target["key"]] = sum(k_nearest) / max(len(k_nearest), 1)
    return scores

def rank_composite(pop, novelty_weight=None, archive=None, current_cycle=None):
    """基于 D-003 原则的相对百分位复合排序 (Rank-Percentile Fusion)。
    对新生变异体 (g_age <= 5) 启用 Novelty Shield (提升新颖性加权保护期)。"""
    if not pop:
        return []
    if len(pop) == 1:
        e = pop[0]
        e["novelty"] = 1.0
        e["composite_fitness"] = round(e.get("fitness", 0.0), 4)
        return list(pop)

    base_novelty_weight = novelty_weight if novelty_weight is not None else DIVERSITY_CONFIG.get("novelty_weight", 0.20)

    if current_cycle is None:
        current_cycle = max((int(e.get("cycle", 1) or 1) for e in pop), default=1)

    nov_scores = compute_novelty_scores(pop, archive)
    n = len(pop)

    sorted_by_perf = sorted(pop, key=lambda x: x.get("fitness", 0.0))
    perf_pct = {e["key"]: i / max(n - 1, 1) for i, e in enumerate(sorted_by_perf)}

    sorted_by_nov = sorted(pop, key=lambda x: nov_scores.get(x["key"], 0.0))
    nov_pct = {e["key"]: i / max(n - 1, 1) for i, e in enumerate(sorted_by_nov)}

    for e in pop:
        k = e["key"]
        p_score = perf_pct.get(k, 0.0)
        n_score = nov_pct.get(k, 0.0)
        e["novelty"] = round(nov_scores.get(k, 0.0), 4)

        birth_cycle = int(e.get("cycle") or 1)
        g_age = max(1, current_cycle - birth_cycle + 1)
        if g_age <= 5:
            w_nov = max(base_novelty_weight, 0.60 - 0.08 * g_age)
        else:
            w_nov = base_novelty_weight

        e["composite_fitness"] = round((1.0 - w_nov) * p_score + w_nov * n_score, 4)

    return sorted(pop, key=lambda x: x.get("composite_fitness", 0.0), reverse=True)

def rank_by_niche_capacity(pop, max_per_niche=None, pop_cap=200, novelty_weight=None, archive=None, current_cycle=None):
    """分小生境容量截断与全局多样性排序"""
    if not pop:
        return []
    if max_per_niche is None:
        max_per_niche = DIVERSITY_CONFIG.get("max_per_niche", 8)

    pop_evaluated = rank_composite(pop, novelty_weight=novelty_weight, archive=archive, current_cycle=current_cycle)
    by_niche = {}
    for e in pop_evaluated:
        nk = niche_key_of(e["spec"])
        by_niche.setdefault(nk, []).append(e)

    survivors = []
    for nk, members in by_niche.items():
        members.sort(key=lambda x: x.get("composite_fitness", 0.0), reverse=True)
        survivors.extend(members[:max_per_niche])

    survivors.sort(key=lambda x: x.get("composite_fitness", 0.0), reverse=True)
    return survivors[:pop_cap]

def recompute_fitness(pop, current_cycle=None):
    """逐轮再评估（D-005 纪律同源）：按当前价值函数重算所有候选适应度，
    让旧条目与新一轮条目在同一口径下相对竞争；已验证条目保留终审加分；
    新生变异体保留 Novelty Shield 适应度温室加分。"""
    if current_cycle is None:
        current_cycle = max((int(e.get("cycle", 1) or 1) for e in pop), default=1)
    for e in pop:
        m = dict(e.get("metrics") or {})
        # 2026-09-13 审计 P1-9 修复：_region_novelty_keep 需要 template/symbol/tf/params，
        # 而 entry 的 _KEYS 白名单不含它们 → recompute 路径从 spec 回填，
        # 使"已烧区域折减"在种群续存后仍生效（与 entry/槽位竞争路径口径一致）
        spec = e.get("spec") or {}
        for _k in ("template", "symbol", "tf", "params"):
            if _k not in m and _k in spec:
                m[_k] = spec[_k]
        birth_cycle = int(e.get("cycle") or 1)
        g_age = max(1, current_cycle - birth_cycle + 1)
        if g_age <= 5 and e.get("novelty"):
            m["novelty"] = e.get("novelty")
            m["g_age"] = g_age
        f = fitness(m)
        if e.get("status") == "validated":
            f += VALIDATED_BONUS
        e["fitness"] = round(f, 4)
    return pop

def select_candidates(cands, keep, current_cycle=None):
    """养蛊+收紧漏斗的候选选择：先清理超龄严重负OOS僵尸，再按生态位容量与复合适应度截断。"""
    cands = evict_oos_zombies(cands, current_cycle=current_cycle)
    if keep <= 0 or len(cands) <= keep:
        return cands
    return rank_by_niche_capacity(cands, max_per_niche=max(2, keep // 4), pop_cap=keep, current_cycle=current_cycle)

def rank(pop, status=None):
    p = [e for e in pop if status is None or e.get("status") == status]
    return rank_by_niche_capacity(p)

def top(pop, n=5, status=None):
    return rank(pop, status)[:n]

def validated(pop):
    return [e for e in pop if e.get("status") == "validated"]

def entry(spec, metrics, lineage=None, status="candidate", cycle=1):
    """构造种群条目。

    P1 修复 2026-09-12（两处关键变更）：

    ① **持久化 is_ 字段**。原实现只存 full/OOS 字段，导致历史条目**从不持久化
       IS 证据**（实测 10/10 条只有 1 个 is_ 字段）。fitness 改读 is_ 后，
       若不回填即切换，所有历史条目会一起归零并列，排名退化为噪声。
       现显式白名单收录 IS 窗口字段（fitness 及其全部乘子的合法输入）。

    ② **修 None 陷阱**（命令书 §3.3 载明的已知缺陷）。原实现
       `{k: metrics.get(k) for k in (...)}` 会把**结果中不存在的键存成 None**，
       而 `_regime_keep`/`_smooth_keep` 旧版用 `if "k" in m: float(m["k"])` 判定，
       于是 rotate 候选（不产出 is_* 字段）会让演化循环抛 TypeError。
       现改为**只收录 metrics 中确实存在且非 None 的键**——"缺失"与"值为 None"
       在语义上都是"无证据"，不应写成显式的 null 让下游误判为"有值但为空"。
    """
    _KEYS = (
        # ---- IS 窗口（搜索面唯一合法证据，fitness 全部输入）----
        "is_sharpe", "is_sortino", "is_total_return", "is_max_drawdown",
        "is_trades", "is_trades_per_year", "is_years", "is_avg_hold_days",
        "is_win_rate", "is_win_rate_long", "is_win_rate_short",
        "is_profit_factor", "is_long_profit_factor", "is_short_profit_factor",
        "is_avg_win", "is_avg_loss", "is_payoff_ratio",
        "is_expected_payoff_r", "is_net_expected_payoff",
        "is_skewness", "is_kurtosis",
        "is_equity_r2", "is_k_ratio", "is_pos_slope_ratio", "is_k_smooth",
        "is_recovery_factor", "is_m_tail",
        "is_excess_sharpe", "bh_is_sharpe", "bh_is_total_return",
        "is_bull_pf", "is_bull_wr", "is_bull_trades",
        "is_range_pf", "is_range_wr", "is_range_trades",
        "is_bear_pf", "is_bear_wr", "is_bear_trades",
        "is_k_regime", "is_exit_review",
        "is_worst_trade", "is_max_consec_stops",
        "cost_is_ratio", "is_base", "is_stress", "flips_negative_is",
        # ---- full / OOS 窗口（仅留档与终审门禁读取；搜索面禁读）----
        # 2026-09-14 法证复核补录：下列字段回测层**每轮都在算**，却因不在白名单里
        # 被静默丢弃，导致"系统看得到、看的人看不到"。补录纯留档，不改任何门禁、
        # 不改 fitness、不参与排序（fitness 全部输入仍是 IS 窗口，见上方注释）。
        # 缘由：`max_drawdown` 是全区间口径，而 `is_max_drawdown`/`oos_max_drawdown`
        # 是另外两个数——同一候选可能有三个不同的回撤值，此前只落库其中一个。
        "return_skewness", "return_kurtosis", "cvar5", "worst5_bars",
        "is_max_drawdown", "oos_max_drawdown", "oos_trades",
        "oos_win_rate", "oos_profit_factor", "oos_payoff_ratio",
        "oos_net_expected_payoff", "oos_expected_payoff_r",
        "oos_skewness", "oos_kurtosis",
        "win_rate", "profit_factor", "avg_win", "avg_loss",
        "payoff_ratio", "net_expected_payoff",
        "trades", "trades_per_year", "avg_hold_days",
        "sharpe", "oos_sharpe", "oos_total_return",
        "oos_win_rate", "oos_profit_factor", "oos_payoff_ratio",
        "max_drawdown", "degradation", "perm_p",
        "excess_sharpe", "bh_sharpe",
        "cost_oos_ratio", "flips_negative",
        "range_pf", "range_trades", "k_regime",
        "bull_pf", "bull_trades", "bear_pf", "bear_trades",
        "equity_r2", "k_smooth", "pos_slope_ratio",
        "exit_review",
    )
    persisted = {k: metrics[k] for k in _KEYS
                 if k in metrics and metrics[k] is not None}
    return {
        "key": key_of(spec),
        "spec": spec,
        "status": status,
        "fitness": fitness(metrics),
        "lineage": lineage,
        "cycle": cycle,
        "metrics": persisted,
    }

def purge_unhealthy_entries(pop=None, require_factor_combo=False):
    """清理种群池中违背铁律与健康标准的条目：
    1. 严格单标的 BTCUSDT（清除 1000PEPEUSDT, WIFUSDT 等历史残留 key/spec）；
    2. 清除已熔断模板（template_breaker.banned_templates()）；
    3. 清除 N < 10 且声称超高胜率/零亏损的虚假僵尸条目；
    4. 清除 E < 0.0 的负期望微止损陷阱条目；
    5. require_factor_combo=True 时额外清除一切非 factor_combo 的单因子残留
       （D-003 硬边界；默认 False 以保持历史条目的清洗语义不变）；
    6. 返回清洗并按适应度重算后的种群列表。

    ⚠️ 调用状态如实标注（2026-09-12 红队审查）：
    本函数**当前无 agent/ 主流程调用点**（仅 tests/ 覆盖）。主流程的等价职责由
    evolve._drift_retire 承担 —— 后者走**真实回测证据**退役，比本函数的记账
    启发式更严。故本函数属"可复用资产"而非活跃门禁：修它不改变线上行为，
    但任何接回/复用都必须先满足其不变量，否则下面的缺陷会立刻发作。
    历史缺陷（已修，见 tests/test_purge_is_regime.py 9 项边界锁定）：
      · 半 IS 化：判据切 IS 但赔率仍读 full 字段名 → IS 全绿候选被误杀；
      · is_trades=0 被当"证据充足"（只拦 None 不拦 0）；
      · is_win_rate > 1 无上限校验（与 fitness 侧 min(wr,1.0) 口径不一致）；
      · wr=1.0 边界使 E = wr*payoff-(1-wr) 退化为 E ≡ payoff，
        "100% 胜率 + 非正赔率"的零亏损假象逃逸淘汰。"""
    if pop is None:
        pop = load()
    try:
        import template_breaker
        banned = template_breaker.banned_templates()
    except Exception as _exc:  # noqa: BLE001 铁律 10：静默退化同罪 ⇒ 必须可见 + fail-closed
        logging.getLogger(__name__).warning("熔断集不可读(%s)：按全部内置模板已熔断处理，生成面不得放宽", _exc); banned = set(TEMPLATES)

    # 标的宇宙判据（2026-09-18 U 项）：由硬编码 "BTCUSDT" 改为读单一真源 agent/universe.py。
    # 用 legal_symbols()（并集、与时间无关）而**不是** active_symbols()（点时桶）——
    # 本函数问的是"这个标的是否曾属宇宙"，用点时桶会把历史桶里的标的误杀。
    # FIXED 模式下 legal_symbols() == {"BTCUSDT"} ⇒ 与改动前逐处等价。
    legal = set(universe.legal_symbols())

    survivors = []
    for e in pop:
        spec = e.get("spec", {})
        sym = spec.get("symbol")
        key = e.get("key", "")
        # 1. 标的必须属于标的宇宙（2026-09-18 U 项：改读 universe 单一真源，取代硬编码 "BTCUSDT"）
        if sym not in legal or "PEPE" in key or "WIF" in key:
            continue
        tpl = spec.get("template", "")
        # 2. 过滤已熔断模板
        if tpl in banned or any(b in key for b in banned):
            continue
        # 5. D-003 硬边界（可选）：单因子残留一律清除
        if require_factor_combo and tpl != "factor_combo":
            continue
        m = e.get("metrics", {})
        # 3/4. 僵尸与负期望过滤 —— **IS 口径**（2026-09-12 对抗审查修正）。
        # 原实现读 full 窗 trades/win_rate/net_expected_payoff，作者理由
        # "本函数是清理逻辑、非搜索目标函数"**不成立**：实测构造一个 IS 全绿
        # (fitness=2.1252) 但 full 窗 trades=5/wr=0.9 的候选，会被本函数淘汰、
        # 存活 0 条。淘汰决定改变存活集 = 反向塑造搜索梯度，与 P1 同源
        # （full 物理上含 OOS 留出集）。凡影响"谁能活到下一轮"的判据都只能用 IS 证据。
        tr = m.get("is_trades")
        wr = m.get("is_win_rate")
        # IS 证据缺失 → 不淘汰（存疑留待 _refresh_is_metrics 补测），
        # 绝不用被 full 窗口做生死判决。
        if tr is None or wr is None:
            survivors.append(e)
            continue
        tr = float(tr or 0)
        wr = float(wr or 0)
        # 畸形值防护（2026-09-12 红队审查）：
        #   胜率物理上域于 [0,1]；>1 属数据损坏/口径错位，不得当作"高胜率"采信。
        #   原先无上限校验，实测 wr=1.5 的条目被当证据充足放行（fitness 侧
        #   min(wr,1.0) 有夹紧，此处漏做 → 两处口径不一致）。
        #   0 笔交易不是"证据充足"而是"无样本"：tr<=0 直接按僵尸处理。
        if tr <= 0:
            continue
        if wr > 1.0 or wr < 0.0:
            continue
        # 3. 过滤 N < 10 且声称胜率 >= 80% 的假高胜率僵尸（IS 口径）
        if tr < 10 and wr >= 0.8:
            continue
        # 4. 过滤负期望条目 (E < 0)（IS 口径）
        # 降级链走单一真源 realized_payoff()，消除内联重复导致的漂移。
        # ⚠️ 口径重映射（2026-09-12 二次对抗审查修正）：realized_payoff() 本身
        #   口径无关——它按**传入 dict 的裸字段名**取值，由调用方负责把 IS 字段
        #   映射成裸名（既有范式见本文件 _expectancy_factor 与 evolve.py 门禁 4b）。
        #   此处原传裸 ，其键为 full 口径（payoff_ratio/avg_win/avg_loss/
        #   profit_factor），导致 IS 条目被判"证据不足"→ payoff=None → 落到
        #   e_ret = wr*0-(1-wr) = -(1-wr) < 0 → **把 IS 全绿候选误杀**；实测：
        #   is_trades=300/is_win_rate=0.45 的健康条目被淘汰。故改为显式 IS 重映射。
        payoff = realized_payoff({
            "payoff_ratio": m.get("is_payoff_ratio"),
            "avg_win": m.get("is_avg_win"),
            "avg_loss": m.get("is_avg_loss"),
            "profit_factor": m.get("is_profit_factor"),
            "win_rate": wr if wr else None,
        })
        _nep = m.get("is_net_expected_payoff")
        if payoff is None:
            # 赔率三源皆不可用：若回测已直接给出 E（is_net_expected_payoff），采信；
            # 否则 IS 证据不足以判定生死 → 不淘汰（存疑留待 _refresh_is_metrics 补测）。
            if _nep is None:
                survivors.append(e)
                continue
            payoff = 0.0
        if payoff <= 0.0 and _nep is not None:
            e_ret = float(_nep)
        elif wr >= 1.0:
            # 胜率 =100% 边界（2026-09-12 红队审查发现）：
            # E = wr*payoff - (1-wr)，当 wr=1.0 时退化为 E ≡ payoff，
            # 后项恒 0，负赔率无法产生负 E —— 实测
            # {is_win_rate:1.0, is_payoff_ratio:-1.0} 因 E=0.0 逃逸淘汰
            # （realized_payoff 把负赔率降级为 0.0，再乘 1.0 得 0.0）。
            # 赔率 <=0 而胜率声称 100% 是零亏损假象的典型签名，直接淘汰。
            if payoff <= 0.0:
                continue
            e_ret = payoff
        else:
            e_ret = wr * payoff - (1.0 - wr)
        if e_ret < 0.0:
            continue
        survivors.append(e)

    recompute_fitness(survivors)
    return survivors


# ---- R2：超龄负 OOS 僵尸候选清理（与 fitness() IS-only 严格隔离）----
ZOMBIE_MIN_AGE = 30        # 未通过终审的候选至少存活 30 轮才触发 OOS 僵尸判定
ZOMBIE_EXTREME_AGE = 100   # 极超龄（>=100 轮）的宽容兜底阈值（捕获如 cyc=1779 类温和负 OOS 老僵尸）


def _is_oos_zombie(entry, current_cycle, min_age=ZOMBIE_MIN_AGE, extreme_age=ZOMBIE_EXTREME_AGE):
    """判定未验证候选是否为超龄负 OOS 僵尸（不在 fitness() 调用链内）。"""
    if current_cycle is None or not isinstance(entry, dict):
        return False
    if entry.get("status") == "validated":
        return False
    birth = entry.get("cycle")
    if birth is None:
        return False
    try:
        age = int(current_cycle) - int(birth)
    except (TypeError, ValueError):
        return False
    if age < min_age:
        return False
    m = entry.get("metrics") or {}
    oos_s = m.get("oos_sharpe")
    oos_ret = m.get("oos_total_return")
    oos_pf = m.get("oos_profit_factor")
    if oos_s is None and oos_ret is None and oos_pf is None:
        return False
    try:
        severe = (
            (oos_s is not None and float(oos_s) <= -0.5)
            or (oos_ret is not None and float(oos_ret) <= -0.15)
            or (oos_pf is not None and float(oos_pf) < 0.80)
        )
    except (TypeError, ValueError):
        return False
    if severe:
        return True
    if age >= extreme_age:
        try:
            neg_s = (oos_s is not None and float(oos_s) < 0.0)
            neg_r = (oos_ret is not None and float(oos_ret) < 0.0)
            if neg_s and neg_r:
                return True
        except (TypeError, ValueError):
            return False
    return False


def evict_oos_zombies(cands, current_cycle=None, min_age=ZOMBIE_MIN_AGE, extreme_age=ZOMBIE_EXTREME_AGE):
    """在种群维护/选择阶段驱逐超龄严重负 OOS 僵尸候选，避免挤占健康正 OOS 候选槽位。"""
    if not cands or current_cycle is None:
        return list(cands or [])
    survivors = [
        e for e in cands
        if not _is_oos_zombie(e, current_cycle, min_age=min_age, extreme_age=extreme_age)
    ]
    if not survivors:
        return list(cands)
    evicted = len(cands) - len(survivors)
    if evicted > 0:
        logging.getLogger(__name__).info(
            "[POP-ZOMBIE-EVICT] cycle=%s evicted=%d kept=%d",
            current_cycle, evicted, len(survivors),
        )
    return survivors
