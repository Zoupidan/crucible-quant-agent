"""D-143 Wave 1A unit tests: learn maintenance mode, research briefs, multi-TF diverse surface, and incremental knowledge compilation."""
import ast
import datetime as dt
import inspect
import json
import os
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

import config  # noqa: E402
import data as data_mod  # noqa: E402
import factor_eval as fe  # noqa: E402
import nodes.knowledge as knowledge  # noqa: E402
import nodes.learn as learn  # noqa: E402
import signal_sandbox as sb  # noqa: E402


GOOD_8ARG_CODE = """def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p,aux=None):
    lb=int(p.get('lookback',12)); out=[0]*len(closes)
    ax=aux or {}
    for i in range(lb,len(closes)):
        avg=sum(volumes[i-lb:i])/lb
        if volumes[i] > avg*1.8 and closes[i] > closes[i-1]:
            out[i]=1
        elif volumes[i] > avg*1.8 and closes[i] < closes[i-1]:
            out[i]=-1
    return out
"""


def _make_bars(n: int = 200, base: float = 100.0):
    rows = []
    for i in range(n):
        c = base + (i % 7) * 0.5
        rows.append({
            "ts": f"2026-01-01T{i % 24:02d}:00:00Z",
            "open": c,
            "high": c * 1.01,
            "low": c * 0.99,
            "close": c,
            "volume": 1000.0 + (i % 5) * 100.0,
        })
    return rows


