# -*- coding: utf-8 -*-
"""D-130h 契约锁：learn 的卡片必须进入 self_improve 的实现队列，并能被结算。

背景（2026-11-03 实测）：知识库 2,267 张卡片，只有 12 个名字被实现成因子（0.5%），
spec 里引用 0 次 ⇒ learn 等于装饰（单次 150s）。修法：learn 写入
`evolution/implement_queue.json`，self_improve 的写码工具环认领，实现后结算。
"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nodes.learn as learn  # noqa: E402
import nodes.self_improve as si  # noqa: E402


class TestLearnToFactorQueue(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d130h_")
        self.q = os.path.join(self.tmp, "implement_queue.json")
        self._old_learn_q = learn.IMPLEMENT_QUEUE
        learn.IMPLEMENT_QUEUE = type(learn.IMPLEMENT_QUEUE)(self.q)

    def tearDown(self):
        learn.IMPLEMENT_QUEUE = self._old_learn_q
        for root, _dirs, files in os.walk(self.tmp, topdown=False):
            for f in files:
                os.remove(os.path.join(root, f))
            os.rmdir(root)

    def test_enqueue_writes_and_dedupes(self):
        cards = [{"name": "A_v1", "formula": "ts_rank(close,5)", "family": "动量", "params": []},
                 {"name": "B_v1", "formula": "cvd/vol", "family": "订单流", "params": []},
                 {"name": "A_v1", "formula": "dup", "family": "x", "params": []}]
        n = learn.enqueue_cards(cards, cycle=7)
        self.assertEqual(n, 2, "同名卡片只能入队一次")
        q = json.load(open(self.q, encoding="utf-8"))
        names = [c["name"] for c in q]
        self.assertEqual(names, ["A_v1", "B_v1"])
        self.assertTrue(all(c["status"] == "pending" for c in q))
        self.assertEqual(q[0]["source_cycle"], 7)

    def test_enqueue_keeps_only_recent_implemented(self):
        old = [{"name": "done%d" % i, "status": "implemented"} for i in range(9)]
        with open(self.q, "w", encoding="utf-8") as fh:
            json.dump(old, fh)
        learn.enqueue_cards([{"name": "new1", "formula": "", "family": "", "params": []}], cycle=1)
        q = json.load(open(self.q, encoding="utf-8"))
        done = [c for c in q if c.get("status") == "implemented"]
        self.assertEqual(len(done), 5, "已实现项只保留最近 5 条，防止无限堆积")
        self.assertEqual(q[0]["name"], "new1", "待实现项必须排在前面")

    def test_enqueue_empty_is_noop(self):
        self.assertEqual(learn.enqueue_cards([], 1), 0)
        self.assertFalse(os.path.exists(self.q))


class TestSelfImproveConsumesQueue(unittest.TestCase):
    def test_cards_block_empty(self):
        self.assertEqual(si.cards_block([]), "")

    def test_cards_block_renders_contract(self):
        blk = si.cards_block([{"name": "X_v1", "formula": "f", "family": "fam",
                               "params": [{"name": "L", "default": 20}]}])
        for must in ("X_v1", "def signal(", "agent/signals_custom/", "params"):
            self.assertIn(must, blk)
        self.assertIn("不要改动任何其它文件", blk)

    def test_close_marks_only_compilable_files(self):
        tmp = tempfile.mkdtemp(prefix="d130h_si_")
        old_q, old_dir = si.IMPLEMENT_QUEUE, si.AGENT_DIR
        try:
            qpath = os.path.join(tmp, "implement_queue.json")
            si.IMPLEMENT_QUEUE = type(si.IMPLEMENT_QUEUE)(qpath)
            si.AGENT_DIR = tmp
            os.makedirs(os.path.join(tmp, "signals_custom"))
            with open(os.path.join(tmp, "signals_custom", "OK_v1.py"), "w", encoding="utf-8") as fh:
                fh.write("def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n    return [0]*len(closes)\n")
            with open(os.path.join(tmp, "signals_custom", "BAD_v1.py"), "w", encoding="utf-8") as fh:
                fh.write("def signal(:\n")
            q = [{"name": "OK_v1", "status": "pending"},
                 {"name": "BAD_v1", "status": "pending"},
                 {"name": "MISSING_v1", "status": "pending"}]
            with open(qpath, "w", encoding="utf-8") as fh:
                json.dump(q, fh)
            done = si.close_implemented_cards(cycle=12)
            self.assertEqual(done, ["OK_v1"], "只有存在且可编译的文件才结算")
            q2 = json.load(open(qpath, encoding="utf-8"))
            st = {c["name"]: c.get("status") for c in q2}
            self.assertEqual(st["OK_v1"], "implemented")
            self.assertEqual(st["BAD_v1"], "pending")
            self.assertEqual(st["MISSING_v1"], "pending")
        finally:
            si.IMPLEMENT_QUEUE, si.AGENT_DIR = old_q, old_dir
            for root, _dirs, files in os.walk(tmp, topdown=False):
                for f in files:
                    os.remove(os.path.join(root, f))
                os.rmdir(root)


if __name__ == "__main__":
    unittest.main()
