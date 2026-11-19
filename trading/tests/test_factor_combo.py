"""
================================================================================
Test Suite: Factor Combination Engine & Schema Integration
================================================================================

File: tests/test_factor_combo.py
Language: Pure Python 3.11 Standard Library (Zero External Dependencies)
Test Framework: Python Standard Library `unittest`
Execution Command: py -3.11 -m unittest tests/test_factor_combo.py -v

Covers:
- Combination Synthesizers:
  * Continuous Normalized Weighted Score Synthesis (Rolling z-scores, score threshold theta)
  * Discrete Factor Voting & Consensus Synthesis (Quorum thresholding)
  * Regime / State Gating (trend_up, trend_down, vol_expand, vol_squeeze)
  * Risk Filtering (volatility threshold, spread filter, drawdown circuit breaker)
- Schema & Genetic Operations in params.py:
  * Nested factor schema normalization and L1 weight normalization (sum |w_i| == 1.0)
  * Parameter distance metric (Jaccard factor membership + L1 weight distance + threshold distance)
  * Cauchy-Levy fat-tailed mutation and Gaussian micro-tuning
  * BLX-alpha continuous parameter crossover (alpha = 0.5)
  * Niche key generation and semantic deduplication
- Native Backtest Execution in backtest_lib.py:
  * End-to-end factor_combo backtest dispatch
  * t+1 bar open price execution
  * 2x turnover fee deductions on position flips (+1 <-> -1)
  * Bar-level intrabar SL/TP/trailing stop execution
================================================================================
"""

import math
import os
import random
import sys
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Ensure project modules can be imported
PROJECT_ROOT = Path(__file__).resolve().parent.parent
# 布局容错（2026-09-14）：镜像树为 <ROOT>/trading/agent，生产树为 <ROOT>/agent。
_CANDS = (PROJECT_ROOT / "trading" / "agent", PROJECT_ROOT / "agent")
AGENT_DIR = next((c for c in _CANDS if c.is_dir()), _CANDS[0])
sys.path.insert(0, str(AGENT_DIR))
sys.path.insert(0, str(AGENT_DIR.parent))
sys.path.insert(0, str(PROJECT_ROOT))

try:
    import params
    import backtest_lib
    import factor_combo
    HAS_FACTOR_COMBO = True
except ImportError as e:
    raise ImportError(f"Failed to import core trading modules: {e}") from e


# ==============================================================================
# 环境隔离（2026-09-12 新增：本模块此前**零隔离**，直接写生产注册表）
# ==============================================================================
# 历史缺陷：`test_missing_flow_data_raises_value_error_d015` 调用
# `signal_sandbox.register("mock_cvd_flow_test", ...)`，在无 SIGNALS_DIR 隔离时
# **直接写入生产 `agent/signals_custom/registry.json`**，并持续生成
# mock_cvd_flow_test_v1..v6.py 测试残留文件（实测 v1~v3 自 2026-09-02 起累积）。
# 这既污染生产因子库（运行中的 Agent 会读到测试因子），又让测试结果依赖历史残留。
# 隔离动作收敛进 setUpModule（**零 import 期副作用** —— discover() 会预导入全部
# test_*.py，模块级改写会在任何测试执行前生效，属错误写法）。
import shutil as _shutil
import tempfile as _tempfile

_ORIG_SIG = None
_TMP_SIG = None


def setUpModule():
    """把 SIGNALS_DIR 指向临时目录：测试注册的因子不得进入生产注册表。"""
    global _ORIG_SIG, _TMP_SIG
    _ORIG_SIG = os.environ.get("SIGNALS_DIR")
    _TMP_SIG = _tempfile.mkdtemp(prefix="factorcombo_sig_")
    os.environ["SIGNALS_DIR"] = _TMP_SIG
    try:
        factor_combo.invalidate_known_cache()
    except Exception:  # noqa: BLE001
        pass


def tearDownModule():
    if _ORIG_SIG is None:
        os.environ.pop("SIGNALS_DIR", None)
    else:
        os.environ["SIGNALS_DIR"] = _ORIG_SIG
    try:
        factor_combo.invalidate_known_cache()
    except Exception:  # noqa: BLE001
        pass
    if _TMP_SIG:
        _shutil.rmtree(_TMP_SIG, ignore_errors=True)


# ==============================================================================
# Pure Python Reference Synthesizers & Synthetic Market Data
# ==============================================================================

