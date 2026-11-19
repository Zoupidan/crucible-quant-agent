# -*- coding: utf-8 -*-
"""Offline unit tests for LLM cache optimization (R1-R4, R6)."""

import inspect
import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "agent", ROOT / "agent" / "nodes", ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import config  # noqa: E402
import factor_combo  # noqa: E402
import llm  # noqa: E402
import nodes.analyze as analyze  # noqa: E402
import nodes.strategy as strategy  # noqa: E402
import probe_llm_cache  # noqa: E402
import state as st  # noqa: E402
import token_usage  # noqa: E402
import worker_pipeline as wp  # noqa: E402


class TestStateSummarizeShortCircuitAndCAS(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="cas_state_")
        self.addCleanup(self.tmp.cleanup)
        self.tmp_path = Path(self.tmp.name)
        self._orig_state_d = st.D_STATE
        self._orig_cfg_d = config.D_STATE
        st.D_STATE = self.tmp_path
        config.D_STATE = self.tmp_path
        self.addCleanup(self._restore_dirs)

    def _restore_dirs(self):
        st.D_STATE = self._orig_state_d
        config.D_STATE = self._orig_cfg_d

    def test_structured_short_nodes_short_circuit_without_llm_or_disk(self):
        fake_llm = mock.MagicMock()
        for node in ("backtest", "control", "evolve", "self_improve", "optimize", "challenge"):
            digest = f"{node}: ok count=12 best=BTCUSDT@15m"
            self.assertLessEqual(len(digest), 150)
            out = st.summarize_node(node, digest, fake_llm)
            self.assertEqual(out, digest)
        fake_llm.chat.assert_not_called()
        self.assertFalse((self.tmp_path / "llm_cas_cache.json").exists())

    def test_cas_cache_hit_miss_ttl_lru_and_no_fallback_caching(self):
        calls = {"n": 0}

        class _FakeLLM:
            def chat(self, msgs, **kw):
                calls["n"] += 1
                return f"压缩结果#{calls['n']}"

        fake = _FakeLLM()
        long_digest = "分析详细输出：" + ("MFE=0.012 " * 20)
        out1 = st.summarize_node("analyze", long_digest, fake)
        self.assertEqual(out1, "压缩结果#1")
        self.assertEqual(calls["n"], 1)

        cache_file = self.tmp_path / "llm_cas_cache.json"
        self.assertTrue(cache_file.exists())
        mtime_before = cache_file.stat().st_mtime_ns

        # Repeat call hits CAS cache: 0 LLM calls, no disk rewrite
        out2 = st.summarize_node("analyze", long_digest, fake)
        self.assertEqual(out2, "压缩结果#1")
        self.assertEqual(calls["n"], 1)
        self.assertEqual(cache_file.stat().st_mtime_ns, mtime_before)

        # Fallback "[本地压缩]" must never be cached
        class _FailLLM:
            def chat(self, msgs, **kw):
                raise RuntimeError("boom")

        fb = st.summarize_node("learn", "x" * 200, _FailLLM())
        self.assertTrue(fb.startswith("[本地压缩]"))
        out3 = st.summarize_node("learn", "x" * 200, fake)
        self.assertEqual(out3, "压缩结果#2")
        self.assertEqual(calls["n"], 2)

        # Expired TTL forces recompute
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        for e in data["entries"]:
            e["ts"] = time.time() - st._CAS_CACHE_TTL_S - 10
        cache_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        out4 = st.summarize_node("analyze", long_digest, fake)
        self.assertEqual(out4, "压缩结果#3")
        self.assertEqual(calls["n"], 3)

        # Bounded LRU keeps at most _CAS_CACHE_MAX (500) entries
        seed = [{"key": f"k{i}", "val": f"v{i}", "ts": time.time()} for i in range(520)]
        cache_file.write_text(json.dumps({"version": 1, "entries": seed}), encoding="utf-8")
        st.summarize_node("audit", "审计长输出:" + ("item " * 40), fake)
        after = json.loads(cache_file.read_text(encoding="utf-8"))
        self.assertLessEqual(len(after["entries"]), st._CAS_CACHE_MAX)


