# -*- coding: utf-8 -*-
"""lifespan_window 红绿鉴别测试（D-056 口径真源，2026-09-22）。

锚点全部来自 docs/调研_策略寿命窗口_2026-09-22.md 的已验证档数字：
Lo(2002) SE 表（§2.4）、Wilson CI（§2.1）、单笔口径 SE（§2.6）、
期望样本量表（§2.5）、频率→窗口反推（§5）。断言即口径锁——
阈值/窗口常量被改动时本文件必须红。
"""
import math
import os
import sys
import unittest

_AGENT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent")
if _AGENT not in sys.path:
    sys.path.insert(0, _AGENT)

import lifespan_window as lw  # noqa: E402


class TestSeSharpeAnchors(unittest.TestCase):
    """Lo(2002) 标准误表复现（调研 §2.4）。"""

    def test_one_year_monthly_sr1(self):
        self.assertAlmostEqual(lw.se_sharpe_ann(1.0, 1.0, 12), 1.021, delta=0.01)

    def test_five_years_monthly_sr1(self):
        self.assertAlmostEqual(lw.se_sharpe_ann(1.0, 5.0, 12), 0.456, delta=0.01)

    def test_one_year_daily_sr2(self):
        # 日频几乎救不了时长（T1）：SE≈1.004 vs 月频 1.021，同量级
        self.assertAlmostEqual(lw.se_sharpe_ann(2.0, 1.0, 252), 1.004, delta=0.01)

    def test_frequency_cannot_beat_length(self):
        self.assertGreater(
            lw.se_sharpe_ann(1.0, 1.0, 12),
            lw.se_sharpe_ann(1.0, 1.0, 252) * 1.0,  # 仅差 (1+..) 项
        )
        # 但两者的量级差 <3%：一年就是一年
        ratio = lw.se_sharpe_ann(1.0, 1.0, 12) / lw.se_sharpe_ann(1.0, 1.0, 252)
        self.assertLess(ratio, 1.05)

    def test_invalid_years_fail_loud(self):
        with self.assertRaises(ValueError):
            lw.se_sharpe_ann(1.0, 0)
        with self.assertRaises(ValueError):
            lw.se_sharpe_ann(1.0, 1.0, 0)


class TestTradeSharpe(unittest.TestCase):
    """单笔口径 SR_a 与 SE（调研 §2.6）。"""

    @staticmethod
    def _sr1_returns_n40_tpy120():
        # 20×0.5 + 20×(-0.415376)：手解 mu/sd = 1/sqrt(120) ⇒ SR_a ≈ 1
        return [0.5] * 20 + [-0.415376] * 20

    def test_sharpe_ann_constructed_sr1(self):
        rets = self._sr1_returns_n40_tpy120()
        self.assertAlmostEqual(lw.sharpe_trade_ann(rets, 120), 1.0, delta=0.01)

    def test_se_anchor_n40_tpy120(self):
        rets = self._sr1_returns_n40_tpy120()
        # SE = sqrt((120 + 1^2/2)/40) = sqrt(3.0125) ≈ 1.736
        self.assertAlmostEqual(lw.se_sharpe_trade(rets, 120), 1.736, delta=0.01)

    def test_se_anchor_n25_tpy20_formula(self):
        # 用公式一致性锚：SE = sqrt((tpy + sr^2/2)/n)（sr 取同源计算）
        rets = [0.4, -0.2, 0.3, -0.1, 0.25, -0.35, 0.1] * 3 + [0.2]  # n=22
        sr = lw.sharpe_trade_ann(rets, 20)
        se = lw.se_sharpe_trade(rets, 20)
        self.assertAlmostEqual(
            se, math.sqrt((20 + sr * sr / 2.0) / len(rets)), places=12)

    def test_uncomputable_returns_none(self):
        self.assertIsNone(lw.sharpe_trade_ann([0.1], 120))   # n<2
        self.assertIsNone(lw.sharpe_trade_ann([], 120))
        self.assertIsNone(lw.sharpe_trade_ann([0.2, 0.2], 120))  # std=0
        self.assertIsNone(lw.sharpe_trade_ann([0.1, 0.2], 0))    # tpy<=0
        self.assertIsNone(lw.se_sharpe_trade([0.1], 120))