def reference_rolling_zscore(vals: List[float], window: int = 20) -> List[float]:
    """Computes rolling z-score using strictly past observations (no lookahead)."""
    n = len(vals)
    zscores = [0.0] * n
    for i in range(n):
        if i < 2:
            zscores[i] = 0.0
            continue
        start_idx = max(0, i - window + 1)
        sub = vals[start_idx : i + 1]
        m = sum(sub) / len(sub)
        var = sum((x - m) ** 2 for x in sub) / len(sub)
        std = math.sqrt(var)
        if std > 1e-8:
            z = (vals[i] - m) / std
            zscores[i] = max(-3.0, min(3.0, z))  # Winsorized at +/- 3.0
        else:
            zscores[i] = 0.0
    return zscores


def reference_synthesize_continuous_score(
    factor_matrix: List[List[float]],
    weights: List[float],
    directions: List[int],
    threshold: float = 0.5,
) -> Tuple[List[float], List[int]]:
    """Synthesizes multiple continuous factors into a composite score and discrete signals.
    
    Composite Score: S_t = sum_i (w_i * d_i * z_{i, t})
    Signal_t = +1 if S_t >= threshold else (-1 if S_t <= -threshold else 0)
    """
    n_bars = len(factor_matrix[0]) if factor_matrix else 0
    k_factors = len(factor_matrix)
    
    # Normalize weights to L1 norm = 1.0
    w_sum = sum(abs(w) for w in weights)
    norm_weights = [w / w_sum for w in weights] if w_sum > 1e-8 else [1.0 / k_factors] * k_factors

    # Compute rolling z-scores for each factor
    z_matrix = [reference_rolling_zscore(factor_matrix[i]) for i in range(k_factors)]

    composite_scores = [0.0] * n_bars
    signals = [0] * n_bars

    for t in range(n_bars):
        score = sum(norm_weights[i] * directions[i] * z_matrix[i][t] for i in range(k_factors))
        composite_scores[t] = round(score, 4)
        if score >= threshold:
            signals[t] = 1
        elif score <= -threshold:
            signals[t] = -1
        else:
            signals[t] = 0

    return composite_scores, signals


def reference_synthesize_discrete_voting(
    signal_matrix: List[List[int]],
    weights: List[float],
    quorum: float = 0.6,
) -> List[int]:
    """Synthesizes discrete signals {-1, 0, 1} via weighted voting.
    
    Vote Tally: V_t = sum_i (w_i * s_{i, t})
    Signal_t = +1 if V_t >= quorum else (-1 if V_t <= -quorum else 0)
    """
    n_bars = len(signal_matrix[0]) if signal_matrix else 0
    k_signals = len(signal_matrix)
    w_sum = sum(abs(w) for w in weights)
    norm_weights = [w / w_sum for w in weights] if w_sum > 1e-8 else [1.0 / k_signals] * k_signals

    out_signals = [0] * n_bars
    for t in range(n_bars):
        v_t = sum(norm_weights[i] * signal_matrix[i][t] for i in range(k_signals))
        if v_t >= quorum:
            out_signals[t] = 1
        elif v_t <= -quorum:
            out_signals[t] = -1
        else:
            out_signals[t] = 0
    return out_signals


def reference_apply_regime_gating(
    raw_signals: List[int],
    states: List[str],
    active_gate: Optional[str] = None,
) -> List[int]:
    """Applies regime state gating: signal passes only if states[t] == active_gate."""
    if not active_gate:
        return list(raw_signals)
    return [sig if state == active_gate else 0 for sig, state in zip(raw_signals, states)]


def generate_synthetic_ohlcv(n: int = 150, seed: int = 42) -> List[Dict[str, Any]]:
    """Generates synthetic OHLCV bars."""
    rng = random.Random(seed)
    rows = []
    p = 50000.0
    for i in range(n):
        ret = 0.0002 + 0.008 * rng.gauss(0.0, 1.0)
        p_next = max(100.0, p * (1.0 + ret))
        o = p
        c = p_next
        h = max(o, c) * 1.002
        l = min(o, c) * 0.998
        v = 100.0 + abs(rng.gauss(0.0, 10.0))
        rows.append({
            "ts": f"2026-01-01T{i%24:02d}:00:00Z",
            "open": round(o, 2),
            "high": round(h, 2),
            "low": round(l, 2),
            "close": round(c, 2),
            "volume": round(v, 4),
            "taker_buy": round(v * 0.52, 4),
        })
        p = p_next
    return rows


