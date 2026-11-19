# -*- coding: utf-8 -*-
"""`agent/beta_baseline.py` 的机械锁（18 项）。

钉死四件事：
  ① **无前视**：未来暴涨 bar / 单根 bar 改动 / 前缀截断 / 蒙特卡洛随机截断 —— 历史仓位与
     历史权益**逐位不变**（不是"差不多"，是 `==`）；
  ② **规则真的生效**：趋势过滤（跌破均线 → 0）、波动率目标（杠杆 = vt/已实现波动率）、
     杠杆上限、`trend_floor` 可覆盖；
  ③ **成本真的扣了**：扣费率净值 ≡ 无费率净值 × Π(1 − |Δp|·fee)，相对误差 1e-12；
  ④ **口径不漂**：默认周窗（1h=168 / 4h=42）、必需键齐全、指标可被独立重算、
     模块只依赖标准库（不是 factor_combo / evolve / 门禁链的一部分）。

失败时的判读：任何一条红都意味着"这个基线不能作为对照"，而不是"测试太严"。
"""
import ast
import math
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import beta_baseline as bb  # noqa: E402

SRC_PATH = os.path.join(AGENT, "beta_baseline.py")
REQUIRED_KEYS = ("cagr", "sharpe", "max_dd", "vol", "exposure", "turnover",
                 "n_rebalance", "equity_curve")


# ---------------------------------------------------------------------------
# 构造器
# ---------------------------------------------------------------------------
def _bars_from_closes(closes, opens=None, ts=None):
    closes = [float(c) for c in closes]
    if opens is None:
        opens = [closes[0]] + closes[:-1]
    out = {"open": [float(o) for o in opens], "close": closes}
    if ts is not None:
        out["ts"] = list(ts)
    return out


def _walk(n, seed=7, sigma=0.01, mu=0.0, start=100.0):
    rnd = random.Random(seed)
    c = start
    closes = []
    for _ in range(n):
        c *= math.exp(rnd.gauss(mu, sigma))
        closes.append(c)
    return _bars_from_closes(closes)


def _trend_bars(n=240, seed=11, up=True):
    """单调性明确 + 轻微噪声：确保趋势过滤判定稳定可预期。"""
    rnd = random.Random(seed)
    c = 100.0
    closes = []
    for _ in range(n):
        step = abs(rnd.gauss(0.002, 0.004))
        c *= (1.0 + step) if up else (1.0 - step)
        closes.append(c)
    return _bars_from_closes(closes)


def _ann_vol(closes, t, win, ppy):
    """独立重算"t 及之前 win 根对数收益"的年化样本波动率（ddof=1）。"""
    lr = [0.0] * len(closes)
    for i in range(1, len(closes)):
        lr[i] = math.log(closes[i] / closes[i - 1])
    seg = lr[t - win + 1:t + 1]
    m = sum(seg) / len(seg)
    var = sum((x - m) ** 2 for x in seg) / (len(seg) - 1)
    return math.sqrt(var) * math.sqrt(ppy)


def _max_dd(eq):
    peak = eq[0]
    mdd = 0.0
    for v in eq:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1.0)
    return mdd


