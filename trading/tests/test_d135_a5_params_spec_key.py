#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-135 / UPGRADE v5.0 验收锁 A5 —— `params.normalize` 与 `spec_key` 完整性锁。

## 锁什么（SPEC §5.1 第 5 条，原文判据）

含 `sl_atr=1.5, tp_atr=4.5, trail_atr=2.0, trail_act=0.025, confirm_pct=0.003,
confirm_max_wait=3` 的策略字典。硬判据：
① `params.normalize("factor_combo", ...)` 后 **6 个键值 100% 原样保留未丢失**；
② 修改其中**任一**参数后，`population.key_of()` / `strategy.spec_key()` 返回的
   唯一键**严格不同**；超界值被钳位（sl_atr=99 → 6.0）。

## 为什么需要这个文件（SPEC §2.2.2 陷阱 #2/#3 的机械锁）

v5.0 之前 `OPTIONAL_BOUNDS` 只有 tp/sl/trail 三键 ⇒ challenge/optimize 生成的
`sl_atr/tp_atr/trail_atr/trail_act/confirm_pct/confirm_max_wait` 一过 normalize()
即被**静默删光**；同时 `spec_key` 的六新键缺位会让「仅 sl_atr 不同的两个候选」被判
语义重复而静默去重。本锁把两条回归路径都钉死。

## 判据怎么才能变红（自证）

- ①对**白名单语义**（`_normalize_factor_combo` 只输出显式放进 `out` 的键）：
  六键任一从 `OPTIONAL_BOUNDS` 掉出去 ⇒ normalize 输出缺键 ⇒ assertIn 转红。
- ②的灵敏度自检：`TestComparators` 先用已知答案证明 `spec_key`/`key_of` 对**真实差异**
  给得出「不同」、对**同一内容**给得出「相同」——双向活着，②的「严格不同」才不是空话。
- 对照（防过度指纹）：两个 6 键**全部相同**的字典 key_of/spec_key 必须相同；
  spec 顶层无关字段（rationale）变化不得改变键——证明没有把无关抖动算进 key。

纯 Python 3.11 标准库 + 被测模块；全内存；无网络/LLM/随机；不写运行时目录。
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

import params  # noqa: E402
import population  # noqa: E402
import nodes.strategy as strategy  # noqa: E402

SIX = {
    "sl_atr": 1.5,
    "tp_atr": 4.5,
    "trail_atr": 2.0,
    "trail_act": 0.025,
    "confirm_pct": 0.003,
    "confirm_max_wait": 3,
}


def _base_params(**over):
    p = {"factors": [{"name": "rsi_reversion", "weight": 0.6, "direction": 1},
                     {"name": "momentum", "weight": 0.4, "direction": -1}],
         "method": "weighted_score", "score_threshold": 0.5, "z_window": 20,
         "state_gate": None, "direction_mode": "long", "risk_filters": {}}
    p.update(SIX)
    p.update(over)
    return p


def _spec(**over):
    return {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m",
            "params": _base_params(**over)}


class TestComparators(unittest.TestCase):
    """键比较器的双向已知答案：对差异敏感、对同内容稳定。"""

    def test_spec_key_distinguishes_real_difference(self):
        self.assertNotEqual(strategy.spec_key(_spec()), strategy.spec_key(_spec(sl_atr=2.0)))

    def test_spec_key_stable_for_identical_content(self):
        a = _spec()
        b = _spec()
        self.assertEqual(strategy.spec_key(a), strategy.spec_key(b))

    def test_key_of_distinguishes_real_difference(self):
        self.assertNotEqual(population.key_of(_spec()), population.key_of(_spec(tp_atr=5.0)))

    def test_key_of_stable_for_identical_content(self):
        self.assertEqual(population.key_of(_spec()), population.key_of(_spec()))


# ---------------------------------------------------------------------------
# 硬判据 ①：normalize 后 6 键 100% 保留
# ---------------------------------------------------------------------------

