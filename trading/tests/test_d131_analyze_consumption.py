# -*- coding: utf-8 -*-
"""D-131 契约锁：analyze 的机器动作必须被 strategy/learn 真正消费。

背景（2026-11-03 实测）：analyze 的 5 个文本数组只被塞进 prompt，没有任何机制
证明它改变了生成或门禁（"发文字、拿文字"）。修法：模型输出白名单 actions →
analyze 校验落盘 → strategy 丢弃被隔离 spec / 调整权重，learn 采用 next_topic。
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nodes.analyze as an  # noqa: E402
import analyze as an_top  # noqa: E402 —— strategy/learn 运行期 import 的是顶层同名模块
import nodes.strategy as st  # noqa: E402
import nodes.learn as learn  # noqa: E402


class TestActionValidation(unittest.TestCase):
    def test_whitelist_and_bounds(self):
        raw = [
            {"kind": "quarantine_factor", "target": "bad_factor", "cycles": 999},
            {"kind": "weight_adjust", "factor": "good", "delta": 0.5},   # 超界
            {"kind": "weight_adjust", "factor": "good", "delta": 0.1},   # 合法
            {"kind": "next_topic", "topic": "资金费率基差"},
            {"kind": "delete_everything", "target": "x"},                 # 非白名单
            {"kind": "quarantine_family"},                                # 缺 target
        ]
        out = an._validate_actions(raw)
        kinds = [a["kind"] for a in out]
        self.assertEqual(len(out), 3, "最多 3 条")
        self.assertIn("quarantine_factor", kinds)
        self.assertIn("weight_adjust", kinds)
        self.assertIn("next_topic", kinds)
        q = [a for a in out if a["kind"] == "quarantine_factor"][0]
        self.assertEqual(q["cycles"], 200, "cycles 应钳到 10~200")
        w = [a for a in out if a["kind"] == "weight_adjust"][0]
        self.assertLessEqual(abs(w["delta"]), 0.1)

    def test_garbage_returns_empty(self):
        self.assertEqual(an._validate_actions(None), [])
        self.assertEqual(an._validate_actions("notalist"), [])
        self.assertEqual(an._validate_actions([1, 2, "x"]), [])


class TestConsumption(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d131_")
        self.path = os.path.join(self.tmp, "analysis_actions.json")
        self._old = an.ACTIONS_FILE
        self._old_top = an_top.ACTIONS_FILE
        an.ACTIONS_FILE = type(an.ACTIONS_FILE)(self.path)
        an_top.ACTIONS_FILE = type(an_top.ACTIONS_FILE)(self.path)

    def tearDown(self):
        an.ACTIONS_FILE = self._old
        an_top.ACTIONS_FILE = self._old_top
        for root, _dirs, files in os.walk(self.tmp, topdown=False):
            for f in files:
                os.remove(os.path.join(root, f))
            os.rmdir(root)

    def _write(self, recs):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(recs, fh, ensure_ascii=False)

    def test_expiry_and_weight_window(self):
        self._write([
            {"cycle": 100, "actions": [{"kind": "quarantine_factor", "target": "f1", "cycles": 10}]},
            {"cycle": 100, "actions": [{"kind": "weight_adjust", "factor": "f2", "delta": 0.1}]},
            {"cycle": 100, "actions": [{"kind": "next_topic", "topic": "新方向A"}]},
        ])
        now = an.load_active_actions(105)
        self.assertEqual([q["target"] for q in now["quarantine"]], ["f1"])
        self.assertEqual(len(now["weight_adjusts"]), 1, "权重调整在 5 轮窗内有效")
        self.assertEqual(now["next_topic"]["topic"], "新方向A")
        expired = an.load_active_actions(120)
        self.assertEqual(expired["quarantine"], [], "隔离到期后不再返回")

    def test_strategy_drops_quarantined_spec(self):
        self._write([{"cycle": 1, "actions": [
            {"kind": "quarantine_factor", "target": "bad_f", "cycles": 50}]}])
        specs = [
            {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
             "params": {"factors": [{"name": "bad_f", "weight": 1.0}]}},
            {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
             "params": {"factors": [{"name": "ok_f", "weight": 1.0}]}},
        ]
        kept, stats = st._apply_analysis_actions(specs, 2)
        self.assertEqual(len(kept), 1)
        self.assertEqual(stats["dropped"], 1)
        self.assertIn("ok_f", json.dumps(kept[0]["params"]))

    def test_strategy_applies_weight_adjust_and_renormalizes(self):
        self._write([{"cycle": 1, "actions": [
            {"kind": "weight_adjust", "factor": "a", "delta": 0.1}]}])
        specs = [{"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
                  "params": {"factors": [{"name": "a", "weight": 0.5},
                                         {"name": "b", "weight": 0.5}]}}]
        kept, stats = st._apply_analysis_actions(specs, 2)
        fs = kept[0]["params"]["factors"]
        total = sum(f["weight"] for f in fs)
        self.assertAlmostEqual(total, 1.0, places=3, msg="权重必须归一化")
        self.assertGreater(fs[0]["weight"], fs[1]["weight"], "a 的权重应被调高")
        self.assertEqual(stats["adjusted"], 1)

    def test_template_quarantine_goes_to_ceo_not_auto_applied(self):
        """实测形状：analyze 给的是 `quarantine_family: factor_combo`（模板名）。

        权限分层：分析岗没有资格直接停掉整个模板 ⇒ 转 CEO 队列，不即时生效。
        """
        self._write([{"cycle": 1, "actions": [
            {"kind": "quarantine_family", "target": "factor_combo", "cycles": 50}]}])
        specs = [
            {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
             "params": {"factors": [{"name": "a", "weight": 1.0}]}},
            {"template": "factor_rank", "symbol": "BTCUSDT", "tf": "5m",
             "params": {"factors": [{"name": "b", "weight": 1.0}]}},
        ]
        import ceo_controls
        calls = []
        old_append, old_pending = ceo_controls.append_order, ceo_controls.pending_orders
        ceo_controls.pending_orders = lambda: []
        ceo_controls.append_order = lambda task, params=None, priority=1: calls.append(task)
        try:
            kept, stats = st._apply_analysis_actions(specs, 2)
            self.assertEqual(len(kept), 2, "模板级隔离不得由 analyze 直接生效")
            self.assertEqual(stats["dropped"], 0)
            self.assertEqual(stats.get("ceo_proposed"), 1)
            self.assertTrue(any("factor_combo" in t for t in calls), "必须转 CEO 队列")
        finally:
            ceo_controls.append_order, ceo_controls.pending_orders = old_append, old_pending

    def test_quarantine_cannot_starve_batch(self):
        """最多剪一半：50% 保底，否则一条错误动作就把搜索面砍到近乎归零。"""
        self._write([{"cycle": 1, "actions": [
            {"kind": "quarantine_factor", "target": "a", "cycles": 50}]}])
        specs = [{"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
                  "params": {"factors": [{"name": "a", "weight": 1.0}]}} for _ in range(10)]
        kept, stats = st._apply_analysis_actions(specs, 2)
        self.assertEqual(len(kept), 5, "保底 = 50%")
        self.assertEqual(stats.get("capped"), 5)

    def test_learn_uses_next_topic_without_llm(self):
        self._write([{"cycle": 4, "actions": [{"kind": "next_topic", "topic": "资金费率基差与跨期价差"}]}])
        old_recent, old_chat = learn._recent_topics, learn.llm.chat_json
        try:
            learn._recent_topics = lambda limit=10: ["清算残局多因子组合"]
            learn.llm.chat_json = lambda *a, **k: (_ for _ in ()).throw(
                AssertionError("采用 next_topic 时不得再调 LLM 选题"))
            self.assertEqual(learn._pick_topic({"cycle": 5}), "资金费率基差与跨期价差")
        finally:
            learn._recent_topics, learn.llm.chat_json = old_recent, old_chat


import regime_eval as re  # noqa: E402 —— challenge/optimize 运行期导入的也是顶层模块


class TestVariantSidecarMerge(unittest.TestCase):
    """D-132：变体标签必须并入主侧车，否则入口门永远 label_missing。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d132_")
        self.path = os.path.join(self.tmp, "regime_eval.json")
        self._old = re.sidecar_path
        re.sidecar_path = lambda cyc: self.path

    def tearDown(self):
        re.sidecar_path = self._old
        for root, _dirs, files in os.walk(self.tmp, topdown=False):
            for f in files:
                os.remove(os.path.join(root, f))
            os.rmdir(root)

    def test_merge_adds_once(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(re.sidecar_payload(5, [{"key": "k1#0", "status": "ok"}]), fh)
        n = re.merge_sidecar_items(5, [{"key": "k1#0"}, {"key": "k2#0"}])
        self.assertEqual(n, 1)
        with open(self.path, encoding="utf-8") as fh:
            payload = json.load(fh)
        self.assertEqual(len(payload["items"]), 2)
        self.assertEqual(re.merge_sidecar_items(5, [{"key": "k2#0"}]), 0)

    def test_merge_creates_when_main_missing(self):
        n = re.merge_sidecar_items(7, [{"key": "k9#0"}])
        self.assertEqual(n, 1)
        with open(self.path, encoding="utf-8") as fh:
            payload = json.load(fh)
        self.assertEqual(payload["cycle"], 7)


class TestQuarantineDedupeCap(unittest.TestCase):
    """D-132b：analyze 不得跨轮重复提议，也不得无限累积隔离。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d132b_")
        self.path = os.path.join(self.tmp, "analysis_actions.json")
        self._old = an.ACTIONS_FILE
        an.ACTIONS_FILE = Path(self.path)

    def tearDown(self):
        an.ACTIONS_FILE = self._old
        for root, _dirs, files in os.walk(self.tmp, topdown=False):
            for f in files:
                os.remove(os.path.join(root, f))
            os.rmdir(root)

    def test_dedupe_across_cycles(self):
        an._write_actions(1, [{"kind": "quarantine_factor", "target": "f1"}], "llm")
        an._write_actions(2, [{"kind": "quarantine_factor", "target": "f1"},
                              {"kind": "quarantine_factor", "target": "f2"}], "llm")
        with open(self.path, encoding="utf-8") as fh:
            hist = json.load(fh)
        self.assertEqual([len(h["actions"]) for h in hist], [1, 1])
        self.assertEqual(hist[1]["actions"][0]["target"], "f2")

    def test_active_cap(self):
        many = [{"kind": "quarantine_factor", "target": "f%d" % i}
                for i in range(an.MAX_ACTIVE_QUARANTINES + 1)]
        an._write_actions(1, many, "llm")
        with open(self.path, encoding="utf-8") as fh:
            hist = json.load(fh)
        self.assertEqual(len(hist[-1]["actions"]), an.MAX_ACTIVE_QUARANTINES,
                         "活动隔离超过上限的新提议必须被丢弃")


if __name__ == "__main__":
    unittest.main()