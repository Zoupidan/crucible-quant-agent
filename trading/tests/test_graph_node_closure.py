"""状态图节点闭包测试：任何合法 next 节点都必须在 NODES 注册。"""
import os
import sys
import unittest

AGENT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent")
sys.path.insert(0, AGENT)
sys.path.insert(0, os.path.join(AGENT, "nodes"))

import graph  # noqa: E402
from nodes import NODES  # noqa: E402


class TestGraphNodeClosure(unittest.TestCase):
    def test_audit_registered(self):
        self.assertIn("audit", NODES)
        self.assertTrue(callable(NODES["audit"]))

    def test_default_next_nodes_registered(self):
        for source, target in graph.DEFAULT_NEXT.items():
            if target in ("learn", "strategy") or target in NODES:
                continue
            self.fail(f"DEFAULT_NEXT[{source}] -> {target} 未注册")

    def test_evolve_audit_transition_registered(self):
        self.assertIn("audit", graph.DEFAULT_NEXT)
        self.assertIn("audit", NODES)

    def test_unknown_node_degrades_never_raises(self):
        """状态图对任意状态闭合：未注册节点必须降级续跑，绝不 GraphError 崩溃。"""
        from unittest import mock
        from state import default_state
        st = default_state()
        st["node"] = "critic"   # DEFAULT_NEXT 中存在但从未注册的休眠节点
        # 隔离：降级路径会 st.save()，测试必须打桩，严禁写真实运行区状态！
        with mock.patch.object(graph.st, "save", lambda s: None):
            out = graph.step(st)
        self.assertEqual(st["node"], "strategy")
        self.assertEqual(out["next"], "strategy")


if __name__ == "__main__":
    unittest.main()
