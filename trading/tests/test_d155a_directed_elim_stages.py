"""D-155a：optimize / control / worker_pipeline 淘汰点为定向假设候选补记 discard（带 hyp_id），
判据不变；AlphaMiner / ComboArchitect 推理档走独立角色键（medium）。"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent"))

import config  # noqa: E402
import trials_ledger as tl  # noqa: E402
import directed_elim as de  # noqa: E402

def _node(name):
    """直接按文件加载节点模块，绕开 nodes/__init__（它会连带导入整个图）。"""
    import importlib.util
    key = "_d155a_node_" + name
    if key in sys.modules:
        return sys.modules[key]
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "agent", "nodes", name + ".py")
    spec = importlib.util.spec_from_file_location(key, p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


HID = "hyp_ab12cd"
TAG = f"[HYP-DIRECTED] {HID}: test"


class _LedgerSandbox(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.dp = Path(self._td.name) / "discards.jsonl"
        self._p = mock.patch.object(tl, "discards_path", return_value=self.dp)
        self._p2 = mock.patch.object(tl, "ledger_dir", return_value=Path(self._td.name))
        self._p.start()
        self._p2.start()

    def tearDown(self):
        self._p.stop()
        self._p2.stop()
        self._td.cleanup()

    def rows(self):
        if not self.dp.exists():
            return []
        return [json.loads(x) for x in self.dp.read_text(encoding="utf-8").splitlines() if x.strip()]


class TestLedgerHelpers(_LedgerSandbox):
    def test_parse_and_record(self):
        self.assertEqual(de.directed_hyp_id({"rationale": TAG}), HID)
        self.assertEqual(de.directed_hyp_id({"rationale": "plain"}), "")
        c = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h", "params": {},
             "rationale": TAG, "sharpe": 1.0}
        with self.assertLogs(de.log, level="INFO") as cm:
            self.assertTrue(de.record_directed_elim(7, c, "optimize", "gate=x"))
        self.assertTrue(any("[HYP-DIRECTED-ELIM]" in m for m in cm.output))
        r = self.rows()[0]
        self.assertEqual((r["stage"], r["hyp_id"], r["cycle"]), ("optimize", HID, 7))
        self.assertIn("gate=x", r["reason"])
        # 非定向候选不写
        self.assertFalse(de.record_directed_elim(7, {"rationale": "x"}, "optimize"))
        self.assertEqual(len(self.rows()), 1)

    def test_legacy_row_shape_unchanged(self):
        tl.record_discard(1, "k", "r", stage="final_gate")  # 原函数未改：旧行无 hyp_id
        self.assertNotIn("hyp_id", self.rows()[0])

    def test_prestage_detail_reads_new_stages(self):
        import hypothesis_registry as hr
        for st in ("optimize", "control", "worker_pipeline"):
            self.dp.unlink(missing_ok=True)
            de.record_discard(3, "unrelated@key", f"{st}:hyp_id={HID} gate=y", st, hyp_id=HID)
            with mock.patch.object(tl, "ledger_path", return_value=Path(self._td.name) / "none.jsonl"):
                gate, _m = hr._prestage_detail("spec_key_not_matching", HID)
            self.assertTrue(gate.startswith(st), (st, gate))
            self.assertNotIn("unknown_gate", gate)


class TestControlNode(_LedgerSandbox):
    def test_overfit_directed_recorded_verdict_unchanged(self):
        control = _node("control")
        opt = [{"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h",
                "params": {"x": 1.0}, "fitness": 1.0, "rationale": TAG}]
        fake_res = [{"idx": i, "profit_factor": 1.0} for i in range(6)]
        with tempfile.TemporaryDirectory() as bt, \
                mock.patch.object(control, "D_BACKTESTS", Path(bt)), \
                mock.patch.object(control, "read_json", return_value=opt), \
                mock.patch.object(control.params, "perturb_numeric", return_value=[{"x": 1.1}] * 6), \
                mock.patch.object(control, "execute", return_value=fake_res), \
                mock.patch.object(control.population, "fitness", return_value=0.1):
            out = control.run({"cycle": 5}, "")
        self.assertEqual(out["controlled"][0]["verdict"], "overfit")
        rows = self.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["stage"], rows[0]["hyp_id"]), ("control", HID))
        self.assertIn("gate=overfit", rows[0]["reason"])

    def test_pass_not_recorded(self):
        control = _node("control")
        opt = [{"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h",
                "params": {"x": 1.0}, "fitness": 1.0, "rationale": TAG}]
        fake_res = [{"idx": i, "profit_factor": 1.0} for i in range(6)]
        with tempfile.TemporaryDirectory() as bt, \
                mock.patch.object(control, "D_BACKTESTS", Path(bt)), \
                mock.patch.object(control, "read_json", return_value=opt), \
                mock.patch.object(control.params, "perturb_numeric", return_value=[{"x": 1.1}] * 6), \
                mock.patch.object(control, "execute", return_value=fake_res), \
                mock.patch.object(control.population, "fitness", return_value=0.9):
            out = control.run({"cycle": 5}, "")
        self.assertEqual(out["controlled"][0]["verdict"], "pass")
        self.assertEqual(self.rows(), [])


class TestOptimizeEntryGate(_LedgerSandbox):
    def test_entry_gate_reject_recorded_and_unchanged(self):
        optimize = _node("optimize")
        r = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h", "params": {},
             "profit_factor": 1.2, "trades_per_year": 1.0, "win_rate": 0.5, "rationale": TAG}
        with tempfile.TemporaryDirectory() as bt, \
                mock.patch.object(optimize, "D_BACKTESTS", Path(bt)), \
                mock.patch.object(optimize, "D_EVOLUTION", Path(bt)), \
                mock.patch.object(optimize, "read_json", side_effect=[{"results": [r]}, {}]), \
                mock.patch.object(optimize.regime_eval, "entry_e_gate", return_value=(True, {})), \
                mock.patch.object(optimize.regime_eval, "log_entry"):
            out = optimize.run({"cycle": 9}, "")
        self.assertEqual(out["optimized"], [])
        self.assertIn("三重门禁", out["digest"])
        rows = self.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["stage"], rows[0]["hyp_id"]), ("optimize", HID))
        self.assertIn("tpy_ok=False", rows[0]["reason"])


class TestWorkerPipeline(_LedgerSandbox):
    def test_lookahead_reject_recorded(self):
        import worker_pipeline as wp
        item = {"template": "factor_combo", "params": {}, "rationale": TAG}
        with mock.patch.object(wp, "_factor_lookahead_check", return_value=["shift(-1)"]), \
                mock.patch.object(wp, "_telemetry"):
            out = wp._step_red_verify([item], {"cycle": 11})
        self.assertEqual(out, [])
        rows = self.rows()
        self.assertEqual((rows[0]["stage"], rows[0]["hyp_id"], rows[0]["cycle"]),
                         ("worker_pipeline", HID, 11))

    def test_role_effort_keys(self):
        self.assertEqual(config.role_effort("alpha_miner"), "medium")
        self.assertEqual(config.role_effort("combo_architect"), "medium")
        self.assertEqual(config.role_effort("worker"), "low")

    def test_call_worker_uses_role_keys(self):
        import worker_pipeline as wp
        seen = {}

        def fake(msgs, **kw):
            seen.setdefault("efforts", []).append(kw.get("reasoning_effort"))
            return '{"ok": 1}'

        with mock.patch.object(wp.llm, "_chat_ark", side_effect=fake), \
                mock.patch.object(wp, "_telemetry"):
            wp._call_worker("p", "m", 10, "AlphaMiner")
            wp._call_worker("p", "m", 10, "ComboArchitect")
            wp._call_worker("p", "m", 10, "Other")
        self.assertEqual(seen["efforts"], ["medium", "medium", "low"])


if __name__ == "__main__":
    unittest.main()
