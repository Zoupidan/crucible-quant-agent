# -*- coding: utf-8 -*-
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent"))
"""三条底线的机械锁（董事会指令：非对称盈亏比 / 高换手 / 周内持仓）。

判据口径与 `docs/design/设计修订01_三条底线与董事会通道.md` 逐条对应。
"""
import unittest

from agent import objective_floor as F


def _ok_result(**kw):
    """三条都满足的基准样本。"""
    r = {"payoff_ratio": 3.5, "turnover_yr": 500.0, "years": 0.5, "trades": 100}
    r.update(kw)
    return r


class TestFloorDefinition(unittest.TestCase):
    def test_three_floors_exist(self):
        self.assertEqual(set(F.FLOORS), {"F1", "F2", "F3"})

    def test_floor_fields_and_kinds(self):
        self.assertEqual(F.FLOORS["F1"]["field"], "payoff_ratio")
        self.assertEqual(F.FLOORS["F1"]["kind"], "min")
        self.assertEqual(F.FLOORS["F2"]["field"], "turnover_yr")
        self.assertEqual(F.FLOORS["F2"]["kind"], "min")
        self.assertEqual(F.FLOORS["F3"]["field"], "hold_days")
        self.assertEqual(F.FLOORS["F3"]["kind"], "max")

    def test_labels_are_chinese_and_present(self):
        for k in F.FLOORS:
            self.assertTrue(F.FLOORS[k]["label"])
            self.assertTrue(F.FLOORS[k]["why"])


class TestSingleSourceOfTruth(unittest.TestCase):
    """阈值不得有第二份实现（D-071）。

    这是本模块最容易犯的错：`config.VALIDATE_RULE` 里已有
    `payoff_ratio_floor` 与 `min_trades_per_year`；若这里再写一遍字面量，
    就是同一概念两个真源，两边一改就漂。
    """

    def test_f1_reads_config_not_literal(self):
        from agent.config import VALIDATE_RULE
        self.assertEqual(F.FLOORS["F1"]["value"],
                         float(VALIDATE_RULE["payoff_ratio_floor"]),
                         "F1 必须引用 config.VALIDATE_RULE['payoff_ratio_floor']")

    def test_f2_not_lower_than_config_base(self):
        from agent.config import VALIDATE_RULE
        self.assertGreaterEqual(
            F.FLOORS["F2"]["value"], float(VALIDATE_RULE["min_trades_per_year"]),
            "F2 董事会加严值低于 config 基础值 ⇒ 更严的语义被反转")

    def test_only_f3_is_new_literal(self):
        import inspect
        src = inspect.getsource(F)
        self.assertEqual(src.count("7.0"), 1, "7.0 只应作为 F3 的 value 出现一次")

    def test_no_numeric_literal_for_f1_f2(self):
        import inspect
        src = inspect.getsource(F)
        body = src.split("FLOORS = {", 1)[-1].split("}", 1)[0]
        self.assertNotIn('"value": 2.0', body, "F1 不得写死 2.0")
        self.assertNotIn('"value": 300.0', body, "F2 不得写死 300.0")


