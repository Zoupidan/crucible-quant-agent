#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-135 / UPGRADE v5.0 验收锁 A1 —— 止损后禁止盲目重入锁。

## 锁什么（SPEC §5.1 第 1 条，原文判据）

多头在早期 bar 入场（+1）、中途某 bar 盘中触及 sl 止损、其后**原始因子条件持续满足**
（默认 hold 语义：v5.0 由 `run_backtest` 注入 `_signal_mode="pulse"` + `_simulate(hold_mode=True)`
承担）。硬判据：**止损平仓后、原始脉冲未归零重发前，后续持仓严格为 0，且 `trades == 1`**
——绝不发生次根 bar 连续重入止损（陷阱 6：隐性抽水机）。

## 为什么需要这个文件

v5.0 之前信号层 `_persist_direction` 前向填充 + 撮合层无状态，止损后次根 bar 信号仍非零
就立刻重入。v5.0 把持仓状态机下放到 `_simulate`（`locked_dir` 同向重入锁，
backtest_lib.py ~:1378-1397）：退出即锁刚退出的方向，直到原始脉冲**先归零/反向**才解锁。
本文件把「锁真的锁得住」钉成机械判据。

## 判据怎么才能变红（自证，本仓库方法论 §9 #39 / test_families_axis 文件头）

1. **正例与反例同在**：主判据场景（脉冲持续 ⇒ 止损后持仓恒 0）与对照场景
   （脉冲先归零再重发 ⇒ **必须**重新建仓）在同一段代码里跑。对照场景证明
   观测机器有能力看到「再入场」（pos_trace 翻 1、交易数 > 1）——于是主场景里
   「持仓恒 0」不是「引擎根本不建仓」的空转绿。
2. **前提显式断言**：主场景里断言 `sig[j] == +1`（j 从首次点火到数据末尾），
   即「原始脉冲未归零重发」这一前提成立——前提不成立时判据自动空转，必须先红在这里。
3. **判据的已知答案自检**（`TestComparators`）：`_positions_after` / `_sig_premise_holds`
   对已知输入给出已知输出。
4. 若实现回退（锁被删），主场景的 `pos_trace[exit_bar-1:]` 会出现 1、`trades` 变 >1
   ⇒ 两条断言同时转红。
5. **`out["trades"]==1` 的独立变红能力（V4 复核修复）**：主场景在 bar45 增设
   第二个触损低点（`CRASH_MAIN_BAR2`）。v4 语义（无 `locked_dir`/`hold_mode`）下
   盲重入 bar31 开仓 @≈103.0（sl_px≈99.91）⇒ bar45 盘中触损平仓 ⇒ `out["trades"]==2`；
   v5 锁定后持仓恒 0，bar45 低点不可达 ⇒ `trades` 仍==1。此前 `trades==1` 对 v4 盲
   （盲重入的仓位到数据末尾未闭合、不进 trades 计数），只靠 pos_trace 承重——现在
   这条断言自己就能抓锁回退。v4 对照实测见本文件交付记录（外部 %TEMP% 参考模拟器）。

两层验证：① 端到端 `run_backtest`（factor_combo 族 + mock 合成因子，规格要求，必做）；
② 直调 `_simulate` 用手工脉冲序列验证 `locked_dir` 状态机本体。