class TestStrategyAndAnalyzePromptOrderingAndEpoch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="epoch_prompt_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for sub in ("state", "evo", "strat", "know", "bt"):
            (self.root / sub).mkdir()
        self._saved = {
            "cfg_state": config.D_STATE,
            "cfg_evo": config.D_EVOLUTION,
            "cfg_strat": config.D_STRATEGIES,
            "cfg_bt": config.D_BACKTESTS,
            "strat_evo": strategy.D_EVOLUTION,
            "strat_strat": strategy.D_STRATEGIES,
            "strat_know": strategy.D_KNOWLEDGE_ENTRIES,
            "an_evo": analyze.D_EVOLUTION,
            "an_state": analyze.D_STATE,
            "an_actions": analyze.ACTIONS_FILE,
        }
        config.D_STATE = self.root / "state"
        config.D_EVOLUTION = self.root / "evo"
        config.D_STRATEGIES = self.root / "strat"
        config.D_BACKTESTS = self.root / "bt"
        strategy.D_EVOLUTION = self.root / "evo"
        strategy.D_STRATEGIES = self.root / "strat"
        strategy.D_KNOWLEDGE_ENTRIES = self.root / "know"
        analyze.D_EVOLUTION = self.root / "evo"
        analyze.D_STATE = self.root / "state"
        analyze.ACTIONS_FILE = self.root / "evo" / "analysis_actions.json"
        strategy._EPOCH_CACHE.clear()
        strategy._STRATEGY_EPOCH_CACHE.clear()
        strategy._BURNED_CACHE["cycle"] = None
        strategy._BURNED_CACHE["factors"] = {}
        analyze._ANALYZE_EPOCH_CACHE.clear()
        self.addCleanup(self._restore)

    def _restore(self):
        config.D_STATE = self._saved["cfg_state"]
        config.D_EVOLUTION = self._saved["cfg_evo"]
        config.D_STRATEGIES = self._saved["cfg_strat"]
        config.D_BACKTESTS = self._saved["cfg_bt"]
        strategy.D_EVOLUTION = self._saved["strat_evo"]
        strategy.D_STRATEGIES = self._saved["strat_strat"]
        strategy.D_KNOWLEDGE_ENTRIES = self._saved["strat_know"]
        analyze.D_EVOLUTION = self._saved["an_evo"]
        analyze.D_STATE = self._saved["an_state"]
        analyze.ACTIONS_FILE = self._saved["an_actions"]
        strategy._EPOCH_CACHE.clear()
        strategy._STRATEGY_EPOCH_CACHE.clear()
        analyze._ANALYZE_EPOCH_CACHE.clear()

    def test_strategy_prompt_epoch_freeze_and_delta_burned(self):
        known = sorted(factor_combo.known_factor_names_cached())
        victim = next(n for n in known if "@" not in n and n not in ("alpha101_012_v1", "squeeze_breakout_trigger_v1"))
        base_factor = next(n for n in known if "@" not in n and n != victim)
        captured = []

        def fake_chat(messages, **kw):
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0]["role"], "user")
            captured.append(messages[0]["content"])
            return "[]"

        state_100 = {
            "cycle": 100,
            "generation": 1,
            "structure_reject": {"factor_combo[a]": {"count": 3, "last_cyc": 99, "last_why": "w1"}},
            "locked_tested_regions": {},
            "locked_region_nb_visits": {},
        }
        state_101 = {
            "cycle": 101,
            "generation": 1,
            "structure_reject": {"factor_combo[a]": {"count": 4, "last_cyc": 100, "last_why": "w2"}},
            "locked_tested_regions": {f"{victim}@BTCUSDT@15m": ["x1", "x2", "x3"]},
            "locked_region_nb_visits": {f"{victim}@BTCUSDT@15m": 3},
        }
        with mock.patch("config.WORKER_PIPELINE_ENABLED", False), \
             mock.patch("llm.chat", side_effect=fake_chat), \
             mock.patch.object(strategy, "_synthesize_factor_combos", return_value=[]), \
             mock.patch.object(strategy, "_steer_consensus_15m", return_value=[]), \
             mock.patch.object(strategy, "_plugin_rotation_specs", return_value=[]), \
             mock.patch.object(strategy, "_mutate_speciated_population", return_value=[]), \
             mock.patch.object(strategy, "_fallback_specs", return_value=[]):
            strategy.run(state_100, "ctx round 100")
            strategy.run(state_101, "ctx round 101")

        self.assertEqual(len(captured), 2)
        p0, p1 = captured
        # Ordering: Static Constitution -> JSON Schema -> Epoch Snapshot -> Tail
        self.assertLess(p0.index("【核心宪法原则"), p0.index("【输出格式"))
        self.assertLess(p0.index("【输出格式"), p0.index("【Epoch 10 半静态环境快照"))
        self.assertLess(p0.index("【Epoch 10 半静态环境快照"), p0.index("【近期节点运行摘要】"))
        # Prefix up to tail is byte-identical across cycles 100 & 101
        marker = "【近期节点运行摘要】"
        delta_marker = "⛔ 【本 Epoch 新增烧透禁用因子"
        prefix0 = p0[:p0.index(marker)]
        prefix1 = p1[:p1.index(delta_marker)]
        self.assertEqual(prefix0, prefix1)
        # Newly burned factor appears in tail AND _normalize rejects immediately
        self.assertIn(victim, p1[p1.index(delta_marker):])
        rejected = strategy._normalize({
            "template": "factor_combo",
            "symbol": "BTCUSDT",
            "tf": "15m",
            "params": {
                "factors": [
                    {"name": victim, "weight": 0.5, "direction": 1},
                    {"name": base_factor, "weight": 0.5, "direction": 1},
                ],
                "sl": 0.018, "tp": 0.096, "trail": 0.080,
            },
        })
        self.assertIsNone(rejected)

    def test_analyze_prompt_ordering_epoch_freeze_and_deterministic_state_ic(self):
        (self.root / "evo" / "factor_eval.json").write_text(
            json.dumps([{"factor": "alpha101_012_v1", "ic": 0.05, "rank_ic": 0.06,
                         "turnover": 0.2, "state_ic": {"z": 0.1, "a": 0.2}}]),
            encoding="utf-8",
        )
        for cyc in (100, 101):
            bt_dir = self.root / "bt" / f"c{cyc:03d}"
            bt_dir.mkdir()
            (bt_dir / "done.json").write_text(
                json.dumps({"results": [{"template": "factor_combo", "symbol": "BTCUSDT",
                                         "tf": "15m", "win_rate": 0.55, "profit_factor": 2.1,
                                         "max_drawdown": 0.1, "oos_sharpe": 1.2}]}),
                encoding="utf-8",
            )
        captured = []

        def fake_chat_json(messages, **kw):
            self.assertEqual(len(messages), 1)
            self.assertEqual(messages[0]["role"], "user")
            self.assertEqual(kw.get("tier"), "supervisor")
            self.assertEqual(kw.get("reasoning"), "brief")
            captured.append(messages[0]["content"])
            return {
                "regime_notes": ["ok"], "state_observations": ["ok"],
                "overfit_risks": ["ok"], "entry_optimization": ["ok"],
                "recommendations": ["ok"], "actions": [],
            }

        with mock.patch("llm.chat_json", side_effect=fake_chat_json):
            analyze.run({"cycle": 100}, "summary c100")
            analyze.run({"cycle": 101}, "summary c101")

        self.assertEqual(len(captured), 2)
        p0, p1 = captured
        self.assertLess(p0.index("【输出纪律"), p0.index("【Epoch 10 因子评价快照】"))
        self.assertLess(p0.index("【Epoch 10 因子评价快照】"), p0.index("历史摘要:"))
        self.assertIn('State_IC={"a": 0.2, "z": 0.1}', p0)
        self.assertEqual(p0[:p0.index("历史摘要:")], p1[:p1.index("历史摘要:")])


