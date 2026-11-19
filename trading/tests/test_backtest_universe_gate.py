"""D-055 宇宙准入门控测试（Q001 事故回归，2026-09-22）。

红/绿双向鉴别：
  绿 = 当轮授权标的结果必须放行（PIT 多标的下 BTCUSDT 不再享有特权）；
  红 = 授权集外标的结果必须被丢弃，且丢弃本身**不得抛错**（门控不制造失败）。
事故背景：门控曾硬编码 BTCUSDT 并整批 raise，与闸门11② PIT 翻闸授权冲突，
致 backtest 57 连败、管线停摆（trading/DECISIONS.md D-055）。
"""
import os
import sys
import unittest
from unittest import mock

AGENT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent")
for _p in (AGENT, os.path.join(AGENT, "nodes")):  # 双插与 test_final_gate_regression 同口径
    if _p not in sys.path:
        sys.path.insert(0, _p)

from nodes import backtest  # noqa: E402


def _r(symbol, sharpe=1.0):
    return {"template": "sma_cross", "symbol": symbol, "tf": "5m",
            "sharpe": sharpe, "trades": 120}


class TestGateAuthorizedSymbols(unittest.TestCase):
    """R4 §8-6（2026-10-30）：授权集由**调用方传入**，门控不再自解析。

    旧用例 mock `universe.select_for_cycle` 来喂授权集——那正是要消灭的第 5 个
    时变调用点（strategy 与 backtest 两进程各自解析，env 中途被改则互不一致，
    c13853 实测丢弃 11/22 但仍入账）。现改为显式传 `authorized=`。
    """

    def test_authorized_symbol_passes(self):
        # 绿：授权内结果原样放行
        kept, dropped, auth = backtest._gate_authorized_symbols(
            [_r("BTCUSDT")], cycle=1, authorized=["BTCUSDT"])
        self.assertEqual([r["symbol"] for r in kept], ["BTCUSDT"])
        self.assertEqual(dropped, [])
        self.assertIn("BTCUSDT", auth)

    def test_unauthorized_symbol_dropped_without_raise(self):
        # 红：授权集外标的结果被丢弃且不抛错（门控只过滤，不制造失败）
        kept, dropped, auth = backtest._gate_authorized_symbols(
            [_r("BTCUSDT"), _r("ETHUSDT")], cycle=7, authorized=["BTCUSDT"])
        self.assertEqual([r["symbol"] for r in kept], ["BTCUSDT"])
        self.assertEqual(dropped, ["ETHUSDT"])
        self.assertEqual(auth, {"BTCUSDT"})

    def test_pit_cycle_authorized_set_wins_over_btc_privilege(self):
        # Q001 精确回归：PIT 当轮授权 {ETH,SOL,XRP} 时，
        # 非 BTC 结果必须放行；BTC 结果反而应被丢弃（它不在当轮授权集）。
        kept, dropped, auth = backtest._gate_authorized_symbols(
            [_r("ETHUSDT"), _r("SOLUSDT"), _r("XRPUSDT"), _r("BTCUSDT")],
            cycle=2367,
            authorized=["ETHUSDT", "SOLUSDT", "XRPUSDT"])
        self.assertEqual([r["symbol"] for r in kept],
                         ["ETHUSDT", "SOLUSDT", "XRPUSDT"])
        self.assertEqual(dropped, ["BTCUSDT"])
        self.assertEqual(auth, {"ETHUSDT", "SOLUSDT", "XRPUSDT"})

    def test_all_dropped_returns_empty_not_raise(self):
        # 全军覆没也由门控静默返回空——fail-loud 的裁量在调用方
        kept, dropped, auth = backtest._gate_authorized_symbols(
            [_r("BTCUSDT"), _r("SOLUSDT")], cycle=2367, authorized=["ETHUSDT"])
        self.assertEqual(kept, [])
        self.assertEqual(dropped, ["BTCUSDT", "SOLUSDT"])
        self.assertEqual(auth, {"ETHUSDT"})

    def test_authorized_none_closes_gate_and_passes_all(self):
        # R4 §8-5：首次引导（侧车缺失且上一轮也无）⇒ 门控关闭、全放行、不得记 false
        kept, dropped, auth = backtest._gate_authorized_symbols(
            [_r("BTCUSDT"), _r("SOLUSDT")], cycle=1, authorized=None)
        self.assertEqual([r["symbol"] for r in kept], ["BTCUSDT", "SOLUSDT"])
        self.assertEqual(dropped, [])
        self.assertEqual(auth, set())

    def test_gate_never_hardcodes_btc_literal(self):
        # 结构锁：门控函数源码不得出现标的字面量硬编码（防回归到 Q001 形态）
        import inspect
        src = inspect.getsource(backtest._gate_authorized_symbols)
        for lit in ('"BTCUSDT"', "'BTCUSDT'"):
            self.assertNotIn(lit, src,
                             "门控函数内禁止硬编码标的字面量（D-055 裁定 2）")

    def test_gate_source_has_no_self_resolution(self):
        # R4 §8-6 结构锁：门控源码不得再出现 select_for_cycle（第 5 个时变点）
        import inspect
        src = inspect.getsource(backtest._gate_authorized_symbols)
        self.assertNotIn("select_for_cycle", src,
                         "门控必须在 _read_auth_sidecar 里解析一次，不得自解析")

    def test_empty_results_passthrough(self):
        kept, dropped, auth = backtest._gate_authorized_symbols(
            [], cycle=1, authorized=["BTCUSDT"])
        self.assertEqual(kept, [])
        self.assertEqual(dropped, [])


if __name__ == "__main__":
    unittest.main()
