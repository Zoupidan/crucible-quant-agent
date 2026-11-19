#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Targeted behavioral tests for production fixes R1, R2, and R3."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for _p in (AGENT, os.path.join(AGENT, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config  # noqa: E402
import factor_combo  # noqa: E402
import nodes.strategy as strategy  # noqa: E402
import objective_floor  # noqa: E402
import population  # noqa: E402
import relax_ladder  # noqa: E402
import stats  # noqa: E402
import universe  # noqa: E402


class TestR1BurnedRegionsAndSteering(unittest.TestCase):
    def setUp(self):
        strategy._BURNED_CACHE.update({
            "cycle": None, "sig": None, "disk_mtime_ns": None,
            "from_state": False, "factors": {}, "keys": set(),
        })

    def test_burned_regions_parses_all_multifactor_templates(self):
        st = {
            "cycle": 20001,
            "locked_region_nb_visits": {},
            "locked_tested_regions": {
                "factor_combo[f_combo_a,f_combo_b|vol_expand]@BTCUSDT@5m": [1, 2, 3],
                "factor_rank[f_rank_a,f_rank_b|vol_expand]@DOGEUSDT@15m": [1, 2, 3],
                "factor_consensus[f_cons_a,f_cons_b,f_cons_c|trend_down]@ETHUSDT@15m": [1, 2, 3],
                "factor_rank:f_colon_a+f_colon_b|gate=all": [1, 2, 3],
                "factor_future[f_fut_a,f_fut_b|none]@SOLUSDT@1h": [1, 2, 3],
                "rsi_reversion@BTCUSDT@15m": [1, 2, 3],
                "combo[vol_expand|filter]": [1, 2, 3],
                "factor_combo[not_burned_a,not_burned_b|none]@BTCUSDT@5m": [1, 2],
            },
        }
        factors, keys = strategy._burned_regions(st)
        for expected in (
            "f_combo_a", "f_combo_b",
            "f_rank_a", "f_rank_b",
            "f_cons_a", "f_cons_b", "f_cons_c",
            "f_colon_a", "f_colon_b",
            "f_fut_a", "f_fut_b",
            "rsi_reversion",
        ):
            self.assertIn(expected, factors)
        self.assertNotIn("not_burned_a", factors)
        self.assertNotIn("combo[vol_expand|filter]", factors)
        self.assertEqual(len(keys), 7)

    def test_burned_cache_refreshes_across_cycles(self):
        st1 = {"cycle": 100, "locked_region_nb_visits": {}, "locked_tested_regions": {
            "factor_rank[f_a,f_b|none]@BTCUSDT@5m": [1, 2, 3],
        }}
        st2 = {"cycle": 101, "locked_region_nb_visits": {}, "locked_tested_regions": {
            "factor_consensus[f_c,f_d|none]@BTCUSDT@15m": [1, 2, 3],
        }}
        f1, _ = strategy._burned_regions(st1)
        f2, _ = strategy._burned_regions(st2)
        self.assertIn("f_a", f1)
        self.assertNotIn("f_a", f2)
        self.assertIn("f_c", f2)

    def test_candidate_pool_scored_excludes_burned_and_steers_15m_consensus(self):
        fake_eval = [
            {"factor": "LiquidityAbsorptionReversion_v1", "ic": 0.05},
            {"factor": "FlowConfirmMomentum_v1", "ic": 0.04},
            {"factor": "alpha101_012_v1", "ic": 0.03},
            {"factor": "VWAPZRev_v1", "ic": 0.09},
        ]
        st = {
            "cycle": 17366, "generation": 17366,
            "locked_region_nb_visits": {},
            "locked_tested_regions": {
                "factor_consensus[VWAPZRev_v1,alpha101_033_v1|vol_expand]@BTCUSDT@15m": [1, 2, 3],
            },
        }
        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(config, "D_STATE", Path(td)), \
             mock.patch.object(strategy, "_eval_active_entries", return_value=fake_eval), \
             mock.patch("ceo_controls.is_paused", return_value=False), \
             mock.patch("ceo_controls.get_factor_priority", return_value=[]), \
             mock.patch("signal_sandbox.quarantined_names", return_value=set()), \
             mock.patch.object(factor_combo, "factor_exists", return_value=True), \
             mock.patch("template_breaker.is_banned", return_value=False):
            strategy._burned_regions(st)
            ordered, _ = strategy._candidate_pool_scored()
            self.assertNotIn("VWAPZRev_v1", ordered)
            self.assertIn("LiquidityAbsorptionReversion_v1", ordered)
            steered = strategy._steer_consensus_15m(st, max_specs=6)
            self.assertGreaterEqual(len(steered), 1)
            fsets = set()
            for s in steered:
                self.assertEqual(s["template"], "factor_consensus")
                self.assertEqual(s["tf"], "15m")
                names = [f["name"] for f in s["params"]["factors"]]
                self.assertNotIn("VWAPZRev_v1", names)
                self.assertIn(s["params"].get("consensus_q"), (0.5, 0.65, 0.75))
                fsets.add(frozenset(names))
            self.assertEqual(len(fsets), len(steered))

    def test_normalize_preserves_consensus_q_for_factor_consensus(self):
        with mock.patch.object(strategy, "_burned_regions", return_value=({}, set())), \
             mock.patch.object(factor_combo, "factor_exists", return_value=True), \
             mock.patch("ceo_controls.is_paused", return_value=False), \
             mock.patch("template_breaker.is_banned", return_value=False):
            s = strategy._normalize({
                "template": "factor_consensus",
                "symbol": "BTCUSDT",
                "tf": "15m",
                "params": {
                    "factors": [
                        {"name": "Squeeze_RangeMeanRev_v1", "weight": 0.5},
                        {"name": "FlowConfirmMomentum_v1", "weight": 0.5},
                    ],
                    "consensus_q": 0.8,
                },
            })
            self.assertIsNotNone(s)
            self.assertEqual(s["params"].get("consensus_q"), 0.8)
            s_hi = strategy._normalize({
                "template": "factor_consensus",
                "symbol": "BTCUSDT",
                "tf": "15m",
                "params": {
                    "factors": [
                        {"name": "Squeeze_RangeMeanRev_v1", "weight": 0.5},
                        {"name": "FlowConfirmMomentum_v1", "weight": 0.5},
                    ],
                    "consensus_q": 1.5,
                },
            })
            self.assertEqual(s_hi["params"].get("consensus_q"), 1.0)

    def test_burned_cache_from_state_does_not_poison_disk_read(self):
        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(config, "D_STATE", Path(td)):
            disk_state = {
                "cycle": 500,
                "locked_region_nb_visits": {},
                "locked_tested_regions": {
                    "factor_combo[disk_only_a,disk_only_b|none]@BTCUSDT@5m": [1, 2, 3],
                },
            }
            (Path(td) / "state.json").write_text(json.dumps(disk_state), encoding="utf-8")
            custom_st = {
                "cycle": 999,
                "locked_region_nb_visits": {},
                "locked_tested_regions": {
                    "factor_rank[state_only_x,state_only_y|none]@BTCUSDT@15m": [1, 2, 3],
                },
            }
            f_st, _ = strategy._burned_regions(custom_st)
            self.assertIn("state_only_x", f_st)
            self.assertNotIn("disk_only_a", f_st)
            f_disk, _ = strategy._burned_regions()
            self.assertIn("disk_only_a", f_disk)
            self.assertNotIn("state_only_x", f_disk)

    def test_mutate_speciated_population_deduplicates_by_factor_set(self):
        fake_pop = [
            {
                "key": f"mono_{i}", "status": "candidate", "fitness": 0.8 - i * 0.01,
                "spec": {
                    "template": "factor_consensus", "symbol": "BTCUSDT", "tf": "15m",
                    "params": {
                        "factors": [{"name": "FactorA", "weight": 0.5}, {"name": "FactorB", "weight": 0.5}],
                        "score_threshold": 0.65 + i * 0.05, "consensus_q": 0.5,
                        "sl": 0.018, "tp": 0.084, "trail": 0.080,
                    },
                },
            }
            for i in range(4)
        ] + [
            {
                "key": "diverse_1", "status": "candidate", "fitness": 0.4,
                "spec": {
                    "template": "factor_consensus", "symbol": "BTCUSDT", "tf": "15m",
                    "params": {
                        "factors": [{"name": "FactorC", "weight": 0.5}, {"name": "FactorD", "weight": 0.5}],
                        "score_threshold": 0.65, "consensus_q": 0.65,
                        "sl": 0.018, "tp": 0.096, "trail": 0.080,
                    },
                },
            }
        ]
        with mock.patch.object(strategy.population, "load", return_value=fake_pop), \
             mock.patch.object(strategy, "_burned_regions", return_value=({}, set())), \
             mock.patch.object(factor_combo, "factor_exists", return_value=True), \
             mock.patch("ceo_controls.is_paused", return_value=False), \
             mock.patch("template_breaker.is_banned", return_value=False):
            muts = strategy._mutate_speciated_population({"cycle": 17396}, max_parents=4)
            self.assertEqual(len(muts), 2)
            fsets = {frozenset(f["name"] for f in s["params"]["factors"]) for s in muts}
            self.assertEqual(fsets, {frozenset({"FactorA", "FactorB"}), frozenset({"FactorC", "FactorD"})})