class TestLLMCacheTokensAndLogging(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="llm_usage_")
        self.addCleanup(self.tmp.cleanup)
        self._orig_tu_file = token_usage.FILE
        token_usage.FILE = Path(self.tmp.name) / "token_usage.json"
        self.addCleanup(lambda: setattr(token_usage, "FILE", self._orig_tu_file))

    def test_extract_cache_tokens_and_record_direct_tokens(self):
        self.assertEqual(llm._extract_cache_tokens(None), (0, 0, 0, 0, 0))
        self.assertEqual(llm._extract_cache_tokens("bad"), (0, 0, 0, 0, 0))
        ds = {"prompt_tokens": 1000, "completion_tokens": 50,
              "prompt_cache_hit_tokens": 800, "prompt_cache_miss_tokens": 200,
              "completion_tokens_details": {"reasoning_tokens": 12}}
        self.assertEqual(llm._extract_cache_tokens(ds), (1000, 50, 800, 200, 12))
        glm = {"prompt_tokens": 1200, "completion_tokens": 40,
               "prompt_tokens_details": {"cached_tokens": 900}}
        self.assertEqual(llm._extract_cache_tokens(glm), (1200, 40, 900, 0, 0))

        llm._record_direct_tokens(glm, "glm-5", role="worker")
        tu = json.loads(token_usage.FILE.read_text(encoding="utf-8"))
        self.assertEqual(tu["cache_read"], 900)
        self.assertEqual(tu["input"], 1200)
        self.assertEqual(token_usage.summary()["lifetime"]["cache_read"], 900)
        self.assertIn("worker", llm._stats.get("by_role", {}))

    def test_ark_ok_log_contains_role_and_cache_fields(self):
        payload = {
            "choices": [{"finish_reason": "stop", "message": {"content": "ok"}}],
            "usage": {"prompt_tokens": 500, "completion_tokens": 20, "prompt_cache_hit_tokens": 400},
        }

        class _FakeResp:
            status = 200
            def read(self):
                return json.dumps(payload).encode("utf-8")

        class _FakeConn:
            def request(self, *a, **k):
                pass
            def getresponse(self):
                return _FakeResp()
            def close(self):
                pass

        logged = []
        with mock.patch("config.ARK_KEY", "test-key"), \
             mock.patch("config.ARK_URL", "https://example.invalid/v1/chat/completions"), \
             mock.patch.object(llm, "_acquire_ark_conn", return_value=_FakeConn()), \
             mock.patch.object(llm, "_release_ark_conn"), \
             mock.patch.object(llm, "_log", side_effect=logged.append):
            out = llm._chat_ark([{"role": "user", "content": "hi"}], model="mimo-v2.6-flash", role="worker")
        self.assertEqual(out, "ok")
        ark_ok = [line for line in logged if line.startswith("ARK_OK ")]
        self.assertEqual(len(ark_ok), 1)
        self.assertIn("role=worker", ark_ok[0])
        self.assertIn("in=500 out=20 cache_hit=400", ark_ok[0])


