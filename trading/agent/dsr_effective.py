"""D-147 DSR 有效 N（结构簇）与分层 null 离散度 V。由 trials_ledger.derive_dsr_inputs / record_results 调用。

独立成模块的原因：trials_ledger.py 行数被 test_passive_baseline_digest / test_regime_entry_gate 锁定为 868 行（claims 行位锚点）。纯标准库。
"""
import json
import logging
import math
import os

from trials_ledger import (_cfg, _DEF_N_FLOOR, _DEF_VAR_FLOOR, _DEF_MIN_SAMPLE, _num, _quantile,
                           _now, is_trial, ledger_dir, ledger_path, expected_max_sr)

log = logging.getLogger("trials_ledger")

# =============================================================================
# D-147（2026-11-26）：DSR 的 N 与 V 按 Bailey & López de Prado (2014) 的**定义**测量
#
# 问题（dsr-probe 线上实测）：旧口径 N = Welford 全史累计行数（≈545k，含已裁剪
# 524,600 条），V = 全体候选年化 Sharpe 的 MAD 横截面方差（2.198）⇒ E[maxSR]=7.04。
#   · V 被**异质性**污染：5m 因成本拖累均值 ≈ −3、4h ≈ 0，混在一起量的是
#     "层间均值差"而不是"null 下试验 SR 的离散度"；
#   · N 把同一结构铺到 ~20 个标的、每次重跑都记为**独立**试验，违背
#     "number of independent trials"（LdP 2019 聚类口径：同结构跨标的算一簇）。
# 修法（p 阈值不变，只改测量）：
#   V = Σ_s n_s·MAD²_s / Σ_s n_s，s=(template, tf) 层，层内以中位数去均值；
#       下限 max(V_strata, 0.5/years_typical, DSR_VAR_TRIALS_FLOOR)——不得低于抽样噪声量级；
#   N = |唯一结构簇|，结构键 = template@tf:params（去掉 symbol），
#       簇集 = 当前在库窗口 ∪ 持久化历史簇（`trials_clusters.json`，只增不减），
#       不按标的、不按重跑累计；下限 DSR_N_FLOOR=2500 **会真实生效**
#       （线上 2026-11-26 在库簇数 1,246 < 2,500 ⇒ N 由下限决定；旧注释说它只防
#       "state.json 丢失 → N=1"，在旧口径 N≈545k 下它其实从不生效）。
# 旧口径全部保留为 diag 的 *_legacy 字段，并在 [DSR-D147] 审计行里与新口径并列打印。
# 行位锚点约束同 D-124：本节只追加在文件末尾，正文改动均为单行替换。
# =============================================================================
CLUSTERS_FILENAME = "trials_clusters.json"
_D147_MIN_STRATUM = 30
_d147_cache = {"sig": None, "val": None}


def clusters_path():
    return ledger_dir() / CLUSTERS_FILENAME


def structure_key(r):
    """去掉 symbol 的规范化结构键：同结构跨标的 = 同一簇。"""
    if not isinstance(r, dict) or r.get("template") is None:
        return None
    tf = r.get("tf")
    p = r.get("params")
    if p is None:
        k = r.get("key") or ""
        p = k.split(":", 1)[1] if ":" in k else "?"
    return "%s@%s:%s" % (r.get("template"), tf if tf is not None else "?", p)


def _hkey(s):
    import hashlib
    return hashlib.md5(s.encode("utf-8")).hexdigest()[:16]


def _load_clusters():
    try:
        with open(clusters_path(), encoding="utf-8") as f:
            d = json.load(f)
        return set(d.get("clusters") or [])
    except (OSError, ValueError, AttributeError):
        return set()