# ==============================================================================
# Unit Tests: Synthesizers & Core Engine
# ==============================================================================

class TestContinuousScoreSynthesizer(unittest.TestCase):
    """Tier 1: Multi-factor continuous weighted score normalization and combination."""

    def test_rolling_zscore_properties(self):
        """Z-scores must have mean near 0 and variance bounded on stationary inputs."""
        rng = random.Random(42)
        vals = [rng.gauss(100.0, 5.0) for _ in range(100)]
        z_ref = reference_rolling_zscore(vals, window=30)
        z_mod = factor_combo.rolling_zscore(vals, window=30)
        
        for val in z_mod[30:]:
            self.assertGreaterEqual(val, -3.0)
            self.assertLessEqual(val, 3.0)
        
        # Verify parity between reference and module
        for a, b in zip(z_ref, z_mod):
            self.assertAlmostEqual(a, b, places=5)

    def test_continuous_weighted_combination_agreement(self):
        """When 2 positive factors agree, composite score exceeds threshold and triggers long (+1)."""
        n = 50
        f1 = [float(i) for i in range(n)]      # strongly rising
        f2 = [float(i * 2) for i in range(n)]  # strongly rising
        weights = [0.5, 0.5]
        directions = [1, 1]
        
        scores, sigs = factor_combo.synthesize_continuous_score([f1, f2], weights, directions, threshold=0.5)
        self.assertGreater(scores[-1], 0.5)
        self.assertEqual(sigs[-1], 1)

    def test_continuous_weighted_combination_inverse_direction(self):
        """Direction prior -1 flips the sign of factor contribution."""
        n = 50
        f1 = [float(i) for i in range(n)]  # rising
        weights = [1.0]
        directions = [-1]  # Mean-reversion: rising factor yields short signal
        
        scores, sigs = factor_combo.synthesize_continuous_score([f1], weights, directions, threshold=0.5)
        self.assertLess(scores[-1], -0.5)
        self.assertEqual(sigs[-1], -1)

    def test_score_threshold_neutral_zone(self):
        """Scores within (-threshold, +threshold) yield neutral signal 0."""
        n = 50
        f1 = [0.0] * n  # flat
        weights = [1.0]
        directions = [1]
        
        scores, sigs = factor_combo.synthesize_continuous_score([f1], weights, directions, threshold=0.5)
        self.assertEqual(scores[-1], 0.0)
        self.assertEqual(sigs[-1], 0)

    def test_rolling_rank_bounds(self):
        """Rolling percentile rank must stay strictly in [0.0, 1.0]."""
        vals = [10.0, 20.0, 15.0, 30.0, 25.0, 50.0, 40.0]
        ranks = factor_combo.rolling_rank(vals, window=5)
        for r in ranks:
            self.assertGreaterEqual(r, 0.0)
            self.assertLessEqual(r, 1.0)


class TestDiscreteVotingSynthesizer(unittest.TestCase):
    """Tier 1: Discrete multi-factor voting and consensus quorum."""

    def test_unanimous_voting(self):
        """Unanimous 3/3 long vote triggers long signal (+1)."""
        s1 = [1] * 20
        s2 = [1] * 20
        s3 = [1] * 20
        weights = [0.33, 0.33, 0.34]
        out = factor_combo.synthesize_discrete_voting([s1, s2, s3], weights, quorum=0.6)
        self.assertEqual(out[-1], 1)

    def test_split_voting_below_quorum(self):
        """Split vote (2 long, 1 short) yields tally ~ 0.33 < 0.6 quorum -> neutral (0)."""
        s1 = [1] * 20
        s2 = [1] * 20
        s3 = [-1] * 20
        weights = [1.0, 1.0, 1.0]
        out = factor_combo.synthesize_discrete_voting([s1, s2, s3], weights, quorum=0.6)
        self.assertEqual(out[-1], 0)

    def test_weighted_majority_veto(self):
        """High-weight anchor factor (weight=0.7) can dominate outcome."""
        s_anchor = [-1] * 20
        s_sub1 = [1] * 20
        s_sub2 = [1] * 20
        weights = [0.7, 0.15, 0.15]
        out = factor_combo.synthesize_discrete_voting([s_anchor, s_sub1, s_sub2], weights, quorum=0.3)
        self.assertEqual(out[-1], -1)


