#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-135 / UPGRADE v5.0 验收锁 A4 —— `trail_act` 1R 缓冲防锁喉锁。

## 锁什么（SPEC §5.1 第 4 条，原文判据）

`sl=0.03, trail=0.01`（`trail < sl`）且**未显式传入 `trail_act`**。场景①：建仓首根 bar
浮盈 `+0.5%`（未达 1R=+3%）后回撤 `-1.5%`。硬判据：**该仓位不被移动止损提前扫出**
（v4 行为：trail_act 缺省 0 ⇒ 建仓首根浮盈 0 就激活追踪 ⇒ trail 线 = 高点*0.99 被首轮回撤
击穿 ⇒ 高频假止损，把初始止损架空成"锁喉"）。只有当浮盈曾达 `>= +3.0%`（1R）后回撤
`1.0%` 才触发 trail 平仓。

## 可观测口径（先读码再断言，backtest_lib.py ~:1409-1414 / ~:1335）

    if active_trail_pct > 0 and not (trail_act and trail_act > 0):
        active_trail_act = max(active_sl_pct or 0.0, 0.008)     # ← 1R 缓冲（陷阱 4）
    trail_active = extreme >= entry * (1 + active_trail_act)    # 达到缓冲才激活
    trail_px    = extreme * (1 - active_trail_pct)              # 单调上移，Phase A 判触线
⇒ sl=0.03 时缓冲恰 = 1R = +3%。判据：
  ① 主判据（防锁喉）：浮盈峰值 +0.5% < 1R ⇒ trail 永不激活 ⇒ 持仓穿越 -1.5% 回撤存活
     （pos_trace 全 1、无 exit、trades == 0）。
  ①b 边界：浮盈峰值 +2.9%（< 1R）后回撤至「若激活就会被扫出」的价位 ⇒ 仍存活
     ——把激活阈值钉死在 1R 而不是「某个任意缓冲」。
  ② 正判据：浮盈峰值 +3.1%（≥ 1R）后回撤 1.0% ⇒ exit_kind == "trail" 必须触发
     ——证明缓冲不会让 trail 永远失效。
  ③ 对照（判据有牙）：同一场景①数据显式传 `trail_act=0.0001`（绕过缓冲分支）⇒
     **必须**被提前扫出（exit_kind == "trail"）——证明「存活」不是数据本身太平庸，
     而是缓冲在起作用；若缓冲被删，① 的存活转红。

两层：直调 `_simulate`（缓冲逻辑本体）+ 端到端 `run_backtest`（params 不含 trail_act ⇒
`trail_act=None` 透传 ⇒ 缓冲在真实链路上生效）。

纯 Python 3.11 标准库 + 被测模块；合成数据全内存；无网络/LLM/随机；不写运行时目录。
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

SL = 0.03
TRAIL = 0.01
ENTRY = 100.0          # 开仓价（rows 工程：open[3] = 100.0）


# ---------------------------------------------------------------------------
# 场景数据工程：bar3 开仓（sig[2]=+1），bar4 造浮盈峰值，bar5 起回撤
# ---------------------------------------------------------------------------

def mkrows(bars):
    """bars: [(high, low, close), ...]（open = 前收，bar0 自闭合）。ts 单调递增。"""
    import datetime as dt
    base = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
    rows = []
    prev = ENTRY
    for i, (h, lo, c) in enumerate(bars):
        o = prev if i else ENTRY
        rows.append({"ts": (base + dt.timedelta(minutes=5 * i)).isoformat(),
                     "open": o, "high": h, "low": lo, "close": c, "volume": 1000.0})
        prev = c
    return rows


# 时序（撮合语义，backtest_lib _simulate docstring）：sig[i] 基于 close_i，仓位在
# open[i+1] 起生效 ⇒ sig[2]=+1 ⇒ bar3 开仓（entry=open[3]=100）；首根**持有** bar 是
# bar4（Phase A/B 自 bar4 才跑），故浮盈峰值必须造在 index 4、回撤在 index 5。
_PRE = [(ENTRY * 1.001, ENTRY * 0.9999, ENTRY)] * 3      # bar0..2 平盘（close=100 ⇒ open[3]=100）
_ENTRY_BAR = (ENTRY * 1.001, ENTRY * 0.9999, ENTRY)      # bar3 开仓 bar（Phase A/B 不跑）