def clusters_update_safe(rows):
    """把本批的结构簇并入持久化簇集（旁路，绝不打断主链路，失败可见）。"""
    try:
        cs = _load_clusters()
        n0 = len(cs)
        for r in rows or []:
            sk = structure_key(r)
            if sk:
                cs.add(_hkey(sk))
        if len(cs) != n0 or not clusters_path().exists():
            tmp = clusters_path().with_suffix(".json.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"version": 1, "updated_at": _now(), "clusters": sorted(cs)}, f)
            os.replace(tmp, clusters_path())
        return len(cs)
    except Exception as e:  # noqa: BLE001
        log.warning("[DSR-D147] 结构簇集写入失败（有效 N 将只按在库窗口计）: %s: %s",
                    type(e).__name__, e)
        return None


def stratified_var(rows, min_stratum=_D147_MIN_STRATUM):
    """null 离散度：(template, tf) 分层、层内中位数去均值、MAD 稳健方差、按层样本量加权。

    剔除 sharpe==0（未成交结构性零）。层样本 < min_stratum 的层不进合并。
    返回 (V_or_None, n_used, n_strata, years_typical_or_None)。
    """
    strata = {}
    yrs = []
    for r in rows:
        s = _num(r.get("sharpe"))
        if s is None:
            continue
        y = _num(r.get("years"))
        if y is not None and y > 0:
            yrs.append(y)
        if s == 0.0:
            continue
        strata.setdefault((r.get("template"), r.get("tf")), []).append(s)
    num = 0.0
    den = 0
    ns = 0
    for xs in strata.values():
        if len(xs) < min_stratum:
            continue
        med = _quantile(sorted(xs), 0.5)
        mad = _quantile(sorted(abs(x - med) for x in xs), 0.5)
        if mad and mad > 0:
            v = (1.4826 * mad) ** 2
        else:
            m = sum(xs) / len(xs)
            v = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
        num += len(xs) * v
        den += len(xs)
        ns += 1
    yt = _quantile(sorted(yrs), 0.5) if yrs else None
    return ((num / den) if den else None), den, ns, yt


def effective_n(rows, historical=None):
    """唯一结构簇数 = 在库窗口簇 ∪ 历史簇。"""
    cs = set(historical or ())
    for r in rows:
        sk = structure_key(r)
        if sk:
            cs.add(_hkey(sk))
    return len(cs)


def _read_window_rows():
    p = ledger_path()
    try:
        st = os.stat(p)
        sig = (str(p), st.st_size, st.st_mtime_ns)
    except OSError:
        return []
    if _d147_cache["sig"] == sig:
        return _d147_cache["val"]
    out = []
    with open(p, encoding="utf-8") as f:
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if isinstance(r, dict) and is_trial(r):
                out.append(r)
    _d147_cache["sig"], _d147_cache["val"] = sig, out
    return out


def apply(diag, agg, n_tested):
    """在 derive_dsr_inputs 的 diag 上就地切换到 D-147 口径；返回 (n_trials, var_trials)。"""
    n_floor = int(_cfg("DSR_N_FLOOR", _DEF_N_FLOOR))
    var_floor = float(_cfg("DSR_VAR_TRIALS_FLOOR", _DEF_VAR_FLOOR))
    min_sample = int(_cfg("DSR_LEDGER_MIN_SAMPLE", _DEF_MIN_SAMPLE))
    diag["n_trials_legacy"] = diag["n_trials"]
    diag["var_trials_legacy"] = diag["var_trials"]
    diag["expected_max_sr_legacy"] = diag["expected_max_sr"]
    try:
        rows = _read_window_rows()
    except Exception as e:  # noqa: BLE001
        log.warning("[DSR-D147] 读台账窗口失败，V 沿用旧测量: %s", e)
        rows = []
    n_clusters = effective_n(rows, _load_clusters())
    v_s, n_used, n_strata, yt = stratified_var(rows)
    noise_floor = (0.5 / yt) if yt else 0.0
    if v_s is not None and n_used >= min_sample and math.isfinite(v_s) and v_s > 0:
        v_meas, src = v_s, "ledger_robust_mad"  # 方法细分见 var_method
        diag["var_method"] = "d147_strata_demeaned_mad"
    else:
        v_meas, src = diag["var_measured"], diag["var_source"]
        diag["var_method"] = "legacy_pooled_mad(strata_insufficient)"
    n_trials = max(n_clusters, n_floor)
    var_trials = max(float(v_meas), noise_floor, var_floor)
    if v_mode_env() == "denoised":  # D-155c：legacy 下本分支不执行，diag/返回值/日志与 D-147 逐字节相同
        v_meas, src, noise_floor, var_trials = _d155c_apply(diag, rows, min_sample, var_floor,
                                                            v_meas, src, noise_floor, var_trials)
    diag.update({
        "n_trials": int(n_trials), "n_effective_clusters": n_clusters,
        "n_floor_binding": n_clusters < n_floor, "n_from_tested_count": n_tested,
        "var_trials": float(var_trials), "var_measured": float(v_meas), "var_source": src,
        "var_strata": v_s, "var_strata_n": n_used, "var_n_strata": n_strata,
        "years_typical": yt, "var_noise_floor": noise_floor,
        "var_floored_to_floor": bool(var_trials > float(v_meas)),
        "expected_max_sr": expected_max_sr(int(n_trials), float(var_trials)),
    })
    log.info("[DSR-D147] new N=%d (clusters=%d floor=%d binding=%s) V=%.4f (strata=%s n=%d "
             "strata=%d noise_floor=%.4f yrs=%s) SR0=%.4f | legacy N=%d V=%.4f SR0=%.4f",
             n_trials, n_clusters, n_floor, n_clusters < n_floor, var_trials,
             ("%.4f" % v_s) if v_s is not None else None, n_used, n_strata, noise_floor, yt,
             diag["expected_max_sr"], diag["n_trials_legacy"], diag["var_trials_legacy"],
             diag["expected_max_sr_legacy"])
    return int(n_trials), float(var_trials)


# =============================================================================
# D-155c（2026-11-26）：V 去估计噪声（errors-in-variables 修正），N 口径不变
#
# 根因：台账里各试验的**观测**年化夏普 SR_i = 真实 SR_i + 估计误差 e_i，
#   Var(观测) = Var(真实离散度) + E[σ_i²]。台账一半以上是 0.24–0.54 年短样本，
#   σ_i² ≈ 1/years 量级（0.54 年 ≈ 1.85），D-147 的分层 MAD 方差 V≈2.41 主要是
#   抽样噪声而非策略间真实离散度；且 0.5/yt 地板又按"短样本中位年限"把地板抬高。
#   把噪声撑起来的 V 喂进 E[max SR] 去卡 1.62/3.25 年候选 ⇒ 口径不匹配、过严。
# σ_i² 采用 Lo(2002)/Mertens 渐近方差，单位与 backtest_lib.deflated_sharpe_ratio
#   **完全一致**（日频 ann=365.25，sr_p = SR_ann/√365.25，T=years·365.25 天）：
#     Var(SR_ann) = 365.25·(1 + 0.5·sr_p²)/T = (1 + 0.5·SR_ann²/365.25)/years
#   （注意：若把年化 SR 直接代入 (1+0.5·SR²)/T 会把高阶项放大 365 倍，单位错。）
# 修法：每个 (template, tf) 层内 V_s = MAD²_s − mean_s(σ_i²)，截断于 0，按层样本加权；
#   V = max(V_denoised, DSR_VAR_DENOISED_FLOOR(默认 0.5) , DSR_VAR_TRIALS_FLOOR)。
#   地板 0.5 的依据：① = 修复前历史硬编码值，且是 trials_ledger.assert_dsr_inputs_ok 的
#   fail-loud 下限（不得放松护栏）；② 回放里长样本层（≥2 年）去噪后 V≈0.11，地板高于
#   一切实测值 ⇒ 是保守约束；③ 空策略假阳性检验在 0.5 下 ≤5%（见 DECISIONS §118）。
#   0.5/yt 噪声地板在 denoised 下**撤销**：去噪后再按短样本噪声加地板等于把噪声加回去。
# 匹配选项（DSR_V_MATCH=on，默认 off）：只用 years ≥ 0.8×候选 years 的同 tf 试验估 V。
# 开关：DSR_V_MODE=legacy|denoised（默认 denoised）；legacy 一键回退到 D-147 逐字节行为。
# =============================================================================
_D155C_ANN = 365.25
_DEF_VAR_DENOISED_FLOOR = 0.5


def v_mode_env():
    m = str(os.environ.get("DSR_V_MODE", "denoised") or "denoised").strip().lower()
    return "legacy" if m == "legacy" else "denoised"


def lo_noise_var(sharpe_ann, years):
    """年化夏普估计方差（Lo/Mertens，与 backtest_lib 同单位）。years<=0 返回 None。"""
    s = _num(sharpe_ann)
    y = _num(years)
    if s is None or y is None or y <= 0:
        return None
    return (1.0 + 0.5 * s * s / _D155C_ANN) / y


def denoised_var(rows, min_stratum=_D147_MIN_STRATUM, min_years=None, tf=None):
    """分层 MAD 方差减去层内平均估计噪声。返回 (V_or_None, n_used, n_strata, mean_noise)。"""
    strata = {}
    for r in rows:
        s = _num(r.get("sharpe"))
        if s is None or s == 0.0:
            continue
        if tf is not None and r.get("tf") != tf:
            continue
        nv = lo_noise_var(s, r.get("years"))
        if nv is None:
            continue
        if min_years is not None and _num(r.get("years")) < min_years:
            continue
        strata.setdefault((r.get("template"), r.get("tf")), []).append((s, nv))
    num = 0.0
    nsum = 0.0
    den = 0
    ns = 0
    for xs in strata.values():
        if len(xs) < min_stratum:
            continue
        vals = [x for x, _ in xs]
        med = _quantile(sorted(vals), 0.5)
        mad = _quantile(sorted(abs(x - med) for x in vals), 0.5)
        if mad and mad > 0:
            v = (1.4826 * mad) ** 2
        else:
            m = sum(vals) / len(vals)
            v = sum((x - m) ** 2 for x in vals) / (len(vals) - 1)
        noise = sum(n for _, n in xs) / len(xs)
        num += len(xs) * max(0.0, v - noise)
        nsum += len(xs) * noise
        den += len(xs)
        ns += 1
    if not den:
        return None, 0, 0, None
    return num / den, den, ns, nsum / den


def denoised_floor(var_floor):
    return max(float(_cfg("DSR_VAR_DENOISED_FLOOR", _DEF_VAR_DENOISED_FLOOR)), float(var_floor))


def _d155c_apply(diag, rows, min_sample, var_floor, v_meas, src, noise_floor, var_trials):
    diag["var_trials_d147"] = float(var_trials)
    v, n, ns, noise = denoised_var(rows)
    diag.update({"V_mode": "denoised", "var_denoised_raw": v, "var_denoised_n": n,
                 "var_denoised_strata": ns, "var_noise_mean": noise})
    if v is None or n < min_sample or not math.isfinite(v):
        diag["V_mode"] = "denoised(fallback_d147:insufficient)"
        return v_meas, src, noise_floor, var_trials
    diag["var_method"] = "d155c_strata_mad_minus_lo_noise"
    return float(v), src, 0.0, max(float(v), denoised_floor(var_floor))


def matched_var(cand_years, cand_tf, var_trials, diag=None):
    """D-155c：把 V 换算到**候选自己的样本长度**：V_eff = V_true + σ²_null(候选 years)。

    Bailey-LdP 的 V[SR_n] 是"试验**估计**夏普"的离散度，本身含估计噪声；去噪后若不把
    噪声按候选 T 加回，短样本空策略 best-of-2750 的假阳性实测 14%（回放）。
    加回候选长度的噪声 = 让 N 个试验"都与候选同长"时的 E[max SR]，口径匹配。
    DSR_V_MATCH=on 时 V_true 改用 years ≥ 0.8×候选 且同 tf 的子集估计（样本不足则用全量）。
    legacy 模式 / 候选 years 缺失 ⇒ 原值不变。结果不低于 denoised_floor。"""
    if v_mode_env() != "denoised" or not str(diag.get("V_mode", "") if diag else "").startswith("denoised"):
        return var_trials
    if diag.get("var_method") != "d155c_strata_mad_minus_lo_noise":
        return var_trials
    y = _num(cand_years)
    if y is None or y <= 0:
        diag["var_cand_noise"] = None
        return var_trials
    var_floor = float(_cfg("DSR_VAR_TRIALS_FLOOR", _DEF_VAR_FLOOR))
    v_true = max(float(diag.get("var_denoised_raw") or 0.0), 0.0)
    if str(os.environ.get("DSR_V_MATCH", "off")).lower() == "on":
        v, n, ns, _ = denoised_var(_read_window_rows(), min_years=0.8 * y, tf=cand_tf)
        diag.update({"var_matched_raw": v, "var_matched_n": n, "var_matched_years_min": 0.8 * y})
        if v is not None and n >= int(_cfg("DSR_LEDGER_MIN_SAMPLE", _DEF_MIN_SAMPLE)):
            v_true = float(v)
    cn = lo_noise_var(0.0, y)
    diag["var_cand_noise"] = cn
    v_eff = max(v_true + cn, denoised_floor(var_floor))
    diag["var_trials_matched"] = v_eff
    return v_eff
