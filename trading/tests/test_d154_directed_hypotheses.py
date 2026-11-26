"""D-154: directed hypothesis spec / dedupe / prestage detail / ledger hyp_id / next_proposed quota."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "agent"))
sys.path.insert(0, str(HERE.parent / "agent" / "nodes"))

import hypothesis_registry as hr  # noqa: E402
import strategy  # noqa: E402
import trials_ledger  # noqa: E402


def _h(hid, status="proposed", factors=(), topic=None, **kw):
    d = {"id": hid, "topic": topic or f"topic {hid}", "status": status,
         "factors": list(factors), "source": "research"}
    d.update(kw)
    return d


class _Tmp(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.reg = Path(self.td.name) / "hypothesis_registry.json"

    def tearDown(self):
        self.td.cleanup()

    def save(self, items):
        hr.save_registry(items, path=self.reg)

    def get(self, hid):
        return next(e for e in hr.load_registry(path=self.reg) if e["id"] == hid)


class TestA_OwnFactors(_Tmp):
    def test_own_factors_preferred_over_keyword(self):
        self.save([_h("hyp_a1", factors=["oi_price_divergence", "btc_lead_lag"], topic="funding crowding")])
        with mock.patch.object(hr, "recent_pool_factors", return_value=[]):
            specs = strategy._directed_hypothesis_specs(cycle=5, registry_path=self.reg)
        self.assertEqual(len(specs), 1)
        names = [f["name"] for f in specs[0]["params"]["factors"]]
        self.assertEqual(names, ["oi_price_divergence", "btc_lead_lag"])

    def test_invalid_own_factors_fallback_keyword(self):
        self.save([_h("hyp_a2", factors=["no_such_factor_zz"], topic="basis premium")])
        with mock.patch.object(hr, "recent_pool_factors", return_value=[]):
            specs = strategy._directed_hypothesis_specs(cycle=5, registry_path=self.reg)
        names = [f["name"] for f in specs[0]["params"]["factors"]]
        self.assertEqual(names, ["basis_mean_reversion", "funding_crowding"])

    def test_unmappable_marked_data_gap(self):
        # D-154c：含机制关键词（如"突破"）的会被确定性兜底选中池因子；这里用无任何机制词的 topic
        self.save([_h("hyp_a3", topic="zzqx 无机制占位")])
        with mock.patch.object(hr, "recent_pool_factors", return_value=[]):
            specs = strategy._directed_hypothesis_specs(cycle=5, registry_path=self.reg)
        self.assertEqual(specs, [])
        self.assertEqual(self.get("hyp_a3")["status"], "data_gap")

    def test_weights_configurable(self):
        self.save([_h("hyp_a4", factors=["oi_price_divergence", "btc_lead_lag"])])
        with mock.patch.object(strategy, "DIRECTED_WEIGHTS", (0.5, 0.5)), \
                mock.patch.object(hr, "recent_pool_factors", return_value=[]):
            specs = strategy._directed_hypothesis_specs(cycle=5, registry_path=self.reg)
        self.assertEqual([f["weight"] for f in specs[0]["params"]["factors"]], [0.5, 0.5])


class TestB_ComboDedupe(_Tmp):
    def test_inherit_falsified_no_backtest(self):
        self.save([
            _h("hyp_old", status="falsified", factors=["funding_crowding", "funding_momentum"]),
            _h("hyp_new", factors=["funding_momentum", "funding_crowding"]),
        ])
        with mock.patch.object(hr, "recent_pool_factors", return_value=[]):
            specs = strategy._directed_hypothesis_specs(cycle=7, registry_path=self.reg)
        self.assertEqual(specs, [])
        e = self.get("hyp_new")
        self.assertEqual(e["status"], "falsified")
        self.assertEqual(e["duplicate_of"], "hyp_old")
        self.assertTrue(e["falsified_reason"].startswith("inherited:"))

    def test_other_tf_allowed_until_three_then_cooled(self):
        fs = ["a_f", "b_f"]
        reg = [_h("hyp_x1", status="falsified", factors=fs, tested_tf="1h")]
        self.assertFalse(hr.combo_falsified_status(fs, "4h", reg=hr.load_registry(path=self.reg) or
                                                   [hr._normalize_entry(r) for r in reg])["blocked"])
        self.assertTrue(hr.combo_falsified_status(fs, "1h", reg=[hr._normalize_entry(r) for r in reg])["blocked"])
        reg3 = [hr._normalize_entry(_h(f"hyp_x{i}", status="falsified", factors=fs, tested_tf=t))
                for i, t in enumerate(("1h", "15m", "4h"))]
        st = hr.combo_falsified_status(fs, "5m", reg=reg3)
        self.assertTrue(st["blocked"])
        self.assertIn("combo_cooled", st["reason"])


class TestC_PrestageDetail(_Tmp):
    def test_gate_and_metrics_in_reason(self):
        d = Path(self.td.name)
        disc = d / "discards.jsonl"
        led = d / "ledger.jsonl"
        disc.write_text(json.dumps({"key": "k1", "stage": "challenge", "reason": "challenge:hyp_id=hyp_c1 E<gate"}) + "\n", encoding="utf-8")
        led.write_text(json.dumps({"key": "k1", "sharpe": -0.5, "trades": 40, "net_expected_payoff": -0.01}) + "\n", encoding="utf-8")
        self.save([_h("hyp_c1", status="testing", factors=["a", "b"])])
        hr.register_directed_spec("hyp_c1", cycle=3, spec_key="k1", path=self.reg)
        with mock.patch.object(trials_ledger, "discards_path", return_value=disc), \
                mock.patch.object(trials_ledger, "ledger_path", return_value=led), \
                mock.patch.object(hr, "ingest_from_sources", return_value={}):
            hr._settle_directed_pending(set(), 4, path=self.reg)
        e = self.get("hyp_c1")
        self.assertEqual(e["failures"], 1)
        hr.record_trial_outcome("hyp_c1", passed=False, reason="x", path=self.reg, falsify_after=1)
        # reason recorded on falsify; check detail function directly
        with mock.patch.object(trials_ledger, "discards_path", return_value=disc), \
                mock.patch.object(trials_ledger, "ledger_path", return_value=led):
            gate, m = hr._prestage_detail("k1", "hyp_c1")
        self.assertTrue(gate.startswith("challenge"))
        self.assertEqual(m["sharpe"], -0.5)
        self.assertEqual(m["trades"], 40)
        self.assertIn("E", m)

    def test_unknown_gate_keeps_metrics(self):
        d = Path(self.td.name)
        led = d / "ledger.jsonl"
        led.write_text(json.dumps({"key": "k2", "sharpe": 0.1, "trades": 5}) + "\n", encoding="utf-8")
        with mock.patch.object(trials_ledger, "discards_path", return_value=d / "none.jsonl"), \
                mock.patch.object(trials_ledger, "ledger_path", return_value=led):
            gate, m = hr._prestage_detail("k2")
        self.assertEqual(gate, "unknown_gate")
        self.assertEqual(m["trades"], 5)

    def test_zero_trades_not_counted_as_falsify(self):
        self.save([_h("hyp_z", status="testing", factors=["a", "b"])])
        for _ in range(3):
            hr.record_trial_outcome("hyp_z", passed=False, reason="r", path=self.reg, trades=0)
        e = self.get("hyp_z")
        self.assertEqual(e["failures"], 0)
        self.assertEqual(e["status"], "data_gap")
        self.assertEqual(e["invalid_trials"], 3)


class TestD_LedgerHypId(unittest.TestCase):
    def test_hyp_id_from_rationale(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        led = Path(td.name) / "trials_ledger.jsonl"
        r = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h", "params": {},
             "sharpe": 0.3, "trades": 10, "years": 1.0,
             "rationale": "[HYP-DIRECTED] hyp_abc123: funding"}
        with mock.patch.object(trials_ledger, "ledger_dir", return_value=Path(td.name)), \
                mock.patch.object(trials_ledger, "ledger_path", return_value=led), \
                mock.patch.object(trials_ledger, "is_trial", return_value=True), \
                mock.patch.object(trials_ledger, "_load_stats", return_value={"sample": []}), \
                mock.patch.object(trials_ledger, "_save_stats"), \
                mock.patch.object(trials_ledger, "_rollup_update_safe"), \
                mock.patch.object(trials_ledger, "_welford"), \
                mock.patch.object(trials_ledger, "_prune", return_value=0), \
                mock.patch.object(trials_ledger, "aggregate", return_value={"n": 1, "n_retained": 1}), \
                mock.patch.dict(sys.modules, {"dsr_effective": mock.MagicMock()}):
            trials_ledger.record_results([r], cycle=1)
        row = json.loads(led.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(row["hyp_id"], "hyp_abc123")
        self.assertIn("HYP-DIRECTED", row["rationale"])


class TestE_NextProposed(_Tmp):
    def test_cooled_primary_demoted_and_cold_quota(self):
        items = [_h(f"hyp_f{i}", status="falsified", factors=["hot", f"x{i}"]) for i in range(5)]
        items += [_h(f"hyp_p{i}", factors=["warm", "warm2"], updated_cycle=100 + i, paper_refs=["r"]) for i in range(6)]
        items += [_h("hyp_hot", factors=["hot", "warm"], updated_cycle=999, paper_refs=["r"])]
        items += [_h("hyp_cold", factors=["rare_one", "warm"], updated_cycle=1)]
        self.save(items)
        out = hr.next_proposed(limit=3, path=self.reg, new_factors=[])
        ids = [e["id"] for e in out]
        self.assertNotIn("hyp_hot", ids)
        self.assertIn("hyp_cold", ids)
        self.assertIn("hot", hr.cooled_factors(hr.load_registry(path=self.reg)))

    def test_new_pool_factor_counts_as_cold(self):
        items = [_h(f"hyp_p{i}", factors=["w1", "w2"], updated_cycle=100 + i, paper_refs=["r"]) for i in range(4)]
        items += [_h("hyp_new", factors=["w1", "w2", "mined_new"], updated_cycle=1)]
        # make mined_new appear twice so only the 'new pool' path qualifies it
        items += [_h("hyp_dup", status="validated", factors=["mined_new"])]
        self.save(items)
        self.assertNotIn("hyp_new", [e["id"] for e in hr.next_proposed(limit=2, path=self.reg, new_factors=[])])
        self.assertIn("hyp_new", [e["id"] for e in hr.next_proposed(limit=2, path=self.reg, new_factors=["mined_new"])])

    def test_factor_miner_missing_returns_empty(self):
        with mock.patch.dict(sys.modules, {"factor_miner": None}):
            self.assertEqual(hr.recent_pool_factors(), [])


if __name__ == "__main__":
    unittest.main()
