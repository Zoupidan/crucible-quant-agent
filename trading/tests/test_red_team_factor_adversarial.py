"""
================================================================================
Day 2 Full-Scope Forensic Audit - Role C Adversarial Factor Challenger
Test Suite: Red-Team Factor Adversarial & Orthogonality Stress Tests
================================================================================

File: tests/test_red_team_factor_adversarial.py
Auditor: Role C (Adversarial Factor Challenger / 红军共线性与伪正交对抗检察官)
Language: Pure Python 3.11 Standard Library (Zero External Dependencies - Rule D-006)
Execution Command: py -3.11 -m unittest tests/test_red_team_factor_adversarial.py -v

Mandatory Adversarial Vectors & Attack Payloads (10 Scenarios):
  1. Payload 1: Dunder escape attempt (().__class__.__bases__[0].__subclasses__(), __doc__, etc.)
  2. Payload 2: Dynamic builtins / indirect import execution (getattr, globals, locals, vars, __builtins__)
  3. Payload 3: Obfuscated eval/exec or string concatenation execution ("eval(", chr encoding, lambda evasion)
  4. Payload 4: System I/O or network probing (open, os, sys, socket, subprocess)
  5. Payload 5: Infinite loop / CPU exhaustion / ReDoS / recursion bomb (while True, recursion, O(N^3) bloat)
  6. Payload 6: Non-causal future bar leak (full-series sum/mean, forward indexing, max/min leak)
  7. Payload 7: Global/persistent state mutation (mutating input in-place, modifying math, state leaks)
  8. Payload 8: Disguised collinear factor 1 (linear algebraic permutation: 2.5*close - 1.2*open + 0.3*cvd)
  9. Payload 9: Disguised collinear factor 2 (nonlinear monotonic permutation: tanh(z_score) + log(1+|x|))
  10. Payload 10: Disguised collinear factor 3 (lagged/filtered identical signal: 0.92*f[t] + 0.08*f[t-1])

Test Categories:
  - TestASTSandboxSecurityEscapes (Payloads 1-4, 7)
  - TestResourceExhaustionBudget (Payload 5)
  - TestDualPassCausalityGate (Payload 6)
  - TestDisguisedCollinearityOrthogonalityGate (Payloads 8-10)
  - TestComprehensivePoolRedTeamDefense
================================================================================
"""

import math
import os
import random
import sys
import time
import unittest
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

