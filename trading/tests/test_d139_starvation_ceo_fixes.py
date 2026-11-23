#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-139 offline unit tests for 35->9 starvation, zero-spec guard, D-060 escalation,
intraday CEO review, summarize_node 300-char short-circuit, and multi-asset prompts.
"""
import datetime
import json
import os
import socket
import sys
import tempfile
import time
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "agent"
for p in (str(AGENT), str(AGENT / "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import ceo_review  # noqa: E402
import config  # noqa: E402
import factor_combo  # noqa: E402
import main as agent_main  # noqa: E402
import nodes.learn as learn  # noqa: E402
import nodes.strategy as strategy  # noqa: E402
import state as st  # noqa: E402
import worker_pipeline as wp  # noqa: E402


def _block_real_sockets(*args, **kwargs):
    raise AssertionError("Real network socket access is forbidden in unit tests")


class TestD139StarvationAndCeoFixes(unittest.TestCase):
    def setUp(self):
        self._sock_p1 = mock.patch.object(socket, "create_connection", side_effect=_block_real_sockets)
        self._sock_p2 = mock.patch.object(socket.socket, "connect", side_effect=_block_real_sockets)
        self._sock_p1.start()
        self._sock_p2.start()
        self.addCleanup(self._sock_p1.stop)
        self.addCleanup(self._sock_p2.stop)
        strategy._BURNED_CACHE.update({
            "cycle": None, "sig": None, "disk_mtime_ns": None,
            "from_state": False, "factors": {}, "keys": set(),
        })
        strategy._EPOCH_CACHE.clear()
        strategy._STRATEGY_EPOCH_CACHE.clear()

    def test_1_candidate_pool_scored_replenishes_to_24_and_excludes_bad(self):
        fake_eval = [
            {"factor": "LiquidityAbsorptionReversion_v1", "ic": 0.06},
            {"factor": "FlowConfirmMomentum_v1", "ic": 0.05},
            {"factor": "burned_eval_v1", "ic": 0.09},
            {"factor": "paused_eval_v1", "ic": 0.08},
            {"factor": "quarantined_eval_v1", "ic": 0.07},
        ]
        fake_reg = {f"reg_factor_{i:02d}_v1": {} for i in range(40)}
        fake_reg["burned_reg_v1"] = {}
        fake_reg["paused_reg_v1"] = {}
        fake_reg["quarantined_reg_v1"] = {}

        burned = {"burned_eval_v1": "k1", "burned_reg_v1": "k2"}
        quarantined = {"quarantined_eval_v1", "quarantined_reg_v1"}
        paused = {"paused_eval_v1", "paused_reg_v1"}

        with mock.patch.object(strategy, "_eval_active_entries", return_value=fake_eval), \
             mock.patch.object(strategy, "_burned_regions", return_value=(burned, set(burned.values()))), \
             mock.patch("ceo_controls.get_factor_priority", return_value=[]), \
             mock.patch("ceo_controls.is_paused", side_effect=lambda name: str(name).split("@")[0] in paused), \
             mock.patch("signal_sandbox.quarantined_names", return_value=quarantined), \
             mock.patch("signal_sandbox.load_registry", return_value=fake_reg):
            ordered_c1, scores_c1 = strategy._candidate_pool_scored(cycle=100)
            ordered_c2, _ = strategy._candidate_pool_scored(cycle=109)

        self.assertGreaterEqual(len(ordered_c1), 24)
        self.assertEqual(len(ordered_c1), 24)
        self.assertEqual(ordered_c1, ordered_c2, "Replenishment must stay epoch-stable across cycle // 10")
        for bad in ("burned_eval_v1", "burned_reg_v1", "paused_eval_v1",
                    "paused_reg_v1", "quarantined_eval_v1", "quarantined_reg_v1"):
            self.assertNotIn(bad, ordered_c1)
        self.assertIn("LiquidityAbsorptionReversion_v1", ordered_c1)
        self.assertGreater(scores_c1["LiquidityAbsorptionReversion_v1"], 0.0)

    def test_2_strat_zero_guard_synthesizes_valid_fallback_specs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            strat_dir = root / "strategies"
            evo_dir = root / "evolution"
            state_dir = root / "state"
            know_dir = root / "knowledge"
            for d in (strat_dir, evo_dir, state_dir, know_dir):
                d.mkdir(parents=True, exist_ok=True)

            fake_reg = {
                "cvd_absorption_reversal_v1": {},
                "squeeze_breakout_trigger_v1": {},
                "alpha101_012_v1": {},
                "atr_pinbar_reject_v1": {},
                "burned_guard_v1": {},
                "quarantined_guard_v1": {},
            }
            state = {"cycle": 205, "generation": 10, "locked_tested_regions": {}, "locked_region_nb_visits": {}}
            with ExitStack() as stack:
                for p in (
                    mock.patch.object(config, "D_STRATEGIES", strat_dir),
                    mock.patch.object(config, "D_EVOLUTION", evo_dir),
                    mock.patch.object(config, "D_STATE", state_dir),
                    mock.patch.object(strategy, "D_STRATEGIES", strat_dir),
                    mock.patch.object(strategy, "D_EVOLUTION", evo_dir),
                    mock.patch.object(strategy, "D_KNOWLEDGE_ENTRIES", know_dir),
                    mock.patch("config.WORKER_PIPELINE_ENABLED", False),
                    mock.patch("llm.chat", return_value="[]"),
                    mock.patch.object(strategy, "_synthesize_factor_combos", return_value=[]),
                    mock.patch.object(strategy, "_steer_consensus_15m", return_value=[]),
                    mock.patch.object(strategy, "_plugin_rotation_specs", return_value=[]),
                    mock.patch.object(strategy, "_mutate_speciated_population", return_value=[]),
                    mock.patch.object(strategy, "_fallback_specs", return_value=[]),
                    mock.patch.object(strategy, "_resolve_symbols", return_value=["BTCUSDT", "ETHUSDT"]),
                    mock.patch.object(strategy, "_burned_regions", return_value=({"burned_guard_v1": "k"}, {"k"})),
                    mock.patch("signal_sandbox.quarantined_names", return_value={"quarantined_guard_v1"}),
                    mock.patch("signal_sandbox.load_registry", return_value=fake_reg),
                    mock.patch("ceo_controls.is_paused", return_value=False),
                    mock.patch("template_breaker.is_banned", return_value=False),
                    mock.patch.object(factor_combo, "factor_exists", side_effect=lambda fn: fn in fake_reg),
                ):
                    stack.enter_context(p)
                cm = stack.enter_context(self.assertLogs("strategy", level="WARNING"))
                res = strategy.run(state, "ctx")

            out_file = strat_dir / "c205.json"
            self.assertTrue(out_file.exists())
            specs = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertGreater(len(specs), 0)
            self.assertLessEqual(len(specs), 6)  # <= 3 base specs * 2 syms
            self.assertEqual({s["symbol"] for s in specs}, {"BTCUSDT", "ETHUSDT"})
            for s in specs:
                self.assertEqual(s["template"], "factor_combo")
                fnames = [f["name"] for f in s["params"]["factors"]]
                self.assertGreaterEqual(len(fnames), 2)
                self.assertNotIn("burned_guard_v1", fnames)
                self.assertNotIn("quarantined_guard_v1", fnames)
            self.assertTrue(any("[STRAT-ZERO-GUARD]" in msg for msg in cm.output))
            self.assertEqual(res["next"], "backtest")

    def test_3_handle_cycle_error_escalates_and_escapes_d060_crash_loop(self):
        with tempfile.TemporaryDirectory() as td:
            evo_dir = Path(td)
            st_obj = {"cycle": 400, "node": "backtest", "errors": {"backtest": 4}}
            alerts = []
            saved = []
            with mock.patch.object(agent_main, "D_EVOLUTION", evo_dir), \
                 mock.patch.object(agent_main, "_write_error_hotfix", return_value="pending"), \
                 mock.patch.object(agent_main, "_d060_quota_exhausted", return_value=True), \
                 mock.patch.object(agent_main.notify, "alert_error", side_effect=alerts.append), \
                 mock.patch.object(agent_main.st, "save", side_effect=lambda s: saved.append(dict(s))), \
                 mock.patch("main.time.sleep"):
                with self.assertRaises(SystemExit):
                    agent_main.handle_cycle_error(st_obj, RuntimeError("boom"))

            self.assertEqual(st_obj["errors"]["backtest"], 5)
            self.assertEqual(len(alerts), 1)
            self.assertIn("连续5次失败", alerts[0])
            self.assertIn("D-060耗尽=True", alerts[0])
            self.assertEqual(st_obj["node"], "strategy")
            self.assertEqual(saved[-1]["node"], "strategy")

            # n=6 should be throttled (no duplicate board alert), and quota=False routes to self_improve
            st_obj2 = {"cycle": 401, "node": "backtest", "errors": {"backtest": 5}}
            alerts2 = []
            with mock.patch.object(agent_main, "D_EVOLUTION", evo_dir), \
                 mock.patch.object(agent_main, "_write_error_hotfix", return_value="pending"), \
                 mock.patch.object(agent_main, "_d060_quota_exhausted", return_value=False), \
                 mock.patch.object(agent_main.notify, "alert_error", side_effect=alerts2.append), \
                 mock.patch.object(agent_main.st, "save"), \
                 mock.patch("main.time.sleep"):
                with self.assertRaises(SystemExit):
                    agent_main.handle_cycle_error(st_obj2, RuntimeError("boom"))
            self.assertEqual(len(alerts2), 0)
            self.assertEqual(st_obj2["node"], "self_improve")

    def test_4_ceo_review_intraday_emergency_respects_cooldown_and_max_2_per_day(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            hotfix_f = str(tmp / "audit_hotfixes.json")
            review_f = str(tmp / "ceo_review_latest.json")
            orders_f = str(tmp / "ceo_orders.json")
            today_str = datetime.date.today().isoformat()

            Path(orders_f).write_text(json.dumps([
                {"id": "o1", "task": "隔离模板 A", "status": "pending"},
                {"id": "o2", "task": "隔离模板 B", "status": "pending"},
                {"id": "o3", "task": "调整因子权重", "status": "pending"},
            ]), encoding="utf-8")
            Path(hotfix_f).write_text("[]", encoding="utf-8")

            with mock.patch.object(ceo_review, "HOTFIX_FILE", hotfix_f), \
                 mock.patch.object(ceo_review, "REVIEW_FILE", review_f), \
                 mock.patch.object(ceo_review, "ORDERS_FILE", orders_f):
                # Morning review not yet done -> emergency False
                self.assertFalse(ceo_review.should_run_emergency_review({"last_ceo_review_date": "1999-01-01"}))

                # Morning review done 2h ago -> cooldown blocks (< 6h)
                Path(review_f).write_text(json.dumps({
                    "reviewed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "reviewed_date": today_str,
                    "reviewed_at_ts": time.time() - 2 * 3600,
                    "daily_count": 1,
                }), encoding="utf-8")
                state = {"cycle": 500, "last_ceo_review_date": today_str}
                self.assertFalse(ceo_review.should_run_emergency_review(state))

                # Morning review done 7h ago + >=3 pending orders -> triggers emergency
                Path(review_f).write_text(json.dumps({
                    "reviewed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "reviewed_date": today_str,
                    "reviewed_at_ts": time.time() - 7 * 3600,
                    "daily_count": 1,
                }), encoding="utf-8")
                self.assertTrue(ceo_review.should_run_emergency_review(state))

                # Run emergency review -> daily_count becomes 2
                with mock.patch.object(ceo_review, "_collect_materials", return_value={}), \
                     mock.patch.object(ceo_review.llm, "chat_json", return_value={"assessment": "ok", "bugs": [], "procurement": {"need": False, "want": 0}}), \
                     mock.patch("learn.apply_ceo_procurement", lambda *a, **k: None):
                    summary = ceo_review.run_ceo_system_review(state)
                self.assertIn("CEO系统评估完成", summary)
                rec = json.loads(Path(review_f).read_text(encoding="utf-8"))
                self.assertEqual(rec["daily_count"], 2)
                self.assertEqual(rec["review_kind"], "emergency")

                # Even if 7h pass again, max 2/day blocks a 3rd review
                rec["reviewed_at_ts"] = time.time() - 7 * 3600
                Path(review_f).write_text(json.dumps(rec), encoding="utf-8")
                Path(hotfix_f).write_text(json.dumps([
                    {"id": "e1", "status": "pending", "source": "main_error", "task": "fix"}
                ]), encoding="utf-8")
                self.assertFalse(ceo_review.should_run_emergency_review(state))

    def test_5_summarize_node_short_circuits_up_to_300_chars(self):
        fake_llm = mock.MagicMock()
        digest_280 = "backtest: " + ("x" * 270)
        self.assertEqual(len(digest_280), 280)
        with tempfile.TemporaryDirectory() as td:
            orig_d_state = st.D_STATE
            st.D_STATE = Path(td)
            try:
                out = st.summarize_node("backtest", digest_280, fake_llm)
                self.assertEqual(out, digest_280)
                fake_llm.chat.assert_not_called()
                self.assertFalse((Path(td) / "llm_cas_cache.json").exists())

                # Non-structured node ("analyze") still calls LLM even at 200 chars
                fake_llm.chat.return_value = "压缩摘要"
                out_an = st.summarize_node("analyze", "y" * 200, fake_llm)
                self.assertEqual(out_an, "压缩摘要")
                fake_llm.chat.assert_called_once()
            finally:
                st.D_STATE = orig_d_state

    def test_6_multi_asset_crypto_tradfi_prompts_and_byte_stable_prefix(self):
        self.assertNotIn("仅限 BTCUSDT", wp.SHARED_QUANT_PREFIX)
        self.assertIn("Crypto", wp.SHARED_QUANT_PREFIX)
        self.assertIn("TradFi", wp.SHARED_QUANT_PREFIX)
        self.assertIn("30 日", wp.SHARED_QUANT_PREFIX)

        captured = []

        def fake_call_worker(prompt, model, timeout, step_name):
            captured.append((step_name, prompt))
            if step_name == "AlphaMiner":
                return {"factors": [
                    {"name": "squeeze_breakout_trigger_v1", "family": "volatility", "idea": "sq", "suitable_state": "vol_expand"},
                    {"name": "delta_thrust_breakout_v1", "family": "orderflow", "idea": "dl", "suitable_state": "vol_expand"},
                ]}
            return {"combos": []}

        state = {"cycle": 210, "locked_tested_regions": {}, "locked_region_nb_visits": {}}
        with mock.patch.object(wp, "_call_worker", side_effect=fake_call_worker):
            mined = wp._step_mine_features(state, "规则MARK")
            wp._step_architect_combos(mined, state, "规则MARK")

        p_miner = captured[0][1]
        p_arch = captured[1][1]
        self.assertNotIn("仅限 BTCUSDT", p_miner)
        self.assertIn("TradFi", p_miner)
        self.assertIn("TradFi", p_arch)
        self.assertEqual(p_miner[:p_miner.index("规则MARK")], p_arch[:p_arch.index("规则MARK")])

        # learn.py multi-asset prompt phrasing
        self.assertFalse(any("单标的加密" in t for t in learn.FACTOR_TOPICS))
        self.assertTrue(any("TradFi" in t for t in learn.FACTOR_TOPICS))


if __name__ == "__main__":
    unittest.main()
