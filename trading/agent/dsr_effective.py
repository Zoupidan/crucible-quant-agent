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