# ---------------------------------------------------------------------------
# ① 无前视
# ---------------------------------------------------------------------------
class TestNoLookahead(unittest.TestCase):
    def test_future_explosive_bar_does_not_change_history(self):
        """构造一根未来暴涨 bar：它之前的所有仓位与权益必须逐位不变。"""
        bars = _walk(300, seed=3)
        kw = dict(trend_ma=20, vol_win=12, rebalance_every=6, tf="1h")
        base = bb.run_beta_baseline(bars, **kw)
        n = base["n_bars"]

        future = _bars_from_closes(
            bars["close"] + [bars["close"][-1] * 1000.0],
            opens=bars["open"] + [bars["close"][-1]])
        fut = bb.run_beta_baseline(future, **kw)

        self.assertEqual(fut["n_bars"], n + 1)
        self.assertEqual(fut["positions"][:n], base["positions"][:n],
                         "未来暴涨 bar 改变了历史仓位 ⇒ 存在前视")
        self.assertEqual(fut["equity_curve"][:n], base["equity_curve"][:n],
                         "未来暴涨 bar 改变了历史权益 ⇒ 存在前视")
        self.assertEqual(fut["start_index"], base["start_index"])

    def test_single_bar_mutation_only_affects_that_bar_and_after(self):
        """改动第 i 根的 open/close：第 i 根的**仓位**（在 t-1 决定）与第 i-1 根权益不变。"""
        bars = _walk(400, seed=5)
        kw = dict(trend_ma=15, vol_win=10, rebalance_every=5, tf="1h")
        base = bb.run_beta_baseline(bars, **kw)
        i = 250
        self.assertGreater(base["start_index"], 0)

        for field in ("close", "open"):
            mutated = {k: list(v) for k, v in bars.items()}
            mutated[field][i] = mutated[field][i] * 3.0
            r = bb.run_beta_baseline(mutated, **kw)
            self.assertEqual(r["positions"][i], base["positions"][i],
                             "改 %s[i] 改变了 positions[i] ⇒ 成交用了当根数据" % field)
            self.assertEqual(r["equity_curve"][i - 1], base["equity_curve"][i - 1],
                             "改 %s[i] 改变了 eq[i-1] ⇒ 历史被未来污染" % field)

    def test_equity_at_bar_i_uses_open_i_and_prior_position(self):
        """第 i 根权益必须只由 open[i]/close[i]/close[i-1]/上一笔仓位决定。"""
        bars = _walk(200, seed=9)
        kw = dict(trend_ma=10, vol_win=8, rebalance_every=4, tf="1h")
        r = bb.run_beta_baseline(bars, **kw)
        i = 150
        p_prev = r["positions"][i - 1]
        p = r["positions"][i]
        expect = (r["equity_curve"][i - 1]
                  * (1.0 + p_prev * (bars["open"][i] / bars["close"][i - 1] - 1.0))
                  * (1.0 - abs(p - p_prev) * r["fee_bps"] / 1e4)
                  * (1.0 + p * (bars["close"][i] / bars["open"][i] - 1.0)))
        self.assertAlmostEqual(r["equity_curve"][i], expect, delta=1e-12)

    def test_prefix_invariance_monte_carlo(self):
        """蒙特卡洛式无前视断言：随机截断 40 次，前缀结果必须逐位等于全量结果的前缀。"""
        bars = _walk(700, seed=13)
        kw = dict(trend_ma=20, vol_win=12, rebalance_every=6, tf="1h")
        full = bb.run_beta_baseline(bars, **kw)
        n = full["n_bars"]
        rnd = random.Random(20261031)
        cuts = rnd.sample(range(full["start_index"] + 5, n), 40)
        for cut in cuts:
            part_bars = {k: v[:cut] for k, v in bars.items()}
            part = bb.run_beta_baseline(part_bars, **kw)
            self.assertEqual(part["positions"], full["positions"][:cut],
                             "cut=%d：截断未来后仓位变了" % cut)
            self.assertEqual(part["equity_curve"], full["equity_curve"][:cut],
                             "cut=%d：截断未来后权益变了" % cut)

    def test_prefix_invariance_across_symbol_like_walks(self):
        """10 条独立随机游走 × 随机截断：无前视不是单一样本的巧合。"""
        kw = dict(trend_ma=12, vol_win=9, rebalance_every=4, tf="4h")
        for seed in range(10):
            bars = _walk(260, seed=100 + seed, sigma=0.02)
            full = bb.run_beta_baseline(bars, **kw)
            cut = full["start_index"] + 10 + (seed * 7)
            part = bb.run_beta_baseline({k: v[:cut] for k, v in bars.items()}, **kw)
            self.assertEqual(part["positions"], full["positions"][:cut], "seed=%d" % seed)
            self.assertEqual(part["equity_curve"], full["equity_curve"][:cut],
                             "seed=%d" % seed)


