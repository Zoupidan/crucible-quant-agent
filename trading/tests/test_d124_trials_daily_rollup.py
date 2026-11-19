"""D-124：台账时间列 + **永续日聚合表**（`evolution/trials_daily.json`）。

为什么需要这两件东西（不是"顺手加个字段"）
----------------------------------------
2026-10-17 现查生产：`evolution/trials_ledger.jsonl` 只剩 **cycle 10768~12271 =
2.23 天 / 37,504 行**，而 `_prune()` 的口径是 `MAX_RECORDS=60000 / RETAIN=20000`
⇒ 上限 **1.2~3.6 天**（实测 ~17k 行/天）。用户问"近 30 天产出有没有正收益"时：
  · 台账**没有任何时间列**（只有 `cycle` 与 `source="c<cycle>"`）⇒ 连"这行是哪天的"
    都要靠 `funnel_ledger` 的 cycle→时间映射外推；
  · 30 天窗口里 **76% 的日子在台账里一行明细都没有**（被裁掉了）；
  · 唯一活下来的是 Welford 的 `n/mean/m2` —— **有矩，没有"哪一天"**。
⇒ 「近 30 天」是**结构性不可答**，不是"没记"。

本文件锁两件事：
  A. 新写入的台账行带 `ts`（缺失**跳过**，绝不猜测日期）；
  B. 每批写入时把 (日期 × template × tf) 的计数/极值/和累进一张**永续**聚合表 ——
     它**不随裁剪消失**，因此"近 N 天"从此可答。

判据的方向（D-113/D-116 的教训：方向逐条判读，不能照抄）
  · 聚合是**旁路**：写不动它**不得**阻断台账主链路 ⇒ 失败只降级 + `log.warning`；
  · 但"近 N 天读数变空"是**消费方会当事实用**的输出 ⇒ 失败必须**可见**。
    ⇒ must-fail 用例同时要求「主链路照常」与「有告警」，缺一不算。
"""
import datetime
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "trading" / "agent"
if not AGENT.exists():
    AGENT = ROOT / "agent"

sys.path.insert(0, str(AGENT))
sys.path.insert(0, str(AGENT / "nodes"))

import trials_ledger  # noqa: E402


def _res(sharpe, tf="5m", tpl="sma_cross", sym="BTCUSDT", trades=300,
         excess=None, i=None, **extra):
    r = {"template": tpl, "symbol": sym, "tf": tf, "sharpe": sharpe,
         "trades": trades, "years": 3.25, "ppy": 105192.0}
    if i is not None:
        # ⚠️ 必须给不同参数：台账按 (cycle, key, stage, source) 幂等去重，
        # 而 key 含 params 段 ⇒ 同参数同轮会被判为"重复登记"而丢弃
        # （`key_of` 口径修复见 D-053 附属）。不带 i 的多条会互相遮蔽。
        r["params"] = {"i": i}
    if excess is not None:
        r["excess_sharpe"] = excess
        r["bh_sharpe"] = round(sharpe - excess, 4)
    r.update(extra)
    return r


def _row(day, sharpe, tpl="sma_cross", tf="5m", trades=300, excess=None):
    """手造一条**已落盘形态**的行（用来直接喂 _update_rollup / 造历史日期）。"""
    r = {"cycle": 1, "stage": "backtest", "key": "%s@BTCUSDT@%s:{}" % (tpl, tf),
         "template": tpl, "symbol": "BTCUSDT", "tf": tf, "sharpe": sharpe,
         "excess_sharpe": excess, "bh_sharpe": None, "trades": trades,
         "years": 3.25, "ppy": 105192.0, "turnover_yr": 1.0, "cost_drag": 0.0,
         "discarded": None, "discard_reason": None, "source": "c1",
         "ts": "%sT12:00:00" % day}
    return r


