"""区域防重预算计数器（2026-09-13 方案 (b)）回归防线。

被测契约（以源码为准）：
- `evolve._check_locked_region_duplicate(state, spec, eps, max_visits)`
- 语义：同区域（niche key）近邻复验允许至多 `max_visits` 次；预算未用尽时
  近邻候选放行（精确重复仍由 locked_tested 一票否决，不在此函数职责内）；
  预算用尽后，仅当候选确为历史参数的近邻时才拦，且拒因须携带预算计数
  （gate_rejection_report 可区分"预算用尽"与旧语义的"一次定生死"）。
- 预算未用尽时，**完全不同的新参数**（非近邻）照常放行——探索不受预算限制。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import nodes.evolve as evolve  # noqa: E402


def _spec(fast, slow):
    return {"template": "sma_cross", "symbol": "BTCUSDT", "tf": "4h",
            "params": {"fast": fast, "slow": slow}}


class TestRegionBudgetCounter(unittest.TestCase):
    def setUp(self):
        self.state = {"locked_tested_regions": {}}

    def test_01_fresh_region_allows_any(self):
        dup, why, is_nb = evolve._check_locked_region_duplicate(self.state, _spec(10, 20))
        self.assertFalse(dup)

    def test_02_budget_not_exhausted_allows_neighbor(self):
        st = {"locked_tested_regions": {"sma_cross@BTCUSDT@4h": [{"fast": 10, "slow": 20}]}}
        dup, why, is_nb = evolve._check_locked_region_duplicate(st, _spec(10.5, 20))
        self.assertFalse(dup, "预算未用尽时近邻复验必须放行（方案 b 的核心语义）")

    def test_03_exhausted_budget_blocks_neighbor_with_count(self):
        st = {"locked_tested_regions": {"sma_cross@BTCUSDT@4h": [
            {"fast": 10, "slow": 20}, {"fast": 11, "slow": 21}, {"fast": 12, "slow": 22}]}}
        dup, why, is_nb = evolve._check_locked_region_duplicate(st, _spec(10.5, 20))
        self.assertTrue(dup)
        self.assertIn("3/3", why, "拒因必须携带预算计数，供 gate_rejection_report 区分")

    def test_04_exhausted_budget_still_allows_new_subregion(self):
        st = {"locked_tested_regions": {"sma_cross@BTCUSDT@4h": [
            {"fast": 10, "slow": 20}, {"fast": 11, "slow": 21}, {"fast": 12, "slow": 22}]}}
        dup, _, _nb = evolve._check_locked_region_duplicate(st, _spec(80, 160))
        self.assertFalse(dup, "预算用尽只拦近邻，区域内真正的新子区域照常探索")

    def test_05_max_visits_1_equals_legacy_behavior(self):
        st = {"locked_tested_regions": {"sma_cross@BTCUSDT@4h": [{"fast": 10, "slow": 20}]}}
        dup, why, is_nb = evolve._check_locked_region_duplicate(st, _spec(10.5, 20), max_visits=1)
        self.assertTrue(dup, "max_visits=1 必须等价旧版一次定生死语义（回退开关）")

    def test_07_exact_duplicate_always_blocked_regardless_of_budget(self):
        st = {"locked_tested_regions": {"sma_cross@BTCUSDT@4h": [{"fast": 10, "slow": 20}]}}
        dup, why, is_nb = evolve._check_locked_region_duplicate(st, _spec(10, 20))
        self.assertTrue(dup, "精确同参重复零信息增量且是 c337/c322 无限重走形态，必须始终拦")
        self.assertIn("已测过", why)
        self.assertIn("同参", why)

    def test_06_default_budget_from_funnel_config(self):
        import config
        self.assertGreaterEqual(config.FUNNEL.get("region_max_visits", 0), 2,
                                "默认预算必须 ≥2，否则配置层退回旧行为而无记录")


if __name__ == "__main__":
    unittest.main()