# ---------------------------------------------------------------------------
# ② 规则生效
# ---------------------------------------------------------------------------
class TestRules(unittest.TestCase):
    def test_trend_filter_flat_in_downtrend(self):
        bars = _trend_bars(400, up=False)
        r = bb.run_beta_baseline(bars, trend_ma=30, vol_win=20,
                                 rebalance_every=7, tf="1h")
        held = r["positions"][r["start_index"]:]
        self.assertTrue(held, "热身期吃掉了全部样本")
        self.assertEqual(max(held), 0.0, "持续下跌趋势里仍有仓位 ⇒ 趋势过滤没生效")
        self.assertEqual(r["exposure"], 0.0)
        self.assertEqual(r["n_rebalance"], 0, "从未建仓却发生了调仓")

    def test_trend_filter_allows_position_in_uptrend(self):
        bars = _trend_bars(400, up=True)
        r = bb.run_beta_baseline(bars, trend_ma=30, vol_win=20,
                                 rebalance_every=7, tf="1h")
        held = r["positions"][r["start_index"]:]
        self.assertGreater(min(held), 0.0, "持续上涨趋势里仓位被清零 ⇒ 过滤方向反了")
        self.assertGreater(r["exposure"], 0.5)

    def test_trend_break_exits_at_next_open_not_same_bar(self):
        """跌破均线发生在 t 收盘 ⇒ 仓位从 t+1 开盘起才变（t 这根仍持有）。"""
        ups = [100.0 + i for i in range(25)]          # 稳步上涨
        closes = ups + [55.0, 56.0, 57.0]            # 一根跌破均线，随后低位
        bars = _bars_from_closes(closes)
        r = bb.run_beta_baseline(bars, trend_ma=10, vol_win=5,
                                 rebalance_every=3, tf="1h")
        break_i = 25                                  # closes[25] 是暴跌 bar
        self.assertGreater(r["positions"][break_i], 0.0,
                           "跌破当根就被清零 ⇒ 用了当根收盘价平仓（前视）")
        self.assertEqual(r["positions"][break_i + 1], 0.0,
                         "跌破后一根开盘仍未退出 ⇒ 趋势过滤没用")
        self.assertLess(r["equity_curve"][break_i], r["equity_curve"][break_i - 1],
                        "跌破那根的下跌应记在旧仓位上（做多亏钱）")

    def test_trend_floor_override(self):
        bars = _trend_bars(400, up=False)
        r = bb.run_beta_baseline(bars, trend_ma=30, vol_win=20, rebalance_every=7,
                                 trend_floor=0.3, max_leverage=1.0, tf="1h")
        held = r["positions"][r["start_index"]:]
        self.assertEqual(set(held), {0.3}, "trend_floor=0.3 未生效")

    def test_vol_target_scales_leverage(self):
        bars = _trend_bars(500, up=True, seed=21)     # 趋势恒向上 ⇒ 过滤恒开
        r = bb.run_beta_baseline(bars, trend_ma=20, vol_win=30, rebalance_every=10,
                                 vol_target=0.25, max_leverage=1.0, tf="1h")
        closes = bars["close"]
        s0 = max(20 - 1, 30)
        t = s0                                        # 首个决策点
        expect = min(1.0, 0.25 / _ann_vol(closes, t, 30, 8760.0))
        self.assertAlmostEqual(r["positions"][t + 1], expect, delta=1e-12,
                               msg="杠杆 ≠ vol_target/已实现波动率")
        self.assertLess(r["positions"][t + 1], 1.0, "高波动样本未缩仓")

    def test_max_leverage_cap(self):
        bars = _trend_bars(400, up=True, seed=33)     # 低波动上涨（sigma 很小）
        closes = bars["close"]
        tiny = _bars_from_closes([100.0 * (1.0001 ** i) for i in range(400)])
        r = bb.run_beta_baseline(tiny, trend_ma=20, vol_win=20, rebalance_every=10,
                                 vol_target=0.25, max_leverage=1.0, tf="1h")
        self.assertEqual(r["positions"][r["start_index"]], 1.0,
                         "零/极低波动时杠杆未顶到 max_leverage")
        r2 = bb.run_beta_baseline(tiny, trend_ma=20, vol_win=20, rebalance_every=10,
                                  vol_target=0.25, max_leverage=0.5, tf="1h")
        self.assertLessEqual(max(r2["positions"]), 0.5, "max_leverage 没约束住")
        self.assertAlmostEqual(max(r2["positions"]), 0.5, delta=1e-12)
        self.assertGreater(len(closes), 0)

    def test_positions_never_negative_and_within_cap(self):
        bars = _walk(500, seed=17, sigma=0.05)
        r = bb.run_beta_baseline(bars, trend_ma=20, vol_win=15, rebalance_every=5,
                                 max_leverage=0.75, tf="1h")
        self.assertGreaterEqual(min(r["positions"]), 0.0)
        self.assertLessEqual(max(r["positions"]), 0.75 + 1e-15)