class _Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._env = mock.patch.dict(os.environ, {"DSR_LEDGER_DIR": self._tmp.name})
        self._env.start()
        trials_ledger.reset()

    def tearDown(self):
        try:
            trials_ledger.reset()
        finally:
            self._env.stop()
            self._tmp.cleanup()

    def _rollup(self):
        with open(trials_ledger.rollup_path(), encoding="utf-8") as f:
            return json.load(f)


# ───────────────────────────────────────────────── (A) 时间列
class TestRowTimestamp(_Base):
    def test_rows_carry_parseable_ts(self):
        """(A1) 新行必须带 `ts`，且能被解析成"今天"（本地时区）。"""
        trials_ledger.record_results([_res(1.0)], cycle=1)
        with open(trials_ledger.ledger_path(), encoding="utf-8") as f:
            rows = [json.loads(x) for x in f if x.strip()]
        self.assertEqual(len(rows), 1)
        ts = rows[0].get("ts")
        self.assertTrue(ts, "台账行缺 ts ⇒ 「这行是哪天的」又要靠外推")
        d = datetime.datetime.fromisoformat(ts).date()
        self.assertEqual(d, datetime.date.today(),
                         "ts 不是本地当天：%r（台账按本地时间落盘）" % ts)

    def test_rollup_skips_rows_without_ts_instead_of_guessing(self):
        """(A2) ts 缺失 ⇒ **跳过**，不得回填猜测日期（宁可少记，不可记错）。"""
        bad = _row("2026-01-01", 1.0)
        bad.pop("ts")
        touched, _ = trials_ledger._update_rollup([bad])
        self.assertEqual(touched, 0, "没有 ts 的行被算进了某一天 —— 那是猜测")
        self.assertEqual(self._rollup()["days"], {})

    def test_rollup_skips_malformed_ts(self):
        """(A3) 异形 ts（'2026-1-1' / 空串）同样跳过。"""
        rows = [_row("2026-01-01", 1.0), _row("2026-01-02", 1.0)]
        rows[0]["ts"] = "2026-1-1T00:00:00"
        rows[1]["ts"] = ""
        touched, _ = trials_ledger._update_rollup(rows)
        self.assertEqual(touched, 0)
        self.assertEqual(self._rollup()["days"], {})


# ───────────────────────────────────────────────── (B) 聚合正确性
class TestRollupAccumulates(_Base):
    def test_day_bucket_matches_hand_count(self):
        """(B1) 计数/正数/极值/和与手算一致（聚合量必须可复核）。"""
        trials_ledger.record_results(
            [_res(1.0, i=1), _res(-2.0, i=2), _res(3.5, i=3), _res(0.0, i=4)],
            cycle=7, source="c7")
        day = trials_ledger._now()[:10]
        b = self._rollup()["days"][day]
        self.assertEqual(b["n"], 4)
        self.assertEqual(b["n_sharpe_pos"], 2)          # 1.0 / 3.5（0.0 不算正）
        self.assertAlmostEqual(b["sum_sharpe"], 2.5, places=6)
        self.assertAlmostEqual(b["max_sharpe"], 3.5, places=6)
        self.assertAlmostEqual(b["min_sharpe"], -2.0, places=6)

    def test_by_template_and_tf_buckets(self):
        """(B2) `by` 桶按 template|tf 分格，格子之间不得互相污染。"""
        trials_ledger.record_results(
            [_res(1.0, tpl="factor_rank", tf="5m", i=1),
             _res(2.0, tpl="factor_rank", tf="15m", i=1),
             _res(-1.0, tpl="factor_combo", tf="5m", i=1)], cycle=8)
        day = trials_ledger._now()[:10]
        by = self._rollup()["days"][day]["by"]
        self.assertEqual(by["factor_rank|5m"]["n"], 1)
        self.assertEqual(by["factor_rank|15m"]["max_sharpe"], 2.0)
        self.assertEqual(by["factor_combo|5m"]["n_sharpe_pos"], 0)

    def test_second_batch_accumulates_same_day(self):
        """(B3) 同一天多批 = 累加，不是覆盖。"""
        trials_ledger.record_results([_res(1.0, i=1)], cycle=9)
        trials_ledger.record_results([_res(2.0, i=2), _res(3.0, i=3)], cycle=10)
        day = trials_ledger._now()[:10]
        b = self._rollup()["days"][day]
        self.assertEqual(b["n"], 3)
        self.assertAlmostEqual(b["sum_sharpe"], 6.0, places=6)

    def test_excess_and_trades_coverage_tracked_separately(self):
        """(B4) 基准列是**后补的**：覆盖率必须单独记，否则"没记"会被读成"没赢"。"""
        trials_ledger.record_results(
            [_res(1.0, excess=0.5, i=1), _res(2.0, i=2)],  # 第二条没有 excess
            cycle=11)
        day = trials_ledger._now()[:10]
        b = self._rollup()["days"][day]
        self.assertEqual(b["n"], 2)
        self.assertEqual(b["n_with_baseline"], 1, "带基准的条数必须单独计数")
        self.assertEqual(b["n_excess_pos"], 1)
        self.assertEqual(b["n_trades_pos"], 2)

    def test_zero_trade_rows_are_counted_but_not_as_trades_pos(self):
        """(B5) trades==0 是"未成交"的结构性零，不得混进"有成交"计数。"""
        trials_ledger.record_results([_res(0.0, trades=0, i=1),
                                      _res(1.0, trades=5, i=2)], cycle=12)
        day = trials_ledger._now()[:10]
        self.assertEqual(self._rollup()["days"][day]["n_trades_pos"], 1)


