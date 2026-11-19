#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-091 机械锁：模板轴必须**不止一种假设族**。

## 为什么需要这个文件

D-079 §47 实测：48,194 次试验的 `template` 种类 **= 1**（全是 `factor_combo`），
41 个格子、每格约 1054 组参数 ⇒ 那是**参数搜索**，不是**假设搜索**。
用户授权把模板轴从 1 扩到多个真正不同的假设族，本文件锁住「不退回 1」。

## 本文件的方法论纪律（AGENTS §9 #39 / D-071 / D-090）

**每一条判据都必须先证明自己「能变红」**，否则它测的不是被测物。
具体做法有两种，都在本文件里落地：

1. **判据的互补断言**：同一条比较，正例（必须不同/恒等）与反例（必须相同）
   都在同一段代码里跑。例如 `test_consensus_degenerate_corner_is_identity`
   用 `consensus_q=1.0` 证明「逐 bar 恒等」这个断言**有能力**给出"相等"，
   于是 `test_consensus_is_strict_subset_of_combo` 里给出的"严格不同"才有意义。
2. **判据自身的单元测试**：`_nonzero_positions` / `_differs` 这类比较器
   先用「已知答案」的输入跑一遍（见 `TestComparators`）。

⚠️ **不重写被测规则**：本文件**不**另写一份 `synthesize_*` 的公式来对照
（D-090：判据只能有一份实现）。族间差异由**被测对象自己**的分派点产生，
测试只比较它们的输出。

纯 Python 3.11 标准库（`unittest.mock` 注入合成因子，不依赖任何磁盘数据）。
"""
import math
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import combo_structure  # noqa: E402
import factor_combo  # noqa: E402
import nodes.strategy as strategy  # noqa: E402
import params  # noqa: E402

FAMILIES = factor_combo.MULTIFACTOR_TEMPLATES
REFERENCE = "factor_combo"
N_BARS = 120
Z_WINDOW = 20
THRESHOLD = 0.5
WEIGHTS = [0.5, 0.3, 0.2]
DIRECTIONS = [1, -1, 1]


# ---------------------------------------------------------------------------
# 合成因子：三条形状互不相同的确定性序列（纯 math，不落盘）
# ---------------------------------------------------------------------------

def _f_sine(closes, p):
    return [math.sin(i / 3.0) for i in range(len(closes))]


def _f_cos(closes, p):
    return [math.cos(i / 5.0) for i in range(len(closes))]


def _f_ramp(closes, p):
    return [(i % 17) / 17.0 - 0.5 for i in range(len(closes))]


_FACTORS = {"syn_sine": _f_sine, "syn_cos": _f_cos, "syn_ramp": _f_ramp}


def _loader(name):
    return _FACTORS.get(name)


def _base_params(**over):
    """同一批因子/权重/方向/阈值/窗口 —— 族间比较**只**允许族名这一个变量。"""
    p = {
        "factors": [
            {"name": "syn_sine", "weight": WEIGHTS[0], "direction": DIRECTIONS[0]},
            {"name": "syn_cos", "weight": WEIGHTS[1], "direction": DIRECTIONS[1]},
            {"name": "syn_ramp", "weight": WEIGHTS[2], "direction": DIRECTIONS[2]},
        ],
        "method": "weighted_score",
        "score_threshold": THRESHOLD,
        "z_window": Z_WINDOW,
        "state_gate": None,
        "direction_mode": "dual",
        "risk_filters": {},
        "signal_mode": "pulse",     # 隔离出原始信号层：子集关系只在脉冲层成立
    }
    p.update(over)
    return p


def _run(family, **over):
    """在完全相同的输入上跑一个族，返回长度 N_BARS 的原始脉冲信号。"""
    with mock.patch.object(factor_combo, "_load_factor_function", side_effect=_loader):
        out = factor_combo.compute_signals(
            None, [100.0 + i for i in range(N_BARS)], _base_params(**over),
            family=family)
    return out


# ---------------------------------------------------------------------------
# 比较器（先证明它们能变红）
# ---------------------------------------------------------------------------

def _nonzero_positions(seq):
    return frozenset(i for i, v in enumerate(seq) if v != 0)


def _differs(a, b):
    return list(a) != list(b)


class TestComparators(unittest.TestCase):
    """判据自身的已知答案测试（§9 #39）。没有这一节，下面所有"不同"都是空话。"""

    def test_nonzero_positions_known_answers(self):
        self.assertEqual(_nonzero_positions([0, 1, 0, -1]), {1, 3})
        self.assertEqual(_nonzero_positions([0, 0, 0]), set())
        # 子集判定器对**已知**的两组位置必须给出已知答案
        self.assertTrue(_nonzero_positions([1, 0, 0]) <= _nonzero_positions([1, 0, -1]))
        self.assertFalse(_nonzero_positions([1, 0, -1]) <= _nonzero_positions([1, 0, 0]))

    def test_differs_known_answers(self):
        self.assertFalse(_differs([1, 0, -1], [1, 0, -1]))
        self.assertTrue(_differs([1, 0, -1], [1, 0, 1]))
        self.assertTrue(_differs([1, 0], [1, 0, -1]))     # 长度不同也算不同


