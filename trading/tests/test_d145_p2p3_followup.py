"""D-145 接续：P2-4/P2-5 定向假设 spec + P3-3 OOS 收益持久化（离线、不写真实运行文件）。"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

AGENT = Path(__file__).resolve().parents[1] / "agent"
for _p in (str(AGENT), str(AGENT / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hypothesis_registry as hr  # noqa: E402
import portfolio_engine as pe  # noqa: E402
import nodes.strategy as strategy  # noqa: E402


def _hyp(hid, topic, mech=""):
    return {"id": hid, "topic": topic, "mechanism": mech, "source": "research_briefs",
            "status": "proposed", "factors": [], "paper_refs": ["arxiv:1"]}


class TestDirectedHypothesisSpecs(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.reg = Path(self.td.name) / "hypothesis_registry.json"
        hr.save_registry([
            _hyp("h_fund", "Funding rate crowding reversal"),
            _hyp("h_basis", "Perp basis mean reversion"),
            _hyp("h_pair", "BTC-ETH pair spread cointegration"),
            _hyp("h_none", "Unrelated sentiment idea"),
        ], path=self.reg)

    def tearDown(self):
        self.td.cleanup()

    def test_generates_at_most_two_and_backfills_factors(self):
        specs = strategy._directed_hypothesis_specs(cycle=7, registry_path=self.reg)
        self.assertLessEqual(len(specs), 2)
        self.assertEqual(len(specs), 2)
        reg = {e["id"]: e for e in hr.load_registry(path=self.reg)}
        testing = [e for e in reg.values() if e["status"] == "testing"]
        self.assertEqual(len(testing), 2)
        for e in testing:
            self.assertTrue(e["factors"], e)
            self.assertTrue(all(f in strategy._STRUCTURAL_BUILTIN_FACTORS for f in e["factors"]))
        self.assertEqual(reg["h_none"]["status"], "proposed")
        for s in specs:
            self.assertEqual(s["template"], "factor_combo")
            names = [f["name"] for f in s["params"]["factors"]]
            self.assertTrue(all(n in strategy._STRUCTURAL_BUILTIN_FACTORS for n in names))

    def test_limit_clamped_to_two(self):
        specs = strategy._directed_hypothesis_specs(cycle=1, limit=10, registry_path=self.reg)
        self.assertLessEqual(len(specs), 2)

    def test_mapping(self):
        self.assertEqual(strategy._map_hypothesis_factors({"topic": "open interest divergence"})[0],
                         "oi_price_divergence")
        self.assertEqual(strategy._map_hypothesis_factors({"topic": "nothing"}), [])

    def test_sync_cycle_falsifies_after_three_rejections(self):
        specs = strategy._directed_hypothesis_specs(cycle=1, limit=1, registry_path=self.reg)
        self.assertEqual(len(specs), 1)
        hid = next(e["id"] for e in hr.load_registry(path=self.reg) if e["status"] == "testing")
        with mock.patch.object(hr, "ingest_from_sources", return_value={"added": 0, "total": 0}):
            for cyc in (2, 3, 4):
                hr.sync_cycle({"cycle": cyc}, [], [], [{"spec": specs[0], "reason": "oos_e<0"}],
                              path=self.reg)
        e = {x["id"]: x for x in hr.load_registry(path=self.reg)}[hid]
        self.assertEqual(e["status"], "falsified")
        self.assertEqual(e["failures"], 3)

    def test_sync_cycle_validates(self):
        specs = strategy._directed_hypothesis_specs(cycle=1, limit=1, registry_path=self.reg)
        hid = next(e["id"] for e in hr.load_registry(path=self.reg) if e["status"] == "testing")
        entry = {"key": "k1", "spec": specs[0], "metrics": {"oos_net_expected_payoff": 0.3}}
        with mock.patch.object(hr, "ingest_from_sources", return_value={"added": 0, "total": 0}):
            hr.sync_cycle({"cycle": 5}, [entry], [entry], [], path=self.reg)
        e = {x["id"]: x for x in hr.load_registry(path=self.reg)}[hid]
        self.assertEqual(e["status"], "validated")

    def test_registry_failure_degrades_to_empty(self):
        with mock.patch.object(hr, "next_proposed", side_effect=RuntimeError("boom")):
            self.assertEqual(strategy._directed_hypothesis_specs(cycle=1, registry_path=self.reg), [])

    def test_mark_testing_factors_param_backward_compatible(self):
        r = hr.mark_testing("h_fund", signal_file="sig_x.py", cycle=3, path=self.reg)
        self.assertIn("sig_x", r["factors"])
        r = hr.mark_testing("h_basis", cycle=3, path=self.reg, factors=["basis_mean_reversion"])
        self.assertEqual(r["factors"], ["basis_mean_reversion"])


def _cand(pnls, oos_n):
    return {"oos_trades": oos_n,
            "trades_detail": [{"exit_bar": i, "net_pnl": p} for i, p in enumerate(pnls)]}


class TestOosReturnsPersistence(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.base = Path(self.td.name) / "oos_returns"
        self.rep = Path(self.td.name) / "portfolio_report.json"

    def tearDown(self):
        self.td.cleanup()

    def test_extract_tail_oos(self):
        self.assertEqual(pe.extract_oos_returns(_cand([9, 9, 0.1, -0.2, 0.3], 3)), [0.1, -0.2, 0.3])
        self.assertEqual(pe.extract_oos_returns({"oos_trades": 3}), [])

    def test_save_load_roundtrip_and_cap(self):
        pnls = [((i % 7) - 3) / 100 for i in range(900)]
        p = pe.save_oos_returns("factor_combo@BTCUSDT@1h|x", _cand(pnls, 800), cycle=1,
                                base_dir=self.base)
        self.assertTrue(p and p.exists())
        rm = pe.load_returns_by_key(["factor_combo@BTCUSDT@1h|x", "missing"], base_dir=self.base)
        self.assertEqual(list(rm), ["factor_combo@BTCUSDT@1h|x"])
        self.assertEqual(len(rm["factor_combo@BTCUSDT@1h|x"]), pe.OOS_RETURNS_MAX_LEN)

    def test_save_skips_short(self):
        self.assertIsNone(pe.save_oos_returns("k", _cand([0.1], 1), base_dir=self.base))

    def test_evaluate_from_pop_uses_returns_and_filters_corr(self):
        a = [0.01, -0.02, 0.03, -0.01, 0.02, 0.0, 0.015, -0.005]
        b = [x * 2 for x in a]            # 完全相关 → 应被过滤
        c = [0.02, 0.01, -0.03, 0.0, -0.01, 0.025, -0.02, 0.01]
        for k, s in (("A", a), ("B", b), ("C", c)):
            pe.save_oos_returns(k, _cand(s, len(s)), base_dir=self.base)
        pop = [{"key": k, "status": "validated", "metrics": {"oos_sharpe": sh}}
               for k, sh in (("A", 3.0), ("B", 2.0), ("C", 1.0))]
        rep = pe.evaluate_from_pop(pop, {"cycle": 9}, base_dir=self.base, out_path=self.rep)
        self.assertEqual(rep["corr_source"], "returns")
        keys = [s["key"] for s in rep["selected"]]
        self.assertIn("A", keys)
        self.assertNotIn("B", keys)
        self.assertEqual(rep["vol_source"], "returns")


class TestEvolveWiring(unittest.TestCase):
    def test_evolve_calls_from_pop_and_saves_oos(self):
        src = (AGENT / "nodes" / "evolve.py").read_text(encoding="utf-8")
        self.assertIn("_pe.evaluate_from_pop(pop, state)", src)
        self.assertIn("_pe.save_oos_returns(key, _src, cycle=cyc)", src)

    def test_strategy_appends_directed_after_cap(self):
        src = (AGENT / "nodes" / "strategy.py").read_text(encoding="utf-8")
        i_cap = src.index("specs = _apply_spec_cap(_uniq, cycle=_cycle, syms=_syms)")
        i_dir = src.index("_directed_hypothesis_specs(cycle=_cycle)")
        self.assertLess(i_cap, i_dir)


if __name__ == "__main__":
    unittest.main()
