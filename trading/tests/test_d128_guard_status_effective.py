# -*- coding: utf-8 -*-
"""D-128 机械锁：`guard.status()` 必须把「授权还在」与「授权可用」分开报。

缺陷来源（实测）：`authz_active` 只数**未过期**，不比 md5；而写入路径
`assert_operator_write_allowed` 会比 md5，文件一改即拒。
=> 改完 config.py 后，`authz_active` 仍报 1，**而实际写不进去**。

这是「授权仍然存在」与「授权对该文件仍然有效」被混同 —— D-117 同族。
"""
import json
import os
import sys
import tempfile
import time
import unittest

AGENT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import guard  # noqa: E402


def _future():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() + 3600))


def _past():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - 3600))


class TestAuthzEffectiveVsActive(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d128_")
        self.authz = os.path.join(self.tmp, "operator_authz.json")
        self._orig = guard.AUTHZ_FILE
        guard.AUTHZ_FILE = self.authz

    def tearDown(self):
        guard.AUTHZ_FILE = self._orig

    def _write(self, entries):
        with open(self.authz, "w", encoding="utf-8") as f:
            json.dump({"entries": entries}, f, ensure_ascii=False)

    def test_md5_mismatch_is_active_but_not_effective(self):
        """核心用例：未过期但 md5 漂了 => active=1 / effective=0 / stale=1。"""
        self._write([{
            "scope": ["config.py"],
            "by": "operator",
            "reason": "测试",
            "ticket": "D-128",
            "expect_md5": {"config.py": "00000000000000000000000000000000"},
            "authorized_at": "2026-11-02 03:00:00",
            "expires_at": _future(),
        }])
        s = guard.status()
        self.assertEqual(s["authz_active"], 1, "未过期应计入 active")
        self.assertEqual(s["authz_effective"], 0, "md5 不符绝不能算「可用」")
        self.assertEqual(s["authz_md5_stale"], 1)

    def test_matching_md5_is_effective(self):
        cur = guard.md5_of("config.py")
        self.assertTrue(cur, "config.py 应能算出 md5")
        self._write([{
            "scope": ["config.py"],
            "by": "operator",
            "reason": "测试",
            "ticket": "D-128",
            "expect_md5": {"config.py": cur},
            "authorized_at": "2026-11-02 03:00:00",
            "expires_at": _future(),
        }])
        s = guard.status()
        self.assertEqual(s["authz_active"], 1)
        self.assertEqual(s["authz_effective"], 1)
        self.assertEqual(s["authz_md5_stale"], 0)

    def test_expired_is_neither_active_nor_effective(self):
        cur = guard.md5_of("config.py")
        self._write([{
            "scope": ["config.py"],
            "by": "operator",
            "reason": "测试",
            "ticket": "D-128",
            "expect_md5": {"config.py": cur},
            "authorized_at": "2026-11-01 03:00:00",
            "expires_at": _past(),
        }])
        s = guard.status()
        self.assertEqual(s["authz_active"], 0)
        self.assertEqual(s["authz_effective"], 0)

    def test_no_entry_yields_zero_zero(self):
        self._write([])
        s = guard.status()
        self.assertEqual((s["authz_active"], s["authz_effective"], s["authz_md5_stale"]),
                         (0, 0, 0))

    def test_status_keeps_backward_compatible_keys(self):
        """新增键不得删掉既有键（D-107 的做法：加栏不改口径）。"""
        self._write([])
        s = guard.status()
        for k in ("forbidden_count", "authz_entries", "authz_active",
                  "pending_zone_proposals", "audit_entries"):
            self.assertIn(k, s, "既有键 %s 不得消失" % k)


class TestEntryMd5OkSameRuleAsWritePath(unittest.TestCase):
    """`_entry_md5_ok` 的比较规则必须与写入路径逐字一致。"""

    def test_missing_cur_does_not_block(self):
        """mirror 侧文件不存在（cur=None）时按不阻断处理——与写入路径同。"""
        e = {"scope": ["__definitely_missing__.py"],
             "expect_md5": {"__definitely_missing__.py": "deadbeef"}}
        self.assertTrue(guard._entry_md5_ok(e))

    def test_no_expect_md5_does_not_block(self):
        self.assertTrue(guard._entry_md5_ok({"scope": ["config.py"], "expect_md5": {}}))


if __name__ == "__main__":
    unittest.main()
