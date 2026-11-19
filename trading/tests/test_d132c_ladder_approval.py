# -*- coding: utf-8 -*-
"""D-132c 契约锁：放宽类阶梯不得自动推进，且推进必须入审计台账。

背景（2026-11-03 实测）：阶梯在 6 小时内自动从 level 0 推到 4，其中 2 级是
**放宽**（inner_n 30→20、E 门 0.20→0.15），161 轮停滞换来 0 晋升；而
`evolution/audit.json` 里一条阶梯记录都没有。修法：
  · 扩展搜索类（1/3 级）保持自动；
  · 放宽类（2/4/5 级）必须 `board_request.is_approved("LADDER_N")`；
  · 每次推进/回退/被拦都写 `evolution/audit.json`。
"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import relax_ladder as rl  # noqa: E402


def _state(level=1, streak=999, last_relax=0):
    return {"level": level, "stall_streak": streak, "last_relax_cycle": last_relax,
            "history": [], "locked": False, "terminal": False}


class TestApprovalGate(unittest.TestCase):
    def setUp(self):
        self._old = rl._board.is_approved
        self._old_submit = rl._board.submit
        self._old_pending = getattr(rl._board, "pending", None)
        self.submits = []
        self.pending_items = []
        rl._board.submit = lambda *a, **k: (self.submits.append((a, k)),
                                            self.pending_items.append(a[0]))
        rl._board.pending = lambda: [{"item": i} for i in self.pending_items]

    def tearDown(self):
        rl._board.is_approved = self._old
        rl._board.submit = self._old_submit
        if self._old_pending is not None:
            rl._board.pending = self._old_pending

    def test_expand_level_needs_no_approval(self):
        rl._board.is_approved = lambda item: False
        ok, why = rl.should_advance(_state(level=0), {"validated_count": 0, "promoted": 0, "cycle": 999})
        self.assertTrue(ok, "扩搜索类（1 级）不应被审批拦住: %s" % why)

    def test_relax_level_blocked_without_approval(self):
        rl._board.is_approved = lambda item: False
        ok, why = rl.should_advance(_state(level=1), {"validated_count": 0, "promoted": 0, "cycle": 999})
        self.assertFalse(ok)
        self.assertIn("需董事会批准", why)
        self.assertIn("LADDER_2", why)

    def test_relax_level_allowed_with_approval(self):
        rl._board.is_approved = lambda item: item == "LADDER_2"
        ok, why = rl.should_advance(_state(level=1), {"validated_count": 0, "promoted": 0, "cycle": 999})
        self.assertTrue(ok, why)

    def test_level4_blocked_even_if_level2_approved(self):
        rl._board.is_approved = lambda item: item == "LADDER_2"
        ok, why = rl.should_advance(_state(level=3), {"validated_count": 0, "promoted": 0, "cycle": 999})
        self.assertFalse(ok)
        self.assertIn("LADDER_4", why)


class TestAuditAndTick(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d132c_")
        self.state_path = os.path.join(self.tmp, "relax_state.json")
        self.audit_path = os.path.join(self.tmp, "audit.json")
        self._old_state_path = rl.state_path
        self._old_audit = rl.AUDIT_FILE
        self._old_approved = rl._board.is_approved
        self._old_submit = rl._board.submit
        rl.state_path = lambda: self.state_path
        rl.AUDIT_FILE = type(rl.AUDIT_FILE)(self.audit_path)
        rl._board.is_approved = lambda item: False
        self.submits = []
        self.pending_items = []
        self._old_pending = getattr(rl._board, "pending", None)
        rl._board.submit = lambda *a, **k: (self.submits.append((a, k)),
                                            self.pending_items.append(a[0]))
        rl._board.pending = lambda: [{"item": i} for i in self.pending_items]
        with open(self.state_path, "w", encoding="utf-8") as fh:
            json.dump(_state(level=1), fh)

    def tearDown(self):
        rl.state_path = self._old_state_path
        rl.AUDIT_FILE = self._old_audit
        rl._board.is_approved = self._old_approved
        rl._board.submit = self._old_submit
        for root, _dirs, files in os.walk(self.tmp, topdown=False):
            for f in files:
                os.remove(os.path.join(root, f))
            os.rmdir(root)

    def _audits(self):
        if not os.path.exists(self.audit_path):
            return []
        with open(self.audit_path, encoding="utf-8") as fh:
            return json.load(fh)

    def test_tick_blocks_and_audits_once(self):
        st, note = rl.tick(1000, 0)
        self.assertEqual(int(st.get("level") or 0), 1, "不得自动推进到放宽级")
        self.assertIn("lv1", note)
        self.assertEqual(len(self.submits), 1, "必须提交一条董事会申请")
        ev = [r for r in self._audits() if r.get("action") == "ladder_blocked_需要董事会"]
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]["level"], 2)
        # 第二轮不重复提交
        rl.tick(1001, 0)
        self.assertEqual(len(self.submits), 1, "同一级别不得重复提交")

    def test_tick_advance_writes_audit(self):
        with open(self.state_path, "w", encoding="utf-8") as fh:
            json.dump(_state(level=0), fh)
        st, note = rl.tick(1000, 0)
        self.assertEqual(int(st.get("level") or 0), 1)
        ev = [r for r in self._audits() if r.get("action") == "ladder_advance"]
        self.assertEqual(len(ev), 1, "推进必须入审计台账")
        self.assertEqual((ev[0]["from"], ev[0]["to"]), (0, 1))


if __name__ == "__main__":
    unittest.main()