# ───────────────────────────────────────────────── (C) 抗裁剪（本条的全部理由）
class TestRollupSurvivesPruning(_Base):
    def test_rollup_keeps_what_pruning_deletes(self):
        """(C1) **must-fail 用例**：台账被裁光，日聚合仍在。

        这正是 2026-10-17 的现场（37,504 行 = 2.23 天，30 天窗口 76% 空白）。
        若本用例变红 ⇒ 「近 N 天」又回到结构性不可答。
        """
        with mock.patch.object(trials_ledger, "_cfg",
                               side_effect=lambda n, d: {"DSR_LEDGER_MAX_RECORDS": 12,
                                                         "DSR_LEDGER_RETAIN_RECORDS": 5,
                                                         "DSR_LEDGER_ROLLUP_DAYS": 400,
                                                         "FEE_BPS": 1.6}.get(n, d)):
            trials_ledger.record_results([_res(float(i), i=i) for i in range(20)],
                                         cycle=13)
        with open(trials_ledger.ledger_path(), encoding="utf-8") as f:
            kept = [x for x in f if x.strip()]
        self.assertLessEqual(len(kept), 12, "前提不成立：台账没被裁")
        day = trials_ledger._now()[:10]
        self.assertEqual(self._rollup()["days"][day]["n"], 20,
                         "裁掉的明细也必须在日聚合里留下计数 —— 否则本条没有意义")

    def test_rollup_bounded_by_days_keeps_newest(self):
        """(C2) 聚合表按天数有界，且裁的是**最旧**的。"""
        with mock.patch.object(trials_ledger, "_cfg",
                               side_effect=lambda n, d: {"DSR_LEDGER_ROLLUP_DAYS": 2}.get(n, d)):
            trials_ledger._update_rollup([_row("2026-01-01", 1.0)])
            trials_ledger._update_rollup([_row("2026-01-02", 1.0)])
            _, dropped = trials_ledger._update_rollup([_row("2026-01-03", 1.0)])
        days = self._rollup()["days"]
        self.assertEqual(dropped, 1)
        self.assertEqual(sorted(days), ["2026-01-02", "2026-01-03"])