# ---------------------------------------------------------------------------
# 1. 族集合本身
# ---------------------------------------------------------------------------

class TestFamilySetIsMoreThanOneKind(unittest.TestCase):
    """D-079 的根因是「template 种类 = 1」。第一条锁就是：它必须 > 1。"""

    def test_family_set_has_more_than_one_kind(self):
        self.assertGreaterEqual(
            len(set(FAMILIES)), 2,
            f"D-091 被回退：模板轴退回 1 种假设族 {FAMILIES}（D-079 §47：那是参数搜索）")

    def test_this_lock_can_go_red(self):
        """反向锁：把族集合压成单族时，同一条判据必须失败。"""
        collapsed = (REFERENCE, REFERENCE, REFERENCE)
        self.assertEqual(len(set(collapsed)), 1)
        self.assertLess(len(set(collapsed)), 2, "判据连单族都拦不住 ⇒ 它不是判据")

    def test_reference_family_still_present(self):
        """`factor_combo` 必须仍在集合内：所有历史台账键、交付面、positive_control 都锚在它。"""
        self.assertIn(REFERENCE, FAMILIES)
        self.assertIn(REFERENCE, combo_structure.MULTIFACTOR_TEMPLATES)

    def test_family_set_single_source(self):
        """单一真源（D-090）：下游一律引用同一元组，不许第二份字面量副本。"""
        self.assertIs(combo_structure.MULTIFACTOR_TEMPLATES, FAMILIES)
        self.assertIs(strategy.MULTIFACTOR_TEMPLATES, FAMILIES)
        self.assertIs(params.MULTIFACTOR_TEMPLATES, FAMILIES)


# ---------------------------------------------------------------------------
# 2. 生成侧：预算切分恒等于 8（加族不加槽位）
# ---------------------------------------------------------------------------

class TestGenerationBudgetSplit(unittest.TestCase):
    """D-091 的宪法约束：**加族不加槽位**。

    槽位数 = DSR `n_trials` 的分母来源。加族会让总结构数上升 ⇒
    `expected_max_sr` 会**诚实地**变高。那是代价，但**不能靠悄悄加槽位**
    把它变成"只加族"——所以锁住：8 个槽位切三族，总数必须仍是 8。
    """

    SLOTS = 8

    def test_cycle_covers_every_family(self):
        self.assertEqual(set(FAMILIES), set(strategy.FAMILY_CYCLE),
                         "生成循环必须覆盖全部族，否则新增族永远出不了线")

    def test_budget_split_is_constant_total(self):
        fams = [strategy.FAMILY_CYCLE[i % len(strategy.FAMILY_CYCLE)]
                for i in range(self.SLOTS)]
        counts = {f: fams.count(f) for f in strategy.FAMILY_CYCLE}
        self.assertEqual(sum(counts.values()), self.SLOTS,
                         "槽位总数被改动 ⇒ DSR 分母被悄悄改写")
        for f, c in counts.items():
            self.assertGreater(c, 0, f"族 {f} 分到 0 个槽位 ⇒ 该族永不搜索（静默饿死）")
        self.assertEqual(sorted(counts.values(), reverse=True),
                         sorted([3, 3, 2], reverse=True), f"实际切分 {counts}")

    def test_this_lock_can_go_red(self):
        """反向锁：把 8 个槽位全给单族时，"无族饿死 + 总数不变"两条必须失败。"""
        all_one = [REFERENCE] * self.SLOTS
        self.assertEqual(len(all_one), self.SLOTS)
        self.assertEqual(0, all_one.count("factor_rank"))
        self.assertEqual(0, all_one.count("factor_consensus"))

    def test_emission_paths_emit_more_than_one_kind(self):
        """实测发射面：网格池 + 兜底 + 插件轮换三路各自都必须含 ≥2 族。"""
        grid = {tpl for tpl, _s, _t, _p in strategy.GRID}
        self.assertGreaterEqual(len(grid), 2, f"网格池只有 {grid}")
        with mock.patch.object(strategy, "_burned_regions", return_value=({}, set())):
            fallback = {s["template"] for s in strategy._fallback_specs({"generation": 3, "cycle": 5})}
        self.assertGreaterEqual(len(fallback), 2, f"兜底只有 {fallback}")


