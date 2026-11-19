"""条件内评估（`agent/regime_eval.py`）单测 —— DoD「条件内评估 v1」§4B。

红/绿双向（DoD §4B 要求 must-pass / must-fail 都必须在场）：
  · must-pass：条件内显著盈利 + 条件外亏损 ⇒ `specificity_ok=True`；
  · must-fail：条件内外一样 / `inner_n<30` / `inner_pf<=1.0` / `inner_pf<=outer_pf`
               ⇒ `specificity_ok=False`；
  · 边界：无 `state_gate` ⇒ `status="no_gate"` 且**不抛异常**。

⚠️ 一条与 DoD 字面冲突的口径，**不掩饰**（详见
`docs/delivery/REGIME_EVAL_BASELINE.md` §6）：
DoD §4B 的 must-pass 字面 fixture 是「条件内**全赢**、条件外全输」⇒ True。
而既有 `backtest_lib._trade_stats` 的反作弊口径在**零亏损**时把 PF 记为 `0.0`
（payoff 记 0.0 ⇒ E 记 0.0），DoD §3 又要求口径「逐位一致、不得另起一套公式」
⇒ 照字面构造必然得到 False。本文件因此：
  · must-pass 用「条件内 39 胜 1 小亏、条件外全亏」构造（净盈利方向不变）；
  · 另设 `test_dod_literal_all_win_fixture_hits_engine_pf_anticheat` 把「全赢 ⇒ False」
    这一**既有口径的行为**钉死，避免下一个人把口径改歪当修复。

**测试只读**：全部用合成行情，不碰 `backtests/`、不写任何运行态目录。
"""
import os
import sys
import unittest

AGENT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import backtest_lib  # noqa: E402
import factor_combo  # noqa: E402
import regime_eval  # noqa: E402

#: DoD §2 要求的**全部**返回键（任何 status 下都必须存在）。
REQUIRED_KEYS = ("status", "gate", "inner_n", "outer_n", "inner_pf", "outer_pf",
                 "inner_E", "inner_tpy", "inner_wr", "specificity_ok")
#: 诊断键（本实现额外提供，用于复核口径；缺了不算违约，但存在性也要被钉住）。
DIAGNOSTIC_KEYS = ("inner_bars", "inner_tpy_window", "n_bars", "warm", "trades_window", "trades_reported",
                   "inner_zero_loss", "outer_zero_loss", "note")


def _series(n=900):
    """确定性合成行情：强趋势段 → 高频震荡段 → 温和上行段。

    不依赖随机数（判据必须可复现）：三段构造保证 `classify` 同时给出
    `trend_up` / `vol_expand` / `vol_squeeze`，从而 inner/outer 两侧样本都够用。
    """
    px = 100.0
    closes, highs, lows = [], [], []
    for i in range(n):
        if i < n // 3:
            px *= 1.0015                     # 单边强趋势 ⇒ ER 高
        elif i < 2 * n // 3:
            px *= (1.0 + (0.004 if i % 2 else -0.004))   # 锯齿 ⇒ ER 低、波动高
        else:
            px *= 1.0004
        closes.append(px)
        highs.append(px * 1.0005)
        lows.append(px * 0.9995)
    return closes, highs, lows


def _fixture(n=900, ppy=1000.0):
    closes, highs, lows = _series(n)
    labels = regime_eval.classify(closes, highs, lows)
    warm = regime_eval.eval_window(n, ppy)
    return closes, highs, lows, labels, warm, ppy


def _bars(labels, warm, n, want_gate):
    """候选入场 bar（预留 6 根让 exit_bar 落在窗口内）。`want_gate=True` 取条件内。"""
    out = []
    for i in range(warm, max(warm, n - 6)):
        hit = (labels[i] == "trend_up")
        if hit == want_gate and labels[i] is not None:
            out.append(i)
    return out


def _t(entry, hold, pnl, kind="signal", direction=1):
    return {"entry_bar": entry, "exit_bar": entry + hold, "pnl": pnl,
            "exit_kind": kind, "direction": direction}


def _result(gate, trades, ppy, reported=None):
    r = {"params": {"state_gate": gate}, "trades_detail": trades, "ppy": ppy,
         "trades": len(trades) if reported is None else reported}
    return r


def _inner_profitable_trades(labels, warm, n):
    """条件内：39 胜(每笔 +2%) + 1 小亏(1%) ⇒ PF≈78；条件外：40 笔全亏 1%。"""
    ib = _bars(labels, warm, n, True)
    ob = _bars(labels, warm, n, False)
    assert len(ib) >= 40 and len(ob) >= 40, "fixture 样本不足(%d/%d)——合成行情被改动了" % (len(ib), len(ob))
    inner = [_t(i, 3, 0.02) for i in ib[:39]] + [_t(ib[39], 3, -0.01)]
    outer = [_t(j, 3, -0.01) for j in ob[:40]]
    return inner + outer, ib, ob


