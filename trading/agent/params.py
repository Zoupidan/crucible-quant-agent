"""参数空间定义 + 归一化 + 邻域生成器（自进化优化器的共享地基）。

每个模板有明确的参数边界（BOUNDS），据此：
- normalize: 把任意参数钳位到合法域并整型化
- neighborhood: 在基准参数 ±邻域生成系统性的穷举变体（优化节点用）
- mutate: 种群遗传变异（进化节点用）
"""
import itertools
import json
import random

import factor_combo

# 多因子假设族集合（D-091）。**单一真源在 factor_combo**，此处只做别名——
# 全仓禁止再写第二份字面量（D-090：判据只能有一份实现）。
# factor_combo 只依赖标准库，故此处顶层导入无循环依赖、无副作用。
MULTIFACTOR_TEMPLATES = factor_combo.MULTIFACTOR_TEMPLATES
VALID_EVENT_GATES = set(factor_combo.VALID_EVENT_GATES)

# 各族 `score_threshold` 的上界（_normalize_factor_combo / neighborhood / mutate 共用）。
# 依据不是口味，是**可达性**：阈值超出该族分数的取值范围 ⇒ 恒不触发 ⇒ 零信号 ⇒
# 必然被 E1 零激活杀掉，整个族的预算白烧。
#   factor_combo    : z 分数 winsorize 到 [-3,3]，对称阈值 0.05~3.0 全域可达。
#   factor_rank     : 秩线性映射到 [-1,1] ⇒ 上界必须 ≤1.0。
#   factor_consensus: 分数与 factor_combo 逐字相同 ⇒ 同为 3.0。
THRESHOLD_HI = {"factor_combo": 3.0, "factor_rank": 1.0, "factor_consensus": 3.0}


def _th_hi(template):
    """按族取阈值上界；未知多因子族保守取 1.0（宁可族被剪掉，也不要静默零信号）。"""
    try:
        return THRESHOLD_HI[template]
    except KeyError:
        return 1.0

BOUNDS = {
    "sma_cross": [("fast", 2, 60, True), ("slow", 5, 200, True)],
    "ema_cross": [("fast", 2, 60, True), ("slow", 5, 200, True)],
    "rsi_reversion": [("period", 2, 30, True), ("oversold", 5, 40, True),
                      ("exit_level", 40, 80, True)],
    "bollinger_breakout": [("n", 10, 100, True), ("k", 1.0, 3.0, False)],
    "momentum": [("lookback", 5, 120, True), ("threshold", -0.2, 0.2, False)],
    "rotation": [("top_k", 2, 10, True), ("lookback", 30, 180, True),
                 ("rebal", 3, 14, True), ("short_k", 0, 5, True),
                 ("lev_long", 1.0, 2.0, False)],
    # c529 新结构：流动性扫荡/订单流失衡/冰山单检测
    "liquidity_grab": [("sweep_lookback", 10, 50, True),
                       ("confirm_pct", 0.1, 1.0, False),
                       ("vol_mult", 1.0, 3.0, False)],
    "orderflow_imbalance": [("vol_spike_lookback", 10, 50, True),
                            ("vol_spike_mult", 1.0, 3.0, False),
                            ("dir_lookback", 5, 30, True),
                            ("min_dir_ratio", 0.5, 0.8, False)],
    "iceberg_detection": [("lookback", 15, 60, True),
                          ("price_bins", 10, 40, True),
                          ("absorb_ratio", 0.3, 0.9, False),
                          ("min_cluster", 2, 6, True)],
    # combo（结构级组合）：gate=主信号, filter=过滤门；子信号沿用各自 BOUNDS
    # D-083 资金费率拥挤度：唯**一**滞后的 8h 结算周期数（int）。
    # 只给 1 个参数是刻意的 —— 见宪法 D-083：新增可搜索维度会抬高
    # `expected_max_sr = σ·√(2 ln N)`，而本因子的价值在**它被接进来**，
    # 不在它的超参被搜得更细。z-score 由 factor_combo 下游既有
    # `synthesize_continuous_score(z_window=…)` 统一做，此处不重复造。
    "funding_crowding": [("lag_periods", 1, 6, True)],
    "funding_momentum": [("fast_periods", 1, 6, True), ("slow_periods", 6, 30, True)],
    "session_open_drift": [("session_utc", 0, 23, True), ("window_hours", 1, 6, True), ("lookback", 3, 24, True)],
    "btc_lead_lag": [("lookback", 2, 24, True), ("lag_bars", 1, 6, True)],
    "pair_spread_zscore": [("lookback", 12, 96, True)],
    "oi_price_divergence": [("lookback", 4, 48, True)],
    "basis_mean_reversion": [("lookback", 6, 48, True)],
    "combo": [],
    # factor_combo（多因子组合中台）：嵌套因子列表 + 权重 + 门禁 + 阈值
    "factor_combo": [],
}

# combo 允许作为主信号/过滤门的模板（不含 combo 自身与 rotation，防无限嵌套）
COMBO_COMPONENTS = ["sma_cross", "ema_cross", "rsi_reversion",
                    "bollinger_breakout", "momentum",
                    "liquidity_grab", "orderflow_imbalance", "iceberg_detection",
                    # D-083 / D-143 / D-145：非 OHLCV 与高阶结构因子
                    "funding_crowding", "funding_momentum",
                    "session_open_drift", "btc_lead_lag",
                    "pair_spread_zscore", "oi_price_divergence", "basis_mean_reversion"]