# ---------------------------------------------------------------------------
# ③ 成本
# ---------------------------------------------------------------------------
class TestCosts(unittest.TestCase):
    def test_fee_is_deducted_exactly(self):
        """净值_fee ≡ 净值_0 × Π(1 − |Δp|·fee)（乘法可交换 ⇒ 可精确断言）。"""
        bars = _walk(600, seed=23, sigma=0.02)
        kw = dict(trend_ma=20, vol_win=15, rebalance_every=5, tf="1h")
        free = bb.run_beta_baseline(bars, fee_bps=0.0, **kw)
        paid = bb.run_beta_baseline(bars, fee_bps=1.6, **kw)

        pos = paid["positions"]
        factor = 1.0
        prev = 0.0
        for i in range(paid["start_index"], paid["n_bars"]):
            d = abs(pos[i] - prev)
            if d > 0:
                factor *= (1.0 - d * 1.6 / 1e4)
            prev = pos[i]

        expect = free["equity_curve"][-1] * factor
        self.assertAlmostEqual(paid["equity_curve"][-1] / expect, 1.0, delta=1e-12,
                               msg="扣费口径与 |Δp|×fee 不一致")
        self.assertLess(paid["equity_curve"][-1], free["equity_curve"][-1],
                        "扣费后的净值不应高于免费净值")
        self.assertGreater(paid["n_rebalance"], 0)
        self.assertGreater(paid["turnover"], 0.0)

    def test_turnover_and_exposure_accounting(self):
        bars = _walk(400, seed=29, sigma=0.02)
        kw = dict(trend_ma=15, vol_win=10, rebalance_every=5, tf="1h")
        r = bb.run_beta_baseline(bars, **kw)
        pos = r["positions"]
        start = r["start_index"]
        turnover = 0.0
        n_reb = 0
        prev = 0.0
        for i in range(start, r["n_bars"]):
            d = abs(pos[i] - prev)
            if d > 0:
                turnover += d
                n_reb += 1
            prev = pos[i]
        self.assertAlmostEqual(r["turnover"], turnover, delta=1e-12)
        self.assertEqual(r["n_rebalance"], n_reb)
        held = pos[start:]
        self.assertAlmostEqual(r["exposure"], sum(held) / len(held), delta=1e-12)
        # 无持仓期（热身）不得计入 exposure
        self.assertEqual(r["exposure"], sum(held) / len(held))