class TestSpecificityRule(unittest.TestCase):
    """DoD §3 判定规则的双向用例。"""

    def test_must_pass_condition_inner_profitable_outer_losing(self):
        """must-pass：条件内净盈利（39胜1小亏）、条件外全亏 ⇒ specificity_ok=True。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        trades, ib, ob = _inner_profitable_trades(labels, warm, len(closes))
        out = regime_eval.compute(_result("trend_up", trades, ppy), closes, highs, lows, "trend_up")
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["inner_n"], 40)
        self.assertEqual(out["outer_n"], 40)
        self.assertGreater(out["inner_pf"], 1.0)
        self.assertIsNotNone(out["outer_pf"])
        self.assertTrue(out["specificity_ok"], out)

    def test_must_pass_outer_pf_none_when_no_outer_trades(self):
        """must-pass：条件外零交易 ⇒ outer_pf=None，`inner_pf>outer_pf` 分支按规则放行。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        ib = _bars(labels, warm, len(closes), True)
        trades = [_t(i, 3, 0.02) for i in ib[:39]] + [_t(ib[39], 3, -0.01)]
        out = regime_eval.compute(_result("trend_up", trades, ppy), closes, highs, lows, "trend_up")
        self.assertEqual(out["outer_n"], 0)
        self.assertIsNone(out["outer_pf"])
        self.assertTrue(out["specificity_ok"], out)

    def test_must_fail_inner_equals_outer(self):
        """must-fail：条件内外收益分布一样 ⇒ inner_pf == outer_pf ⇒ False（无特异性）。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        ib = _bars(labels, warm, len(closes), True)
        ob = _bars(labels, warm, len(closes), False)
        pattern = [0.02] * 35 + [-0.01] * 5          # 同一分布，PF = 0.7/0.05 = 14.0
        inner = [_t(i, 3, p) for i, p in zip(ib, pattern)]
        outer = [_t(j, 3, p) for j, p in zip(ob, pattern)]
        out = regime_eval.compute(_result("trend_up", inner + outer, ppy), closes, highs, lows, "trend_up")
        self.assertEqual(out["inner_pf"], out["outer_pf"])
        self.assertGreater(out["inner_pf"], 1.0)     # 确认不是"因为都低于1"才 False
        self.assertFalse(out["specificity_ok"], out)

    def test_must_fail_inner_n_below_30(self):
        """must-fail：inner_n=20(<30) ⇒ specificity_ok=False（样本不够）。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        ib = _bars(labels, warm, len(closes), True)
        ob = _bars(labels, warm, len(closes), False)
        inner = [_t(i, 3, 0.02) for i in ib[:19]] + [_t(ib[19], 3, -0.01)]
        outer = [_t(j, 3, -0.01) for j in ob[:40]]
        out = regime_eval.compute(_result("trend_up", inner + outer, ppy), closes, highs, lows, "trend_up")
        self.assertEqual(out["inner_n"], 20)
        self.assertGreater(out["inner_pf"], 1.0)     # 其余条件都满足，只差样本量
        self.assertFalse(out["specificity_ok"], out)

    def test_must_fail_inner_pf_not_above_one(self):
        """must-fail：inner_pf=0.33(<=1.0) ⇒ specificity_ok=False（条件内不赚钱）。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        ib = _bars(labels, warm, len(closes), True)
        ob = _bars(labels, warm, len(closes), False)
        inner = ([_t(i, 3, 0.01) for i in ib[:10]]
                 + [_t(i, 3, -0.01) for i in ib[10:40]])
        outer = [_t(j, 3, -0.01) for j in ob[:40]]
        out = regime_eval.compute(_result("trend_up", inner + outer, ppy), closes, highs, lows, "trend_up")
        self.assertEqual(out["inner_n"], 40)
        self.assertLessEqual(out["inner_pf"], 1.0)
        self.assertFalse(out["specificity_ok"], out)

    def test_must_fail_inner_pf_below_outer_pf(self):
        """must-fail：inner_pf=1.5 但 outer_pf=4.0 ⇒ False（条件外更好=反特异性）。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        ib = _bars(labels, warm, len(closes), True)
        ob = _bars(labels, warm, len(closes), False)
        inner = ([_t(i, 3, 0.01) for i in ib[:30]]
                 + [_t(i, 3, -0.01) for i in ib[30:50]])      # gp .30 / gl .20 ⇒ PF 1.5
        outer = ([_t(j, 3, 0.02) for j in ob[:20]]
                 + [_t(j, 3, -0.01) for j in ob[20:30]])      # gp .40 / gl .10 ⇒ PF 4.0
        out = regime_eval.compute(_result("trend_up", inner + outer, ppy), closes, highs, lows, "trend_up")
        self.assertAlmostEqual(out["inner_pf"], 1.5, places=6)
        self.assertAlmostEqual(out["outer_pf"], 4.0, places=6)
        self.assertFalse(out["specificity_ok"], out)

    def test_dod_literal_all_win_fixture_hits_engine_pf_anticheat(self):
        """**DoD 字面 must-pass fixture（条件内全赢）在既有口径下必然 False** —— 钉死，不掩饰。

        `backtest_lib._trade_stats`：零亏损 ⇒ PF=0.0（反作弊）、payoff=0.0 ⇒ E=0.0。
        DoD §3 又要求 inner_E 口径与 `expected_payoff_r` 逐位一致 ⇒ 不允许为迎合
        fixture 另造一套 PF。故该 fixture 的结论是 False，且 `inner_zero_loss=True`
        让这个原因**可见**（报告 §6 已列出）。
        """
        closes, highs, lows, labels, warm, ppy = _fixture()
        ib = _bars(labels, warm, len(closes), True)
        ob = _bars(labels, warm, len(closes), False)
        inner = [_t(i, 3, 0.02) for i in ib[:40]]           # 全赢
        outer = [_t(j, 3, -0.01) for j in ob[:40]]          # 全输
        out = regime_eval.compute(_result("trend_up", inner + outer, ppy), closes, highs, lows, "trend_up")
        self.assertEqual(out["inner_zero_loss"], True)
        self.assertEqual(out["inner_pf"], 0.0)              # 既有反作弊口径
        self.assertEqual(out["inner_E"], 0.0)               # payoff=0.0 ⇒ E=0.0
        self.assertFalse(out["specificity_ok"])
        self.assertIn("反作弊", out["note"])


