"""D-124 接线判据：⑨ 试次级「近 N 天」+ ⑩ 产出面**必须真的进 `stats.collect()`**。

为什么本文件存在（D-115 / D-107 的同一课）
------------------------------------------
"装了但没上膛"是本项目复发的形态：digest 写好了、测试也绿，但**日报/告警一个都不读**
⇒ 交付了等于没交付。D-103 的 `llm_health` 就是这么躺了一版，直到 D-107 才接线；
`change_governance` 到 D-118 才有人看。故本文件同时锁三件事：
  ① 栏位存在；② `collect()` 每份 digest **只读一次**（否则摘要与栏不是同一份快照）；
  ③ 口径纪律：**读不到 ≠ 没有**、**不判阈值**、抽样必须自报。

判据方向逐条判读（D-113/D-116 的教训：不能照抄别条的方向）
  · 这是**观测面**：空读数的方向是"被读成没有产出"⇒ 必须 fail-loud + `explain_*`；
  · 它**不是**门禁：不得因为读不到就 fail-closed（那会让日报出不来，是 D-107 踩过的坑）。
"""
import datetime
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "trading" / "agent"
if not AGENT.exists():
    AGENT = ROOT / "agent"

sys.path.insert(0, str(AGENT))
sys.path.insert(0, str(AGENT / "nodes"))

import archive  # noqa: E402
import config  # noqa: E402
import stats  # noqa: E402
import trials_ledger  # noqa: E402

_STATE = {"cycle": 7, "generation": 2, "validated_count": 0,
          "population": [{"template": "factor_combo"}]}


def _row(day, sharpe, tpl="factor_rank", tf="5m", trades=300, excess=None):
    r = {"cycle": 1, "stage": "backtest", "key": "%s@BTCUSDT@%s:{}" % (tpl, tf),
         "template": tpl, "symbol": "BTCUSDT", "tf": tf, "sharpe": sharpe,
         "excess_sharpe": excess, "bh_sharpe": None, "trades": trades,
         "years": 0.57, "ppy": 105192.0, "turnover_yr": 1.0, "cost_drag": 0.0,
         "discarded": None, "discard_reason": None, "source": "c1",
         "ts": "%sT12:00:00" % day}
    return r