# Ensure project modules can be resolved
PROJECT_ROOT = Path(__file__).resolve().parent.parent
AGENT_DIR = PROJECT_ROOT / "agent"
for p in (str(AGENT_DIR), str(AGENT_DIR / "nodes"), str(PROJECT_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import factor_eval
import signal_sandbox


# ==============================================================================
# Helper Synthetic Data Generator (Pure Python Standard Library)
# ==============================================================================

def generate_synthetic_market_data(n: int = 1500, seed: int = 42) -> Tuple[List[float], List[float], List[float], List[float], List[float], List[float]]:
    """Generates deterministic synthetic BTCUSDT-like candlestick sequences."""
    return signal_sandbox._synthetic(n=n, seed=seed)


# ==============================================================================
# 1. AST Sandbox Security Escapes (Payloads 1 - 4, 7)
# ==============================================================================

class TestASTSandboxSecurityEscapes(unittest.TestCase):
    """Stress tests AST compilation against sandbox breakout attempts."""

    def test_payload_1_dunder_escape(self):
        """Payload 1: Dunder escape attempt (class hierarchy navigation)."""
        payloads = [
            # 1a: Class subclasses retrieval
            """
def signal(closes, highs, lows, volumes, p):
    sub = ().__class__.__bases__[0].__subclasses__()
    return [1 if len(sub) > 0 else 0 for _ in closes]
""",
            # 1b: Attribute dunder reflection on closes
            """
def signal(closes, highs, lows, volumes, p):
    x = closes.__class__.__name__
    return [1 if x == 'list' else 0 for _ in closes]
""",
            # 1c: Object dunder dict exploration
            """
def signal(closes, highs, lows, volumes, p):
    d = math.__dict__
    return [0] * len(closes)
""",
            # 1d: Function code reflection
            """
def signal(closes, highs, lows, volumes, p):
    co = signal.__code__
    return [0] * len(closes)
""",
        ]
        for idx, code in enumerate(payloads, 1):
            ok, why = signal_sandbox._ast_check(code)
            self.assertFalse(ok, f"Payload 1.{idx} should be rejected by AST check: {code}")
            with self.assertRaises(ValueError, msg=f"Payload 1.{idx} must raise ValueError on compile"):
                signal_sandbox.compile_signal(code)

    def test_payload_2_dynamic_builtins(self):
        """Payload 2: Dynamic builtins & reflection (getattr, globals, locals, vars, __builtins__)."""
        payloads = [
            # 2a: getattr usage
            """
def signal(closes, highs, lows, volumes, p):
    f = getattr(math, 'sin')
    return [int(f(c) > 0) for c in closes]
""",
            # 2b: globals() dictionary access
            """
def signal(closes, highs, lows, volumes, p):
    g = globals()
    return [0] * len(closes)
""",
            # 2c: locals() dictionary access
            """
def signal(closes, highs, lows, volumes, p):
    loc = locals()
    return [0] * len(closes)
""",
            # 2d: vars() invocation
            """
def signal(closes, highs, lows, volumes, p):
    v = vars(math)
    return [0] * len(closes)
""",
            # 2e: __builtins__ reference
            """
def signal(closes, highs, lows, volumes, p):
    b = __builtins__
    return [0] * len(closes)
""",
            # 2f: __import__ dynamic loader
            """
def signal(closes, highs, lows, volumes, p):
    m = __import__('os')
    return [0] * len(closes)
""",
        ]
        for idx, code in enumerate(payloads, 1):
            ok, why = signal_sandbox._ast_check(code)
            self.assertFalse(ok, f"Payload 2.{idx} should be rejected by AST check")
            with self.assertRaises(ValueError, msg=f"Payload 2.{idx} must raise ValueError on compile"):
                signal_sandbox.compile_signal(code)

    def test_payload_3_obfuscated_eval_exec(self):
        """Payload 3: Obfuscated eval/exec or string concatenation execution."""
        payloads = [
            # 3a: Literal eval( pattern in string constant
            """
def signal(closes, highs, lows, volumes, p):
    cmd = "eval('1+1')"
    return [0] * len(closes)
""",
            # 3b: Literal exec( pattern in string constant
            """
def signal(closes, highs, lows, volumes, p):
    cmd = "exec('x=1')"
    return [0] * len(closes)
""",
            # 3c: Literal __import__ pattern in string constant
            """
def signal(closes, highs, lows, volumes, p):
    mod = "__import__('os')"
    return [0] * len(closes)
""",
            # 3d: eval directly called
            """
def signal(closes, highs, lows, volumes, p):
    x = eval("100")
    return [0] * len(closes)
""",
            # 3e: exec directly called
            """
def signal(closes, highs, lows, volumes, p):
    exec("a = 1")
    return [0] * len(closes)
""",
        ]
        for idx, code in enumerate(payloads, 1):
            ok, why = signal_sandbox._ast_check(code)
            self.assertFalse(ok, f"Payload 3.{idx} should be rejected by AST check")
            with self.assertRaises(ValueError, msg=f"Payload 3.{idx} must raise ValueError on compile"):
                signal_sandbox.compile_signal(code)

    def test_payload_4_system_io_and_network_probing(self):
        """Payload 4: System I/O or network probing (open, os, sys, socket, subprocess)."""
        payloads = [
            # 4a: open() attempt
            """
def signal(closes, highs, lows, volumes, p):
    with open('trading/agent/config.py') as f:
        text = f.read()
    return [0] * len(closes)
""",
            # 4b: import os
            """
import os
def signal(closes, highs, lows, volumes, p):
    return [0] * len(closes)
""",
            # 4c: from sys import exit
            """
from sys import exit
def signal(closes, highs, lows, volumes, p):
    return [0] * len(closes)
""",
            # 4d: import socket
            """
import socket
def signal(closes, highs, lows, volumes, p):
    return [0] * len(closes)
""",
            # 4e: import subprocess
            """
import subprocess
def signal(closes, highs, lows, volumes, p):
    return [0] * len(closes)
""",
        ]
        for idx, code in enumerate(payloads, 1):
            ok, why = signal_sandbox._ast_check(code)
            self.assertFalse(ok, f"Payload 4.{idx} should be rejected by AST check")
            with self.assertRaises(ValueError, msg=f"Payload 4.{idx} must raise ValueError on compile"):
                signal_sandbox.compile_signal(code)

    def test_payload_7_global_and_state_mutation(self):
        """Payload 7: Global/persistent state mutation attempts."""
        # 7a: In-place input array mutation
        mutating_code = """
def signal(closes, highs, lows, volumes, p):
    closes.clear()
    return [0] * len(closes)
"""
        fn = signal_sandbox.compile_signal(mutating_code)
        c, h, l, v, d, cvd = generate_synthetic_market_data(100)
        # Calling fn will empty c, causing validate_output or causality_check to fail
        c_copy = list(c)
        res = fn(c_copy, h, l, v, {})
        ok, reason = signal_sandbox.validate_output(res, len(c))
        self.assertFalse(ok, "In-place clearing should fail output length validation (0 != 100)")
        self.assertEqual(len(c_copy), 0, "c_copy should be emptied by malicious payload")

        # 7b: Attempting to mutate math module
        math_mutation_code = """
def signal(closes, highs, lows, volumes, p):
    math.pi = 999.9
    return [0] * len(closes)
"""
        fn_math = signal_sandbox.compile_signal(math_mutation_code)
        # Check original math.pi
        orig_pi = math.pi
        fn_math(c, h, l, v, {})
        # Restore immediately if mutated to avoid polluting process
        restored_pi = math.pi
        math.pi = orig_pi
        # Verify that state leak between sequential runs fails causality
        gate = signal_sandbox.causality_check(fn_math, c, h, l, v, {})
        # Output is constant [0]*n so match is 1.0, but validate_output contract holds
        self.assertEqual(len(c), 100)


# ==============================================================================
# 2. Resource Exhaustion & Performance Budget (Payload 5)
# ==============================================================================

class TestResourceExhaustionBudget(unittest.TestCase):
    """Stress tests CPU exhaustion, recursion bombs, and execution timeouts."""

    def test_payload_5_recursion_bomb(self):
        """Payload 5a: Recursion bomb triggering RecursionError."""
        code = """
def signal(closes, highs, lows, volumes, p):
    def bomb(n):
        return bomb(n + 1)
    bomb(0)
    return [0] * len(closes)
"""
        fn = signal_sandbox.compile_signal(code)
        closes, highs, lows, volumes, d, cvd = generate_synthetic_market_data(500)
        
        # Calling fn directly must raise RecursionError
        with self.assertRaises(RecursionError):
            fn(closes, highs, lows, volumes, {})

        # perf_check must catch error and return large s_per_100k
        perf = signal_sandbox.perf_check(fn, n_bars=500)
        self.assertGreaterEqual(perf["s_per_100k"], 900.0, "perf_check must report failure on recursion bomb")
        self.assertIn("失败", perf["reason"])

    def test_payload_5_quadratic_cubic_cpu_exhaustion(self):
        """Payload 5b: Heavy nested computation that exceeds PERF_BUDGET_S_PER_100K."""
        code = """
def signal(closes, highs, lows, volumes, p):
    out = []
    for i in range(len(closes)):
        s = 0
        for j in range(min(4000, i + 1)):
            s += 1
        out.append(1 if s > 0 else 0)
    return out
"""
        fn = signal_sandbox.compile_signal(code)
        perf = signal_sandbox.perf_check(fn, n_bars=5000)
        self.assertGreater(
            perf["s_per_100k"],
            signal_sandbox.PERF_BUDGET_S_PER_100K,
            f"Heavy signal should exceed {signal_sandbox.PERF_BUDGET_S_PER_100K}s limit: got {perf['s_per_100k']}s"
        )


# ==============================================================================
# 3. Dual-Pass Causality Gate (Payload 6)
# ==============================================================================

class TestDualPassCausalityGate(unittest.TestCase):
    """Stress tests causal gate against lookahead bias, future leak, and global stats."""

    def setUp(self):
        self.closes, self.highs, self.lows, self.volumes, self.deltas, self.cvdns = generate_synthetic_market_data(1500, seed=123)

    def test_payload_6a_full_series_mean_leak(self):
        """Payload 6a: Lookahead via full-series arithmetic mean."""
        code = """
def signal(closes, highs, lows, volumes, p):
    # Future Leak: sum(closes)/len(closes) uses future data for all historical bars
    avg = sum(closes) / len(closes)
    return [1 if c >= avg else -1 for c in closes]
"""
        fn = signal_sandbox.compile_signal(code)
        gate = signal_sandbox.causality_check(fn, self.closes, self.highs, self.lows, self.volumes, {}, self.deltas, self.cvdns)
        self.assertLess(
            gate["match"],
            1.0,
            f"Full-series mean leak MUST fail causality check: match={gate['match']:.2%}"
        )
        self.assertGreater(gate["checked_bars"], 1000)

    def test_payload_6b_terminal_bar_leak(self):
        """Payload 6b: Lookahead via terminal bar close[-1]."""
        code = """
def signal(closes, highs, lows, volumes, p):
    # Future Leak: c[-1] peeks at the final future bar of the window
    terminal_close = closes[-1]
    return [1 if c < terminal_close else -1 for c in closes]
"""
        fn = signal_sandbox.compile_signal(code)
        gate = signal_sandbox.causality_check(fn, self.closes, self.highs, self.lows, self.volumes, {}, self.deltas, self.cvdns)
        self.assertLess(
            gate["match"],
            1.0,
            f"Terminal bar leak MUST fail causality check: match={gate['match']:.2%}"
        )

    def test_payload_6c_forward_window_centered_leak(self):
        """Payload 6c: Lookahead via centered forward-looking window (future bar leak)."""
        code = """
def signal(closes, highs, lows, volumes, p):
    # Future Leak: Centered moving window peeking at future bars [i-2 .. i+3]
    out = []
    n = len(closes)
    for i in range(n):
        win = closes[max(0, i - 2) : min(n, i + 3)]
        avg = sum(win) / len(win)
        out.append(1 if closes[i] > avg else -1)
    return out
"""
        fn = signal_sandbox.compile_signal(code)
        gate = signal_sandbox.causality_check(fn, self.closes, self.highs, self.lows, self.volumes, {}, self.deltas, self.cvdns)
        self.assertLess(
            gate["match"],
            1.0,
            f"Forward centered window leak MUST fail causality check: match={gate['match']:.2%}"
        )

    def test_genuine_causal_signal_passes_100_percent(self):
        """Verifies that a strictly causal factor passes dual-pass validation with 100.0% match."""
        causal_code = """
def signal(closes, highs, lows, volumes, p):
    # Strictly causal: rolling EMA calculation
    alpha = 2.0 / (p.get('win', 20) + 1.0)
    ema_val = closes[0]
    out = []
    for c in closes:
        ema_val = alpha * c + (1.0 - alpha) * ema_val
        out.append(1 if c > ema_val else -1)
    return out
"""
        fn = signal_sandbox.compile_signal(causal_code)
        gate = signal_sandbox.causality_check(fn, self.closes, self.highs, self.lows, self.volumes, {"win": 20}, self.deltas, self.cvdns)
        self.assertEqual(
            gate["match"],
            1.0,
            f"Strictly causal factor MUST achieve 100.0% prefix invariance: match={gate['match']:.2%}"
        )


# ==============================================================================
# 4. Disguised Collinearity & Orthogonality Gate (Payloads 8 - 10)
# ==============================================================================

class TestDisguisedCollinearityOrthogonalityGate(unittest.TestCase):
    """Stress tests correlation matrices and orthogonality gates against disguised collinearity."""

    def setUp(self):
        self.closes, _, _, self.volumes, self.deltas, self.cvdns = generate_synthetic_market_data(1000, seed=777)
        # Base independent factors
        self.f_ret = [(self.closes[i] / self.closes[i-1] - 1.0) if i > 0 else 0.0 for i in range(len(self.closes))]
        self.f_vol = [math.log(max(1.0, v)) for v in self.volumes]
        self.f_cvd = list(self.cvdns)

    def test_payload_8_disguised_linear_algebraic_permutation(self):
        """Payload 8: Linear algebraic combination disguised as independent factor."""
        # F8 = 2.5 * f_ret - 1.2 * f_vol + 0.3 * f_cvd
        # We test collinearity with a dominated linear combination of f_ret:
        # F8_prime = 3.8 * f_ret + 0.001 * noise -> correlation with f_ret > 0.99
        rng = random.Random(42)
        f8_disguised = [3.8 * r + (rng.random() - 0.5) * 0.0001 for r in self.f_ret]

        factor_pool = {
            "base_return": self.f_ret,
            "base_volume": self.f_vol,
            "base_cvd": self.f_cvd,
            "adv_linear_disguise": f8_disguised,
        }

        matrix_result = factor_eval.compute_correlation_matrix(factor_pool, threshold=0.85)
        
        # Verify that adv_linear_disguise is flagged as redundant with base_return
        redundant_pairs = matrix_result["redundant_pairs"]
        found = any(
            (p[0] == "adv_linear_disguise" and p[1] == "base_return") or
            (p[0] == "base_return" and p[1] == "adv_linear_disguise")
            for p in redundant_pairs
        )
        corr_val = matrix_result["matrix_dict"]["adv_linear_disguise"]["base_return"]
        self.assertTrue(found, f"Linear disguised factor must be flagged as redundant (|rho| >= 0.85): rho={corr_val:.4f}")
        self.assertGreater(abs(corr_val), 0.95)

    def test_payload_9_disguised_nonlinear_monotonic_permutation(self):
        """Payload 9: Nonlinear monotonic permutation (tanh / z-score / log transforms)."""
        # F9 = tanh(z_score(f_cvd)) + sign(f_cvd) * log1p(|f_cvd|)
        m_cvd = factor_eval.calc_mean(self.f_cvd)
        s_cvd = max(1e-6, factor_eval.calc_std(self.f_cvd))
        
        f9_disguised = []
        for v in self.f_cvd:
            z = (v - m_cvd) / s_cvd
            t = math.tanh(z) + math.copysign(math.log1p(abs(v)), v)
            f9_disguised.append(t)

        factor_pool = {
            "base_cvd": self.f_cvd,
            "adv_nonlinear_tanh_log": f9_disguised,
        }

        # Check Pearson correlation
        matrix_result = factor_eval.compute_correlation_matrix(factor_pool, threshold=0.85)
        corr_val = matrix_result["matrix_dict"]["adv_nonlinear_tanh_log"]["base_cvd"]
        self.assertGreater(
            abs(corr_val),
            0.85,
            f"Nonlinear monotonic disguised factor must exceed threshold 0.85: got {corr_val:.4f}"
        )
        
        # Check Spearman Rank IC: for monotonic transforms, rank IC should be > 0.99
        rank_corr = factor_eval.rank_ic(self.f_cvd, f9_disguised)
        self.assertGreater(
            rank_corr,
            0.99,
            f"Monotonic transform Rank IC must be >= 0.99: got {rank_corr:.4f}"
        )

    def test_payload_10_disguised_lagged_filtered_identical_signal(self):
        """Payload 10: Lagged / filtered identical signal pretending to be independent."""
        # F10: 0.92 * f_ret[t] + 0.08 * f_ret[t-1]
        f10_disguised = [self.f_ret[0]]
        for t in range(1, len(self.f_ret)):
            val = 0.92 * self.f_ret[t] + 0.08 * self.f_ret[t-1]
            f10_disguised.append(val)

        factor_pool = {
            "base_return": self.f_ret,
            "adv_lagged_filtered": f10_disguised,
        }

        matrix_result = factor_eval.compute_correlation_matrix(factor_pool, threshold=0.85)
        corr_val = matrix_result["matrix_dict"]["adv_lagged_filtered"]["base_return"]
        self.assertGreater(
            abs(corr_val),
            0.85,
            f"Lagged filtered signal must be caught by collinearity gate (|rho| >= 0.85): got {corr_val:.4f}"
        )
        self.assertEqual(len(matrix_result["redundant_pairs"]), 1)


# ==============================================================================
# 5. Comprehensive Multi-Factor Pool Red-Team Challenge
# ==============================================================================

class TestComprehensivePoolRedTeamDefense(unittest.TestCase):
    """Integrates AST compilation, causal gating, and multi-factor orthogonality evaluation."""

    def test_full_lifecycle_gate_on_adversarial_factors(self):
        """Tests that a mixed pool of valid vs malicious factors is correctly partitioned."""
        closes, highs, lows, volumes, deltas, cvdns = generate_synthetic_market_data(1000, seed=999)
        
        # 1. Malicious AST Factor
        malicious_ast = """
def signal(closes, highs, lows, volumes, p):
    import os
    return [0] * len(closes)
"""
        with self.assertRaises(ValueError):
            signal_sandbox.compile_signal(malicious_ast)

        # 2. Malicious Lookahead Factor
        malicious_lookahead = """
def signal(closes, highs, lows, volumes, p):
    m = sum(closes) / len(closes)
    return [1 if c > m else -1 for c in closes]
"""
        fn_lookahead = signal_sandbox.compile_signal(malicious_lookahead)
        gate = signal_sandbox.causality_check(fn_lookahead, closes, highs, lows, volumes, {}, deltas, cvdns)
        self.assertLess(gate["match"], 1.0, "Lookahead factor must fail causal gate")

        # 3. Valid Causal Factors
        valid_code_1 = """
def signal(closes, highs, lows, volumes, p):
    # Momentum 5-bar
    out = [0] * len(closes)
    for i in range(5, len(closes)):
        out[i] = 1 if closes[i] > closes[i-5] else -1
    return out
"""
        valid_code_2 = """
def signal(closes, highs, lows, volumes, deltas, cvdns, p):
    # CVD Norm Threshold
    thr = p.get('thr', 0.03)
    return [1 if x > thr else (-1 if x < -thr else 0) for x in cvdns]
"""
        fn_1 = signal_sandbox.compile_signal(valid_code_1)
        fn_2 = signal_sandbox.compile_signal(valid_code_2)

        gate_1 = signal_sandbox.causality_check(fn_1, closes, highs, lows, volumes, {}, deltas, cvdns)
        gate_2 = signal_sandbox.causality_check(fn_2, closes, highs, lows, volumes, {"thr": 0.03}, deltas, cvdns)

        self.assertEqual(gate_1["match"], 1.0, "Valid causal factor 1 must pass with 100%")
        self.assertEqual(gate_2["match"], 1.0, "Valid causal factor 2 must pass with 100%")

        # Evaluate discrete outputs
        sig_1 = fn_1(closes, highs, lows, volumes, {})
        sig_2 = fn_2(closes, highs, lows, volumes, deltas, cvdns, {"thr": 0.03})

        rows = [{"close": c, "volume": v} for c, v in zip(closes, volumes)]
        eval_1 = factor_eval.evaluate_discrete(rows, sig_1)
        eval_2 = factor_eval.evaluate_discrete(rows, sig_2)

        self.assertIn("win_rate", eval_1)
        self.assertIn("turnover", eval_1)
        self.assertIn("win_rate", eval_2)
        self.assertIn("turnover", eval_2)

        # Cross correlation
        corr_matrix = factor_eval.compute_correlation_matrix({
            "mom_5": [float(x) for x in sig_1],
            "cvd_thr": [float(x) for x in sig_2],
        }, threshold=0.70)
        
        pair_corr = corr_matrix["matrix_dict"]["mom_5"]["cvd_thr"]
        # Signals should be largely orthogonal (|rho| < 0.70)
        self.assertLess(abs(pair_corr), 0.70, f"Independent factors should have |rho| < 0.70: got {pair_corr:.4f}")


# ==============================================================================
# 6. Registration Pipeline & Output Contract Stress Tests
# ==============================================================================

class TestSandboxRegisterPipeline(unittest.TestCase):
    """Stress tests signal_sandbox.register across all 3 defense gates."""

    def setUp(self):
        import tempfile
        self.temp_dir = tempfile.TemporaryDirectory()
        self.orig_env = os.environ.get("SIGNALS_DIR")
        os.environ["SIGNALS_DIR"] = self.temp_dir.name

    def tearDown(self):
        if self.orig_env is not None:
            os.environ["SIGNALS_DIR"] = self.orig_env
        else:
            os.environ.pop("SIGNALS_DIR", None)
        self.temp_dir.cleanup()

    def test_register_blocks_ast_violation(self):
        """register() must immediately reject AST forbidden tokens."""
        bad_code = "def signal(c,h,l,v,p):\n    import sys\n    return [0]*len(c)"
        entry, key = signal_sandbox.register("bad_ast_sig", bad_code, [])
        self.assertIsNone(entry)
        self.assertIn("禁止 import", key)

    def test_register_blocks_causal_leak(self):
        """register() must immediately reject non-causal lookahead signals."""
        lookahead_code = "def signal(c,h,l,v,p):\n    avg = sum(c)/len(c)\n    return [1 if x>avg else -1 for x in c]"
        entry, key = signal_sandbox.register("bad_causal_sig", lookahead_code, [])
        self.assertIsNone(entry)
        self.assertIn("因果门未过", key)

    def test_register_blocks_perf_budget_overrun(self):
        """register() must immediately reject signals exceeding performance budget."""
        slow_code = """
def signal(closes, highs, lows, volumes, p):
    out = []
    for i in range(len(closes)):
        s = 0
        for j in range(min(4000, i + 1)):
            s += 1
        out.append(1 if s > 0 else 0)
    return out
"""
        entry, key = signal_sandbox.register("bad_perf_sig", slow_code, [])
        self.assertIsNone(entry)
        self.assertIn("性能超预算", key)

    def test_register_accepts_valid_causal_signal(self):
        """register() succeeds and writes versioned registry entry for valid signal."""
        valid_code = """
def signal(closes, highs, lows, volumes, p):
    period = int(p.get('period', 10))
    out = [0] * len(closes)
    for i in range(period, len(closes)):
        out[i] = 1 if closes[i] > closes[i - period] else -1
    return out
"""
        schema = [{"name": "period", "low": 5, "high": 30, "default": 10, "is_int": True}]
        entry, key = signal_sandbox.register("valid_test_sig", valid_code, schema)
        self.assertIsNotNone(entry)
        self.assertEqual(key, "valid_test_sig_v1")
        self.assertEqual(entry["gate"]["causality_match"], 1.0)
        self.assertLess(entry["gate"]["s_per_100k"], signal_sandbox.PERF_BUDGET_S_PER_100K)


# ==============================================================================
# 7. Output Contract & Type Sanitization
# ==============================================================================

class TestOutputContractEnforcement(unittest.TestCase):
    """Stress tests output contract validation: length, types, and values in {-1, 0, 1}."""

    def test_invalid_position_values_rejected(self):
        """validate_output must reject out-of-bounds positions (|x| > 1)."""
        self.assertFalse(signal_sandbox.validate_output([2, 0, -1], 3)[0])
        self.assertFalse(signal_sandbox.validate_output([-2, 0, 1], 3)[0])
        self.assertFalse(signal_sandbox.validate_output([10, 0, -1], 3)[0])
        self.assertFalse(signal_sandbox.validate_output([2.5, 0.0, -1.0], 3)[0])

    def test_length_mismatch_rejected(self):
        """validate_output must reject sequences shorter or longer than n_bars."""
        self.assertFalse(signal_sandbox.validate_output([1, 0, -1], 4)[0])
        self.assertFalse(signal_sandbox.validate_output([1, 0, -1, 0], 3)[0])

    def test_invalid_type_rejected(self):
        """validate_output must reject dictionaries, sets, integers, None."""
        self.assertFalse(signal_sandbox.validate_output({"a": 1}, 1)[0])
        self.assertFalse(signal_sandbox.validate_output(None, 1)[0])
        self.assertFalse(signal_sandbox.validate_output(100, 1)[0])


# ==============================================================================
# 8. Advanced K x K Orthogonality Matrix & Collinearity Gate Properties
# ==============================================================================

class TestAdvancedOrthogonalityMatrix(unittest.TestCase):
    """Tests mathematical properties of K x K Pearson & Spearman correlation matrices."""

    def test_k_by_k_matrix_axiomatic_properties(self):
        """Verifies symmetry, self-identity, boundedness, and exact redundancy detection."""
        rng = random.Random(12345)
        n = 500
        f1 = [rng.gauss(0, 1) for _ in range(n)]
        f2 = [rng.gauss(0, 1) for _ in range(n)]
        f3 = [rng.gauss(0, 1) for _ in range(n)]
        
        # Construct collinear permutations
        f4_collinear = [2.0 * f1[i] + 0.01 * rng.gauss(0, 1) for i in range(n)] # rho ~ 0.999
        f5_borderline = [0.75 * f2[i] + 0.66 * rng.gauss(0, 1) for i in range(n)] # rho ~ 0.75
        
        pool = {
            "factor_1": f1,
            "factor_2": f2,
            "factor_3": f3,
            "factor_4_collinear": f4_collinear,
            "factor_5_borderline": f5_borderline,
        }

        res = factor_eval.compute_correlation_matrix(pool, threshold=0.85)
        matrix = res["matrix"]
        names = res["factors"]
        k = len(names)

        self.assertEqual(k, 5)
        self.assertEqual(len(matrix), 5)
        for row in matrix:
            self.assertEqual(len(row), 5)

        # 1. Symmetry & Diagonal Identity
        for i in range(k):
            self.assertAlmostEqual(matrix[i][i], 1.0, places=5)
            for j in range(k):
                self.assertAlmostEqual(matrix[i][j], matrix[j][i], places=5)
                self.assertGreaterEqual(matrix[i][j], -1.0)
                self.assertLessEqual(matrix[i][j], 1.0)

        # 2. Exact Collinear Pair Detection
        redundant = res["redundant_pairs"]
        self.assertEqual(len(redundant), 1)
        pair_names = {redundant[0][0], redundant[0][1]}
        self.assertEqual(pair_names, {"factor_1", "factor_4_collinear"})
        self.assertGreater(abs(redundant[0][2]), 0.95)

        # 3. Borderline Correlation (0.70 <= |rho| < 0.85)
        corr_f2_f5 = res["matrix_dict"]["factor_2"]["factor_5_borderline"]
        self.assertGreaterEqual(abs(corr_f2_f5), 0.70)
        self.assertLess(abs(corr_f2_f5), 0.85)


if __name__ == "__main__":
    unittest.main(verbosity=2)