class TestContractAndEdges(unittest.TestCase):
    """DoD §2 契约（键/状态/异常）与归属判据。"""

    def test_must_pass_attribution_uses_entry_bar(self):
        """must-pass：按**入场 bar** 归属 —— 入场在条件内、出场在条件外的交易记 inner。

        反证：若按出场 bar 归属，inner_n 与 outer_n 会互换（本用例把两者都摆成 1 笔）。
        """
        closes, highs, lows, labels, warm, ppy = _fixture()
        n = len(closes)
        # 找一对「入场在 trend_up、3 根后已不在 trend_up」的 bar
        entry_in = None
        for i in range(warm, n - 6):
            if labels[i] == "trend_up" and labels[i + 3] != "trend_up":
                entry_in = i
                break
        self.assertIsNotNone(entry_in, "合成行情未提供趋势边界，fixture 失效")
        # 另一笔：入场不在 trend_up、出场落在 trend_up
        entry_out = None
        for j in range(warm, n - 6):
            if labels[j] != "trend_up" and labels[j + 3] == "trend_up":
                entry_out = j
                break
        self.assertIsNotNone(entry_out, "合成行情未提供反向边界，fixture 失效")
        trades = [_t(entry_in, 3, 0.02), _t(entry_out, 3, 0.02)]
        out = regime_eval.compute(_result("trend_up", trades, ppy), closes, highs, lows, "trend_up")
        self.assertEqual(out["inner_n"], 1, out)   # 只有"入场在条件内"的那笔算 inner
        self.assertEqual(out["outer_n"], 1, out)

    def test_must_fail_no_state_gate_returns_no_gate(self):
        """must-fail：result 无 state_gate ⇒ status=no_gate，且**不抛异常**、键齐全。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        r = {"params": {}, "trades_detail": [], "ppy": ppy, "trades": 0}
        out = regime_eval.compute(r, closes, highs, lows, "trend_up")
        self.assertEqual(out["status"], "no_gate")
        self.assertFalse(out["specificity_ok"])
        for k in REQUIRED_KEYS + DIAGNOSTIC_KEYS:
            self.assertIn(k, out, "缺键 %s（status=no_gate 时也必须存在）" % k)

    def test_must_fail_gate_mismatch_returns_no_gate(self):
        """must-fail：result 的 state_gate 与传入 gate 不一致 ⇒ no_gate。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        trades, _, _ = _inner_profitable_trades(labels, warm, len(closes))
        out = regime_eval.compute(_result("trend_up", trades, ppy), closes, highs, lows, "trend_down")
        self.assertEqual(out["status"], "no_gate")

    def test_must_fail_gate_not_in_regimes_returns_no_gate(self):
        """must-fail：gate=vol_squeeze 不在 REGIMES ⇒ no_gate（即使 result 写着它）。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        trades, _, _ = _inner_profitable_trades(labels, warm, len(closes))
        out = regime_eval.compute(_result("vol_squeeze", trades, ppy), closes, highs, lows, "vol_squeeze")
        self.assertEqual(out["status"], "no_gate")

    def test_must_fail_insufficient_for_too_short_series(self):
        """must-fail：序列过短（分类器给不出标签）⇒ status=insufficient，不抛异常。"""
        closes, highs, lows = _series(3)
        out = regime_eval.compute(_result("trend_up", [_t(0, 1, 0.01)], 1000.0),
                                  closes, highs, lows, "trend_up")
        self.assertEqual(out["status"], "insufficient")
        for k in REQUIRED_KEYS:
            self.assertIn(k, out)

    def test_must_fail_insufficient_without_trades_detail(self):
        """must-fail：无 trades_detail ⇒ insufficient（无法按入场 bar 归属）。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        r = {"params": {"state_gate": "trend_up"}, "ppy": ppy, "trades": 10}
        out = regime_eval.compute(r, closes, highs, lows, "trend_up")
        self.assertEqual(out["status"], "insufficient")

    def test_must_fail_insufficient_when_full_metrics_undefined(self):
        """must-fail：回测全样本指标未定义（净值归零 ⇒ result.trades=0 但有成交）⇒ insufficient。

        这条**不许**拿本模块的复算去冒充「全样本口径」：那样「条件内 vs 全样本」
        的对比就是两套口径。实测生产快照里出现过 2~3 个候选正是这种形态（报告 §6 第 6 条）。
        """
        closes, highs, lows, labels, warm, ppy = _fixture()
        trades, _, _ = _inner_profitable_trades(labels, warm, len(closes))
        out = regime_eval.compute(_result("trend_up", trades, ppy, reported=0),
                                  closes, highs, lows, "trend_up")
        self.assertEqual(out["status"], "insufficient")
        self.assertIn("净值", out["note"])

    def test_must_pass_inner_e_caliber_equals_backtest_lib(self):
        """must-pass：inner_E/inner_pf/inner_wr **逐位**等于既有 `_trade_stats` 的同一口径。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        trades, _, _ = _inner_profitable_trades(labels, warm, len(closes))
        n = len(closes)
        out = regime_eval.compute(_result("trend_up", trades, ppy), closes, highs, lows, "trend_up")
        cohort = [(t["entry_bar"], t["exit_bar"], t["pnl"], t["exit_kind"], t["direction"])
                  for t in trades
                  if labels[t["entry_bar"]] == "trend_up" and warm <= t["exit_bar"] < n]
        ref = backtest_lib._trade_stats(cohort)
        self.assertEqual(out["inner_E"], ref["expected_payoff_r"])
        self.assertEqual(out["inner_pf"], ref["profit_factor"])
        self.assertEqual(out["inner_wr"], ref["win_rate"])

    def test_must_pass_inner_tpy_caliber(self):
        """must-pass：inner_tpy = inner_n / (条件内时间跨度) —— 与 trades_per_year 同一算式。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        trades, _, _ = _inner_profitable_trades(labels, warm, len(closes))
        out = regime_eval.compute(_result("trend_up", trades, ppy), closes, highs, lows, "trend_up")
        n = len(closes)
        inner_bars = sum(1 for i in range(warm, n) if labels[i] == "trend_up")
        self.assertEqual(out["inner_bars"], inner_bars)
        self.assertEqual(out["inner_tpy"], round(out["inner_n"] / (inner_bars / ppy), 1))
        # 另一种归一（全窗时间跨度）也必须逐位可复核：两种读法并列，不许只留一个
        self.assertEqual(out["inner_tpy_window"],
                         round(out["inner_n"] / ((n - warm) / ppy), 1))
        self.assertGreater(out["inner_tpy"], out["inner_tpy_window"])  # 条件只占部分时间

    def test_must_pass_all_keys_present_in_ok_status(self):
        """must-pass：status=ok 时 DoD §2 的 10 个键 + 诊断键全部存在。"""
        closes, highs, lows, labels, warm, ppy = _fixture()
        trades, _, _ = _inner_profitable_trades(labels, warm, len(closes))
        out = regime_eval.compute(_result("trend_up", trades, ppy), closes, highs, lows, "trend_up")
        self.assertEqual(out["status"], "ok")
        for k in REQUIRED_KEYS + DIAGNOSTIC_KEYS:
            self.assertIn(k, out)
        self.assertIsInstance(out["specificity_ok"], bool)
        self.assertEqual(out["gate"], "trend_up")
        self.assertEqual(out["warm"], warm)


