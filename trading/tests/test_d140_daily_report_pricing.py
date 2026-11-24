"""D-140 日报重构与 DeepSeek 官方 API 定价单元测试（纯离线、零外发、零运行区写入）。"""
import json
import logging
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TESTS_DIR = Path(__file__).resolve().parent
TRADING_DIR = TESTS_DIR.parent
AGENT_DIR = TRADING_DIR / "agent"
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

import config        # noqa: E402
import daily_report  # noqa: E402
import llm           # noqa: E402
import state as st   # noqa: E402
import stats         # noqa: E402
import token_usage   # noqa: E402


class TestD140DeepSeekPricing(unittest.TestCase):
    def test_unpriced_models_no_longer_blocks_deepseek_v41_flash(self):
        self.assertNotIn("deepseek-v4.1-flash", stats.UNPRICED_MODELS)
        self.assertEqual(stats.PRICE_TABLE_ASOF, "2026-11-25")
        self.assertIn("api-docs.deepseek.com", stats.PRICE_TABLE_SOURCE)

    def test_deepseek_models_peak_offpeak_and_cache_discount(self):
        for model in ("deepseek-v4.1-flash", "deepseek-flash", "deepseek-v4-flash"):
            res = stats.cost_estimate({
                "by_model": {
                    model: {
                        "calls": 10,
                        "input": 2_000_000,
                        "output": 500_000,
                        "cache_read": 1_000_000,
                    }
                }
            })
            # 1M miss * 0.30 + 1M hit * 0.006 + 0.5M out * 1.20 = 0.906
            self.assertAlmostEqual(res["usd"], 0.906, places=4)
            self.assertAlmostEqual(res["off_peak_usd"], 0.453, places=4)
            self.assertAlmostEqual(res["cache_saved_usd"], 0.294, places=4)
            self.assertEqual(res["cost_status"], "priced")
            self.assertEqual(res["cap_check"], "ok")
            self.assertEqual(res["pricing_basis"], "deepseek_official_api")
            self.assertEqual(res["priced_models"][0]["cache_read"], 1_000_000)
            self.assertAlmostEqual(res["priced_models"][0]["off_peak_usd"], 0.453, places=4)

        pro = stats.cost_estimate({
            "by_model": {
                "deepseek/deepseek-v4-pro": {
                    "calls": 4,
                    "input": 2_000_000,
                    "output": 1_000_000,
                    "cache_read": 1_000_000,
                }
            }
        })
        # 1M miss * 1.32 + 1M hit * 0.044 + 1M out * 3.96 = 5.324
        self.assertAlmostEqual(pro["usd"], 5.324, places=4)
        self.assertAlmostEqual(pro["off_peak_usd"], 2.662, places=4)
        self.assertAlmostEqual(pro["cache_saved_usd"], 1.276, places=4)
        self.assertEqual(pro["cost_status"], "priced")
        self.assertEqual(pro["cap_check"], "ok")
        self.assertEqual(pro["pricing_basis"], "deepseek_official_api")

    def test_mimo_unchanged_without_cache_read(self):
        res = stats.cost_estimate({
            "by_model": {
                "mimo-v2.6-flash": {"input": 1_000_000, "output": 1_000_000, "calls": 1}
            }
        })
        self.assertAlmostEqual(res["usd"], 0.42, places=6)
        self.assertAlmostEqual(res["off_peak_usd"], 0.42, places=6)
        self.assertAlmostEqual(res["cache_saved_usd"], 0.0, places=6)
        self.assertEqual(res["pricing_basis"], "listed_price_table")

    def test_single_model_top_level_cache_read_fallback(self):
        res = stats.cost_estimate({
            "cache_read": 1_000_000,
            "by_model": {
                "deepseek-v4.1-flash": {"calls": 5, "input": 2_000_000, "output": 500_000}
            },
        })
        self.assertAlmostEqual(res["usd"], 0.906, places=4)
        self.assertAlmostEqual(res["off_peak_usd"], 0.453, places=4)
        self.assertAlmostEqual(res["cache_saved_usd"], 0.294, places=4)

        # 多模型时不盲目把顶层 cache_read 重复套用到多个模型
        multi = stats.cost_estimate({
            "cache_read": 1_000_000,
            "by_model": {
                "deepseek-v4.1-flash": {"calls": 1, "input": 1_000_000, "output": 0},
                "deepseek-v4-pro": {"calls": 1, "input": 1_000_000, "output": 0},
            },
        })
        self.assertAlmostEqual(multi["usd"], 1.62, places=4)
        self.assertAlmostEqual(multi["cache_saved_usd"], 0.0, places=4)

    def test_unknown_and_partial_models(self):
        unk = stats.cost_estimate({
            "by_model": {"unknown-model-x": {"calls": 2, "input": 1000, "output": 500}}
        })
        self.assertIsNone(unk["usd"])
        self.assertEqual(unk["cost_status"], "unpriced")
        self.assertEqual(unk["cap_check"], "unknown")
        self.assertIn("unknown-model-x", unk["unknown_models"])

        part = stats.cost_estimate({
            "by_model": {
                "deepseek-v4.1-flash": {"calls": 1, "input": 1_000_000, "output": 0, "cache_read": 0},
                "unknown-model-x": {"calls": 1, "input": 1000, "output": 1000},
            }
        })
        self.assertAlmostEqual(part["usd"], 0.30, places=4)
        self.assertEqual(part["cost_status"], "partial")
        self.assertEqual(part["cap_check"], "unknown")