# ---------------------------------------------------------------------------
# ④ 边界 / 输入 / 口径
# ---------------------------------------------------------------------------
class TestEdges(unittest.TestCase):
    def test_empty_bars(self):
        for empty in ({"open": [], "close": []}, [], ([], [])):
            r = bb.run_beta_baseline(empty, tf="1h")
            self.assertEqual(r["equity_curve"], [])
            self.assertEqual(r["n_bars"], 0)
            for k in REQUIRED_KEYS:
                self.assertIn(k, r)
            self.assertEqual(r["sharpe"], 0.0)
            self.assertEqual(r["max_dd"], 0.0)

    def test_single_bar(self):
        r = bb.run_beta_baseline({"open": [100.0], "close": [101.0]}, tf="1h")
        self.assertEqual(r["n_bars"], 1)
        self.assertEqual(r["equity_curve"], [1.0])
        self.assertEqual(r["positions"], [0.0])
        self.assertEqual(r["cagr"], 0.0)

    def test_two_bars(self):
        r = bb.run_beta_baseline({"open": [100.0, 101.0], "close": [101.0, 102.0]},
                                 tf="1h")
        self.assertEqual(r["n_bars"], 2)
        self.assertEqual(len(r["equity_curve"]), 2)
        self.assertEqual(max(r["positions"]), 0.0)

    def test_warmup_longer_than_sample(self):
        r = bb.run_beta_baseline(_walk(50, seed=41), trend_ma=200, vol_win=168, tf="1h")
        self.assertEqual(max(r["positions"]), 0.0)
        self.assertEqual(r["start_index"], 0)
        self.assertEqual(len(r["equity_curve"]), 50)

    def test_bad_input_raises(self):
        cases = [
            ({"open": [1.0, 2.0], "close": [1.0]}, {}, "长度不一致"),
            ({"open": [1.0]}, {}, "缺 close"),
            ([], {"trend_ma": 0}, "trend_ma"),
            ({"open": [1.0, 2.0, 3.0], "close": [1.0, float("nan"), 3.0]}, {}, "NaN"),
            ({"open": [1.0, -2.0, 3.0], "close": [1.0, 2.0, 3.0]}, {}, "非正"),
            ({"open": [1.0] * 10, "close": [1.0] * 10}, {"vol_win": 1}, "vol_win"),
            ({"open": [1.0] * 10, "close": [1.0] * 10},
             {"rebalance_every": 0}, "rebalance_every"),
            ({"open": [1.0] * 10, "close": [1.0] * 10}, {"vol_target": 0}, "vol_target"),
        ]
        for bars, kw, why in cases:
            with self.assertRaises(ValueError, msg="未拒绝非法输入: %s" % why):
                bb.run_beta_baseline(bars, tf="1h", **kw)

    def test_input_forms_equivalent(self):
        bars = _walk(300, seed=43)
        kw = dict(trend_ma=20, vol_win=12, rebalance_every=6, tf="1h")
        a = bb.run_beta_baseline(bars, **kw)
        b = bb.run_beta_baseline((bars["open"], bars["close"]), **kw)
        c = bb.run_beta_baseline(
            [{"open": o, "close": c_} for o, c_ in zip(bars["open"], bars["close"])],
            **kw)
        self.assertEqual(a["equity_curve"], b["equity_curve"])
        self.assertEqual(a["equity_curve"], c["equity_curve"])

    def test_default_windows_and_required_keys(self):
        bars = _walk(900, seed=47)
        r1 = bb.run_beta_baseline(bars, tf="1h")
        self.assertEqual(r1["vol_win_used"], 168, "1h 默认波动率窗口应为 168 根（1 周）")
        self.assertEqual(r1["rebalance_every_used"], 168, "1h 默认按周再平衡")
        self.assertEqual(r1["start_index"], 200)   # max(200-1, 168) + 1
        r4 = bb.run_beta_baseline(bars, tf="4h")
        self.assertEqual(r4["vol_win_used"], 42, "4h 默认应为 42 根（1 周）")
        self.assertEqual(r4["rebalance_every_used"], 42)
        r_over = bb.run_beta_baseline(bars, tf="4h", vol_win=168, rebalance_every=10)
        self.assertEqual(r_over["vol_win_used"], 168, "显式覆盖未被尊重")

        for r in (r1, r4):
            for k in REQUIRED_KEYS:
                self.assertIn(k, r)
            self.assertEqual(len(r["equity_curve"]), r["n_bars"])
            self.assertEqual(len(r["positions"]), r["n_bars"])
            self.assertTrue(all(0.0 <= p <= 1.0 for p in r["positions"]))
            self.assertGreater(r["equity_curve"][-1], 0.0)

    def test_metrics_match_independent_recomputation(self):
        bars = _walk(800, seed=53, sigma=0.02)
        r = bb.run_beta_baseline(bars, trend_ma=20, vol_win=15, rebalance_every=5,
                                 tf="1h")
        eq = r["equity_curve"]
        start = r["start_index"]
        seg = eq[start - 1:]
        self.assertAlmostEqual(r["max_dd"], _max_dd(seg), delta=1e-12)
        self.assertLessEqual(r["max_dd"], 0.0)
        # 逐 bar 年化波动率独立重算
        rets = [eq[i] / eq[i - 1] - 1.0 for i in range(start, r["n_bars"])]
        m = sum(rets) / len(rets)
        sd = math.sqrt(sum((x - m) ** 2 for x in rets) / (len(rets) - 1))
        self.assertAlmostEqual(r["vol"], sd * math.sqrt(8760.0), delta=1e-9)
        # 总收益 = 期末/期初 − 1
        self.assertAlmostEqual(r["total_return"], eq[-1] - 1.0, delta=1e-12)
        self.assertGreater(r["years"], 0.0)
        # sharpe 有限且有界（不出现 inf/nan）
        self.assertTrue(math.isfinite(r["sharpe"]))
        self.assertTrue(math.isfinite(r["cagr"]))

    def test_buy_and_hold_matches_price_ratio(self):
        bars = _walk(500, seed=59, sigma=0.02)
        bh = bb.buy_and_hold(bars, fee_bps=0.0, first_index=1, tf="1h")
        expect = bars["close"][-1] / bars["open"][1]
        self.assertAlmostEqual(bh["equity_curve"][-1], expect, delta=1e-12,
                               msg="0 费买入持有应恒等于 close[-1]/open[first]")
        self.assertEqual(bh["n_rebalance"], 1)          # 只建仓一次，不平仓
        self.assertAlmostEqual(bh["exposure"], 1.0, delta=1e-12)
        self.assertAlmostEqual(bh["turnover"], 1.0, delta=1e-12)
        # 与策略同起点时 start_index 一致（同窗口对照）
        strat = bb.run_beta_baseline(bars, tf="1h")
        bh2 = bb.buy_and_hold(bars, first_index=strat["start_index"], tf="1h")
        self.assertEqual(bh2["start_index"], strat["start_index"])
        self.assertEqual(bh2["n_bars"], strat["n_bars"])

    def test_deterministic(self):
        bars = _walk(600, seed=61, sigma=0.02)
        kw = dict(trend_ma=25, vol_win=14, rebalance_every=6, tf="1h")
        a = bb.run_beta_baseline(bars, **kw)
        b = bb.run_beta_baseline(bars, **kw)
        self.assertEqual(a["equity_curve"], b["equity_curve"])
        self.assertEqual(a["positions"], b["positions"])
        self.assertEqual(a["turnover"], b["turnover"])

    def test_weekly_bars_helper(self):
        self.assertEqual(bb.weekly_bars(8760), 168)
        self.assertEqual(bb.weekly_bars(2190), 42)
        self.assertEqual(bb.bars_per_year("1h"), 8760)
        self.assertEqual(bb.bars_per_year("4h"), 2190)

    def test_module_is_standard_library_only(self):
        """独立性：不得 import 本项目任何模块（尤其 factor_combo / evolve / backtest_lib）。"""
        with open(SRC_PATH, encoding="utf-8") as f:
            src = f.read()
        tree = ast.parse(src)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported.add(node.module.split(".")[0])
        # 只允许标准库（datetime 仅用于把字符串时间戳转成秒，函数内惰性导入）
        self.assertLessEqual(imported, {"math", "__future__", "datetime"},
                             "基线模块引入了外部依赖: %s" % sorted(imported))
        # 不得用 __import__ / importlib 绕过静态检查去拉项目模块
        self.assertNotIn("__import__", src)
        self.assertNotIn("importlib", src)
        self.assertNotIn("sys.path", src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