class TestPassAndFail(unittest.TestCase):
    def test_all_three_pass(self):
        r = F.check(_ok_result())
        self.assertTrue(r["all_pass"])
        self.assertFalse(r["any_fail"])
        self.assertEqual(r["unknown"], [])

    def test_f1_fail_low_payoff(self):
        r = F.check(_ok_result(payoff_ratio=1.2))
        self.assertEqual(r["F1"]["status"], F.FAIL)
        self.assertFalse(r["all_pass"])
        self.assertTrue(r["any_fail"])

    def test_f2_fail_low_turnover(self):
        r = F.check(_ok_result(turnover_yr=40.0))
        self.assertEqual(r["F2"]["status"], F.FAIL)

    def test_f3_fail_long_hold(self):
        r = F.check(_ok_result(years=0.5, trades=10))
        self.assertEqual(r["F3"]["status"], F.FAIL)

    def test_boundary_exact_floor_passes(self):
        f1 = F.FLOORS["F1"]["value"]
        f2 = F.FLOORS["F2"]["value"]
        f3 = F.FLOORS["F3"]["value"]
        r = F.check({"payoff_ratio": f1, "turnover_yr": f2,
                     "years": f3 / 365.25 * 100, "trades": 100})
        self.assertEqual(r["F1"]["status"], F.PASS)
        self.assertEqual(r["F2"]["status"], F.PASS)
        self.assertEqual(r["F3"]["status"], F.PASS)

    def test_boundary_just_below_fails(self):
        f1 = F.FLOORS["F1"]["value"]
        f2 = F.FLOORS["F2"]["value"]
        f3 = F.FLOORS["F3"]["value"]
        r = F.check({"payoff_ratio": f1 - 0.001, "turnover_yr": f2 - 0.1,
                     "years": (f3 + 0.06) / 365.25 * 100, "trades": 100})
        self.assertEqual(r["F1"]["status"], F.FAIL)
        self.assertEqual(r["F2"]["status"], F.FAIL)
        self.assertEqual(r["F3"]["status"], F.FAIL)


class TestUnknownNeverPass(unittest.TestCase):
    def test_missing_all_fields_is_unknown_not_pass(self):
        r = F.check({})
        self.assertEqual(r["F1"]["status"], F.UNKNOWN)
        self.assertEqual(r["F2"]["status"], F.UNKNOWN)
        self.assertEqual(r["F3"]["status"], F.UNKNOWN)
        self.assertFalse(r["all_pass"], "UNKNOWN 绝不允许被读成通过")
        self.assertFalse(r["any_fail"])
        self.assertEqual(sorted(r["unknown"]), ["F1", "F2", "F3"])

    def test_none_and_empty_string_are_unknown(self):
        r = F.check({"payoff_ratio": None, "turnover_yr": "", "years": None, "trades": 0})
        for k in ("F1", "F2", "F3"):
            self.assertEqual(r[k]["status"], F.UNKNOWN)

    def test_nan_is_unknown(self):
        r = F.check({"payoff_ratio": float("nan"), "turnover_yr": 500.0,
                     "years": 0.5, "trades": 100})
        self.assertEqual(r["F1"]["status"], F.UNKNOWN)

    def test_mixed_unknown_and_pass_still_not_all_pass(self):
        r = F.check({"payoff_ratio": 9.0, "turnover_yr": 50000.0})
        self.assertEqual(r["F1"]["status"], F.PASS)
        self.assertEqual(r["F2"]["status"], F.PASS)
        self.assertEqual(r["F3"]["status"], F.UNKNOWN)
        self.assertFalse(r["all_pass"], "两条 PASS + 一条 UNKNOWN 不等于通过")

    def test_zero_trades_gives_unknown_hold(self):
        self.assertIsNone(F.hold_days({"years": 1.0, "trades": 0}))
        self.assertIsNone(F.hold_days({"years": 0.0, "trades": 10}))


class TestHoldDays(unittest.TestCase):
    def test_prefers_explicit_field(self):
        self.assertEqual(F.hold_days({"hold_days": 2.5, "years": 1.0, "trades": 10}), 2.5)

    def test_falls_back_to_years_over_trades(self):
        v = F.hold_days({"years": 1.0, "trades": 365.25})
        self.assertAlmostEqual(v, 1.0, places=6)


class TestDigest(unittest.TestCase):
    def test_digest_contains_all_three(self):
        d = F.digest(_ok_result())
        for k in ("F1", "F2", "F3"):
            self.assertIn(k, d)

    def test_digest_flags_unknown(self):
        d = F.digest({})
        self.assertIn("?", d)
        self.assertIn("all_pass=False", d)


if __name__ == "__main__":
    unittest.main()
