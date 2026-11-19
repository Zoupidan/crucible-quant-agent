# -*- coding: utf-8 -*-
"""U5 接线测试（#37二，2026-09-18）：主流程标的维度经 universe 唯一真源。

锁定两个方向：
  · **未翻闸等价性**（#37二④）：UNIVERSE_MODE 默认 FIXED 下，
    `strategy._expand_by_universe` 必须逐字节恒等（JSON dump 相等）——
    放开前行为不变；
  · **PIT 展开与响亮失败**（#37二②③ / #40 二①）：PIT 下展开为当前桶全部标的
    （预算 0 = 全量），排程缺失/损坏一律 UniverseError，绝不静默回落 FIXED；
    `universe_regen.ensure_coverage` 的「缺失=合法跳过」**只允许在 FIXED**。

纯标准库 + unittest.mock；排程 fixture 写 temp 目录（闸门 15 口径：除 temp 外零写入、
零网络 —— notify 用 stub 替身，绝不触真实桥）。
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import config          # noqa: E402  （禁区文件：只读导入）
import universe        # noqa: E402
import universe_regen  # noqa: E402
import nodes.strategy as strategy  # noqa: E402


def _mk_specs(n=2):
    """确定性结构 spec（模拟 _normalize 产物：FIXED 下 symbol 恒为 BTCUSDT）。"""
    return [{"template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m",
             "params": {"factors": [{"name": "f%d" % i, "weight": 1.0, "direction": 1}],
                         "score_threshold": 0.5},
             "microstructural_hypothesis": "h%d" % i} for i in range(n)]


def _write_schedule(path, symbols=None, span_h=48.0):
    """最小合法排程：一个覆盖 now 的桶（无顶层 tf ⇒ 不触发 max_bar_ts 强检查）。"""
    now = datetime.now(timezone.utc)
    t0 = now - timedelta(hours=span_h / 2)
    t1 = now + timedelta(hours=span_h / 2)
    sched = {"generated_at": now.isoformat(), "source": "test",
             "buckets": [{"t0": t0.isoformat(), "t1": t1.isoformat(),
                          "as_of": (t0 - timedelta(days=1)).isoformat(),
                          "symbols": symbols or ["S%02dUSDT" % j for j in range(10)],
                          "rank": []}]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(sched, f)
    return sched


class _StubNotify:
    """notify 替身：只记录，绝不触网（闸门 15：测试期禁真实通知出口）。

    注意 _fail 的调用形状是 `import notify; notify.alert_error(text)` —— 模块级
    直调，不是实例方法 ⇒ 替身必须是 ModuleType，alert_error 是无 self 的函数。
    """
    calls = []

    @classmethod
    def module(cls):
        import types
        m = types.ModuleType("notify_stub_u5")
        m.alert_error = lambda text: (cls.calls.append(str(text)), True)[1]
        return m


class TestUniverseWiring(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="u5_wiring_")
        self.addCleanup(td.cleanup)
        self.tmp = td.name
        self.sched_path = os.path.join(self.tmp, "universe_schedule.json")
        universe.reload()
        self.addCleanup(universe.reload)

    # ------------------------------------------------ 未翻闸等价性（#37二④）
    def test_fixed_default_identity(self):
        """FIXED（默认）下展开必须逐字节恒等：JSON dump 前后相等、条数不变。"""
        specs = _mk_specs(3)
        with mock.patch.object(config, "UNIVERSE_MODE", "FIXED"):
            out = strategy._expand_by_universe(specs, cycle=1925)
        self.assertEqual(len(out), len(specs))
        self.assertEqual(json.dumps(out, sort_keys=True, ensure_ascii=False),
                         json.dumps(specs, sort_keys=True, ensure_ascii=False),
                         "FIXED 默认路径必须逐字节等价（放开前行为不变）")
        self.assertEqual([s["symbol"] for s in out], ["BTCUSDT"] * len(specs))

    def test_fixed_needs_no_schedule_artifact(self):
        """FIXED 下即使排程文件不存在也照常工作（排程只是 PIT 的燃料）。"""
        self.assertFalse(os.path.exists(self.sched_path))
        with mock.patch.object(config, "UNIVERSE_MODE", "FIXED"), \
                mock.patch.object(config, "UNIVERSE_SCHEDULE", self.sched_path):
            out = strategy._expand_by_universe(_mk_specs(1), cycle=1)
        self.assertEqual([s["symbol"] for s in out], ["BTCUSDT"])

    # ------------------------------------------------ PIT 正控（#37二②）
    def test_pit_expands_to_full_bucket(self):
        """PIT + 预算 0（默认全量）⇒ 每条结构 × 桶内全部标的；10/10 覆盖、无出桶标的。"""
        syms = ["S%02dUSDT" % j for j in range(10)]
        _write_schedule(self.sched_path, symbols=syms)
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"), \
                mock.patch.object(config, "UNIVERSE_SCHEDULE", self.sched_path), \
                mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", 0):
            out = strategy._expand_by_universe(_mk_specs(2), cycle=1925)
        self.assertEqual(len(out), 20, "2 结构 × 10 标的（预算 0 = 全量）")
        got = {s["symbol"] for s in out}
        self.assertEqual(got, set(syms), "实读标的集必须 == 当前桶 symbols（10/10）")
        # 同结构展开按桶序，第一条结构覆盖全部 10 个标的
        self.assertEqual([s["symbol"] for s in out[:10]], syms)

    def test_pit_budget_rotates_subset(self):
        """预算 >0 ⇒ select_for_cycle 轮转子集（同 cycle 确定性、大小恒定）。"""
        syms = ["S%02dUSDT" % j for j in range(10)]
        _write_schedule(self.sched_path, symbols=syms)
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"), \
                mock.patch.object(config, "UNIVERSE_SCHEDULE", self.sched_path), \
                mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", 3):
            a = strategy._expand_by_universe(_mk_specs(1), cycle=7)
            b = strategy._expand_by_universe(_mk_specs(1), cycle=7)
        self.assertEqual(len(a), 3)
        self.assertEqual(a, b, "同一 cycle 必须同一子集（无状态确定性）")
        self.assertTrue({s["symbol"] for s in a} <= set(syms))

    # ------------------------------------------------ PIT 反控（#37二③）
    def test_pit_missing_schedule_loud(self):
        """PIT + 排程缺失 ⇒ UniverseError 响亮，绝不静默回落 FIXED 单标的。"""
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"), \
                mock.patch.object(config, "UNIVERSE_SCHEDULE", self.sched_path):
            with self.assertRaises(universe.UniverseError) as cm:
                strategy._expand_by_universe(_mk_specs(1), cycle=1)
        self.assertIn(self.sched_path, str(cm.exception))

    def test_pit_corrupt_schedule_loud(self):
        """PIT + 排程损坏（非法 JSON）⇒ UniverseError 响亮。"""
        with open(self.sched_path, "w", encoding="utf-8") as f:
            f.write("{not-json")
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"), \
                mock.patch.object(config, "UNIVERSE_SCHEDULE", self.sched_path):
            with self.assertRaises(universe.UniverseError):
                strategy._expand_by_universe(_mk_specs(1), cycle=1)


class TestEnsureCoverageModeGate(unittest.TestCase):
    """#40 二①：「排程缺失=合法跳过」必须**仅在 FIXED**；PIT 缺失/超期必须响亮。"""

    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="u5_regen_")
        self.addCleanup(td.cleanup)
        self.tmp = td.name
        self.sched_path = os.path.join(self.tmp, "universe_schedule.json")
        universe.reload()
        self.addCleanup(universe.reload)
        _StubNotify.calls = []

    def _patch_notify(self):
        return mock.patch.dict(sys.modules, {"notify": _StubNotify.module()})

    def test_fixed_missing_is_legal_skip(self):
        """FIXED + 排程缺失 ⇒ 返回 None（合法态，不告警不抛）。"""
        with mock.patch.object(config, "UNIVERSE_MODE", "FIXED"), \
                mock.patch.object(config, "UNIVERSE_SCHEDULE", self.sched_path), \
                self._patch_notify():
            self.assertIsNone(universe_regen.ensure_coverage())
        self.assertEqual(_StubNotify.calls, [], "FIXED 合法态不得触发告警")

    def test_pit_missing_is_loud(self):
        """PIT + 排程缺失 ⇒ 告警 + RegenError，绝不静默跳过。"""
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"), \
                mock.patch.object(config, "UNIVERSE_SCHEDULE", self.sched_path), \
                self._patch_notify():
            with self.assertRaises(universe_regen.RegenError) as cm:
                universe_regen.ensure_coverage()
        self.assertIn("PIT", str(cm.exception))
        self.assertEqual(len(_StubNotify.calls), 1, "缺失必须先告警再抛")

    def test_pit_expired_and_no_builder_is_loud(self):
        """PIT + 排程过期 + 生成器不可用 ⇒ 响亮 RegenError（不许带病/静默继续）。"""
        _write_schedule(self.sched_path, span_h=0.0002)  # 末桶 t1 已成过去
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"), \
                mock.patch.object(config, "UNIVERSE_SCHEDULE", self.sched_path), \
                mock.patch.object(universe_regen, "_script_path", return_value=None), \
                self._patch_notify():
            with self.assertRaises(universe_regen.RegenError):
                universe_regen.ensure_coverage()
        self.assertEqual(len(_StubNotify.calls), 1)

    def test_pit_fresh_schedule_no_action(self):
        """PIT + 排程新鲜 ⇒ 零动作；排程文件逐字节未动（幂等正控）。"""
        _write_schedule(self.sched_path, span_h=240.0)  # 远离 3 天缓冲线
        with open(self.sched_path, "rb") as f:
            before = f.read()
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"), \
                mock.patch.object(config, "UNIVERSE_SCHEDULE", self.sched_path), \
                self._patch_notify():
            self.assertIsNone(universe_regen.ensure_coverage())
        with open(self.sched_path, "rb") as f:
            self.assertEqual(f.read(), before, "未到期必须零动作（文件字节不变）")