# v5.0 §2.2.2（D-135，陷阱#2）：可选出场键白名单扩容——ATR 自适应出场 +
# 追踪激活缓冲 + 入场确认。旧表仅 tp/sl/trail 三键 ⇒ challenge/optimize 生成的
# sl_atr/tp_atr/trail_atr/trail_act/confirm_pct/confirm_max_wait 一过 normalize()
# 即被静默删光，ATR 升级形同虚设。值 = (下界, 上界, 类型)；float 夹到 4 位小数，
# int 转整型（_clamp 既有口径）。tp 下界 0.005→0.01 对齐规格书契约。
OPTIONAL_BOUNDS = {
    "tp":                 (0.01,   0.20,  float),
    "sl":                 (0.005,  0.15,  float),
    "trail":              (0.012,  0.10,  float),
    "trail_act":          (0.003,  0.20,  float),
    "sl_atr":             (0.50,   6.00,  float),
    "tp_atr":             (1.00,  18.00,  float),
    "trail_atr":          (0.50,   8.00,  float),
    "breakeven_r":        (0.0,    3.0,   float),
    "ignore_signal_exit": (0,      1,     int),
    "max_hold_bars":      (0,      168,   int),
    "confirm_pct":        (0.0005, 0.03,  float),
    "confirm_max_wait":   (1,      12,    int),
}
# 内部遍历视图（与旧 4 元组表同构 (name, lo, hi, is_int)）：本模块全部循环点
# 改走它，避免对 dict 直接解包；键序 = 表序，距离/变异/交叉行为逐字不变。
_OPTIONAL_ITEMS = tuple((k, lo, hi, t is int)
                        for k, (lo, hi, t) in OPTIONAL_BOUNDS.items())

def _clamp(v, lo, hi, is_int):
    try:
        v = float(v)
    except (TypeError, ValueError):
        v = (lo + hi) / 2
    v = max(lo, min(hi, v))
    return int(round(v)) if is_int else round(v, 4)

def _mutate_scalar(val, lo, hi, is_int, rng=None, prob_macro=0.20, alpha=1.5):
    """柯西-莱维长尾大突变 + 高斯局域微调算子 (20% 莱维长跳跃, 80% 高斯微调)"""
    rng = rng or random.Random()
    span = float(hi - lo)
    if rng.random() < prob_macro:
        # 莱维/柯西长尾大突变：跳出局部鞍点 (Mantegna / normal ratio, alpha=1.5, step clamped to [-3, 3])
        u = rng.gauss(0, 1.0)
        v = abs(rng.gauss(0, 1.0))
        step = u / (max(v, 1e-6) ** (1.0 / alpha))
        step = max(-3.0, min(3.0, step))
        new_val = val + span * 0.35 * step
    else:
        # 常规高斯局域微扰 (std = span * 0.08)
        new_val = val + rng.gauss(0, span * 0.08)
    return _clamp(new_val, lo, hi, is_int)

def _normalize_component(comp, default_tpl="ema_cross"):
    if not isinstance(comp, dict):
        return None
    tpl = comp.get("template")
    # 内置模板必须位于 COMBO_COMPONENTS；D-012 已注册插件也可作为 combo 组件。
    if tpl not in COMBO_COMPONENTS:
        try:
            import signal_sandbox
            if not signal_sandbox.known(tpl):
                return None
        except Exception:  # noqa: BLE001 —— 注册表不可读时按未知模板处理
            return None
    return {"template": tpl, "params": normalize(tpl, comp.get("params", {}))}



def _bounds_for(template):
    """边界解析：BOUNDS 优先；自定义插件信号（D-012）从注册表 schema 取同构边界。
    未知模板返回 []（normalize 产出空参数自然失效，不抛错）。"""
    if template in BOUNDS:
        return BOUNDS[template]
    try:
        import signal_sandbox
        sb = signal_sandbox.schema_bounds(template)
        if sb:
            return sb
    except Exception:  # noqa: BLE001 —— 注册表不可读时按未知模板处理
        pass
    return []

def _normalize_factor_combo(p, family="factor_combo"):
    """多因子假设族的参数归一化（D-091：family 决定族特有的键与阈值上界）。

    白名单语义（只输出本函数显式放进 `out` 的键）——所以族特有参数
    `consensus_q` **只对 factor_consensus 输出**：给 factor_combo 也塞这个键
    会改变既有种群的 jsonable_key / niche_key / 距离，等于偷偷改了旧族的定义。
    """
    raw_factors = p.get("factors")
    if not isinstance(raw_factors, list) or not raw_factors:
        return {}
    
    norm_factors = []
    for item in raw_factors:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("template") or "")
        if not name:
            continue
        weight = abs(float(item.get("weight", 1.0)))
        direction = 1 if int(item.get("direction", 1)) >= 0 else -1
        sub_p = item.get("params") or {}
        norm_sub_p = normalize(name, sub_p) if (_bounds_for(name) or name in BOUNDS) else dict(sub_p)
        norm_factors.append({
            "name": name,
            "weight": weight,
            "direction": direction,
            "params": norm_sub_p
        })
    
    if not norm_factors:
        return {}
    
    # L1 weight normalization: sum(|w_i|) == 1.0
    total_w = sum(f["weight"] for f in norm_factors)
    k = len(norm_factors)
    if total_w > 1e-8:
        for f in norm_factors:
            f["weight"] = round(f["weight"] / total_w, 4)
    else:
        for f in norm_factors:
            f["weight"] = round(1.0 / k, 4)
    
    diff = round(1.0 - sum(f["weight"] for f in norm_factors), 4)
    if abs(diff) > 1e-8:
        norm_factors[-1]["weight"] = round(norm_factors[-1]["weight"] + diff, 4)

    out = {"factors": norm_factors}

    # method
    method = str(p.get("method") or "weighted_score").lower()
    out["method"] = "voting" if method == "voting" else "weighted_score"

    # score_threshold
    thresh = float(p.get("score_threshold") or p.get("threshold") or 0.5)
    out["score_threshold"] = _clamp(thresh, 0.05, _th_hi(family), is_int=False)

    # consensus_q（D-091，仅 factor_consensus）：合取分位上限。
    # 上界刻意**不含 1.0 以上的余量**、下界留 0.05：q=1.0 是本族与 factor_combo
    # **逐 bar 恒等**的可证伪退化角（rolling_rank 最大值 ≤ 1.0），归一化不得禁止它，
    # 否则那条"退化角等价性"就没法在生产配置里被搜索到，也就无法被证伪。
    if family == "factor_consensus":
        out["consensus_q"] = _clamp(p.get("consensus_q", 0.5), 0.05, 1.0, is_int=False)

    # quorum (for voting)
    if "quorum" in p:
        out["quorum"] = _clamp(p["quorum"], 0.1, 1.0, is_int=False)

    # state_gate
    valid_gates = {"vol_squeeze", "vol_expand", "trend_up", "trend_down"}
    state_gate = p.get("state_gate")
    if state_gate in valid_gates:
        out["state_gate"] = state_gate
    else:
        out["state_gate"] = None

    # event_gate (opt-in: omit key completely when absent or None/invalid so legacy hashes stay unchanged)
    event_gate = p.get("event_gate")
    if isinstance(event_gate, str) and event_gate in VALID_EVENT_GATES:
        out["event_gate"] = event_gate

    # risk_filters
    if isinstance(p.get("risk_filters"), dict):
        rf = {}
        for k_rf in ("max_spread", "min_vol", "max_vol", "max_dd", "vol_window", "dd_window"):
            if k_rf in p["risk_filters"]:
                rf[k_rf] = float(p["risk_filters"][k_rf])
        if rf:
            out["risk_filters"] = rf

    # direction_mode
    dm = str(p.get("direction_mode") or "dual").lower()
    out["direction_mode"] = dm if dm in ("dual", "long", "short") else "dual"

    # Optional exit bounds
    for opt_name, lo, hi, is_int in _OPTIONAL_ITEMS:
        if opt_name in p:
            out[opt_name] = _clamp(p[opt_name], lo, hi, is_int)

    return out


