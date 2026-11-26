"""D-155c：DSR V 去噪 + B1（OOS 赔率缺失 fail-closed）+ B3（锁定集已测过 = 跳过）。"""
import math
import os
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent" / "nodes"))

import dsr_effective as E  # noqa: E402
import backtest_lib as B  # noqa: E402
import trials_ledger as T  # noqa: E402


def _rows(n_short=600, n_long=600, true_sd=0.5, seed=3):
    rng = random.Random(seed)
    out = []
    for i in range(n_short + n_long):
        y = 0.3 if i < n_short else 3.0
        tf = "15m" if i < n_short else "4h"
        mu = rng.gauss(0.0, true_sd)
        s = rng.gauss(mu, math.sqrt(E.lo_noise_var(mu, y)))
        out.append({"template": "t", "tf": tf, "sharpe": round(s, 4), "years": y,
                    "key": "t@X@%s:%d" % (tf, i), "params": str(i)})
    return out


class TestNoise(unittest.TestCase):
    def test_lo_units_match_backtest_lib(self):
        # backtest_lib: var(sr_p)=(1+0.5 sr_p^2)/(T-1)；年化 ⇒ ×365.25；T=years*365.25
        sr, y = 2.0, 1.0
        sp = sr / math.sqrt(365.25)
        bl = 365.25 * (1 + 0.5 * sp * sp) / (y * 365.25)
        self.assertAlmostEqual(E.lo_noise_var(sr, y), bl, places=9)

    def test_denoised_recovers_true_dispersion(self):
        v, n, ns, noise = E.denoised_var(_rows(true_sd=0.8))
        self.assertEqual(ns, 2)
        self.assertLess(abs(v - 0.64), 0.35)
        v_obs = E.stratified_var(_rows(true_sd=0.8))[0]
        self.assertGreater(v_obs, v + 1.0)  # 观测方差被短样本噪声撑大


class TestApplyModes(unittest.TestCase):
    def _diag(self):
        return {"n_trials": 3000, "var_trials": 1.0, "expected_max_sr": 1.0,
                "var_measured": 1.0, "var_source": "x"}

    def _run(self, mode, rows):
        old = os.environ.get("DSR_V_MODE")
        os.environ["DSR_V_MODE"] = mode
        orig_r, orig_c = E._read_window_rows, E._load_clusters
        E._read_window_rows = lambda: rows
        E._load_clusters = lambda: set()
        try:
            d = self._diag()
            out = E.apply(d, {}, 0)
            return out, d
        finally:
            E._read_window_rows, E._load_clusters = orig_r, orig_c
            if old is None:
                os.environ.pop("DSR_V_MODE", None)
            else:
                os.environ["DSR_V_MODE"] = old

    def test_legacy_equals_d147_formula(self):
        rows = _rows()
        (n, v), d = self._run("legacy", rows)
        vs, nu, ns, yt = E.stratified_var(rows)
        self.assertEqual(v, max(vs, 0.5 / yt, 0.5))
        self.assertNotIn("V_mode", d)          # legacy 不新增任何 diag 键
        self.assertNotIn("var_denoised_raw", d)
        self.assertEqual(d["var_method"], "d147_strata_demeaned_mad")

    def test_denoised_not_below_floor(self):
        rows = _rows(true_sd=0.0)
        (n, v), d = self._run("denoised", rows)
        self.assertGreaterEqual(v, 0.5)
        self.assertEqual(d["V_mode"], "denoised")
        self.assertEqual(d["var_method"], "d155c_strata_mad_minus_lo_noise")
        T.assert_dsr_inputs_ok(d)

    def test_matched_adds_candidate_noise(self):
        os.environ["DSR_V_MODE"] = "denoised"
        try:
            d = {"V_mode": "denoised", "var_method": "d155c_strata_mad_minus_lo_noise", "var_denoised_raw": 0.7}
            v = E.matched_var(1.62, "1h", 0.7, d)
            self.assertAlmostEqual(v, 0.7 + 1 / 1.62, places=9)
            d2 = {"V_mode": "legacy"}
            self.assertEqual(E.matched_var(1.62, "1h", 2.4, d2), 2.4)
        finally:
            os.environ.pop("DSR_V_MODE", None)


class TestNullFPR(unittest.TestCase):
    def test_null_best_of_n_fpr_le_5pct(self):
        """空策略（真实 SR=0）best-of-N 选择后过 DSR 的比例 ≤5%（denoised，V_true=0 最松情形）。"""
        rng = random.Random(5)
        n_trials = 2750
        for y in (0.24, 0.54, 1.62, 3.25):
            d = {"V_mode": "denoised", "var_method": "d155c_strata_mad_minus_lo_noise", "var_denoised_raw": 0.0}
            os.environ["DSR_V_MODE"] = "denoised"
            try:
                V = E.matched_var(y, "15m", 0.5, d)
            finally:
                os.environ.pop("DSR_V_MODE", None)
            sd = math.sqrt(E.lo_noise_var(0.0, y))
            hits = 0
            M = 120
            for _ in range(M):
                best = max(rng.gauss(0.0, sd) for _ in range(n_trials))
                p = B.deflated_sharpe_ratio(observed_sharpe=best, n_trials=n_trials, skew=0.0, kurt=3.0,
                                            t_samples=max(100, int(y * 365.25)), var_trials=V)["dsr_pvalue"]
                hits += p <= 0.05
            self.assertLessEqual(hits / M, 0.05, "years=%s FPR=%.3f" % (y, hits / M))


class TestGateB1B3(unittest.TestCase):
    def test_source_b1_no_full_sample_fallback(self):
        src = (Path(__file__).resolve().parents[1] / "agent" / "nodes" / "evolve_gate.py").read_text(encoding="utf-8")
        self.assertNotIn('r.get("oos_payoff_ratio", r.get("payoff_ratio"', src)
        self.assertIn("oos_payoff_ratio_missing", src)
        self.assertIn("V_mode=%s", src)

    def test_b3_locked_skip_helpers(self):
        import evolve_gate as G
        st = {"cycle": 7}
        info, why = G._locked_skip(st, "k", "锁定集已测过")
        self.assertIsNone(info)
        self.assertTrue(G.is_locked_skip(why))
        self.assertEqual(st["locked_skip_count"], 1)
        self.assertNotIn("rejected_at_gate", st)
        self.assertFalse(G.is_locked_skip("DSR未过"))

    def test_b3_evolve_locked_skip_not_counted(self):
        """evolve.py：_final_gate 返回 locked skip ⇒ continue 发生在 tested_count 递增、
        rejected.append、structure_reject、因子扣分之前。"""
        src = (Path(__file__).resolve().parents[1] / "agent" / "nodes" / "evolve.py").read_text(encoding="utf-8")
        i_gate = src.index("info, why = _final_gate(state, c)")
        seg = src[i_gate:]
        i_skip = seg.index("if not info and is_locked_skip(why):")
        i_cont = seg.index("continue", i_skip)
        for later in ('state["tested_count"] = state.get("tested_count", 0) + 1',
                      'rejected.append(f"{key}({why})")',
                      'state.setdefault("structure_reject", {})',
                      "factors.apply_evidence(fmap, fam, -12, 55"):
            self.assertLess(i_cont, seg.index(later), later)
        # 跳过分支内不得含计数/拒绝副作用
        branch = seg[i_skip:i_cont]
        self.assertNotIn("tested_count", branch)
        self.assertNotIn("rejected", branch)
        import evolve as EV
        self.assertIs(EV.is_locked_skip, __import__("evolve_gate").is_locked_skip)


if __name__ == "__main__":
    unittest.main()