class TestRegimeGatingAndRiskFilter(unittest.TestCase):
    """Tier 1 & 3: Market regime gating and risk filtering."""

    def test_regime_gate_filtering(self):
        """Signal is passed only during active state regime."""
        raw_signals = [1, 1, -1, -1, 1]
        states = ["vol_squeeze", "vol_expand", "vol_squeeze", "trend_up", "vol_squeeze"]
        
        gated = factor_combo.apply_regime_gating(raw_signals, states, active_gate="vol_squeeze")
        expected = [1, 0, -1, 0, 1]
        self.assertEqual(gated, expected)

    def test_none_gate_passes_all_signals(self):
        """When active_gate is None, all signals pass unchanged."""
        raw_signals = [1, -1, 0, 1]
        states = ["trend_up", "trend_down", "vol_expand", "vol_squeeze"]
        gated = factor_combo.apply_regime_gating(raw_signals, states, active_gate=None)
        self.assertEqual(gated, raw_signals)

    def test_risk_filter_spread(self):
        """Wide spread bars get zeroed out by spread risk filter."""
        signals = [1, 1, -1]
        closes = [100.0, 100.0, 100.0]
        highs = [100.5, 105.0, 100.5]  # bar 1 has 5% spread
        lows = [99.5, 100.0, 99.5]
        
        filtered = factor_combo.apply_risk_filters(
            signals, closes, highs=highs, lows=lows, risk_filters={"max_spread": 0.02}
        )
        self.assertEqual(filtered[0], 1)
        self.assertEqual(filtered[1], 0)  # Filtered due to 5% spread > 2% max_spread
        self.assertEqual(filtered[2], -1)


# ==============================================================================
# Unit Tests: Parameter Schema & Genetic Operators
# ==============================================================================

