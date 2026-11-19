# -*- coding: utf-8 -*-
"""AUDIT-M5 / T10 判据（AUDIT_DEFECTS_LOG.md M-5，2026-11-11）。

闭合 audit_lookahead 的三个覆盖盲区（测试闭合，不改禁区文件）：
(a) 主链 fapi 拉取丢弃"进行中 bar"；
(b) `_load_cache_tail(p, W)` ≡ `_load_cache(p)[-W:]` 逐元素（docstring 断言变机械锁）；
(c) 内建因子族 rolling_zscore / rolling_rank 前缀因果一致性
    （输出[i] 只依赖 vals[:i+1]，全量 vs 截尾输入前缀逐位相等）。
"""
import csv
import os
import sys
import tempfile
import time
import unittest
import unittest.mock as mock
import pathlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for _p in (AGENT, os.path.join(AGENT, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import data as data_mod  # noqa: E402
from factor_combo import rolling_rank, rolling_zscore  # noqa: E402


class T10FapiDropsForming(unittest.TestCase):
    def test_fapi_last_bar_closed(self):
        tf = "5m"
        tf_ms = 5 * 60 * 1000
        now = int(time.time() * 1000)
        closed_open = now - 2 * tf_ms
        forming_open = now - tf_ms // 2

        def kline(o):
            return [o, "1", "1", "1", "1", "1", o + tf_ms - 1, "0", "0", "1"]

        with mock.patch.object(data_mod, "_fetch_json",
                               return_value=[kline(closed_open), kline(forming_open)]):
            rows = data_mod._binance_fapi_tf("BTCUSDT", tf,
                                             (now - 10 * tf_ms) // 1000, max_pages=1)
        self.assertTrue(rows)
        self.assertLessEqual(data_mod._epoch(rows[-1]["ts"]) * 1000 + tf_ms, now)


class T10CacheTailEquivalence(unittest.TestCase):
    def test_tail_equals_full_suffix(self):
        p = pathlib.Path(tempfile.mkdtemp(prefix="m5_")) / "BTCUSDT.csv"
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=data_mod._CACHE_FIELDS)
            w.writeheader()
            for i in range(137):
                w.writerow({"ts": data_mod._iso(1700000000 + i * 300, "5m"),
                            "open": 1, "high": 1, "low": 1, "close": 1,
                            "volume": 1, "taker_buy": ""})
        full = data_mod._load_cache(p)
        tail, total = data_mod._load_cache_tail(p, 40)
        self.assertEqual(total, 137)
        self.assertEqual(len(full), 137)
        self.assertEqual(tail, full[-40:])


class T10RollingCausal(unittest.TestCase):
    @staticmethod
    def _vals(n=120):
        return [((i * 37) % 23) / 7.0 - 1.5 for i in range(n)]

    def test_zscore_prefix_causal(self):
        vals = self._vals()
        full = rolling_zscore(vals, 20)
        for k in (20, 37, 64, len(vals) - 1):
            part = rolling_zscore(vals[:k + 1], 20)
            self.assertEqual(part[k], full[k],
                             f"rolling_zscore 输出[{k}] 依赖了未来数据")

    def test_rank_prefix_causal(self):
        vals = self._vals()
        full = rolling_rank(vals, 20)
        for k in (20, 37, 64, len(vals) - 1):
            part = rolling_rank(vals[:k + 1], 20)
            self.assertEqual(part[k], full[k],
                             f"rolling_rank 输出[{k}] 依赖了未来数据")


if __name__ == "__main__":
    unittest.main()