class TestWorkerPipelinePrefixAndProbeOffline(unittest.TestCase):
    def tearDown(self):
        strategy._EPOCH_CACHE.clear()

    def test_worker_pipeline_shared_prefix_and_signature_locks(self):
        sig = inspect.signature(wp._call_worker)
        self.assertEqual(list(sig.parameters.keys()), ["prompt", "model", "timeout", "step_name"])
        for forbidden in ("多因子组合架构师", "精算", "红队"):
            self.assertNotIn(forbidden, wp.SHARED_QUANT_PREFIX)

        captured_prompts = []

        def fake_call_worker(prompt, model, timeout, step_name):
            captured_prompts.append((step_name, prompt))
            if step_name == "AlphaMiner":
                return {"factors": [
                    {"name": "squeeze_breakout_trigger_v1", "family": "volatility", "idea": "squeeze", "suitable_state": "vol_expand"},
                    {"name": "delta_thrust_breakout_v1", "family": "orderflow", "idea": "delta", "suitable_state": "vol_expand"},
                ]}
            return {"combos": []}

        state = {"cycle": 200, "locked_tested_regions": {}, "locked_region_nb_visits": {}}
        with mock.patch.object(wp, "_call_worker", side_effect=fake_call_worker):
            mined = wp._step_mine_features(state, "规则A")
            wp._step_architect_combos(mined, state, "规则A")

        self.assertEqual(len(captured_prompts), 2)
        p_miner = captured_prompts[0][1]
        p_arch = captured_prompts[1][1]
        for forbidden in ("多因子组合架构师", "精算", "红队"):
            self.assertNotIn(forbidden, p_miner)
        for forbidden in ("精算", "红队"):
            self.assertNotIn(forbidden, p_arch)
        split_marker = "规则A"
        self.assertEqual(p_miner[:p_miner.index(split_marker)], p_arch[:p_arch.index(split_marker)])

    def test_probe_llm_cache_offline_mode(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = probe_llm_cache.main(["--offline", "--mock-kind", "both"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("prompt_cache_hit_tokens", out)
        self.assertIn("cached_tokens", out)
        self.assertIn("hit_ratio=", out)
        _, p1, p2 = probe_llm_cache.build_probe_prompts(min_prefix_tokens=1200)
        self.assertGreaterEqual(probe_llm_cache._approx_tokens(os.path.commonprefix([p1, p2])), 1024)


if __name__ == "__main__":
    unittest.main()
