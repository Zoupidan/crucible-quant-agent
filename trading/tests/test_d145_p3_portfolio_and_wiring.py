#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-145 Wave 2 unit tests: P3 Portfolio Engine, Trial Discipline & Evolve/CEO Wiring."""
from __future__ import annotations

import datetime as dt
import inspect
import json
import math
import os
import socket
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

TESTS_DIR = Path(__file__).resolve().parent
TRADING_DIR = TESTS_DIR.parent
AGENT_DIR = TRADING_DIR / "agent"
NODES_DIR = AGENT_DIR / "nodes"
for _p in (str(AGENT_DIR), str(NODES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ.setdefault("DSH_TEST_MODE", "1")

import ceo_controls  # noqa: E402
import ceo_review  # noqa: E402
import config  # noqa: E402
import deliver  # noqa: E402
import factor_combo  # noqa: E402
import factors  # noqa: E402
import hypothesis_registry as hr  # noqa: E402
import llm  # noqa: E402
import nodes.evolve as evolve  # noqa: E402
import nodes.strategy as strategy  # noqa: E402
import params  # noqa: E402
import population  # noqa: E402
import portfolio_engine as pe  # noqa: E402
import state as state_mod  # noqa: E402
import stats  # noqa: E402
import tg_ceo_bridge as bridge  # noqa: E402
import worker_pipeline as wp  # noqa: E402


def _block_real_sockets(*args, **kwargs):
    raise AssertionError("Real network socket access is forbidden in unit tests")


class _SocketGuardMixin:
    def _enable_socket_guard(self):
        p1 = mock.patch.object(socket, "create_connection", side_effect=_block_real_sockets)
        p2 = mock.patch.object(socket.socket, "connect", side_effect=_block_real_sockets)
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)


def _val_entry(name: str, oos_sharpe: float, sharpe: float = 1.2, mdd: float = -0.15) -> dict:
    spec = {
        "template": "factor_consensus",
        "symbol": "BTCUSDT",
        "tf": "1h",
        "params": {
            "factors": [
                {"name": name, "weight": 0.6, "direction": 1, "params": {}},
                {"name": "funding_momentum", "weight": 0.4, "direction": 1, "params": {}},
            ],
            "method": "weighted_score",
            "score_threshold": 0.65,
            "consensus_q": 0.5,
            "state_gate": "vol_expand",
            "sl_atr": 2.0,
            "tp_atr": 6.0,
            "trail_atr": 2.5,
        },
    }
    return {
        "key": f"val_{name}",
        "status": "validated",
        "spec": spec,
        "metrics": {
            "oos_sharpe": oos_sharpe,
            "sharpe": sharpe,
            "max_drawdown": mdd,
        },
    }


class TestPortfolioEngine(unittest.TestCase, _SocketGuardMixin):
    def setUp(self):
        self._enable_socket_guard()
        self.tmp = tempfile.TemporaryDirectory(prefix="d145_p3_pe_")
        self.addCleanup(self.tmp.cleanup)
        self.evo = Path(self.tmp.name) / "evolution"
        self.evo.mkdir(parents=True, exist_ok=True)
        self._p_evo = mock.patch.object(config, "D_EVOLUTION", self.evo)
        self._p_evo.start()
        self.addCleanup(self._p_evo.stop)

    def test_pearson_corr_and_matrix(self):
        self.assertEqual(pe.pearson_corr([1.0, 2.0], [1.0, 2.0]), 0.0)
        self.assertEqual(pe.pearson_corr([1.0, 1.0, 1.0, 1.0], [1.0, 2.0, 3.0, 4.0]), 0.0)
        # Tail alignment: extra leading noise on xs ignored
        xs = [999.0, -500.0, 1.0, 2.0, 3.0, 4.0]
        ys = [2.0, 4.0, 6.0, 8.0]
        self.assertAlmostEqual(pe.pearson_corr(xs, ys), 1.0, places=6)
        self.assertAlmostEqual(pe.pearson_corr([1.0, 2.0, 3.0, 4.0], [4.0, 3.0, 2.0, 1.0]), -1.0, places=6)

        mat = pe.compute_correlation_matrix({
            "a": [0.01, -0.02, 0.03, -0.01, 0.02],
            "b": [0.02, -0.04, 0.06, -0.02, 0.04],
            "c": [-0.01, 0.02, -0.03, 0.01, -0.02],
        })
        self.assertEqual(mat["a"]["a"], 1.0)
        self.assertAlmostEqual(mat["a"]["b"], 1.0, places=6)
        self.assertAlmostEqual(mat["a"]["c"], -1.0, places=6)
        self.assertEqual(mat["a"]["c"], mat["c"]["a"])

    def test_select_orthogonal_strategies_and_inverse_vol_weights(self):
        c1 = _val_entry("s1", oos_sharpe=1.8)
        c2 = _val_entry("s2", oos_sharpe=1.6)  # highly correlated with s1 -> rejected
        c3 = _val_entry("s3", oos_sharpe=1.2)  # orthogonal to s1 -> admitted

        # Build two orthogonal return series via sin/cos over full period
        n = 40
        r1 = [0.01 * math.sin(2 * math.pi * i / n) + 0.002 for i in range(n)]
        r2 = [0.012 * math.sin(2 * math.pi * i / n) + 0.0025 for i in range(n)]
        r3 = [0.015 * math.cos(2 * math.pi * i / n) + 0.0025 for i in range(n)]
        returns = {"val_s1": r1, "val_s2": r2, "val_s3": r3}

        selected, corr_mat, corr_src = pe.select_orthogonal_strategies(
            [c3, c2, c1], returns_by_key=returns, max_corr=0.50, max_strategies=8
        )
        self.assertEqual(corr_src, "returns")
        self.assertEqual([s["key"] for s in selected], ["val_s1", "val_s3"])
        self.assertLess(abs(corr_mat["val_s1"]["val_s3"]), 0.50)

        # Fallback when no returns provided
        sel_fb, mat_fb, src_fb = pe.select_orthogonal_strategies([c3, c2, c1], returns_by_key=None)
        self.assertEqual(src_fb, "unavailable_single_pass")
        self.assertEqual(mat_fb, {})
        self.assertEqual([s["key"] for s in sel_fb], ["val_s1", "val_s2", "val_s3"])

        # Inverse-vol weights sum to exactly 1.0
        weights = pe.inverse_vol_weights({"a": 0.02, "b": 0.03, "c": 0.06})
        self.assertEqual(sum(weights.values()), 1.0)
        self.assertGreater(weights["a"], weights["b"])
        self.assertGreater(weights["b"], weights["c"])

    def test_evaluate_validated_portfolio_honest_insufficient_and_full_synthesis(self):
        # 0 validated -> insufficient_validated, no fake Sharpe
        r0 = pe.evaluate_validated_portfolio([{"key": "cand1", "status": "candidate"}], state={"cycle": 10})
        self.assertEqual(r0["status"], "insufficient_validated")
        self.assertEqual(r0["validated_count"], 0)
        self.assertNotIn("portfolio_sharpe", r0)
        self.assertIn("insufficient_validated", pe.portfolio_digest())

        # 1 validated -> still insufficient_validated, no fake Sharpe
        r1 = pe.evaluate_validated_portfolio([_val_entry("only1", 1.5)], state={"cycle": 11})
        self.assertEqual(r1["status"], "insufficient_validated")
        self.assertEqual(r1["validated_count"], 1)
        self.assertNotIn("portfolio_sharpe", r1)

        # 2 orthogonal validated -> full synthesis with diversification_ratio > 1.0
        n = 48
        s_a = [0.012 * math.sin(2 * math.pi * i / n) + 0.003 for i in range(n)]
        s_b = [0.018 * math.cos(2 * math.pi * i / n) + 0.003 for i in range(n)]
        v1 = _val_entry("orth_a", oos_sharpe=1.5, mdd=-0.12)
        v2 = _val_entry("orth_b", oos_sharpe=1.3, mdd=-0.20)
        rep = pe.evaluate_validated_portfolio(
            [v1, v2],
            state={"cycle": 12},
            returns_by_key={"val_orth_a": s_a, "val_orth_b": s_b},
        )
        self.assertEqual(rep["status"], "ok")
        self.assertEqual(rep["validated_count"], 2)
        self.assertEqual(rep["corr_source"], "returns")
        self.assertEqual(rep["vol_source"], "returns")
        self.assertEqual(sum(rep["weights"].values()), 1.0)
        self.assertGreater(rep["diversification_ratio"], 1.0)
        self.assertIsInstance(rep["portfolio_sharpe"], float)
        self.assertLessEqual(rep["portfolio_max_drawdown"], 0.0)
        self.assertTrue((self.evo / "portfolio_report.json").exists())

        dig = pe.portfolio_digest()
        self.assertIn("portfolio: ok", dig)
        self.assertIn("div_ratio=", dig)

        # Fallback without return series uses max_drawdown_fallback
        rep_fb = pe.evaluate_validated_portfolio([v1, v2], state={"cycle": 13})
        self.assertEqual(rep_fb["status"], "ok")
        self.assertEqual(rep_fb["corr_source"], "unavailable_single_pass")
        self.assertEqual(rep_fb["vol_source"], "max_drawdown_fallback")
        self.assertEqual(sum(rep_fb["weights"].values()), 1.0)


class TestStrategyP3Wiring(unittest.TestCase, _SocketGuardMixin):
    def setUp(self):
        self._enable_socket_guard()
        self.tmp = tempfile.TemporaryDirectory(prefix="d145_p3_strat_")
        self.addCleanup(self.tmp.cleanup)
        self.evo = Path(self.tmp.name) / "evolution"
        self.state_dir = Path(self.tmp.name) / "state"
        self.evo.mkdir(parents=True, exist_ok=True)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self._patches = [
            mock.patch.object(config, "D_EVOLUTION", self.evo),
            mock.patch.object(config, "D_STATE", self.state_dir),
            mock.patch.object(strategy, "D_EVOLUTION", self.evo),
        ]
        for p in self._patches:
            p.start()
            self.addCleanup(p.stop)

    def test_structural_builtin_factors_all_7_and_selection_surface_preserved(self):
        expected_7 = (
            "funding_crowding",
            "funding_momentum",
            "session_open_drift",
            "btc_lead_lag",
            "pair_spread_zscore",
            "oi_price_divergence",
            "basis_mean_reversion",
        )
        self.assertEqual(len(strategy._STRUCTURAL_BUILTIN_FACTORS), 7)
        self.assertEqual(strategy._STRUCTURAL_BUILTIN_FACTORS, expected_7)

        # When active_factors is non-empty, selection surface strictly bounds pool (D-143 invariant)
        (self.evo / "factor_eval.json").write_text(
            json.dumps({"active_factors": [{"factor": "alpha101_006_v1@15m"}]}),
            encoding="utf-8",
        )
        with mock.patch("ceo_controls.get_factor_priority", return_value=[]):
            bounded_pool = strategy._candidate_factor_pool()
        self.assertLessEqual(len(bounded_pool), 12)
        self.assertNotIn("pair_spread_zscore", bounded_pool)

        # When selection surface is empty, all 7 structural factors are exposed
        (self.evo / "factor_eval.json").write_text(json.dumps({"active_factors": []}), encoding="utf-8")
        with mock.patch("signal_sandbox.load_registry", return_value={}), \
             mock.patch("signal_sandbox.quarantined_names", return_value=set()), \
             mock.patch("ceo_controls.is_paused", return_value=False), \
             mock.patch("ceo_controls.get_factor_priority", return_value=[]):
            fb_pool = strategy._candidate_factor_pool()
        for sf in expected_7:
            self.assertIn(sf, fb_pool)

    def test_apply_hypothesis_budget_drops_falsified_and_fail_safe(self):
        hr.save_registry([
            {
                "id": "hyp_bad1",
                "topic": "Dead Momentum",
                "hypothesis": "Dead momentum fails",
                "mechanism": "dead momentum unwind mechanism",
                "factors": ["bad_factor_a_v1", "bad_factor_b_v1"],
                "status": "falsified",
            }
        ])

        def _spec(facs, rationale="clean rationale"):
            return {
                "template": "factor_combo",
                "symbol": "BTCUSDT",
                "tf": "1h",
                "params": {"factors": [{"name": f, "weight": 0.5, "direction": 1} for f in facs]},
                "rationale": rationale,
            }

        s_all_bad = _spec(["bad_factor_a_v1", "bad_factor_b_v1"])
        s_mech_bad = _spec(["good_factor_v1", "other_v1"], rationale="uses dead momentum unwind mechanism")
        s_mixed = _spec(["bad_factor_a_v1", "good_factor_v1"])
        s_good = _spec(["good_factor_v1", "good_factor_2_v1"])

        filtered = strategy._apply_hypothesis_budget([s_all_bad, s_mech_bad, s_mixed, s_good], cycle=50)
        self.assertEqual(len(filtered), 2)
        self.assertIn(s_mixed, filtered)
        self.assertIn(s_good, filtered)

        # Fail-safe guard: if dropping would empty entire batch, keep original list
        all_bad_batch = [s_all_bad, s_mech_bad]
        kept_safe = strategy._apply_hypothesis_budget(all_bad_batch, cycle=51)
        self.assertEqual(kept_safe, all_bad_batch)

        # Exception safety
        with mock.patch.object(hr, "falsified_factors_and_mechanisms", side_effect=RuntimeError("boom")):
            kept_err = strategy._apply_hypothesis_budget([s_good], cycle=52)
        self.assertEqual(kept_err, [s_good])

    def test_steer_multitf_attaches_event_gate_and_normalize_preserves_it(self):
        st = {"cycle": 300, "generation": 14, "locked_tested_regions": {}, "locked_region_nb_visits": {}}
        fake_eval = [{"factor": f"SynF_{i:02d}_v1", "ic": 0.05 - i * 0.001} for i in range(16)]
        fake_reg = {e["factor"]: {} for e in fake_eval}
        with mock.patch.object(strategy, "_eval_active_entries", return_value=fake_eval), \
             mock.patch("signal_sandbox.load_registry", return_value=fake_reg), \
             mock.patch("signal_sandbox.quarantined_names", return_value=set()), \
             mock.patch("ceo_controls.is_paused", return_value=False), \
             mock.patch("ceo_controls.get_factor_priority", return_value=[]), \
             mock.patch("template_breaker.is_banned", return_value=False), \
             mock.patch.object(factor_combo, "factor_exists", return_value=True):
            default_steered = strategy._steer_consensus_15m(st, max_specs=6)
            self.assertTrue(all("event_gate" not in s["params"] for s in default_steered))

            prod_steered = strategy._steer_consensus_15m(
                st,
                max_specs=16,
                tfs=strategy._STEER_MULTITF_SCHEDULE,
                templates=strategy._STEER_TEMPLATE_SCHEDULE,
            )
        self.assertEqual(len(prod_steered), 16)
        gated = [s for s in prod_steered if "event_gate" in s["params"]]
        ungated = [s for s in prod_steered if "event_gate" not in s["params"]]
        self.assertEqual(len(gated), 4)
        self.assertEqual(len(ungated), 12)
        self.assertEqual(
            {s["params"]["event_gate"] for s in gated},
            {"session_open", "funding_extreme", "pair_divergence", "vol_breakout"},
        )
        # _normalize preserves event_gate and spec_key separates gated vs ungated
        with mock.patch("ceo_controls.is_paused", return_value=False), \
             mock.patch("template_breaker.is_banned", return_value=False), \
             mock.patch.object(factor_combo, "factor_exists", return_value=True):
            for s in gated:
                norm = strategy._normalize(s)
                self.assertIsNotNone(norm)
                self.assertEqual(norm["params"].get("event_gate"), s["params"]["event_gate"])
            probe_base = dict(ungated[0])
            probe_base["params"] = dict(probe_base["params"])
            probe_gated = dict(probe_base)
            probe_gated["params"] = {**probe_base["params"], "event_gate": "session_open"}
            self.assertNotEqual(strategy.spec_key(probe_base), strategy.spec_key(probe_gated))


class TestWorkerPipelineP3Wiring(unittest.TestCase, _SocketGuardMixin):
    def setUp(self):
        self._enable_socket_guard()
        self.tmp = tempfile.TemporaryDirectory(prefix="d145_p3_wp_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.evo = self.root / "evolution"
        self.know = self.root / "knowledge"
        self.evo.mkdir(parents=True, exist_ok=True)
        self.know.mkdir(parents=True, exist_ok=True)
        self._patches = [
            mock.patch.object(config, "D_EVOLUTION", self.evo),
            mock.patch.object(config, "D_KNOWLEDGE", self.know),
        ]
        for p in self._patches:
            p.start()
            self.addCleanup(p.stop)
        wp.PIPELINE_TELEMETRY.clear()
        self.addCleanup(wp.PIPELINE_TELEMETRY.clear)

    def test_catalog_all_7_prefix_and_falsified_avoidance_and_event_gate(self):
        expected_7 = (
            "funding_crowding",
            "funding_momentum",
            "session_open_drift",
            "btc_lead_lag",
            "pair_spread_zscore",
            "oi_price_divergence",
            "basis_mean_reversion",
        )
        self.assertEqual(wp._STRUCTURAL_NON_OHLCV_CATALOG, expected_7)
        self.assertEqual(
            list(inspect.signature(wp._call_worker).parameters.keys()),
            ["prompt", "model", "timeout", "step_name"],
        )
        for forbidden in ("多因子组合架构师", "精算", "红队"):
            self.assertNotIn(forbidden, wp.SHARED_QUANT_PREFIX)

        hr.save_registry([
            {
                "id": "hyp_f1",
                "topic": "Falsified Basis Loop",
                "hypothesis": "Falsified hypothesis",
                "mechanism": "stale basis chase",
                "factors": ["falsified_x_v1"],
                "status": "falsified",
            }
        ])

        seen = []

        def fake_call(prompt, model, timeout, step_name):
            seen.append((step_name, prompt))
            if step_name == "AlphaMiner":
                return {"factors": [
                    {"name": "pair_spread_zscore", "family": "cross_asset", "idea": "spread"},
                    {"name": "oi_price_divergence", "family": "orderflow", "idea": "oi div"},
                ]}
            return {"combos": [
                {
                    "template": "factor_consensus",
                    "symbol": "BTCUSDT",
                    "tf": "1h",
                    "state_gate": "vol_expand",
                    "event_gate": "pair_divergence",
                    "score_threshold": 0.65,
                    "factors": [
                        {"name": "pair_spread_zscore", "weight": 0.6, "direction": 1},
                        {"name": "oi_price_divergence", "weight": 0.4, "direction": 1},
                    ],
                }
            ]}

        st = {"cycle": 500, "locked_tested_regions": {}, "locked_region_nb_visits": {}}
        with mock.patch.object(wp, "_call_worker", side_effect=fake_call), \
             mock.patch.object(factor_combo, "resolve_factor_name", side_effect=lambda x: x):
            mined = wp._step_mine_features(st, "DISTILL_SPLIT")
            combos = wp._step_architect_combos(mined, st, "DISTILL_SPLIT")

        miner_prompt = seen[0][1]
        arch_prompt = seen[1][1]
        self.assertEqual(
            miner_prompt[:miner_prompt.index("DISTILL_SPLIT")],
            arch_prompt[:arch_prompt.index("DISTILL_SPLIT")],
        )
        for sf in expected_7:
            self.assertIn(sf, miner_prompt)
        self.assertIn("falsified_x_v1", miner_prompt)
        self.assertIn("stale basis chase", miner_prompt)
        for eg in ("funding_extreme", "session_open", "pair_divergence", "vol_breakout"):
            self.assertIn(eg, arch_prompt)

        hardened = wp._mechanic_harden(combos[0])
        self.assertIsNotNone(hardened)
        self.assertEqual(hardened["params"].get("event_gate"), "pair_divergence")

        # Invalid/absent event_gate is omitted cleanly
        hardened_bogus = wp._mechanic_harden({**combos[0], "event_gate": "invalid_gate"})
        self.assertNotIn("event_gate", hardened_bogus["params"])


class TestEvolveAndCeoWiring(unittest.TestCase, _SocketGuardMixin):
    def setUp(self):
        self._enable_socket_guard()
        self.tmp = tempfile.TemporaryDirectory(prefix="d145_p3_evolve_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.evo = self.root / "evolution"
        self.strat = self.root / "strategies"
        self.bt = self.root / "backtests"
        self.know = self.root / "knowledge"
        self.know_entries = self.know / "entries"
        self.state_dir = self.root / "state"
        for d in (self.evo, self.strat, self.bt, self.know, self.know_entries, self.state_dir):
            d.mkdir(parents=True, exist_ok=True)
        self.state_file = self.state_dir / "state.json"
        self.state_file.write_text(
            json.dumps({"cycle": 103, "generation": 10, "validated_count": 0, "population": []}),
            encoding="utf-8",
        )
        self._patches = [
            mock.patch.object(config, "D_EVOLUTION", self.evo),
            mock.patch.object(config, "D_STRATEGIES", self.strat),
            mock.patch.object(config, "D_BACKTESTS", self.bt),
            mock.patch.object(config, "D_KNOWLEDGE", self.know),
            mock.patch.object(config, "D_KNOWLEDGE_ENTRIES", self.know_entries),
            mock.patch.object(config, "D_STATE", self.state_dir),
            mock.patch.object(evolve, "D_EVOLUTION", self.evo),
            mock.patch.object(evolve, "D_STRATEGIES", self.strat),
            mock.patch.object(evolve, "D_BACKTESTS", self.bt),
            mock.patch.object(evolve, "D_KNOWLEDGE_ENTRIES", self.know_entries),
            mock.patch.object(state_mod, "D_STATE", self.state_dir),
            mock.patch.object(state_mod, "STATE_FILE", self.state_file),
            mock.patch.object(population, "POP_FILE", self.evo / "population.json"),
            mock.patch.object(deliver, "D_DELIVER", self.root / "deliver"),
        ]
        for p in self._patches:
            p.start()
            self.addCleanup(p.stop)

    def _run_evolve_once(self, cycle: int = 103, pop_init=None):
        st = {
            "cycle": cycle,
            "generation": 10,
            "knowledge_count": 60,
            "last_audit_date": dt.date.today().isoformat(),
            "last_notify_date": dt.date.today().isoformat(),
            "validated_count": len([x for x in (pop_init or []) if x.get("status") == "validated"]),
            "population_size": len(pop_init or []),
            "tested_count": 5,
            "errors": {},
        }
        with ExitStack() as stack:
            for p in (
                mock.patch.object(population, "load", return_value=list(pop_init or [])),
                mock.patch.object(population, "recompute_fitness", side_effect=lambda pop, **kw: pop),
                mock.patch.object(population, "save"),
                mock.patch.object(evolve, "_refresh_exit_evidence", return_value=0),
                mock.patch.object(evolve, "_refresh_comparison_metrics", return_value=0),
                mock.patch.object(evolve, "_refresh_is_metrics", return_value=0),
                mock.patch.object(evolve, "_drift_retire", return_value=[]),
                mock.patch.object(evolve, "_inplace_versioning", return_value=[]),
                mock.patch.object(evolve, "_prune_population", side_effect=lambda pop, s: pop),
                mock.patch.object(factors, "load", return_value={}),
                mock.patch.object(factors, "bootstrap_evidence"),
                mock.patch.object(factors, "reconcile"),
                mock.patch.object(factors, "save"),
                mock.patch.object(deliver, "backfill", return_value=([], [])),
                mock.patch("notify.send"),
                mock.patch("notify.heartbeat"),
                mock.patch("notify.broadcast_incubation"),
            ):
                stack.enter_context(p)
            return evolve.run(st, "unit test")

    def test_evolve_wires_registry_portfolio_and_refresh_routing(self):
        # 1) Stale research -> next_node == "learn", and sync_cycle + portfolio_report written
        res_stale = self._run_evolve_once(cycle=103, pop_init=[_val_entry("p1", 1.4), _val_entry("p2", 1.2)])
        self.assertEqual(res_stale["next"], "learn")
        rep_path = self.evo / "portfolio_report.json"
        self.assertTrue(rep_path.exists())
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        self.assertEqual(rep["status"], "ok")
        self.assertEqual(rep["validated_count"], 2)

        # 2) Fresh research -> next_node == "strategy"
        (self.know / "research_briefs.json").write_text(
            json.dumps([
                {
                    "topic": "Fresh Funding Signal",
                    "hypothesis": "Fresh external brief",
                    "at": dt.datetime.now(dt.timezone.utc).isoformat(),
                }
            ]),
            encoding="utf-8",
        )
        with mock.patch.object(hr, "sync_cycle", wraps=hr.sync_cycle) as m_sync, \
             mock.patch.object(pe, "evaluate_validated_portfolio", wraps=pe.evaluate_validated_portfolio) as m_port:
            res_fresh = self._run_evolve_once(cycle=103, pop_init=[])
        self.assertEqual(res_fresh["next"], "strategy")
        m_sync.assert_called_once()
        m_port.assert_called_once()

        # 3) Exceptions in registry/portfolio/refresh never block evolve.run()
        with mock.patch.object(hr, "needs_research_refresh", side_effect=RuntimeError("refresh err")), \
             mock.patch.object(hr, "sync_cycle", side_effect=RuntimeError("sync err")), \
             mock.patch.object(pe, "evaluate_validated_portfolio", side_effect=RuntimeError("port err")):
            res_safe = self._run_evolve_once(cycle=103, pop_init=[])
        self.assertEqual(res_safe["next"], "strategy")

    def test_tg_ceo_bridge_and_ceo_review_surface_hypothesis_and_portfolio(self):
        hr.save_registry([
            {
                "id": "hyp_live_1",
                "topic": "Basis Mean Reversion",
                "hypothesis": "Cross exchange basis mean reverts",
                "source": "research",
                "status": "validated",
                "best_oos_e": 0.35,
            }
        ])
        pe.evaluate_validated_portfolio([_val_entry("v1", 1.5), _val_entry("v2", 1.3)], state={"cycle": 104})

        with mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}):
            live_ctx = bridge.collect_live_context()
        self.assertEqual(live_ctx["errors"], {})
        self.assertEqual(live_ctx["hypothesis_summary"]["total"], 1)
        self.assertEqual(live_ctx["hypothesis_summary"]["by_status"]["validated"], 1)
        self.assertIn("portfolio: ok", live_ctx["portfolio_digest"])

        prompt = bridge._build_ceo_prompt("汇报假设和组合状态", live_ctx, "", [])
        self.assertIn("Basis Mean Reversion", prompt)
        self.assertIn("portfolio: ok", prompt)

        # ceo_review._collect_materials & prompt
        st = {"cycle": 104, "last_ceo_review_date": ""}
        with mock.patch("daily_report.get_past_24h_stats", return_value={}):
            mats = ceo_review._collect_materials(st)
        self.assertEqual(mats["hypothesis_summary"]["total"], 1)
        self.assertIn("portfolio: ok", mats["portfolio_digest"])

        captured = []

        def fake_chat_json(msgs, **kw):
            captured.append(msgs[0]["content"])
            return {"assessment": "正常", "bugs": [], "procurement": {"need": False, "want": 0, "families": [], "reason": "ok"}, "no_fix_reason": "无"}

        with mock.patch("daily_report.get_past_24h_stats", return_value={}), \
             mock.patch.object(llm, "chat_json", side_effect=fake_chat_json), \
             mock.patch.object(ceo_review, "REVIEW_FILE", str(self.evo / "ceo_review_latest.json")), \
             mock.patch.object(ceo_review, "HOTFIX_FILE", str(self.evo / "audit_hotfixes.json")), \
             mock.patch.object(ceo_review, "ORDERS_FILE", str(self.evo / "ceo_orders.json")), \
             mock.patch("learn.apply_ceo_procurement", lambda *a, **k: None):
            ceo_review.run_ceo_system_review(st, force=True, dry_run=True)

        self.assertEqual(len(captured), 1)
        self.assertIn("Basis Mean Reversion", captured[0])
        self.assertIn("portfolio: ok", captured[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