class _SandboxMixin:
    def _setup_sandbox(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="d143_w1a_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.evo = self.root / "evolution"
        self.know = self.root / "knowledge"
        self.entries = self.know / "entries"
        self.sigdir = self.root / "signals_custom"
        self.strat = self.root / "strategies"
        for d in (self.evo, self.know, self.entries, self.sigdir, self.strat):
            d.mkdir(parents=True, exist_ok=True)

        self._patches = [
            mock.patch.object(config, "D_EVOLUTION", self.evo),
            mock.patch.object(config, "D_KNOWLEDGE", self.know),
            mock.patch.object(config, "D_KNOWLEDGE_ENTRIES", self.entries),
            mock.patch.object(config, "D_SIGNALS_CUSTOM", self.sigdir),
            mock.patch.object(config, "D_STRATEGIES", self.strat),
            mock.patch.object(learn, "D_EVOLUTION", self.evo),
            mock.patch.object(learn, "D_KNOWLEDGE", self.know),
            mock.patch.object(learn, "D_KNOWLEDGE_ENTRIES", self.entries),
            mock.patch.object(learn, "D_STRATEGIES", self.strat),
            mock.patch.object(learn, "SIGNALS_DIR", self.sigdir),
            mock.patch.object(learn, "PROCUREMENT_FILE", self.evo / "procurement.json"),
            mock.patch.object(learn, "IMPLEMENT_QUEUE", self.evo / "implement_queue.json"),
            mock.patch.object(learn, "RESEARCH_BRIEFS_FILE", self.know / "research_briefs.json"),
            mock.patch.object(learn, "WORKER_HYPOTHESES_FILE", self.evo / "worker_hypotheses.json"),
            mock.patch.object(knowledge, "D_EVOLUTION", self.evo),
            mock.patch.object(knowledge, "D_KNOWLEDGE", self.know),
            mock.patch.object(knowledge, "D_KNOWLEDGE_ENTRIES", self.entries),
            mock.patch.object(knowledge, "D_SIGNALS_CUSTOM", self.sigdir),
            mock.patch.object(knowledge, "FACTOR_EVAL_PATH", self.evo / "factor_eval.json"),
            mock.patch.object(sb, "signals_dir", return_value=str(self.sigdir)),
            mock.patch.object(learn, "fetch_arxiv_quant_papers", return_value=[]),
            mock.patch.object(learn, "_fetch_live_market_snapshot", return_value={}),
        ]
        for p in self._patches:
            p.start()
            self.addCleanup(p.stop)


class TestLearnMaintenanceAndResearch(unittest.TestCase, _SandboxMixin):
    def setUp(self):
        self._setup_sandbox()

    def test_ceo_need_false_skips_forging_runs_maintenance_and_research_briefs(self):
        # Seed procurement with CEO need=False (idle)
        (self.evo / "procurement.json").write_text(
            json.dumps({"source": "ceo_review", "status": "idle", "need": False, "want": 0}),
            encoding="utf-8",
        )
        # Seed backlog factor in registry + novel worker hypothesis
        sb._save_registry({
            "alpha101_006_v1": {"file": "alpha101_006_v1.py"},
            "cvd_absorption_v1": {"file": "cvd_absorption_v1.py"},
        })
        (self.evo / "worker_hypotheses.json").write_text(
            json.dumps([{"hypothesis": "TradFi equity perp open drift after US open"}]),
            encoding="utf-8",
        )

        search_calls = []

        def fake_chat_search(messages, max_tokens=1200, temperature=0.2, model=None):
            search_calls.append(messages[0]["content"])
            return json.dumps({
                "briefs": [
                    {
                        "topic": "Funding Crowding Mean Reversion",
                        "hypothesis": "Extreme positive 8h funding predicts short-horizon unwind",
                        "data_needed": ["funding", "closes"],
                        "target_tfs": ["1h", "4h"],
                        "exit_hint": "ATR trailing 2.0R",
                    },
                    {
                        "topic": "TradFi Session Open Drift",
                        "hypothesis": "Equity perpetuals exhibit directional drift in first 2h UTC open",
                        "data_needed": ["utc_hour", "closes"],
                        "target_tfs": ["15m", "1h"],
                        "exit_hint": "Session close or 2.5R TP",
                    },
                ]
            }, ensure_ascii=False)

        def fake_bars(sym, tf, window=None):
            return _make_bars(200), ""

        def fake_eval(rows, tf="15m", factors=None, **kw):
            ic_map = {"1h": 0.06, "4h": 0.04, "15m": 0.02}
            return [
                {
                    "factor": f"{n}@{tf}",
                    "tf": tf,
                    "ok": True,
                    "ic": ic_map.get(tf, 0.02),
                    "ir": 0.9,
                    "turnover": 0.2,
                    "active_rate": 0.3,
                    "n_bars": len(rows),
                }
                for n in (factors or [])
            ]

        with mock.patch.object(learn.llm, "chat_json", side_effect=AssertionError("Must not call 8k forge LLM when need=False")), \
             mock.patch.object(learn.llm, "chat_search", side_effect=fake_chat_search), \
             mock.patch.object(data_mod, "get_bars", side_effect=fake_bars), \
             mock.patch.object(fe, "evaluate_registry_factors", side_effect=fake_eval):
            res = learn.run({"cycle": 50}, "")

        self.assertEqual(res["node"], "learn")
        self.assertEqual(res["next"], "knowledge")
        self.assertEqual(res["source"], "maintenance")
        self.assertEqual(res["added"], [])
        self.assertEqual(res["into_pool"], [])
        self.assertEqual(res["queued"], 0)
        self.assertEqual(list(self.entries.glob("*.json")), [], "Must not write new cards when need=False")
        self.assertEqual(len(search_calls), 1)
        self.assertIn("TradFi equity perp open drift", search_calls[0])
        self.assertEqual(json.loads((self.evo / "worker_hypotheses.json").read_text(encoding="utf-8")), [])

        briefs = json.loads((self.know / "research_briefs.json").read_text(encoding="utf-8"))
        self.assertEqual(len(briefs), 2)
        self.assertEqual(briefs[0]["source"], "worker_hypothesis+chat_search")
        self.assertEqual(res["research_briefs"]["status"], "ok")
        self.assertGreaterEqual(res["digested"]["added"], 2)

        # Second call within 6h cooldown must NOT call chat_search
        with mock.patch.object(learn.llm, "chat_json", side_effect=AssertionError("Must not forge")), \
             mock.patch.object(learn.llm, "chat_search", side_effect=AssertionError("Cooldown must block chat_search")), \
             mock.patch.object(data_mod, "get_bars", side_effect=fake_bars), \
             mock.patch.object(fe, "evaluate_registry_factors", side_effect=fake_eval):
            res2 = learn.run({"cycle": 51}, "")
        self.assertEqual(res2["research_briefs"]["status"], "skipped_cooldown")

    def test_ceo_unanswered_or_zero_want_also_forbids_forging(self):
        for payload in (
            {"source": "ceo_review", "status": "unanswered", "need": True, "want": 0},
            {"source": "ceo_review", "status": "pending", "need": True, "want": 0},
        ):
            (self.evo / "procurement.json").write_text(json.dumps(payload), encoding="utf-8")
            self.assertEqual(learn._pick_topic({"cycle": 10}), "")

    def test_research_briefs_fail_visible_and_caps_at_12(self):
        # Failure path: never writes fake briefs
        with mock.patch.object(learn.llm, "chat_search", side_effect=RuntimeError("search timeout")), \
             self.assertLogs("learn", level="WARNING") as cm:
            out = learn.refresh_research_briefs({"cycle": 1})
        self.assertEqual(out["status"], "search_failed")
        self.assertFalse((self.know / "research_briefs.json").exists())
        self.assertTrue(any("不伪造假简报" in m for m in cm.output))

        # Capping at 12 entries across old + new
        old_ts = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=10)).isoformat()
        existing = [
            {
                "topic": f"OldTopic_{i}",
                "hypothesis": "old hyp",
                "data_needed": ["closes"],
                "target_tfs": ["1h"],
                "exit_hint": "2R",
                "at": old_ts,
                "source": "chat_search",
            }
            for i in range(10)
        ]
        (self.know / "research_briefs.json").write_text(json.dumps(existing), encoding="utf-8")
        new_payload = {
            "briefs": [
                {
                    "topic": f"NewTopic_{j}",
                    "hypothesis": f"new hyp {j}",
                    "data_needed": ["funding", "btc_ret"],
                    "target_tfs": ["15m", "1h", "4h"],
                    "exit_hint": "trail",
                }
                for j in range(4)
            ]
        }
        with mock.patch.object(learn.llm, "chat_search", return_value=json.dumps(new_payload)):
            out2 = learn.refresh_research_briefs({"cycle": 2})
        self.assertEqual(out2["status"], "ok")
        self.assertEqual(out2["total"], 12)
        saved = json.loads((self.know / "research_briefs.json").read_text(encoding="utf-8"))
        self.assertEqual(len(saved), 12)
        self.assertEqual(saved[-1]["topic"], "NewTopic_3")

    def test_ceo_need_true_forges_with_updated_prompt_and_digests_backlog(self):
        (self.evo / "procurement.json").write_text(
            json.dumps({"source": "ceo_review", "status": "pending", "need": True, "want": 1, "families": ["Funding"]}),
            encoding="utf-8",
        )
        (self.know / "research_briefs.json").write_text(
            json.dumps([{
                "topic": "BTC Lead-Lag Spillover",
                "hypothesis": "BTC 1h impulse leads alt perp catch-up",
                "data_needed": ["btc_ret"],
                "target_tfs": ["1h", "4h"],
                "at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "source": "chat_search",
            }]),
            encoding="utf-8",
        )
        sb._save_registry({"backlog_factor_v1": {"file": "backlog_factor_v1.py"}})
        prompts = []

        def fake_forge(messages, max_tokens=8000, tier=None, **kw):
            prompts.append(messages[0]["content"])
            return {
                "concepts": [{
                    "name": "funding_aux_pulse_v1",
                    "family": "Funding",
                    "formula": "aux_funding_zscore",
                    "idea": "Uses aux funding safely",
                    "market_state": "vol_expand",
                    "invalidation": "flat funding",
                    "factor_type": "discrete",
                    "direction_prior": 1,
                    "suitable_timeframes": ["15m", "1h", "4h"],
                    "params": [{"name": "lookback", "default": 12, "low": 4, "high": 48, "is_int": True}],
                    "code": GOOD_8ARG_CODE,
                }]
            }

        with mock.patch.object(learn.llm, "chat_json", side_effect=fake_forge), \
             mock.patch.object(data_mod, "get_bars", return_value=(_make_bars(200), "")), \
             mock.patch.object(fe, "evaluate_registry_factors", side_effect=lambda rows, tf="15m", factors=None, **k: [
                 {"factor": f"{n}@{tf}", "tf": tf, "ok": True, "ic": 0.05, "active_rate": 0.2, "turnover": 0.1, "n_bars": len(rows)}
                 for n in (factors or [])
             ]):
            res = learn.run({"cycle": 77}, "")

        self.assertEqual(res["into_pool"], ["funding_aux_pulse_v1"])
        self.assertTrue(prompts)
        p = prompts[0]
        self.assertIn("15m", p)
        self.assertIn("1h", p)
        self.assertIn("4h", p)
        self.assertIn("aux=None", p)
        self.assertIn('aux.get("funding")', p)
        self.assertIn('aux.get("utc_hour")', p)
        self.assertIn('aux.get("btc_ret")', p)
        self.assertIn("OFI_CVD", p)
        self.assertIn("BTC Lead-Lag Spillover", p)
        # Backlog factor was ALSO digested even though into_pool was non-empty
        rep = json.loads((self.evo / "factor_eval.json").read_text(encoding="utf-8"))
        active_bases = {x["factor"].split("@")[0] for x in rep["active_factors"]}
        self.assertIn("funding_aux_pulse_v1", active_bases)
        self.assertIn("backlog_factor_v1", active_bases)