# ───────────────────────────────────────────────── (D) 旁路失败
class TestSidePathFailureIsContained(_Base):
    def test_ledger_survives_rollup_failure_and_warns(self):
        """(D1) **must-fail 用例**：聚合炸了 ⇒ 台账照写、告警必须出现。

        两个方向都要，缺一不算通过：
          ① 主链路不能因为旁路挂掉（台账是 DSR 门禁的输入）；
          ② 失败必须可见 —— 静默失败会让「近 N 天」无声变空。
        """
        with mock.patch.object(trials_ledger, "_update_rollup",
                               side_effect=RuntimeError("boom")):
            with self.assertLogs("trials_ledger", level="WARNING") as cm:
                summary = trials_ledger.record_results([_res(1.0)], cycle=14)
        self.assertEqual(summary["recorded"], 1)
        with open(trials_ledger.ledger_path(), encoding="utf-8") as f:
            self.assertEqual(len([x for x in f if x.strip()]), 1,
                             "旁路失败把台账主链路也带走了")
        self.assertTrue(any("日聚合" in m for m in cm.output),
                        "聚合失败没有任何告警 ⇒ 静默降级：%r" % (cm.output,))

    def test_snapshot_distinguishes_missing_from_corrupt(self):
        """(D2) 三态：不存在（常态）/ 存在但空的（异常）/ 可读，分得开。"""
        s = trials_ledger.rollup_snapshot()
        self.assertFalse(s["available"])
        self.assertIn("不存在", s["reason"])

        with open(trials_ledger.rollup_path(), "w", encoding="utf-8") as f:
            f.write("{ this is not json")
        s = trials_ledger.rollup_snapshot()
        self.assertFalse(s["available"])
        self.assertNotIn("不存在", s["reason"],
                         "损坏被报成「不存在」⇒ 分不出「没有」与「不知道」")

        with open(trials_ledger.rollup_path(), "w", encoding="utf-8") as f:
            json.dump({"version": 1, "days": {}}, f)
        s = trials_ledger.rollup_snapshot()
        self.assertFalse(s["available"])
        self.assertIn("days 桶为空", s["reason"])

    def test_snapshot_returns_requested_window_of_newest_days(self):
        """(D3) `days=N` 取**最新 N 天**。"""
        for d in ("2026-02-01", "2026-02-02", "2026-02-03"):
            trials_ledger._update_rollup([_row(d, 1.0)])
        s = trials_ledger.rollup_snapshot(days=2)
        self.assertTrue(s["available"])
        self.assertEqual(sorted(s["days"]), ["2026-02-02", "2026-02-03"])


# ───────────────────────────────────────────────── (E) 源码文本锁
class TestSourceText(_Base):
    """D-071 家族：docstring/注释说做了、代码没做，是最大的隐性缺陷来源。"""

    def test_row_dict_literally_has_ts(self):
        src = (AGENT / "trials_ledger.py").read_text(encoding="utf-8")
        self.assertIn('"ts": _now(),', src,
                      "台账行没有字面量 ts ⇒ D-124 的(A)半没落地")

    def test_rollup_call_is_wrapped_and_logged(self):
        src = (AGENT / "trials_ledger.py").read_text(encoding="utf-8")
        # D-124 的接线是**单行内容替换**（`:313` 的 `st = _load_stats(); ...`）——
        # 本文件只许末尾追加、不许中间插入（行位锚点约束，见该文件末尾的说明）。
        self.assertIn("; _rollup_update_safe(rows)", src,
                      "record_results 里没有调用日聚合（只看定义不算）")
        i = src.find("def _rollup_update_safe")
        self.assertGreater(i, 0, "找不到旁路封装 _rollup_update_safe")
        window = src[i:i + 900]
        self.assertIn("except Exception", window, "日聚合没被兜住 ⇒ 旁路能拖垮主链路")
        self.assertIn("log.warning", window, "日聚合失败没有可见出口 ⇒ 静默降级")

    def test_module_stays_pure_stdlib(self):
        """D-006：本模块只许标准库（聚合表也不得引入 json 之外的依赖）。"""
        src = (AGENT / "trials_ledger.py").read_text(encoding="utf-8")
        for bad in ("import numpy", "import pandas", "import requests"):
            self.assertNotIn(bad, src)


if __name__ == "__main__":
    unittest.main()
