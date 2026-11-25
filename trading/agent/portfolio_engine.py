"""Pure-stdlib Portfolio Synthesizer & Orthogonal Strategy Selector (D-145 P3).

Selects orthogonal validated strategies via pairwise return correlation,
allocates inverse-volatility weights, computes portfolio diversification
and risk-adjusted metrics, and writes `evolution/portfolio_report.json`.
"""
from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import config
import population
import state as state_mod

log = logging.getLogger("portfolio_engine")

DEFAULT_MAX_CORR = 0.50
DEFAULT_MAX_STRATEGIES = 8
DEFAULT_FALLBACK_VOL = 0.05
ANN_DAYS = 365.0


def _evolution_dir() -> Path:
    return Path(getattr(config, "D_EVOLUTION", Path(__file__).resolve().parents[1] / "evolution"))


def _report_path(out_path: Optional[Union[str, Path]] = None) -> Path:
    if out_path is not None:
        return Path(out_path)
    return _evolution_dir() / "portfolio_report.json"


def _finite_float(val: Any, default: Optional[float] = None) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return default
    try:
        f = float(val)
    except (TypeError, ValueError):
        return default
    return f if math.isfinite(f) else default


def _candidate_key(entry: Dict[str, Any]) -> str:
    k = entry.get("key")
    if k:
        return str(k)
    spec = entry.get("spec")
    if isinstance(spec, dict):
        return str(population.key_of(spec))
    return ""


def _candidate_score(entry: Dict[str, Any]) -> float:
    m = entry.get("metrics") if isinstance(entry.get("metrics"), dict) else {}
    for field in ("oos_sharpe", "sharpe"):
        val = _finite_float(m.get(field))
        if val is not None:
            return val
    return _finite_float(entry.get("fitness"), 0.0) or 0.0


def _aligned_finite_pairs(xs: Sequence[Any], ys: Sequence[Any]) -> List[Tuple[float, float]]:
    n = min(len(xs), len(ys))
    if n < 3:
        return []
    tx = xs[-n:]
    ty = ys[-n:]
    pairs: List[Tuple[float, float]] = []
    for a, b in zip(tx, ty):
        fa = _finite_float(a)
        fb = _finite_float(b)
        if fa is not None and fb is not None:
            pairs.append((fa, fb))
    return pairs


def _std_sample(xs: Sequence[Any]) -> Optional[float]:
    vals = [f for x in xs if (f := _finite_float(x)) is not None]
    n = len(vals)
    if n < 2:
        return None
    mean = sum(vals) / n
    var = sum((x - mean) ** 2 for x in vals) / (n - 1)
    return math.sqrt(max(0.0, var))


def pearson_corr(xs: Sequence[Any], ys: Sequence[Any]) -> float:
    """Pure-stdlib Pearson correlation aligning the tail `min(len(xs), len(ys))`."""
    if xs is None or ys is None:
        return 0.0
    pairs = _aligned_finite_pairs(xs, ys)
    n = len(pairs)
    if n < 3:
        return 0.0
    mx = sum(a for a, _ in pairs) / n
    my = sum(b for _, b in pairs) / n
    num = 0.0
    vx = 0.0
    vy = 0.0
    for a, b in pairs:
        dx = a - mx
        dy = b - my
        num += dx * dy
        vx += dx * dx
        vy += dy * dy
    if vx <= 1e-18 or vy <= 1e-18:
        return 0.0
    r = num / math.sqrt(vx * vy)
    return max(-1.0, min(1.0, r))


def compute_correlation_matrix(
    series_by_id: Dict[str, Sequence[float]],
) -> Dict[str, Dict[str, float]]:
    """Compute pairwise Pearson correlation matrix across strategy return series."""
    if not series_by_id:
        return {}
    keys = list(series_by_id.keys())
    matrix: Dict[str, Dict[str, float]] = {k: {} for k in keys}
    for i, ki in enumerate(keys):
        matrix[ki][ki] = 1.0
        si = series_by_id[ki]
        for j in range(i + 1, len(keys)):
            kj = keys[j]
            sj = series_by_id[kj]
            c = round(pearson_corr(si, sj), 6)
            matrix[ki][kj] = c
            matrix[kj][ki] = c
    return matrix


