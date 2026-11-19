# -*- coding: utf-8 -*-
"""D-083 机械锁：资金费率因子 `funding_crowding`。

锁住三件**真实可能发生**的失效：

  ① **前视**（最要紧）。资金费率 8h 结算一次、K 线更密，若取值用「>= bar_ts」或
     干脆向后填充，就会把当期/未来费率泄漏给当期 bar。锁法是**可执行的前视注入**：
     篡改 t >= T 的全部费率，断言 t < T 的输出**逐位不变**。
     ★反向对照：同时断言被篡改段**确实变了** —— 否则「什么都没变」会被误当成「无前视」，
       这是本仓反复被咬的形态（判据对问题无效）。
  ② **静默补零**。`funding_rate=0` 是真实的中性值，冒充「缺失」会让因子看起来正常。
     覆盖率不足必须 raise，不得用 0 填。
  ③ **拿不到标的**。K 线 rows 里没有 `symbol` 键（实测行键
     close/high/low/open/taker_buy/ts/volume），因子必须靠调用方注入 `_symbol`，
     缺失即诚实失败，**绝不猜标的**（猜错就会读另一个标的的资金费率，且不报错）。

反向测试要求：把 `lag_periods` 的滞后去掉（改成 `t` 而非 `t - lag*28800`），
第 ① 条必须转红。
"""
import bisect
import csv
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import factor_combo as fc   # noqa: E402
import params               # noqa: E402

PERIOD = 8 * 3600
T0 = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
PRE = 24          # 资金费率比 bar 早 24 个结算周期（生产实况：funding 2019 起、bar 2021-09 起）


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M+00:00")