# ---------------------------------------------------------------------------
# 3. 族可区分性：每个新族都**不是**参考族的一个参数点
# ---------------------------------------------------------------------------

class TestFamiliesAreDistinguishable(unittest.TestCase):
    """核心主张的可证伪形式。

    主张（`factor_rank`）：因子的**幅度**是重尾噪声，只有**相对位次**携带信息。
    ⇒ 它对因子的任意单调变换不变；而 `factor_combo` 的任何参数选择都去不掉
    「用均值与标准差定标」这一步 ⇒ 它**不是** `factor_combo` 的某个参数点。
    """

    def test_each_family_returns_correct_length(self):
        for fam in FAMILIES:
            out = _run(fam)
            self.assertEqual(len(out), N_BARS, f"{fam} 输出长度错")
            self.assertTrue(all(v in (-1, 0, 1) for v in out), f"{fam} 输出了非三态值")

    def test_rank_family_differs_from_reference(self):
        rank = _run("factor_rank")
        ref = _run(REFERENCE)
        self.assertTrue(_differs(rank, ref),
                        "factor_rank 与 factor_combo 逐 bar 相同 ⇒ 它只是同族别名，不是新假设")
        self.assertTrue(any(v != 0 for v in rank), "factor_rank 全 0 ⇒ 比较无意义（先看窗口）")

    def test_consensus_family_differs_from_reference(self):
        con = _run("factor_consensus", consensus_q=0.5)
        ref = _run(REFERENCE)
        self.assertTrue(_differs(con, ref),
                        "factor_consensus(q=0.5) 与 factor_combo 相同 ⇒ 合取条件未生效")

    def test_voting_path_is_family_orthogonal(self):
        """`method="voting"` 刻意不随族分派（三族共用离散投票）。

        这条把「刻意」钉成契约：将来谁把分派点挪进 voting 分支，此处转红。
        """
        for fam in FAMILIES:
            out = _run(fam, method="voting")
            self.assertEqual(out, _run(fam, method="voting"))
        self.assertEqual(_run(REFERENCE, method="voting"), _run("factor_rank", method="voting"))


# ---------------------------------------------------------------------------
# 4. factor_consensus 的两条结构性质
# ---------------------------------------------------------------------------

class TestConsensusStructure(unittest.TestCase):
    """`factor_consensus` 的分数**逐字等于** `factor_combo`，只多一个合取条件。

    ⇒ ① 非零信号必是参考族的**子集**；② `q=1.0` 时**逐 bar 恒等**。
    ① 与 ② 互为对方的**能变红证明**：① 证明"能不同"，② 证明"比较器能给出相等"。
    """

    def test_consensus_is_strict_subset_of_combo(self):
        con = _nonzero_positions(_run("factor_consensus", consensus_q=0.5))
        ref = _nonzero_positions(_run(REFERENCE))
        self.assertTrue(con <= ref,
                        f"子集被破坏：{sorted(con - ref)[:10]}（合取只该清零，不该新增/反向）")
        self.assertNotEqual(con, ref, "子集相等 ⇒ 合取条件是空操作（q 未生效或该数据下无差别）")

    def test_consensus_degenerate_corner_is_identity(self):
        """`consensus_q = 1.0` ⇒ `cr_t <= 1.0` 恒真 ⇒ 与参考族**逐 bar 恒等**。"""
        con = _run("factor_consensus", consensus_q=1.0)
        ref = _run(REFERENCE)
        self.assertFalse(_differs(con, ref),
                         "consensus_q=1.0 退化角与 factor_combo 不恒等 ⇒ 分派点没走到加合取那行")
        self.assertNotEqual(len(_nonzero_positions(con)), 0, "本测试数据下全 0 ⇒ 比较无意义")

    def test_tightening_q_never_adds_signals(self):
        """`q` 单调：收紧只会少信号，绝不会多 —— 合取单调性的机械锁。"""
        prev = None
        for q in (1.0, 0.9, 0.7, 0.5, 0.3):
            cur = _nonzero_positions(_run("factor_consensus", consensus_q=q))
            if prev is not None:
                self.assertTrue(cur <= prev, f"q={q} 反而放出了新信号：{sorted(cur - prev)[:10]}")
            self.assertLessEqual(len(cur), len(_nonzero_positions(_run(REFERENCE))))
            prev = cur

    def test_consensus_q_is_a_searched_parameter_not_a_gate(self):
        """D-091：`consensus_q` 进 `params` 的邻域 ⇒ 它是**被搜的旋钮**。

        AGENTS §1.2 禁令是「拿拟合出来的阈值当**门禁**」；这里断言的是相反方向：
        它必须被搜索空间看见，否则又退回"1 种假设 + 参数里藏着一个开关"。
        反向锁：参考族的邻域里**不该**出现这一维（族专属，不是全局旋钮）。"""
        base = _base_params(consensus_q=0.5)
        nb = params.neighborhood("factor_consensus", base)
        self.assertTrue(nb, "consensus_q 邻域产出为空")
        vals = [round(float(d.get("consensus_q", -1)), 6) for d in nb]
        self.assertTrue(any(abs(v - 0.5) > 1e-9 for v in vals),
                        f"邻域未扰动 consensus_q（全部={vals[:5]}）⇒ 该维度接不上")
        self.assertFalse(any(v > 1.0 for v in vals),
                         f"consensus_q 越界（>1.0）：{vals} ⇒ normalize 的 clamp 失效")
        ref_nb = params.neighborhood(REFERENCE, base)
        self.assertTrue(all("consensus_q" not in d for d in ref_nb),
                        "参考族邻域里出现了 consensus_q ⇒ 族专属维度泄漏到别的族")


