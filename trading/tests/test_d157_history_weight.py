"""D-157 回归：按可得历史年数分档搜索子集。"""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent"))

import history_weight as hw  # noqa: E402
import universe  # noqa: E402

YRS = {"BTC": 5.0, "ETH": 5.0, "HYPE": 1.49, "XAU": 0.96, "SKHY": 0.38, "MU": 0.64,
       "SOL": 5.0, "XRP": 5.0}
SYMS = ["BTC", "HYPE", "XAU", "ETH", "SKHY", "MU", "SOL", "XRP"]


def _on(**kw):
    env = {"SEARCH_HISTORY_WEIGHT_MODE": "on"}
    env.update({k: str(v) for k, v in kw.items()})
    return mock.patch.dict(os.environ, env)


class T(unittest.TestCase):
    def test_1_off_is_identity(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SEARCH_HISTORY_WEIGHT_MODE", None)
            for c in range(8):
                self.assertEqual(hw.filter_for_cycle(c, SYMS, YRS.get), SYMS)

    def test_2_off_select_for_cycle_unchanged(self):
        os.environ.pop("SEARCH_HISTORY_WEIGHT_MODE", None)
        with mock.patch.object(universe, "active_symbols", return_value=SYMS):
            for c in range(10):
                n = len(SYMS); b = 3; start = (c * b) % n
                exp = [SYMS[(start + i) % n] for i in range(b)]
                self.assertEqual(universe.select_for_cycle(c, budget=3), exp)

    def test_3_tiers_by_cycle(self):
        with _on(SEARCH_HISTORY_MIN_SYMBOLS=1):
            self.assertEqual(hw.filter_for_cycle(1, SYMS, YRS.get), ["BTC", "ETH", "SOL", "XRP"])
            self.assertEqual(hw.filter_for_cycle(2, SYMS, YRS.get), ["BTC", "HYPE", "ETH", "SOL", "XRP"])
            self.assertEqual(hw.filter_for_cycle(4, SYMS, YRS.get), SYMS)

    def test_4_mid_tier_every_2(self):
        y = dict(YRS, HYPE=1.2)
        with _on(SEARCH_HISTORY_MIN_SYMBOLS=1):
            self.assertIn("HYPE", hw.filter_for_cycle(2, SYMS, y.get))
            self.assertNotIn("HYPE", hw.filter_for_cycle(3, SYMS, y.get))

    def test_5_min_symbols_backfill_by_years(self):
        with _on():  # MIN_SYMBOLS=6
            out = hw.filter_for_cycle(1, SYMS, YRS.get)
            self.assertEqual(len(out), 6)
            self.assertIn("HYPE", out); self.assertIn("XAU", out)
            self.assertNotIn("SKHY", out)
            self.assertEqual(out, [s for s in SYMS if s in out])  # 保持顺序
        with _on():
            self.assertEqual(hw.filter_for_cycle(1, ["SKHY", "MU"], YRS.get), ["SKHY", "MU"])

    def test_6_deterministic(self):
        with _on():
            a = [hw.filter_for_cycle(c, SYMS, YRS.get) for c in range(20)]
            b = [hw.filter_for_cycle(c, SYMS, YRS.get) for c in range(20)]
            self.assertEqual(a, b)

    def test_7_available_years_per_tf_cap_cache_failopen(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "X.csv")
        with open(p, "w", newline="\n") as f:
            f.write("ts,open\n2021-11-26T12:00+00:00,1\n2026-11-27T00:00+00:00,1\n")
        hw._cache.clear()
        with mock.patch.object(hw, "_path", return_value=p):
            self.assertAlmostEqual(hw.available_years("X", "15m"), 2.85)
            self.assertAlmostEqual(hw.available_years("X", "1h"), 5.0, places=1)
            with mock.patch.object(hw, "_read_span_years", side_effect=AssertionError):
                self.assertAlmostEqual(hw.available_years("X", "1h"), 5.0, places=1)  # mtime 缓存命中
        with mock.patch.object(hw, "_path", return_value=os.path.join(d, "missing.csv")), \
                self.assertLogs(hw.log, "WARNING"):
            self.assertIsNone(hw.available_years("M", "1h"))
        with _on(SEARCH_HISTORY_MIN_SYMBOLS=1):
            self.assertEqual(hw.filter_for_cycle(1, ["M"], lambda s: None), ["M"])


if __name__ == "__main__":
    unittest.main()