class TestClassifierAndFrames(unittest.TestCase):
    """分类器必须**复用既有实现**（DoD §2：不得自创行情分类口径）。"""

    def test_must_pass_classify_delegates_to_existing_impl(self):
        """must-pass：`classify` 与 `backtest_lib.state_labels` 逐位相同（不得自创分类器）。"""
        closes, highs, lows = _series(900)
        got = regime_eval.classify(closes, highs, lows)
        want = backtest_lib.state_labels(closes)
        self.assertEqual(got, list(want))
        self.assertEqual(len(got), len(closes))

    def test_must_pass_second_caliber_still_available(self):
        """must-pass：另一套既有口径（`factor_combo.classify_market_states`，与 state_gate 同源）
        仍可经 `compute_with_labels` 复算 —— 两套口径**并列**，不许只留一个。

        实测两者确实不同：同一份数据下 trend 标签集合有差异（ER 0.35 vs 0.42）。
        """
        closes, highs, lows = _series(900)
        lab_default = regime_eval.classify(closes, highs, lows)
        lab_gate = factor_combo.classify_market_states(closes)
        self.assertNotEqual(lab_default, list(lab_gate))     # 口径确实不同
        warm = regime_eval.eval_window(len(closes), 1000.0)
        ib = _bars(lab_default, warm, len(closes), True)
        trades = [_t(i, 3, 0.02) for i in ib[:39]] + [_t(ib[39], 3, -0.01)]
        out = regime_eval.compute_with_labels(
            _result("trend_up", trades, 1000.0), lab_gate, "trend_up")
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["gate"], "trend_up")

    def test_must_pass_regimes_contract(self):
        """DoD §2 固定 REGIMES 三元组（vol_squeeze 明确不在其中）。"""
        self.assertEqual(regime_eval.REGIMES, ("trend_up", "trend_down", "vol_expand"))

    def test_must_fail_classify_length_mismatch_raises(self):
        """must-fail：三序列不等长必须**诚实失败**（不得补零/截断对齐）。"""
        closes, highs, lows = _series(300)
        with self.assertRaises(ValueError):
            regime_eval.classify(closes, highs, lows[:-1])

    def test_search_rows_matches_backtest_locked_fraction(self):
        """`search_rows` 与 `run_backtest(mode="search")` 的截断同式（同一常量，不复制字面量）。"""
        rows = list(range(1000))
        got = regime_eval.search_rows(rows)
        self.assertEqual(len(got), int(1000 * (1 - backtest_lib.LOCKED_FRACTION)))
        self.assertEqual(got[0], 0)              # 尾部截断 ⇒ 头下标不变
        self.assertIs(regime_eval.LOCKED_FRACTION, backtest_lib.LOCKED_FRACTION)

    def test_must_pass_eval_window_matches_backtest_formula(self):
        """`eval_window` = `min(n//3, max(210, int(ppy)))`（与 `_win_metrics` 窗口同式）。"""
        self.assertEqual(regime_eval.eval_window(1000, 105192), 333)
        self.assertEqual(regime_eval.eval_window(900, 210), 210)
        self.assertEqual(regime_eval.eval_window(3000, 8766), 1000)