class _Fixture(unittest.TestCase):
    """一个自带 evolution/ 与 research_archive/ 的临时世界，绝不触碰真实运行区。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.evo = Path(self._tmp.name) / "evolution"
        self.evo.mkdir(parents=True, exist_ok=True)
        self.arch = Path(self._tmp.name) / "research_archive"
        (self.arch / "snapshots").mkdir(parents=True, exist_ok=True)
        self.deliver = Path(self._tmp.name) / "策略产出"
        self.deliver.mkdir(parents=True, exist_ok=True)
        self._env = mock.patch.dict(os.environ, {"DSR_LEDGER_DIR": str(self.evo)})
        self._env.start()
        self._patches = [
            mock.patch.object(archive, "archive_dir", return_value=self.arch),
            mock.patch.object(config, "D_DELIVER", self.deliver),
        ]
        for p in self._patches:
            p.start()

    def tearDown(self):
        for p in self._patches:
            p.stop()
        self._env.stop()
        self._tmp.cleanup()

    def _snapshot(self, cycle, entries, validated=0):
        snap = {"archived_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "cycle": cycle,
                "counts": {"total": len(entries), "validated": validated,
                           "undeliverable": 0},
                "population": [{"key": k, "status": "candidate", "metrics": m}
                               for k, m in entries]}
        p = self.arch / "snapshots" / ("c%04d.json" % cycle)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False)
        return p

    def _audit(self, recs):
        with open(self.evo / "audit.json", "w", encoding="utf-8") as f:
            json.dump(recs, f, ensure_ascii=False)


# ────────────────────────────────────────────── ⑨ 试次级近 N 天
class TestTrialsDailyDigest(_Fixture):
    def test_aggregates_rollup_into_window_reading(self):
        trials_ledger._update_rollup([_row("2026-03-01", 1.0, excess=0.4),
                                      _row("2026-03-01", -2.0, tf="15m", excess=-1.0),
                                      _row("2026-03-02", 3.0, tpl="factor_combo")])
        d = stats.trials_daily_digest(days=30)
        self.assertTrue(d["available"], d.get("unavailable_reason"))
        self.assertEqual(d["days_covered"], 2)
        self.assertEqual(d["n"], 3)
        self.assertEqual(d["n_sharpe_pos"], 2)
        self.assertAlmostEqual(d["pos_rate_pct"], 66.67, places=2)
        self.assertAlmostEqual(d["mean_sharpe"], 2.0 / 3, places=4)
        self.assertAlmostEqual(d["max_sharpe"], 3.0, places=6)
        self.assertEqual(d["n_with_baseline"], 2)
        self.assertEqual(d["n_excess_pos"], 1)
        self.assertAlmostEqual(d["beat_rate_pct"], 50.0, places=2)
        self.assertIn("2026-03-01", d["window"])

    def test_by_tf_and_template_do_not_mix(self):
        trials_ledger._update_rollup([_row("2026-03-01", 1.0, tpl="factor_rank", tf="5m"),
                                      _row("2026-03-01", -1.0, tpl="sma_cross", tf="4h")])
        d = stats.trials_daily_digest(days=30)
        by_tf = {r["tf"]: r for r in d["by_tf"]}
        self.assertEqual(by_tf["5m"]["n"], 1)
        self.assertEqual(by_tf["4h"]["mean_sharpe"], -1.0)
        by_tpl = {r["template"]: r for r in d["by_template"]}
        self.assertEqual(sorted(by_tpl), ["factor_rank", "sma_cross"])

    def test_missing_table_says_not_recorded_not_not_profitable(self):
        """(must-fail) 没有聚合表时必须说"没记"，**不得**说"没赚钱"。"""
        d = stats.trials_daily_digest(days=30)
        self.assertFalse(d["available"])
        self.assertIn("没记", d["unavailable_reason"])
        note = stats.explain_trials_daily(d)
        self.assertIn("不能", note)
        self.assertIn("没记", note)

    def test_corrupt_table_is_not_reported_as_missing(self):
        with open(self.evo / "trials_daily.json", "w", encoding="utf-8") as f:
            f.write("{not json")
        d = stats.trials_daily_digest(days=30)
        self.assertFalse(d["available"])
        self.assertIn("损坏", d["unavailable_reason"],
                      "损坏必须与「不存在」分开说（D-117：分不出「没有」与「不知道」）")

    def test_missing_table_reason_differs_from_corrupt(self):
        s_missing = trials_ledger.rollup_snapshot()
        with open(self.evo / "trials_daily.json", "w", encoding="utf-8") as f:
            f.write("{not json")
        s_corrupt = trials_ledger.rollup_snapshot()
        self.assertNotEqual(s_missing["reason"], s_corrupt["reason"])

    def test_summary_and_explain_do_not_adjudicate(self):
        trials_ledger._update_rollup([_row("2026-03-01", 1.0)])
        d = stats.trials_daily_digest(days=30)
        note = stats.explain_trials_daily(d)
        self.assertIn("不判", note, "explain_* 必须显式声明不做阈值裁决（§1.2）")
        self.assertTrue(stats.trials_daily_summary(30))


# ────────────────────────────────────────────── ⑩ 产出面
class TestResearchOutputDigest(_Fixture):
    def test_gate_actions_counted_and_windowed(self):
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        self._audit([
            {"action": "reject", "at": "2020-01-01 00:00:00", "key": "old"},
            {"action": "validate", "at": "2020-01-02 00:00:00", "key": "ancient-pass"},
            {"action": "reject", "at": now, "key": "a"},
            {"action": "reject", "at": now, "key": "b"},
            {"action": "inplace_propose", "at": now, "key": "c"},
        ])
        d = stats.research_output_digest(days=30)
        g = d["gate_actions"]
        self.assertTrue(g["available"])
        self.assertEqual(g["n_in_window"], 3)
        self.assertEqual(g["by_action"], {"reject": 2, "inplace_propose": 1})
        self.assertEqual(g["passed"], 0, "窗口外的 validate 不得算进窗口内")
        self.assertIsNone(g["last_validate_at"])

    def test_gate_actions_reports_in_window_validate(self):
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        self._audit([{"action": "validate", "at": now, "key": "x"}])
        g = stats.research_output_digest(days=30)["gate_actions"]
        self.assertEqual(g["passed"], 1)
        self.assertTrue(g["last_validate_at"])

    def test_deliverables_age_and_in_window_flag(self):
        p = self.deliver / "x" / "v1"
        p.mkdir(parents=True)
        f = p / "manifest.json"
        f.write_text("{}", encoding="utf-8")
        old = time.time() - 40 * 86400
        os.utime(str(f), (old, old))
        dl = stats.research_output_digest(days=30)["deliverables"]
        self.assertTrue(dl["available"])
        self.assertEqual(dl["n_files"], 1)
        self.assertFalse(dl["in_window"], "40 天前的交付物不得报成窗口内")

    def test_population_oos_is_sampled_and_says_so(self):
        self._snapshot(1, [("k1", {"oos_sharpe": 3.0, "oos_trades": 100,
                                   "oos_total_return": 0.5}),
                           ("k2", {"oos_sharpe": -1.0, "oos_trades": 50})])
        self._snapshot(2, [("k3", {"oos_sharpe": -2.0, "oos_trades": 50})])
        self._snapshot(3, [("k4", {"oos_sharpe": 0.5, "oos_trades": 10})])
        p = stats.research_output_digest(days=30, max_snapshots=10)["population_oos"]
        self.assertTrue(p["available"])
        self.assertTrue(p["sampled"])
        self.assertEqual(p["n_snapshots_in_window"], 3)
        self.assertEqual(p["cycles_with_positive_oos"], 2)   # cycle1 与 cycle3
        self.assertEqual(p["n_distinct_positive_oos_keys"], 2)
        self.assertEqual(p["cycle_best_oos_sharpe"]["max"], 3.0)
        self.assertEqual(p["n_entries_oos_ret_gt20pct_trades_ge50"], 1)

    def test_max_validated_count_seen_is_reported(self):
        self._snapshot(1, [("k1", {"oos_sharpe": 1.0, "oos_trades": 10})], validated=2)
        p = stats.research_output_digest(days=30)["population_oos"]
        self.assertEqual(p["max_validated_count_seen"], 2,
                         "快照自报的 validated 计数必须被如实读出（不得只报 0）")

    def test_unreadable_blocks_are_named_not_swallowed(self):
        """(must-fail) 三块都读不到 ⇒ explain 必须逐块说"读不到"，不得说"没有"。"""
        with mock.patch.object(archive, "archive_dir",
                               side_effect=RuntimeError("no archive")), \
             mock.patch.object(config, "D_DELIVER", self.deliver), \
             mock.patch("os.walk", side_effect=OSError("io dead")):
            d = stats.research_output_digest(days=30)
        self.assertFalse(d["available"])
        note = stats.explain_research_output(d)
        self.assertTrue(note)
        self.assertIn("读不到", note)

    def test_missing_deliver_dir_is_told_apart_from_empty_dir(self):
        """目录不存在 ≠ 目录是空的（`os.walk` 对不存在的目录静默返回空）。"""
        missing = Path(self._tmp.name) / "nope"
        with mock.patch.object(config, "D_DELIVER", missing):
            d = stats.research_output_digest(days=30)["deliverables"]
        self.assertTrue(d["available"], "目录不存在是**事实**，不是读不到")
        self.assertFalse(d["exists"])
        self.assertIn("不存在", d["reason"])

        d_empty = stats.research_output_digest(days=30)["deliverables"]
        self.assertTrue(d_empty["exists"])
        self.assertEqual(d_empty["n_files"], 0)
        self.assertIn("没有任何文件", d_empty["reason"])

        (self.deliver / "a.txt").write_text("x", encoding="utf-8")
        d2 = stats.research_output_digest(days=30)["deliverables"]
        self.assertTrue(d2["exists"])
        self.assertEqual(d2["n_files"], 1)
        self.assertTrue(d2["in_window"])

    def test_partial_readability_keeps_other_blocks(self):
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        self._audit([{"action": "reject", "at": now, "key": "a"}])
        with mock.patch.object(archive, "archive_dir",
                               side_effect=RuntimeError("no archive")):
            d = stats.research_output_digest(days=30)
        self.assertTrue(d["available"], "一块读不到不该把整栏判成不可用")
        self.assertTrue(d["gate_actions"]["available"])
        self.assertFalse(d["population_oos"]["available"])
        note = stats.explain_research_output(d)
        self.assertIn("读不到", note)

    def test_summary_mentions_pass_count_and_delivery(self):
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        self._audit([{"action": "reject", "at": now, "key": "a"}])
        s = stats.research_output_summary(days=30)
        self.assertIn("validate=0", s)
        self.assertIn("窗口内无交付", s)


# ────────────────────────────────────────────── 接线（本文件的主判据）
class TestCollectWiring(_Fixture):
    _KEYS = ("trials_daily", "trials_daily_summary", "trials_daily_note",
             "research_output", "research_output_summary", "research_output_note")

    def test_collect_exposes_all_six_keys(self):
        trials_ledger._update_rollup([_row("2026-03-01", 1.0)])
        d = stats.collect(_STATE)
        for k in self._KEYS:
            self.assertIn(k, d, "stats.collect() 没有 %r ⇒ digest 仍是死代码" % k)

    def test_collect_reads_each_digest_exactly_once(self):
        """摘要/说明必须复用**同一份** digest，否则两行不是同一时刻的快照。"""
        calls = {"td": 0, "ro": 0}
        real_td, real_ro = stats.trials_daily_digest, stats.research_output_digest

        def _td(*a, **kw):
            calls["td"] += 1
            return real_td(*a, **kw)

        def _ro(*a, **kw):
            calls["ro"] += 1
            return real_ro(*a, **kw)

        with mock.patch.object(stats, "trials_daily_digest", _td), \
             mock.patch.object(stats, "research_output_digest", _ro):
            stats.collect(_STATE)
        self.assertEqual(calls, {"td": 1, "ro": 1},
                         "collect() 重复读了 digest：栏与摘要可能不是同一份快照")

    def test_source_text_passes_digest_to_summary_and_explain(self):
        src = (AGENT / "stats.py").read_text(encoding="utf-8")
        for needle in ("explain_trials_daily(td)", "explain_research_output(ro)",
                       "_summarize_trials_daily(td)",
                       "_summarize_research_output(ro)"):
            self.assertIn(needle, src,
                          "collect() 没有把同一份 digest 传给 %s（零参调用会再读一次）"
                          % needle)

    def test_source_text_declares_new_columns_in_docstring(self):
        """D-071 家族：docstring 自述的栏数必须与实现一致。"""
        src = (AGENT / "stats.py").read_text(encoding="utf-8")
        self.assertIn("| `trials_daily` |", src)
        self.assertIn("| `research_output` |", src)


if __name__ == "__main__":
    unittest.main()