class TestWilson(unittest.TestCase):
    """Wilson CI 锚点（调研 §2.1）。"""

    def test_n30_k8(self):
        lo, hi = lw.wilson_ci(8, 30)
        self.assertAlmostEqual(lo, 0.1416, delta=0.005)
        self.assertAlmostEqual(hi, 0.4447, delta=0.005)

    def test_n40_k11(self):
        lo, hi = lw.wilson_ci(11, 40)
        self.assertAlmostEqual(lo, 0.1611, delta=0.005)
        self.assertAlmostEqual(hi, 0.4283, delta=0.005)

    def test_extremes_stay_in_unit_interval(self):
        lo, hi = lw.wilson_ci(0, 25)
        self.assertEqual(lo, 0.0)
        self.assertGreater(hi, 0.0)
        lo, hi = lw.wilson_ci(25, 25)
        self.assertEqual(hi, 1.0)

    def test_invalid_args_fail_loud(self):
        with self.assertRaises(ValueError):
            lw.wilson_ci(3, 0)
        with self.assertRaises(ValueError):
            lw.wilson_ci(31, 30)


class TestRequiredWindow(unittest.TestCase):
    """频率 → 窗口反推（课题核心函数，§5）。"""

    def test_mid_low_freq_needs_long_window(self):
        # 40 笔/年、判定需 N=135 ⇒ ceil(40.5) = 41 个月（必须 ≥3 年档）
        self.assertEqual(lw.required_window_months(40, 135), 41)

    def test_high_freq_short_window_ok(self):
        self.assertEqual(lw.required_window_months(120, 200), 20)

    def test_very_low_freq_full_5y(self):
        self.assertEqual(lw.required_window_months(30, 300), 120)

    def test_fail_loud_on_bad_args(self):
        with self.assertRaises(ValueError):
            lw.required_window_months(0, 135)
        with self.assertRaises(ValueError):
            lw.required_window_months(40, -1)


class TestExpectancyTable(unittest.TestCase):
    """期望样本量表（调研 §2.5 MC）与插值保守性。"""

    def test_table_exact_points(self):
        self.assertEqual(lw.expectancy_n_min(0.35), 135)
        self.assertEqual(lw.expectancy_n_min(0.5), 70)
        self.assertEqual(lw.expectancy_n_min(0.8), 30)
        self.assertEqual(lw.expectancy_n_min(0.096), 3000)
        self.assertEqual(lw.expectancy_n_min(0.225), 400)
        self.assertEqual(lw.expectancy_n_min(0.125), 800)

    def test_interpolation_between_points(self):
        # (0.125, 800) 与 (0.225, 400) 之间线性：E=0.15 ⇒ 800 - 0.25*400 = 700
        self.assertEqual(lw.expectancy_n_min(0.15), 700)

    def test_interpolation_monotone_decreasing(self):
        prev = None
        for e in (0.10, 0.15, 0.2, 0.3, 0.4, 0.6, 0.75):
            n = lw.expectancy_n_min(e)
            if prev is not None:
                self.assertGreaterEqual(prev, n, "N(e) 必须随 E 单调不增")
            prev = n

    def test_below_table_returns_none_not_guess(self):
        self.assertIsNone(lw.expectancy_n_min(0.05))
        self.assertIsNone(lw.expectancy_n_min(0.0))
        self.assertIsNone(lw.expectancy_n_min(-0.2))
        self.assertIsNone(lw.expectancy_n_min(None))

    def test_above_table_clamps_to_min(self):
        self.assertEqual(lw.expectancy_n_min(0.95), 30)


class TestCusum(unittest.TestCase):

    def test_sustained_shift_triggers(self):
        z = [0.0] * 10 + [3.0] * 10
        first, alarms = lw.cusum_alarm(z)
        self.assertEqual(first, 11)   # idx10→s=2.5 未触发，idx11→s=5 触发
        self.assertTrue(all(alarms[11:]))

    def test_no_shift_no_alarm(self):
        first, alarms = lw.cusum_alarm([0.0] * 50)
        self.assertEqual(first, -1)
        self.assertFalse(any(alarms))