class _Fixture(unittest.TestCase):
    """在临时目录里造 funding 序列与 1h bar，猴补丁 `_funding_dir`。"""

    N_BARS = 48
    CUT = 32          # 前视注入的分界：篡改 t >= T0+CUT 的全部费率

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d083_")
        self.fdir = os.path.join(self.tmp, "funding")
        os.makedirs(self.fdir, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.tpre = T0 - dt.timedelta(hours=8 * PRE)
        self.bars = [{"ts": _iso(T0 + dt.timedelta(hours=i)), "close": 100.0}
                     for i in range(self.N_BARS)]
        self._write_funding()
        fc._FUNDING_CACHE.clear()
        self._orig_dir = fc._funding_dir
        fc._funding_dir = lambda: self.fdir
        self.addCleanup(self._restore)

    def _restore(self):
        fc._funding_dir = self._orig_dir
        fc._FUNDING_CACHE.clear()

    def _write_funding(self, tamper_from=None):
        rows = []
        for i in range(PRE + 9):
            t = self.tpre + dt.timedelta(hours=8 * i)
            rate = 0.001 * (i + 1)
            if tamper_from is not None and t >= tamper_from:
                rate = 0.9                       # 极端值，便于观察是否泄漏
            rows.append({"ts": _iso(t), "funding_rate": rate})
        with open(os.path.join(self.fdir, "AAAUSDT.csv"), "w", newline="",
                  encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["ts", "funding_rate"])
            w.writeheader()
            w.writerows(rows)
        fc._FUNDING_CACHE.clear()
        return rows

    def _run(self, lag=1, sym="AAAUSDT", rows=None):
        r = self.bars if rows is None else rows
        return fc.funding_crowding([b["close"] for b in r],
                                   {"_symbol": sym, "lag_periods": lag}, rows=r)


class TestFundingCausality(_Fixture):

    def test_output_length_matches_bars(self):
        self.assertEqual(len(self._run()), self.N_BARS,
                         "因子输出长度必须 == bar 数（factor_combo 对长度不符是诚实失败）")

    def test_every_bar_matches_hand_computed_causal_value(self):
        """逐根独立复算，**不复用被测代码的任何逻辑**（否则是自证）。"""
        rows = self._write_funding()
        fts = [int(dt.datetime.fromisoformat(r["ts"]).timestamp()) for r in rows]
        rates = [float(r["funding_rate"]) for r in rows]
        got = self._run(lag=1)
        bad = []
        for i, b in enumerate(self.bars):
            t = int(dt.datetime.fromisoformat(b["ts"]).timestamp())
            j = bisect.bisect_right(fts, t - PERIOD) - 1
            want = rates[j] if j >= 0 else 0.0
            if abs(got[i] - want) > 1e-12:
                bad.append((i, got[i], want))
        self.assertEqual(bad, [], "以下 bar 的取值不等于「严格早于 t-8h 的最近一笔」：%s" % bad[:5])

    def test_larger_lag_never_uses_newer_information(self):
        """lag 越大 ⇒ 可用信息越少 ⇒ 取值只能来自更早的记录。"""
        one = self._run(lag=1)
        six = self._run(lag=6)
        self.assertEqual(len(one), len(six))
        # lag=1 与 lag=6 在 48 根窗口内通常不同；若完全相同则说明 lag 参数没生效
        changed = sum(1 for a, b in zip(one, six) if abs(a - b) > 1e-12)
        self.assertGreater(changed, 0, "lag_periods 改了但输出毫无变化 ⇒ 参数没生效")


class TestFundingNoLookahead(_Fixture):
    """★可执行的前视证明。"""

    def test_tampering_future_leaves_past_bit_identical(self):
        base = self._run(lag=1)
        self._write_funding(tamper_from=T0 + dt.timedelta(hours=self.CUT))
        after = self._run(lag=1)
        self.assertEqual(base[:self.CUT], after[:self.CUT],
                         "篡改 t>=%dh 的费率后，前 %d 根输出发生了变化 ⇒ **存在前视**"
                         % (self.CUT, self.CUT))
        # ★反向对照：被篡改段必须真的变了，否则上面那条可能是「什么都没发生」
        self.assertNotEqual(base[self.CUT:], after[self.CUT:],
                            "被篡改段输出未变 ⇒ 前视检验是空操作，判据对问题无效")

    def test_backward_fill_would_fail_this(self):
        """反向对照：若实现改成「向后填充」（取 ts >= t 的最近一笔），本文件必红。
        这里显式确认后向取值确实与前向不同 —— 证明两条路径可区分。"""
        rows = self._write_funding()
        fts = [int(dt.datetime.fromisoformat(r["ts"]).timestamp()) for r in rows]
        rates = [float(r["funding_rate"]) for r in rows]
        i = 20
        t = int(dt.datetime.fromisoformat(self.bars[i]["ts"]).timestamp())
        fwd = rates[max(0, bisect.bisect_right(fts, t - PERIOD) - 1)]
        j = bisect.bisect_left(fts, t)
        bwd = rates[j] if j < len(rates) else rates[-1]
        self.assertNotAlmostEqual(fwd, bwd, places=9,
                                  msg="前向与后向取值相同 ⇒ 两者不可区分，"
                                      "前视检验失去鉴别力")


class TestFundingHonestFailure(_Fixture):

    def test_missing_symbol_raises(self):
        with self.assertRaises(ValueError) as cm:
            fc.funding_crowding([1.0] * 5, {}, rows=self.bars[:5])
        self.assertIn("_symbol", str(cm.exception))

    def test_missing_funding_file_raises(self):
        with self.assertRaises(ValueError):
            fc.funding_crowding([1.0] * 5, {"_symbol": "NOSUCH"}, rows=self.bars[:5])

    def test_missing_rows_raises(self):
        with self.assertRaises(ValueError):
            fc.funding_crowding([1.0] * 5, {"_symbol": "AAAUSDT"}, rows=None)

    def test_insufficient_coverage_raises_rather_than_zero_fill(self):
        """★覆盖率不足必须 raise —— 绝不用 0 冒充缺失（0 是真实的中性费率值）。"""
        far = [{"ts": _iso(T0 - dt.timedelta(days=30) + dt.timedelta(hours=i)), "close": 1.0}
               for i in range(10)]
        with self.assertRaises(ValueError) as cm:
            fc.funding_crowding([1.0] * 10, {"_symbol": "AAAUSDT"}, rows=far)
        self.assertIn("90", str(cm.exception),
                      "报错必须说明覆盖率阈值，否则改阈值时无人知道判据是什么")


class TestFundingRegistration(unittest.TestCase):

    def test_registered_in_loader(self):
        self.assertIsNotNone(fc._load_factor_function("funding_crowding"),
                             "未注册 ⇒ compute_factor_series 会抛 Unknown factor")

    def test_does_not_require_ohlcv(self):
        fn = fc._load_factor_function("funding_crowding")
        self.assertEqual(
            fc._factor_needs(fn), 2,
            "只需 rows + closes，不该要求 OHLCV（否则会触发"
            "「需要真实 high/low/volume」的诚实失败）")

    def test_declared_in_params(self):
        self.assertIn("funding_crowding", params.COMBO_COMPONENTS)
        self.assertIn("funding_crowding", params.BOUNDS)
        self.assertEqual(params.BOUNDS["funding_crowding"],
                         [("lag_periods", 1, 6, True)])

    def test_single_searchable_param_by_design(self):
        """★刻意只给 1 个可搜索参数。

        理由（宪法 D-083）：新增可搜索维度会抬高
        `expected_max_sr = σ·√(2 ln N)`。本因子的价值在**它被接进来**，
        不在它的超参被搜得更细。若日后有人给它加参数，必须同时说明
        为什么这次值得抬高及格线 —— 否则就是无意识的 N 膨胀。
        """
        self.assertEqual(len(params.BOUNDS["funding_crowding"]), 1,
                         "BOUNDS 里的可搜索参数超过 1 个 ⇒ N 被抬高，"
                         "必须在提交里写明为什么值得")


if __name__ == "__main__":
    unittest.main(verbosity=2)