if __name__ == "__main__":
    unittest.main()


# ==============================================================================
# v2 追加段（2026-10-31 裁定书《条件内评估 v2》D6/D7/D8）—— **纯追加**
#
# ⚠️ 本段刻意追加在 `if __name__ == "__main__": unittest.main()` 之后：
#   import 时那个块**不执行**，下面的 TestCase 仍会被 `unittest discover` 收集
#   （已实测：本文件 Ran 数由 23 增到 41）。这样 v1 的 23 项一字未改。
#
# 覆盖：D7 主口径（factor_combo）+ D8 `inner_tpy_norm` + D6 侧车落盘（原子/不碰
# done.json/失败可见不阻断）。全部用合成行情与临时目录，**不读不写任何运行态目录**。
# ==============================================================================
import json as _json
import logging as _logging
import tempfile as _tempfile
from pathlib import Path as _Path



def _load_node_backtest():
    """按文件路径加载 agent/nodes/backtest.py（不走 nodes 包）。

    为什么不用 import nodes.backtest：agent/nodes/__init__.py 是扁平导入
    （from learn import run），要求 agent/nodes 在 sys.path 上；而把该目录塞进
    sys.path 会遮蔽 strategy / learn 等同名模块，污染同进程的其他测试模块
    （D-071：不要为了自己方便去改全局解析环境）。按路径加载只执行本文件，
    它只依赖 config / state，两者都在 AGENT 路径上。
    """
    import importlib.util
    path = os.path.join(AGENT, "nodes", "backtest.py")
    spec = importlib.util.spec_from_file_location("regime_eval_v2_node_bt", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_bt = _load_node_backtest()


def _frame_rows(n=1400):
    """合成行情 → `data.get_bars` 返回的行形态（只含分类器与回测需要的 close/high/low）。"""
    closes, highs, lows = _series(n)
    return [{"close": c, "high": h, "low": l} for c, h, l in zip(closes, highs, lows)]


def _primary_fixture(ppy=8766.0):
    """按**主口径**（B）标签构造「条件内净盈利、条件外亏损」的候选。

    返回 (rows, closes, labels, result)。result 的交易全部落在 window[0] 内，
    `trades` 报全样本笔数（与 `_win_metrics` 口径一致：本测试的明细只含窗口内交易）。
    """
    rows = _frame_rows()
    rows = regime_eval.search_rows(rows)
    closes = [float(x["close"]) for x in rows]
    highs = [float(x["high"]) for x in rows]
    lows = [float(x["low"]) for x in rows]
    labels = regime_eval.classify_factor_combo(closes, highs, lows)
    n = len(closes)
    warm = regime_eval.eval_window(n, ppy)
    ib, ob = [], []
    for i in range(warm, n - 4):
        if labels[i] == "trend_up":
            ib.append(i)
        elif labels[i] is not None:
            ob.append(i)
    assert len(ib) >= 40 and len(ob) >= 5, "合成行情被改动了：inner=%d outer=%d" % (len(ib), len(ob))
    trades = ([_t(i, 3, 0.02) for i in ib[:39]] + [_t(ib[39], 3, -0.01)]
              + [_t(j, 3, -0.01) for j in ob[:5]])
    result = {"symbol": "TESTUSDT", "tf": "1h", "template": "factor_combo", "idx": 3,
              "params": {"state_gate": "trend_up"}, "trades_detail": trades,
              "ppy": ppy, "trades": len(trades)}
    return rows, closes, labels, result


class TestV2PrimaryCaliber(unittest.TestCase):
    """D7：主口径 = `factor_combo.classify_market_states`；A 口径降级为诊断、不作判据。"""

    def test_must_pass_primary_is_factor_combo_and_diag_is_state_labels(self):
        """主口径标识符必须与裁定一致；诊断口径仍指向 v1 的 `state_labels`。"""
        self.assertEqual(regime_eval.PRIMARY_CLASSIFIER, "factor_combo")
        self.assertEqual(regime_eval.DIAGNOSTIC_CLASSIFIER, "state_labels")
        self.assertEqual(regime_eval.TPY_NORM_GATE, 120.0)

    def test_must_pass_classify_factor_combo_delegates_to_existing_impl(self):
        """must-pass：`classify_factor_combo` 与 `factor_combo.classify_market_states` 逐位相同。"""
        closes, highs, lows = _series(900)
        got = regime_eval.classify_factor_combo(closes, highs, lows)
        want = factor_combo.classify_market_states(closes)
        self.assertEqual(got, list(want))
        self.assertEqual(len(got), len(closes))

    def test_must_fail_classify_factor_combo_length_mismatch_raises(self):
        """must-fail：三序列不等长必须诚实失败（不得补零/截断对齐）。"""
        closes, highs, lows = _series(300)
        with self.assertRaises(ValueError):
            regime_eval.classify_factor_combo(closes, highs, lows[:-1])

    def test_must_pass_primary_really_switched_caliber(self):
        """must-pass：主口径真的换了尺子（同一行情下与诊断口径标签不同），不是别名。"""
        closes, highs, lows = _series(900)
        lab_primary = regime_eval.classify_factor_combo(closes, highs, lows)
        lab_diag = regime_eval.classify(closes, highs, lows)
        self.assertNotEqual(lab_primary, lab_diag)
        self.assertEqual(lab_diag, list(backtest_lib.state_labels(closes)))  # A 仍是诊断口径

    def test_must_pass_compute_primary_marks_and_keeps_all_keys(self):
        """must-pass：`compute_primary` 的键 = v1 全键 + v2 三键，且 `classifier` 标对。"""
        rows, closes, labels, result = _primary_fixture()
        highs = [float(x["high"]) for x in rows]
        lows = [float(x["low"]) for x in rows]
        out = regime_eval.compute_primary(result, closes, highs, lows, "trend_up")
        self.assertEqual(out["status"], "ok")
        for k in REQUIRED_KEYS + DIAGNOSTIC_KEYS + ("classifier", "inner_tpy_norm",
                                                    "tpy_norm_ge_gate"):
            self.assertIn(k, out)
        self.assertEqual(out["classifier"], "factor_combo")
        self.assertIsInstance(out["tpy_norm_ge_gate"], bool)
        self.assertTrue(out["specificity_ok"], out)

    def test_must_pass_compute_primary_no_gate_is_honest(self):
        """边界：无 `state_gate` ⇒ `no_gate`、不抛异常、v2 字段如实留空。"""
        closes, highs, lows = _series(300)
        out = regime_eval.compute_primary({"params": {}}, closes, highs, lows, "trend_up")
        self.assertEqual(out["status"], "no_gate")
        self.assertEqual(out["classifier"], "factor_combo")
        self.assertIsNone(out["inner_tpy_norm"])
        self.assertFalse(out["tpy_norm_ge_gate"])

    def test_must_fail_compute_primary_bad_frames_is_insufficient(self):
        """must-fail：行情长度不一致 ⇒ `insufficient`（诚实失败，不静默算错位）。"""
        rows, closes, labels, result = _primary_fixture()
        out = regime_eval.compute_primary(
            result, closes, closes[:-1], [float(x["low"]) for x in rows], "trend_up")
        self.assertEqual(out["status"], "insufficient")
        self.assertIsNone(out["inner_tpy_norm"])
        self.assertFalse(out["specificity_ok"])


class TestV2TpyNorm(unittest.TestCase):
    """D8：`inner_tpy_norm = inner_n / (在条件内停留的年数)`。"""

    def test_must_pass_tpy_norm_equals_inner_n_over_regime_years(self):
        """must-pass：逐位等于 `inner_n / (inner_bars / ppy)`（不是另写一套公式）。"""
        rows, closes, labels, result = _primary_fixture()
        n = len(closes)
        ppy = float(result["ppy"])
        warm = regime_eval.eval_window(n, ppy)
        out = regime_eval.compute_primary_with_labels(result, labels, "trend_up")
        inner_bars = sum(1 for i in range(warm, n) if labels[i] == "trend_up")
        self.assertGreater(inner_bars, 0)
        self.assertEqual(out["inner_bars"], inner_bars)
        self.assertEqual(out["inner_tpy_norm"],
                         round(out["inner_n"] / (inner_bars / ppy), 1))
        self.assertEqual(out["inner_tpy_norm"], out["inner_tpy"])   # 同一算式的显式命名

    def test_must_fail_tpy_norm_is_not_window_normalized(self):
        """must-fail：归一值**不得**等于全窗归一（后者是待弃用的观测口径）。"""
        rows, closes, labels, result = _primary_fixture()
        out = regime_eval.compute_primary_with_labels(result, labels, "trend_up")
        self.assertIsNotNone(out["inner_tpy_window"])
        self.assertGreater(out["inner_tpy_norm"], out["inner_tpy_window"])
        self.assertNotEqual(out["inner_tpy_norm"], out["inner_tpy_window"])

    def test_must_pass_ge_gate_flag_matches_value(self):
        """`tpy_norm_ge_gate` 必须与 `inner_tpy_norm >= 120` 严格一致（含 None 情形）。"""
        rows, closes, labels, result = _primary_fixture()
        out = regime_eval.compute_primary_with_labels(result, labels, "trend_up")
        self.assertEqual(out["tpy_norm_ge_gate"],
                         out["inner_tpy_norm"] is not None and out["inner_tpy_norm"] >= 120.0)
        blank = regime_eval.primary_blank("trend_up", "测试：不可评估")
        self.assertEqual(blank["status"], "insufficient")
        self.assertIsNone(blank["inner_tpy_norm"])
        self.assertFalse(blank["tpy_norm_ge_gate"])


class TestV2Sidecar(unittest.TestCase):
    """D6：侧车落盘（原子、不碰 done.json、失败可见且不阻断）。"""

    def test_must_pass_payload_shape(self):
        """侧车顶层 = `{cycle, classifier, items}`，元素含裁定 3 的 10 字段。"""
        item = regime_eval.sidecar_item(
            {"template": "t", "symbol": "S", "tf": "1h"}, {"gate": "trend_up", "inner_n": 3}, 0)
        for f in regime_eval.SIDECAR_ITEM_FIELDS:
            self.assertIn(f, item)
        payload = regime_eval.sidecar_payload(123, [item])
        self.assertEqual(payload["cycle"], 123)
        self.assertEqual(payload["classifier"], "factor_combo")
        self.assertEqual(len(payload["items"]), 1)
        self.assertEqual(payload["items"][0], item)

    def test_must_pass_write_sidecar_atomic_and_done_json_untouched(self):
        """must-pass：写侧车后 `done.json` 字节与 mtime 逐位不变，且无 tmp 残留。"""
        item = regime_eval.sidecar_item({"template": "t", "symbol": "S", "tf": "1h"},
                                        {"gate": "trend_up", "inner_n": 1}, 0)
        with _tempfile.TemporaryDirectory() as td:
            d = _Path(td)
            done = d / "done.json"
            done.write_bytes(b'{"done":true,"ok":1}')
            st0 = done.stat()
            self.assertTrue(_bt._write_regime_sidecar([item], 4242, d))
            side = d / "regime_eval.json"
            self.assertTrue(side.is_file())
            payload = _json.loads(side.read_text(encoding="utf-8"))
            self.assertEqual(payload, regime_eval.sidecar_payload(4242, [item]))
            self.assertEqual(done.read_bytes(), b'{"done":true,"ok":1}')
            self.assertEqual(done.stat().st_mtime_ns, st0.st_mtime_ns)
            self.assertEqual(sorted(p.name for p in d.iterdir()),
                             ["done.json", "regime_eval.json"])

    def test_must_fail_write_failure_warns_not_raises(self):
        """must-fail：目录不存在 ⇒ 返回 False + `log.warning`，**不抛**（不阻断回测）。"""
        with _tempfile.TemporaryDirectory() as td:
            missing = _Path(td) / "no_such_dir"
            with self.assertLogs("backtest", level=_logging.WARNING) as cm:
                ok = _bt._write_regime_sidecar([], 1, missing)
            self.assertFalse(ok)
            self.assertTrue(any("侧车落盘失败" in m for m in cm.output), cm.output)
            self.assertFalse(missing.exists())

    def test_must_pass_candidate_key_unique_and_never_none(self):
        """`candidate_key` 同批内唯一（带 idx）、永不返回 None（台账不可用也不静默丢字段）。"""
        r = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m", "params": {"a": 1}}
        k0 = regime_eval.candidate_key(r, 0)
        k1 = regime_eval.candidate_key(r, 1)
        self.assertNotEqual(k0, k1)
        self.assertTrue(k0.startswith("factor_combo@BTCUSDT@5m"))
        self.assertIsNotNone(regime_eval.candidate_key({}, None))
        self.assertIsNotNone(regime_eval.candidate_key("not-a-dict", 7))

    def test_must_pass_v2_upgrades_memory_and_sidecar_matches(self):
        """D6+D7+D8 端到端：内存 `regime_eval` 换成 B 口径、A 留在诊断键、侧车逐字段一致。"""
        rows, closes, labels, result = _primary_fixture()
        # 模拟 v1 已经打好的 A 口径标签
        result["regime_eval"] = {"status": "ok", "gate": "trend_up", "inner_n": 999,
                                 "specificity_ok": False}
        orig = _bt_data_get_bars()
        try:
            _bt_set_get_bars(lambda sym, tf, window=None: (list(rows), "test"))
            with _tempfile.TemporaryDirectory() as td:
                d = _Path(td)
                (d / "done.json").write_bytes(b'{"done":true}')
                items = _bt._regime_eval_v2([result], 5555, d)
                self.assertEqual(len(items), 1)
                tag = result["regime_eval"]
                self.assertEqual(tag["classifier"], "factor_combo")
                self.assertEqual(tag["status"], "ok")
                self.assertTrue(tag["specificity_ok"], tag)
                self.assertEqual(result["regime_eval_diag"]["classifier"], "state_labels")
                self.assertEqual(result["regime_eval_diag"]["inner_n"], 999)
                payload = _json.loads((d / "regime_eval.json").read_text(encoding="utf-8"))
                self.assertEqual(payload["cycle"], 5555)
                self.assertEqual(payload["classifier"], "factor_combo")
                item = payload["items"][0]
                for f in regime_eval.SIDECAR_ITEM_FIELDS:
                    if f == "key":
                        continue
                    self.assertEqual(item[f], tag.get(f), f)   # 侧车 = 内存标签，逐字段
                self.assertEqual(item["status"], tag["status"])
                self.assertGreaterEqual(item["inner_tpy_norm"], 120.0)
                self.assertTrue(item["specificity_ok"])
                self.assertEqual((d / "done.json").read_bytes(), b'{"done":true}')
        finally:
            _bt_restore_get_bars(orig)

    def test_must_pass_v2_no_gated_candidates_writes_empty_items(self):
        """无有效门控候选 ⇒ 侧车照样落盘（items=[]），不因"没东西"而静默不写。"""
        results = [{"symbol": "X", "tf": "1h", "params": {}}]
        orig = _bt_data_get_bars()
        try:
            with _tempfile.TemporaryDirectory() as td:
                d = _Path(td)
                items = _bt._regime_eval_v2(results, 7, d)
                self.assertEqual(items, [])
                payload = _json.loads((d / "regime_eval.json").read_text(encoding="utf-8"))
                self.assertEqual(payload, {"cycle": 7, "classifier": "factor_combo",
                                           "items": []})
        finally:
            _bt_restore_get_bars(orig)

    def test_must_fail_v2_disabled_by_env_writes_nothing(self):
        """逃生开关：`TRADING_REGIME_TAG=0` ⇒ 不升级、不落盘（返回 None）。"""
        prev = os.environ.get(_bt.REGIME_TAG_ENV)
        os.environ[_bt.REGIME_TAG_ENV] = "0"
        try:
            with _tempfile.TemporaryDirectory() as td:
                d = _Path(td)
                self.assertIsNone(_bt._regime_eval_v2([{"symbol": "X", "tf": "1h",
                                                        "params": {"state_gate": "trend_up"}}],
                                                      8, d))
                self.assertFalse((d / "regime_eval.json").exists())
        finally:
            if prev is None:
                os.environ.pop(_bt.REGIME_TAG_ENV, None)
            else:
                os.environ[_bt.REGIME_TAG_ENV] = prev

    def test_must_pass_v2_wired_into_run_and_never_writes_done_json(self):
        """交付判据：`run()` 里**真的调了** v2（防"装了没上膛"），且追加段不写 done.json。"""
        path = os.path.join(AGENT, "nodes", "backtest.py")
        with open(path, encoding="utf-8") as f:
            src = f.read()
        self.assertIn('_regime_eval_v2(prev["results"], state.get("cycle"), outdir)', src)
        appended = src.split("条件内评估 v2（2026-10-31", 1)
        self.assertEqual(len(appended), 2, "追加段标记缺失——有人改动了 v1 的既有代码")
        # 判据量的是"有没有拿 done.json 当写入目标"，不是"有没有提过这个词"
        # （注释里写"不重写 done.json"是纪律声明，不应把它当违规）。
        self.assertNotIn('"done.json"', appended[1])
        # 判据量的是"调用形式"，不是"这个词出现几次"（注释也会提它）
        self.assertEqual(appended[1].count("from state import write_json_atomic"), 1)
        self.assertIn("write_json_atomic(path, payload)", appended[1])
        self.assertIn("os.path.join(os.fspath(outdir), REGIME_SIDECAR_NAME)", appended[1])
        self.assertIn('REGIME_SIDECAR_NAME = "regime_eval.json"', appended[1])


# ── 行情注入的小工具：只在测试进程内替换 `data.get_bars`，用完立刻还原 ──────────
def _bt_data_get_bars():
    import data as _data
    return _data.get_bars


def _bt_set_get_bars(fn):
    import data as _data
    _data.get_bars = fn


def _bt_restore_get_bars(orig):
    import data as _data
    _data.get_bars = orig
