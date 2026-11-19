"""D-109：交付物 `_sig` 与研究侧实现的等价性钉死（§9 #23 指定的前置条件）。

## 本文件钉的是什么

对 `deliver._SIG_SOURCES` 的每一个键，把 **`deliver._entry_py()` 产出的真件**
（不是重新 exec 模板字符串的第二份实现）里的 `StrategyEntry._sig` 与研究侧
`backtest_lib.SIGNALS` 里同名模板的输出逐元素比对。

## 为什么 oracle 是 `SIGNALS[tpl]` 而不是 `compute_signals`

`compute_signals` 属于 `factor_combo` 模块，只服务 `MULTIFACTOR_TEMPLATES`
（`factor_combo` / `factor_rank` / `factor_consensus`）——这三个键**没有一个**
在 `_SIG_SOURCES` 里。所以「交付 `_sig` 输出 ≡ `backtest_lib` 对应族
`compute_signals` 输出」这条判据**对 8 个键全部无法求值**。真正可求值的
oracle 是 `backtest_lib.SIGNALS[tpl]`。

## 为什么参数要显式给 `direction_mode="long"`

交付契约是**只做多**：`compute()` 仅在 `sig[-2]==0 and sig[-1]==1` 时开仓，
`evaluate_exit()` 在 `sig[-1] != 1` 时平仓。研究侧默认 `direction_mode="dual"`
会产出 `-1` 状态，与交付件语义不同构 ⇒ 用 `dual` 比对必然不等，而那不是缺陷。
`test_dual_mode_is_not_the_oracle` 把这一点钉住，免得有人把 `dual` 当成"更严的等价"。

## 三个 OHLCV 键没有研究侧实现

`liquidity_grab` / `orderflow_imbalance` / `iceberg_detection` 既不在
`backtest_lib.SIGNALS`，也不在 `signal_sandbox.load_registry()`（849 条），
`dispatch_signal` 对它们抛 `KeyError`。⇒ **它们不存在"等价"可言**，
本文件断言的是这个事实本身（防止有人给它们塞一个假的对照然后声称等价）。

## 判据自检

`test_the_parity_check_can_reproduce_the_pre_fix_divergence` 把 `_HELPERS`
换回修前的 `_rsi`（单根 delta 播种、第 2 根起出值），要求**同一条比对**转红。
"""
import random
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, "agent")

import backtest_lib  # noqa: E402
import config  # noqa: E402
import deliver  # noqa: E402
import signal_sandbox  # noqa: E402

# 交付件里三个 OHLCV 模板 + 五个纯收盘价模板的最小可求值参数集。
PARAMS = {
    "sma_cross": {"fast": 5, "slow": 20},
    "ema_cross": {"fast": 5, "slow": 20},
    "rsi_reversion": {"period": 14, "oversold": 30.0, "exit_level": 55.0},
    "bollinger_breakout": {"n": 20, "k": 2.0},
    "momentum": {"lookback": 10, "threshold": 0.01},
    "liquidity_grab": {"sweep_lookback": 20, "confirm_pct": 0.3, "vol_mult": 1.0},
    "orderflow_imbalance": {"dir_lookback": 10, "min_dir_ratio": 0.6},
    "iceberg_detection": {"lookback": 30, "price_bins": 20, "absorb_ratio": 0.6,
                          "min_cluster": 3},
}

# 研究侧无实现、因此不可能存在"等价"的三个键。
NO_RESEARCH_COUNTERPART = ("iceberg_detection", "liquidity_grab", "orderflow_imbalance")

SEEDS = (1, 7, 42)
NBARS = 400

# 修前的 `_rsi`：用**单根** delta 播种、第 2 根起出值。与 backtest_lib.rsi
# （首 n 根 delta 均值播种、第 n 根起出值）既不同播种也不同预热长度。
_PRE_FIX_RSI = '''\
def _rsi(xs, n):
    gains, losses = [0.0], [0.0]
    for i in range(1, len(xs)):
        d = xs[i] - xs[i - 1]
        gains.append(max(d, 0.0))
        losses.append(max(-d, 0.0))
    ag, al = gains[1], max(losses[1], 1e-12)
    out = [None] * len(xs)
    for i in range(2, len(xs)):
        ag = (ag * (n - 1) + gains[i]) / n
        al = (al * (n - 1) + losses[i]) / n
        out[i] = 100 - 100 / (1 + ag / max(al, 1e-12))
    return out
'''


