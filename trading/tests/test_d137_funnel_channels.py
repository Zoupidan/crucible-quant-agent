#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-137 —— `funnel_ledger` 结构过滤行的**三分口径 + 零轮归因**机械锁。

## 锁什么（对应 D-136 §96 §4⑥ 与「零轮率 29% 不可归因」）

1. **三分口径互斥完备**：`atr_out + fixed_out + none_out == out`。
   旧实现 `fixed_out = 「非 ATR」` 把「一个出场键都没有」也算成「固定」——
   标签失真（D-071 形态）。现在 `none_out` 单列。
2. **零轮可归因**：`channel_stats` 非空时，**即使一条都没剔除也写一行**。
   旧实现只在 `dropped` 非空时落账 ⇒ 「本轮什么都没产出」永远查无实据
   （零轮率 29% 无法归因的直接原因）。
3. **检验调用不落账**：`cycle` 非正整数时不写（既有纪律，不得放宽）。

## 为什么用「空 factors 的 spec」做材料

`_filter_structurally_degenerate` 只对 `len(factors) >= 2` 的组合算结构；
本判据测的是**记账形状**而非结构判据 ⇒ 用空 factors 让函数走
「不属本过滤范围 ⇒ 原样保留」分支，**零行情读取、零 data 缓存写入**
（事故 7 / 闸门 15 的雷区）。
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for _p in (AGENT, os.path.join(AGENT, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nodes.strategy as strategy  # noqa: E402


def _spec(params):
    return {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m",
            "params": dict(params, factors=[])}


PURE_ATR = _spec({"sl_atr": 1.5, "tp_atr": 4.5, "trail_atr": 2.0})
FIXED = _spec({"sl": 0.018, "tp": 0.054, "trail": 0.018})
NONE = _spec({"score_threshold": 0.65})


class TestFunnelChannelRow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d137_funnel_")
        self.addCleanup(self.tmp.cleanup)
        self._orig = strategy.D_EVOLUTION
        strategy.D_EVOLUTION = Path(self.tmp.name)
        self.addCleanup(lambda: setattr(strategy, "D_EVOLUTION", self._orig))

    def _rows(self):
        p = Path(self.tmp.name) / "funnel_ledger.jsonl"
        if not p.exists():
            return []
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]

    def test_three_way_counts_and_channels(self):
        chan = {"source": "test", "proposals": 3, "normalized": 3,
                "expanded": 3, "deduped": 3}
        out = strategy._filter_structurally_degenerate(
            [PURE_ATR, FIXED, NONE], cycle=9999, channel_stats=chan)
        self.assertEqual(len(out), 3, "空 factors 的组合不属结构过滤范围，应原样保留")
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        r = rows[0]
        for k in ("atr_out", "fixed_out", "none_out", "channels"):
            self.assertIn(k, r, "跟踪行缺 %r（三分口径/通道归因）" % k)
        for k in ("atr_in", "fixed_in", "none_in", "exit_caliber"):
            self.assertIn(k, r, "跟踪行缺 %r（输入侧三分/口径版本）" % k)
        self.assertEqual((r["atr_in"], r["fixed_in"], r["none_in"]), (1, 1, 1),
                         "输入侧三分口径不互斥/不完备：%r"
                         % ((r["atr_in"], r["fixed_in"], r["none_in"]),))
        self.assertEqual(r["exit_caliber"], "atr_fixed_none_v2")
        self.assertEqual((r["atr_out"], r["fixed_out"], r["none_out"]), (1, 1, 1),
                         "三分口径不互斥/不完备：atr=%r fixed=%r none=%r"
                         % (r["atr_out"], r["fixed_out"], r["none_out"]))
        self.assertEqual(r["atr_out"] + r["fixed_out"] + r["none_out"], r["out"],
                         "三分之和 != out ⇒ 有出场键组合未被归类（口径漏项）")
        self.assertEqual(r["channels"].get("expanded"), 3, "通道归因未落盘")

    def test_zero_output_round_still_writes_row(self):
        """零轮归因的关键：一条都没产出、一条都没剔除时，仍必须有行。"""
        out = strategy._filter_structurally_degenerate(
            [], cycle=9998, channel_stats={"source": "fallback", "proposals": 0,
                                           "normalized": 0, "expanded": 0, "deduped": 0})
        self.assertEqual(out, [])
        rows = self._rows()
        self.assertEqual(len(rows), 1, "零产出轮次没有任何台账行 ⇒ 零轮不可归因")
        r = rows[0]
        self.assertEqual((r["in"], r["out"], r["dropped"]), (0, 0, 0))
        self.assertEqual(r["channels"].get("proposals"), 0)
        self.assertEqual((r["atr_out"], r["fixed_out"], r["none_out"]), (0, 0, 0))

    def test_no_cycle_no_row(self):
        """既有纪律：cycle 非正整数 ⇒ 检验调用，不落账（不得为了归因放宽）。"""
        strategy._filter_structurally_degenerate(
            [PURE_ATR], cycle=None, channel_stats={"proposals": 1})
        strategy._filter_structurally_degenerate(
            [PURE_ATR], cycle=0, channel_stats={"proposals": 1})
        self.assertEqual(self._rows(), [])

    def test_no_channel_stats_keeps_old_behavior(self):
        """无 channel_stats 且无剔除 ⇒ 不写（保持既有关闭态，不因本补丁多写）。"""
        strategy._filter_structurally_degenerate([PURE_ATR], cycle=9997)
        self.assertEqual(self._rows(), [])


class TestNormalizeExitExclusivity(unittest.TestCase):
    """D-137（A4）：`_normalize` 是出场坐标系互斥的**唯一入口保证**。

    继承型通道（亲本变异 / 交叉 / 用户任务）不经过 optimize/challenge 的切换点，
    生产实测 c15142 有 10 条 ATR∧Fixed 并存。撮合层在 ATR>0 时无条件覆盖固定键
    ⇒ 删掉固定键**不改变任何回测结果**，只让 spec_key/去重恢复行为等价。
    """

    def setUp(self):
        p = mock.patch.object(strategy, "_burned_regions", return_value=({}, set()))
        p.start()
        self.addCleanup(p.stop)

    def _prop(self, exits):
        return {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m",
                "params": dict({
                    "factors": [
                        {"name": "squeeze_breakout_trigger_v1", "weight": 0.5, "direction": 1},
                        {"name": "delta_thrust_breakout_v1", "weight": 0.5, "direction": 1},
                    ],
                    "method": "weighted_score", "score_threshold": 0.65,
                    "state_gate": "vol_expand",
                }, **exits)}

    def test_atr_wins_and_fixed_keys_are_dropped(self):
        s = strategy._normalize(self._prop({"sl_atr": 1.5, "tp_atr": 4.5, "trail_atr": 2.0,
                                            "sl": 0.018, "tp": 0.054, "trail": 0.018}))
        self.assertIsNotNone(s, "合法组合不应被拒（判据空转防护）")
        p = s["params"]
        for k in ("sl", "tp", "trail"):
            self.assertNotIn(k, p, "ATR 启用时仍保留固定 %s ⇒ 混血 spec 可从继承型通道漏出" % k)
        self.assertEqual((p.get("sl_atr"), p.get("tp_atr"), p.get("trail_atr")), (1.5, 4.5, 2.0))

    def test_fixed_only_is_unchanged(self):
        s = strategy._normalize(self._prop({"sl": 0.018, "tp": 0.054, "trail": 0.018}))
        self.assertIsNotNone(s)
        p = s["params"]
        for k in ("sl", "tp", "trail"):
            self.assertIn(k, p, "纯固定坐标系的键被误删（方向反了）")
        self.assertNotIn("sl_atr", p)

    def test_atr_only_is_unchanged(self):
        s = strategy._normalize(self._prop({"sl_atr": 1.5, "tp_atr": 4.5, "trail_atr": 2.0}))
        self.assertIsNotNone(s)
        p = s["params"]
        self.assertEqual((p.get("sl_atr"), p.get("tp_atr"), p.get("trail_atr")), (1.5, 4.5, 2.0))
        for k in ("sl", "tp", "trail"):
            self.assertNotIn(k, p)


if __name__ == "__main__":
    unittest.main()
