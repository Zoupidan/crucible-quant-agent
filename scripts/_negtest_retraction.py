#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-150 撤回机制反向测试：撤回生效 / 伪造撤回（不在链内、新锚点无效、旧锚点未登记、字段不全）不生效。"""
import hashlib
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_claims as c  # noqa: E402

GATES = "① 消费方 已过 ② 普查 已过 ③ 数据有效性 已过 ④ 测试即规格 已过"


def fp(s):
    return hashlib.sha1(s.strip().encode("utf-8")).hexdigest()[:8]


def entry(cid, anchor, retract=None, counter="若新锚点失效则推翻"):
    lines = ["### " + cid, "- **结论**：x", "- **类型**：事实", "- **四关**：" + GATES,
             "- **证据**：`m.py:1`", "- **反证搜索**：" + counter, "- **状态**：生效中",
             "- **锚点**：" + anchor]
    if retract:
        lines.append("- **撤回**：" + retract)
    return "\n".join(lines)


def build(blocks, tamper=None):
    out, prev = [], c.GENESIS
    for i, b in enumerate(blocks):
        prev = c.chain_of(prev, c.entry_body(b))
        ch = "0" * 12 if i == tamper else prev
        out.append(b + "\n- **链**：" + ch + "\n")
    return c.parse_ledger("\n---\n\n".join(out))


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        with open(os.path.join(self.d, "m.py"), "w", encoding="utf-8") as f:
            f.write("new_line = 1\nother = 2\n")
        self._roots = c.CODE_ROOTS
        c.CODE_ROOTS = (self.d,)
        self.old = "m.py:1#%s" % fp("old_line = 0")
        self.new_ok = "m.py:1#%s" % fp("new_line = 1")
        self.new_bad = "m.py:2#%s" % fp("new_line = 1")

    def tearDown(self):
        c.CODE_ROOTS = self._roots

    def _map(self, retract, tamper=None, old_anchor=None, counter="若新锚点失效则推翻"):
        a = entry("C-2026-01-01-01", old_anchor or self.old)
        b = entry("C-2026-01-01-02", self.new_ok, retract, counter)
        return c.retraction_map(build([a, b], tamper))

    def test_valid_retraction(self):
        m = self._map("C-2026-01-01-01 %s ⇒ %s" % (self.old, self.new_ok))
        self.assertEqual(len(m), 1)

    def test_not_in_chain(self):
        self.assertEqual(self._map("C-2026-01-01-01 %s ⇒ %s" % (self.old, self.new_ok), tamper=1), {})

    def test_bad_new_anchor(self):
        self.assertEqual(self._map("C-2026-01-01-01 %s ⇒ %s" % (self.old, self.new_bad)), {})

    def test_old_anchor_not_registered(self):
        self.assertEqual(self._map("C-2026-01-01-01 %s ⇒ %s" % (self.old, self.new_ok),
                                   old_anchor="m.py:1#deadbeef"), {})

    def test_incomplete_fields(self):
        self.assertEqual(self._map("C-2026-01-01-01 %s ⇒ %s" % (self.old, self.new_ok), counter="无"), {})


if __name__ == "__main__":
    unittest.main()