def _stub_bnk():
    """给真件顶部的 `from backend.strategies._contract import ...` 打桩。"""
    if "backend.strategies._contract" in sys.modules:
        return
    backend = types.ModuleType("backend")
    strategies = types.ModuleType("backend.strategies")
    contract = types.ModuleType("backend.strategies._contract")

    class BaseStrategyEntry:  # noqa: D401 —— 桩
        pass

    class StrategyDecision:  # noqa: D401 —— 桩
        def __init__(self, **kw):
            self.__dict__.update(kw)

    contract.BaseStrategyEntry = BaseStrategyEntry
    contract.StrategyDecision = StrategyDecision
    strategies._contract = contract
    backend.strategies = strategies
    sys.modules["backend"] = backend
    sys.modules["backend.strategies"] = strategies
    sys.modules["backend.strategies._contract"] = contract


def _bars(seed, n=NBARS):
    """确定性合成 OHLCV（无随机源依赖：random.Random(seed)）。"""
    rnd = random.Random(seed)
    rows, px = [], 100.0
    for _ in range(n):
        px = max(px * (1.0 + rnd.gauss(0.0, 0.01)), 1.0)
        rows.append({
            "close": px,
            "high": px * (1 + abs(rnd.gauss(0, 0.002))),
            "low": px * (1 - abs(rnd.gauss(0, 0.002))),
            "volume": rnd.uniform(10.0, 100.0),
            "taker_buy": 0.0, "ts": 0,
        })
    return rows


def _delivered_sig(tpl, params):
    """走真实交付路径产出**真件**并执行，返回 (signal, 源码)。"""
    _stub_bnk()
    entry = {"spec": {"template": tpl, "symbol": "BTCUSDT", "tf": "5m",
                      "params": dict(params)},
             "metrics": {"oos_sharpe": 1.0}, "cycle": 1}
    src = deliver._entry_py(entry)
    mod = types.ModuleType("_d109_" + tpl)
    exec(compile(src, "<delivered:%s>" % tpl, "exec"), mod.__dict__)  # noqa: S102
    return mod, src


def _run_delivered(mod, rows, params):
    inst = mod.StrategyEntry()
    closes = [r["close"] for r in rows]
    if inst._SIG_USES_OHLCV:
        return inst._sig(closes, [r["high"] for r in rows], [r["low"] for r in rows],
                         [r["volume"] for r in rows], params)
    return inst._sig(closes, params)


def _research_sig(tpl, rows, params, direction_mode="long"):
    closes = [r["close"] for r in rows]
    return backtest_lib.dispatch_signal(tpl, rows, closes,
                                        dict(params, direction_mode=direction_mode))


def _agreement(a, b):
    """逐元素相同数；长度不等返回 -1（长度不等本身就是分叉）。"""
    if len(a) != len(b):
        return -1
    return sum(1 for x, y in zip(a, b) if x == y)


class TestD109CounterpartCensus(unittest.TestCase):
    """普查：8 个交付键各自的研究侧对照是否存在（§1.1 ② 普查）。"""

    def test_delivery_key_set_is_exactly_eight(self):
        self.assertEqual(len(deliver._SIG_SOURCES), 8,
                         "交付模板数变了，普查判据要重写而不是继续跑")

    def test_five_keys_resolve_to_builtin_signals(self):
        resolvable = sorted(set(deliver._SIG_SOURCES) & set(backtest_lib.SIGNALS))
        self.assertEqual(len(resolvable), 5, "内建对照数变了：%r" % (resolvable,))

    def test_three_ohlcv_keys_have_no_research_side_implementation(self):
        """断言的是「不存在对照」这个事实本身，不是等价。"""
        registry = signal_sandbox.load_registry()
        rows = _bars(7)
        for tpl in NO_RESEARCH_COUNTERPART:
            with self.subTest(tpl=tpl):
                self.assertNotIn(tpl, backtest_lib.SIGNALS)
                self.assertNotIn(tpl, registry,
                                 "%s 竟出现在信号注册表里，本条判据过期" % tpl)
                with self.assertRaises(KeyError):
                    backtest_lib.dispatch_signal(tpl, rows,
                                                 [r["close"] for r in rows],
                                                 dict(PARAMS[tpl]))

    def test_delivery_ohlcv_flag_matches_generated_sig_arity(self):
        """交付件自己的 5 参/2 参声明必须与真件 `_sig` 签名一致。

        计数含隐式 `self`：OHLCV 形态 = `(self, closes, highs, lows, volumes, params)`
        共 6 个；纯收盘价形态 = `(self, closes, params)` 共 3 个。
        """
        for tpl in sorted(deliver._SIG_SOURCES):
            with self.subTest(tpl=tpl):
                mod, _src = _delivered_sig(tpl, PARAMS[tpl])
                nargs = mod.StrategyEntry._sig.__code__.co_argcount
                declared = tpl in deliver._OHLCV_DELIVERY_TEMPLATES
                self.assertEqual(nargs == 6, declared,
                                 "%s 的 OHLCV 签名与 _OHLCV_DELIVERY_TEMPLATES 不一致"
                                 % tpl)


