# -*- coding: utf-8 -*-
"""P-02 正反控（2026-09-18，验收方 #28 三 派发）：rotation._save 缺 `import os`。

## 现象（P-02，台账 `docs/非方案C_缺陷台账_2026-09-18.md`）
`agent/rotation.py:87/:93/:96` 用 `os.getpid()/os.replace()/os.unlink()` 但模块**没有
`import os`** ⇒ `_save()` 必抛 `NameError`；`fetch_symbol` 冷缓存（<1500 行）路径必经
`_save`，而 `load_universe():110` 的 `except Exception: continue` 把它**静默吞掉**
⇒ 冷缓存标的从轮动宇宙里无声消失（无日志）。

## 本文件两个判据
· 正控：修后（`import os` 在位）冷缓存路径能写盘 + 标的进宇宙（且不触网：_fetch 被 mock）；
· 反控：模拟缺陷（从模块命名空间删掉 `os`）⇒ 必须复现 `NameError`，
  且 `load_universe` 把该标的**静默丢成空宇宙**——证明原缺陷机理（不是造错靶子）。

hermetic：D_DATA 指 temp 目录、_fetch/top_symbols 全 mock，零网络零真实写入。
"""
import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import rotation  # noqa: E402


def _canned(n):
    """OKX history-candles 形状的 n 根已收盘日 bar（confirm 字段 idx8=="1"）。"""
    base = 1_700_000_000_000  # ms
    rows = []
    for i in range(n):
        ts = base + i * 86_400_000
        o = 100.0 + i * 0.01
        rows.append([str(ts), f"{o:.3f}", f"{o * 1.01:.3f}", f"{o * 0.99:.3f}",
                     f"{o * 1.005:.3f}", "1000.0", "1000.0", "100000.0", "1"])
    return rows


class TestRotationSaveOs(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="p02_rotation_")
        self.addCleanup(td.cleanup)
        self.tmp = Path(td.name)
        self._p_ddata = mock.patch.object(rotation, "D_DATA", self.tmp)
        self._p_ddata.start()
        self.addCleanup(self._p_ddata.stop)
        self._p_top = mock.patch.object(rotation, "top_symbols",
                                        return_value=["TESTUSDT"])
        self._p_top.start()
        self.addCleanup(self._p_top.stop)
        self._p_fetch = mock.patch.object(rotation, "_fetch",
                                          return_value={"data": _canned(600)})
        self._p_fetch.start()
        self.addCleanup(self._p_fetch.stop)

    def test_cold_cache_symbol_persists_and_enters_universe(self):
        """正控：修后冷缓存路径（<1500 行缓存）必能写盘且标的进入轮动宇宙。"""
        closes = rotation.load_universe()
        self.assertIn("TESTUSDT", closes, "修后冷缓存标的必须进入宇宙（P-02 主症状）")
        path = self.tmp / "perp" / "1d" / "TESTUSDT.csv"
        self.assertTrue(path.exists(), "修后 _save 必须真实落盘")
        with open(path, newline="", encoding="utf-8") as f:
            n = sum(1 for _ in csv.DictReader(f))
        # 注：load_universe 只收 >=500 行历史的标的，故 fixture 用 600 根而非更小
        self.assertEqual(n, 600, "落盘行数应与 mock 拉取的 600 根一致")

    def test_removing_os_reproduces_nameerror_and_silent_drop(self):
        """反控：从模块命名空间删掉 `os`（= 缺 import 的原状）⇒ NameError + 静默丢标的。

        第一段证明缺陷必现（_save 抛 NameError，不被其 except OSError 捕获）；
        第二段证明原缺陷的**危害机理**：load_universe 的 except Exception 把它吞成
        空宇宙——冷缓存标的无声消失。修复后本用例仍绿（它模拟的是历史缺陷形态）。
        """
        with mock.patch.dict(rotation.__dict__):
            del rotation.os  # noqa: F841  —— 复现"缺 import os"
            with self.assertRaises(NameError):
                rotation.fetch_symbol("TESTUSDT")
            self.assertEqual(rotation.load_universe(), {},
                             "缺 os 时 load_universe 把标的静默丢成空宇宙（P-02 危害机理）")


if __name__ == "__main__":
    unittest.main()