纯 Python 3.11 标准库 + 被测模块；合成数据全内存；不写任何运行时目录；无网络/LLM/随机。
"""
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import backtest_lib as B  # noqa: E402
import factor_combo  # noqa: E402

SL_PCT = 0.03          # 初始止损 3%
CRASH_MAIN_BAR = 30    # 主场景：bar 30 盘中触及止损（>= warm=19 ⇒ out["trades"] 可见）
CRASH_MAIN_BAR2 = 45   # 主场景第二触损低点：v4 盲重入（bar31 开仓 @≈103.0，sl_px≈99.91）
                       # 在此盘中触损平仓 ⇒ v4 语义下 out["trades"]==2；v5 锁定后持仓恒 0，
                       # 此低点不可达 ⇒ trades 仍==1。给 trades==1 断言独立变红能力（V4 复核）。
N_MAIN = 60            # 主场景 bar 数（warm = min(59//3, ppy) = 19）
N_CTRL = 95            # 对照场景 bar 数（warm = 31）


# ---------------------------------------------------------------------------
# 合成 K 线与合成因子（确定性，自变量是下标不是价格 ⇒ 因子条件与价格触发解耦）
# ---------------------------------------------------------------------------

def mkrows(closes, lows=None):
    """closes → rows（open=前收；lows 可逐根覆盖，工程化止损触发）。ts 单调递增。"""
    import datetime as dt
    base = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
    rows = []
    prev = closes[0]
    for i, c in enumerate(closes):
        o = prev
        lo = lows[i] if lows is not None else min(o, c) * 0.999
        rows.append({"ts": (base + dt.timedelta(minutes=5 * i)).isoformat(),
                     "open": o, "high": max(o, c) * 1.001, "low": lo,
                     "close": float(c), "volume": 1000.0})
        prev = c
    return rows


def f_ramp_d135a1(closes, p):
    """线性爬坡因子：rolling_zscore 恒 ≈ +1.65 ⇒ 原始脉冲自 warmup 起**连续 +1 不归零**。"""
    return [float(i) for i in range(len(closes))]


def f_pause_d135a1(closes, p):
    """爬坡(0..29) → 平台(30..69, z 衰减到 0 ⇒ 脉冲归零) → 再爬坡(70.., 脉冲重发)。"""
    out = []
    for i in range(len(closes)):
        if i < 30:
            out.append(float(i))
        elif i < 70:
            out.append(29.0)
        else:
            out.append(float(i - 40))
    return out


_FACTORS_D135A1 = {"syn_ramp_d135a1": f_ramp_d135a1, "syn_pause_d135a1": f_pause_d135a1}


def _loader(name):
    return _FACTORS_D135A1.get(name)


def _params(factor_name):
    return {"factors": [{"name": factor_name, "weight": 1.0, "direction": 1}],
            "method": "weighted_score", "score_threshold": 0.5, "z_window": 20,
            "direction_mode": "long", "risk_filters": {}, "sl": SL_PCT}


def _spec(factor_name):
    # SYNTHUSDT：资金费缓存不存在 ⇒ 回退常量费率，测试完全离线确定
    return {"template": "factor_combo", "symbol": "SYNTHUSDT", "tf": "5m",
            "params": _params(factor_name)}


class _SimSpy:
    """包装 `backtest_lib._simulate`：透传真实计算，同时捕获 sig / pos_trace / trades_detail。"""

    def __init__(self):
        self.sig = None
        self.pos = None
        self.td = None
        self._orig = B._simulate

    def __call__(self, rows, sig, **kw):
        res = self._orig(rows, sig, **kw)
        self.sig = list(sig)
        self.pos = list(res.pos_trace)
        self.td = list(res.trades_detail)
        return res


def _run_e2e(rows, spec):
    """端到端 run_backtest（mode="full" 避免锁定段截断），返回 (out, spy)。"""
    B.clear_backtest_caches()
    factor_combo.clear_factor_caches()
    spy = _SimSpy()
    with mock.patch.object(factor_combo, "_load_factor_function", side_effect=_loader), \
         mock.patch.object(B, "_simulate", side_effect=spy):
        out = B.run_backtest(rows, spec, mode="full")
    return out, spy


# ---------------------------------------------------------------------------
# 比较器（判据自身的已知答案自检）
# ---------------------------------------------------------------------------

def _positions_after(pos_trace, exit_bar):
    """止损 bar（含）之后的持仓序列。pos_trace[k] ↔ bar k+1（撮合层循环 i=1..n-2）。"""
    return pos_trace[max(exit_bar - 1, 0):]


def _sig_premise_holds(sig, first_fire, expect):
    """前提检查：原始脉冲从 first_fire 起到数据末尾是否恒为 expect（±1 / 0 混合恒 False）。"""
    return all(v == expect for v in sig[first_fire:])


class TestComparators(unittest.TestCase):
    """判据的已知答案测试——没有这一节，下面的「恒 0」可能是空转绿。"""

    def test_positions_after_known_answers(self):
        # pos_trace[k] ↔ bar k+1 ⇒ _positions_after(t, exit_bar) = t[exit_bar-1:]
        self.assertEqual(_positions_after([0, 1, 1, 0, 0], 4), [0, 0])   # 止损 bar 起全 0
        self.assertEqual(_positions_after([0, 1, 1, 0, 0], 2), [1, 1, 0, 0])
        self.assertEqual(_positions_after([0, 1, 1, 0, 0], 1), [0, 1, 1, 0, 0])
        self.assertEqual(_positions_after([1, 0], 5), [])   # 越界 → 空

    def test_sig_premise_known_answers(self):
        self.assertTrue(_sig_premise_holds([0, 0, 1, 1, 1], 2, 1))
        self.assertFalse(_sig_premise_holds([0, 0, 1, 1, 0], 2, 1))  # 中途归零 ⇒ 前提不成立
        self.assertTrue(_sig_premise_holds([0, -1, -1], 1, -1))


# ---------------------------------------------------------------------------
# 第 ② 层：直调 _simulate —— locked_dir 状态机本体
# ---------------------------------------------------------------------------

class TestSimulateStateMachine(unittest.TestCase):
    """手工脉冲序列直灌撮合层，hold_mode=True（与 v5.0 run_backtest 注入路径同参）。"""

    def _rows_flat(self, n=25, crash_bar=8, crash_low=96.0, entry_ref=100.0):
        closes = [100.0] * n
        lows = [min(closes[i - 1] if i else 100.0, closes[i]) * 0.999 for i in range(n)]
        lows[crash_bar] = crash_low            # 盘中触及 entry*(1-4%) < sl(3%)
        return mkrows(closes, lows=lows)

    def test_sl_exit_locks_direction_until_pulse_reset(self):
        # sig: bar2 首次 +1 ⇒ bar3 开仓；bar8 触损；其后脉冲**保持 +1 不归零**
        sig = [0, 0] + [1] * 23
        spy = _SimSpy()
        with mock.patch.object(B, "_simulate", side_effect=spy):
            eq, rets, trades, bh = B._simulate(self._rows_flat(), sig, sl_pct=SL_PCT,
                                               hold_mode=True)
        self.assertEqual(len(trades), 1, "脉冲持续期止损后不得再出第二笔交易")
        self.assertEqual(trades[0][3], "sl")
        after = _positions_after(spy.pos, 8)
        self.assertTrue(all(v == 0 for v in after),
                        f"止损后（脉冲未归零）持仓必须恒 0，实测 {after}")
        # 前提显式断言：原始脉冲从点火到末尾恒 +1（前提不成立判据空转）
        self.assertTrue(_sig_premise_holds(sig, 2, 1))

    def test_pulse_reset_then_refire_allows_fresh_entry(self):
        # 对照（防过度锁死）：脉冲在 bar10..11 归零 ⇒ 解锁；bar12 重发 +1 ⇒ 必须允许再入场
        sig = [0, 0] + [1] * 8 + [0, 0] + [1] * 13
        spy = _SimSpy()
        with mock.patch.object(B, "_simulate", side_effect=spy):
            eq, rets, trades, bh = B._simulate(self._rows_flat(), sig, sl_pct=SL_PCT,
                                               hold_mode=True)
        self.assertGreaterEqual(len(trades), 1)
        self.assertEqual(trades[0][3], "sl")
        # bar13 起重新建仓（重发脉冲的次根开盘）：pos_trace[12]（↔ bar13）必须为 1
        self.assertEqual(spy.pos[12], 1,
                         "脉冲归零重发后必须允许再入场——锁只挡未重置的同向重入")
        self.assertTrue(any(v == 1 for v in spy.pos[12:]), "再入场后应有真实持仓")

    def test_this_lock_can_go_red(self):
        """反向锁：对照场景证明「持仓恒 0」这条断言有能力给出 1（观测机器活着）。"""
        sig = [0, 0] + [1] * 8 + [0, 0] + [1] * 13
        spy = _SimSpy()
        with mock.patch.object(B, "_simulate", side_effect=spy):
            B._simulate(self._rows_flat(), sig, sl_pct=SL_PCT, hold_mode=True)
        after = _positions_after(spy.pos, 8)
        # 同一条 _positions_after 断言在对照数据上必须能看到 1 —— 否则主判据是空转绿
        self.assertIn(1, after, "对照场景看不到再入场 ⇒ 主判据失去变红能力")


# ---------------------------------------------------------------------------
# 第 ① 层：端到端 run_backtest（规格要求的必做层）
# ---------------------------------------------------------------------------

class TestEndToEndNoBlindReentry(unittest.TestCase):

    def test_no_blind_reentry_after_stop_e2e(self):
        """主判据：脉冲持续 ⇒ 止损后持仓恒 0 且 trades == 1（SPEC §5.1 A1）。

        fixture 含 bar45 第二触损低点（CRASH_MAIN_BAR2）：v4 盲重入语义下会在
        bar31 重新建仓、bar45 触损平仓 ⇒ out["trades"]==2，而 v5 锁定 ⇒ 仍==1
        ⇒ 本断言对「锁回退为 v4 盲重入」有独立变红能力（此前对 v4 盲、只靠
        pos_trace 承重，V4 复核指出）。判据自证能变红：变体模拟见模块 docstring 第 5 条。
        """
        closes = [100.0 + 0.1 * i for i in range(N_MAIN)]
        lows = [min(closes[i - 1] if i else 100.0, closes[i]) * 0.999
                for i in range(N_MAIN)]
        lows[CRASH_MAIN_BAR] = 95.0        # 盘中触损（entry≈100.2，sl_px≈97.19）
        lows[CRASH_MAIN_BAR2] = 99.5       # 第二触损低点：只可达于 v4 盲重入的仓位
                                           # （entry≈103.0 ⇒ sl_px≈99.91 ≥ 99.5）；
                                           # v5 锁定 ⇒ 持仓恒 0 ⇒ 此低点对 v5 无影响。
        out, spy = _run_e2e(mkrows(closes, lows=lows), _spec("syn_ramp_d135a1"))

        td = spy.td
        self.assertEqual(len(td), 1, f"脉冲持续期只允许 1 笔交易，实测 {len(td)}")
        self.assertEqual(td[0]["exit_kind"], "sl", "该笔交易必须由止损触发离场")
        self.assertEqual(out["trades"], 1, "评估窗交易数必须为 1（无止损后重入）")
        # 前提 1：原始脉冲自点火起恒 +1（未归零重发）
        self.assertTrue(_sig_premise_holds(spy.sig, 2, 1),
                        f"本场景前提被破坏：脉冲中途归零 {spy.sig}")
        # 硬判据：止损 bar 起持仓严格为 0
        after = _positions_after(spy.pos, td[0]["exit_bar"])
        self.assertTrue(all(v == 0 for v in after),
                        f"止损后持仓必须恒 0（盲目重入 = 锁失效），实测 {after}")
        # 前提 2：止损发生在评估窗内（否则 out["trades"]==1 是窗口口径的空转绿）
        warm = min((N_MAIN - 1) // 3, max(210, int(B._ppy(mkrows(closes)))))
        self.assertGreaterEqual(td[0]["exit_bar"], warm)

    def test_pulse_reset_then_refire_reenters_e2e(self):
        """对照（防过度锁死）：脉冲先归零再重发 ⇒ 必须允许再次建仓（交易数 > 1）。"""
        closes = [100.0 + 0.1 * i for i in range(N_CTRL)]
        lows = [min(closes[i - 1] if i else 100.0, closes[i]) * 0.999
                for i in range(N_CTRL)]
        lows[33] = 95.0                    # 第一笔止损
        lows[85] = 95.0                    # 第二笔也止损（保证第二笔在数据内闭合）
        out, spy = _run_e2e(mkrows(closes, lows=lows), _spec("syn_pause_d135a1"))

        td = spy.td
        self.assertEqual(out["trades"], 2, f"归零重发后必须再入场，实测交易数 {out['trades']}")
        self.assertEqual([t["exit_kind"] for t in td], ["sl", "sl"])
        e1, x1 = td[0]["entry_bar"], td[0]["exit_bar"]
        e2, x2 = td[1]["entry_bar"], td[1]["exit_bar"]
        self.assertLess(x1, e2, "第二笔必须晚于第一笔的止损离场")
        # 关键前提：两次入场之间原始脉冲确实归零过（证明再入场走的是「重置后重发」，
        # 而不是未重置的盲目重入——后者正是本锁要禁止的行为）
        gap_sig = spy.sig[x1:e2]
        self.assertIn(0, gap_sig,
                      f"两笔入场之间脉冲未归零（{gap_sig}）⇒ 这是对照场景设计错误，非锁行为")
        # 且重入后的持仓轨迹确实翻 1
        self.assertEqual(spy.pos[e2 - 1], 1, "重发脉冲的次根开盘必须真实建仓")

    def test_this_lock_can_go_red_e2e(self):
        """反向锁（e2e 层）：同一条「trades==N」断言在对照数据上必须给得出 2。"""
        closes = [100.0 + 0.1 * i for i in range(N_CTRL)]
        lows = [min(closes[i - 1] if i else 100.0, closes[i]) * 0.999
                for i in range(N_CTRL)]
        lows[33] = 95.0
        lows[85] = 95.0
        out, spy = _run_e2e(mkrows(closes, lows=lows), _spec("syn_pause_d135a1"))
        self.assertGreater(out["trades"], 1, "对照场景交易数必须 >1 ⇒ 主判据有变红能力")


if __name__ == "__main__":
    unittest.main(verbosity=2)