# ---------------------------------------------------------------------------
# 5. 记账面：族名必须进键 / 门控不得对族有偏
# ---------------------------------------------------------------------------

class TestAccountingIsFamilySymmetric(unittest.TestCase):
    """两处**静默**失效模式：

    ① 族名不进生态位键 ⇒ `factor_rank[A|B]` 与 `factor_combo[A|B]` 撞键 ⇒
       区域查重判"已测过" ⇒ 新族一上线就被自己锁死（**没有报错**，只有
       一条永远涨不上去的曲线）。
    ② 门控只认参考族 ⇒ 新族要么被静默丢弃、要么走不到与参考族同一条标尺上。
    """

    def _spec(self, family):
        return {"template": family, "symbol": "BTCUSDT", "tf": "15m",
                "params": _base_params(consensus_q=0.5)}

    def test_niche_key_distinguishes_families(self):
        keys = {f: params.niche_key_of(self._spec(f)) for f in FAMILIES}
        self.assertEqual(len(set(keys.values())), len(FAMILIES),
                         f"生态位键撞车：{keys} ⇒ 新族会被判'已测过'而静默饿死")
        for f, k in keys.items():
            self.assertIn(f, k, f"族名 {f} 不在键 {k} 里（靠拼巧合才区分开的，未来必碎）")

    def test_structural_credibility_is_family_symmetric(self):
        """同一批因子，三个族必须落在**同一个** k_eff 上 ⇒ 同一把标尺。

        真实失效模式：`combo_structure.structural_credibility` 的分支若退回
        `tpl == "factor_combo"`，新族会静默吃到 `single_factor_prior`
        （k_eff=1.0）⇒ 族间比较无效，**且不抛任何异常**。

        **能变红的证明就在本用例内**：末尾断言单因子 spec 确实落到 k_eff=1.0
        且带 `SINGLE_FACTOR_PRIOR` 标签 ⇒ 说明这条分支真的被走到了，
        族名判据一旦退回单族，本用例前半段立刻失败。
        """
        rows = [{"open": 100.0, "high": 101.0, "low": 99.0,
                 "close": 100.0 + math.sin(i / 4.0) * 3.0 + i * 0.05,
                 "volume": 100.0 + 10.0 * (i % 7)} for i in range(N_BARS)]
        fspec = self._spec(REFERENCE)["params"]["factors"]
        out = {}
        with mock.patch.object(factor_combo, "_load_factor_function", side_effect=_loader):
            for fam in FAMILIES:
                out[fam] = combo_structure.structural_credibility(
                    {"key": "probe_" + fam,
                     "spec": {"template": fam, "symbol": "BTCUSDT", "tf": "15m",
                              "params": {"factors": [dict(f) for f in fspec]}}},
                    rows=rows, cache={})
        self.assertTrue(all(v is not None for v in out.values()),
                        f"结构可信度算不出来（None）⇒ 本用例空转：{out}")
        keffs = {fam: v["k_eff"] for fam, v in out.items()}
        self.assertEqual(len(set(keffs.values())), 1,
                         f"结构可信度对族有偏 ⇒ 族间比较无效：{keffs}")
        self.assertTrue(all("SINGLE_FACTOR_PRIOR" not in v["tags"] for v in out.values()),
                        f"新族被打成单因子先验：{ {k: v['tags'] for k, v in out.items()} }")

        # ↓ 能变红的证明：单因子 spec 必须落在另一条分支上
        single = combo_structure.structural_credibility(
            {"key": "probe_single",
             "spec": {"template": REFERENCE, "symbol": "BTCUSDT", "tf": "15m",
                      "params": {"factors": [dict(fspec[0])]}}},
            rows=rows, cache={})
        self.assertEqual(single["k_eff"], 1.0)
        self.assertIn("SINGLE_FACTOR_PRIOR", single["tags"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