def bars_survive():
    """场景①：bar4 浮盈 +0.5%（peak<1R），bar5 回撤 -1.5%（未触 -3% 初始止损），此后横盘。"""
    return (_PRE + [_ENTRY_BAR,
                    (ENTRY * 1.005, ENTRY * 0.999, ENTRY * 1.002),   # bar4 peak +0.5%
                    (ENTRY * 1.004, ENTRY * 0.985, ENTRY * 0.986),   # bar5 回撤 -1.5%
                    ] + [(ENTRY * 0.995, ENTRY * 0.984, ENTRY * 0.985)] * 16)  # bar6.. 横盘


def bars_below_1r_boundary():
    """场景①b：bar4 peak +2.9%（<1R），bar5 回撤至 entry*1.015 —— 若 trail 已被激活，
    trail_px = 1.029*0.99 = 1.01871 < 1.015 会被扫出；缓冲正确时必须存活。"""
    return (_PRE + [_ENTRY_BAR,
                    (ENTRY * 1.029, ENTRY * 0.999, ENTRY * 1.026),   # bar4 peak +2.9%
                    (ENTRY * 1.026, ENTRY * 1.015, ENTRY * 1.016),   # bar5 回撤（<trail 线若激活）
                    ] + [(ENTRY * 1.016, ENTRY * 1.014, ENTRY * 1.015)] * 16)


def bars_trail_fires():
    """场景②：bar4 peak +3.1%（≥1R）⇒ trail_px = 1.031*0.99 = 1.02069；bar5 low 1.0205
    击穿 trail 线 ⇒ trail 平仓（回撤 1.0%，未触初始止损 0.97）。"""
    return (_PRE + [_ENTRY_BAR,
                    (ENTRY * 1.031, ENTRY * 1.028, ENTRY * 1.030),   # bar4 peak +3.1%
                    (ENTRY * 1.030, ENTRY * 1.0205, ENTRY * 1.021),  # bar5 回撤 1.0%
                    ] + [(ENTRY * 1.020, ENTRY * 1.018, ENTRY * 1.019)] * 16)


SIG_HOLD = [0, 0] + [1] * 22        # 持续 +1：出场只由出场几何决定（hold_mode=True）


def _sim(rows, **kw):
    eq, rets, trades, bh = B._simulate(rows, SIG_HOLD, sl_pct=SL, trail_pct=TRAIL,
                                       hold_mode=True, **kw)
    return eq, trades


# ---------------------------------------------------------------------------
# 直调 _simulate —— 缓冲逻辑本体
# ---------------------------------------------------------------------------

class TestTrailActBuffer(unittest.TestCase):

    def test_scenario1_not_whipsawed_below_1r(self):
        """主判据（防锁喉）：首根浮盈 +0.5% 未达 1R ⇒ 不得被移动止损扫出。"""
        eq, trades = _sim(mkrows(bars_survive()))
        self.assertEqual(len(trades), 0,
                         f"浮盈未达 1R 就被扫出（v4 锁喉行为回归）：{list(trades)}")

    def test_scenario1b_activation_threshold_is_exactly_1r(self):
        """边界：peak +2.9%（<1R）+ 回撤至『若激活必被扫出』的价位 ⇒ 必须存活
        ——把激活阈值钉死在 1R，而非任意缓冲。"""
        rows = mkrows(bars_below_1r_boundary())
        # 数学前提：若缓冲失效（trail_act=0），本数据必然触发 trail（给得出 1）
        _, trades_v4 = _sim(rows, trail_act=0.0001)
        self.assertEqual(len(trades_v4), 1)
        self.assertEqual(trades_v4[0][3], "trail", "边界数据的『会扫出』前提不成立 ⇒ 判据空转")
        # v5 缓冲：未达 1R ⇒ 不激活 ⇒ 存活
        _, trades_v5 = _sim(rows)
        self.assertEqual(len(trades_v5), 0, "peak < 1R 却触发了 trail ⇒ 缓冲阈值低于 1R")

    def test_scenario2_trail_fires_after_1r(self):
        """正判据：浮盈曾达 ≥ +3.0%（1R）后回撤 1.0% ⇒ trail 必须平仓（缓冲非永久失效）。"""
        eq, trades = _sim(mkrows(bars_trail_fires()))
        self.assertEqual(len(trades), 1, "1R 后回撤必须触发 trail 平仓")
        self.assertEqual(trades[0][3], "trail")
        self.assertEqual(trades[0][1], 5, "trail 应在回撤 bar（bar5）触发")

    def test_control_without_buffer_gets_whipsawed(self):
        """对照（判据有牙）：同场景①数据显式传 trail_act=0.0001（绕过缓冲）⇒ 必须被扫出。"""
        eq, trades = _sim(mkrows(bars_survive()), trail_act=0.0001)
        self.assertEqual(len(trades), 1, "无缓冲对照数据未被扫出 ⇒ 场景①『存活』判据空转")
        self.assertEqual(trades[0][3], "trail")
        self.assertEqual(trades[0][1], 5)