class TestMultiTfAndDiversitySurface(unittest.TestCase, _SandboxMixin):
    def setUp(self):
        self._setup_sandbox()

    def test_constants_and_cap_active_factors_diverse(self):
        self.assertEqual(fe.ACTIVE_MAX_FACTORS, 48)
        self.assertEqual(fe.ACTIVE_MAX_PER_FAMILY, 6)

        items = []
        for i in range(12):
            items.append({"factor": f"cvd_variant_{i}_v1@15m", "ic": 0.10 - i * 0.001})
        for i in range(10):
            items.append({"factor": f"alpha101_{i:03d}_v1@1h", "ic": 0.08 - i * 0.001})
        for i in range(10):
            items.append({"factor": f"squeeze_band_{i}_v1@4h", "ic": 0.06 - i * 0.001})

        capped = fe.cap_active_factors_diverse(items)
        self.assertEqual(len(capped), 18)  # 6 cvd + 6 alpha101 + 6 squeeze
        by_fam = {}
        for x in capped:
            fam = fe.infer_factor_family(x)
            by_fam[fam] = by_fam.get(fam, 0) + 1
        self.assertEqual(by_fam, {"cvd": 6, "alpha101": 6, "squeeze": 6})
        # Sorted by -abs(ic)
        ics = [abs(x["ic"]) for x in capped]
        self.assertEqual(ics, sorted(ics, reverse=True))

    def test_evaluate_factors_multi_tf_isolates_locked_slice(self):
        bars_1h = _make_bars(200, base=100.0)
        bars_4h = _make_bars(200, base=200.0)
        seen_slices = []

        def fake_sig(name, rows, closes, highs, lows, vols, symbol="BTCUSDT"):
            seen_slices.append((name, len(rows)))
            return [1 if i % 2 == 0 else -1 for i in range(len(rows))]

        with mock.patch.object(fe, "_signal_of", side_effect=fake_sig):
            out = fe.evaluate_factors_multi_tf(
                {"1h": bars_1h, "4h": bars_4h},
                factors=["test_sig_v1"],
            )
        self.assertEqual(len(out), 1)
        # evaluate_registry_factors slices [0..0.85N] = 170 bars out of 200
        self.assertEqual(out[0]["n_bars"], 170)
        self.assertIn(out[0]["best_tf"], ("1h", "4h"))

    def test_refresh_selection_surface_multi_tf_best_ic_and_fallback(self):
        # 1. Multi-TF picks best-|IC| timeframe per factor
        def fake_bars_multi(sym, tf, window=None):
            return _make_bars(200), ""

        def fake_eval_multi(rows, tf="15m", factors=None, **kw):
            scores = {
                ("f_a", "15m"): 0.02, ("f_a", "1h"): 0.07, ("f_a", "4h"): 0.03,
                ("f_b", "15m"): 0.01, ("f_b", "1h"): 0.03, ("f_b", "4h"): 0.09,
            }
            return [
                {"factor": f"{n}@{tf}", "tf": tf, "ok": True, "ic": scores[(n, tf)], "n_bars": 170}
                for n in (factors or [])
            ]

        with mock.patch.object(data_mod, "get_bars", side_effect=fake_bars_multi), \
             mock.patch.object(fe, "evaluate_registry_factors", side_effect=fake_eval_multi):
            res = learn.refresh_selection_surface(["f_a", "f_b"], tf="15m")

        self.assertEqual(res["added"], 2)
        rep = json.loads((self.evo / "factor_eval.json").read_text(encoding="utf-8"))
        by_base = {x["factor"].split("@")[0]: x for x in rep["active_factors"]}
        self.assertEqual(by_base["f_a"]["factor"], "f_a@1h")
        self.assertEqual(by_base["f_a"]["best_tf"], "1h")
        self.assertEqual(by_base["f_b"]["factor"], "f_b@4h")
        self.assertEqual(by_base["f_b"]["best_tf"], "4h")

        # 2. Single-TF fallback when only tf="15m" has bars
        def fake_bars_single(sym, tf, window=None):
            if tf == "15m":
                return _make_bars(200), ""
            return [], "missing"

        with mock.patch.object(data_mod, "get_bars", side_effect=fake_bars_single), \
             mock.patch.object(fe, "evaluate_registry_factors", side_effect=lambda rows, tf="15m", factors=None, **k: [
                 {"factor": f"{n}@{tf}", "tf": tf, "ok": True, "ic": 0.04, "n_bars": 170}
                 for n in (factors or [])
             ]):
            res2 = learn.refresh_selection_surface(["f_single"], tf="15m")
        self.assertEqual(res2["added"], 1)
        self.assertEqual(res2["tfs"], ["15m"])

    def test_structural_factor_missing_funding_logs_warning_without_crashing(self):
        sb._save_registry({})
        with mock.patch.object(data_mod, "get_bars", return_value=(_make_bars(200), "")), \
             self.assertLogs("learn", level="WARNING") as cm:
            res = learn.digest_selection_surface(limit=4, tfs=("15m",), include_structural=True)
        self.assertGreaterEqual(res["candidates"], 1)
        self.assertTrue(any("内置结构因子暂未入池" in m for m in cm.output))
        rep = json.loads((self.evo / "factor_eval.json").read_text(encoding="utf-8"))
        self.assertNotIn("funding_crowding", rep.get("skipped_weak", []))