class TestD109SignalParity(unittest.TestCase):
    """主判据：真件 `_sig` 输出 ≡ 研究侧 `SIGNALS[tpl]`（direction_mode=long）。"""

    def _assert_parity(self, tpl, params):
        for seed in SEEDS:
            rows = _bars(seed)
            mod, _src = _delivered_sig(tpl, params)
            d_out = _run_delivered(mod, rows, params)
            r_out = _research_sig(tpl, rows, params, "long")
            same = _agreement(d_out, r_out)
            self.assertGreaterEqual(
                same, 0, "%s: 两侧输出长度不等（%d vs %d）" % (tpl, len(d_out), len(r_out)))
            self.assertEqual(
                same, len(d_out),
                "%s(seed=%s)：交付 _sig 与研究侧分叉于 %d/%d 根（首处分叉 bar=%s）"
                % (tpl, seed, len(d_out) - same, len(d_out),
                   next((i for i, (x, y) in enumerate(zip(d_out, r_out)) if x != y),
                        None)))

    def test_sma_cross(self):
        self._assert_parity("sma_cross", PARAMS["sma_cross"])

    def test_ema_cross(self):
        self._assert_parity("ema_cross", PARAMS["ema_cross"])

    def test_rsi_reversion(self):
        self._assert_parity("rsi_reversion", PARAMS["rsi_reversion"])

    def test_bollinger_breakout(self):
        self._assert_parity("bollinger_breakout", PARAMS["bollinger_breakout"])

    def test_momentum(self):
        self._assert_parity("momentum", PARAMS["momentum"])

    def test_dual_mode_is_not_the_oracle_for_the_long_only_delivery_contract(self):
        """只做多契约下 dual 必须不等——否则说明比对选错了口径。"""
        for tpl in sorted(set(deliver._SIG_SOURCES) & set(backtest_lib.SIGNALS)):
            with self.subTest(tpl=tpl):
                rows = _bars(7)
                params = PARAMS[tpl]
                mod, _src = _delivered_sig(tpl, params)
                d_out = _run_delivered(mod, rows, params)
                dual = _research_sig(tpl, rows, params, "dual")
                self.assertLess(_agreement(d_out, dual), len(d_out),
                                "%s 在 dual 口径下也全等 ⇒ 长仓/空仓区分被吞掉" % tpl)


