# -*- coding: utf-8 -*-
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent"))
"""董事会申请通道的机械锁。

核心不变量：
1. **pending 不改变任何东西**（申请 ≠ 执行）
2. **批准只对那一条生效**
3. **读不到文件 ⇒ fail-closed（当作没批准）**
4. **通知失败/被限流，申请不丢**（文件是持久通道，Telegram 只是通知）
"""
import json
import os
import tempfile
import unittest

os.environ.setdefault("DSH_STATE_DIR", tempfile.mkdtemp(prefix="br_test_"))
# 2026-11-03：本模块的 submit 会真的调 `notify.board()`（Tier 2）。单独跑它时没有
# 套件的 `tests/_gate15_guard.py` 那道网 ⇒ 实测真的把「📋 董事会申请」发给用户
# （state/board_calls.json 当日 count 0 → 1 可证）。按 test_universe_regen 的同一
# 纪律：单独运行也置测试模式（`delivery_stats()["external_calls"]` 恒 0）。
# 这条**只隔离外发**，不改任何被判据的语义。
os.environ.setdefault("DSH_TEST_MODE", "1")

from agent import board_request as BR  # noqa: E402


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="br_")
        os.environ["DSH_STATE_DIR"] = self.tmp
        p = os.path.join(self.tmp, "board_requests.json")
        if os.path.exists(p):
            os.remove(p)

    def tearDown(self):
        pass


class TestSubmit(_Base):
    def test_submit_is_pending_and_changes_nothing(self):
        r = BR.submit("F1", 2.0, 1.5, "样本不足，想放宽以验证是否有信号")
        self.assertEqual(r["status"], "pending")
        self.assertFalse(BR.is_approved("F1"), "pending 绝不能被读成已批准")

    def test_reason_required(self):
        with self.assertRaises(ValueError):
            BR.submit("F1", 2.0, 1.5, "   ")

    def test_unknown_item_rejected(self):
        with self.assertRaises(ValueError):
            BR.submit("F9", 1, 2, "不存在")

    def test_duplicate_pending_not_stacked(self):
        a = BR.submit("F2", 300, 100, "换手太高想降")
        b = BR.submit("F2", 300, 50, "再提一次")
        self.assertEqual(a["id"], b["id"], "同一 item 已有 pending 时不应重复登记")
        self.assertEqual(len(BR.pending()), 1)

    def test_all_three_floors_and_ladder7_supported(self):
        for i, item in enumerate(("F1", "F2", "F3", "LADDER_7")):
            BR.submit(item, i, i + 1, "理由%d" % i)
        self.assertEqual(len(BR.pending()), 4)


class TestApproveReject(_Base):
    def test_approve_makes_it_effective(self):
        r = BR.submit("F1", 2.0, 1.5, "理由")
        self.assertFalse(BR.is_approved("F1"))
        self.assertTrue(BR.approve(r["id"]))
        self.assertTrue(BR.is_approved("F1"))

    def test_approve_is_per_item_not_batch(self):
        a = BR.submit("F1", 2.0, 1.5, "理由A")
        BR.submit("F2", 300, 100, "理由B")
        BR.approve(a["id"])
        self.assertTrue(BR.is_approved("F1"))
        self.assertFalse(BR.is_approved("F2"), "批准 F1 不得同时批准 F2")

    def test_approve_unknown_id_returns_false(self):
        self.assertFalse(BR.approve("BR-not-exist"))

    def test_reject_never_effective(self):
        r = BR.submit("F1", 2.0, 1.5, "理由")
        self.assertTrue(BR.reject(r["id"], note="不行"))
        self.assertFalse(BR.is_approved("F1"))

    def test_cannot_approve_twice(self):
        r = BR.submit("F1", 2.0, 1.5, "理由")
        self.assertTrue(BR.approve(r["id"]))
        self.assertFalse(BR.approve(r["id"]), "已批的不能再批一次")


