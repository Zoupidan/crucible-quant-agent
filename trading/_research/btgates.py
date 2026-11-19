"""
btgates.py - Backtest overfitting gates in the Python 3.11 standard library ONLY.

Implements:
  * Probabilistic Sharpe Ratio (PSR)        Bailey & Lopez de Prado (2012)
  * Deflated Sharpe Ratio (DSR)             Bailey & Lopez de Prado (2014)
  * Expected max Sharpe under N trials      Bailey & Lopez de Prado (2014), App. A.1
  * Minimum Track Record Length (MinTRL)    Bailey & Lopez de Prado (2014)
  * Minimum Backtest Length (MinBTL)        Bailey & Lopez de Prado (2014)
  * Probability of Backtest Overfitting     Bailey/Borwein/LdP/Zhu (2016), CSCV
  * White Reality Check / Hansen SPA        White (2000), Hansen (2005)
  * Romano-Wolf stepdown                   Romano & Wolf (2005)
  * Bonferroni / Holm / Benjamini-Hochberg  classical multiple testing
  * Permutation test on trade PnL           (block sign-flip)

No numpy, no scipy, no pandas. Only math, statistics, random, itertools, bisect.
"""

import bisect
import math
import random
import statistics
from itertools import combinations

__all__ = [
    "norm_cdf", "norm_ppf", "expected_max_z", "expected_max_sr",
    "psr", "dsr", "mintrl", "minbtl",
    "pbo_cscv", "white_reality_check", "hansen_spa", "romano_wolf",
    "bonferroni", "holm", "benjamini_hochberg", "permutation_test",
    "profit_factor", "pf_sensitivity", "implied_win_rate",
]

# ---------------------------------------------------------------- normal
_ND = statistics.NormalDist()          # stdlib, Python 3.8+
EULER_MASCHERONI = 0.5772156649015329


def norm_cdf(x):
    """Standard normal CDF. statistics.NormalDist (3.8+) is exact to ~1e-15."""
    return _ND.cdf(x)


def norm_ppf(p):
    """Standard normal inverse CDF (quantile). Uses NormalDist.inv_cdf."""
    if not 0.0 < p < 1.0:
        raise ValueError("p must be in (0, 1)")
    return _ND.inv_cdf(p)