class TestR2ZombieEviction(unittest.TestCase):
    def test_evicts_severe_and_extreme_age_zombies_preserves_healthy(self):
        z_severe = {
            "key": "k_sev", "status": "candidate", "cycle": 17300,
            "fitness": 0.90, "composite_fitness": 0.85,
            "spec": {"template": "factor_combo", "symbol": "ETHUSDT", "tf": "5m", "params": {}},
            "metrics": {"oos_sharpe": -1.98, "oos_total_return": -0.26, "oos_profit_factor": 0.66},
        }
        z_ancient = {
            "key": "k_old", "status": "candidate", "cycle": 1779,
            "fitness": 0.84, "composite_fitness": 0.84,
            "spec": {"template": "factor_combo", "symbol": "ETHUSDT", "tf": "5m", "params": {}},
            "metrics": {"oos_sharpe": -0.235, "oos_total_return": -0.0695, "oos_profit_factor": 0.91},
        }
        healthy = {
            "key": "k_ok", "status": "candidate", "cycle": 17364,
            "fitness": 0.01, "composite_fitness": 0.50,
            "spec": {"template": "factor_consensus", "symbol": "UNIUSDT", "tf": "15m", "params": {}},
            "metrics": {"oos_sharpe": 1.397, "oos_total_return": 0.806, "oos_profit_factor": 1.22},
        }
        validated_zombie = {
            "key": "k_val", "status": "validated", "cycle": 100,
            "fitness": 0.95, "composite_fitness": 0.95,
            "spec": {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m", "params": {}},
            "metrics": {"oos_sharpe": -2.0, "oos_total_return": -0.30, "oos_profit_factor": 0.50},
        }
        out = population.select_candidates(
            [z_severe, z_ancient, healthy, validated_zombie],
            keep=10, current_cycle=17365,
        )
        keys = [e["key"] for e in out]
        self.assertNotIn("k_sev", keys)
        self.assertNotIn("k_old", keys)
        self.assertIn("k_ok", keys)
        self.assertIn("k_val", keys)

    def test_safety_floor_prevents_empty_collapse(self):
        only_zombie = [{
            "key": "k_sev", "status": "candidate", "cycle": 100,
            "spec": {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m", "params": {}},
            "metrics": {"oos_sharpe": -2.0, "oos_total_return": -0.30},
        }]
        out = population.evict_oos_zombies(only_zombie, current_cycle=17365)
        self.assertEqual(len(out), 1)


class TestR3FloorsGapAndLadder(unittest.TestCase):
    def test_weekly_floor_baseline_is_52(self):
        self.assertEqual(objective_floor.FLOORS["F2"]["value"], 52.0)
        self.assertEqual(config.VALIDATE_RULE["min_trades_per_year"], 52)
        res = objective_floor.check({"payoff_ratio": 1.6, "turnover_yr": 65.0, "hold_days": 5.5})
        self.assertTrue(res["all_pass"], res)
        res_52 = objective_floor.check({"payoff_ratio": 1.6, "turnover_yr": 52.0, "years": 1.0, "trades": 52})
        self.assertTrue(res_52["all_pass"], res_52)
        res_explicit_fail = objective_floor.check({"payoff_ratio": 1.6, "turnover_yr": 52.0, "hold_days": 7.01})
        self.assertFalse(res_explicit_fail["all_pass"], res_explicit_fail)
        self.assertEqual(res_explicit_fail["F3"]["status"], objective_floor.FAIL)

    def test_evolve_review_prompt_uses_52_no_120_veto(self):
        import inspect
        import nodes.evolve_review as evolve_review
        src = inspect.getsource(evolve_review._supervisor_review)
        self.assertNotIn("< 120 笔/年", src)
        self.assertNotIn(">= 120 笔", src)
        self.assertIn("52", src)

    def test_stats_per_cycle_clamping_detects_cross_cycle_deficit(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            bt = p / "backtests"
            ev = p / "evolution"
            bt.mkdir()
            ev.mkdir()
            # Cycle 100: 1 pass -> expected 1; Cycle 101: 1 pass -> expected 1 (total expected = 2)
            for cyc in (100, 101):
                cdir = bt / f"c{cyc}-ctrl"
                cdir.mkdir()
                (cdir / "controlled.json").write_text(json.dumps([{"verdict": "pass"}]), encoding="utf-8")
            # Audit has 2 rows for cycle 100 and 0 rows for cycle 101 -> clamped actual = min(2,1) + min(0,1) = 1 -> gap = 1
            (ev / "audit.json").write_text(json.dumps([
                {"action": "reject", "cycle": 100, "key": "a", "why": "x"},
                {"action": "reject", "cycle": 100, "key": "b", "why": "y"},
            ]), encoding="utf-8")
            with mock.patch.object(config, "D_BACKTESTS", bt), \
                 mock.patch.object(config, "D_EVOLUTION", ev):
                snap = stats.collect({"cycle": 150, "validated_count": 0, "structure_reject": {}})
                self.assertEqual(snap["final_gate"]["control_to_gate_gap"], 1)

    def test_control_to_gate_gap_same_window_and_units(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            bt = p / "backtests"
            ev = p / "evolution"
            bt.mkdir()
            ev.mkdir()
            c1 = bt / "c100-ctrl"
            c1.mkdir()
            # 3 pass candidates in cycle 100 -> validate_slots=2 -> expected 2
            (c1 / "controlled.json").write_text(json.dumps([
                {"verdict": "pass"}, {"verdict": "pass"}, {"verdict": "pass"},
            ]), encoding="utf-8")
            (ev / "audit.json").write_text(json.dumps([
                {"action": "reject", "cycle": 100, "key": "a", "why": "x"},
                {"action": "reject", "cycle": 100, "key": "b", "why": "y"},
            ]), encoding="utf-8")
            with mock.patch.object(config, "D_BACKTESTS", bt), \
                 mock.patch.object(config, "D_EVOLUTION", ev):
                snap = stats.collect({"cycle": 150, "validated_count": 0, "structure_reject": {}})
                self.assertEqual(snap["final_gate"]["control_to_gate_gap"], 0)
                # Remove 1 audit row -> real funnel drop of 1 must be detected
                (ev / "audit.json").write_text(json.dumps([
                    {"action": "reject", "cycle": 100, "key": "a", "why": "x"},
                ]), encoding="utf-8")
                snap2 = stats.collect({"cycle": 150, "validated_count": 0, "structure_reject": {}})
                self.assertEqual(snap2["final_gate"]["control_to_gate_gap"], 1)

    def test_desired_n_target_breaks_lv1_catch22(self):
        fake_st = {"level": 1, "degraded": {"1": {"reason": "schedule_supply_10_lt_target_20"}}}
        with mock.patch.object(relax_ladder, "load_state", return_value=fake_st):
            self.assertEqual(universe.n_target(), 10)
            self.assertEqual(universe.desired_n_target(), 20)


if __name__ == "__main__":
    unittest.main()