# ---------------------------------------------------------------------------
# 端到端 run_backtest —— params 不传 trail_act ⇒ None 透传 ⇒ 缓冲在真实链路生效
# ---------------------------------------------------------------------------

def f_ramp_d135a4(closes, p):
    return [float(i) for i in range(len(closes))]


_FACTORS_D135A4 = {"syn_ramp_d135a4": f_ramp_d135a4}


def _loader(name):
    return _FACTORS_D135A4.get(name)


def _spec(extra=None):
    p = {"factors": [{"name": "syn_ramp_d135a4", "weight": 1.0, "direction": 1}],
         "method": "weighted_score", "score_threshold": 0.5, "z_window": 20,
         "direction_mode": "long", "risk_filters": {}, "sl": SL, "trail": TRAIL}
    if extra:
        p.update(extra)
    return {"template": "factor_combo", "symbol": "SYNTHUSDT", "tf": "5m", "params": p}


def _e2e_rows():
    """与 bars_survive 同形态（entry=open[3]=100，peak 在 bar4，回撤在 bar5）。"""
    import datetime as dt
    base = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
    spec_bars = ([(1.001, 0.9999, 1.0)] * 3
                 + [(1.001, 0.9999, 1.0),                 # bar3 开仓 bar
                    (1.005, 0.999, 1.002),                # bar4 peak +0.5%
                    (1.004, 0.985, 0.986)]                # bar5 回撤 -1.5%
                 + [(0.995, 0.984, 0.985)] * 18)          # bar6.. 横盘
    rows = []
    prev = 100.0
    for i, (h_m, l_m, c_m) in enumerate(spec_bars):
        o = prev
        rows.append({"ts": (base + dt.timedelta(minutes=5 * i)).isoformat(),
                     "open": o, "high": 100.0 * h_m, "low": 100.0 * l_m,
                     "close": 100.0 * c_m, "volume": 1000.0})
        prev = rows[-1]["close"]
    return rows


class TestTrailActBufferEndToEnd(unittest.TestCase):

    def _run(self, extra=None):
        B.clear_backtest_caches()
        factor_combo.clear_factor_caches()
        spy = mock.MagicMock()
        orig = B._simulate

        def spy_fn(rows, sig, **kw):
            res = orig(rows, sig, **kw)
            spy.calls.append({"pos": list(res.pos_trace), "td": list(res.trades_detail)})
            return res

        spy.calls = []
        with mock.patch.object(factor_combo, "_load_factor_function", side_effect=_loader), \
             mock.patch.object(B, "_simulate", side_effect=spy_fn):
            out = B.run_backtest(_e2e_rows(), _spec(extra), mode="full")
        return out, spy.calls[0]

    def test_e2e_buffer_survives_below_1r(self):
        """端到端：params 无 trail_act ⇒ 缓冲生效 ⇒ 浮盈 <1R 不被扫出（持仓存活到数据末尾）。"""
        out, cap = self._run()
        trail_exits = [t for t in cap["td"] if t["exit_kind"] == "trail"]
        self.assertEqual(trail_exits, [],
                         f"端到端仍被移动止损锁喉: {trail_exits}")
        self.assertTrue(all(v == 1 for v in cap["pos"][-6:]),
                        f"仓位未存活到数据末尾: {cap['pos'][-8:]}")

    def test_e2e_control_trail_act_passed_through(self):
        """端到端对照：params 显式 trail_act=0.0001 ⇒ 透传进撮合层 ⇒ 同数据被 trail 扫出
        ——证明端到端链路上 trail_act 参数真实接线（不是被引擎吞掉）。"""
        out, cap = self._run(extra={"trail_act": 0.0001})
        trail_exits = [t for t in cap["td"] if t["exit_kind"] == "trail"]
        self.assertEqual(len(trail_exits), 1,
                         "显式 trail_act 未透传到撮合层 ⇒ 参数链路断裂")


if __name__ == "__main__":
    unittest.main(verbosity=2)
