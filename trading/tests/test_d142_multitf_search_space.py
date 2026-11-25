#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-142 multi-timeframe & multi-template search space expansion tests."""
import json
import os
import socket
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "agent"
for _p in (str(AGENT), str(AGENT / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config  # noqa: E402
import factor_combo  # noqa: E402
import nodes.strategy as strategy  # noqa: E402


def _block_real_sockets(*args, **kwargs):
    raise AssertionError("Real network socket access is forbidden in unit tests")


class TestD142MultiTFSearchSpace(unittest.TestCase):
    def setUp(self):
        self._sock_p1 = mock.patch.object(socket, "create_connection", side_effect=_block_real_sockets)
        self._sock_p2 = mock.patch.object(socket.socket, "connect", side_effect=_block_real_sockets)
        self._sock_p1.start()
        self._sock_p2.start()
        self.addCleanup(self._sock_p1.stop)
        self.addCleanup(self._sock_p2.stop)
        self._reset_caches()
        self.addCleanup(self._reset_caches)

    @staticmethod
    def _reset_caches():
        strategy._BURNED_CACHE.update({
            "cycle": None, "sig": None, "disk_mtime_ns": None,
            "from_state": False, "factors": {}, "keys": set(),
        })
        strategy._EPOCH_CACHE.clear()
        strategy._STRATEGY_EPOCH_CACHE.clear()
        factor_combo.invalidate_known_cache()

    @staticmethod
    def _fake_factors():
        return [
            {"factor": f"SyntheticAlpha_{i:02d}_v1", "ic": 0.06 - i * 0.002}
            for i in range(16)
        ]

    def test_steer_default_preserves_15m_factor_consensus(self):
        st = {"cycle": 200, "generation": 12, "locked_tested_regions": {}, "locked_region_nb_visits": {}}
        fake_eval = self._fake_factors()
        fake_reg = {e["factor"]: {} for e in fake_eval}
        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(config, "D_STATE", Path(td)), \
             mock.patch.object(strategy, "_eval_active_entries", return_value=fake_eval), \
             mock.patch("signal_sandbox.load_registry", return_value=fake_reg), \
             mock.patch("signal_sandbox.quarantined_names", return_value=set()), \
             mock.patch("ceo_controls.is_paused", return_value=False), \
             mock.patch("ceo_controls.get_factor_priority", return_value=[]), \
             mock.patch("template_breaker.is_banned", return_value=False), \
             mock.patch.object(factor_combo, "factor_exists", return_value=True):
            steered = strategy._steer_consensus_15m(st, max_specs=6)
        self.assertEqual(len(steered), 6)
        fsets = set()
        for s in steered:
            self.assertEqual(s["tf"], "15m")
            self.assertEqual(s["template"], "factor_consensus")
            self.assertIn(s["params"].get("consensus_q"), (0.5, 0.65, 0.75))
            fsets.add(frozenset(f["name"] for f in s["params"]["factors"]))
        self.assertEqual(len(fsets), len(steered))

    def test_steer_multitf_schedule_templates_exits_and_normalize(self):
        st = {"cycle": 201, "generation": 15, "locked_tested_regions": {}, "locked_region_nb_visits": {}}
        fake_eval = self._fake_factors()
        fake_reg = {e["factor"]: {} for e in fake_eval}
        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(config, "D_STATE", Path(td)), \
             mock.patch.object(strategy, "_eval_active_entries", return_value=fake_eval), \
             mock.patch("signal_sandbox.load_registry", return_value=fake_reg), \
             mock.patch("signal_sandbox.quarantined_names", return_value=set()), \
             mock.patch("ceo_controls.is_paused", return_value=False), \
             mock.patch("ceo_controls.get_factor_priority", return_value=[]), \
             mock.patch("template_breaker.is_banned", return_value=False), \
             mock.patch.object(factor_combo, "factor_exists", return_value=True):
            steered = strategy._steer_consensus_15m(
                st,
                max_specs=30,
                tfs=strategy._STEER_MULTITF_SCHEDULE,
                templates=strategy._STEER_TEMPLATE_SCHEDULE,
            )
            self.assertEqual(len(steered), 30)

            tf_counts = {}
            tpl_counts = {}
            gates_seen = set()
            dirs_seen = set()
            atr_count = 0
            swing_atr_seen = False
            swing_fixed_seen = False

            for spec in steered:
                tf_counts[spec["tf"]] = tf_counts.get(spec["tf"], 0) + 1
                tpl_counts[spec["template"]] = tpl_counts.get(spec["template"], 0) + 1
                p = spec["params"]
                gates_seen.add(p.get("state_gate"))
                for f in p["factors"]:
                    dirs_seen.add(f["direction"])

                if "sl_atr" in p:
                    atr_count += 1
                    self.assertNotIn("sl", p)
                    self.assertNotIn("tp", p)
                    self.assertNotIn("trail", p)
                    if spec["tf"] in ("1h", "4h"):
                        self.assertEqual(p["sl_atr"], 2.0)
                        self.assertEqual(p["tp_atr"], 6.0)
                        self.assertEqual(p["trail_atr"], 2.5)
                        swing_atr_seen = True
                elif spec["tf"] in ("1h", "4h"):
                    self.assertGreaterEqual(p["sl"], 0.025)
                    self.assertGreaterEqual(p["tp"], 0.075)
                    self.assertGreaterEqual(p["tp"] / p["sl"], 2.5 - 1e-9)
                    swing_fixed_seen = True

                norm = strategy._normalize(spec)
                self.assertIsNotNone(norm, f"_normalize dropped generated spec: {spec}")
                self.assertEqual(norm["tf"], spec["tf"])
                self.assertEqual(norm["template"], spec["template"])

        self.assertEqual(tf_counts, {"1h": 15, "4h": 9, "15m": 6})
        self.assertEqual(set(tpl_counts), {"factor_consensus", "factor_rank", "factor_combo"})
        self.assertIn(-1, dirs_seen)
        self.assertIn(1, dirs_seen)
        self.assertEqual(gates_seen, {"vol_expand", "trend_up", "trend_down", "vol_squeeze", None})
        self.assertGreaterEqual(atr_count, 15)
        self.assertTrue(swing_atr_seen)
        self.assertTrue(swing_fixed_seen)

    def test_apply_spec_cap_preserves_multitf_diversity_and_single_tf_identity(self):
        single_tf = [
            {
                "template": "factor_combo",
                "symbol": "BTCUSDT",
                "tf": "15m",
                "params": {"factors": [{"name": f"f{i}", "weight": 1.0, "direction": 1}], "score_threshold": 0.5},
            }
            for i in range(25)
        ]
        with mock.patch.object(config, "UNIVERSE_MODE", "FIXED"):
            kept_single = strategy._apply_spec_cap(single_tf, cycle=1, syms=["BTCUSDT"])
        self.assertEqual(json.dumps(kept_single, sort_keys=True), json.dumps(single_tf[:20], sort_keys=True))

        front_heavy = [
            {
                "template": "factor_combo",
                "symbol": "BTCUSDT",
                "tf": "15m",
                "params": {"factors": [{"name": f"m15_{i}", "weight": 1.0, "direction": 1}], "score_threshold": 0.5},
            }
            for i in range(22)
        ] + [
            {
                "template": "factor_consensus",
                "symbol": "BTCUSDT",
                "tf": "1h",
                "params": {"factors": [{"name": f"h1_{i}", "weight": 1.0, "direction": 1}], "score_threshold": 0.5},
            }
            for i in range(8)
        ] + [
            {
                "template": "factor_rank",
                "symbol": "BTCUSDT",
                "tf": "4h",
                "params": {"factors": [{"name": f"h4_{i}", "weight": 1.0, "direction": 1}], "score_threshold": 0.5},
            }
            for i in range(6)
        ]
        with mock.patch.object(config, "UNIVERSE_MODE", "FIXED"):
            kept_multi = strategy._apply_spec_cap(front_heavy, cycle=2, syms=["BTCUSDT"])
        self.assertEqual(len(kept_multi), 20)
        tfs = {s["tf"] for s in kept_multi}
        self.assertEqual(tfs, {"15m", "1h", "4h"})
        self.assertGreaterEqual(sum(1 for s in kept_multi if s["tf"] == "1h"), 5)
        self.assertGreaterEqual(sum(1 for s in kept_multi if s["tf"] == "4h"), 5)

    def test_strategy_run_e2e_writes_multitf_and_multitemplate(self):
        fake_eval = self._fake_factors()
        fake_reg = {e["factor"]: {} for e in fake_eval}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            strat_dir = root / "strategies"
            evo_dir = root / "evolution"
            state_dir = root / "state"
            know_dir = root / "knowledge"
            for d in (strat_dir, evo_dir, state_dir, know_dir):
                d.mkdir(parents=True, exist_ok=True)
            state = {"cycle": 310, "generation": 18, "locked_tested_regions": {}, "locked_region_nb_visits": {}}
            with ExitStack() as stack:
                for p in (
                    mock.patch.object(config, "D_STRATEGIES", strat_dir),
                    mock.patch.object(config, "D_EVOLUTION", evo_dir),
                    mock.patch.object(config, "D_STATE", state_dir),
                    mock.patch.object(config, "D_KNOWLEDGE_ENTRIES", know_dir),
                    mock.patch.object(strategy, "D_STRATEGIES", strat_dir),
                    mock.patch.object(strategy, "D_EVOLUTION", evo_dir),
                    mock.patch.object(strategy, "D_KNOWLEDGE_ENTRIES", know_dir),
                    mock.patch.object(config, "UNIVERSE_MODE", "FIXED"),
                    mock.patch.object(config, "UNIVERSE_FIXED", ["BTCUSDT"]),
                    mock.patch("config.WORKER_PIPELINE_ENABLED", False),
                    mock.patch("llm.chat", return_value="[]"),
                    mock.patch.object(strategy, "_eval_active_entries", return_value=fake_eval),
                    mock.patch("signal_sandbox.load_registry", return_value=fake_reg),
                    mock.patch("signal_sandbox.quarantined_names", return_value=set()),
                    mock.patch("ceo_controls.is_paused", return_value=False),
                    mock.patch("ceo_controls.get_factor_priority", return_value=[]),
                    mock.patch("ceo_controls.paused_digest", return_value=""),
                    mock.patch("ceo_controls.notes_digest", return_value=""),
                    mock.patch("template_breaker.is_banned", return_value=False),
                    mock.patch.object(factor_combo, "factor_exists", return_value=True),
                    mock.patch.object(strategy, "_filter_structurally_degenerate", side_effect=lambda sp, **kw: sp),
                ):
                    stack.enter_context(p)
                res = strategy.run(state, "d142 e2e check")

            out_file = strat_dir / "c310.json"
            self.assertTrue(out_file.exists())
            specs = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(res["next"], "backtest")
            self.assertEqual(len(specs), 20)
            tfs = {s["tf"] for s in specs}
            tpls = {s["template"] for s in specs}
            self.assertIn("1h", tfs)
            self.assertIn("4h", tfs)
            self.assertGreaterEqual(len(tpls), 2)
            self.assertTrue(any(f.get("direction") == -1 for s in specs for f in s["params"]["factors"]))


if __name__ == "__main__":
    unittest.main()