class TestKnowledgeIncrementalAndDistillation(unittest.TestCase, _SandboxMixin):
    def setUp(self):
        self._setup_sandbox()

    def _write_entry(self, fname, payload):
        (self.entries / fname).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    def test_incremental_index_cache_hits_and_updates(self):
        for i in range(5):
            self._write_entry(f"c10{i}-card_{i}.json", {
                "name": f"Card_{i}",
                "family": "订单流" if i % 2 == 0 else "波动率",
                "idea": f"Idea {i}",
                "markets": ["crypto"],
                "params": [{"name": "L", "default": 20, "low": 5, "high": 50}],
                "cycle": 100 + i,
                "source": "research" if i == 0 else "llm",
                "factor_meta": {"asset_type": "factor_card", "status": "active" if i == 0 else "candidate"},
            })

        (self.evo / "factor_eval.json").write_text(json.dumps({
            "active_factor_count": 2,
            "active_factors": [
                {"factor": "funding_crowding@1h", "best_tf": "1h", "family": "funding", "ic": 0.042},
                {"factor": "alpha101_006_v1@4h", "best_tf": "4h", "family": "alpha101", "ic": -0.031},
            ],
        }), encoding="utf-8")
        (self.know / "research_briefs.json").write_text(json.dumps([{
            "topic": "Funding Carry Regime",
            "hypothesis": "High positive funding reverts over 4h",
            "data_needed": ["funding"],
            "target_tfs": ["1h", "4h"],
            "exit_hint": "2.0R",
            "at": "2026-11-25T10:00:00Z",
            "source": "chat_search",
        }]), encoding="utf-8")

        st1 = {"cycle": 200}
        res1 = knowledge.run(st1, "")
        self.assertEqual(res1["index_stats"]["parsed"], 5)
        self.assertEqual(res1["index_stats"]["cached"], 0)
        self.assertTrue((self.know / "_entries_index.json").exists())

        lib = (self.know / "library.md").read_text(encoding="utf-8")
        self.assertIn("active_factor_count", lib)
        self.assertIn("funding_crowding@1h", lib)
        self.assertIn("Funding Carry Regime", lib)
        self.assertIn("**Card_0**", lib)

        # Second run with NO file changes: 0 files parsed, 5 cached
        real_read = knowledge.read_json
        entry_reads = []

        def tracked_read(path, default=None):
            if str(self.entries) in str(path):
                entry_reads.append(str(path))
            return real_read(path, default)

        with mock.patch.object(knowledge, "read_json", side_effect=tracked_read):
            res2 = knowledge.run({"cycle": 201}, "")
        self.assertEqual(res2["index_stats"]["parsed"], 0)
        self.assertEqual(res2["index_stats"]["cached"], 5)
        self.assertEqual(entry_reads, [], "Unchanged entries must NOT be re-read from disk")

        # Add 1 file and delete 1 file -> parsed=1, pruned=1, cached=4
        (self.entries / "c104-card_4.json").unlink()
        self._write_entry("c105-card_5.json", {
            "name": "Card_5",
            "family": "Funding",
            "idea": "New funding card",
            "markets": ["crypto"],
            "params": [],
            "cycle": 105,
        })
        res3 = knowledge.run({"cycle": 202}, "")
        self.assertEqual(res3["index_stats"]["parsed"], 1)
        self.assertEqual(res3["index_stats"]["cached"], 4)
        self.assertEqual(res3["index_stats"]["pruned"], 1)
        self.assertEqual(res3["index_stats"]["total"], 5)

    def test_library_distills_instead_of_dumping_hundreds_of_cards(self):
        for i in range(120):
            self._write_entry(f"c{i:03d}-bulk_{i}.json", {
                "name": f"BulkCard_{i}",
                "family": "批量震荡族",
                "idea": "Repetitive card",
                "markets": ["crypto"],
                "params": [],
                "cycle": i,
                "source": "llm",
                "factor_meta": {"asset_type": "factor_card", "status": "candidate"},
            })
        res = knowledge.run({"cycle": 300}, "")
        self.assertEqual(res["index_stats"]["total"], 120)
        lib = (self.know / "library.md").read_text(encoding="utf-8")
        self.assertIn("条目 120", lib)
        # Capped high-signal/recent section instead of dumping all 120 raw cards
        card_bullets = [ln for ln in lib.splitlines() if ln.startswith("- **BulkCard_")]
        self.assertLessEqual(len(card_bullets), knowledge._HIGH_SIGNAL_MAX_CARDS)
        self.assertIn("**BulkCard_119**", lib)

    def test_zero_hardcoded_float_constants_preserved(self):
        for fn_name in ("_render_empirical_section", "render_factor_library"):
            fn = getattr(knowledge, fn_name)
            tree = ast.parse(inspect.getsource(fn))
            lits = [
                n.value for n in ast.walk(tree)
                if isinstance(n, ast.Constant) and isinstance(n.value, float)
            ]
            self.assertEqual(lits, [], f"{fn_name} must have zero hardcoded float literals")

    def test_combo_structure_scan_population_fingerprint_cache(self):
        import combo_structure

        pop_file = self.evo / "population.json"
        pop_file.write_text(json.dumps({"population": [{"id": "s1"}]}), encoding="utf-8")

        with mock.patch.object(combo_structure, "scan_population", return_value=[]) as m_scan:
            res1 = knowledge.run({"cycle": 400}, "")
            self.assertEqual(m_scan.call_count, 1)
            scan_state_file = self.know / "_combo_scan_state.json"
            self.assertTrue(scan_state_file.exists())
            saved_state = json.loads(scan_state_file.read_text(encoding="utf-8"))
            self.assertEqual(saved_state["pop_path"], str(pop_file.resolve()))
            self.assertEqual(saved_state["size"], pop_file.stat().st_size)

            # Second run with unchanged population.json -> skipped scan
            res2 = knowledge.run({"cycle": 401}, "")
            self.assertEqual(m_scan.call_count, 1)
            self.assertIn("结构合规扫描命中缓存", res2["digest"])

            # Modify population.json -> size/mtime changes -> scan re-runs
            pop_file.write_text(
                json.dumps({"population": [{"id": "s1"}, {"id": "s2"}]}),
                encoding="utf-8",
            )
            res3 = knowledge.run({"cycle": 402}, "")
            self.assertEqual(m_scan.call_count, 2)
            self.assertNotIn("结构合规扫描命中缓存", res3["digest"])


if __name__ == "__main__":
    unittest.main()