class TestExpiry(_Base):
    def test_expired_not_effective(self):
        r = BR.submit("F1", 2.0, 1.5, "理由", ttl=-1)  # 立刻过期
        self.assertEqual(BR.expire_stale(), 1)
        self.assertFalse(BR.is_approved("F1"))
        rec = [x for x in BR._load()["requests"] if x["id"] == r["id"]][0]
        self.assertEqual(rec["status"], "expired")

    def test_retry_cap(self):
        for _ in range(BR.MAX_RETRIES):
            BR.submit("F3", 7.0, 14.0, "理由", ttl=-1)
            BR.expire_stale()
        with self.assertRaises(RuntimeError):
            BR.submit("F3", 7.0, 14.0, "还想试")

    def test_expire_does_not_touch_approved(self):
        r = BR.submit("F1", 2.0, 1.5, "理由")
        BR.approve(r["id"])
        self.assertEqual(BR.expire_stale(now=9e18), 0)
        self.assertTrue(BR.is_approved("F1"))

    def test_pending_hides_expired_without_writing(self):
        """D-136-B：过期记录不得被 `pending()` 报成待批（读侧判 TTL，且不落盘）。

        变红路径：把 `pending()` 的 TTL 判定删掉 ⇒ 第一条断言非空；
        若为了让它过去而在 `pending()` 里顺手 `save_orders` ⇒ 第二条断言红
        （读函数不得改写状态，落盘只归 `expire_stale`）。
        """
        r = BR.submit("F1", 2.0, 1.5, "理由", ttl=-1)
        self.assertEqual(BR.pending(), [], "已过 TTL 的申请仍被报成「待批」")
        rec = [x for x in BR._load()["requests"] if x["id"] == r["id"]][0]
        self.assertEqual(rec["status"], "pending",
                         "pending() 是只读函数：不得顺手把状态改成 expired")

    def test_submit_auto_expires_stale_pending(self):
        """D-136-B：过期 pending 不得永久封锁同 item 的新申请。

        实测缺陷：`expire_stale` 全仓无生产调用点 ⇒ 生产 2026-11-07 的 LADDER_2
        过了 72h 仍是 pending，`submit` 的「已有 pending 不重复提交」把它变成永久封锁。
        变红路径：删掉 `submit` 里的 `expire_stale()` ⇒ 两次提交返回同一 id。
        """
        a = BR.submit("LADDER_2", 30, 20, "理由A", ttl=-1)
        b = BR.submit("LADDER_2", 30, 20, "理由B")
        self.assertNotEqual(a["id"], b["id"],
                            "过期 pending 仍挡着新申请（submit 未在写入前结算 TTL）")
        self.assertEqual([v["id"] for v in BR.pending()], [b["id"]])
        st = {x["id"]: x["status"] for x in BR._load()["requests"]}
        self.assertEqual(st[a["id"]], "expired", "旧记录应被结算为 expired")


class TestFailClosed(_Base):
    def test_missing_file_is_not_approved(self):
        self.assertFalse(BR.is_approved("F1"))

    def test_corrupt_file_is_not_approved(self):
        p = os.path.join(self.tmp, "board_requests.json")
        with open(p, "w", encoding="utf-8") as f:
            f.write("{not json")
        self.assertFalse(BR.is_approved("F1"), "文件损坏必须 fail-closed，不能当已批准")

    def test_digest_reports_unavailable(self):
        p = os.path.join(self.tmp, "board_requests.json")
        with open(p, "w", encoding="utf-8") as f:
            f.write("{not json")
        d = BR.digest()
        self.assertFalse(d["available"])
        self.assertIn("读不到", d["note"])


class TestNotifyDoesNotLoseRequest(_Base):
    def test_notify_failure_keeps_request(self):
        from agent import notify
        orig = getattr(notify, "board", None)

        def _boom(*a, **k):
            raise RuntimeError("telegram 挂了")

        notify.board = _boom
        try:
            r = BR.submit("F1", 2.0, 1.5, "理由")
        finally:
            if orig is not None:
                notify.board = orig
        self.assertEqual(r["status"], "pending")
        self.assertFalse(r.get("notified"))
        self.assertIn("落盘", r.get("notify_note", ""))
        self.assertEqual(len(BR.pending()), 1, "通知失败但申请必须还在")

    def test_notify_uses_tier2_board_not_custom_http(self):
        """不许自建通知通道：必须走 notify.board（Tier 2，受限流）。

        注意：不能断言 `"requests." not in src` —— 文件名 `board_requests.json`
        本身就含有 `requests.`。要查的是**真正的 HTTP 客户端导入/调用**。
        """
        import inspect
        src = inspect.getsource(BR)
        self.assertIn("notify.board", src)
        for bad in ("import requests", "from requests", "urllib.request", "httpx", "aiohttp"):
            self.assertNotIn(bad, src, "不得自建 HTTP 通知通道：%s" % bad)


class TestNoThresholdDuplication(unittest.TestCase):
    def test_module_does_not_hardcode_floor_values(self):
        """底线数值的唯一真源是 objective_floor（现值 F1=1.50 / F2=52 / F3=7 天），本模块不得复制；
        旧值 2.0/300/7.0 同样禁止出现（D-155c B5：契约按 objective_floor 现值补齐）。"""
        import inspect
        src = inspect.getsource(BR)
        for bad in ("2.0", "300", "7.0", "1.50", "1.5"):
            self.assertNotIn(bad, src.replace("MAX_RETRIES", ""),
                             "本模块不应出现底线数值 %s" % bad)


if __name__ == "__main__":
    unittest.main()
