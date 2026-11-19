# -*- coding: utf-8 -*-
"""D-130 契约锁：信号阈值的 tie-break + rotation 的 F1 可度量性。

背景
----
`docs/measurement_chain_20261103.md` §8 实测：因子是离散 {−1,0,1} ⇒ z 高度量子化 ⇒
**249/8000 根 raw 精确等于 ±θ（3.1%）**；这些 bar 上 1e-16 级浮点差会翻向，经 D-026
前向填充放大成 54/8000 bar 的信号差（ΔSharpe≈0.22）。

处理方式（D-130 裁定）：**定契约、不改行为** —— `_signals_from_scores` 的 `>= / <=`
含等号是**唯一合法语义**，用本文件机械锁死；改它等于改搜索面（门禁基线迁移，须独立回归）。

rotation 部分：`run_rotation` 必须输出 `payoff_ratio`，否则 `objective_floor` 的 F1
恒 UNKNOWN，在新门禁 4d（UNKNOWN 一票否决）下整条 rotation 搜索轴会被无声全否。
"""
import inspect
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import factor_combo  # noqa: E402
import rotation  # noqa: E402


class TestSignalTieBreakContract(unittest.TestCase):
    def test_equal_to_threshold_goes_long(self):
        self.assertEqual(factor_combo._signals_from_scores([0.5], 0.5), [1])

    def test_equal_to_negative_threshold_goes_short(self):
        self.assertEqual(factor_combo._signals_from_scores([-0.5], 0.5), [-1])

    def test_just_inside_threshold_is_flat(self):
        just_out = 0.5 - 1e-12
        just_in = 0.5 + 1e-12
        self.assertEqual(factor_combo._signals_from_scores([just_out], 0.5), [0])
        self.assertEqual(factor_combo._signals_from_scores([just_in], 0.5), [1])

    def test_one_ulp_flip_is_the_documented_fragility(self):
        """把「刀口」写成断言：1 ulp 级差异就能翻向——这正是必须锁契约的原因。"""
        self.assertEqual(factor_combo._signals_from_scores([0.5], 0.5), [1])
        self.assertEqual(factor_combo._signals_from_scores([0.5 - 2e-16], 0.5), [0])

    def test_source_keeps_inclusive_comparison(self):
        src = inspect.getsource(factor_combo._signals_from_scores)
        self.assertIn("s >= threshold", src)
        self.assertIn("s <= -threshold", src)
        # 不许被"容差化"重写成 s > threshold（那会改变 3.1% 的 bar）
        self.assertNotIn("s > threshold", src)
        self.assertNotIn("s < -threshold", src)

    def test_docstring_records_the_contract(self):
        doc = factor_combo._signals_from_scores.__doc__ or ""
        self.assertIn("D-130", doc)
        self.assertIn("tie-break", doc)


class TestRotationPayoffMeasurable(unittest.TestCase):
    @staticmethod
    def _closes(n=400, m=10):
        # 造 10 条互不相同的确定性序列（不可用 random，测试要可复现）
        out = {}
        for j in range(m):
            seq = []
            px = 100.0 + j
            for i in range(n):
                px *= 1.0 + 0.001 * ((i * (j + 3)) % 7 - 3)
                seq.append({"ts": i * 86400, "close": "%.8f" % px})
            out["S%d" % j] = seq
        return out

    def test_payoff_ratio_present_and_consistent(self):
        res = rotation.run_rotation(self._closes(), {"top_k": 3, "lookback": 30, "rebal": 7})
        self.assertIn("payoff_ratio", res)
        aw, al = float(res["avg_win"]), float(res["avg_loss"])
        if al:
            self.assertAlmostEqual(res["payoff_ratio"], aw / abs(al), places=3)
        else:
            self.assertEqual(res["payoff_ratio"], 0.0)

    def test_floor_f1_is_measurable(self):
        import objective_floor
        res = rotation.run_rotation(self._closes(), {"top_k": 3, "lookback": 30, "rebal": 7})
        verdict = objective_floor.check(res)
        self.assertNotEqual(verdict["F1"]["status"], "UNKNOWN",
                            "rotation 的 F1 必须可度量（否则被门禁 4d 无声全否）")

    def test_field_window_registered(self):
        import backtest_lib
        self.assertIn("payoff_ratio", backtest_lib.FIELD_WINDOW)


if __name__ == "__main__":
    unittest.main()
