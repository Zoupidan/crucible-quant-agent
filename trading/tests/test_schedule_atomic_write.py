# -*- coding: utf-8 -*-
"""排程原子写测试（#43·二，2026-09-19）：build_universe_schedule._write_schedule_atomic。

锁定两个方向：
  · **正控**：原子写产物完整可解析、内容与传入对象一致；
  · **注入红**：json.dump 中途抛（模拟磁盘写满/崩溃）⇒ 异常上抛 + **旧文件仍完整可
    解析**（不是断言"没报错"）+ 无 .tmp 残留 —— 这正是旧非原子写会留下半截 JSON 的
    失败模式（PIT 下 universe_regen.py:153 会因此响亮 fail 停在硬期限上）。

纯标准库 + unittest.mock；只写 temp 目录（闸门 15 口径：零真实目录写入、零网络）。
"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # = trading/

# build_universe_schedule.py 当前在 <repo>/scripts/（= trading 上一级）；U6 回流后落位
# <repo>/trading/scripts/（#40 二③ 裁定）。两处都试，保证回流后本测试仍可用。
for _d in (os.path.join(ROOT, os.pardir, "scripts"), os.path.join(ROOT, "scripts")):
    _d = os.path.normpath(_d)
    if os.path.isfile(os.path.join(_d, "build_universe_schedule.py")) and _d not in sys.path:
        sys.path.insert(0, _d)

import build_universe_schedule as builder  # noqa: E402


class TestScheduleAtomicWrite(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="sched_atomic_")
        self.addCleanup(td.cleanup)
        self.tmp = td.name
        self.out = os.path.join(self.tmp, "universe_schedule.json")

    @staticmethod
    def _sched():
        return {"generated_at": "2026-09-19T00:00:00+00:00", "source": "test",
                "pool_size": 2, "rebalances": 1,
                "buckets": [{"t0": "2026-01-01T00:00:00Z", "t1": "2026-02-01T00:00:00Z",
                             "as_of": "2025-12-31T00:00:00Z",
                             "max_bar_ts": "2025-12-30T00:00:00Z",
                             "symbols": ["BTCUSDT"], "qualified": ["BTCUSDT"],
                             "rank": []}]}

    def test_write_then_parse_ok(self):
        """正控：原子写产物完整可解析、内容一致、无 .tmp 残留。"""
        s = self._sched()
        builder._write_schedule_atomic(s, self.out)
        with open(self.out, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        self.assertEqual(loaded, s)
        leftovers = [f for f in os.listdir(self.tmp) if f.endswith(".tmp")]
        self.assertEqual(leftovers, [], "成功路径不得留 .tmp 残留")

    def test_injected_red_old_file_survives(self):
        """注入红：json.dump 中途抛 ⇒ 异常上抛、**旧文件仍完整可解析**、无 .tmp 残留。"""
        old = self._sched()
        with open(self.out, "w", encoding="utf-8") as f:
            json.dump(old, f)
        with open(self.out, "rb") as f:
            before_bytes = f.read()

        def _boom(*a, **k):
            raise RuntimeError("模拟磁盘写满：dump 中途崩溃")

        with mock.patch.object(builder.json, "dump", side_effect=_boom), \
                self.assertRaises(RuntimeError):
            builder._write_schedule_atomic({"buckets": []}, self.out)

        with open(self.out, "rb") as f:
            self.assertEqual(f.read(), before_bytes, "旧产物字节必须原封不动")
        with open(self.out, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f), old, "旧产物必须仍完整可解析")
        leftovers = [f for f in os.listdir(self.tmp) if f.endswith(".tmp")]
        self.assertEqual(leftovers, [], "失败路径必须清理 .tmp 残留")

    def test_injected_red_no_preexisting_file(self):
        """注入红（无旧文件）：dump 抛 ⇒ 目标文件不得被创建出半截内容。"""
        def _boom(*a, **k):
            raise RuntimeError("mid-dump crash")

        with mock.patch.object(builder.json, "dump", side_effect=_boom), \
                self.assertRaises(RuntimeError):
            builder._write_schedule_atomic({"buckets": []}, self.out)
        self.assertFalse(os.path.exists(self.out),
                         "目标文件不得以半截形态存在")
        leftovers = [f for f in os.listdir(self.tmp) if f.endswith(".tmp")]
        self.assertEqual(leftovers, [])


if __name__ == "__main__":
    unittest.main()