class TestD140TokenCacheAndInvariant(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d140_tok_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self._orig_tu = token_usage.FILE
        self._orig_state = config.D_STATE
        self._orig_evo = config.D_EVOLUTION
        self._orig_bt = config.D_BACKTESTS
        token_usage.FILE = self.root / "token_usage.json"
        config.D_STATE = self.root
        config.D_EVOLUTION = self.root / "evo"
        config.D_BACKTESTS = self.root / "bt"
        config.D_EVOLUTION.mkdir()
        config.D_BACKTESTS.mkdir()
        self.addCleanup(self._restore)

    def _restore(self):
        token_usage.FILE = self._orig_tu
        config.D_STATE = self._orig_state
        config.D_EVOLUTION = self._orig_evo
        config.D_BACKTESTS = self._orig_bt

    def test_token_usage_per_model_cache_read_and_legacy_compat(self):
        # 模拟旧版 token_usage.json：by_model 与 period.base 均无 cache_read
        legacy = {
            "since": "2026-11-20 00:00:00",
            "calls": 2,
            "unknown_calls": 0,
            "input": 1000,
            "output": 200,
            "reasoning": 0,
            "cache_read": 400,
            "cache_write": 0,
            "by_model": {
                "deepseek-v4.1-flash": {"calls": 2, "input": 1000, "output": 200}
            },
            "period": {
                "key": "2026-11-23",
                "base_ts": 1700000000,
                "base": {
                    "calls": 1, "unknown_calls": 0, "input": 400, "output": 100,
                    "reasoning": 0, "cache_read": 0, "cache_write": 0,
                    "by_model": {"deepseek-v4.1-flash": {"calls": 1, "input": 400, "output": 100}},
                },
            },
        }
        token_usage.FILE.write_text(json.dumps(legacy), encoding="utf-8")

        with mock.patch.object(token_usage, "_period_key", return_value="2026-11-23"):
            cur = token_usage.summary("current")
            self.assertEqual(cur["by_model"]["deepseek-v4.1-flash"]["cache_read"], 0)
            self.assertEqual(cur["lifetime"]["by_model"]["deepseek-v4.1-flash"]["cache_read"], 0)

            token_usage.add(
                calls=1, input_t=1000, output_t=300, reasoning=50,
                cache_read=600, model="deepseek/deepseek-v4.1-flash",
            )
            cur2 = token_usage.summary("current")
            self.assertEqual(cur2["by_model"]["deepseek-v4.1-flash"]["cache_read"], 600)
            self.assertEqual(cur2["lifetime"]["by_model"]["deepseek-v4.1-flash"]["cache_read"], 600)

        # 跨周期滚动后，last_closed 与新 current 均正确保留/清零 per-model cache_read
        with mock.patch.object(token_usage, "_period_key", return_value="2026-11-24"):
            token_usage.add(
                calls=1, input_t=500, output_t=100, cache_read=250,
                model="deepseek-v4-pro",
            )
            closed = token_usage.summary("last_closed")
            self.assertTrue(closed["available"])
            self.assertEqual(closed["by_model"]["deepseek-v4.1-flash"]["cache_read"], 600)
            cur_new = token_usage.summary("current")
            self.assertEqual(cur_new["by_model"]["deepseek-v4-pro"]["cache_read"], 250)

    def test_token_window_invariant_and_collect_cache_hit_pct(self):
        fake_summary = {
            "available": True,
            "calls": 10,
            "input": 2_000_000,
            "output": 500_000,
            "cache_read": 1_000_000,
            "total_tokens": 2_700_000,  # 含 200k reasoning/other
            "since": "2026-11-24 08:00:00",
            "period_end": "2026-11-25 08:00:00",
            "period": "2026-11-24",
            "by_model": {
                "deepseek-v4.1-flash": {
                    "calls": 10,
                    "input": 2_000_000,
                    "output": 500_000,
                    "cache_read": 1_000_000,
                }
            },
        }
        with mock.patch.object(token_usage, "summary", return_value=fake_summary):
            with self.assertLogs(stats.log, level="WARNING") as cm:
                tw = stats.token_window()
        self.assertTrue(any("[TOKEN-INVARIANT]" in m for m in cm.output))
        self.assertEqual(tw["reported_total_tokens"], 2_700_000)
        self.assertEqual(tw["total_tokens"], 2_500_000)
        self.assertEqual(tw["other_tokens"], 200_000)
        self.assertEqual(tw["cache_read"], 1_000_000)
        self.assertEqual(tw["by_model"]["deepseek-v4.1-flash"]["cache_read"], 1_000_000)
        self.assertAlmostEqual(tw["cost"]["usd"], 0.906, places=4)
        self.assertAlmostEqual(tw["cost"]["off_peak_usd"], 0.453, places=4)

        with mock.patch.object(token_usage, "summary", return_value=fake_summary):
            snap = stats.collect({"cycle": 1, "structure_reject": {}})
        cp = snap["cost_period"]
        self.assertEqual(cp["cache_read"], 1_000_000)
        self.assertEqual(cp["cache_hit_pct"], 50.0)

    def test_token_window_invariant_unverified_when_empty_breakdown(self):
        fake_summary = {
            "available": True,
            "calls": 1,
            "input": 0,
            "output": 0,
            "cache_read": 0,
            "total_tokens": 1234,
            "since": "2026-11-24 08:00:00",
            "period_end": "2026-11-25 08:00:00",
            "period": "2026-11-24",
            "by_model": {},
        }
        with mock.patch.object(token_usage, "summary", return_value=fake_summary):
            with self.assertLogs(stats.log, level="WARNING") as cm:
                tw = stats.token_window()
        self.assertTrue(any("[TOKEN-INVARIANT]" in m for m in cm.output))
        self.assertEqual(tw["other_tokens"], 0)
        self.assertEqual(tw["_total_invariant"], "unverified: 无 input/output/by_model 分项")


class TestD140DailyReportPromptAndFallback(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d140_dr_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self._saved = {
            "st": config.D_STATE,
            "sf": st.STATE_FILE,
            "bt": config.D_BACKTESTS,
            "ev": config.D_EVOLUTION,
            "tu": token_usage.FILE,
        }
        config.D_STATE = self.root / "state"
        st.STATE_FILE = config.D_STATE / "state.json"
        config.D_BACKTESTS = self.root / "bt"
        config.D_EVOLUTION = self.root / "evo"
        token_usage.FILE = config.D_STATE / "token_usage.json"
        for d in (config.D_STATE, config.D_BACKTESTS, config.D_EVOLUTION):
            d.mkdir(parents=True, exist_ok=True)
        self.addCleanup(self._restore)

    def _restore(self):
        config.D_STATE = self._saved["st"]
        st.STATE_FILE = self._saved["sf"]
        config.D_BACKTESTS = self._saved["bt"]
        config.D_EVOLUTION = self._saved["ev"]
        token_usage.FILE = self._saved["tu"]

    def test_prompt_removes_5box_template_and_uses_deepseek_pricing(self):
        fake_summary = {
            "available": True,
            "calls": 20,
            "input": 2_000_000,
            "output": 500_000,
            "cache_read": 1_000_000,
            "total_tokens": 2_500_000,
            "since": "2026-11-24 08:00:00",
            "period_end": "2026-11-25 08:00:00",
            "period": "2026-11-24",
            "by_model": {
                "deepseek-v4.1-flash": {
                    "calls": 20, "input": 2_000_000,
                    "output": 500_000, "cache_read": 1_000_000,
                }
            },
        }
        with mock.patch.object(token_usage, "summary", return_value=fake_summary):
            snap = daily_report.get_past_24h_stats({"cycle": 500, "structure_reject": {}})

        captured = {}

        def _fake_chat(msgs, **kw):
            captured["prompt"] = msgs[0]["content"]
            captured["kw"] = kw
            return "昨天原地空转，主要卡在15m换手成本，今天优先压频次；算力峰值$0.91错峰$0.45，比$10月费划算。" * 3

        with mock.patch.object(llm, "chat", side_effect=_fake_chat):
            out = daily_report.generate_ceo_report_text(snap)

        p = captured["prompt"]
        self.assertTrue(out)
        self.assertEqual(captured["kw"].get("reasoning"), "brief")
        self.assertEqual(captured["kw"].get("max_tokens"), 1200)
        self.assertEqual(captured["kw"].get("tier"), "supervisor")

        # 移除僵化五段模板
        for banned in ("早8点·战况速递", "踩坑与否决复盘", "闭门会议与破局决策",
                       "Token算力账本", "今日攻坚计划", "【量化投研早报·CEO汇报】"):
            self.assertNotIn(banned, p)

        # 压缩 JSON（无 indent=2 缩进）
        self.assertNotIn('\n  "A_滚动24h实测"', p)
        self.assertIn('"A_滚动24h实测":{', p)

        # 保留核心口径纪律 + DeepSeek 官方定价与缓存信息
        for required in ("禁止编造", "A_滚动24h实测", "B_终审门真实拒因", "C_历史累计_非24h",
                         "非终审", "历史累计", "DeepSeek 官方 API 定价",
                         "off_peak_usd", "cache_saved_usd", "cache_read", "cache_hit_pct"):
            self.assertIn(required, p)

    def test_fallback_fact_sheet_renders_offpeak_and_safe_when_unpriced(self):
        fake_summary = {
            "available": True,
            "calls": 10,
            "input": 2_000_000,
            "output": 500_000,
            "cache_read": 1_000_000,
            "total_tokens": 2_500_000,
            "since": "2026-11-24 08:00:00",
            "period_end": "2026-11-25 08:00:00",
            "period": "2026-11-24",
            "by_model": {
                "deepseek-v4.1-flash": {
                    "calls": 10, "input": 2_000_000,
                    "output": 500_000, "cache_read": 1_000_000,
                }
            },
        }
        with mock.patch.object(token_usage, "summary", return_value=fake_summary):
            snap = daily_report.get_past_24h_stats({"cycle": 888, "structure_reject": {}})
        with mock.patch.object(llm, "chat", side_effect=RuntimeError("down")):
            fb = daily_report.generate_ceo_report_text(snap)

        self.assertIn("CEO简报", fb)
        self.assertIn("Cycle 888", fb)
        self.assertIn("口径声明", fb)
        self.assertIn("十三段", fb)
        self.assertIn("峰值 $0.906 / 错峰 $0.453", fb)
        self.assertIn("缓存省 $0.294", fb)
        self.assertIn("缓存命中 1,000,000(50.0%)", fb)

        # 未定价时绝不泄露美元符号
        snap_unpriced = daily_report.get_past_24h_stats({"cycle": 889, "structure_reject": {}})
        snap_unpriced["cost_period"]["cost"] = {"usd": None, "off_peak_usd": None}
        with mock.patch.object(llm, "chat", side_effect=RuntimeError("down")):
            fb_unpriced = daily_report.generate_ceo_report_text(snap_unpriced)
        self.assertNotIn("$", fb_unpriced.replace("$0", ""))
        self.assertIn("成本不可估", fb_unpriced)


if __name__ == "__main__":
    unittest.main()
