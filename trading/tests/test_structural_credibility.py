# -*- coding: utf-8 -*-
"""D-045 结构可信度乘子：先验曲线与「凑组合无收益」不变量（董事会 2026-09-12 批复）。

## 为什么需要这个文件

董事会批复：
  「单因子出线没问题，但是在**现实概率**中非常低，不能一刀砍死」
  「但不能为了出线而组合 …… 另一个因子完全没作用的情况」

旧实现以**二元否决**执行"禁单因子"（`_final_gate` 硬门禁 A/A2），两个问题：
  ① 与 D-003 自身"严禁设立僵死机械参数门槛"冲突，且会砍掉罕见的**真**单因子信号；
  ② 拦不住凑数组合 —— 实测（BTCUSDT 15m，100k bar，26 个去重组合）
     **46.2% 的 factor_combo 存在"零激活配重"**（某因子激活 0 次），
     却凭 `len(factors) >= 2` 通过了伪 combo 检查。

改为渐变先验后，**最关键的不变量**是：假组合的乘子 == 单因子先验。
否则"随便加一个不工作的因子"就能套利（既保住多因子身份、又不承担单因子先验），
那本机制就只是把二元禁令换成了更隐蔽的漏洞。

纯函数、零依赖、不读运行态数据 —— 因此**跨环境结果一致**（不必两端各测一遍）。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import combo_structure as cs  # noqa: E402
import config                 # noqa: E402


class TestCredibilityCurve(unittest.TestCase):
    """先验曲线：低概率但不出局、单调、封顶。"""

    def setUp(self):
        c = config.STRUCTURAL_CREDIBILITY
        self.prior = float(c["single_factor_prior"])
        self.floor = float(c["zero_keff_floor"])
        self.full = float(c["full_credit_keff"])

    def test_zero_contribution_hits_floor_not_zero(self):
        """全部因子零贡献 → 地板（不归零，保证排序稳定）。"""
        self.assertAlmostEqual(cs.credibility_of_keff(0.0), self.floor, places=6)
        self.assertGreater(self.floor, 0.0)

    def test_single_factor_gets_low_prior_but_not_zero(self):
        """★ 董事会要求：单因子**不一刀砍死** —— 乘子低但严格大于 0。"""
        v = cs.credibility_of_keff(1.0)
        self.assertAlmostEqual(v, self.prior, places=6)
        self.assertGreater(v, 0.0)
        self.assertLess(v, 1.0)

    def test_full_credit_at_threshold_and_capped(self):
        for k in (self.full, self.full + 1.0, 10.0):
            self.assertAlmostEqual(cs.credibility_of_keff(k), 1.0, places=6)

    def test_monotone_increasing(self):
        xs = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 3.0]
        vs = [cs.credibility_of_keff(x) for x in xs]
        for a, b in zip(vs, vs[1:]):
            self.assertLessEqual(a, b + 1e-12, "单调性被破坏：%s" % list(zip(xs, vs)))

    def test_never_exceeds_one(self):
        for k in (0.0, 1.0, 2.0, 5.0, 100.0):
            self.assertLessEqual(cs.credibility_of_keff(k), 1.0)


class TestNoArbitrageInvariant(unittest.TestCase):
    """★★ 核心不变量：为了出线而"凑"一个因子，不带来任何收益。"""

    def test_fake_combo_equals_single_factor(self):
        """假组合（含 1 个零激活配重 ⇒ k_eff=1）必须与裸单因子**同分**。"""
        single = cs.credibility_of_keff(1.0)
        fake_combo = cs.credibility_of_keff(self._keff_of_fake_combo())
        self.assertAlmostEqual(
            fake_combo, single, places=9,
            msg="假组合乘子必须在数值上恒等于单因子乘子，否则『加个死因子』可套利")

    @staticmethod
    def _keff_of_fake_combo():
        """构造 analyze() 的产物：2 因子、其中 1 个激活 0 次 ⇒ k_eff 应为 1.0。"""
        result = {"act": [100, 0],
                  "pairs": [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 0, "agree": None}],
                  "tags": ["E1_零激活配重"], "dead": ["B"]}
        _contrib, keff, _reasons = cs.contributions(result)
        return keff

    def test_genuine_two_factor_outranks_single_factor(self):
        real_two = cs.credibility_of_keff(2.0)
        self.assertGreater(real_two, cs.credibility_of_keff(1.0))

    def test_adding_a_dead_factor_does_not_raise_credibility(self):
        """1 个真因子 vs 同 1 个真因子 + 1 个零激活因子 —— 乘子必须相同。"""
        keff_one = cs.contributions({"act": [100], "pairs": [], "tags": [], "dead": []})[1]
        keff_plus_dead = self._keff_of_fake_combo()
        self.assertAlmostEqual(
            cs.credibility_of_keff(keff_one), cs.credibility_of_keff(keff_plus_dead),
            places=9, msg="加一个零激活因子不得提高结构可信度")


class TestContributions(unittest.TestCase):
    """每因子贡献的定义式：零激活=0、冗余折半、恒反向折到 1/4、其余=1。"""

    def setUp(self):
        self.c = config.STRUCTURAL_CREDIBILITY

    def _r(self, act, pairs):
        return {"act": act, "pairs": pairs, "tags": [], "dead": []}

    def test_zero_activation_is_zero_contribution(self):
        contrib, keff, reasons = cs.contributions(
            self._r([10, 0], [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 0, "agree": None}]))
        self.assertEqual(contrib[1], 0.0)
        self.assertEqual(keff, 1.0)
        self.assertTrue(reasons[1])

    def test_full_redundancy_halves_both(self):
        contrib, keff, _ = cs.contributions(
            self._r([10, 20], [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 5, "agree": 1.0}]))
        w = float(self.c["redundancy_weight"])
        self.assertAlmostEqual(contrib[0], w, places=9)
        self.assertAlmostEqual(contrib[1], w, places=9)
        self.assertAlmostEqual(keff, 2 * w, places=9)

    def test_full_conflict_quarters_both(self):
        contrib, keff, _ = cs.contributions(
            self._r([10, 20], [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 5, "agree": 0.0}]))
        w = float(self.c["conflict_weight"])
        self.assertAlmostEqual(contrib[0], w, places=9)
        self.assertAlmostEqual(contrib[1], w, places=9)

    def test_partial_agreement_is_full_contribution(self):
        contrib, keff, _ = cs.contributions(
            self._r([10, 20], [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 5, "agree": 0.6}]))
        self.assertEqual(contrib, [1.0, 1.0])
        self.assertEqual(keff, 2.0)

    def test_no_coactivation_is_full_contribution(self):
        """无共激活只是"不共振"，不等于某因子不贡献（E2 单独看不足以折减）。"""
        contrib, keff, _ = cs.contributions(
            self._r([10, 20], [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 0, "agree": None}]))
        self.assertEqual(contrib, [1.0, 1.0])
        self.assertEqual(keff, 2.0)

    def test_worst_partner_wins(self):
        """一个因子与两个同伴分别冗余+冲突时，取更严的冲突权重。"""
        pairs = [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 5, "agree": 1.0},
                 {"i": "A", "j": "C", "ii": 0, "jj": 2, "co": 5, "agree": 0.0}]
        contrib, _k, _r = cs.contributions(self._r([10, 20, 30], pairs))
        self.assertAlmostEqual(contrib[0], float(self.c["conflict_weight"]), places=9)


class TestSingleTemplatePrior(unittest.TestCase):
    """单模板（非 factor_combo）走低先验，且不依赖任何运行态数据。"""

    def test_single_template_gets_prior_without_rows(self):
        got = cs.structural_credibility(
            {"key": "k", "spec": {"template": "iceberg_detection", "symbol": "BTCUSDT",
                                  "tf": "15m", "params": {}}}, rows=None,
            cache={})
        self.assertIsNotNone(got)
        self.assertAlmostEqual(got["credibility"],
                               float(config.STRUCTURAL_CREDIBILITY["single_factor_prior"]),
                               places=6)
        self.assertIn("SINGLE_FACTOR_PRIOR", got["tags"])

    def test_one_factor_combo_also_gets_prior(self):
        got = cs.structural_credibility(
            {"key": "k", "spec": {"template": "factor_combo", "symbol": "BTCUSDT",
                                  "tf": "15m",
                                  "params": {"factors": [{"name": "a", "weight": 1.0}]}}},
            rows=None, cache={})
        self.assertIsNotNone(got)
        self.assertAlmostEqual(got["k_eff"], 1.0, places=6)

    def test_tolerates_entry_without_spec(self):
        """畸形条目不得抛异常（调用点在终审门内，抛出即炸节点）。"""
        self.assertIsNotNone(cs.structural_credibility({}, rows=None, cache={}))
        self.assertIsNotNone(cs.structural_credibility({"spec": None}, rows=None, cache={}))


class TestToEntryAllTags(unittest.TestCase):
    """四类结构失效都必须能生成**合法知识条目**。

    ★ 本用例是为一个**真实缺陷**设的回归：初版 `_texts` 里写了字面量
    `"方向 100% 相反"`，而该字符串同时是 `%`-格式化模板 —— 于是 `100%` 被解释成
    格式占位符，`to_entry` 抛 `TypeError: not enough arguments for format string`。
    后果**不是报错而是静默**：`scan_population` 照常返回 findings、日志照常打印，
    只有 `upsert_knowledge` 一条都写不出来（实测线上 0 条）——
    正是本项目反复吃亏的"静默失败"。故四类 tag 逐一锁死。
    """

    CASES = {
        "E1_零激活配重": {"act": [10, 0], "dead": ["B"],
                     "pairs": [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 0, "agree": None}],
                     "tags": ["E1_零激活配重"]},
        "E2_无共激活": {"act": [10, 20], "dead": [],
                    "pairs": [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 0, "agree": None}],
                    "tags": ["E2_无共激活"]},
        "E3_共激活全反向": {"act": [10, 20], "dead": [],
                      "pairs": [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 5, "agree": 0.0}],
                      "tags": ["E3_共激活全反向"]},
        "E4_完全冗余": {"act": [10, 20], "dead": [],
                    "pairs": [{"i": "A", "j": "B", "ii": 0, "jj": 1, "co": 5, "agree": 1.0}],
                    "tags": ["E4_完全冗余"]},
    }

    def _finding(self, tag):
        return {"tf": "15m", "factors": [{"name": "A"}, {"name": "B"}],
                "result": self.CASES[tag]}

    def test_all_tags_produce_valid_entry(self):
        required = ("name", "family", "idea", "params", "markets", "market_state",
                    "invalidation", "topic", "cycle", "source", "at")
        for tag in self.CASES:
            e = cs.to_entry(self._finding(tag), 1419)   # 不得抛异常
            for k in required:
                self.assertIn(k, e, "%s 缺字段 %s" % (tag, k))
            self.assertIsInstance(e["params"], list, "%s: params 必须是 list" % tag)
            for p in e["params"]:
                self.assertIsInstance(p, dict)
            self.assertEqual(e["family"], cs.KNOWLEDGE_FAMILY)
            self.assertTrue(e["name"].strip())
            self.assertTrue(e["idea"].strip())

    def test_entry_name_mentions_the_dead_factor(self):
        e = cs.to_entry(self._finding("E1_零激活配重"), 1419)
        self.assertIn("B", e["name"])

    def test_upsert_is_idempotent_by_identity(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            fx = [self._finding(t) for t in self.CASES]
            w1 = cs.upsert_knowledge(fx, 1419, entries_dir=d)
            self.assertEqual(len(w1), len(self.CASES))
            self.assertEqual(len(list(d.glob("struct-*.json"))), len(self.CASES))
            cs.upsert_knowledge(fx, 1420, entries_dir=d)
            files = list(d.glob("struct-*.json"))
            self.assertEqual(len(files), len(self.CASES), "同一身份不得重复新建")
            import json
            o = json.loads(sorted(files)[0].read_text(encoding="utf-8"))
            self.assertEqual(o["evidence"]["n_observations"], 2)
            self.assertEqual(o["evidence"]["first_seen_cycle"], 1419)
            self.assertEqual(o["evidence"]["last_seen_cycle"], 1420)

    def test_upsert_tolerates_empty_and_bad_input(self):
        self.assertEqual(cs.upsert_knowledge([], 1), [])
        self.assertEqual(cs.upsert_knowledge(None, 1), [])


if __name__ == "__main__":
    unittest.main()