def select_orthogonal_strategies(
    candidates: Sequence[Dict[str, Any]],
    returns_by_key: Optional[Dict[str, Sequence[float]]] = None,
    max_corr: float = DEFAULT_MAX_CORR,
    max_strategies: int = DEFAULT_MAX_STRATEGIES,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, float]], str]:
    """Greedily select top orthogonal strategies ranked by OOS Sharpe (fallback Sharpe)."""
    valid_cands = [c for c in (candidates or ()) if isinstance(c, dict)]
    ranked = sorted(
        valid_cands,
        key=lambda c: (_candidate_score(c), _candidate_key(c)),
        reverse=True,
    )
    rmap = returns_by_key if isinstance(returns_by_key, dict) else {}
    cap = max(1, int(max_strategies or DEFAULT_MAX_STRATEGIES))
    thr = float(max_corr)

    selected: List[Dict[str, Any]] = []
    selected_with_series: List[str] = []
    compared_series_keys: set = set()

    for cand in ranked:
        if len(selected) >= cap:
            break
        key = _candidate_key(cand)
        series = rmap.get(key) if key else None
        has_series = series is not None and len(series) >= 3
        if has_series and selected_with_series:
            compared_series_keys.add(key)
            compared_series_keys.update(selected_with_series)
            if any(abs(pearson_corr(series, rmap[picked])) >= thr for picked in selected_with_series):
                continue
        selected.append(cand)
        if has_series:
            selected_with_series.append(key)

    if len(selected_with_series) >= 2:
        corr_matrix = compute_correlation_matrix({k: rmap[k] for k in selected_with_series})
        corr_source = "returns"
    elif len(compared_series_keys) >= 2:
        corr_matrix = compute_correlation_matrix({k: rmap[k] for k in selected_with_series})
        corr_source = "returns"
    else:
        corr_matrix = compute_correlation_matrix({k: rmap[k] for k in selected_with_series})
        corr_source = "unavailable_single_pass"

    return selected, corr_matrix, corr_source


def inverse_vol_weights(vols_by_id: Dict[str, float]) -> Dict[str, float]:
    """Compute normalized inverse-volatility weights summing to 1.0."""
    if not vols_by_id:
        return {}
    inv: Dict[str, float] = {}
    for k, v in vols_by_id.items():
        fv = abs(_finite_float(v, 0.0) or 0.0)
        inv[str(k)] = 1.0 / max(fv, 1e-6)
    total = sum(inv.values())
    if total <= 0.0:
        return {}
    keys = list(inv.keys())
    weights = {k: round(inv[k] / total, 6) for k in keys}
    diff = round(1.0 - sum(weights.values()), 6)
    if diff != 0.0 and keys:
        top_k = max(keys, key=lambda k: weights[k])
        weights[top_k] = round(weights[top_k] + diff, 6)
    return weights


def _brief_entry(entry: Dict[str, Any], weight: Optional[float] = None) -> Dict[str, Any]:
    spec = entry.get("spec") if isinstance(entry.get("spec"), dict) else {}
    m = entry.get("metrics") if isinstance(entry.get("metrics"), dict) else {}
    out: Dict[str, Any] = {
        "key": _candidate_key(entry),
        "template": spec.get("template") or entry.get("template") or "",
        "symbol": spec.get("symbol") or entry.get("symbol") or "",
        "tf": spec.get("tf") or entry.get("tf") or "",
        "oos_sharpe": _finite_float(m.get("oos_sharpe")),
        "sharpe": _finite_float(m.get("sharpe")),
        "max_drawdown": _finite_float(m.get("max_drawdown")),
    }
    if weight is not None:
        out["weight"] = weight
    return out


def _compute_portfolio_metrics(
    weights: Dict[str, float],
    rmap: Dict[str, Sequence[float]],
    sel_with_series: List[str],
) -> Dict[str, Any]:
    if len(sel_with_series) < 2:
        return {
            "portfolio_sharpe": None,
            "portfolio_max_drawdown": None,
            "portfolio_calmar": None,
            "portfolio_total_return": None,
            "diversification_ratio": None,
            "overlap_bars": 0,
        }
    n = min(len(rmap[k]) for k in sel_with_series)
    if n < 3:
        return {
            "portfolio_sharpe": None,
            "portfolio_max_drawdown": None,
            "portfolio_calmar": None,
            "portfolio_total_return": None,
            "diversification_ratio": None,
            "overlap_bars": n,
        }
    sub_w = {k: max(0.0, float(weights.get(k, 0.0))) for k in sel_with_series}
    w_sum = sum(sub_w.values())
    if w_sum <= 1e-12:
        w_norm = {k: 1.0 / len(sel_with_series) for k in sel_with_series}
    else:
        w_norm = {k: sub_w[k] / w_sum for k in sel_with_series}

    aligned: Dict[str, List[float]] = {}
    for k in sel_with_series:
        tail = [_finite_float(x, 0.0) or 0.0 for x in rmap[k][-n:]]
        aligned[k] = tail

    port_ret = [
        sum(w_norm[k] * aligned[k][t] for k in sel_with_series)
        for t in range(n)
    ]
    port_mean = sum(port_ret) / n
    port_vol = _std_sample(port_ret) or 0.0
    weighted_vol = sum(w_norm[k] * (_std_sample(aligned[k]) or 0.0) for k in sel_with_series)

    div_ratio = round(weighted_vol / port_vol, 4) if port_vol > 1e-12 else 1.0
    port_sharpe = round((port_mean / port_vol) * math.sqrt(ANN_DAYS), 4) if port_vol > 1e-12 else 0.0

    eq = 1.0
    peak = 1.0
    max_dd = 0.0
    for r in port_ret:
        eq *= max(1e-9, 1.0 + r)
        if eq > peak:
            peak = eq
        dd = (eq / peak) - 1.0
        if dd < max_dd:
            max_dd = dd

    total_ret = eq - 1.0
    ann_ret = (eq ** (ANN_DAYS / n)) - 1.0 if eq > 0 else -1.0
    calmar = round(ann_ret / abs(max_dd), 4) if abs(max_dd) > 1e-9 else None

    return {
        "portfolio_sharpe": port_sharpe,
        "portfolio_max_drawdown": round(max_dd, 4),
        "portfolio_calmar": calmar,
        "portfolio_total_return": round(total_ret, 4),
        "diversification_ratio": div_ratio,
        "overlap_bars": n,
    }


