"""
================================================================================
Factor Evaluation Engine (Pure Python Standard Library)
================================================================================

Module: trading/agent/factor_eval.py
Language: Pure Python 3.11 Standard Library (Zero External Dependencies)
Constitutional Compliance:
- Constraint 1: Strict Single Symbol Focus (BTCUSDT)
- Constraint 2: Physical Locked Set Isolation (Strictly evaluates on Search slice [0..0.85N])
- Constraint 4: Production Zero-Dependency Rule (ZERO imports of pandas, numpy, scipy, sklearn, etc.)
- Constraint 5: Zero Lookahead & Strict Causality (All evaluations strictly causal)
- Constraint 6: Forbidden Root Files Untouched

Features:
1. Discrete Factor Evaluation:
   - Event study forward return distributions across horizons h in {1, 3, 5, 12, 24}
   - State-dependent win rates across market regimes (trend_up, trend_down, vol_expand, vol_squeeze)
   - Signal turnover: mean absolute delta per bar
   - Quantile / Active state return spreads (Long +1 vs Short -1 vs Neutral 0)
2. Continuous Factor Evaluation:
   - Pearson Information Coefficient (IC) with forward returns
   - Spearman Rank IC with pure Python fractional ranking (tied rank averaging)
   - Quantile layering (Q1..Q5) and monotonic spread verification
   - State-dependent ICs across market regimes
   - Factor persistence, autocorrelation, and multi-lag decay curve
3. Cross-Factor Correlation Matrix:
   - K x K symmetric Pearson correlation matrix
   - Redundant / collinear factor pair detection (|rho| > 0.85)
4. Physical Data Isolation:
   - Evaluates on Search slices [0..0.85N] preventing locked data leakage
5. Report Export:
   - Atomic export utility to factor_eval.json
================================================================================
"""

import bisect
import json
import math
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union


# ==============================================================================
# 1. Pure Python Statistical Foundations & Oracles
# ==============================================================================

def calc_mean(vals: Sequence[float]) -> float:
    """Computes arithmetic mean of a sequence in pure Python."""
    if not vals:
        return 0.0
    return sum(vals) / len(vals)


def calc_std(vals: Sequence[float], ddof: int = 0) -> float:
    """Computes sample or population standard deviation in pure Python."""
    n = len(vals)
    if n <= ddof:
        return 0.0
    m = calc_mean(vals)
    var = sum((x - m) ** 2 for x in vals) / (n - ddof)
    return math.sqrt(max(0.0, var))


def pearson_ic(x: Sequence[float], y: Sequence[float]) -> float:
    """Computes Pearson correlation coefficient (Information Coefficient).
    
    Guarantees division-by-zero safety (returns 0.0 on zero-variance series)
    and bounds output to [-1.0, 1.0].
    Optimized O(N) fast-path standard deviation and covariance without redundant allocations.
    """
    n = min(len(x), len(y))
    if n < 2:
        return 0.0
    
    # Fast path check for clean numerical inputs
    try:
        sum_x = 0.0
        sum_y = 0.0
        has_special = False
        for i in range(n):
            vx = float(x[i])
            vy = float(y[i])
            if math.isnan(vx) or math.isinf(vx) or math.isnan(vy) or math.isinf(vy):
                has_special = True
                break
            sum_x += vx
            sum_y += vy
            
        if not has_special:
            mx = sum_x / n
            my = sum_y / n
            ss_xx = 0.0
            ss_yy = 0.0
            ss_xy = 0.0
            for i in range(n):
                dx = float(x[i]) - mx
                dy = float(y[i]) - my
                ss_xx += dx * dx
                ss_yy += dy * dy
                ss_xy += dx * dy
            denom = math.sqrt(ss_xx * ss_yy)
            if denom < 1e-12:
                return 0.0
            r = ss_xy / denom
            if math.isnan(r) or math.isinf(r):
                return 0.0
            return max(-1.0, min(1.0, r))
    except Exception:
        pass

    # Robust fallback for inputs with NaN/Inf
    x_sub = [0.0 if math.isnan(float(v)) or math.isinf(float(v)) else float(v) for v in x[:n]]
    y_sub = [0.0 if math.isnan(float(v)) or math.isinf(float(v)) else float(v) for v in y[:n]]
    
    mx = sum(x_sub) / n
    my = sum(y_sub) / n
    ss_xx = sum((vx - mx) ** 2 for vx in x_sub)
    ss_yy = sum((vy - my) ** 2 for vy in y_sub)
    denom = math.sqrt(ss_xx * ss_yy)
    if denom < 1e-12:
        return 0.0
    ss_xy = sum((x_sub[i] - mx) * (y_sub[i] - my) for i in range(n))
    r = ss_xy / denom
    if math.isnan(r) or math.isinf(r):
        return 0.0
    return max(-1.0, min(1.0, r))


def fractional_ranks(vals: Sequence[float]) -> List[float]:
    """Pure standard library fractional ranking algorithm with average tie handling.
    
    Example:
      [10.0, 20.0, 20.0, 30.0] -> [1.0, 2.5, 2.5, 4.0]
      [5.0, 5.0, 5.0, 5.0, 5.0] -> [3.0, 3.0, 3.0, 3.0, 3.0]
    """
    n = len(vals)
    if n == 0:
        return []
    
    # Fast path for standard float sequences without NaN/Inf
    has_special = any(math.isnan(v) or math.isinf(v) for v in vals)
    if not has_special:
        idx = sorted(range(n), key=vals.__getitem__)
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i + 1
            v_i = vals[idx[i]]
            while j < n and abs(vals[idx[j]] - v_i) < 1e-12:
                j += 1
            avg_rank = (i + 1 + j) / 2.0
            for k in range(i, j):
                ranks[idx[k]] = avg_rank
            i = j
        return ranks

    # Robust path with NaN / Inf protection
    def sort_key(item: Tuple[int, float]) -> Tuple[int, float]:
        val = item[1]
        if math.isnan(val):
            return (0, 0.0)
        if math.isinf(val):
            return (1 if val < 0 else 3, 0.0)
        return (2, val)

    indexed = sorted(enumerate(vals), key=sort_key)
    ranks = [0.0] * n
    
    i = 0
    while i < n:
        j = i + 1
        v_i = indexed[i][1]
        while j < n:
            v_j = indexed[j][1]
            if math.isnan(v_i) and math.isnan(v_j):
                j += 1
            elif math.isinf(v_i) and math.isinf(v_j) and ((v_i > 0) == (v_j > 0)):
                j += 1
            elif not math.isnan(v_i) and not math.isnan(v_j) and not math.isinf(v_i) and not math.isinf(v_j) and abs(v_j - v_i) < 1e-12:
                j += 1
            else:
                break
        avg_rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[indexed[k][0]] = avg_rank
        i = j
    return ranks


def rank_ic(x: Sequence[float], y: Sequence[float]) -> float:
    """Computes Spearman Rank IC using pure Python fractional ranking."""
    n = min(len(x), len(y))
    if n < 2:
        return 0.0
    rx = fractional_ranks(x[:n])
    ry = fractional_ranks(y[:n])
    return pearson_ic(rx, ry)


