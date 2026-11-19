# -*- coding: utf-8 -*-
"""信号状态化（D-026 出场纪律）与移动止损带（D-028）的回归防线。

## 为什么需要这个文件

2026-09-12 根因审计定位：`factor_combo.synthesize_continuous_score` 逐 bar **独立**
比较阈值，而合成分数标准差仅 ~0.17、阈值 0.7（>4σ）⇒ 信号天生是 **1-bar 脉冲**。
实测（BTCUSDT 15m/5m，100k bar）：run-length 中位 1、runs=1 占 91.6%、
逐笔**持仓中位 1 bar**；出场 99.6% 是 "signal"，37085 次出场中 tp 仅 94 / sl 仅 24
⇒ sl/tp/trail **结构性无法触发** ⇒ 实绩赔率锁死在 1.30~1.35，永远够不到
`payoff_ratio_floor=2.0` ⇒ 搜索端三元门饥饿 ⇒ `_final_gate` 自 cycle 1166 起零次
真实拒绝、产出为 0。

修复：
  (1) D-026「严禁盘中浮动重算自掐仓位」⇒ 信号脉冲只作**入场触发器**，之后保持方向
      （`_persist_direction`），出场交还**几何**（sl/tp/trail）。
  (2) D-028 移动止损带：7 处生成路径此前硬编码 trail ∈ {0.015,0.018,0.020} = 旧规则
      "trail >= sl" 的最小合法值（trail == sl）⇒ 移动止损与初始止损重合，实测
      trail=1.8% 触发 2763 次（占出场 72%）、把 avgW 从 7.46% 砍到 2.60%。

实测修复效果（worker 口径）：持仓中位 1→45~90 bar，赔率 1.30→2.11~2.80，
TPY 168→194~290（落在 D-001 的 150~350 鼓励带内）。

纯 Python 3.11 标准库。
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

import factor_combo as fc            # noqa: E402
import nodes.strategy as strategy    # noqa: E402

# --- 测试隔离（与 tests/audit_code_gate_governance.py 同一纪律）-------------
# 本模块不调用 evolve._final_gate，故不写 DSR 台账；仍做防御性重定向，
# 避免将来加用例时污染生产 evolution/。
import tempfile                       # noqa: E402

_LEDGER_TMP = None
_LEDGER_ENV_PREV = None


def setUpModule():
    global _LEDGER_TMP, _LEDGER_ENV_PREV
    _LEDGER_TMP = tempfile.TemporaryDirectory(prefix="dsr_ledger_isolated_")
    _LEDGER_ENV_PREV = os.environ.get("DSR_LEDGER_DIR")
    os.environ["DSR_LEDGER_DIR"] = _LEDGER_TMP.name


def tearDownModule():
    global _LEDGER_TMP, _LEDGER_ENV_PREV
    if _LEDGER_ENV_PREV is None:
        os.environ.pop("DSR_LEDGER_DIR", None)
    else:
        os.environ["DSR_LEDGER_DIR"] = _LEDGER_ENV_PREV
    if _LEDGER_TMP is not None:
        _LEDGER_TMP.cleanup()
        _LEDGER_TMP = None


class TestPersistDirectionContract(unittest.TestCase):
    """`_persist_direction` 的语义契约：脉冲→方向持续。"""

    def test_forward_fill_semantics(self):
        sig = [0, 0, 1, 0, 0, -1, 0, 0, 1, 0]
        self.assertEqual(fc._persist_direction(sig),
                         [0, 0, 1, 1, 1, -1, -1, -1, 1, 1])

    def test_leading_zeros_stay_flat(self):
        """首个信号出现前必须保持空仓（不得凭空建仓）。"""
        self.assertEqual(fc._persist_direction([0, 0, 0, 1]),
                         [0, 0, 0, 1])

    def test_opposite_signal_flips_immediately(self):
        """反向脉冲必须立即翻向（不得延迟一根 bar）。"""
        self.assertEqual(fc._persist_direction([1, 0, 0, -1, 0]),
                         [1, 1, 1, -1, -1])

    def test_all_flat_and_empty(self):
        self.assertEqual(fc._persist_direction([0, 0, 0]), [0, 0, 0])
        self.assertEqual(fc._persist_direction([]), [])

    def test_same_pulse_does_not_flatten(self):
        """脉冲尾部回 0 不得平仓 —— 这正是修复前摧毁赔率的机制。"""
        sig = [1, 0, 0, 0, 0]
        self.assertEqual(fc._persist_direction(sig), [1, 1, 1, 1, 1])

    def test_length_and_value_domain_preserved(self):
        sig = [0, 1, 0, -1, 0, 1]
        out = fc._persist_direction(sig)
        self.assertEqual(len(out), len(sig))
        self.assertTrue(set(out).issubset({-1, 0, 1}))


class TestPersistDirectionCausality(unittest.TestCase):
    """严格因果（无前视）：输出前缀只依赖输入前缀。

    这是 D-006「O(1) 在线滚动递推 / 证据只准来自 OOS」与 c1122 前视事故的
    同一道防线：任何依赖未来 bar 的实现都会在某个 k 上破坏前缀不变性。
    """

    def test_prefix_invariance(self):
        import random
        rng = random.Random(20260912)
        for _ in range(20):
            n = rng.randint(3, 60)
            sig = [rng.choice((-1, 0, 0, 0, 1)) for _ in range(n)]
            full = fc._persist_direction(sig)
            for k in range(1, n + 1):
                self.assertEqual(
                    fc._persist_direction(sig[:k]), full[:k],
                    "前缀 k=%d 不一致 ⇒ 存在前视" % k)


class TestComputeSignalsUsesStateNotPulse(unittest.TestCase):
    """`compute_signals` 默认必须是状态化信号，且保留 pulse 显式退出口。"""

    def _run(self, params, monkey_out):
        n = 30
        closes = [100.0 + i * 0.1 for i in range(n)]
        rows = [{"open": c, "high": c, "low": c, "close": c, "volume": 1.0}
                for c in closes]
        with mock.patch.object(fc, "compute_factor_series",
                               return_value=list(monkey_out)), \
             mock.patch.object(fc, "synthesize_continuous_score",
                               return_value=([0.0] * n, list(monkey_out))), \
             mock.patch.object(fc, "_load_factor_function", return_value=None):
            return fc.compute_signals(rows, closes, params)

    def test_default_persists_direction(self):
        pulse = [0] * 30
        pulse[5], pulse[12], pulse[20] = 1, -1, 1
        got = self._run({"factors": [{"name": "x", "weight": 1.0,
                                      "direction": 1, "params": {}}]}, pulse)
        expect = [0] * 5 + [1] * 7 + [-1] * 8 + [1] * 10
        self.assertEqual(got, expect,
                         "默认信号模式必须是方向持续（D-026 出场纪律）")

    def test_explicit_pulse_mode_preserved(self):
        """显式 signal_mode="pulse" 必须还原为逐 bar 脉冲（历史兼容/对照通道）。"""
        pulse = [0] * 30
        pulse[5], pulse[12], pulse[20] = 1, -1, 1
        got = self._run({"factors": [{"name": "x", "weight": 1.0,
                                      "direction": 1, "params": {}}],
                         "signal_mode": "pulse"}, pulse)
        self.assertEqual(got, pulse)

    def test_hold_is_default_even_when_key_absent(self):
        """即使 spec 未显式声明 signal_mode，也必须是状态化信号。"""
        pulse = [0] * 30
        pulse[1] = 1
        got = self._run({"factors": [{"name": "x", "weight": 1.0,
                                      "direction": 1, "params": {}}]}, pulse)
        self.assertEqual(got, [0] + [1] * 29)


class TestTrailBand(unittest.TestCase):
    """D-028 移动止损带：trail 必须显著宽于 sl，不得等于 sl。"""

    FLOOR = 0.030
    CEIL = 0.10

    def test_band_floor_is_material_not_micro(self):
        self.assertGreaterEqual(min(strategy._TRAIL_BAND), self.FLOOR,
                                "移动止损带下沿必须 >= 0.030（旧 0.012 地板只保证"
                                "'非微小'，不足以让利润奔跑）")
        self.assertLessEqual(max(strategy._TRAIL_BAND), self.CEIL)

    def test_pick_trail_respects_evidence_floors(self):
        """trail 必须满足三条实测下限：>=0.030、>=sl、>=0.55×tp，且 <=0.10。"""
        cases = [
            (0.018, 0.054), (0.015, 0.060), (0.012, 0.048), (0.005, 0.020),
            (0.010, 0.036), (0.030, 0.080), (0.050, 0.100), (0.100, 0.100),
            (0.15, 0.15), (None, 0.054), (0.018, None), (None, None),
        ]
        for sl, tp in cases:
            for idx in range(0, 8):
                tr = strategy._pick_trail(sl, idx, tp)
                self.assertGreaterEqual(tr, self.FLOOR, (sl, tp, idx, tr))
                self.assertLessEqual(tr, self.CEIL, (sl, tp, idx, tr))
                if sl and float(sl) <= self.CEIL:
                    self.assertGreaterEqual(
                        tr, float(sl) - 1e-9,
                        "trail 不得比初始止损更紧: sl=%s -> %s" % (sl, tr))
                if tp and 0.55 * float(tp) <= self.CEIL:
                    self.assertGreaterEqual(
                        tr, 0.55 * float(tp) - 1e-9,
                        "trail/tp 过低会让止盈被移动止损抢跑（实测命中比 12:1、"
                        "赔率压到 1.54）: tp=%s -> %s" % (tp, tr))

    def test_generator_stays_inside_satisfiable_parameter_domain(self):
        """生成器必须避开参数域的"不可满足角"。

        `params.OPTIONAL_BOUNDS` 内部冲突：sl 可达 0.15、tp 可达 0.20，而 trail 只到
        0.10 ⇒ 当 sl > 0.10 或 tp > 0.1818 时，"trail >= max(sl, 0.55×tp)" 在域内
        不可满足，只能产出"移动止损比初始止损更紧"的退化候选 —— 正是本次修复要消除
        的缺陷。故以机械断言锁死生成器只使用可满足区域。

        2026-11-13（UPGRADE v5.0，SPEC §2.2.2~§2.2.3 授权的域扩容）：OPTIONAL_BOUNDS
        由旧「4 元组表」改为 dict `name -> (lo, hi, type)`，并新增 ATR 出场族键
        sl_atr/tp_atr/trail_atr/trail_act/confirm_pct/confirm_max_wait（D-135）。
        dict 直接迭代只产出键名，旧的 4 元组解包必然 ValueError —— 本用例在 v5.0
        后以 ERROR 形式红，属**测试侧取数方式过时**，不是生成器越界：百分比三元组
        sl/tp/trail 的上界 0.15/0.20/0.10 与本 docstring 记载逐一未变（SPEC §2.2.2
        的表与 params.py 逐字一致）。改按公开 dict 形状取值，判据本身一字不改。
        可满足域判据刻意**不**扩到 ATR 族：sl_atr 等是「ATR 倍数」另一量纲，
        不参与 trail >= max(sl, 0.55×tp) 的百分比域可满足性；ATR 族的界内性与
        spec_key 保留由 v5.0 新增的 tests/test_d135_a3/a5 判据锁。
        """
        import params as _p
        b = dict((n, (lo, hi)) for n, (lo, hi, _t) in _p.OPTIONAL_BOUNDS.items())
        tr_hi = b["trail"][1]
        for i, preset in enumerate(strategy._GRID_PRESETS):
            self.assertLessEqual(float(preset["sl"]), tr_hi + 1e-9,
                                 "网格预设 #%d 的 sl 落在不可满足域" % i)
            self.assertLessEqual(0.55 * float(preset["tp"]), tr_hi + 1e-9,
                                 "网格预设 #%d 的 tp 落在不可满足域" % i)
        for idx in range(0, len(strategy._TRAIL_BAND)):
            self.assertLessEqual(strategy._pick_trail(0.018, idx, 0.054),
                                 tr_hi + 1e-9)

    def test_pick_trail_ratio_to_tp_in_evidence_band(self):
        """合意区间：trail 相对 tp 应 ≳0.6（实测最优约 0.9~1.5）。"""
        for idx in range(0, len(strategy._TRAIL_BAND)):
            tr = strategy._pick_trail(0.018, idx, 0.054)
            self.assertGreaterEqual(
                round(tr / 0.054, 3), 0.6,
                "idx=%d tr=%s 相对 tp=0.054 过小（旧值 0.018 的比值仅 0.33）" % (idx, tr))

    def test_grid_presets_have_evidence_based_trail(self):
        self.assertTrue(strategy._GRID_PRESETS, "网格预设不得为空")
        for i, preset in enumerate(strategy._GRID_PRESETS):
            sl, tp = float(preset["sl"]), float(preset["tp"])
            tr = float(preset["trail"])
            self.assertGreaterEqual(tr, self.FLOOR, "预设 #%d 低于绝对地板" % i)
            self.assertGreaterEqual(tr, sl - 1e-9, "预设 #%d: trail < sl" % i)
            self.assertGreaterEqual(
                tr, 0.55 * tp - 1e-9,
                "预设 #%d: trail/tp=%.2f 过低（旧值 0.018/0.054=0.33，实测赔率仅 1.58，"
                "而终审地板是 2.0）" % (i, tr / tp))
            self.assertNotAlmostEqual(
                tr, sl, places=6,
                msg="网格预设 #%d 出现 trail == sl（'回吐即离场'）" % i)


class TestExitGeometryBand(unittest.TestCase):
    """D-001 非对称出场几何带：sl/tp 必须被探索，且设计赔率恒在 2.5:1~6:1。

    2026-09-12 精细扫描（BTCUSDT 15m，45 组）实测：
      · 旧硬编码 sl=0.018 / tp=0.054（tp 仅 25 分位）→ 三元门 **0/45** 通过，
        E 上限约 +0.158；
      · tp∈[0.084, 0.132] 时 **9/45** 同时满足 TPY>=120 ∧ E>=+0.20R ∧ 赔率>=2.0，
        最优 sl=0.018 / tp=0.096 / trail=0.080 → E=+0.254、赔率 3.90、TPY 131；
      · 若把 TP 限死在 D-001 文中"TP=4.5%~7.5%"，E 上限约 +0.172 —— **永不达标**。
    故生成器必须在赔率带内探索 tp，而不是复用低分位常数。
    """

    RATIO_LO = strategy.EXIT_RATIO_LO
    RATIO_HI = strategy.EXIT_RATIO_HI

    def test_band_ratios_within_d001(self):
        band = strategy._EXIT_GEOMETRY_BAND
        self.assertGreaterEqual(len(band), 4, "几何带过窄，无法称为'探索'")
        for sl, tp in band:
            r = tp / sl
            self.assertGreaterEqual(
                r, self.RATIO_LO - 1e-9,
                "sl=%s tp=%s 的设计赔率 %.2f 低于 D-001 下界 %.1f" % (sl, tp, r, self.RATIO_LO))
            self.assertLessEqual(
                r, self.RATIO_HI + 1e-9,
                "sl=%s tp=%s 的设计赔率 %.2f 高于 D-001 上界 %.1f" % (sl, tp, r, self.RATIO_HI))
            # D-001 的 SL 设计带 1.5%~2.0%（允许 1.4% 容差下探）
            self.assertGreaterEqual(sl, 0.014)
            self.assertLessEqual(sl, 0.020)

    def test_band_actually_explores_tp(self):
        """tp 必须有实质跨度 —— 旧实现把它钉死在 0.048~0.060。"""
        tps = sorted(tp for _sl, tp in strategy._EXIT_GEOMETRY_BAND)
        self.assertGreaterEqual(
            tps[-1] / tps[0], 1.5,
            "tp 跨度不足（%.4f~%.4f）：生成器又会退化成局部常数搜索" % (tps[0], tps[-1]))
        self.assertGreaterEqual(len(set(tps)), 3, "tp 取值种类过少")

    def test_band_contains_measured_feasible_point(self):
        """实测最优可行点必须留在带内，否则修复会被静默移除。"""
        self.assertIn((0.018, 0.096), strategy._EXIT_GEOMETRY_BAND,
                      "实测最优可行点 (sl=0.018, tp=0.096) 不在几何带内")

    def test_pick_exit_rotates_through_band(self):
        seen = {strategy._pick_exit(i) for i in range(len(strategy._EXIT_GEOMETRY_BAND))}
        self.assertEqual(seen, set(strategy._EXIT_GEOMETRY_BAND))

    def test_grid_presets_ratios_within_d001(self):
        for i, preset in enumerate(strategy._GRID_PRESETS):
            sl, tp = float(preset["sl"]), float(preset["tp"])
            r = tp / sl
            self.assertGreaterEqual(
                r, self.RATIO_LO - 1e-9,
                "网格预设 #%d 设计赔率 %.2f 低于 D-001 下界（旧值 0.054/0.018=3.0 尚可，"
                "但 0.048/0.012 与 0.060/0.015 等组合偏保守）" % (i, r))
            self.assertLessEqual(r, self.RATIO_HI + 1e-9,
                                 "网格预设 #%d 设计赔率 %.2f 超 D-001 上界" % (i, r))

    def test_grid_presets_span_tp(self):
        tps = sorted(float(p["tp"]) for p in strategy._GRID_PRESETS)
        self.assertGreaterEqual(tps[-1] / tps[0], 1.4,
                                "网格预设 tp 跨度不足：%.4f~%.4f" % (tps[0], tps[-1]))


if __name__ == "__main__":
    unittest.main()
