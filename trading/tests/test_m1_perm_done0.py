# -*- coding: utf-8 -*-
"""AUDIT-M1 判据（AUDIT_DEFECTS_LOG.md M-1，2026-11-11）。

置换检验 `permutation_pvalue` 的 done=0（k 次全部异常）路径必须 **fail-closed
返回 1.0**——旧实现 `hit/max(done,1)` 返回 0.0，门禁 `p>p_th⇒reject` 把 0.0
当"零假设最强通过"（fail-open 空操作）。同时钉死 done>0 路径与旧实现逐位
一致（hit/done），证明本修复不迁移正常路径行为。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for _p in (AGENT, os.path.join(AGENT, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import backtest_lib  # noqa: E402


def _rows(n=60):
    return [{"ts": "2026-01-01 00:00", "open": 1.0 + i * 0.001, "close": 1.1,
             "high": 1.2, "low": 0.9, "volume": 1.0} for i in range(n)]


class TestM1PermDone0(unittest.TestCase):
    def setUp(self):
        self._orig = backtest_lib.run_backtest

    def tearDown(self):
        backtest_lib.run_backtest = self._orig

    def test_done0_fail_closed_returns_1(self):
        """全部置换异常（done=0）⇒ p=1.0（门禁按"不显著"拒绝，fail-closed）。"""
        def boom(rows, spec):
            raise ValueError("rows 缺 volume 列")
        backtest_lib.run_backtest = boom
        p = backtest_lib.permutation_pvalue(_rows(), {"k": 1}, 0.5, k=3, block=5, seed=7)
        self.assertEqual(p, 1.0)

    def test_done_positive_hit_all_is_1(self):
        """done>0 且全 hit ⇒ p=1.0（与旧实现 hit/done 逐位一致）。"""
        backtest_lib.run_backtest = lambda rows, spec: {"sharpe": 0.0}
        p = backtest_lib.permutation_pvalue(_rows(), {"k": 1}, -1.0, k=4, block=5, seed=7)
        self.assertEqual(p, 1.0)

    def test_done_positive_hit_none_is_0(self):
        """done>0 且零 hit ⇒ p=0.0（观测 sharpe 极显著，正常放行路径，行为不变）。"""
        backtest_lib.run_backtest = lambda rows, spec: {"sharpe": 0.0}
        p = backtest_lib.permutation_pvalue(_rows(), {"k": 1}, 1.0, k=4, block=5, seed=7)
        self.assertEqual(p, 0.0)


if __name__ == "__main__":
    unittest.main()
