"""D-149 簇级证据合并：契约 + 小规模负/正对照（完整数字见 tmp/d149_sim.py）。"""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))
import backtest_lib as bl  # noqa: E402
import pooled_evidence as pe  # noqa: E402

N, P_TH, DAYS, K, SIG = 2500, 0.02, 1096, 20, 0.03


def _v_for_sr0(target=5.6):
    lo, hi = 0.1, 10.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if bl.expected_max_sharpe(N, mid) < target else (lo, mid)
    return hi


V = _v_for_sr0()


def _cluster(rho, sr_edge, rnd, k=K):
    f = [rnd.gauss(0, 1) for _ in range(DAYS)]
    mu = sr_edge / math.sqrt(365.25) * SIG
    mem = {}
    for i in range(k):
        pos, ret = [], []
        for t in range(DAYS):
            p = 1.0 if sum(ret[max(0, t - 5):t]) >= 0 else -1.0
            pos.append(p)
            ret.append(SIG * (math.sqrt(rho) * f[t] + math.sqrt(1 - rho) * rnd.gauss(0, 1)) + p * mu)
        mem["S%02d" % i] = {"ts": list(range(DAYS)), "pos": pos, "ret": ret, "window": "oos"}
    return mem


def _floors(mem):
    return {s: {k: True for k in pe.MEMBER_FLOOR_KEYS} for s in mem}


class TestContract(unittest.TestCase):
    def setUp(self):
        self.mem = _cluster(0.5, 3.0, random.Random(1), k=4)

    def test_perm_indices_is_full_permutation(self):
        idx = pe.block_perm_indices(1096, 20, random.Random(0))
        self.assertEqual(sorted(idx), list(range(1096)))

    def test_cherry_picked_members_rejected(self):
        sub = dict(list(self.mem.items())[:3])
        r = pe.evaluate_cluster("k", sub, list(self.mem), _floors(self.mem), N, V, P_TH)
        self.assertEqual(r["verdict"], "reject")
        self.assertIn("禁止事后挑选", r["reason"])

    def test_member_floor_failure_rejects(self):
        fl = _floors(self.mem)
        fl["S00"]["payoff"] = False
        r = pe.evaluate_cluster("k", self.mem, list(self.mem), fl, N, V, P_TH)
        self.assertEqual(r["verdict"], "reject")

    def test_missing_floor_key_fail_closed(self):
        fl = _floors(self.mem)
        del fl["S01"]["stress_cost_9bps"]
        r = pe.evaluate_cluster("k", self.mem, list(self.mem), fl, N, V, P_TH)
        self.assertEqual(r["verdict"], "reject")

    def test_locked_window_rejected(self):
        self.mem["S02"]["window"] = "locked"
        r = pe.evaluate_cluster("k", self.mem, list(self.mem), _floors(self.mem), N, V, P_TH)
        self.assertIn("锁定集隔离", r["reason"])

    def test_single_member_rejected(self):
        one = dict(list(self.mem.items())[:1])
        r = pe.evaluate_cluster("k", one, list(one), _floors(one), N, V, P_TH)
        self.assertEqual(r["verdict"], "reject")

    def test_n_trials_unchanged_sr0(self):
        self.assertAlmostEqual(bl.expected_max_sharpe(N, V), 5.6, places=3)


class TestControls(unittest.TestCase):
    def test_negative_control_zero_edge_correlated(self):
        rnd = random.Random(149)
        for rho in (0.0, 0.5, 0.8):
            fp = 0
            for _ in range(20):
                m = _cluster(rho, 0.0, rnd)
                fp += pe.evaluate_cluster("z", m, list(m), _floors(m), N, V, P_TH, perm_k=50)["verdict"] == "pass"
            self.assertLessEqual(fp / 20, 0.05, rho)

    def test_positive_control_sr2_uncorrelated_passes(self):
        m = _cluster(0.0, 2.0, random.Random(7))
        r = pe.evaluate_cluster("e", m, list(m), _floors(m), N, V, P_TH, perm_k=50)
        self.assertEqual(r["verdict"], "pass", r)


if __name__ == "__main__":
    unittest.main()