def quantile_bins(vals: Sequence[float], n_bins: int = 5) -> List[int]:
    """Assigns each value to a quantile bucket 0..(n_bins - 1)."""
    n = len(vals)
    if n < n_bins:
        return [0] * n
    ranks = fractional_ranks(vals)
    bins = []
    for r in ranks:
        # rank r in [1.0, n]
        q = int((r - 1.0) / n * n_bins)
        q = min(n_bins - 1, max(0, q))
        bins.append(q)
    return bins


# ==============================================================================
# 2. Market Regime & State Classifier
# ==============================================================================

def classify_market_states(
    closes: Sequence[float],
    er_win: int = 48,
    vol_win: int = 96,
) -> List[Optional[str]]:
    """Classifies market regime into 4 states (strictly causal, zero lookahead):
    - trend_up: High Efficiency Ratio (ER >= 0.35) and upward direction
    - trend_down: High Efficiency Ratio (ER >= 0.35) and downward direction
    - vol_expand: Low ER and high historical volatility quantile (q >= 0.70)
    - vol_squeeze: Low volatility quantile (compression regime)
    
    Returns a list of state strings of length len(closes).
    """
    n = len(closes)
    out: List[Optional[str]] = [None] * n
    if n < 5:
        return out
    
    # Adaptive windows for shorter test sequences
    effective_er = min(er_win, max(4, n // 4))
    effective_vol = min(vol_win, max(8, n // 2))

    # 1. Rolling realized volatility (squared return sum)
    sq_sum = 0.0
    vol_hist: List[Optional[float]] = [None] * n
    for i in range(1, n):
        r = closes[i] / closes[i - 1] - 1.0 if closes[i - 1] > 0 else 0.0
        sq_sum += r * r
        if i > effective_vol:
            r_out = closes[i - effective_vol] / closes[i - effective_vol - 1] - 1.0 if closes[i - effective_vol - 1] > 0 else 0.0
            sq_sum -= r_out * r_out
        if i >= effective_vol and i - effective_vol >= 2:
            vol_hist[i] = math.sqrt(max(0.0, sq_sum) / effective_vol)

    # 2. Rolling path sum and ER with sliding window percentile tracking
    path_sum = 0.0
    window: List[float] = []
    window_start = effective_er

    for i in range(1, n):
        c_i = closes[i]
        c_prev = closes[i - 1]
        path_sum += abs(c_i - c_prev)
        if i > effective_er:
            path_sum -= abs(closes[i - effective_er] - closes[i - effective_er - 1])
        if i < effective_er:
            # Fallback for early warmup bars
            out[i] = "trend_up" if c_i >= c_prev else "trend_down"
            continue
        
        # Maintain sorted sliding window of valid historical volatility values
        min_k = max(effective_er, i - effective_vol)
        while window_start < min_k:
            old_val = vol_hist[window_start]
            if old_val is not None:
                idx = bisect.bisect_left(window, old_val)
                del window[idx]
            window_start += 1

        if i - 1 >= effective_er:
            new_val = vol_hist[i - 1]
            if new_val is not None:
                bisect.insort(window, new_val)

        vh = vol_hist[i]
        net = abs(c_i - closes[i - effective_er])
        er = (net / path_sum) if path_sum > 0 else 0.0
        
        if er >= 0.35:
            out[i] = "trend_up" if c_i >= closes[i - effective_er] else "trend_down"
        elif vh is not None:
            tot = len(window)
            if tot > 0 and (bisect.bisect_left(window, vh) / tot >= 0.70):
                out[i] = "vol_expand"
            else:
                out[i] = "vol_squeeze"
        else:
            out[i] = "vol_squeeze"
            
    return out


# ==============================================================================
# 3. Data Isolation Utilities
# ==============================================================================

def isolate_search_slice(
    rows: List[Dict[str, Any]],
    locked_fraction: float = 0.15,
) -> List[Dict[str, Any]]:
    """Physical Locked Set Isolation (Constitutional Constraint 2).
    Strictly cuts rows to search slice [0..0.85N], isolating the locked set.
    """
    if not rows:
        return []
    search_cut = int(len(rows) * (1.0 - locked_fraction))
    return rows[:search_cut]


# ==============================================================================
# 4. Discrete Factor Evaluation Engine
# ==============================================================================

def evaluate_discrete(
    rows: List[Dict[str, Any]],
    signals: Sequence[int],
    forward_bars: Sequence[int] = (1, 3, 5, 12, 24),
    states: Optional[Sequence[Optional[str]]] = None,
    isolate_search: bool = False,
    locked_fraction: float = 0.15,
) -> Dict[str, Any]:
    """Evaluates a discrete trading signal (s in {-1, 0, 1}).
    
    Calculates:
    - Event study forward return distributions across horizons h in forward_bars
    - State-dependent win rates under market regimes (trend_up, trend_down, vol_expand, vol_squeeze)
    - Signal turnover: mean absolute delta per bar sum(|s_t - s_{t-1}|) / (N - 1)
    - Active return profiles and spreads (Long +1 vs Short -1 vs Neutral 0)
    """
    if isolate_search:
        rows = isolate_search_slice(rows, locked_fraction)
        signals = signals[:len(rows)]

    n = min(len(rows), len(signals))
    all_regimes = ["trend_up", "trend_down", "vol_expand", "vol_squeeze"]

    if n < 2:
        return {
            "forward_returns": {},
            "win_rate": 0.0,
            "turnover": 0.0,
            "state_win_rates": {st: 0.0 for st in all_regimes},
            "state_edge": {st: {"win_rate": 0.0, "trades": 0, "wins": 0} for st in all_regimes},
            "active_stats": {"long_count": 0, "short_count": 0, "neutral_count": 0, "active_rate": 0.0},
            "quantile_returns": {"long": 0.0, "short": 0.0, "spread": 0.0},
            "n_bars": n,
        }

    closes = [float(r["close"]) for r in rows[:n]]
    
    # Classify market states if not provided
    if states is None:
        raw_states = classify_market_states(closes)
    else:
        raw_states = list(states[:n])

    # 1. Turnover calculation: mean(|s_t - s_{t-1}|)
    turnover = sum(abs(signals[t] - signals[t - 1]) for t in range(1, n)) / (n - 1)

    # 2. Event study forward returns across horizons
    forward_returns_map: Dict[Union[int, str], Dict[str, Any]] = {}
    
    for h in forward_bars:
        long_rets: List[float] = []
        short_rets: List[float] = []
        active_rets: List[float] = []
        
        for t in range(n - h):
            s = signals[t]
            p0 = closes[t]
            ph = closes[t + h]
            if p0 <= 0:
                continue
            ret_h = (ph / p0) - 1.0
            
            if s == 1:
                long_rets.append(ret_h)
                active_rets.append(ret_h)
            elif s == -1:
                short_rets.append(-ret_h)
                active_rets.append(-ret_h)

        l_mean = calc_mean(long_rets)
        s_mean = calc_mean(short_rets)
        act_mean = calc_mean(active_rets)
        act_std = calc_std(active_rets, ddof=0)
        wins = sum(1 for r in active_rets if r > 0)
        h_wr = (wins / len(active_rets)) if active_rets else 0.0
        h_sharpe = (act_mean / act_std) if act_std > 1e-12 else 0.0

        stats = {
            "horizon": h,
            "mean_return": round(act_mean, 6),
            "long_mean": round(l_mean, 6),
            "short_mean": round(s_mean, 6),
            "win_rate": round(h_wr, 4),
            "sharpe_raw": round(h_sharpe, 4),
            "active_count": len(active_rets),
            "long_count": len(long_rets),
            "short_count": len(short_rets),
        }
        forward_returns_map[h] = stats
        forward_returns_map[str(h)] = stats

    # Primary 1-bar win rate
    primary_wr = 0.0
    if 1 in forward_returns_map:
        primary_wr = forward_returns_map[1]["win_rate"]
    elif forward_bars and forward_bars[0] in forward_returns_map:
        primary_wr = forward_returns_map[forward_bars[0]]["win_rate"]
    else:
        act_1_wins = sum(1 for t in range(n - 1) if signals[t] != 0 and signals[t] * (closes[t + 1] - closes[t]) > 0)
        act_1_tot = sum(1 for t in range(n - 1) if signals[t] != 0)
        primary_wr = (act_1_wins / act_1_tot) if act_1_tot > 0 else 0.0

    # 3. State-dependent win rates (h=1)
    state_win_rates: Dict[str, float] = {}
    state_edge: Dict[str, Dict[str, Any]] = {}
    
    for st in all_regimes:
        st_wins = 0
        st_total = 0
        for t in range(n - 1):
            if raw_states[t] == st and signals[t] != 0:
                st_total += 1
                if signals[t] * (closes[t + 1] - closes[t]) > 0:
                    st_wins += 1
        st_wr = (st_wins / st_total) if st_total > 0 else 0.0
        state_win_rates[st] = round(st_wr, 4)
        state_edge[st] = {
            "win_rate": round(st_wr, 4),
            "trades": st_total,
            "wins": st_wins,
        }

    # 4. Active state counts
    long_cnt = sum(1 for s in signals[:n] if s == 1)
    short_cnt = sum(1 for s in signals[:n] if s == -1)
    neutral_cnt = sum(1 for s in signals[:n] if s == 0)
    act_rate = (long_cnt + short_cnt) / n if n > 0 else 0.0

    long_1m = forward_returns_map.get(1, {}).get("long_mean", 0.0)
    short_1m = forward_returns_map.get(1, {}).get("short_mean", 0.0)

    return {
        "forward_returns": forward_returns_map,
        "win_rate": round(primary_wr, 4),
        "turnover": round(turnover, 4),
        "state_win_rates": state_win_rates,
        "state_edge": state_edge,
        "active_stats": {
            "long_count": long_cnt,
            "short_count": short_cnt,
            "neutral_count": neutral_cnt,
            "active_rate": round(act_rate, 4),
        },
        "quantile_returns": {
            "long": round(long_1m, 6),
            "short": round(short_1m, 6),
            "spread": round(long_1m - short_1m, 6),
        },
        "n_bars": n,
    }


# ==============================================================================
# 5. Continuous Factor Evaluation Engine
# ==============================================================================

def evaluate_continuous(
    rows: List[Dict[str, Any]],
    factor_values: Sequence[float],
    forward_bars: int = 1,
    states: Optional[Sequence[Optional[str]]] = None,
    isolate_search: bool = False,
    locked_fraction: float = 0.15,
) -> Dict[str, Any]:
    """Evaluates a continuous alpha factor.
    
    Calculates:
    - Pearson Information Coefficient (IC) with forward returns
    - Spearman Rank IC with pure Python fractional ranking
    - Quantile layering (Q1..Q5) and top-bottom spread (Q5 - Q1)
    - State-dependent ICs across market regimes (trend_up, trend_down, vol_expand, vol_squeeze)
    - Multi-lag factor autocorrelation decay curve
    """
    if isolate_search:
        rows = isolate_search_slice(rows, locked_fraction)
        factor_values = factor_values[:len(rows)]

    n = min(len(rows), len(factor_values))
    all_regimes = ["trend_up", "trend_down", "vol_expand", "vol_squeeze"]

    if n < forward_bars + 2:
        return {
            "ic": 0.0,
            "rank_ic": 0.0,
            "quantile_returns": {
                "Q1": 0.0, "Q2": 0.0, "Q3": 0.0, "Q4": 0.0, "Q5": 0.0,
                0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0,
                "spread": 0.0, "monotonic": False,
            },
            "state_ic": {st: {"ic": 0.0, "rank_ic": 0.0, "count": 0} for st in all_regimes},
            "autocorrelation": {},
            "turnover": 0.0,
            "n_bars": n,
        }

    closes = [float(r["close"]) for r in rows[:n]]
    
    # Classify market states if not provided
    if states is None:
        raw_states = classify_market_states(closes)
    else:
        raw_states = list(states[:n])

    # 1. Forward returns
    h = forward_bars
    f_sub = [float(v) for v in factor_values[:n - h]]
    rets = [(closes[t + h] / closes[t] - 1.0) if closes[t] > 0 else 0.0 for t in range(n - h)]

    # 2. Pearson IC & Spearman Rank IC
    ic_val = pearson_ic(f_sub, rets)
    rx = fractional_ranks(f_sub)
    ry = fractional_ranks(rets)
    rank_ic_val = pearson_ic(rx, ry)

    # 3. Quantile Layering (Q1..Q5) - reuse precalculated ranks
    len_f = len(f_sub)
    if len_f >= 5:
        bins = [min(4, max(0, int((r - 1.0) / len_f * 5))) for r in rx]
    else:
        bins = [0] * len_f
    q_rets: Dict[int, List[float]] = {q: [] for q in range(5)}
    for b, r in zip(bins, rets):
        q_rets[b].append(r)

    q_means = [calc_mean(q_rets[q]) for q in range(5)]
    q_spread = q_means[4] - q_means[0]
    
    # Monotonicity check
    is_monotonic_asc = all(q_means[i] <= q_means[i + 1] for i in range(4))
    is_monotonic_desc = all(q_means[i] >= q_means[i + 1] for i in range(4))
    is_monotonic = is_monotonic_asc or is_monotonic_desc

    quantile_returns: Dict[Union[str, int], Any] = {
        "Q1": round(q_means[0], 6),
        "Q2": round(q_means[1], 6),
        "Q3": round(q_means[2], 6),
        "Q4": round(q_means[3], 6),
        "Q5": round(q_means[4], 6),
        0: round(q_means[0], 6),
        1: round(q_means[1], 6),
        2: round(q_means[2], 6),
        3: round(q_means[3], 6),
        4: round(q_means[4], 6),
        "spread": round(q_spread, 6),
        "monotonic": is_monotonic,
    }

    # 4. State-dependent ICs (Single-pass grouping O(N) instead of 4 passes)
    st_f_map: Dict[str, List[float]] = {st: [] for st in all_regimes}
    st_rets_map: Dict[str, List[float]] = {st: [] for st in all_regimes}
    for t in range(n - h):
        st = raw_states[t]
        if st in st_f_map:
            st_f_map[st].append(f_sub[t])
            st_rets_map[st].append(rets[t])

    state_ic: Dict[str, Dict[str, Any]] = {}
    for st in all_regimes:
        st_f = st_f_map[st]
        st_rets = st_rets_map[st]
        if len(st_f) >= 3:
            s_ic = pearson_ic(st_f, st_rets)
            s_rank_ic = rank_ic(st_f, st_rets)
        else:
            s_ic = 0.0
            s_rank_ic = 0.0
            
        state_ic[st] = {
            "ic": round(s_ic, 4),
            "rank_ic": round(s_rank_ic, 4),
            "count": len(st_f),
        }

    # 5. Factor Autocorrelation Decay Curve
    autocorrelation: Dict[Union[int, str], float] = {}
    lags = [1, 2, 3, 5, 10, 20]
    for lag in lags:
        if n > lag + 2:
            ac = pearson_ic(factor_values[lag:n], factor_values[:n - lag])
            autocorrelation[lag] = round(ac, 4)
            autocorrelation[str(lag)] = round(ac, 4)

    # 6. Factor value delta turnover
    delta_turnover = sum(abs(factor_values[t] - factor_values[t - 1]) for t in range(1, n)) / (n - 1)

    return {
        "ic": round(ic_val, 4),
        "rank_ic": round(rank_ic_val, 4),
        "quantile_returns": quantile_returns,
        "state_ic": state_ic,
        "autocorrelation": autocorrelation,
        "turnover": round(delta_turnover, 4),
        "n_bars": n,
    }


# ==============================================================================
# 6. Inter-Factor Correlation Matrix & Redundancy Detection
# ==============================================================================

def compute_correlation_matrix(
    factor_dict: Dict[str, Sequence[float]],
    threshold: float = 0.85,
) -> Dict[str, Any]:
    """Computes symmetric K x K Pearson correlation matrix across factors.
    
    Identifies redundant pairs with |rho| > threshold (default 0.85).
    """
    names = sorted(list(factor_dict.keys()))
    k = len(names)
    matrix = [[0.0] * k for _ in range(k)]
    matrix_dict: Dict[str, Dict[str, float]] = {n: {} for n in names}
    redundant_pairs: List[Tuple[str, str, float]] = []
    high_correlation_pairs: List[Dict[str, Any]] = []

    for i in range(k):
        name_i = names[i]
        matrix[i][i] = 1.0
        matrix_dict[name_i][name_i] = 1.0
        
        for j in range(i + 1, k):
            name_j = names[j]
            corr = pearson_ic(factor_dict[name_i], factor_dict[name_j])
            rounded_corr = round(corr, 6)
            
            matrix[i][j] = rounded_corr
            matrix[j][i] = rounded_corr
            matrix_dict[name_i][name_j] = rounded_corr
            matrix_dict[name_j][name_i] = rounded_corr
            
            if abs(corr) > threshold:
                redundant_pairs.append((name_i, name_j, rounded_corr))
                high_correlation_pairs.append({
                    "factor_a": name_i,
                    "factor_b": name_j,
                    "correlation": rounded_corr,
                })

    return {
        "factors": names,
        "matrix": matrix,
        "matrix_dict": matrix_dict,
        "redundant_pairs": redundant_pairs,
        "high_correlation_pairs": high_correlation_pairs,
        "threshold": threshold,
        "k": k,
    }


# ==============================================================================
# 7. Evaluation Pool & JSON Persistence Utilities
# ==============================================================================

def save_factor_eval_report(
    report_data: Dict[str, Any],
    output_path: Union[str, Path] = "factor_eval.json",
) -> str:
    """Atomically exports factor evaluation metrics to factor_eval.json."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(".tmp")
    
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)
        
    temp_path.replace(path)
    return str(path)


def evaluate_factor_pool(
    discrete_signals: Dict[str, Sequence[int]],
    continuous_factors: Dict[str, Sequence[float]],
    rows: List[Dict[str, Any]],
    output_file: Optional[Union[str, Path]] = None,
    isolate_search: bool = True,
    locked_fraction: float = 0.15,
) -> Dict[str, Any]:
    """Runs dual-channel evaluation across an entire pool of candidate factors."""
    if isolate_search:
        eval_rows = isolate_search_slice(rows, locked_fraction)
    else:
        eval_rows = rows

    discrete_evals = {}
    for name, sig in discrete_signals.items():
        discrete_evals[name] = evaluate_discrete(eval_rows, sig)

    continuous_evals = {}
    for name, factor_vals in continuous_factors.items():
        continuous_evals[name] = evaluate_continuous(eval_rows, factor_vals)

    # Compute correlation matrices
    corr_matrix_cont = compute_correlation_matrix(continuous_factors) if continuous_factors else {}
    corr_matrix_disc = compute_correlation_matrix({k: [float(x) for x in v] for k, v in discrete_signals.items()}) if discrete_signals else {}

    report = {
        "symbol": "BTCUSDT",
        "n_bars_evaluated": len(eval_rows),
        "discrete_factors": discrete_evals,
        "continuous_factors": continuous_evals,
        "continuous_correlation": corr_matrix_cont,
        "discrete_correlation": corr_matrix_disc,
    }

    if output_file:
        save_factor_eval_report(report, output_file)

    return report


# ==============================================================================
# 接线层（2026-09-12 架构审查 P0-①）：把评估能力接进生产路径
# ==============================================================================
# 背景（实测）：本模块此前是**孤儿** —— `evaluate_factor_pool` /
# `save_factor_eval_report` 全仓**零调用者**，且其输出 schema
# （`discrete_factors`/`continuous_factors`/`*_correlation`）与读者
# `nodes/strategy.py::_candidate_factor_pool()` 期望的 `active_factors`
# **交集只有 `symbol`** ⇒ 没有任何路径能产出 `evolution/factor_eval.json`
# ⇒ 该文件永不刷新（停在 2026-09-02）⇒ 读者拿不到"活跃因子"，于是把
# **全量 846 个注册因子**直接追加进池 ⇒ **846 个均匀抽样、仅 5 个有评估**
# （遗留问题 D3）。
#
# 本段补上缺失的那一环：**选择器 + 可执行入口**，输出严格对齐读者契约。
#
# 成本实测（BTCUSDT 15m / 100k bar / 单进程）：单因子约 0.66s ⇒ 846 个约 9.3 分钟，
# **可每日全量刷新一次，无需轮转分批**。
#
# 内存纪律（关键）：阶段一**流式**逐因子处理、**只保留标量结果**（不保留序列）；
# 阶段二只对 |IC| 前 K 名在**受限窗口**上重算信号并算相关性 ⇒
# 峰值内存与注册因子总数无关（否则 846×100k 个 Python float 会直接打爆 2C4G）。
#
# 前视纪律：因子筛选只使用 `isolate_search_slice`（剔除锁定段），且 IC 口径为
# "第 i 根 bar 的信号 ↔ i→i+h 的前向收益"，不做任何跨期对齐。

ACTIVE_IC_THRESHOLD = 0.005       # 与历史 factor_eval.json 的 governance 一致
ACTIVE_CORR_THRESHOLD = 0.85      # 与历史 governance 一致
ACTIVE_MAX_FACTORS = 48           # D-143: 25 -> 48，配合每族上限释放多族覆盖
ACTIVE_MAX_PER_FAMILY = 6         # D-143: 单一指标族上限，防止单族垄断活跃面
CORR_WINDOW_BARS = 20000          # 相关性重算窗口（内存上限，与注册表规模无关）
TOP_K_FOR_CORR = 60               # 只对 |IC| 前 K 名做相关性去冗余
# 结构冗余/冲突判据的最小共激活样本量：低于此值一致率不可靠（1~3 次共激活算出
# 0.0/1.0 属噪声），故要求共激活 bar 数达到该阈值才据以剔除。
STRUCT_MIN_CO = 50
# ── 因子可用性前置条件（2026-09-12）──────────────────────────────────────────
# 实测缺陷：活跃池 25 个因子中，**6 个在 10 万 bar 内几乎不激活**
#   （active_rate = 0.0000 ×5、0.0001 ×1；health 的一批 active_rate ≥ 0.0841，相差 840 倍）。
# 而它们却带着 |IC| ≈ 0.02~0.03 通过了 IC 门 —— 因为 `signal_ic_ir` 是
# **按 5,000 bar 分块、跳过信号恒定的块**再取均值：
#     size = n // 20; if len(set(xs)) < 2: continue      # 该块无变化 → 跳过
# 稀疏因子绝大多数块被跳过，IC 只由**含激活的一两个块**撑起，
# 而 `ir = mean/sd` 在只有 1~2 个块时**毫无统计意义**
# （实测 `cvd_squeeze_ignition_v1` active_rate=0.0000 却 ir=-9.987 —— 典型小样本伪值）。
#
# ⇒ 前置条件（第一性原理）：**IC 是"测量"，测量必须有样本支撑**。
#   一个在 10 万 bar 内只触发个位数的因子，其 IC 不可作为证据；
#   且它进入组合后会直接造成 E1「零激活配重」（名义多因子、实质单因子）。
# 阈值依据：**实测有 840 倍间隔**（死因子 ≤1e-4，健康因子 ≥0.0841），取 0.01 留 8 倍余量。
ACTIVE_MIN_ACTIVE_RATE = 0.01
ACTIVE_MIN_TURNOVER = 1e-6        # 信号从不变化 ⇒ 不可交易，同属不可用


def _forward_returns(rows: List[Dict[str, Any]], h: int = 1) -> List[float]:
    """h 根 bar 的前向收益序列（最后一根置 0，不构成前视：i 只用 i+h）。"""
    n = len(rows)
    out = [0.0] * n
    for i in range(n - h):
        try:
            c0 = float(rows[i]["close"])
            c1 = float(rows[i + h]["close"])
        except (KeyError, TypeError, ValueError):
            continue
        out[i] = (c1 / c0 - 1.0) if c0 else 0.0
    return out


def signal_ic_ir(signals: Sequence[int], rows: List[Dict[str, Any]],
                 chunks: int = 20, h: int = 1) -> Dict[str, Any]:
    """信号的信息系数 IC 与其 IR（IC 均值/标准差），用于给离散因子排序。

    离散因子（0/±1，沙箱插件的主流形态）拿不到 `evaluate_continuous` 的 ic，
    故此处直接用信号本身作 x 与 h-bar 前向收益作 y 算 Rank IC；
    IR 用分块 IC 的均值/标准差衡量**稳定性**（与因子评估的行业惯例一致）。
    """
    fwd = _forward_returns(rows, h)
    n = min(len(signals), len(fwd))
    if n < chunks * 4:
        return {"ic": 0.0, "ir": 0.0, "ic_chunks": 0}
    size = n // chunks
    ics: List[float] = []
    for k in range(chunks):
        a, b = k * size, (k + 1) * size
        xs = [float(x) for x in signals[a:b]]
        if len(set(xs)) < 2:          # 该块无变化 → IC 无定义，跳过
            continue
        try:
            v = rank_ic(xs, fwd[a:b])
        except Exception:             # noqa: BLE001
            continue
        if v == v and v is not None:  # 排除 NaN
            ics.append(float(v))
    if not ics:
        return {"ic": 0.0, "ir": 0.0, "ic_chunks": 0}
    m = calc_mean(ics)
    sd = calc_std(ics)
    return {"ic": round(m, 5), "ir": round(m / sd, 4) if sd > 1e-12 else 0.0,
            "ic_chunks": len(ics)}


def infer_factor_family(item: Any, registry: Optional[Dict[str, Any]] = None) -> str:
    """Infer normalized indicator family from entry/registry metadata or name prefix."""
    fid = ""
    if isinstance(item, dict):
        fam = str(item.get("family") or "").strip()
        if fam:
            return fam.lower()
        fid = str(item.get("factor") or item.get("name") or "").strip()
    else:
        fid = str(item or "").strip()
    base = fid.split("@", 1)[0].strip()
    if registry and isinstance(registry, dict):
        meta = registry.get(base)
        if isinstance(meta, dict) and str(meta.get("family") or "").strip():
            return str(meta["family"]).strip().lower()
    norm = re.sub(r"_v\d+.*$", "", base.lower())
    prefix = norm.split("_", 1)[0].strip()
    return prefix or base.lower() or "unknown"


def cap_active_factors_diverse(
    items: Sequence[Dict[str, Any]],
    max_total: int = ACTIVE_MAX_FACTORS,
    max_per_family: int = ACTIVE_MAX_PER_FAMILY,
    family_fn: Optional[Any] = None,
) -> List[Dict[str, Any]]:
    """Sort candidates by -abs(ic) and cap total while strictly enforcing per-family diversity."""
    if not items or max_total <= 0:
        return []
    ordered = sorted(
        (x for x in items if isinstance(x, dict)),
        key=lambda x: -abs(float(x.get("ic") or 0.0)),
    )
    get_fam = family_fn or infer_factor_family
    cap_fam = int(max_per_family) if max_per_family and int(max_per_family) > 0 else int(max_total)
    fam_counts: Dict[str, int] = {}
    selected: List[Dict[str, Any]] = []
    for item in ordered:
        if len(selected) >= max_total:
            break
        fam = str(get_fam(item) or "unknown").strip().lower() or "unknown"
        if fam_counts.get(fam, 0) >= cap_fam:
            continue
        fam_counts[fam] = fam_counts.get(fam, 0) + 1
        selected.append(item)
    return selected


def _signal_of(name: str, rows, closes, highs, lows, vols, symbol: str = "BTCUSDT"):
    """取某因子的离散信号序列；不可用返回 None（诚实跳过，不伪造）。"""
    import factor_combo as fc
    try:
        params = {"_symbol": symbol} if symbol else {}
        return fc.compute_factor_series(
            {"name": name, "weight": 1.0, "params": params},
            rows, closes, highs, lows, vols)
    except Exception:  # noqa: BLE001 —— 因子不可加载/参数缺失 → 跳过（不伪造）
        return None


def _evaluation_universe() -> List[str]:
    """评估宇宙 = **全量可加载因子**（`factor_combo.known_factor_names()`）。

    ★ 绝不能用 `strategy._candidate_factor_pool()` 作为评估输入 ——
    那会形成**自指死锁**：

        factor_eval.json(活跃 25) → _candidate_factor_pool()(被门控为 25)
            → factor_eval 只评估这 25 个 → factor_eval.json(仍是这 25 个)

    即：**新注册的因子永远进不了活跃集，搜索面被永久冻结**。
    这不是假设 —— 实测已复现：把门控其一的 `strategy.py` 先部署后触发的刷新
    只评估了 **12** 个因子（当时的活跃面 + CEO 优先级），而用全量宇宙的同一命令
    评估了 **849** 个。**评估的输入空间必须独立于评估的输出。**

    `known_factor_names()` 恰好是"判真即可加载"的全集（注册表 ∪ 内置 SIGNALS
    减去非组件名），且**已排除 c1122 隔离因子**，故为正确的宇宙。
    """
    try:
        import factor_combo as fc
        names = set(fc.known_factor_names())
    except Exception:  # noqa: BLE001
        names = set()
    if not names:
        # 兜底：宇宙不可得时退回注册表（仍不使用被门控的池）
        try:
            import signal_sandbox
            names = set(signal_sandbox.load_registry().keys())
        except Exception:  # noqa: BLE001
            names = set()
    return sorted(names)


def evaluate_registry_factors(rows, tf: str = "15m", limit: Optional[int] = None,
                              factors: Optional[Sequence[str]] = None,
                              verbose: bool = False,
                              symbol: str = "BTCUSDT") -> List[Dict[str, Any]]:
    """阶段一：**流式**逐因子评估，只返回标量结果（不保留任何序列）。

    输入默认取 `_evaluation_universe()`（**全量**可加载因子），
    **不取** `strategy._candidate_factor_pool()` —— 见 `_evaluation_universe`
    里关于自指死锁的说明。

    返回 [{factor, tf, ic, ir, ic_chunks, turnover, spread, win_rate,
           active_rate, n_bars, ok}]，按 |IC| 降序。
    """
    pool = list(factors) if factors else _evaluation_universe()
    if limit:
        pool = pool[:limit]
    eval_rows = isolate_search_slice(rows, 0.15)
    closes = [float(r["close"]) for r in rows]
    highs = [float(r["high"]) for r in rows]
    lows = [float(r["low"]) for r in rows]
    vols = [float(r["volume"]) for r in rows]

    out: List[Dict[str, Any]] = []
    for i, name in enumerate(pool, 1):
        sig = _signal_of(name, rows, closes, highs, lows, vols, symbol=symbol)
        if not sig or len(sig) != len(closes):
            out.append({"factor": "%s@%s" % (name, tf), "tf": tf, "ok": False})
            continue
        try:
            ev = evaluate_discrete(eval_rows, sig)
        except Exception:  # noqa: BLE001
            out.append({"factor": "%s@%s" % (name, tf), "tf": tf, "ok": False})
            continue
        ic = signal_ic_ir(sig, eval_rows)  # 2026-09-13 审计修复 P0-3：IC 只准用剔除锁定段的评估面
        out.append({
            "factor": "%s@%s" % (name, tf), "tf": tf, "ok": True,
            "ic": ic["ic"], "ir": ic["ir"], "ic_chunks": ic["ic_chunks"],
            "turnover": ev.get("turnover", 0.0),
            "win_rate": ev.get("win_rate", 0.0),
            "spread": (ev.get("quantile_returns") or {}).get("spread", 0.0),
            "active_rate": (ev.get("active_stats") or {}).get("active_rate", 0.0),
            "n_bars": ev.get("n_bars", 0),
        })
        if verbose and i % 50 == 0:
            print("  ...已评估 %d/%d" % (i, len(pool)), flush=True)
    out.sort(key=lambda d: -abs(d.get("ic") or 0.0))
    return out


def evaluate_factors_multi_tf(
    bars_by_tf: Dict[str, List[Dict[str, Any]]],
    factors: Optional[Sequence[str]] = None,
    limit: Optional[int] = None,
    verbose: bool = False,
    symbol: str = "BTCUSDT",
    prefer_tf: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Evaluate candidate factors across multiple timeframes strictly on [0..0.85N] search slices.

    Picks the best-|IC| timeframe per base factor (breaking exact ties in favor of `prefer_tf` if given).
    """
    best_by_base: Dict[str, Tuple[Tuple[int, float, int], Dict[str, Any]]] = {}
    for cand_tf, tf_rows in (bars_by_tf or {}).items():
        if not tf_rows:
            continue
        evals = evaluate_registry_factors(
            tf_rows, tf=cand_tf, limit=limit, factors=factors,
            verbose=verbose, symbol=symbol,
        )
        for item in evals:
            if not isinstance(item, dict):
                continue
            fid = str(item.get("factor") or "")
            base = fid.rsplit("@", 1)[0]
            if not base:
                continue
            eff_tf = str(item.get("tf") or cand_tf)
            rank_key = (
                1 if item.get("ok") else 0,
                abs(float(item.get("ic") or 0.0)),
                1 if (prefer_tf and eff_tf == prefer_tf) else 0,
            )
            prev = best_by_base.get(base)
            if prev is None or rank_key > prev[0]:
                enriched = dict(item)
                enriched["tf"] = eff_tf
                enriched["best_tf"] = eff_tf
                best_by_base[base] = (rank_key, enriched)
    out = [pair[1] for pair in best_by_base.values()]
    out.sort(key=lambda d: -abs(float(d.get("ic") or 0.0)))
    return out


def select_active_factors(evals: List[Dict[str, Any]], rows,
                          ic_threshold: float = ACTIVE_IC_THRESHOLD,
                          corr_threshold: float = ACTIVE_CORR_THRESHOLD,
                          max_active: int = ACTIVE_MAX_FACTORS,
                          top_k_for_corr: int = TOP_K_FOR_CORR,
                          max_per_family: int = ACTIVE_MAX_PER_FAMILY) -> Dict[str, Any]:
    """阶段二：IC 门限筛选 + 相关性去冗余 + 上限截断 → `active_factors`。

    去冗余的必要性：IC 达标但彼此高度相关的因子不提供信息增益，只会让
    `weighted_score` 重复计量同一信息（架构审查已确认"完全冗余"是真实失效模式）。
    **只对 |IC| 前 K 名**在受限窗口上算相关性 —— 内存与注册表规模解耦。
    """
    passed = [e for e in evals if e.get("ok") and abs(e.get("ic") or 0.0) >= ic_threshold]

    # ── 因子可用性前置过滤（2026-09-12）───────────────────────────────────────
    # IC 是测量，测量必须有样本支撑。实测：池内 6 个因子在 10 万 bar 内
    # active_rate ≤ 0.0001（几乎不激活），却以 |IC|≈0.02~0.03 过了 IC 门 ——
    # 因为 `signal_ic_ir` 跳过信号恒定的 5,000-bar 块，稀疏因子的 IC 只由
    # 一两个块撑起，`ir=mean/sd` 在 1~2 个块时无统计意义（如 ir=-9.987）。
    # 且这类因子进入组合后**直接造成 E1「零激活配重」**（名义多因子、实质单因子）。
    # ⇒ 在 IC 门之前先做"能不能用"的前置判断。
    _inactive = [e for e in passed
                 if float(e.get("active_rate") or 0.0) < ACTIVE_MIN_ACTIVE_RATE
                 or float(e.get("turnover") or 0.0) < ACTIVE_MIN_TURNOVER]
    if _inactive:
        passed = [e for e in passed if e not in _inactive]

    top = passed[:max(1, top_k_for_corr)]

    # 受限窗口上重算信号（内存上限固定）——同 P0-3：去冗余窗口亦不得含锁定段，
    # 在本函数作用域内自行做锁定集隔离（select_active_factors 只接收全量 rows）
    _iso_rows = isolate_search_slice(rows, 0.15)
    win = _iso_rows[-CORR_WINDOW_BARS:] if len(_iso_rows) > CORR_WINDOW_BARS else _iso_rows
    closes = [float(r["close"]) for r in win]
    highs = [float(r["high"]) for r in win]
    lows = [float(r["low"]) for r in win]
    vols = [float(r["volume"]) for r in win]
    _sig_cache: Dict[str, Any] = {}

    def _sig_of(factor: str):
        """**按需**计算某因子在窗口上的信号。

        ★ 2026-09-12 重要修正：此前只对 `passed[:TOP_K_FOR_CORR]`（前 60 名）**预先**算信号，
        而下面的贪心循环遍历的是**全部** `passed`（当前 **390** 个）。
        对不在前 60 的因子，`sig_map.get()` 返回 `None` ⇒ `_pair_corr` / `_pair_agreement`
        双双返回「无冗余」⇒ **排名 61+ 的因子完全绕过去冗余**。

        **生产实测后果**：去冗余口径修复上线后，新池上仍残留 **104 对**被组合层判为
        E3/E4 的因子对，其中 **83 对在窗口下本来就能被剔除** —— 只因它不在前 60 才漏掉。
        （定位手法：逐对打印"窗口内共激活 vs 全序列共激活"，见 §15.6。）

        改为**惰性计算**：只有真正参与比较的因子才付出算力
        （约 25 已选 + 48 被剔 ≈ 73 次，每次约 0.1s ⇒ ~7 秒，可接受）。
        """
        if factor not in _sig_cache:
            base = str(factor).rsplit("@", 1)[0]
            s = _signal_of(base, win, closes, highs, lows, vols)
            _sig_cache[factor] = ([float(x) for x in s]
                                  if s and len(s) == len(closes) else None)
        return _sig_cache[factor]

    # 预热 IC 前 K 名：相关性矩阵需要一批信号，且它们本就是 IC 最强者
    for e in top:
        _sig_of(e["factor"])
    sig_map: Dict[str, Sequence[int]] = {k: v for k, v in _sig_cache.items() if v}

    # ── 全序列结构判据的位掩码缓存（2026-09-12）──────────────────────────────
    # 动机（实测）：结构判据原在**尾部 20k 窗口**上算一致率，而组合层
    # `combo_structure` 用**全序列**。逐对实测：剩余 65 对分歧中
    # **窗口下可被剔除 = 0、窗口漏判 = 65（100%）** ⇒ 完全由该口径差造成。
    #
    # 代价设计：若对每一对做 O(n) 逐 bar 扫描，3025 对 × 175320 bar ≈ 5.3e8 次操作，
    # 纯 Python 不可接受。故把信号压成 **int 位掩码**，用
    # `(ma & mb).bit_count()` 在 **C 速度**下求共激活数（D-006：仅用标准库，
    # `int.bit_count()` 自 Python 3.10 起可用）。
    _closes_full = [float(r["close"]) for r in rows]
    _highs_full = [float(r["high"]) for r in rows]
    _lows_full = [float(r["low"]) for r in rows]
    _vols_full = [float(r["volume"]) for r in rows]
    _mask_cache: Dict[str, Any] = {}

    def _masks_of(factor: str):
        """返回 (active, pos, neg) 三个 int 位掩码；不可用时 None。"""
        if factor not in _mask_cache:
            base = str(factor).rsplit("@", 1)[0]
            s = _signal_of(base, rows, _closes_full, _highs_full,
                           _lows_full, _vols_full)
            if not s or len(s) != len(_closes_full):
                _mask_cache[factor] = None
            else:
                nb = (len(s) + 7) // 8
                ba = bytearray(nb)
                bp = bytearray(nb)
                bn = bytearray(nb)
                for i, x in enumerate(s):
                    if x:
                        ba[i >> 3] |= 1 << (i & 7)
                        if x > 0:
                            bp[i >> 3] |= 1 << (i & 7)
                        else:
                            bn[i >> 3] |= 1 << (i & 7)
                _mask_cache[factor] = (int.from_bytes(ba, "little"),
                                       int.from_bytes(bp, "little"),
                                       int.from_bytes(bn, "little"))
        return _mask_cache[factor]

    corr: Dict[str, Any] = {}
    high_pairs: List[Dict[str, Any]] = []
    if len(sig_map) >= 2:
        try:
            cm = compute_correlation_matrix(sig_map, threshold=corr_threshold)
            corr = cm.get("matrix", cm) if isinstance(cm, dict) else {}
            for p in (cm.get("high_correlation_pairs") or []) if isinstance(cm, dict) else []:
                high_pairs.append(p)
        except Exception:  # noqa: BLE001 —— 相关性失败不阻塞筛选（退化为只按 IC 选）
            corr = {}

    # 贪心去冗余：按 |IC| 降序，与已选因子相关性 > 门限则丢弃
    def _pair_corr(a: str, b: str) -> float:
        try:
            va, vb = _sig_of(a), _sig_of(b)      # ★ 惰性：不再受 top-K 截断
            if not va or not vb:
                return 0.0
            n = min(len(va), len(vb))
            ma, mb = calc_mean(va[:n]), calc_mean(vb[:n])
            num = sum((va[i] - ma) * (vb[i] - mb) for i in range(n))
            da = sum((va[i] - ma) ** 2 for i in range(n)) ** 0.5
            db = sum((vb[i] - mb) ** 2 for i in range(n)) ** 0.5
            return abs(num / (da * db)) if da > 1e-12 and db > 1e-12 else 0.0
        except Exception:  # noqa: BLE001
            return 0.0

    # ── 结构冗余/冲突判据（2026-09-12 新增）───────────────────────────────────
    # 实测（ARCHITECTURE_REVIEW §14.5）：选择器原用「受限窗口**原始信号 Pearson**」，
    # 而组合层 `combo_structure` 用「**全序列共激活 bar 的一致率**」—— 两个不同的量。
    # 300 个因子对中 **109 对（36%）口径分歧**，例如
    #   squeeze_release_brk_v1 × taker_break_confirm_v2：
    #       |r| = 0.7096（< 0.85 ⇒ 未剔除）但一致率 **1.0**、共激活 12323（完全冗余）
    #   taker_delta_reversal_v1_v1 × velocity_exhaustion_flip_v1：
    #       |r| = 0.6026（未剔除）但一致率 **0.0**、共激活 56793（恒反向）
    # ⇒ 这些因子进池后**必然**产出 E3/E4 结构性失效的组合，进而被 D-045 的结构先验
    #   折减到单因子档次（credibility 0.35）—— 一个"选出来就是为了被折减"的闭环。
    #
    # 处置：**改用与组合层同一判据**（共激活一致率）——『按将被检验的指标去优化』。
    # Pearson 保留：它负责**连续型**因子的相关性冗余；一致率负责**离散/脉冲型**的结构冗余。
    def _pair_agreement(a: str, b: str):
        """返回 (共激活 bar 数, 一致率 | None)。

        **全序列**口径（与 `combo_structure.analyze` 一致），用位掩码求交：
        实测剩余 65 对分歧**全部**源于"窗口 vs 全序列"，故此处不再用窗口。
        """
        try:
            ma, mb = _masks_of(a), _masks_of(b)
            if not ma or not mb:
                return 0, None
            aa, pa, na_ = ma
            ab, pb, nb_ = mb
            co = (aa & ab).bit_count()
            same = ((pa & pb) | (na_ & nb_)).bit_count()
            return co, (same / co if co else None)
        except Exception:  # noqa: BLE001
            return 0, None

    selected: List[Dict[str, Any]] = []
    dropped_redundant: List[Dict[str, Any]] = []
    fam_counts: Dict[str, int] = {}
    cap_fam = int(max_per_family) if max_per_family and int(max_per_family) > 0 else int(max_active)
    for e in passed:
        if len(selected) >= max_active:
            break
        fam = infer_factor_family(e)
        if fam_counts.get(fam, 0) >= cap_fam:
            continue
        redundant_with = None
        for s in selected:
            if _pair_corr(e["factor"], s["factor"]) > corr_threshold:
                redundant_with = s["factor"]
                break
            _co, _ag = _pair_agreement(e["factor"], s["factor"])
            if _co >= STRUCT_MIN_CO and _ag in (0.0, 1.0):
                redundant_with = "%s(结构%s)" % (
                    s["factor"], "全冗余" if _ag == 1.0 else "恒反向")
                break
        if redundant_with:
            dropped_redundant.append({"factor": e["factor"], "redundant_with": redundant_with,
                                      "ic": e.get("ic")})
            continue
        fam_counts[fam] = fam_counts.get(fam, 0) + 1
        selected.append({
            "factor": e["factor"], "name": e["factor"], "tf": e.get("tf"),
            "family": fam,
            "ic": e.get("ic"), "ir": e.get("ir"), "turnover": e.get("turnover"),
            "spread": e.get("spread"), "win_rate": e.get("win_rate"),
            "active_rate": e.get("active_rate"), "n_bars": e.get("n_bars"),
        })

    return {"active_factors": selected, "correlation_matrix": corr,
            "high_correlation_pairs": high_pairs,
            "dropped_redundant": dropped_redundant,
            "dropped_inactive": [{"factor": e.get("factor"),
                                  "active_rate": e.get("active_rate"),
                                  "turnover": e.get("turnover"),
                                  "ic": e.get("ic")} for e in _inactive],
            "min_active_rate": ACTIVE_MIN_ACTIVE_RATE,
            "max_per_family": cap_fam,
            "evaluated": len(evals), "passed_ic": len(passed)}


def build_active_report(rows, symbol: str = "BTCUSDT", tf: str = "15m",
                        limit: Optional[int] = None,
                        ic_threshold: float = ACTIVE_IC_THRESHOLD,
                        corr_threshold: float = ACTIVE_CORR_THRESHOLD,
                        max_active: int = ACTIVE_MAX_FACTORS,
                        max_per_family: int = ACTIVE_MAX_PER_FAMILY,
                        write_to: Optional[Union[str, Path]] = None,
                        verbose: bool = False) -> Dict[str, Any]:
    """产出**读者契约**的报告（`active_factors` 等）并可选落盘。

    schema 严格对齐 `strategy._candidate_factor_pool()` / `factor_health_audit`
    / `governance` 三处读者的既有读法。
    """
    eval_kw: Dict[str, Any] = {"tf": tf, "limit": limit, "verbose": verbose}
    if symbol != "BTCUSDT":
        eval_kw["symbol"] = symbol
    evals = evaluate_registry_factors(rows, **eval_kw)
    sel = select_active_factors(evals, rows, ic_threshold=ic_threshold,
                                corr_threshold=corr_threshold, max_active=max_active,
                                max_per_family=max_per_family)
    report = {
        "symbol": symbol,
        "timeframe": tf,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "n_bars_evaluated": len(isolate_search_slice(rows, 0.15)),
        "active_factor_count": len(sel["active_factors"]),
        "active_factors": sel["active_factors"],
        "correlation_matrix": sel["correlation_matrix"],
        "high_correlation_pairs": sel["high_correlation_pairs"],
        "dropped_redundant": sel["dropped_redundant"],
        # 活性前置门的剔除清单必须落报告 —— 否则"读不到"会被误当成"没剔除"
        # （2026-09-12 实测：我因该字段缺失，把 None 当成 0，误判活性门未生效）
        "dropped_inactive": sel.get("dropped_inactive") or [],
        "min_active_rate": sel.get("min_active_rate"),
        "evaluated_count": sel["evaluated"],
        "passed_ic_count": sel["passed_ic"],
        "governance": {
            "ic_threshold": ic_threshold,
            "correlation_threshold": corr_threshold,
            "max_active_factors": max_active,
            "max_per_family": max_per_family,
            "generator": "factor_eval.build_active_report",
            "note": ("因子筛选只使用 isolate_search_slice（剔除锁定段）；"
                     "IC 口径 = 第 i 根 bar 信号 ↔ i→i+h 前向收益，无跨期对齐"),
        },
    }
    if write_to:
        save_factor_eval_report(report, write_to)
    return report


def main(argv=None) -> int:
    """CLI：python3 factor_eval.py [--tf 15m] [--limit N] [--bars N] [--write] [--out PATH]

    独立进程运行（与 `worker.py` 同样的进程隔离考虑）：全量评估 846 个因子约
    9.3 分钟、峰值内存与注册表规模解耦，但仍不应占用主服务的内存预算
    （主服务 MemoryMax=1200M）。
    """
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--tf", default="15m")
    ap.add_argument("--symbol", default="BTCUSDT")
    ap.add_argument("--limit", type=int, default=0, help="只评估前 N 个（0=全量）")
    ap.add_argument("--bars", type=int, default=100_000, help="使用的最近 bar 数")
    ap.add_argument("--ic-threshold", type=float, default=ACTIVE_IC_THRESHOLD)
    ap.add_argument("--max-active", type=int, default=ACTIVE_MAX_FACTORS)
    ap.add_argument("--out", default=None)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args(list(sys.argv[1:] if argv is None else argv))

    t0 = time.time()
    rows, _note = _load_bars(a.symbol, a.tf)
    rows = rows[-a.bars:] if a.bars and len(rows) > a.bars else rows
    print("数据: %s %s  %d bar" % (a.symbol, a.tf, len(rows)), flush=True)

    out_path = a.out or os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "evolution", "factor_eval.json")
    rep = build_active_report(
        rows, symbol=a.symbol, tf=a.tf, limit=(a.limit or None),
        ic_threshold=a.ic_threshold, max_active=a.max_active,
        write_to=(out_path if a.write else None), verbose=a.verbose)

    print("评估 %d 个因子，IC 达标 %d，去冗余后活跃 %d 个，耗时 %.1f 分钟"
          % (rep["evaluated_count"], rep["passed_ic_count"],
             rep["active_factor_count"], (time.time() - t0) / 60), flush=True)
    for i, f in enumerate(rep["active_factors"][:15], 1):
        print("  %2d. %-44s IC=%+.5f IR=%+.3f turnover=%.3f"
              % (i, f["factor"], f["ic"] or 0, f["ir"] or 0, f["turnover"] or 0))
    if a.write:
        print("已写入: %s" % out_path)
    return 0


def _load_bars(symbol: str, tf: str):
    """惰性加载行情（保持模块可独立运行）。"""
    import data as _data
    return _data.get_bars(symbol, tf)


if __name__ == "__main__":
    import os
    import sys
    import time
    _AGENT = os.path.dirname(os.path.abspath(__file__))
    for _p in (_AGENT, os.path.join(_AGENT, "nodes")):
        if _p not in sys.path:
            sys.path.insert(0, _p)
    raise SystemExit(main())

