# -*- coding: utf-8 -*-
"""AUDIT-M2 判据（AUDIT_DEFECTS_LOG.md M-2，2026-11-11）。

未收盘 bar 丢弃判据必须**单一实现** `_drop_unclosed`，主链 crypto /
现货旁路 get_spot_bars / flow 旁路 get_flow_series 三处共用——
兄弟函数复制判据已被实证必然漂移（spot/flow 两处漏同步即审计缺陷）。
并构造含"进行中 bar"的响应钉死三处行为。
"""
import inspect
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


class TestM2SingleImpl(unittest.TestCase):
    def test_single_impl_three_call_sites(self):
        """判据只能有一份实现：定义 1 处 + 调用 3 处（主链/spot/flow）。"""
        src = inspect.getsource(data_mod)
        self.assertIn("def _drop_unclosed", src)
        calls = src.count("_drop_unclosed(") - 1  # 定义行本身含 "("，扣除
        self.assertEqual(calls, 3, "主链 + get_spot_bars + get_flow_series 应各 1 个调用点")


class TestM2DropUnclosed(unittest.TestCase):
    def test_drop_forming_bar(self):
        tf = "5m"
        tf_ms = 5 * 60 * 1000
        now = int(time.time() * 1000)
        closed_open = now - 2 * tf_ms
        forming_open = now - tf_ms // 2
        rows = [{"ts": data_mod._iso(o / 1000.0, tf), "open": 1.0, "close": 1.0,
                 "high": 1.0, "low": 1.0, "volume": 1.0}
                for o in (closed_open, forming_open)]
        out = data_mod._drop_unclosed(rows, tf, now)
        self.assertEqual([r["ts"] for r in out], [rows[0]["ts"]])

    def test_all_closed_untouched(self):
        tf = "1h"
        tf_ms = 60 * 60 * 1000
        now = int(time.time() * 1000)
        rows = [{"ts": data_mod._iso((now - (i + 2) * tf_ms) / 1000.0, tf),
                 "open": 1.0, "close": 1.0, "high": 1.0, "low": 1.0, "volume": 1.0}
                for i in range(3)]
        self.assertEqual(len(data_mod._drop_unclosed(rows, tf, now)), 3)


class TestM2BypassPaths(unittest.TestCase):
    """集成：mock 上游响应含"进行中 bar"，验证两个旁路保存前已丢弃。
    D_DATA 指向临时目录 ⇒ 零真实运行态写入。"""

    def setUp(self):
        self._tmp = pathlib.Path(tempfile.mkdtemp(prefix="m2_"))
        self._now = int(time.time() * 1000)
        self._closed = self._now - 2 * 3600 * 1000
        self._forming = self._now - 1800 * 1000
        patcher = mock.patch.object(data_mod, "D_DATA", self._tmp)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_spot_path_drops_forming(self):
        klines = [[self._closed, "1", "1", "1", "1", "1", self._closed + 3599999, "0"],
                  [self._forming, "1", "1", "1", "1", "1", self._forming + 3599999, "0"]]
        with mock.patch.object(data_mod, "_fetch_json", return_value=klines):
            rows = data_mod.get_spot_bars("BTCUSDT", tf="1h", max_pages=1)
        self.assertEqual(len(rows), 1)
        self.assertLessEqual(data_mod._epoch(rows[-1]["ts"]) * 1000 + 3600 * 1000, self._now)

    def test_flow_path_drops_forming(self):
        recs = [{"timestamp": str(self._closed), "sumOpenInterest": "1", "sumOpenInterestValue": "1"},
                {"timestamp": str(self._forming), "sumOpenInterest": "1", "sumOpenInterestValue": "1"}]
        with mock.patch.object(data_mod, "_fetch_json", return_value=recs):
            rows = data_mod.get_flow_series("BTCUSDT", "oi", tf="1h", max_pages=1)
        self.assertEqual(len(rows), 1)
        self.assertLessEqual(data_mod._epoch(rows[-1]["ts"]) * 1000 + 3600 * 1000, self._now)


if __name__ == "__main__":
    unittest.main()