class TestNormalizePreservesSixKeys(unittest.TestCase):

    def test_six_keys_survive_normalize_intact(self):
        out = params.normalize("factor_combo", _base_params())
        for k, v in SIX.items():
            self.assertIn(k, out, f"normalize 丢掉了 {k}（OPTIONAL_BOUNDS 白名单回归）")
            self.assertEqual(out[k], v, f"{k} 值被改动: {v} -> {out[k]}")

    def test_normalize_does_not_invent_new_six_keys(self):
        """反向：不给六键时 normalize 也不得无中生有（缺省语义保持）。"""
        p = _base_params()
        for k in SIX:
            p.pop(k)
        out = params.normalize("factor_combo", p)
        for k in SIX:
            self.assertNotIn(k, out, f"normalize 凭空造出了 {k}")

    def test_clamp_bounds(self):
        """超界值被钳位到 OPTIONAL_BOUNDS 边界（sl_atr=99 → 6.0 等）。"""
        out = params.normalize("factor_combo", _base_params(
            sl_atr=99.0, tp_atr=999.0, trail_atr=0.0, trail_act=0.0001,
            confirm_pct=1.0, confirm_max_wait=0))
        self.assertEqual(out["sl_atr"], 6.00)          # 上界
        self.assertEqual(out["tp_atr"], 18.00)         # 上界
        self.assertEqual(out["trail_atr"], 0.50)       # 下界
        self.assertEqual(out["trail_act"], 0.003)      # 下界
        self.assertEqual(out["confirm_pct"], 0.03)     # 上界
        self.assertEqual(out["confirm_max_wait"], 1)   # 下界（int 钳位）

    def test_clamped_sl_atr_99_becomes_6(self):
        """SPEC 点名例：sl_atr=99 → 6.0。"""
        out = params.normalize("factor_combo", _base_params(sl_atr=99))
        self.assertEqual(out["sl_atr"], 6.0)

    def test_normalize_runs_inside_full_spec_shape(self):
        """端到端形态：normalize 产物放回 spec 后，spec_key/key_of 仍可计算（渲染不击穿）。"""
        spec = _spec()
        spec["params"] = params.normalize("factor_combo", spec["params"])
        k1 = strategy.spec_key(spec)
        k2 = population.key_of(spec)
        self.assertIsInstance(k1, tuple)
        self.assertIsInstance(k2, str)


# ---------------------------------------------------------------------------
# 硬判据 ②：六键任一改动 ⇒ spec_key / key_of 严格不同
# ---------------------------------------------------------------------------

class TestKeysSensitiveToEverySixthKey(unittest.TestCase):

    def test_spec_key_differs_for_each_key_change(self):
        base = strategy.spec_key(_spec())
        for k, v in SIX.items():
            bumped = v + (1 if isinstance(v, int) else 0.5)
            mutated = strategy.spec_key(_spec(**{k: bumped}))
            self.assertNotEqual(mutated, base,
                                f"spec_key 对 {k} 的改动不敏感 ⇒ 仅 {k} 不同的两候选会被静默去重")

    def test_key_of_differs_for_each_key_change(self):
        base = population.key_of(_spec())
        for k, v in SIX.items():
            bumped = v + (1 if isinstance(v, int) else 0.5)
            mutated = population.key_of(_spec(**{k: bumped}))
            self.assertNotEqual(mutated, base, f"key_of 对 {k} 的改动不敏感")


# ---------------------------------------------------------------------------
# 对照：相同内容 ⇒ 相同键（没有把无关抖动算进 key）
# ---------------------------------------------------------------------------

class TestKeysIgnoreIrrelevantJitter(unittest.TestCase):

    def test_six_keys_equal_implies_same_keys(self):
        """SPEC 对照：6 键全部相同的两个字典 key_of/spec_key 必须相同。"""
        a, b = _spec(), _spec()
        self.assertEqual(strategy.spec_key(a), strategy.spec_key(b))
        self.assertEqual(population.key_of(a), population.key_of(b))

    def test_spec_key_ignores_float_tail_and_rationale(self):
        """spec 顶层无关字段（rationale）与浮点尾差（round 4dp 口径内）不得改变 spec_key。"""
        a = _spec()
        b = _spec()
        b["rationale"] = "完全不同的理由文本"
        b["params"]["sl_atr"] = 1.50001        # round(…,4) 后与 1.5 同
        self.assertEqual(strategy.spec_key(a), strategy.spec_key(b))

    def test_key_of_ignores_spec_level_rationale(self):
        """key_of 不读 spec 顶层 rationale ⇒ rationale 抖动不得改变 key_of。"""
        a = _spec()
        b = _spec()
        b["rationale"] = "完全不同的理由文本"
        self.assertEqual(population.key_of(a), population.key_of(b))

    def test_key_of_is_exact_value_sensitive(self):
        """契约钉死（实测口径）：population.key_of 对 params 取**原始 dict 字符串**
        （不做 round 容差）——1.50001 与 1.5 是不同的键。这是实测行为不是缺陷断言：
        A5 只要求「改动 ⇒ 键不同」的超集灵敏度；若未来有人给 key_of 加容差，此处转红提醒。"""
        a = _spec()
        b = _spec()
        b["params"]["sl_atr"] = 1.50001
        self.assertNotEqual(population.key_of(a), population.key_of(b))

    def test_normalized_params_are_key_stable(self):
        """normalize 幂等性：normalize(normalize(p)) 与 normalize(p) 产键一致（去重键稳定）。"""
        n1 = params.normalize("factor_combo", _base_params())
        n2 = params.normalize("factor_combo", n1)
        s1 = dict(_spec(), params=n1)
        s2 = dict(_spec(), params=n2)
        self.assertEqual(strategy.spec_key(s1), strategy.spec_key(s2))
        self.assertEqual(population.key_of(s1), population.key_of(s2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