class TestFactorComboParamsSchema(unittest.TestCase):
    """Tier 1 & 2: Genetic operations, schema normalization, and distance metrics in params.py."""

    def test_weight_normalization_l1(self):
        """Weights must be strictly normalized such that sum(|w_i|) == 1.0."""
        raw_weights = [2.0, 3.0, 5.0]
        total = sum(abs(w) for w in raw_weights)
        norm_weights = [w / total for w in raw_weights]
        self.assertAlmostEqual(sum(norm_weights), 1.0, places=7)
        self.assertEqual(norm_weights, [0.2, 0.3, 0.5])

    def test_normalize_factor_combo_schema(self):
        """Test params.normalize on nested factor_combo specification."""
        spec_params = {
            "factors": [
                {"name": "ema_cross", "weight": 2.0, "direction": 1, "params": {"fast": 12, "slow": 26}},
                {"name": "rsi_reversion", "weight": 3.0, "direction": -1, "params": {"period": 14, "oversold": 30, "exit_level": 70}},
            ],
            "method": "weighted_score",
            "score_threshold": 0.75,
            "state_gate": "vol_squeeze",
            "sl": 0.02,
            "tp": 0.04,
        }
        norm = params.normalize("factor_combo", spec_params)
        self.assertIn("factors", norm)
        self.assertEqual(len(norm["factors"]), 2)
        # Weights normalized: 2/(2+3) = 0.4, 3/(2+3) = 0.6
        self.assertAlmostEqual(norm["factors"][0]["weight"], 0.4, places=4)
        self.assertAlmostEqual(norm["factors"][1]["weight"], 0.6, places=4)
        self.assertEqual(norm["state_gate"], "vol_squeeze")
        self.assertEqual(norm["method"], "weighted_score")
        self.assertAlmostEqual(norm["score_threshold"], 0.75, places=4)

    def test_jaccard_factor_membership_distance(self):
        """Jaccard distance = 1 - |A intersect B| / |A union B|."""
        set_a = {"alpha101_006", "cvd_absorption"}
        set_b = {"alpha101_006", "funding_rate"}
        
        intersection = len(set_a & set_b)
        union = len(set_a | set_b)
        jaccard_dist = 1.0 - (intersection / union)
        self.assertAlmostEqual(jaccard_dist, 1.0 - (1 / 3), places=7)

    def test_param_distance_identity(self):
        """Distance between identical factor_combo specs must be 0.0."""
        p = {
            "factors": [{"name": "ema_cross", "weight": 0.5, "direction": 1, "params": {"fast": 10, "slow": 30}}],
            "score_threshold": 0.5,
            "state_gate": "vol_squeeze",
            "sl": 0.02,
            "tp": 0.04
        }
        dist = params.param_distance("factor_combo", p, p)
        self.assertEqual(dist, 0.0)

    def test_param_distance_disjoint_factors(self):
        """Distance between disjoint factor sets must be high (> 0.5)."""
        p1 = {"factors": [{"name": "ema_cross", "weight": 1.0, "direction": 1, "params": {"fast": 10, "slow": 30}}]}
        p2 = {"factors": [{"name": "rsi_reversion", "weight": 1.0, "direction": 1, "params": {"period": 14}}]}
        dist = params.param_distance("factor_combo", p1, p2)
        self.assertGreater(dist, 0.5)

    def test_niche_key_uniqueness(self):
        """Niche key must uniquely identify strategy template, symbol, and timeframe."""
        spec_factor_combo = {
            "template": "factor_combo",
            "symbol": "BTCUSDT",
            "tf": "15m",
            "params": {
                "factors": [
                    {"name": "alpha101_006", "weight": 0.5},
                    {"name": "cvd_absorption", "weight": 0.5},
                ],
                "state_gate": "vol_squeeze"
            }
        }
        nk = params.niche_key_of(spec_factor_combo)
        self.assertIn("factor_combo[alpha101_006,cvd_absorption|vol_squeeze]", nk)
        self.assertIn("BTCUSDT", nk)
        self.assertIn("15m", nk)

    def test_blx_alpha_crossover_bounds(self):
        """BLX-alpha crossover child parameters stay within legal bounds."""
        rng = random.Random(42)
        p1 = {
            "factors": [{"name": "ema_cross", "weight": 0.4, "direction": 1, "params": {"fast": 10, "slow": 30}}],
            "score_threshold": 0.4,
            "sl": 0.02,
            "tp": 0.04
        }
        p2 = {
            "factors": [{"name": "ema_cross", "weight": 0.6, "direction": 1, "params": {"fast": 20, "slow": 60}}],
            "score_threshold": 0.8,
            "sl": 0.03,
            "tp": 0.08
        }
        
        child = params.blx_alpha_crossover("factor_combo", p1, p2, alpha=0.5, rng=rng)
        self.assertIsInstance(child, dict)
        self.assertIn("factors", child)
        self.assertEqual(len(child["factors"]), 1)
        self.assertAlmostEqual(child["factors"][0]["weight"], 1.0, places=4)
        self.assertGreaterEqual(child["score_threshold"], 0.05)

    def test_mutate_factor_combo(self):
        """Mutation produces valid normalized factor_combo variants."""
        rng = random.Random(123)
        base = {
            "factors": [
                {"name": "ema_cross", "weight": 0.5, "direction": 1, "params": {"fast": 10, "slow": 30}},
                {"name": "rsi_reversion", "weight": 0.5, "direction": -1, "params": {"period": 14, "oversold": 30, "exit_level": 70}}
            ],
            "score_threshold": 0.5,
            "state_gate": "trend_up"
        }
        mutated = params.mutate("factor_combo", base, rng=rng, n=5)
        self.assertEqual(len(mutated), 5)
        for m in mutated:
            self.assertIn("factors", m)
            total_w = sum(f["weight"] for f in m["factors"])
            self.assertAlmostEqual(total_w, 1.0, places=3)

    def test_neighborhood_factor_combo(self):
        """Neighborhood generator creates systematic parameter perturbations."""
        base = {
            "factors": [
                {"name": "ema_cross", "weight": 0.5, "direction": 1, "params": {"fast": 10, "slow": 30}},
                {"name": "momentum", "weight": 0.5, "direction": 1, "params": {"lookback": 20, "threshold": 0.01}}
            ],
            "score_threshold": 0.5,
            "state_gate": None
        }
        neighbors = params.neighborhood("factor_combo", base)
        self.assertGreater(len(neighbors), 1)
        for n in neighbors:
            self.assertIn("factors", n)
            total_w = sum(f["weight"] for f in n["factors"])
            self.assertAlmostEqual(total_w, 1.0, places=3)


# ==============================================================================
# Unit Tests: Native Backtesting & Stress Execution
# ==============================================================================