class TestCliffStateMachine(unittest.TestCase):
    """L0~L3 状态机：绑 SE / 持续期 / 共振 / 可逆（调研 §4.2 四条铁律）。"""

    def test_single_dip_never_judged_dead(self):
        # T2 核心：单点跌破不判死（真 SR=1 健康策略 5 年内 84.7% 会单点破 0）
        r = lw.evaluate_cliff([1.0, 1.2, -0.1, 1.1, 1.3])
        self.assertEqual(r["max_breach_run"], 1)
        self.assertEqual(r["triggered"], [0])
        self.assertEqual(r["level_now"], 0)

    def test_three_consecutive_is_l1(self):
        r = lw.evaluate_cliff([1.0, -0.1, -0.2, -0.3])
        self.assertEqual(r["max_breach_run"], 3)
        self.assertEqual(r["run_at_end"], 3)
        self.assertEqual(r["triggered"], [0, 1])
        self.assertEqual(r["level_now"], 1)

    def test_resonance_escalates_to_l2(self):
        r = lw.evaluate_cliff([1.0, -0.1, -0.2, -0.3], resonance=True)
        self.assertEqual(r["level_now"], 2)
        self.assertIn(2, r["triggered"])

    def test_l3_needs_all_three_conds(self):
        args = dict(resonance=True, cusum_fired=True, recovery_failed=True)
        self.assertEqual(lw.evaluate_cliff([1.0, -0.1, -0.2, -0.3], **args)["level_now"], 3)
        # 缺 recovery_failed ⇒ 停在 L2
        args2 = dict(resonance=True, cusum_fired=True, recovery_failed=False)
        self.assertEqual(lw.evaluate_cliff([1.0, -0.1, -0.2, -0.3], **args2)["level_now"], 2)

    def test_recovered_series_degrades_but_keeps_history(self):
        # 铁律 4：恢复即解除（level_now=0），历史触发保留审计（triggered 含 1）
        r = lw.evaluate_cliff([-0.1, -0.2, -0.3, 1.0, 1.1, 1.2])
        self.assertEqual(r["level_now"], 0)
        self.assertEqual(r["run_at_end"], 0)
        self.assertEqual(r["triggered"], [0, 1])
        self.assertEqual(r["max_breach_run"], 3)

    def test_invalid_point_breaks_consecutive_run(self):
        # 样本空洞不能算"持续破线"：[-,-,无效,-] ⇒ max_run=2 < 3 ⇒ 无 L1
        r = lw.evaluate_cliff([-0.1, -0.2, -0.9, -0.4],
                              valid=[True, True, False, True])
        self.assertEqual(r["max_breach_run"], 2)
        self.assertNotIn(1, r["triggered"])
        self.assertEqual(r["valid_points"], 3)

    def test_trailing_invalid_points_skipped_not_counted(self):
        r = lw.evaluate_cliff([-0.5, -0.6, -0.9], valid=[True, True, False])
        self.assertEqual(r["run_at_end"], 2)
        self.assertEqual(r["valid_points"], 2)

    def test_threshold_is_se_bound_not_absolute_point(self):
        # 结构锁：同一 SR 点估计，SE 不同（窗长不同）⇒ 判决不同 ⇒ 判据确实绑 SE
        sr = 1.0
        b_short = sr - lw.SE_Z * lw.se_sharpe_ann(sr, 3.0)    # 短窗 SE 大 ⇒ 破线
        b_long = sr - lw.SE_Z * lw.se_sharpe_ann(sr, 12.0)    # 长窗 SE 小 ⇒ 不破
        self.assertLess(b_short, 0.0)
        self.assertGreater(b_long, 0.0)
        self.assertEqual(lw.evaluate_cliff([b_short])["breach_points"], 1)
        self.assertEqual(lw.evaluate_cliff([b_long])["breach_points"], 0)

    def test_fail_loud(self):
        with self.assertRaises(ValueError):
            lw.evaluate_cliff([])
        with self.assertRaises(ValueError):
            lw.evaluate_cliff([1.0, -1.0], valid=[True])


class TestTruthSourceConstants(unittest.TestCase):
    """口径锁：调研已验证档数值漂移即红。"""

    def test_windows(self):
        self.assertEqual(lw.DIAG_WINDOW_MONTHS, 12)
        self.assertEqual(lw.JUDGE_WINDOW_MONTHS, 36)
        self.assertEqual(lw.STEP_MONTHS, 1)

    def test_min_n_floors(self):
        self.assertEqual(lw.MIN_N_REPORT_WR, 25)
        self.assertEqual(lw.MIN_N_REPORT_PF, 30)
        self.assertEqual(lw.MIN_N_JUDGE_PF, 100)
        self.assertEqual(lw.MIN_N_PLAN_PF, 300)

    def test_cliff_params(self):
        self.assertEqual(lw.SE_Z, 1.96)
        self.assertEqual(lw.CLIFF_K_CONSEC, 3)
        self.assertEqual(lw.CUSUM_H, 4.0)
        self.assertEqual(lw.CUSUM_K, 0.5)


if __name__ == "__main__":
    unittest.main()