def normalize(template, params):
    p = dict(params or {})
    out = {}
    if template in MULTIFACTOR_TEMPLATES:
        return _normalize_factor_combo(p, template)
    if template == "combo":
        gate = _normalize_component(p.get("gate"), "ema_cross")
        if gate is None:
            return {}   # combo 至少需要一个合法主信号，否则视为无效
        out["gate"] = gate
        filt = _normalize_component(p.get("filter"), "rsi_reversion")
        if filt is not None:
            out["filter"] = filt
        for opt_name, lo, hi, is_int in _OPTIONAL_ITEMS:
            if opt_name in p:
                out[opt_name] = _clamp(p[opt_name], lo, hi, is_int)
        return out
    for name, lo, hi, is_int in _bounds_for(template):
        out[name] = _clamp(p.get(name, (lo + hi) / 2), lo, hi, is_int)
    for opt_name, lo, hi, is_int in _OPTIONAL_ITEMS:
        if opt_name in p:
            out[opt_name] = _clamp(p[opt_name], lo, hi, is_int)
    # 交叉类模板的语义约束
    if template in ("sma_cross", "ema_cross") and out.get("fast", 0) >= out.get("slow", 1):
        out["slow"] = min(BOUNDS[template][1][2], int(out["fast"] * 2.5))
    if template == "rsi_reversion" and out.get("oversold", 0) >= out.get("exit_level", 100):
        out["exit_level"] = min(80, out["oversold"] + 15)
    return out


def _neighborhood_factor_combo(base, step_frac=6, family="factor_combo"):
    base_n = normalize(family, base)
    if not base_n.get("factors"):
        return []

    th_hi = _th_hi(family)
    results = [base_n]
    factors = base_n["factors"]
    k = len(factors)

    # 1. 因子权重成对与单维微调
    if k >= 2:
        for i in range(k):
            for j in range(k):
                if i != j:
                    for delta in (0.1, 0.2):
                        new_f = [dict(f, params=dict(f["params"])) for f in factors]
                        new_f[i]["weight"] = max(0.05, new_f[i]["weight"] + delta)
                        new_f[j]["weight"] = max(0.05, new_f[j]["weight"] - delta)
                        cand = dict(base_n, factors=new_f)
                        results.append(normalize(family, cand))

    # 2. 得分阈值微调（上界按族，见 _th_hi）
    st = base_n["score_threshold"]
    # 2026-10-26：阈值邻域**步长太窄**是本项目搜索面的真实瓶颈。
    # 实测（276 个候选）：score_threshold 有 74% 落在 0.65、上限只到 0.70；
    # 而手工搜索证明该族可用区在 0.9~1.2（ETH thr=1.08 是唯一三段全正的解）。
    # ±0.2 的步长从 0.65 走到 1.05 需要连跳三代且每代都要本地变好 ⇒ 结构性不可达。
    # 故补两级大跳（±0.4 / ±0.8）：纯加候选，不改既有 ±0.1/±0.2 的行为。
    for delta in (-0.8, -0.4, -0.2, -0.1, 0.1, 0.2, 0.4, 0.8):
        cand = dict(base_n, score_threshold=_clamp(st + delta, 0.05, th_hi, False))
        results.append(normalize(family, cand))

    # 2b. consensus_q 微调（D-091，仅 factor_consensus 族有这一维）
    if family == "factor_consensus":
        cq = float(base_n.get("consensus_q", 0.5))
        for delta in (-0.2, -0.1, 0.1, 0.2):
            results.append(normalize(family, dict(base_n, consensus_q=_clamp(cq + delta, 0.05, 1.0, False))))

    # 3. 子因子参数邻域
    for idx, f in enumerate(factors):
        sub_neighs = neighborhood(f["name"], f["params"], step_frac=step_frac)
        for sn in sub_neighs[:4]:
            new_f = [dict(item, params=dict(item["params"])) for item in factors]
            new_f[idx]["params"] = sn
            cand = dict(base_n, factors=new_f)
            results.append(normalize(family, cand))

    # 4. 市场状态门禁探索
    for gate in ("vol_squeeze", "vol_expand", "trend_up", "trend_down", None):
        if gate != base_n.get("state_gate"):
            cand = dict(base_n, state_gate=gate)
            results.append(normalize(family, cand))

    # 5. 组合机制探索 (weighted_score vs voting)
    alt_method = "voting" if base_n.get("method") == "weighted_score" else "weighted_score"
    cand = dict(base_n, method=alt_method)
    results.append(normalize(family, cand))

    # 6. 出场参数邻域
    for opt_name, lo, hi, is_int in _OPTIONAL_ITEMS:
        if opt_name in base_n:
            step = (hi - lo) / step_frac
            for s in (step, -step):
                cand = dict(base_n)
                cand[opt_name] = _clamp(base_n[opt_name] + s, lo, hi, is_int)
                results.append(normalize(family, cand))

    seen, uniq = set(), []
    for p_cand in results:
        key = jsonable_key(p_cand)
        if key not in seen:
            seen.add(key)
            uniq.append(p_cand)
    return uniq


