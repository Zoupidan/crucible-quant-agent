# -*- coding: utf-8 -*-
"""D-130f 契约锁：learn 不得重复挖掘同一主题。

实测背景（2026-11-03）：4 小时内 5 次 learn，主题几乎相同（"清算带/订单簿深度吸收 × 量比确认"），
合计 754s；产物又因因子名相似被丢弃。修法：选题带"近期主题"去重，没有新方向就跳过，
**不改任何生成质量参数**。
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nodes.learn as learn  # noqa: E402


class TestTopicDedupe(unittest.TestCase):
    def test_similar_topics_detected(self):
        recent = ["BTCUSDT 15m 清算带/订单簿深度吸收 × 量比>1.5x确认的流动性-动量组合"]
        same = "BTCUSDT 15m 清算带-订单簿深度吸收 × 动量量比>1.5x 确认的 factor_combo"
        self.assertTrue(learn._topic_similar(same, recent))

    def test_different_topics_not_flagged(self):
        recent = ["清算带/订单簿深度吸收"]
        self.assertFalse(learn._topic_similar("资金费率基差套利与跨期价差", recent))

    def test_pick_topic_returns_empty_when_llm_keeps_repeating(self):
        old_recent, old_chat = learn._recent_topics, learn.llm.chat_json
        try:
            learn._recent_topics = lambda limit=10: ["清算带/订单簿深度吸收 × 量比确认"]
            learn.llm.chat_json = lambda *a, **k: {"topic": "清算带/订单簿深度吸收 × 量比>1.5x确认"}
            self.assertEqual(learn._pick_topic({"cycle": 9}), "",
                             "LLM 两次都给重复主题时应返回空，而不是照挖")
            # 给一个不同主题时应当接受
            learn.llm.chat_json = lambda *a, **k: {"topic": "资金费率基差与跨期价差"}
            self.assertEqual(learn._pick_topic({"cycle": 9}), "资金费率基差与跨期价差")
        finally:
            learn._recent_topics, learn.llm.chat_json = old_recent, old_chat

    def test_run_skips_without_calling_llm(self):
        old_pick, old_chat = learn._pick_topic, learn.llm.chat_json
        try:
            learn._pick_topic = lambda state: ""
            learn.llm.chat_json = lambda *a, **k: (_ for _ in ()).throw(
                AssertionError("跳过时不得再调 LLM"))
            out = learn.run({"cycle": 9}, "")
            self.assertIn("跳过", out["digest"])
            self.assertEqual(out["added"], [])
            self.assertEqual(out["source"], "skipped")
        finally:
            learn._pick_topic, learn.llm.chat_json = old_pick, old_chat


if __name__ == "__main__":
    unittest.main()