def norm_ppf_acklam(p):
    """Optional fallback: Peter Acklam's rational approximation (~1.15e-9).

    Provided only so the gate can be reproduced without NormalDist.
    statistics.NormalDist.inv_cdf is both simpler and more accurate.
    """
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00)
    plow, phigh = 0.02425, 1 - 0.02425
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
                ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
           (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


# ------------------------------------------------ expected max under N trials
def expected_max_z(N):
    """E[max of N iid standard normals], Gumbel/EVT approximation.

    E[max Z] ~= (1 - g) * Phi^-1(1 - 1/N) + g * Phi^-1(1 - 1/(N*e))
    with g = Euler-Mascheroni ~= 0.5772156649.
    """
    if N <= 1:
        return 0.0
    return ((1 - EULER_MASCHERONI) * norm_ppf(1 - 1.0 / N)
            + EULER_MASCHERONI * norm_ppf(1 - 1.0 / (N * math.e)))


def expected_max_sr(sr_variance, N):
    """E[max SR] = sd({SR_n}) * E[max Z].  sr_variance = V[{SR_n}] across trials."""
    if N <= 1 or sr_variance <= 0:
        return 0.0
    return math.sqrt(sr_variance) * expected_max_z(N)


def _variance_term(sr, skew, kurt):
    """1 - skew*SR + (kurt-1)/4 * SR^2   (Mertens iid variance of the SR estimator).

    kurt is RAW (non-excess) kurtosis. With excess kurtosis K, use (K+2)/4.
    """
    return 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr


# ---------------------------------------------------------------- PSR / DSR
def psr(sr, sr_benchmark, T, skew=0.0, kurt=3.0):
    """Probabilistic Sharpe Ratio: P(true SR > sr_benchmark).

    PSR = Phi( (SR - SR*) * sqrt(T-1) / sqrt(1 - g3*SR + (g4-1)/4 * SR^2) )

    sr, sr_benchmark and T must all be on the SAME sampling frequency.
    """
    var_term = _variance_term(sr, skew, kurt)
    if var_term <= 0 or T < 2:
        return float("nan")
    z = (sr - sr_benchmark) * math.sqrt(T - 1) / math.sqrt(var_term)
    return norm_cdf(z)


def dsr(sr, sr_variance, N, T, skew=0.0, kurt=3.0):
    """Deflated Sharpe Ratio.

    DSR = PSR with the benchmark set to E[max SR] under the null of no skill:
        SR0 = sqrt(V[{SR_n}]) * [ (1-g)*Phi^-1(1-1/N) + g*Phi^-1(1-1/(N*e)) ]
        DSR = Phi( (SR - SR0) * sqrt(T-1) / sqrt(1 - g3*SR + (g4-1)/4*SR^2) )

    Returns (dsr_value, sr0).
    """
    sr0 = expected_max_sr(sr_variance, N)
    return psr(sr, sr0, T, skew, kurt), sr0


# ---------------------------------------------------------------- lengths
def mintrl(sr, skew=0.0, kurt=3.0, alpha=0.05):
    """Minimum Track Record Length, in the SAME units as T (bars/trades/periods).

    MinTRL = 1 + (1 - g3*SR + (g4-1)/4*SR^2) * (Phi^-1(1-alpha) / SR)^2
    """
    if sr == 0:
        return float("inf")
    z = norm_ppf(1 - alpha)
    return 1 + _variance_term(sr, skew, kurt) * (z / sr) ** 2


def minbtl(N, target_sr_per_year=1.0):
    """Minimum Backtest Length in YEARS.

    MinBTL ~= 2*ln(N) / E[max SR]^2, E[max SR] annualised, N = # independent trials.
    The Sharpe must be annualised for the result to be in years.
    """
    if N <= 1:
        return 0.0
    return 2.0 * math.log(N) / (target_sr_per_year ** 2)


# ---------------------------------------------------------------- PBO / CSCV
def _rank_ascending(vals):
    """Average ranks (1-based) for ties."""
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def pbo_cscv(perf_matrix, S=16, max_combinations=None, seed=None):
    """Probability of Backtest Overfitting via Combinatorially Symmetric CV.

    perf_matrix: list of N rows (trials), each a list of T per-period returns
                 (or per-period performance observations). N rows, T columns.
    S: even number of column blocks. Each combination uses S/2 blocks as IS,
       the complement as OOS.

    Returns dict with pbo, logits, and counts.

    CSCV algorithm (Bailey, Borwein, Lopez de Prado & Zhu):
      1. Build M: N x T matrix of per-period performance.
      2. Partition the T columns into S disjoint contiguous blocks of T/S columns.
      3. For each c in C(S, S/2):
         a) J = union of the S/2 blocks (IS), recombined in original order.
         b) Jbar = complement (OOS).
         c) Compute performance R_c for each of the N trials on J.
         d) Same for Jbar -> Rbar_c.
         e) n* = argmax R_c  (the best IS trial)
         f) omega_c = rank of Rbar_c[n*] among all N OOS values, / (N+1)
         g) lambda_c = ln(omega_c / (1 - omega_c))
      4. f(lambda) = frequency of lambda across combinations.
      5. PBO = integral over lambda < 0 of f(lambda) = fraction of logits < 0.
    """
    N = len(perf_matrix)
    if N < 2:
        raise ValueError("need at least 2 trials")
    T = len(perf_matrix[0])
    if any(len(r) != T for r in perf_matrix):
        raise ValueError("all trials must have the same length T")
    if S % 2 or S < 2:
        raise ValueError("S must be even and >= 2")
    if T < S:
        raise ValueError("need T >= S")

    # 2. contiguous blocks of T/S columns
    block_len = T // S
    blocks = []
    for s in range(S):
        lo = s * block_len
        hi = T if s == S - 1 else lo + block_len
        blocks.append(list(range(lo, hi)))

    half = S // 2
    combos = list(combinations(range(S), half))
    if max_combinations is not None and len(combos) > max_combinations:
        rng = random.Random(seed)
        combos = rng.sample(combos, max_combinations)

    def mean_on(cols):
        out = []
        for row in perf_matrix:
            s = 0.0
            for c in cols:
                s += row[c]
            out.append(s / len(cols))
        return out

    logits = []
    for combo in combos:
        is_cols, oos_cols = [], []
        cset = set(combo)
        for s in range(S):
            (is_cols if s in cset else oos_cols).extend(blocks[s])
        r_is = mean_on(is_cols)
        r_oos = mean_on(oos_cols)

        n_star = max(range(N), key=lambda i: r_is[i])        # e) best IS trial
        ranks_oos = _rank_ascending(r_oos)                   # 1-based average ranks
        omega = ranks_oos[n_star] / (N + 1.0)                # f) relative rank
        omega = min(max(omega, 1e-12), 1 - 1e-12)
        logits.append(math.log(omega / (1.0 - omega)))       # g) logit

    n_neg = sum(1 for x in logits if x < 0)
    return {
        "pbo": n_neg / len(logits) if logits else float("nan"),
        "logits": logits,
        "n_combinations": len(logits),
        "splits_S": S,
        "mean_logit": statistics.fmean(logits) if logits else float("nan"),
    }


# ------------------------------------------------- bootstrap family-wise tests
def _block_bootstrap_indices(T, block, rng):
    """Circular block bootstrap index list."""
    n_blocks = int(math.ceil(T / block))
    starts = [rng.randrange(T) for _ in range(n_blocks)]
    idx = []
    for st in starts:
        for k in range(block):
            idx.append((st + k) % T)
            if len(idx) == T:
                return idx
    return idx


def white_reality_check(loss_matrix, benchmark_loss, n_boot=1000, block=10, seed=0):
    """White's (2000) Reality Check, studentised, for a LOSS matrix.

    loss_matrix: list of K lists, each T observations (LOSSES are positive-bad).
    benchmark_loss: list of T benchmark losses.
    Null: no model beats the benchmark. Reports the p-value of V = max_k sqrt(T)*dbar_k.

    Cheap and fully stdlib; O(n_boot * K * T) with a Python loop.
    """
    rng = random.Random(seed)
    K = len(loss_matrix)
    T = len(benchmark_loss)
    d = [[loss_matrix[k][t] - benchmark_loss[t] for t in range(T)] for k in range(K)]
    dbar = [statistics.fmean(dk) for dk in d]
    # studentise with a simple sd
    sd = []
    for dk in d:
        s = statistics.stdev(dk) if T > 1 else 0.0
        sd.append(s if s > 0 else 1e-12)
    v_obs = max(math.sqrt(T) * dbar[k] / sd[k] for k in range(K))

    count = 0
    for _ in range(n_boot):
        idx = _block_bootstrap_indices(T, block, rng)
        vb = -float("inf")
        for k in range(K):
            m = statistics.fmean(d[k][i] for i in idx)
            mb = statistics.fmean(d[k])
            sdb = statistics.stdev([d[k][i] - mb for i in idx]) or 1e-12
            vb = max(vb, math.sqrt(T) * (m - mb) / sdb)
        if vb >= v_obs:
            count += 1
    return {"stat": v_obs, "p_value": (count + 1) / (n_boot + 1), "K": K, "T": T}


def hansen_spa(loss_matrix, benchmark_loss, n_boot=1000, block=10, seed=0,
               trim=0.5):
    """Hansen's (2005) SPA test, studentised, with the consistent recentring.

    Reports the SPA p-value. More powerful (less conservative) than White's RC
    because models with very poor performance are excluded by the threshold.
    """
    rng = random.Random(seed)
    K = len(loss_matrix)
    T = len(benchmark_loss)
    d = [[loss_matrix[k][t] - benchmark_loss[t] for t in range(T)] for k in range(K)]
    dbar = [statistics.fmean(dk) for dk in d]
    sd = []
    for dk in d:
        s = statistics.stdev(dk) if T > 1 else 0.0
        sd.append(s if s > 0 else 1e-12)
    v_obs = max(math.sqrt(T) * dbar[k] / sd[k] for k in range(K))

    # threshold: drop models clearly worse than the benchmark
    crit = -math.sqrt(2.0 * math.log(math.log(T))) * sd[0] if T > 3 else 0.0
    keep = [k for k in range(K) if dbar[k] >= crit]
    if not keep:
        keep = list(range(K))

    count = 0
    for _ in range(n_boot):
        idx = _block_bootstrap_indices(T, block, rng)
        vb = -float("inf")
        for k in keep:
            mb = statistics.fmean(d[k])
            m = statistics.fmean(d[k][i] for i in idx)
            sdb = statistics.stdev([d[k][i] - mb for i in idx]) or 1e-12
            # recentre by the FULL-sample mean (Hansen's consistent version)
            vb = max(vb, math.sqrt(T) * (m - mb) / sdb)
        if vb >= v_obs:
            count += 1
    return {"stat": v_obs, "p_value": (count + 1) / (n_boot + 1),
            "K": K, "T": T, "kept": len(keep)}


def romano_wolf(p_values):
    """Romano-Wolf stepdown, using the ORDERED p-values (Simes-free version).

    For dependent tests the correct critical values need the bootstrap joint
    distribution; this implements the stepdown *ordering* rule on p-values,
    which is exact for independent tests and conservative otherwise.
    Returns a list of bools: True = reject.
    """
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    reject = [False] * m
    running = 0.0
    for step, i in enumerate(order):
        thresh = (running if running else 0.0)
        adj = max((m - step) * p_values[i], running)
        running = adj
        if adj <= 0.05:
            reject[i] = True
        else:
            break
    return reject


# ------------------------------------------------- multiple testing
def bonferroni(p_values, alpha=0.05):
    m = len(p_values)
    return [min(1.0, p * m) for p in p_values]


def holm(p_values, alpha=0.05):
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adj = [0.0] * m
    running = 0.0
    for step, i in enumerate(order):
        val = min(1.0, (m - step) * p_values[i])
        running = max(running, val)
        adj[i] = running
    return adj


def benjamini_hochberg(p_values, alpha=0.05):
    """BH step-up. Returns adjusted q-values (monotone from the largest down)."""
    m = len(p_values)
    order = sorted(range(m), key=lambda i: -p_values[i])   # descending
    adj = [0.0] * m
    running = 1.0
    for step, i in enumerate(order):
        k = m - step                     # rank from largest
        val = min(running, p_values[i] * m / k)
        adj[i] = val
        running = val
    return adj


# ------------------------------------------------- permutation test
def permutation_test(pnl, n_perm=10000, seed=0, block=None):
    """Block sign-flip permutation test on per-trade PnL.

    H0: the per-trade returns are exchangeable about a zero mean (no edge).
    Statistic: mean PnL. Test: one-sided (mean > 0).
    Returns dict with observed mean and p-value.
    """
    rng = random.Random(seed)
    T = len(pnl)
    if T < 2:
        return {"mean": float("nan"), "p_value": float("nan"), "n_perm": 0}
    obs = statistics.fmean(pnl)
    if block is None:
        # block length ~ T^(1/3) preserves short-range serial dependence
        block = max(1, int(round(T ** (1 / 3))))
    n_blocks = int(math.ceil(T / block))
    # pre-slice once; the flip only needs the block sums
    block_sums = []
    for b in range(n_blocks):
        lo = b * block
        block_sums.append(sum(pnl[lo:min(T, lo + block)]))

    count = 0
    for _ in range(n_perm):
        total = 0.0
        for bs in block_sums:
            total += bs if rng.random() < 0.5 else -bs
        if total / T >= obs:
            count += 1
    return {"mean": obs, "p_value": (count + 1) / (n_perm + 1), "n_perm": n_perm}


# ------------------------------------------------- profit-factor arithmetic
def profit_factor(wins, losses):
    """PF = sum(wins) / sum(losses), losses as positive magnitudes."""
    gl = sum(abs(x) for x in losses)
    if gl == 0:
        return float("inf")
    return sum(wins) / gl


def pf_sensitivity(wr, avg_win, avg_loss):
    """Exact partials of PF = (WR*AW)/((1-WR)*AL).

    dPF/dAL = -PF/AL,  dPF/dWR = AW/(AL*(1-WR)^2),  dPF/dAW = WR/((1-WR)*AL)
    The dPF/dAL term is the fragility: a relative error eps in AL moves PF by
    -eps*PF, i.e. PF is EQUIPROPORTIONALLY sensitive to the loss estimate.
    """
    if not 0 < wr < 1:
        raise ValueError("0 < WR < 1")
    pf = (wr * avg_win) / ((1 - wr) * avg_loss)
    return {
        "pf": pf,
        "dPF_dAL": -pf / avg_loss,
        "dPF_dWR": avg_win / (avg_loss * (1 - wr) ** 2),
        "dPF_dAW": wr / ((1 - wr) * avg_loss),
        "rel_sensitivity_AL": -1.0,          # (dPF/PF)/(dAL/AL)
        "rel_sensitivity_WR": wr / (1 - wr),  # (dPF/PF)/(dWR/WR)
    }


def implied_win_rate(target_pf, payoff_ratio):
    """WR required for PF to equal target_pf at a given AW/AL payoff ratio.

    Solve WR*p/(1-WR) = PF  ->  WR = PF / (PF + p).
    """
    return target_pf / (target_pf + payoff_ratio)


# ---------------------------------------------------------------- self-test
if __name__ == "__main__":
    print("expected_max_z(1000)      =", round(expected_max_z(1000), 4))
    print("expected_max_sr(1.0,1000) =", round(expected_max_sr(1.0, 1000), 4))
    d, sr0 = dsr(0.10, 0.10 ** 2, 1000, 1500, -0.5, 6.0)
    print("dsr                       =", round(d, 6), " SR0 =", round(sr0, 4))
    print("mintrl(0.10, -0.5, 6.0)   =", round(mintrl(0.10, -0.5, 6.0), 1))
    print("minbtl(1000, 1.0)         =", round(minbtl(1000, 1.0), 2), "years")
    print("acklam vs NormalDist max err over 999 points:",
          max(abs(norm_ppf(k / 1000) - norm_ppf_acklam(k / 1000))
              for k in range(1, 1000)))
    print("PF sensitivity (WR=.985,AW=1,AL=1):", pf_sensitivity(0.985, 1.0, 1.0))
    print("implied WR for PF=3, payoff=2:", round(implied_win_rate(3, 2), 4))
    print("holm([.001,.01,.02,.04,.5]) =",
          [round(x, 4) for x in holm([.001, .01, .02, .04, .5])])
    print("bh([.001,.01,.02,.04,.5])   =",
          [round(x, 4) for x in benjamini_hochberg([.001, .01, .02, .04, .5])])
    print("bonf([.001,.01,.02,.04,.5]) =",
          [round(x, 4) for x in bonferroni([.001, .01, .02, .04, .5])])