def neighborhood(template, base, step_frac=6):
    """在基准参数 ±邻域生成穷举变体（每维独立 ±1 步 + 关键对组合）。"""
    if template in MULTIFACTOR_TEMPLATES:
        return _neighborhood_factor_combo(base, step_frac=step_frac, family=template)
    base = normalize(template, base)
    bounds = _bounds_for(template)
    if not bounds:
        return []
    dims = []
    for name, lo, hi, is_int in bounds:
        step = (hi - lo) / step_frac
        vals = {base[name]}
        vals.add(_clamp(base[name] + step, lo, hi, is_int))
        vals.add(_clamp(base[name] - step, lo, hi, is_int))
        dims.append(sorted(vals))
    out = []
    for combo in itertools.product(*dims):
        p = dict(zip((b[0] for b in bounds), combo))
        out.append(normalize(template, p))
    # 去重 + 语义约束后可能重复
    seen, uniq = set(), []
    for p in out:
        key = jsonable_key(p)
        if key not in seen:
            seen.add(key)
            uniq.append(p)
    return uniq

def mutate(template, base, rng=None, n=1):
    """遗传变异：随机扰动 1~2 个参数（支持柯西-莱维长尾大跳跃与高斯微调）。combo 变异子信号参数或结构重组。"""
    rng = rng or random.Random()
    if template in MULTIFACTOR_TEMPLATES:
        base = normalize(template, base)
        if not base.get("factors"):
            return []
        th_hi = _th_hi(template)
        out = []
        for _ in range(n):
            c = {
                "factors": [{"name": f["name"], "weight": f["weight"], "direction": f["direction"], "params": dict(f["params"])} for f in base["factors"]],
                "method": base.get("method", "weighted_score"),
                "score_threshold": base.get("score_threshold", 0.5),
                "state_gate": base.get("state_gate"),
                "direction_mode": base.get("direction_mode", "dual"),
            }
            if template == "factor_consensus":
                c["consensus_q"] = base.get("consensus_q", 0.5)
            if "event_gate" in base:
                c["event_gate"] = base["event_gate"]
            for opt_name, _, _, _ in _OPTIONAL_ITEMS:
                if opt_name in base:
                    c[opt_name] = base[opt_name]
            if "risk_filters" in base:
                c["risk_filters"] = dict(base["risk_filters"])

            r = rng.random()
            k = len(c["factors"])
            if r < 0.40 and k > 0:
                # 变异子因子参数
                idx = rng.randrange(k)
                sub_name = c["factors"][idx]["name"]
                sub_m = mutate(sub_name, c["factors"][idx]["params"], rng=rng, n=1)
                if sub_m:
                    c["factors"][idx]["params"] = sub_m[0]
            elif r < 0.70 and k >= 2:
                # 变异权重
                i1, i2 = rng.sample(range(k), 2)
                shift = rng.uniform(0.05, 0.25)
                c["factors"][i1]["weight"] = max(0.05, c["factors"][i1]["weight"] + shift)
                c["factors"][i2]["weight"] = max(0.05, c["factors"][i2]["weight"] - shift)
            elif r < 0.85:
                # 变异得分阈值（上界按族）
                c["score_threshold"] = _mutate_scalar(c["score_threshold"], 0.05, th_hi, False, rng=rng)
            elif r < 0.95:
                # 变异状态门禁
                gates = ["vol_squeeze", "vol_expand", "trend_up", "trend_down", None]
                c["state_gate"] = rng.choice(gates)
            else:
                # 翻转子因子先验方向
                idx = rng.randrange(k)
                c["factors"][idx]["direction"] = -1 if c["factors"][idx]["direction"] == 1 else 1

            for opt_name, lo, hi, is_int in _OPTIONAL_ITEMS:
                if opt_name in c and rng.random() < 0.5:
                    c[opt_name] = _mutate_scalar(c[opt_name], lo, hi, is_int, rng=rng)

            norm_m = normalize(template, c)
            if norm_m:
                out.append(norm_m)
        return out
    if template == "combo":
        base = normalize("combo", base)
        if not base.get("gate"):
            return []
        out = []
        for _ in range(n):
            c = {"gate": {"template": base["gate"]["template"],
                          "params": dict(base["gate"]["params"])}}
            if base.get("filter"):
                c["filter"] = {"template": base["filter"]["template"],
                               "params": dict(base["filter"]["params"])}
            for opt_name, _, _, _ in _OPTIONAL_ITEMS:
                if opt_name in base:
                    c[opt_name] = base[opt_name]
            # 随机选一个子信号变异，或互换 gate/filter 结构（结构合成探索）
            r = rng.random()
            if r < 0.6 and base.get("filter"):
                comp_tpl = base["filter"]["template"]
                c["filter"]["params"] = mutate(comp_tpl, base["filter"]["params"], rng=rng, n=1)[0]
            elif r < 0.85:
                comp_tpl = base["gate"]["template"]
                c["gate"]["params"] = mutate(comp_tpl, base["gate"]["params"], rng=rng, n=1)[0]
            else:
                # 结构互换：filter 变 gate，gate 变 filter（组合视角交换）
                if base.get("filter") and base["filter"]["template"] in COMBO_COMPONENTS:
                    c["gate"], c["filter"] = c.get("filter"), c.get("gate")
            # 随机变异出场参数
            for opt_name, lo, hi, is_int in _OPTIONAL_ITEMS:
                if opt_name in c and rng.random() < 0.5:
                    c[opt_name] = _mutate_scalar(c[opt_name], lo, hi, is_int, rng=rng)
            out.append(normalize("combo", c))
        return [x for x in out if x]
    bounds = _bounds_for(template)
    if not bounds:
        return []
    base = normalize(template, base)
    out = []
    for _ in range(n):
        p = dict(base)
        for name, lo, hi, is_int in rng.sample(bounds, k=rng.randint(1, min(2, len(bounds)))):
            val = p.get(name, (lo + hi) / 2)
            p[name] = _mutate_scalar(val, lo, hi, is_int, rng=rng)
        for opt_name, lo, hi, is_int in _OPTIONAL_ITEMS:
            if opt_name in p and rng.random() < 0.5:
                p[opt_name] = _mutate_scalar(p[opt_name], lo, hi, is_int, rng=rng)
        out.append(normalize(template, p))
    return out