class TestD109ParityDetectorIsArmed(unittest.TestCase):
    """判据自检：同一条比对必须能复现已修的缺陷（否则绿是假的）。

    修前 `_rsi` 的缺陷有两个层次：
    ① **指标层**：在实测的每个 `n≥3` 上两侧都不等（400 根合成 bar、seed 1/7/42：
       n=3 约 45%、n=5 约 64%、n=14 **386/386 全不等**、n=21 **379/379 全不等**）。
       **`n=2` 被排除**：两种播种方式在此退化重合（单根 delta 的播种恰等于
       首 2 根均值中的对应项），实测 seed=42 逐位相等、seed=1/7 仅 11~13 根不等
       ⇒ 在 n=2 上要求「必不等」是**错的判据**，不是更强。
    ② **信号层**：只有当错值跨过 `oversold` 阈值时信号才分叉。本文件只要求
       「至少一条 seed 转红」——判据被布防，不要求复现具体条数。
    """

    DIVERGENT_PERIODS = (3, 5, 14, 21)

    def _pre_fix_helpers(self):
        original = deliver._HELPERS
        head, sep, tail = original.partition("def _rsi(")
        self.assertTrue(sep, "deliver._HELPERS 里找不到 _rsi，判据自检前提失效")
        _old, sep2, rest = tail.partition("def _stdev(")
        self.assertTrue(sep2, "deliver._HELPERS 里找不到 _stdev，判据自检前提失效")
        broke = head + _PRE_FIX_RSI.rstrip("\n") + "\n\n\n" + "def _stdev(" + rest
        self.assertNotEqual(broke, original, "修前 helper 没有被替换，判据自检失效")
        return broke

    def test_pre_fix_rsi_reproduces_indicator_divergence_on_every_seed(self):
        params = PARAMS["rsi_reversion"]
        with mock.patch.object(deliver, "_HELPERS", self._pre_fix_helpers()):
            ns = {}
            exec(compile(deliver._HELPERS, "<pre-fix>", "exec"), ns)  # noqa: S102
            for seed in SEEDS:
                xs = [r["close"] for r in _bars(seed)]
                for period in self.DIVERGENT_PERIODS:
                    with self.subTest(seed=seed, period=period):
                        self.assertNotEqual(ns["_rsi"](xs, period),
                                            backtest_lib.rsi(xs, period),
                                            "修前 _rsi 竟与研究侧逐位相等 ⇒ 缺陷描述有误")

    def test_the_parity_check_can_reproduce_the_pre_fix_divergence(self):
        params = PARAMS["rsi_reversion"]
        with mock.patch.object(deliver, "_HELPERS", self._pre_fix_helpers()):
            reds = []
            for seed in SEEDS:
                rows = _bars(seed)
                mod, _src = _delivered_sig("rsi_reversion", params)
                d_out = _run_delivered(mod, rows, params)
                r_out = _research_sig("rsi_reversion", rows, params, "long")
                same = _agreement(d_out, r_out)
                if same >= 0 and same < len(d_out):
                    reds.append((seed, len(d_out) - same))
            self.assertTrue(reds,
                            "把 _rsi 换回修前版本后三个 seed 仍全等 ⇒ 这条判据测不出东西")


class TestD109IndicatorHelperParity(unittest.TestCase):
    """指标 helper 层：交付件内嵌实现 vs 研究侧指标函数。"""

    def _helpers_ns(self):
        ns = {}
        exec(compile(deliver._HELPERS, "<deliver._HELPERS>", "exec"), ns)  # noqa: S102
        return ns

    def test_ema_and_roc_are_bitwise_equal(self):
        ns = self._helpers_ns()
        for seed in SEEDS:
            xs = [r["close"] for r in _bars(seed)]
            self.assertEqual(ns["_ema"](xs, 12), backtest_lib.ema(xs, 12))
            self.assertEqual(ns["_roc"](xs, 10), backtest_lib.roc(xs, 10))

    def test_rsi_is_bitwise_equal_including_warmup_and_seed(self):
        ns = self._helpers_ns()
        for seed in SEEDS:
            xs = [r["close"] for r in _bars(seed)]
            for period in (2, 5, 14, 21):
                with self.subTest(seed=seed, period=period):
                    self.assertEqual(ns["_rsi"](xs, period), backtest_lib.rsi(xs, period),
                                     "交付 _rsi 与 backtest_lib.rsi 逐位不等（seed/预热/播种）")

    def test_sma_and_stdev_match_within_float_rounding(self):
        """`_sma`/`_stdev` 与研究侧是不同求和顺序 ⇒ 逐位不等、相对误差 <1e-9。

        差异只到 ULP 量级；可观测契约是 `_sig` 的整数输出，已由
        TestD109SignalParity 逐元素钉死。
        """
        ns = self._helpers_ns()
        xs = [r["close"] for r in _bars(7)]
        for got, want in ((ns["_sma"](xs, 15), backtest_lib.sma(xs, 15)),
                          (ns["_stdev"](xs, 30), backtest_lib.stdev_win(xs, 30))):
            self.assertEqual(len(got), len(want))
            for i, (g, w) in enumerate(zip(got, want)):
                self.assertEqual(g is None, w is None, "空值位不一致 @%d" % i)
                if g is None:
                    continue
                self.assertLessEqual(abs(g - w) / max(abs(w), 1e-12), 1e-9,
                                     "相对误差超 1e-9 @bar %d" % i)


class TestD109CriterionSelfDescription(unittest.TestCase):
    """判据自述不得与实现漂移（D-071）。"""

    def test_no_research_counterpart_keys_are_still_absent_from_signals(self):
        self.assertTrue(set(NO_RESEARCH_COUNTERPART).issubset(set(deliver._SIG_SOURCES)),
                        "本文件的三个「无对照」键已不在交付模板集里，判据过期")
        self.assertEqual(len(config.TEMPLATES), 3,
                         "config.TEMPLATES 长度变了，顺带复核 NO_RESEARCH_COUNTERPART")


if __name__ == "__main__":
    unittest.main()