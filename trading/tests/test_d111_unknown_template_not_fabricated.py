"""D-111 判据：不可解析的信号模板**不得**被静默伪造成信号。

修的是什么（`agent/backtest_lib.py`，禁区，走 `guard.grant()`）
------------------------------------------------------------
D-110 同族但**不同面**：那三处是 `except` 块，本文件三处是 **`if` 守卫**——
`tools/audit_silent_degradation.py` 只数 `except`，⇒ **本文件的缺陷普查工具结构上看不见**。

| 站点 | 修前行为 | 伪造出什么 |
|------|----------|-----------|
| `_call_signal` 模板不在 `SIGNALS` | `return [0] * len(closes)` | 全零信号 |
| `signal_combo` gate 模板不在 `SIGNALS` | `return [0] * len(closes)` | 全零信号 |
| `signal_combo` filter 模板不在 `SIGNALS` | `return g_sig` | **静默丢掉过滤门**，跑的是另一个 spec |

全零信号的危害不是「不准」，是**不可区分**：台账里它长得和「真没信号」一模一样
（跑完了、0 笔交易、sharpe=0），消费方（`trials_ledger` / 门禁 / 人口）无从分辨。
filter 那一处更隐蔽——收益会**记在原 spec 头上**，而跑的其实是没过滤门的版本。

修后：三者一律 `log.warning` + `KeyError`（与 `dispatch_signal` docstring
「未知模板保持 KeyError 语义」同向），经 `worker.py:242` 的单 spec `except Exception`
记为该 spec 的 error 拒因，**不中断整片**。

判据只断言**行为**（抛不抛 / 抛什么 / 日志有没有），不断言符号名——
判据对象写成「不可解析的模板被伪造」这件事，而不是「某行某函数」（D-110 教训）。
"""