# ═══════════════════════════════════════════════════════════════════════════
# D-071：稳健性检验专用的**真局部**扰动算子
# ═══════════════════════════════════════════════════════════════════════════
# 为什么要单独加这个函数（生产实测，2026-09-28）：
#
#   `mutate` 是**探索算子**，不是局部探针。两者被混用，导致
#   `control.py` 的"±15% 刀锋检验"实际上在做别的事：
#     ① `_mutate_scalar` 按参数域全幅 `span` 变异，不是按当前值；
#        20% 概率的莱维长跳可达 `span*0.35*3` = **整个参数域的 105%**。
#     ② `factor_combo` 分支**无条件注入 `direction_mode`，默认 "dual"**
#        （本文件 `mutate` 内 `"direction_mode": base.get("direction_mode","dual")`）
#        ⇒ 单向/未指定的候选，100% 的邻点被切成**双向交易**。这是策略性质变更，
#        不是参数微扰。
#     ③ 空 `params: {}` 的因子会被**物化出显式默认参数**（`{} → {"lb":35,...}`）。
#
#   生产实测（72 次真实回测，6 高 IS + 6 低 IS 候选，各 6 邻点）：
#     保留率（邻点 fitness / base fitness）中位数
#       真 ±15%（本函数）        高IS **1.0248**  低IS **0.9828**  ≥50% 占比 67~100%
#       现有 mutate              高IS  0.1181    低IS  0.0767   ≥50% 占比 **0%**
#     ⇒ 候选**并不刀锋**；98% 的 `overfit` 判定是扰动过猛造成的伪影。
#     另有天然对照：某条 existing 邻点数值参数变化中位 0%，保留率仍 0.0011
#     —— 掉 1000 倍**只因多了 `direction_mode` 一个键**，因果链闭合。
#
# 本函数契约（与 `mutate` 的根本区别）：
#   · 只按**当前值的相对幅度** `value * (1 ± rel)` 扰动**数值叶子**；
#   · **不新增、不删除任何键**；不碰字符串 / 布尔 / None；
#   · 不改结构、不改模式（`direction_mode` 原样保留，缺失就仍然缺失）。
def _perturb_numeric_leaves(obj, rel, rng, skip_abs_below=1e-9):
    """就地递归扰动所有数值叶子；键集合与结构完全不变。

    ⚠️ **只有取值真的变了才返回 changed=True**（D-071 修 bug）。
    否则像 `direction: 1` 这种**类别型整数**（扰动 ±15% 后 round 回来还是 1）
    会被算成"已扰动"，从而让 `control.run` 产出 6 个**与候选完全相同**的
    副本当邻点 —— 那等于把稳健性检验静默变成"恒通过"。比原缺陷更隐蔽。
    """
    changed = False
    if isinstance(obj, dict):
        for k in list(obj.keys()):
            v = obj[k]
            if isinstance(v, bool) or v is None:
                continue                      # 布尔/None 是开关，不是连续参数
            if isinstance(v, (int, float)):
                fv = float(v)
                if abs(fv) < skip_abs_below:
                    continue                  # 0 附近无相对幅度可言，保持原值
                nv = fv * (1.0 + rng.uniform(-rel, rel))
                nv = max(1, int(round(nv))) if isinstance(v, int) else round(nv, 6)
                if nv != v:                   # ← D-071：没变就不算扰动
                    obj[k] = nv
                    changed = True
            elif isinstance(v, dict):
                changed = _perturb_numeric_leaves(v, rel, rng, skip_abs_below) or changed
            elif isinstance(v, list):
                for it in v:
                    if isinstance(it, (dict, list)):
                        changed = _perturb_numeric_leaves(it, rel, rng, skip_abs_below) or changed
    return changed


def perturb_numeric(template, base, n=6, rel=0.15, seed=None):
    """真 ±rel 有界数值扰动，**专供稳健性/刀锋检验**（control 节点、孤岛检验）。

    与 `mutate` 的分工：
      · `mutate`         = 探索（在参数域里跳，找新点），**不可用于测是否刀锋**；
      · `perturb_numeric` = 检验（在基准点周围做有界微扰，测是否刀锋）。

    参数
      template  仅用于签名兼容与 normalize 兜底；本函数**不改变结构**，
                故不依赖 BOUNDS（BOUNDS 对 factor_combo 本就为空）。
      base      基准参数（深拷贝后再扰动，不改调用方对象）。
      n         邻点个数。
      rel       相对扰动幅度，默认 0.15（= ±15%）。
      seed      随机种子；给定则结果可复现（测试与审计用）。
    """
    rng = random.Random(seed) if seed is not None else random.Random()
    out = []
    for _ in range(max(0, int(n))):
        p = json.loads(json.dumps(base)) if _jsonable(base) else _deepcopy(base)
        if not _perturb_numeric_leaves(p, float(rel), rng):
            continue                          # 无数值叶子可扰 ⇒ 不产出假邻点
        out.append(p)
    return out


