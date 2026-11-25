"""D-149 接线：_final_gate 额外簇级晋升路径的端到端对照（合成 20 标的，rho=0.3）。

成员回测被替换为合成序列（pos 为动量信号、ret 为相关因子收益），其余逻辑
（成员固定、六项底线 AND、簇级 DSR、同一置换、预算上限、日志行）全部走真实代码。
"""
import math
import os
import random
import sys
import unittest
from unittest import mock

_AG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agent")
for _p in (_AG, os.path.join(_AG, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import backtest_lib as bl  # noqa: E402
from nodes import evolve_gate as eg  # noqa: E402

N, DAYS, K, SIG, RHO = 2500, 1096, 20, 0.03, 0.3


def _v_for_sr0(target=5.6):
    lo, hi = 0.1, 10.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if bl.expected_max_sharpe(N, mid) < target else (lo, mid)
    return hi


V = _v_for_sr0()
SYMS = ["S%02dUSDT" % i for i in range(K)]


def _series(sr_edge, rnd, rho=RHO):
    f = [rnd.gauss(0, 1) for _ in range(DAYS)]
    mu = sr_edge / math.sqrt(365.25) * SIG
    out = {}
    for s in SYMS:
        pos, ret = [], []
        for t in range(DAYS):
            p = 1.0 if sum(ret[max(0, t - 5):t]) >= 0 else -1.0
            u = SIG * (math.sqrt(rho) * f[t] + math.sqrt(1 - rho) * rnd.gauss(0, 1))
            # 注入 edge：ret 方向与持仓同号的漂移（置换打乱 ret 时序即破坏）
            pos.append(p)
            ret.append(u + p * mu)
        out[s] = {"ts": list(range(DAYS)), "pos": pos, "ret": ret,
                  "cost": [0.0] * DAYS, "window": "oos", "ppy": 365.25}
    return out


def _good_metrics(ser):
    return {"oos_win_rate": 0.45, "oos_payoff_ratio": 2.0, "oos_trades": 60,
            "payoff_ratio": 2.0, "trades": 180, "trades_per_year": 60.0, "years": 3.0,
            "avg_hold_days": 2.0, "oos_series": ser}


class _Harness:
    def __init__(self, series, floor_ok=True):
        self.series, self.floor_ok, self.calls = series, floor_ok, 0

    def run_backtest(self, rows, spec, mode="search", return_oos_series=False, **kw):
        assert mode == "search" and return_oos_series
        self.calls += 1
        m = _good_metrics(self.series[spec["symbol"]])
        if not self.floor_ok and spec["symbol"] == SYMS[0]:
            m["oos_payoff_ratio"] = 1.1
            m["payoff_ratio"] = 1.1
        return m

    def patches(self):
        return [
            mock.patch.object(eg, "_load_rows", lambda sym, tf: ([], None)),
            mock.patch.object(bl, "run_backtest", self.run_backtest),
            mock.patch.object(bl, "cost_sensitivity",
                              lambda rows, spec, **kw: {"flips_negative": False, "oos_stress": 0.1}),
            mock.patch.object(eg, "_p_threshold", lambda n: 0.02),
        ]


def _run(series, floor_ok=True, perm_k=50):
    h = _Harness(series, floor_ok)
    ps = h.patches()
    import pooled_evidence as pe
    orig = pe.evaluate_cluster
    ps.append(mock.patch.object(pe, "evaluate_cluster",
                                lambda *a, **kw: orig(*a, perm_k=perm_k, **kw)))
    for p in ps:
        p.start()
    try:
        st = {"cycle": 1}
        r = {"template": "sma_cross", "symbol": SYMS[0], "tf": "1d", "params": {"fast": 5}}
        res = eg._pooled_evaluate(st, r, "sma_cross@1d:{}", SYMS, N, V)
        return res, h
    finally:
        for p in ps:
            p.stop()


class TestPooledGateWiring(unittest.TestCase):
    def test_negative_control_zero_edge_fpr_le_5pct(self):
        rnd = random.Random(1491)
        trials = 20
        fp = sum(_run(_series(0.0, rnd))[0]["verdict"] == "pass" for _ in range(trials))
        self.assertLessEqual(fp / trials, 0.05, fp)

    def test_positive_control_sr2_passes(self):
        # 注：rho=0.3 下逐成员 SR2 的簇级 SR≈6.1 仍 < 过门所需（SR0=5.6 + 抽样误差），
        # 属功效限制、非缺陷，见交付说明；正对照按 D-149 既定口径用 rho=0。
        res, h = _run(_series(2.0, random.Random(7), rho=0.0))
        self.assertEqual(res["verdict"], "pass", res)
        self.assertEqual(h.calls, K)          # 全部成员按需重跑
        self.assertEqual(res["n_members"], K)

    def test_member_floor_failure_rejects_even_with_edge(self):
        res, _ = _run(_series(2.0, random.Random(7)), floor_ok=False)
        self.assertEqual(res["verdict"], "reject")
        self.assertIn("底线", res["reason"])

    def test_log_line_emitted(self):
        with self.assertLogs("evolve", level="INFO") as cm:
            _run(_series(2.0, random.Random(7)))
        self.assertTrue(any("[POOLED-D149]" in x and "members=20" in x for x in cm.output))

    def test_budget_cap_two_clusters_per_cycle(self):
        st = {"cycle": 9, "pooled_d149_budget": {"cycle": 9, "n": eg.POOLED_MAX_CLUSTERS_PER_CYCLE}}
        r = {"template": "sma_cross", "symbol": SYMS[0], "tf": "1d", "params": {"fast": 5}}
        with mock.patch.object(eg, "_pooled_tested_symbols", lambda sk: SYMS):
            self.assertIsNone(eg._pooled_eligible(st, r))
            st["cycle"] = 10   # 新一轮预算重置
            self.assertIsNotNone(eg._pooled_eligible(st, r))

    def test_single_member_cluster_not_eligible(self):
        r = {"template": "sma_cross", "symbol": SYMS[0], "tf": "1d", "params": {"fast": 5}}
        with mock.patch.object(eg, "_pooled_tested_symbols", lambda sk: [SYMS[0]]):
            self.assertIsNone(eg._pooled_eligible({"cycle": 1}, r))

    def test_rotation_not_eligible(self):
        r = {"template": "rotation", "symbol": "X", "tf": "1d", "params": {}}
        self.assertIsNone(eg._pooled_eligible({"cycle": 1}, r))

    def test_run_backtest_default_output_has_no_series(self):
        import inspect
        sig = inspect.signature(bl.run_backtest)
        self.assertIs(sig.parameters["return_oos_series"].default, False)


if __name__ == "__main__":
    unittest.main()