def evaluate_validated_portfolio(
    pop: Sequence[Dict[str, Any]],
    state: Optional[Dict[str, Any]] = None,
    returns_by_key: Optional[Dict[str, Sequence[float]]] = None,
    max_corr: float = DEFAULT_MAX_CORR,
    out_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Synthesize portfolio metrics across validated population entries and persist report."""
    vals = [
        e for e in (pop or ())
        if isinstance(e, dict) and e.get("status") == "validated"
    ]
    cyc = (state or {}).get("cycle") if isinstance(state, dict) else None
    target = _report_path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    if len(vals) < 2:
        report: Dict[str, Any] = {
            "status": "insufficient_validated",
            "validated_count": len(vals),
            "selected": [_brief_entry(vals[0], weight=1.0)] if vals else [],
            "weights": {_candidate_key(vals[0]): 1.0} if vals else {},
            "cycle": cyc,
            "at": state_mod.now_iso(),
        }
        state_mod.write_json_atomic(target, report)
        return report

    rmap = returns_by_key if isinstance(returns_by_key, dict) else {}
    selected, corr_matrix, corr_source = select_orthogonal_strategies(
        vals,
        returns_by_key=rmap,
        max_corr=max_corr,
        max_strategies=DEFAULT_MAX_STRATEGIES,
    )

    vols_by_id: Dict[str, float] = {}
    ret_vol_count = 0
    fb_vol_count = 0
    sel_with_series: List[str] = []

    for item in selected:
        key = _candidate_key(item)
        series = rmap.get(key)
        s_std = _std_sample(series) if (series is not None and len(series) >= 3) else None
        if s_std is not None and s_std > 1e-12:
            vols_by_id[key] = s_std
            ret_vol_count += 1
            sel_with_series.append(key)
        else:
            m = item.get("metrics") if isinstance(item.get("metrics"), dict) else {}
            dd = abs(_finite_float(m.get("max_drawdown"), DEFAULT_FALLBACK_VOL) or DEFAULT_FALLBACK_VOL)
            vols_by_id[key] = max(dd, DEFAULT_FALLBACK_VOL)
            fb_vol_count += 1

    if ret_vol_count > 0 and fb_vol_count == 0:
        vol_source = "returns"
    elif ret_vol_count > 0:
        vol_source = "mixed"
    else:
        vol_source = "max_drawdown_fallback"

    weights = inverse_vol_weights(vols_by_id)
    port_metrics = _compute_portfolio_metrics(weights, rmap, sel_with_series)

    report = {
        "status": "ok",
        "validated_count": len(vals),
        "selected_count": len(selected),
        "max_corr": float(max_corr),
        "corr_source": corr_source,
        "vol_source": vol_source,
        "weights": weights,
        "corr_matrix": corr_matrix,
        "selected": [_brief_entry(item, weight=weights.get(_candidate_key(item))) for item in selected],
        **port_metrics,
        "cycle": cyc,
        "at": state_mod.now_iso(),
    }
    state_mod.write_json_atomic(target, report)
    return report


OOS_RETURNS_DIRNAME = "oos_returns"
OOS_RETURNS_MAX_LEN = 500


def _oos_returns_dir(base: Optional[Union[str, Path]] = None) -> Path:
    return Path(base) if base is not None else _evolution_dir() / OOS_RETURNS_DIRNAME


def _safe_key_filename(key: str) -> str:
    import hashlib
    k = str(key or "")
    h = hashlib.md5(k.encode("utf-8")).hexdigest()[:16]
    head = "".join(ch if (ch.isalnum() or ch in "-_.") else "_" for ch in k)[:60]
    return f"{head}_{h}.json"


def extract_oos_returns(candidate: Dict[str, Any], max_len: int = OOS_RETURNS_MAX_LEN) -> List[float]:
    """P3-3：从终审候选的 trades_detail 中取 OOS 段逐笔净收益（按出场序）。

    OOS 段 = 最后 `oos_trades` 笔（run_backtest 的 oos_trades 计数与 trades_detail 同源）。
    无 trades_detail / oos_trades 时返回 []（调用方显式降级，不伪造序列）。
    """
    if not isinstance(candidate, dict):
        return []
    td = candidate.get("trades_detail")
    if not isinstance(td, list) or not td:
        return []
    n_oos = int(_finite_float(candidate.get("oos_trades"), 0.0) or 0)
    if n_oos <= 0:
        return []
    rows = [t for t in td if isinstance(t, dict)]
    rows.sort(key=lambda t: (_finite_float(t.get("exit_bar"), 0.0) or 0.0))
    tail = rows[-n_oos:]
    out = [v for t in tail if (v := _finite_float(t.get("net_pnl", t.get("pnl")))) is not None]
    cap = max(3, int(max_len or OOS_RETURNS_MAX_LEN))
    return [round(x, 6) for x in out[-cap:]]


def save_oos_returns(
    key: str,
    candidate: Dict[str, Any],
    cycle: Any = None,
    base_dir: Optional[Union[str, Path]] = None,
) -> Optional[Path]:
    """终审通过时持久化该策略 OOS 收益序列（evolution/oos_returns/<key>.json，限长）。"""
    if not key:
        return None
    series = extract_oos_returns(candidate)
    if len(series) < 3:
        log.warning("portfolio_engine.save_oos_returns: %s 无可用 OOS 逐笔收益(len=%d)，跳过持久化",
                    key, len(series))
        return None
    d = _oos_returns_dir(base_dir)
    d.mkdir(parents=True, exist_ok=True)
    target = d / _safe_key_filename(key)
    state_mod.write_json_atomic(target, {
        "key": str(key), "cycle": cycle, "kind": "oos_trade_net_pnl",
        "n": len(series), "returns": series, "at": state_mod.now_iso(),
    })
    return target


def load_returns_by_key(
    keys: Sequence[str],
    base_dir: Optional[Union[str, Path]] = None,
) -> Dict[str, List[float]]:
    """读取已持久化的 OOS 收益序列，供 evaluate_validated_portfolio(returns_by_key=...)。"""
    d = _oos_returns_dir(base_dir)
    out: Dict[str, List[float]] = {}
    if not d.exists():
        return out
    for k in keys or ():
        if not k:
            continue
        p = d / _safe_key_filename(str(k))
        if not p.exists():
            continue
        rec = state_mod.read_json(p, None)
        if not isinstance(rec, dict) or str(rec.get("key")) != str(k):
            continue
        vals = [f for x in (rec.get("returns") or []) if (f := _finite_float(x)) is not None]
        if len(vals) >= 3:
            out[str(k)] = vals[-OOS_RETURNS_MAX_LEN:]
    return out


def evaluate_from_pop(pop: Sequence[Dict[str, Any]], state: Optional[Dict[str, Any]] = None,
                      base_dir: Optional[Union[str, Path]] = None,
                      out_path: Optional[Union[str, Path]] = None) -> Dict[str, Any]:
    """evolve 调用入口：自动读取 validated 条目的 OOS 序列后评估组合。"""
    keys = [_candidate_key(e) for e in (pop or ())
            if isinstance(e, dict) and e.get("status") == "validated"]
    rmap = load_returns_by_key(keys, base_dir=base_dir)
    return evaluate_validated_portfolio(pop, state, returns_by_key=rmap, out_path=out_path)


def portfolio_digest(path: Optional[Union[str, Path]] = None) -> str:
    """Return a concise 1-line summary reading `portfolio_report.json` cleanly."""
    target = _report_path(path)
    if not target.exists():
        return "portfolio: no_report"
    rep = state_mod.read_json(target, None)
    if not isinstance(rep, dict) or not rep:
        return "portfolio: unavailable"
    status = str(rep.get("status") or "unknown")
    vc = rep.get("validated_count", 0)
    if status == "insufficient_validated":
        return f"portfolio: insufficient_validated (validated={vc}/2)"
    sel_cnt = rep.get("selected_count", len(rep.get("selected") or []))
    parts = [
        f"portfolio: {status}",
        f"selected={sel_cnt}/{vc}",
        f"corr={rep.get('corr_source', '?')}",
        f"vol={rep.get('vol_source', '?')}",
    ]
    if rep.get("portfolio_sharpe") is not None:
        parts.append(f"sharpe={rep['portfolio_sharpe']}")
    if rep.get("diversification_ratio") is not None:
        parts.append(f"div_ratio={rep['diversification_ratio']}")
    if rep.get("portfolio_max_drawdown") is not None:
        parts.append(f"mdd={rep['portfolio_max_drawdown']}")
    return " ".join(parts)