import logging
import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(_HERE, os.pardir, "agent"),
           os.path.join(_HERE, os.pardir, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import backtest_lib  # noqa: E402


N = 120
# 单调上行：ema/sma 双双给 +1，rsi 给 -1 ⇒ 可构造「方向一致」与「方向冲突」两种 combo
CLOSES = [100.0 + i for i in range(N)]
ROWS = [{"ts": 1_700_000_000 + i * 300,
         "open": 100.0 + i, "high": 101.0 + i, "low": 99.0 + i,
         "close": 100.0 + i, "volume": 10.0} for i in range(N)]

GATE = {"template": "ema_cross", "params": {"fast": 3, "slow": 5}}
SAME_DIR = {"template": "sma_cross", "params": {"fast": 3, "slow": 5}}
OPPOSITE_DIR = {"template": "rsi_reversion", "params": {"period": 5}}
UNKNOWN = "no_such_signal_v1"


class LogCapture:
    """抓 `backtest_lib` logger 的 WARNING 记录（铁律 14③：降级必须留痕）。"""

    def __init__(self):
        self.records = []
        self.logger = logging.getLogger("backtest_lib")

    def __enter__(self):
        cap = self

        class _H(logging.Handler):
            def emit(self, record):
                cap.records.append(record)

        self._h = _H()
        self._old_prop = self.logger.propagate
        self.logger.addHandler(self._h)
        self.logger.setLevel(logging.WARNING)
        return self

    def __exit__(self, *exc):
        self.logger.removeHandler(self._h)
        self.logger.setLevel(logging.NOTSET)
        self.logger.propagate = self._old_prop
        return False

    def warnings(self):
        return [r.getMessage() for r in self.records if r.levelno >= logging.WARNING]


class TestComboUnknownSubTemplateIsNotFabricated(unittest.TestCase):
    """三处伪造点：都必须诚实失败，且必须留痕。"""

    def _dispatch(self, params):
        return backtest_lib.dispatch_signal("combo", ROWS, CLOSES, params)

    def test_gate_unknown_raises_instead_of_flat(self):
        """修前：返回 len(closes) 个 0（看起来像「跑完了、0 笔」）。"""
        with self.assertRaises(KeyError) as ctx:
            self._dispatch({"gate": {"template": UNKNOWN, "params": {}}})
        self.assertIn(UNKNOWN, str(ctx.exception))
        self.assertIn("gate", str(ctx.exception))

    def test_filter_unknown_raises_instead_of_dropping_filter(self):
        """修前：返回 g_sig —— 声明了 filter 却跑成无过滤门的另一个 spec。"""
        with self.assertRaises(KeyError) as ctx:
            self._dispatch({"gate": GATE, "filter": {"template": UNKNOWN, "params": {}}})
        self.assertIn(UNKNOWN, str(ctx.exception))
        self.assertIn("filter", str(ctx.exception))

    def test_call_signal_backstop_raises(self):
        """`_call_signal` 自己那处：经 dispatch/combo 都不可达，仍不得伪造。"""
        with self.assertRaises(KeyError) as ctx:
            backtest_lib._call_signal(UNKNOWN, CLOSES, {})
        self.assertIn(UNKNOWN, str(ctx.exception))

    def test_ohlcv_keys_as_gate_raise(self):
        """`_OHLCV_TEMPLATES` 3 键不在 `SIGNALS`（D-109 未闭合①：研究侧无实现）。
        作 combo 的 gate 时**不得**回落到全零——那正是 D-109 说的「无法比对」被掩盖的样子。"""
        for tpl in sorted(backtest_lib._OHLCV_TEMPLATES):
            with self.subTest(template=tpl):
                with self.assertRaises(KeyError):
                    self._dispatch({"gate": {"template": tpl, "params": {}}})

    def test_degradation_is_logged(self):
        """铁律 14③ 三件套里的 `log.warning`：不抛错也必须留痕（两处各一条）。"""
        with LogCapture() as cap:
            for params in ({"gate": {"template": UNKNOWN}},
                           {"gate": GATE, "filter": {"template": UNKNOWN}}):
                with self.assertRaises(KeyError):
                    self._dispatch(params)
        msgs = cap.warnings()
        self.assertEqual(len(msgs), 2, f"两处降级应各留一条 warning，实得 {msgs}")
        self.assertTrue(any(UNKNOWN in m and "gate" in m for m in msgs), msgs)
        self.assertTrue(any(UNKNOWN in m and "filter" in m for m in msgs), msgs)


class TestLegitimatePathsStillWork(unittest.TestCase):
    """控制组：合法路径一个都不许被改坏。**绿控制本身不证明什么**——
    它只在同一条判据也能复现上面 5 条已知失败时才有意义（判据自检见
    `tools/_d111_negtest.py`：4 处文本回退 ⇒ 必须打红）。"""

    def _dispatch(self, params):
        return backtest_lib.dispatch_signal("combo", ROWS, CLOSES, params)

    def test_no_filter_declared_returns_gate_signal(self):
        """filter 缺省 = 无过滤门（向后兼容单模板），这一条**刻意不改成抛错**。"""
        out = self._dispatch({"gate": GATE})
        self.assertEqual(len(out), N)
        self.assertTrue(any(v != 0 for v in out), "上行单调 + 双均线应给出非零信号")

    def test_filter_none_counts_as_not_declared(self):
        out = self._dispatch({"gate": GATE, "filter": {"template": None}})
        self.assertTrue(any(v != 0 for v in out))

    def test_agreeing_gate_and_filter_are_kept(self):
        out = self._dispatch({"gate": GATE, "filter": SAME_DIR})
        self.assertTrue(any(v != 0 for v in out), "方向一致 ⇒ 不得被清空")

    def test_direction_conflict_still_yields_flat(self):
        """文档化的空仓路径：方向冲突 ⇒ 全零。**这条必须仍然是全零**——
        否则「拒绝伪造」就变成了「拒绝空仓」，判据本身就错了。"""
        out = self._dispatch({"gate": GATE, "filter": OPPOSITE_DIR})
        self.assertEqual(set(out), {0}, f"方向冲突应空仓，实得 {sorted(set(out))[:5]}")

    def test_empty_gate_dict_falls_back_to_documented_default(self):
        """`gate: {}` = 没声明 ⇒ 走 docstring 里的默认 `ema_cross`，不是崩溃。"""
        out = self._dispatch({"gate": {}})
        self.assertTrue(any(v != 0 for v in out))

    def test_top_level_unknown_template_still_keyerror(self):
        """顶层契约未变（`dispatch_signal` docstring：未知模板保持 KeyError 语义）。"""
        with self.assertRaises(KeyError):
            backtest_lib.dispatch_signal(UNKNOWN, ROWS, CLOSES, {})

    def test_multifactor_family_untouched(self):
        """三族信号不经 combo 路径——本文件不许碰它们。"""
        sig = backtest_lib.dispatch_signal("factor_combo", ROWS, CLOSES, {"factors": []})
        self.assertEqual(len(sig), N)


if __name__ == "__main__":
    unittest.main()
