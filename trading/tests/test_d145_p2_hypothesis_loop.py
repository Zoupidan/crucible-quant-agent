"""D-145 P2 unit tests: Hypothesis Registry & Self-Improve / Learn closed loop."""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TESTS_DIR = Path(__file__).resolve().parent
TRADING_DIR = TESTS_DIR.parent
AGENT_DIR = TRADING_DIR / "agent"
NODES_DIR = AGENT_DIR / "nodes"
for _p in (str(AGENT_DIR), str(NODES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ceo_controls  # noqa: E402
import config  # noqa: E402
import hypothesis_registry as hr  # noqa: E402
import nodes.learn as learn  # noqa: E402
import nodes.self_improve as si  # noqa: E402


class _RegistrySandboxMixin:
    def _setup_dirs(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="d145_p2_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.evo = self.root / "evolution"
        self.know = self.root / "knowledge"
        self.agent = self.root / "agent"
        self.sigdir = self.agent / "signals_custom"
        for d in (self.evo, self.know, self.sigdir):
            d.mkdir(parents=True, exist_ok=True)
        for p in (
            mock.patch.object(config, "D_EVOLUTION", self.evo),
            mock.patch.object(config, "D_KNOWLEDGE", self.know),
            mock.patch.object(learn, "D_EVOLUTION", self.evo),
            mock.patch.object(learn, "D_KNOWLEDGE", self.know),
            mock.patch.object(learn, "RESEARCH_BRIEFS_FILE", self.know / "research_briefs.json"),
            mock.patch.object(learn, "WORKER_HYPOTHESES_FILE", self.evo / "worker_hypotheses.json"),
        ):
            p.start()
            self.addCleanup(p.stop)


class TestHypothesisRegistryLifecycle(unittest.TestCase, _RegistrySandboxMixin):
    def setUp(self):
        self._setup_dirs()

    def test_ingest_dedup_priority_and_needs_refresh(self):
        self.assertTrue(hr.needs_research_refresh(max_age_s=43200))

        fresh_ts = dt.datetime.now(dt.timezone.utc).isoformat()
        stale_ts = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=20)).isoformat()
        (self.know / "research_briefs.json").write_text(
            json.dumps([
                {
                    "topic": "Funding Crowding Reversal",
                    "hypothesis": "Extreme perp funding unwinds on 1h",
                    "data_needed": ["funding", "closes"],
                    "target_tfs": ["15m", "1h"],
                    "exit_hint": "ATR 2.5R trail",
                    "paper_refs": ["2511.01234v1"],
                    "source": "chat_search",
                    "at": stale_ts,
                }
            ]),
            encoding="utf-8",
        )
        self.assertTrue(hr.needs_research_refresh(max_age_s=43200))

        (self.know / "research_briefs.json").write_text(
            json.dumps([
                {
                    "topic": "Funding Crowding Reversal",
                    "hypothesis": "Extreme perp funding unwinds on 1h",
                    "data_needed": ["funding", "closes"],
                    "target_tfs": ["15m", "1h"],
                    "exit_hint": "ATR 2.5R trail",
                    "paper_refs": ["2511.01234v1"],
                    "source": "chat_search",
                    "at": fresh_ts,
                }
            ]),
            encoding="utf-8",
        )
        self.assertFalse(hr.needs_research_refresh(max_age_s=43200))

        (self.evo / "worker_hypotheses.json").write_text(
            json.dumps([
                {
                    "name": "BTC Lead-Lag Alt Catchup",
                    "mechanism": "BTC 1h impulse spills to alt perps",
                    "data_source": "btc_ret",
                    "target_tf": "1h",
                    "cycle": 120,
                }
            ]),
            encoding="utf-8",
        )
        (self.evo / "audit.json").write_text(
            json.dumps([
                {"action": "reject", "cycle": 115, "why": "盈亏比塌陷(Payoff=1.1<1.5)"},
                {"action": "reject", "cycle": 116, "why": "盈亏比塌陷(Payoff=1.2<1.5)"},
                {"action": "reject", "cycle": 117, "why": "盈亏比塌陷(Payoff=1.0<1.5)"},
                {"action": "reject", "cycle": 118, "why": "OOS数学期望不足(E=+0.05R)"},
                {"action": "reject", "cycle": 119, "why": "OOS数学期望不足(E=-0.02R)"},
                {"action": "reject", "cycle": 120, "why": "OOS数学期望不足(E=+0.01R)"},
                {"action": "reject", "cycle": 120, "why": "偶发故障(仅1次)"},
            ]),
            encoding="utf-8",
        )

        res = hr.ingest_from_sources(cycle=121)
        self.assertEqual(res["added"], 4)
        self.assertEqual(res["total"], 4)

        # Second ingest must deduplicate completely
        res2 = hr.ingest_from_sources(cycle=122)
        self.assertEqual(res2["added"], 0)
        self.assertEqual(res2["total"], 4)

        top = hr.next_proposed(limit=4)
        self.assertEqual(len(top), 4)
        # External research/worker with paper_refs or data_needed rank ahead of audit_bottleneck
        self.assertIn(top[0]["source"], ("chat_search", "worker"))
        self.assertEqual(top[0]["topic"], "Funding Crowding Reversal")
        self.assertEqual(top[0]["paper_refs"], ["2511.01234v1"])
        self.assertEqual(top[-1]["source"], "audit_bottleneck")

    def test_state_transitions_3_strike_falsification_and_validation(self):
        hr.save_registry([
            {
                "id": "hyp_aaa111",
                "topic": "Funding Carry Fade",
                "hypothesis": "Fade high positive funding",
                "source": "research",
                "mechanism": "crowded long squeeze",
                "factors": ["funding_carry_fade_v1"],
                "data_needed": ["funding"],
                "target_tfs": ["1h"],
                "status": "proposed",
                "created_cycle": 10,
            },
            {
                "id": "hyp_bbb222",
                "topic": "BTC Spillover Momentum",
                "hypothesis": "BTC momentum leads alts",
                "source": "worker",
                "mechanism": "lead-lag momentum",
                "factors": [],
                "data_needed": ["btc_ret"],
                "target_tfs": ["15m"],
                "status": "proposed",
                "created_cycle": 11,
            },
        ])

        m1 = hr.mark_implementing("hyp_aaa111", cycle=12)
        self.assertEqual(m1["status"], "implementing")
        m2 = hr.mark_testing("hyp_aaa111", signal_file="funding_carry_fade_v1.py", cycle=13)
        self.assertEqual(m2["status"], "testing")
        self.assertEqual(m2["signal_file"], "funding_carry_fade_v1.py")

        # Two failures -> still testing
        hr.record_trial_outcome("hyp_aaa111", passed=False, oos_e=-0.10, reason="low payoff", cycle=14)
        r2 = hr.record_trial_outcome(["funding_carry_fade_v1@1h"], passed=False, oos_e=0.05, reason="oos weak", cycle=15)
        self.assertEqual(r2[0]["failures"], 2)
        self.assertEqual(r2[0]["status"], "testing")
        self.assertAlmostEqual(r2[0]["best_oos_e"], 0.05)

        # Third strike -> falsified
        r3 = hr.record_trial_outcome(["funding_carry_fade_v1"], passed=False, oos_e=-0.03, reason="3rd OOS fail", cycle=16)
        self.assertEqual(r3[0]["failures"], 3)
        self.assertEqual(r3[0]["status"], "falsified")
        self.assertEqual(r3[0]["falsified_reason"], "3rd OOS fail")

        falsified = hr.falsified_factors_and_mechanisms()
        self.assertIn("funding_carry_fade_v1", falsified["factors"])
        self.assertIn("crowded long squeeze", falsified["mechanisms"])
        self.assertIn("Funding Carry Fade", falsified["topics"])

        # Validate second hypothesis via mark_testing + sync_cycle
        hr.mark_testing("hyp_bbb222", signal_file="btc_spillover_v1.py", cycle=16)
        pop = [
            {
                "key": "factor_consensus|ETHUSDT|15m|btc_spillover_v1",
                "spec": {"params": {"factors": [{"name": "btc_spillover_v1"}]}},
                "metrics": {"oos_net_expected_payoff": 0.42},
            },
            {
                "key": "factor_consensus|SOLUSDT|15m|funding_carry_fade_v1",
                "spec": {"params": {"factors": [{"name": "funding_carry_fade_v1"}]}},
                "metrics": {"oos_net_expected_payoff": -0.05},
            },
        ]
        sync_res = hr.sync_cycle(
            {"cycle": 17},
            pop,
            newly_validated=[pop[0]],
            rejected=["factor_consensus|SOLUSDT|15m|funding_carry_fade_v1(OOS数学期望不足)"],
        )
        self.assertGreaterEqual(sync_res["validated_recorded"], 1)
        self.assertGreaterEqual(sync_res["rejected_recorded"], 1)

        summary = hr.registry_summary()
        # D-154c：proposed=testing=0 时 sync_cycle 会兜底生成 starvation_seed 定向假设
        seeds = [e for e in hr.load_registry() if e.get("source") == "starvation_seed"]
        self.assertEqual(summary["total"] - len(seeds), 2)
        self.assertEqual(summary["falsified_count"], 1)
        self.assertEqual(summary["by_status"].get("validated"), 1)
        self.assertEqual(summary["recent_validated"][0]["id"], "hyp_bbb222")
        self.assertAlmostEqual(summary["recent_validated"][0]["best_oos_e"], 0.42)
        # Ensure JSON-serializable
        json.dumps(summary, ensure_ascii=False)

    def test_cap_200_prioritizes_active_over_falsified(self):
        items = [
            {
                "id": f"hyp_f_{i}",
                "topic": f"Falsified {i}",
                "hypothesis": f"f {i}",
                "status": "falsified",
                "created_cycle": i,
                "updated_cycle": i,
            }
            for i in range(180)
        ] + [
            {
                "id": f"hyp_v_{i}",
                "topic": f"Validated {i}",
                "hypothesis": f"v {i}",
                "status": "validated",
                "created_cycle": 1,
                "updated_cycle": 1,
            }
            for i in range(50)
        ]
        saved = hr.save_registry(items)
        self.assertEqual(len(saved), 200)
        val_ids = {x["id"] for x in saved if x["status"] == "validated"}
        self.assertEqual(len(val_ids), 50)


class TestSelfImproveAndLearnIntegration(unittest.TestCase, _RegistrySandboxMixin):
    def setUp(self):
        self._setup_dirs()

    def test_prune_stale_implement_queue_and_hypotheses_block(self):
        qpath = self.evo / "implement_queue.json"
        qpath.write_text(
            json.dumps([
                {"name": "old_stale_v1", "status": "pending", "source_cycle": 100},
                {"name": "fresh_card_v1", "status": "pending", "source_cycle": 800},
                {"name": "done_card_v1", "status": "implemented", "source_cycle": 50},
            ]),
            encoding="utf-8",
        )
        with mock.patch.object(si, "D_EVOLUTION", self.evo), \
             mock.patch.object(si, "IMPLEMENT_QUEUE", qpath):
            pruned = si.prune_stale_implement_queue(current_cycle=1000, max_age_cycles=500)
            self.assertEqual(pruned, 1)
            # Calling again when none stale is a no-op
            self.assertEqual(si.prune_stale_implement_queue(current_cycle=1000, max_age_cycles=500), 0)

        saved_q = json.loads(qpath.read_text(encoding="utf-8"))
        by_name = {x["name"]: x for x in saved_q}
        self.assertEqual(by_name["old_stale_v1"]["status"], "archived_stale")
        self.assertEqual(by_name["old_stale_v1"]["archived_cycle"], 1000)
        self.assertEqual(by_name["fresh_card_v1"]["status"], "pending")
        self.assertEqual(by_name["done_card_v1"]["status"], "implemented")

        self.assertEqual(si.hypotheses_block([]), "")
        hblk = si.hypotheses_block([
            {
                "id": "hyp_1234567890",
                "topic": "Session Open Drift",
                "hypothesis": "TradFi open drift on 1h",
                "data_needed": ["utc_hour", "btc_ret"],
                "target_tfs": ["1h"],
                "exit_hint": "2.5R TP",
                "paper_refs": ["2511.01234v1"],
            }
        ])
        self.assertIn("def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):", hblk)
        self.assertIn('aux.get("funding")', hblk)
        self.assertIn('aux.get("utc_hour")', hblk)
        self.assertIn('aux.get("btc_ret")', hblk)
        self.assertIn("hyp_1234567890", hblk)

    def test_close_implemented_cards_marks_hypothesis_testing(self):
        qpath = self.evo / "implement_queue.json"
        qpath.write_text("[]", encoding="utf-8")
        hr.save_registry([
            {
                "id": "hyp_test01",
                "topic": "Funding Pulse",
                "hypothesis": "Funding pulse on 1h",
                "source": "research",
                "status": "proposed",
                "created_cycle": 10,
            }
        ])
        sig_file = self.sigdir / "funding_pulse.py"
        sig_file.write_text(
            "def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):\n"
            "    return [0] * len(closes)\n",
            encoding="utf-8",
        )
        with mock.patch.object(si, "D_EVOLUTION", self.evo), \
             mock.patch.object(si, "IMPLEMENT_QUEUE", qpath), \
             mock.patch.object(si, "AGENT_DIR", str(self.agent)):
            si.close_implemented_cards(cycle=25)

        reg = hr.load_registry()
        self.assertEqual(reg[0]["status"], "testing")
        self.assertEqual(reg[0]["signal_file"], "funding_pulse.py")
        self.assertIn("funding_pulse", reg[0]["factors"])

    def test_self_improve_run_prunes_and_injects_hypotheses_block(self):
        qpath = self.evo / "implement_queue.json"
        qpath.write_text(
            json.dumps([{"name": "very_old_v1", "status": "pending", "source_cycle": 10}]),
            encoding="utf-8",
        )
        (self.evo / "audit_hotfixes.json").write_text("[]", encoding="utf-8")
        orders_f = self.evo / "ceo_orders.json"
        orders_f.write_text("[]", encoding="utf-8")
        hr.save_registry([
            {
                "id": "hyp_run01",
                "topic": "Cross Asset Spillover",
                "hypothesis": "BTC impulse leads ETH",
                "source": "research",
                "data_needed": ["btc_ret"],
                "paper_refs": ["2511.00001"],
                "status": "proposed",
                "created_cycle": 990,
            }
        ])
        captured_prompts = []

        def fake_edit(prompt):
            captured_prompts.append(prompt)
            return "模型判断无安全改进点，未改动"

        with mock.patch.object(si, "D_EVOLUTION", self.evo), \
             mock.patch.object(si, "IMPLEMENT_QUEUE", qpath), \
             mock.patch.object(si, "HOTFIX_FILE", self.evo / "audit_hotfixes.json"), \
             mock.patch.object(si, "AGENT_DIR", str(self.agent)), \
             mock.patch.object(si, "_all_py", return_value=[]), \
             mock.patch.object(si, "FORBIDDEN_FILES", ()), \
             mock.patch.object(ceo_controls, "ORDERS_FILE", orders_f), \
             mock.patch.object(ceo_controls, "is_frozen", return_value=False), \
             mock.patch.object(si, "_quota_exhausted", return_value=False), \
             mock.patch.object(si, "_quota_consume", return_value=None), \
             mock.patch.object(si, "_engineering_probe_safe", return_value={"probe_ok": True}), \
             mock.patch.object(si, "_agent_edit_via_llm", side_effect=fake_edit), \
             mock.patch.object(si, "_git_commit", return_value=True):
            si.run({"cycle": 1000, "generation": 1000}, "")

        q_after = json.loads(qpath.read_text(encoding="utf-8"))
        self.assertEqual(q_after[0]["status"], "archived_stale")
        self.assertEqual(len(captured_prompts), 1)
        self.assertIn("Cross Asset Spillover", captured_prompts[0])
        self.assertIn("aux=None", captured_prompts[0])

    def test_learn_refresh_research_briefs_populates_hypothesis_registry(self):
        def fake_chat_search(messages, max_tokens=3000, temperature=0.2):
            return json.dumps({
                "briefs": [
                    {
                        "topic": "Perp Liquidation Cascade Reversal",
                        "hypothesis": "High funding + volume spike reverts over 4h",
                        "data_needed": ["funding", "closes"],
                        "target_tfs": ["15m", "1h"],
                        "exit_hint": "ATR 2.5R",
                    }
                ]
            })

        with mock.patch.object(learn, "fetch_arxiv_quant_papers", return_value=[{"arxiv_id": "2511.99999v1"}]), \
             mock.patch.object(learn, "_fetch_live_market_snapshot", return_value={"price": 95000.0}), \
             mock.patch.object(learn.llm, "chat_search", side_effect=fake_chat_search):
            res = learn.refresh_research_briefs({"cycle": 321})

        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["registry_added"], 1)
        reg_path = self.evo / "hypothesis_registry.json"
        self.assertTrue(reg_path.exists())
        reg = hr.load_registry()
        self.assertEqual(len(reg), 1)
        self.assertEqual(reg[0]["topic"], "Perp Liquidation Cascade Reversal")
        self.assertEqual(reg[0]["paper_refs"], ["2511.99999v1"])
        self.assertEqual(reg[0]["status"], "proposed")


if __name__ == "__main__":
    unittest.main()