def _jsonable(o):
    try:
        json.dumps(o)
        return True
    except (TypeError, ValueError):
        return False


def _deepcopy(o):
    if isinstance(o, dict):
        return {k: _deepcopy(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_deepcopy(v) for v in o]
    return o


def numeric_distance(a, b):
    """两个参数集的**归一化数值距离**（L1 / 共有数值叶子数）。

    供"同批候选里哪些才算真邻点"判定使用（D-071 修 `_verify_island_stability`）：
    只有键集合一致、且距离 <= `max_dist` 的候选，才算基准点的参数邻点。
    """
    fa, fb = _numeric_leaves(a), _numeric_leaves(b)
    if not fa or not fb:
        return None
    if set(fa) != set(fb):
        return None                           # 键集合不同 ⇒ 结构不同 ⇒ 不是邻点
    tot = 0.0
    for k, va in fa.items():
        vb = fb[k]
        den = max(abs(va), abs(vb), 1e-9)
        tot += abs(va - vb) / den
    return tot / len(fa)


def _numeric_leaves(o, pre=""):
    out = {}
    if isinstance(o, dict):
        for k, v in o.items():
            key = pre + str(k)
            if isinstance(v, bool) or v is None:
                continue
            if isinstance(v, (int, float)):
                out[key] = float(v)
            else:
                out.update(_numeric_leaves(v, key + "."))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out["%s[%d]" % (pre, i)] = float(v)
            else:
                out.update(_numeric_leaves(v, "%s[%d]." % (pre, i)))
    return out


def blx_alpha_crossover(template, p1, p2, alpha=0.5, rng=None):
    """BLX-alpha 连续参数区间混合交叉重组算子 (alpha=0.5)。
    子代参数探索区间: [c_min - alpha*d, c_max + alpha*d]
    """
    rng = rng or random.Random()
    p1_n = normalize(template, p1)
    p2_n = normalize(template, p2)

    if template in MULTIFACTOR_TEMPLATES:
        f1_map = {f["name"]: f for f in p1_n.get("factors", [])}
        f2_map = {f["name"]: f for f in p2_n.get("factors", [])}
        all_names = list(dict.fromkeys(list(f1_map.keys()) + list(f2_map.keys())))
        
        child_factors = []
        for name in all_names:
            in1 = name in f1_map
            in2 = name in f2_map
            if in1 and in2:
                f1, f2 = f1_map[name], f2_map[name]
                w1, w2 = float(f1["weight"]), float(f2["weight"])
                c_min, c_max = min(w1, w2), max(w1, w2)
                d = c_max - c_min
                lo_b = max(0.01, c_min - alpha * d)
                hi_b = min(1.0, c_max + alpha * d)
                w_child = rng.uniform(lo_b, hi_b)
                p_child = blx_alpha_crossover(name, f1["params"], f2["params"], alpha=alpha, rng=rng)
                d_child = f1["direction"] if rng.random() < 0.5 else f2["direction"]
                child_factors.append({"name": name, "weight": w_child, "direction": d_child, "params": p_child})
            elif in1:
                if rng.random() < 0.6:
                    child_factors.append(dict(f1_map[name], params=dict(f1_map[name]["params"])))
            elif in2:
                if rng.random() < 0.6:
                    child_factors.append(dict(f2_map[name], params=dict(f2_map[name]["params"])))

        if not child_factors:
            child_factors = [dict(f, params=dict(f["params"])) for f in p1_n.get("factors", [])]

        # 得分阈值交叉（上界按族，见 _th_hi）
        t1 = float(p1_n.get("score_threshold", 0.5))
        t2 = float(p2_n.get("score_threshold", 0.5))
        c_min, c_max = min(t1, t2), max(t1, t2)
        d = c_max - c_min
        th_hi = _th_hi(template)
        t_child = rng.uniform(max(0.05, c_min - alpha * d), min(th_hi, c_max + alpha * d))

        child = {
            "factors": child_factors,
            "method": p1_n.get("method") if rng.random() < 0.5 else p2_n.get("method"),
            "score_threshold": t_child,
            "state_gate": p1_n.get("state_gate") if rng.random() < 0.5 else p2_n.get("state_gate"),
            "direction_mode": p1_n.get("direction_mode", "dual"),
        }
        if template == "factor_consensus":
            # consensus_q 交叉（D-091）；两侧都缺时用族默认 0.5（normalize 会再钳一次）
            q1 = float(p1_n.get("consensus_q", 0.5))
            q2 = float(p2_n.get("consensus_q", 0.5))
            c_min, c_max = min(q1, q2), max(q1, q2)
            d = c_max - c_min
            child["consensus_q"] = rng.uniform(max(0.05, c_min - alpha * d),
                                              min(1.0, c_max + alpha * d))
        if "event_gate" in p1_n or "event_gate" in p2_n:
            eg_pick = p1_n.get("event_gate") if rng.random() < 0.5 else p2_n.get("event_gate")
            if eg_pick in VALID_EVENT_GATES:
                child["event_gate"] = eg_pick

        # 出场参数交叉
        for opt_name, lo, hi, is_int in _OPTIONAL_ITEMS:
            if opt_name in p1_n and opt_name in p2_n:
                v1, v2 = float(p1_n[opt_name]), float(p2_n[opt_name])
                c_min, c_max = min(v1, v2), max(v1, v2)
                d = c_max - c_min
                lo_b = max(lo, c_min - alpha * d)
                hi_b = min(hi, c_max + alpha * d)
                child[opt_name] = _clamp(rng.uniform(lo_b, hi_b), lo, hi, is_int)
            elif opt_name in p1_n:
                child[opt_name] = p1_n[opt_name]
            elif opt_name in p2_n:
                child[opt_name] = p2_n[opt_name]
        return normalize(template, child)

    if template == "combo":
        child = {}
        for side in ("gate", "filter"):
            comp1 = p1_n.get(side)
            comp2 = p2_n.get(side)
            if comp1 and comp2 and comp1.get("template") == comp2.get("template"):
                sub_tpl = comp1["template"]
                child[side] = {
                    "template": sub_tpl,
                    "params": blx_alpha_crossover(sub_tpl, comp1["params"], comp2["params"], alpha=alpha, rng=rng)
                }
            elif comp1:
                child[side] = {"template": comp1["template"], "params": dict(comp1["params"])}
            elif comp2:
                child[side] = {"template": comp2["template"], "params": dict(comp2["params"])}

        # 出场参数交叉
        for opt_name, lo, hi, is_int in _OPTIONAL_ITEMS:
            if opt_name in p1_n and opt_name in p2_n:
                v1, v2 = float(p1_n[opt_name]), float(p2_n[opt_name])
                c_min, c_max = min(v1, v2), max(v1, v2)
                d = c_max - c_min
                lo_b = max(lo, c_min - alpha * d)
                hi_b = min(hi, c_max + alpha * d)
                val = rng.uniform(lo_b, hi_b)
                child[opt_name] = _clamp(val, lo, hi, is_int)
            elif opt_name in p1_n:
                child[opt_name] = p1_n[opt_name]
            elif opt_name in p2_n:
                child[opt_name] = p2_n[opt_name]
        return normalize("combo", child)

    bounds = _bounds_for(template)
    if not bounds:
        return p1_n or p2_n
    child = {}
    for name, lo, hi, is_int in bounds:
        v1 = float(p1_n.get(name, (lo + hi) / 2.0))
        v2 = float(p2_n.get(name, (lo + hi) / 2.0))
        c_min, c_max = min(v1, v2), max(v1, v2)
        d = c_max - c_min
        lo_b = max(lo, c_min - alpha * d)
        hi_b = min(hi, c_max + alpha * d)
        val = rng.uniform(lo_b, hi_b)
        child[name] = _clamp(val, lo, hi, is_int)

    for opt_name, lo, hi, is_int in _OPTIONAL_ITEMS:
        if opt_name in p1_n and opt_name in p2_n:
            v1, v2 = float(p1_n[opt_name]), float(p2_n[opt_name])
            c_min, c_max = min(v1, v2), max(v1, v2)
            d = c_max - c_min
            lo_b = max(lo, c_min - alpha * d)
            hi_b = min(hi, c_max + alpha * d)
            val = rng.uniform(lo_b, hi_b)
            child[opt_name] = _clamp(val, lo, hi, is_int)
        elif opt_name in p1_n:
            child[opt_name] = p1_n[opt_name]
        elif opt_name in p2_n:
            child[opt_name] = p2_n[opt_name]

    return normalize(template, child)

def jsonable_key(p):
    return str(sorted((k, v) for k, v in p.items()))

def niche_key_of(spec: dict) -> str:
    """提取生态位唯一标识: template@symbol@tf（combo 以结构族命名，避免与单模板混淆）。

    ⚠️ D-091：`factor_*` 族的生态位标签**必须带族名**。族名不进键 ⇒
    `factor_combo[A|B|none]` 与 `factor_rank[A|B|none]` 撞键 ⇒ 区域查重判
    "已测过" ⇒ 新族一上线就被自己锁死（且是静默的：没有报错，只有永远
    涨不上去的曲线）。族名用 `tpl` 本身，不用硬编码字面量。
    """
    tpl = spec.get("template", "sma_cross")
    sym = spec.get("symbol", "BTCUSDT")
    tf = spec.get("tf", "1h")
    if tpl in MULTIFACTOR_TEMPLATES:
        factors = (spec.get("params") or {}).get("factors") or []
        names = sorted(str(f.get("name") or f.get("template") or "?") for f in factors)
        gate = (spec.get("params") or {}).get("state_gate") or "none"
        return f"{tpl}[{','.join(names)}|{gate}]@{sym}@{tf}"
    if tpl == "combo":
        g = (spec.get("params") or {}).get("gate") or {}
        f = (spec.get("params") or {}).get("filter") or {}
        g_tpl = g.get("template", "?")
        f_tpl = f.get("template", "-")
        return f"combo[{g_tpl}|{f_tpl}]@{sym}@{tf}"
    return f"{tpl}@{sym}@{tf}"

def param_distance(template: str, p1: dict, p2: dict) -> float:
    """计算同一模板下两个参数字典的归一化曼哈顿距离 (0.0 ~ 1.0)。

    factor_combo: 0.30*Jaccard成员 + 0.25*L1权重 + 0.15*子参数 + 0.10*阈值 + 0.05*门禁 + 0.05*机制 + 0.10*出场。
    combo: 结构级距离 = 0.6 * 子信号距离 + 0.4 * 结构一致性(模板不同加成)，
           再按 0.8 结构 + 0.2 出场融合（见 _combo_distance）。

    对抗审计 L1-1（2026-08-23）：tp/sl/trail 在 OPTIONAL_BOUNDS，不纳入距离时
    同信号参数 + 完全不同的出场 → distance=0 → 被区域查重判"已测过"，
    系统性阻断同信号区的出场参数探索（违 D-001 放开止盈空间 / D-007 在位细化）。
    """
    if template in MULTIFACTOR_TEMPLATES:
        return _factor_combo_distance(p1, p2, family=template)
    if template == "combo":
        return _combo_distance(p1, p2)
    bounds = _bounds_for(template)
    if not bounds:
        return 0.0
    p1_n = normalize(template, p1)
    p2_n = normalize(template, p2)
    total_dist = 0.0
    dims = 0
    for name, lo, hi, _ in bounds:
        span = max(float(hi - lo), 1e-6)
        v1 = float(p1_n.get(name, (lo + hi) / 2.0))
        v2 = float(p2_n.get(name, (lo + hi) / 2.0))
        total_dist += abs(v1 - v2) / span
        dims += 1
    # 出场维度：只比较任一侧出现过的出场键；单侧缺失取跨度中点（中性缺省，无方向偏倚）
    for name, lo, hi, _ in _OPTIONAL_ITEMS:
        if name not in p1_n and name not in p2_n:
            continue
        span = max(float(hi - lo), 1e-6)
        mid = (lo + hi) / 2.0
        v1 = float(p1_n.get(name, mid))
        v2 = float(p2_n.get(name, mid))
        total_dist += abs(v1 - v2) / span
        dims += 1
    return total_dist / dims if dims else 0.0

def _factor_combo_distance(p1: dict, p2: dict, family="factor_combo") -> float:
    p1_n = normalize(family, p1)
    p2_n = normalize(family, p2)
    f1 = {f["name"]: f for f in p1_n.get("factors", [])}
    f2 = {f["name"]: f for f in p2_n.get("factors", [])}
    s1, s2 = set(f1.keys()), set(f2.keys())
    
    if not s1 and not s2:
        return 0.0
    if not s1 or not s2:
        return 1.0
    
    # 1. Jaccard membership distance
    union = s1 | s2
    inter = s1 & s2
    d_jaccard = 1.0 - (len(inter) / len(union)) if union else 0.0

    # 2. L1 weight distance (normalized by 2.0)
    l1_diff = sum(abs(f1.get(k, {}).get("weight", 0.0) - f2.get(k, {}).get("weight", 0.0)) for k in union)
    d_weight = min(1.0, l1_diff / 2.0)

    # 3. Sub-factor parameter distance for shared factors
    if inter:
        sub_dists = [param_distance(k, f1[k].get("params", {}), f2[k].get("params", {})) for k in inter]
        d_params = sum(sub_dists) / len(sub_dists)
    else:
        d_params = 1.0

    # 4. Score threshold distance（跨度按族，见 _th_hi）
    t1 = float(p1_n.get("score_threshold", 0.5))
    t2 = float(p2_n.get("score_threshold", 0.5))
    d_thresh = min(1.0, abs(t1 - t2) / (_th_hi(family) - 0.05))

    # 5. State gate distance
    d_gate = 0.0 if p1_n.get("state_gate") == p2_n.get("state_gate") else 1.0

    # 6. Method distance
    d_method = 0.0 if p1_n.get("method") == p2_n.get("method") else 1.0

    # 7. Optional exit bounds distance
    o_total, o_dims = 0.0, 0
    for name, lo, hi, _ in _OPTIONAL_ITEMS:
        top1 = p1_n.get(name)
        top2 = p2_n.get(name)
        if top1 is None and top2 is None:
            continue
        span = max(float(hi - lo), 1e-6)
        mid = (lo + hi) / 2.0
        v1 = float(top1) if top1 is not None else mid
        v2 = float(top2) if top2 is not None else mid
        o_total += abs(v1 - v2) / span
        o_dims += 1
    o_dist = (o_total / o_dims) if o_dims else 0.0

    weights = [0.30, 0.25, 0.15, 0.10, 0.05, 0.05, 0.10]
    terms = [d_jaccard, d_weight, d_params, d_thresh, d_gate, d_method, o_dist]
    if family == "factor_consensus":
        # D-091：consensus_q 是本族独有的一维，不计进距离 ⇒ 改 q 不改距离 ⇒
        # 被区域查重判"同一区域已测过" ⇒ 该维永不进化。新维进来必须**稀释**
        # 旧权重而不是叠加，否则权重和 >1 把距离顶到 1.0 并压扁所有其他维。
        q1 = float(p1_n.get("consensus_q", 0.5))
        q2 = float(p2_n.get("consensus_q", 0.5))
        weights = [w * 0.9 for w in weights] + [0.10]
        terms.append(min(1.0, abs(q1 - q2) / 0.95))

    total_dist = sum(w * t for w, t in zip(weights, terms))
    return round(min(1.0, max(0.0, total_dist)), 4)

def _combo_distance(p1: dict, p2: dict) -> float:
    g1 = (p1 or {}).get("gate") or {}
    f1 = (p1 or {}).get("filter") or {}
    g2 = (p2 or {}).get("gate") or {}
    f2 = (p2 or {}).get("filter") or {}
    d_gate = 1.0 if g1.get("template") != g2.get("template") else param_distance(
        g1.get("template", "ema_cross"), g1.get("params", {}), g2.get("params", {}))
    # filter 缺失视为与"最远"等价（结构不同）
    if (not f1) != (not f2):
        d_filt = 1.0
    elif not f1:
        d_filt = 0.0
    else:
        d_filt = 1.0 if f1.get("template") != f2.get("template") else param_distance(
            f1.get("template", "rsi_reversion"), f1.get("params", {}), f2.get("params", {}))
    struct = 0.6 * d_gate + 0.4 * d_filt
    # 顶层出场维度（对抗审计 L1-1 同款修正）：任一侧出现的 tp/sl/trail 参与距离，
    # 单侧缺失取中点；结构 0.8 + 出场 0.2 融合，保证出场差异对阈值可见
    o_total, o_dims = 0.0, 0
    for name, lo, hi, _ in _OPTIONAL_ITEMS:
        top1 = (p1 or {}).get(name)
        top2 = (p2 or {}).get(name)
        if top1 is None and top2 is None:
            continue
        span = max(float(hi - lo), 1e-6)
        mid = (lo + hi) / 2.0
        v1 = float(top1) if top1 is not None else mid
        v2 = float(top2) if top2 is not None else mid
        o_total += abs(v1 - v2) / span
        o_dims += 1
    o_dist = (o_total / o_dims) if o_dims else 0.0
    return round(0.8 * struct + 0.2 * o_dist, 4)

def is_micro_neighbor(template: str, p1: dict, p2: dict, threshold: float = 0.06) -> bool:
    """判定同模板下的两个参数集是否构成无效微调近邻。"""
    return param_distance(template, p1, p2) < threshold
