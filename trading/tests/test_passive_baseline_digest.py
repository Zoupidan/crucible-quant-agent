# -*- coding: utf-8 -*-
"""同窗口「买入持有」对照的观测面：落盘契约 + 摘要口径（2026-10-01）。

对应修法：`trials_ledger.record_results` 补记 `excess_sharpe` / `bh_sharpe`，
`stats.passive_baseline_digest` 成为该口径唯一真源（铁律 10）。

**判据自检是本文件的第一要务**，不是装饰：这套摘要的唯一失败模式是
「把没跑赢说成跑赢」和「把没记说成测过」。两者都不会抛异常、不会红任何
既有测试，只会让日报长期印着一句假话。所以下面每一组都成对给出：

* **必须不通过的一侧**（负超额、空读数、null 列）——若摘要仍然报喜，此测试红；
* **必须通过的一侧**（正超额、覆盖率、逐 tf 分组）——若摘要恒为空，此测试红。

只造合成台账（`DSR_LEDGER_DIR` 指向临时目录），**不读生产数据**。
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))

import stats  # noqa: E402
import trials_ledger  # noqa: E402


def _write(rows):
    """把合成行写进临时台账并返回目录。"""
    d = tempfile.mkdtemp(prefix="bh_baseline_")
    p = os.path.join(d, trials_ledger.LEDGER_FILENAME)
    with open(p, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return d


def _row(excess, tf="5m", symbol="BTCUSDT", sharpe=1.0, bh=None):
    r = {"cycle": 1, "stage": "backtest", "key": "k@%s@%s" % (symbol, tf),
         "template": "factor_combo", "symbol": symbol, "tf": tf,
         "sharpe": sharpe, "trades": 100.0, "years": 1.0, "ppy": 1.0}
    if excess is not _ABSENT:
        r["excess_sharpe"] = excess
    if bh is not None:
        r["bh_sharpe"] = bh
    return r


_ABSENT = object()


class TestLedgerPersistsBaseline(unittest.TestCase):
    """落盘契约——`record_results` 必须真的把对照两列写进台账。"""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="bh_writer_")
        self._old = os.environ.get("DSR_LEDGER_DIR")
        os.environ["DSR_LEDGER_DIR"] = self.d

    def tearDown(self):
        if self._old is None:
            os.environ.pop("DSR_LEDGER_DIR", None)
        else:
            os.environ["DSR_LEDGER_DIR"] = self._old

    def _rows(self):
        p = os.path.join(self.d, trials_ledger.LEDGER_FILENAME)
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8") as f:
            return [json.loads(x) for x in f if x.strip()]

    def test_01_writer_persists_excess_and_bh(self):
        """已知答案：引擎算出的两个数必须**原样落盘**（不能只在内存里算过就扔）。"""
        trials_ledger.record_results(
            [{"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
              "sharpe": 1.4, "excess_sharpe": -0.6, "bh_sharpe": 2.0,
              "trades": 120, "years": 1.0, "ppy": 1.0}],
            cycle=7, stage="backtest", source="t")
        rows = self._rows()
        self.assertTrue(rows, "record_results 没写出任何行")
        r = rows[0]
        self.assertIn("excess_sharpe", r, "excess_sharpe 未落盘（回退=#30 的老缺陷）")
        self.assertIn("bh_sharpe", r, "bh_sharpe 未落盘")
        self.assertAlmostEqual(r["excess_sharpe"], -0.6, places=6)
        self.assertAlmostEqual(r["bh_sharpe"], 2.0, places=6)

    def test_02_excess_is_consistent_with_stored_pair(self):
        """已知答案：`excess = sharpe - bh`，与**同一个 full 窗口**的 sharpe 配对。

        这条钉死「落盘的 excess 不是别的窗口的数」——若哪天有人改存
        `is_excess_sharpe`（IS 窗口），本测试会红。
        """
        trials_ledger.record_results(
            [{"template": "factor_combo", "symbol": "SOLUSDT", "tf": "15m",
              "sharpe": 1.75, "excess_sharpe": 0.25, "bh_sharpe": 1.5,
              "trades": 90, "years": 1.6, "ppy": 1.0}],
            cycle=8, stage="backtest", source="t")
        r = self._rows()[0]
        self.assertAlmostEqual(
            r["sharpe"] - r["bh_sharpe"], r["excess_sharpe"], places=6,
            msg="落盘的 excess_sharpe 与同窗口 sharpe/bh_sharpe 不自洽")

    def test_03_missing_baseline_is_null_not_zero(self):
        """已知答案：引擎没算出基准时写 `None`，**不是 0**。

        写成 0 会被摘要当成「刚好打平」＝ 一次没发生过的胜利。
        """
        trials_ledger.record_results(
            [{"template": "factor_combo", "symbol": "ETHUSDT", "tf": "1h",
              "sharpe": 0.9, "trades": 80, "years": 3.2, "ppy": 1.0}],
            cycle=9, stage="backtest", source="t")
        r = self._rows()[0]
        self.assertIsNone(r.get("excess_sharpe"), "缺基准时必须是 None")
        self.assertIsNone(r.get("bh_sharpe"), "缺基准时必须是 None")

    def test_04_writer_row_count_unchanged(self):
        """守恒守卫：行位锚点仍在原行（见 §9 #34 / D-006）。

        D-124（2026-10-17）：本条**被 D-124 主动打红过一次**——这是设计意图，
        它逼作者在改本文件行数时回来核对行位锚点。核对结论：
          · 正文（1~638 行）**一行未插**，只在 `:311`/`:313`/`:632` 三处做
            **单行内容替换**，那三行不在 `docs/claims_ledger.md` 的任何锚点里；
          · 新增代码 230 行**全部追加在文件末尾**（639~868）
            ⇒ 既有 20+ 条行位锚点（33/64/66/67/182/201/205/265/267/273/298/319/
            450/459/465/471/483/490/509/515/548/561/620/621）的坐标与指纹**逐字不变**，
            既不用改坐标也不用重算链（改坐标=销毁 D-069 链的保证，D-119）。
        ⇒ 故数字 638 → 868，并**补上"追加段真的在末尾"的断言**：只改数字而不检查
          是否真的只追加，这个守卫就退化成一句自述（D-071）。
        """
        src = os.path.join(os.path.dirname(__file__), "..", "agent",
                           "trials_ledger.py")
        with open(src, encoding="utf-8") as f:
            lines = f.read().splitlines()
        self.assertEqual(len(lines), 868,
                         "trials_ledger.py 行数变了，下游行位锚点全部作废")
        self.assertIn('"excess_sharpe": _num(r.get("excess_sharpe"))', lines[264],
                      "第 265 行不再落盘 excess_sharpe（锚点行被挪动或改写）")
        # ---- D-124：只许"末尾追加"，不许"中间插入" ----
        body = "\n".join(lines[:638])
        tail = "\n".join(lines[638:])
        self.assertIn("DAILY_FILENAME", tail,
                      "D-124 的日聚合段不在文件末尾 —— 行位锚点必已漂移")
        self.assertNotIn("DAILY_FILENAME", body,
                         "D-124 的新代码侵入了正文（1~638 行）⇒ 行位锚点会漂移")
        self.assertIn("_stamp_ts(row, _now())", lines[310],
                      "落盘时没有盖 ts（D-124 的时间列没接线）")
        self.assertIn("_rollup_update_safe(rows)", lines[312],
                      "record_results 里没有调用永续日聚合（D-124 没接线）")


class TestDigestKnownAnswers(unittest.TestCase):
    """摘要口径的判据自检：每组都同时给出**必须不通过**与**必须通过**的一侧。"""

    def setUp(self):
        self._old = os.environ.get("DSR_LEDGER_DIR")

    def tearDown(self):
        if self._old is None:
            os.environ.pop("DSR_LEDGER_DIR", None)
        else:
            os.environ["DSR_LEDGER_DIR"] = self._old

    def _digest(self, rows):
        os.environ["DSR_LEDGER_DIR"] = _write(rows)
        return stats.passive_baseline_digest(max_lines=1000)

    # ---------- 必须不通过的一侧 ----------

    def test_10_all_negative_excess_must_not_report_a_win(self):
        """**核心反向用例**：候选全负超额时，摘要绝不能出现任何「跑赢」口径。

        若某天有人把 `beat_rate_pct` 的比较符写反、或把 max 取成绝对值，
        这里会红——而这正是本观测面唯一不可接受的失效。
        """
        d = self._digest([_row(-0.5, sharpe=0.8), _row(-1.0, sharpe=0.3),
                          _row(-2.0, sharpe=-0.4)])
        self.assertTrue(d["available"])
        o = d["overall"]
        self.assertLess(o["max_excess"], 0.0, "全负超额却报出非负的最好成绩")
        self.assertEqual(o["beat_rate_pct"], 0.0, "全负超额却报出非零跑赢比例")
        self.assertAlmostEqual(o["mean_excess"], round(-3.5 / 3, 4), places=3)

    def test_11_absent_column_is_not_a_pass(self):
        """**空读数 ≠ 合格**：没有基线列时必须 `available=False` 并说明「没记」。"""
        d = self._digest([_row(_ABSENT), _row(_ABSENT), _row(_ABSENT)])
        self.assertFalse(d["available"], "无基线列却声称可读")
        self.assertIn("没记", d["unavailable_reason"])
        self.assertEqual(d["n_with_baseline"], 0)
        s = stats.passive_baseline_summary(max_lines=1000)
        self.assertIn("没记", s)
        self.assertNotIn("跑赢比例", s, "空读数却渲染出了跑赢比例")

    def test_12_null_baseline_rows_are_skipped_not_zeroed(self):
        """`excess_sharpe: null` 的历史行必须被**跳过**，不能当 0 混进统计。

        当 0 会把「没记」算成「刚好打平」，mean/median 全被拉低。
        """
        d = self._digest([_row(1.0), _row(None), _row(2.0), _row(None)])
        self.assertTrue(d["available"])
        self.assertEqual(d["n_with_baseline"], 2, "null 行未被排除")
        self.assertEqual(d["n_total"], 4)
        self.assertAlmostEqual(d["overall"]["mean_excess"], 1.5, places=4)

    # ---------- 必须通过的一侧 ----------

    def test_20_all_positive_excess_reports_full_beat_rate(self):
        d = self._digest([_row(0.3), _row(1.2), _row(4.5)])
        o = d["overall"]
        self.assertEqual(o["beat_rate_pct"], 100.0)
        self.assertAlmostEqual(o["max_excess"], 4.5, places=4)
        self.assertAlmostEqual(o["min_excess"], 0.3, places=4)
        self.assertAlmostEqual(o["mean_excess"], 2.0, places=4)

    def test_21_mixed_reports_true_rate(self):
        d = self._digest([_row(1.0), _row(-1.0), _row(0.5), _row(-0.5)])
        self.assertEqual(d["overall"]["beat_rate_pct"], 50.0)
        self.assertAlmostEqual(d["overall"]["max_excess"], 1.0, places=4)
        self.assertAlmostEqual(d["overall"]["median_excess"], 0.5, places=4)

    def test_22_coverage_is_reported(self):
        """覆盖率必须与 n_total/n_with_baseline 自洽（防止拿窗口数冒充全史）。"""
        d = self._digest([_row(1.0), _row(_ABSENT), _row(_ABSENT), _row(-1.0)])
        self.assertEqual(d["n_with_baseline"], 2)
        self.assertEqual(d["n_total"], 4)
        self.assertAlmostEqual(d["coverage_pct"], 50.0, places=3)
        self.assertFalse(d["full_history"], "窗口读数不得标成全史")

    def test_23_by_tf_grouping(self):
        d = self._digest([
            _row(3.0, tf="5m"), _row(0.5, tf="5m"),
            _row(0.1, tf="1h"), _row(-0.2, tf="1h"),
        ])
        tfs = {b["tf"]: b for b in d["by_tf"]}
        self.assertEqual(set(tfs), {"5m", "1h"})
        self.assertAlmostEqual(tfs["5m"]["max_excess"], 3.0, places=4)
        self.assertEqual(tfs["5m"]["beat_rate_pct"], 100.0)
        self.assertEqual(tfs["1h"]["beat_rate_pct"], 50.0)
        self.assertEqual(tfs["5m"]["n"], 2)
        # 按最好超额降序
        self.assertEqual(d["by_tf"][0]["tf"], "5m")

    def test_24_by_symbol_grouping_and_cap(self):
        rows = [_row(0.1 * (i + 1), symbol="S%dUSDT" % i) for i in range(12)]
        d = self._digest(rows)
        self.assertEqual(len(d["by_symbol"]), 8, "by_symbol 应截断到 top8")
        self.assertEqual(d["by_symbol"][0]["name"], "S11USDT")
        self.assertTrue(all("name" in b for b in d["by_symbol"]))

    def test_25_unreadable_ledger_is_reported_not_raised(self):
        """台账路径指向文件而非目录时必须**返回不可用**而不是抛异常。"""
        d = tempfile.mkdtemp(prefix="bh_bad_")
        p = os.path.join(d, trials_ledger.LEDGER_FILENAME)
        with open(p, "w", encoding="utf-8") as f:
            f.write("not json at all\n")
            f.write(json.dumps({"sharpe": 1.0}) + "\n")
        os.environ["DSR_LEDGER_DIR"] = d
        dg = stats.passive_baseline_digest(max_lines=10)
        self.assertFalse(dg["available"])
        self.assertIn("unavailable_reason", dg)


class TestSummaryContract(unittest.TestCase):
    """铁律 10 契约：口径在 stats，消费端只许渲染。"""

    def test_30_public_surface_exists(self):
        for name in ("passive_baseline_digest", "passive_baseline_summary",
                     "explain_passive_baseline"):
            self.assertTrue(callable(getattr(stats, name, None)),
                            "缺公开函数 %s" % name)

    def test_31_summary_is_text_and_declares_window(self):
        os.environ["DSR_LEDGER_DIR"] = _write([_row(1.0), _row(-1.0)])
        s = stats.passive_baseline_summary(max_lines=10)
        self.assertIsInstance(s, str)
        self.assertIn("超额夏普", s)
        self.assertIn("覆盖率", s, "摘要必须自报覆盖率，否则窗口数会被当成全史")
        self.assertIn("跑赢比例", s)

    def test_32_summary_says_not_beaten_when_beaten_is_false(self):
        os.environ["DSR_LEDGER_DIR"] = _write([_row(-0.1), _row(-0.2)])
        s = stats.passive_baseline_summary(max_lines=10)
        self.assertIn("跑赢比例 0.0%", s)
        self.assertIn("−0.100", s.replace("-", "−"))

    def test_33_explain_has_no_verdict(self):
        s = stats.explain_passive_baseline({"unavailable_reason": "台账缺失"})
        self.assertIn("台账缺失", s)
        self.assertNotIn("跑赢比例", s)

    def test_34_explain_no_arg_derives_digest(self):
        """⚠️ 本函数**上线当天**就暴露一个真缺陷：早先 `d=None` 时只做
        `(d or {}).get("unavailable_reason")` ⇒ 无参调用恒输出「原因未给出」。

        **解释函数解释不出原因，等于没解释**——这是它存在的全部意义被架空。
        真机 2026-10-01 一调就看见（本条即那次调用的产物）。
        """
        os.environ["DSR_LEDGER_DIR"] = _write([])      # 空台账 ⇒ available=False
        s = stats.explain_passive_baseline()
        self.assertNotIn("原因未给出", s)
        self.assertIn("没测到", s)

    def test_35_explain_stops_lying_once_coverage_exists(self):
        """**可读时不得自称不可读。**

        本列 2026-10-01 才补记，覆盖从 0 起步。若 explain 只写「不可读」分支，
        台账刚开始记这列、日报就会开始谎报——而那正是本修复要达到的状态。
        （与 `explain_cost_curve` 同一类缺陷，生产当时也在犯。）
        """
        os.environ["DSR_LEDGER_DIR"] = _write([_row(0.4, sharpe=1.0),
                                               _row(-0.2, sharpe=-1.0)])
        d = stats.passive_baseline_digest(max_lines=10)
        self.assertTrue(d["available"], d)
        s = stats.explain_passive_baseline(d)
        self.assertNotIn("不可读", s)
        self.assertNotIn("没测到", s)
        # 覆盖率仍必须与结论一起读（否则一个 0.1% 的覆盖会被读成全史结论）
        self.assertIn("覆盖率", s.replace("coverage", "覆盖率"))

    def test_36_explain_available_branch_has_no_verdict(self):
        """可读分支同样**不得**给阈值裁决（§1.2：不得拿拟合阈值当门禁）。"""
        os.environ["DSR_LEDGER_DIR"] = _write([_row(0.4, sharpe=1.0)])
        s = stats.explain_passive_baseline(stats.passive_baseline_digest(max_lines=10))
        self.assertNotIn("跑赢比例", s)
        self.assertNotIn("判定", s)


if __name__ == "__main__":
    unittest.main()