class TestSpecCap(unittest.TestCase):
    """#42·二 spec 条数上限整改（2026-09-19）：cap = UNIVERSE_STRUCT_CAP × 本轮标的数。

    旧 `specs = _uniq[:20]`（nodes/strategy.py:1628）是绝对条数上限：PIT 下
    1 结构 × 10 标的 = 10 spec ⇒ cap 只容 2 结构，第 3+ 结构按插入序被砍 ⇒ 结构饿死。
    锁两个方向：① PIT 第 3 结构存活（注入红证鉴别力）；② FIXED cap=20 逐字节恒等。
    """

    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="u5_cap_")
        self.addCleanup(td.cleanup)
        self.tmp = td.name
        self.sched_path = os.path.join(self.tmp, "universe_schedule.json")
        universe.reload()
        self.addCleanup(universe.reload)

    @staticmethod
    def _mk_struct(i):
        """1 条确定性结构 spec（symbol 占位 BTCUSDT，展开维度交给 universe）。"""
        return {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m",
                "params": {"factors": [{"name": "f%d" % i, "weight": 1.0, "direction": 1}],
                           "score_threshold": 0.5},
                "microstructural_hypothesis": "h%d" % i}

    def test_pit_third_structure_survives(self):
        """正控：PIT 10 标的 × 3 结构 = 30 spec，cap=200 ⇒ 全存活、第 3 结构不按插入序被砍。

        鉴别力（注入红）：UNIVERSE_STRUCT_CAP 压到 2 ⇒ cap=20（= 旧行为）
        ⇒ 第 3 结构被整条砍掉 ⇒ 证明本测试真能检出饿死回归。
        """
        syms = ["S%02dUSDT" % j for j in range(10)]
        _write_schedule(self.sched_path, symbols=syms)
        structs = [self._mk_struct(i) for i in range(3)]
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"), \
                mock.patch.object(config, "UNIVERSE_SCHEDULE", self.sched_path), \
                mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", 0):
            expanded = strategy._expand_by_universe(structs, cycle=1925)
            self.assertEqual(len(expanded), 30, "3 结构 × 10 标的")
            kept = strategy._apply_spec_cap(expanded, cycle=1925)
            self.assertEqual(len(kept), 30, "cap=20×10=200 ⇒ 30 条全保留")
            kept_f2 = [s for s in kept if s["params"]["factors"][0]["name"] == "f2"]
            self.assertEqual(len(kept_f2), 10, "第 3 结构必须存活（不按插入序被砍）")
            with mock.patch.object(config, "UNIVERSE_STRUCT_CAP", 2):
                kept_old = strategy._apply_spec_cap(expanded, cycle=1925)
        self.assertEqual(len(kept_old), 20, "注入红：cap=2×10=20（= 旧行为）")
        self.assertEqual(
            len([s for s in kept_old if s["params"]["factors"][0]["name"] == "f2"]), 0,
            "注入红：旧行为下第 3 结构整条被砍 ⇒ 本测试有鉴别力")

    def test_fixed_cap_identity(self):
        """FIXED（1 标的）⇒ cap=20；pre/post 前缀逐字节相等（= 旧 _uniq[:20] 行为）。"""
        specs = [{"template": "t%d" % i, "symbol": "BTCUSDT", "tf": "15m",
                  "params": {}, "microstructural_hypothesis": "h"} for i in range(25)]
        with mock.patch.object(config, "UNIVERSE_MODE", "FIXED"):
            kept = strategy._apply_spec_cap(specs, cycle=1)
        self.assertEqual(len(kept), 20, "FIXED ⇒ cap=20×1=20（= 旧行为）")
        self.assertEqual(json.dumps(kept, sort_keys=True),
                         json.dumps(specs[:20], sort_keys=True),
                         "kept 必须与旧 _uniq[:20] 逐字节相等")

    def test_cap_observability_line(self):
        """截断永不静默：无论是否截断，每 cycle 必落一行 total_specs/cap/kept/覆盖结构。"""
        specs = [self._mk_struct(i) for i in range(2)]
        with mock.patch.object(config, "UNIVERSE_MODE", "FIXED"), \
                self.assertLogs("strategy", level="INFO") as cm:
            strategy._apply_spec_cap(specs, cycle=1)
        joined = "\n".join(cm.output)
        self.assertIn("total_specs=2", joined)
        self.assertIn("cap=20", joined)
        self.assertIn("kept=2", joined)
        self.assertIn("覆盖结构=2", joined)


if __name__ == "__main__":
    unittest.main()
