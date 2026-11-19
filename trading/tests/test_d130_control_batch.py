# -*- coding: utf-8 -*-
"""D-130d 契约锁：control 节点必须**一次批量** execute，而不是每候选各起一个子进程。

真机背景（2026-11-03）：control 原实现对最多 8 个候选**各调用一次** `execute()`，
每次都要新起 python 子进程并重新加载 CSV 行情；一圈 control 实测 60.4s。
现改为合并成一次批量调用（最多 48 条），再按 idx 切片回各候选。

本测试钉住两件事：
  ① `execute` 只被调用 1 次，且 spec 总数 = 各候选邻点之和；
  ② 切片回各候选后，verdict 与逐候选执行时一致（用桩 fitness 固定）。
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import control  # noqa: E402


class TestControlBatch(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="d130d_"))
        self._old_base = control.D_BACKTESTS
        control.D_BACKTESTS = self.tmp
        self._old_exec = control.execute
        self._old_fit = control.population.fitness
        self.calls = []

        def fake_exec(specs, outdir):
            self.calls.append(list(specs))
            return [{"idx": i, "profit_factor": 1.5, "sharpe": 1.0, "total_return": 0.1}
                    for i in range(len(specs))]

        control.execute = fake_exec
        control.population.fitness = lambda r: 1.0

    def tearDown(self):
        control.D_BACKTESTS = self._old_base
        control.execute = self._old_exec
        control.population.fitness = self._old_fit
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_opt(self, cyc, cands):
        d = self.tmp / ("c%03d-opt" % cyc)
        d.mkdir(parents=True, exist_ok=True)
        (d / "optimized.json").write_text(json.dumps(cands), encoding="utf-8")

    def test_single_execute_call_for_all_candidates(self):
        cands = [{"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
                  "params": {"sl": 0.02, "tp": 0.05}, "fitness": 1.0}
                 for _ in range(3)]
        self._write_opt(7, cands)
        out = control.run({"cycle": 7}, {})
        self.assertEqual(len(self.calls), 1, "3 个候选必须合并成 1 次 execute")
        self.assertEqual(len(self.calls[0]), 18, "每个候选 6 个邻点 ⇒ 共 18 条 spec")
        self.assertEqual(len(out["controlled"]), 3)
        self.assertTrue(all(c["verdict"] == "pass" for c in out["controlled"]),
                        out["controlled"])

    def test_insufficient_candidate_does_not_block_batch(self):
        cands = [
            {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
             "params": {"sl": 0.02}, "fitness": 1.0},
            # 无可扰动的数值叶子 ⇒ insufficient，但它不应阻断其它候选的批量执行
            {"template": "factor_combo", "symbol": "ETHUSDT", "tf": "5m",
             "params": {}, "fitness": 1.0},
        ]
        self._write_opt(8, cands)
        out = control.run({"cycle": 8}, {})
        self.assertEqual(len(self.calls), 1)
        verdicts = [c["verdict"] for c in out["controlled"]]
        self.assertIn("insufficient", verdicts, verdicts)
        self.assertIn("pass", verdicts, verdicts)


if __name__ == "__main__":
    unittest.main()
