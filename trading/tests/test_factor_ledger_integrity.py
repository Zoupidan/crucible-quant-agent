# -*- coding: utf-8 -*-
"""因子台账的证据纪律回归防线（地基审计 D1/D2，2026-09-12）。

## D2：`bootstrap_evidence` 曾以「LLM 文本子串命中」伪造证据

原实现把 3 个家族的**固定 delta** 硬编码在 `_SEED_MAP`（22/80、20/78、10/65），
触发条件是 `factor_name in " ".join(analysis["state_observations"])` ——
**LLM 文本里出现该名字就给因子加分**。这不是样本外观测，与本模块头部
「证据只准来自 OOS」的纪律直接冲突。

且其中的 `taker_exhaustion_climax_v1` 正是 c1122 前视事故中**被物理隔离**的因子
（`evolution/lookahead_quarantine.json::quarantined_factors`）。原实现等于每轮
给一个已定性的前视因子反复注入 +22/+20。

## D1：台账 4/460 可达 —— 其余键永不被读取

`family_factor()` 的唯一调用点在 `nodes/optimize.py:410`，其 template 恒为
**多因子族之一**（该节点前置门已过滤
`template in factor_combo.MULTIFACTOR_TEMPLATES`，D-091 起为三族），
故只有 `factor_combo@* / factor_rank@* / factor_consensus@*` 键可达。
清理脚本见 `scripts/purge_unreachable_factor_ledger.py`（其可达前缀也从同一
族集合派生，**不写第二份字面量**）。

纯 Python 3.11 标准库。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import factors  # noqa: E402


def _blank_ledger():
    return {}


class TestBootstrapEvidenceDisabled(unittest.TestCase):
    """D2 回归：bootstrap_evidence 不得再注入任何硬编码分数。"""

    SEED_NAMES = ("taker_exhaustion_climax_v1", "cvd_momentum_continuation_v1")

    def _analysis_blob(self):
        # 故意让 LLM 分析文本命中所有原 seed 因子名
        return {"state_observations": [
            "taker_exhaustion_climax_v1 表现强劲，PF 很高",
            "taker_exhaustion_climax_v1@5m 值得复用",
            "cvd_momentum_continuation_v1 有效",
        ]}

    def test_no_injection_even_when_names_present(self):
        d = _blank_ledger()
        snapshot = dict(d)
        factors.bootstrap_evidence(d, self._analysis_blob(), 1234)
        self.assertEqual(d, snapshot,
                         "分析文本命中 seed 名字时，台账不得被改动（原实现会加分）")

    def test_no_seed_keys_created(self):
        d = _blank_ledger()
        factors.bootstrap_evidence(d, self._analysis_blob(), 1234)
        created = [k for k in d if any(n in k for n in self.SEED_NAMES)]
        self.assertEqual(created, [], "不得再创建 bootstrap seed 键：%s" % created)

    def test_does_not_resurrect_quarantined_factor_score(self):
        """最关键的一条：不得给已被隔离的前视因子加分。"""
        d = {"taker_exhaustion_climax_v1@15m": {
            "name": "taker_exhaustion_climax_v1@15m", "score": 0.0,
            "confidence": 1.0, "evidence_count": 0, "history": []}}
        before = {"score": d["taker_exhaustion_climax_v1@15m"]["score"],
                  "confidence": d["taker_exhaustion_climax_v1@15m"]["confidence"]}
        factors.bootstrap_evidence(d, self._analysis_blob(), 1234)
        e = d["taker_exhaustion_climax_v1@15m"]
        self.assertEqual(e["score"], before["score"], "score 不得被 bootstrap 抬高")
        self.assertEqual(e["confidence"], before["confidence"], "confidence 不得被抬高")

    def test_signature_and_return_preserved(self):
        """调用点在 🔒 evolve.py:1647，签名/返回值形态必须保持兼容。"""
        self.assertEqual(factors.bootstrap_evidence({}, None, 1), 0)
        self.assertEqual(factors.bootstrap_evidence({}, {}, 1), 0)
        self.assertEqual(factors.bootstrap_evidence({}, self._analysis_blob(), 1), 0)


class TestFamilyFactorReachability(unittest.TestCase):
    """D1 语义锁定：只有 {template}@{tf} 精确键可命中；其余一律 0.0。"""

    def test_present_factor_combo_key_returns_score(self):
        d = {"factor_combo@15m": {"score": 42.0}}
        self.assertEqual(factors.family_factor(d, "factor_combo", "15m"), 42.0)

    def test_absent_key_returns_zero(self):
        d = {"sma_cross@15m": {"score": 99.0}}
        self.assertEqual(factors.family_factor(d, "factor_combo", "15m"), 0.0,
                         "只认 factor_combo 键；单模板键即使分数很高也不可达")

    def test_missing_tf_returns_zero(self):
        d = {"factor_combo@15m": {"score": 42.0}}
        self.assertEqual(factors.family_factor(d, "factor_combo", "5m"), 0.0)


if __name__ == "__main__":
    unittest.main()