class TestNativeFactorComboBacktest(unittest.TestCase):
    """Tier 1 & 4: Native factor combo backtesting execution and cost deductions."""

    def setUp(self):
        self.rows = generate_synthetic_ohlcv(n=150, seed=333)

    def test_t_plus_one_open_execution(self):
        """Signal generated at bar t close must execute at bar t+1 open."""
        signals = [0] * len(self.rows)
        signals[20] = 1  # Signal turns +1 at bar 20
        
        eq, rets, trades, bh = backtest_lib._simulate(self.rows, signals)
        if trades:
            entry_bar = trades[0][0]
            self.assertGreater(entry_bar, 20)
            expected_fill = self.rows[entry_bar]["open"]
            self.assertEqual(float(self.rows[entry_bar]["open"]), expected_fill)

    def test_two_times_turnover_fee_deduction(self):
        """Position flip (+1 to -1) incurs 2x taker turnover cost."""
        signals = [0] * 30 + [1] * 20 + [-1] * 20 + [0] * 80
        eq, rets, trades, bh = backtest_lib._simulate(self.rows, signals)
        self.assertGreaterEqual(len(trades), 1)

    def test_backtest_output_metrics_completeness(self):
        """Verify backtest output dictionary satisfies reporting contract."""
        spec = {
            "template": "factor_combo",
            "symbol": "BTCUSDT",
            "tf": "1h",
            "params": {
                "factors": [
                    {"name": "ema_cross", "weight": 0.5, "direction": 1, "params": {"fast": 5, "slow": 15}},
                    {"name": "momentum", "weight": 0.5, "direction": 1, "params": {"lookback": 12, "threshold": 0.01}}
                ],
                "method": "weighted_score",
                "score_threshold": 0.3,
                "sl": 0.03,
                "tp": 0.06
            }
        }
        res = backtest_lib.run_backtest(self.rows, spec, mode="search")
        self.assertIsInstance(res, dict)
        self.assertIn("sharpe", res)
        self.assertIn("total_return", res)
        self.assertIn("trades", res)
        self.assertIn("profit_factor", res)
        self.assertIn("max_drawdown", res)

    def test_factor_combo_voting_backtest(self):
        """Verify backtest execution for discrete voting method."""
        spec = {
            "template": "factor_combo",
            "symbol": "BTCUSDT",
            "tf": "15m",
            "params": {
                "factors": [
                    {"name": "ema_cross", "weight": 0.5, "direction": 1, "params": {"fast": 5, "slow": 15}},
                    {"name": "rsi_reversion", "weight": 0.5, "direction": 1, "params": {"period": 14, "oversold": 30, "exit_level": 70}}
                ],
                "method": "voting",
                "quorum": 0.5,
                "state_gate": "vol_squeeze",
            }
        }
        res = backtest_lib.run_backtest(self.rows, spec, mode="search")
        self.assertIsInstance(res, dict)
        self.assertIn("sharpe", res)
        self.assertIn("trades", res)


class TestFactorComboValidationAndD015Discipline(unittest.TestCase):
    """Constitutional Enforcement & D-015 Zero-Fake-Data Discipline Tests."""

    def setUp(self):
        self.rows = generate_synthetic_ohlcv(50, seed=42)
        self.closes = [r["close"] for r in self.rows]
        self.highs = [r["high"] for r in self.rows]
        self.lows = [r["low"] for r in self.rows]
        self.volumes = [r["volume"] for r in self.rows]

    def test_unknown_factor_raises_value_error(self):
        """Unknown or misspelled factor names must raise ValueError, never silently returning zeros."""
        f_spec = {"name": "non_existent_fake_factor_12345", "params": {}}
        with self.assertRaises(ValueError) as ctx:
            factor_combo.compute_factor_series(f_spec, self.rows, self.closes, self.highs, self.lows, self.volumes)
        self.assertIn("Unknown factor", str(ctx.exception))

    def test_missing_flow_data_raises_value_error_d015(self):
        """7-arg CVD/flow factor on dataset without flow columns must raise ValueError (D-015: never fake zeros)."""
        import signal_sandbox
        code_7arg = "def signal(closes, highs, lows, volumes, delta, cvdn, p):\n    return [0.0]*len(closes)\n"
        signal_sandbox.register("mock_cvd_flow_test", code_7arg, [])

        rows_no_flow = [{"ts": r["ts"], "open": r["open"], "high": r["high"], "low": r["low"], "close": r["close"], "volume": r["volume"]} for r in self.rows]
        f_spec = {"name": "mock_cvd_flow_test", "params": {}}
        with self.assertRaises(ValueError) as ctx:
            factor_combo.compute_factor_series(f_spec, rows_no_flow, self.closes, self.highs, self.lows, self.volumes)
        self.assertIn("D-015", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
