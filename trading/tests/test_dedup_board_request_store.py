# -*- coding: utf-8 -*-
"""机械锁 · 董事会申请只允许**一份**存储（2026-11-02，消除重复实现）。

缺陷形状
--------
`agent/board_request.py` 自己维护 `state/board_requests.json`，而
`agent/ceo_controls.py` 早就有订单存储（`append_order / load_orders / save_orders /
pending_orders` + `evolution/ceo_orders.json`）—— 同一种「待办 + 留痕」写了两遍
（AGENTS.md §1.3 点名的五条重复之一）。

被锁死的不变量
--------------
I1 **单一存储**：申请只写 `ceo_controls` 的订单存储，**不再生成**第二份 JSON。
I2 **不进执行队列**：董事会记录对 `ceo_controls.pending_orders()` 不可见 ⇒
   自愈层既不会去「执行」它，也不会靠 `_mark_orders` 把它批量标 done/failed。
   ⚠️ 这是本设计最要紧的一条：`nodes/self_improve.py:980-986` 的 `_mark_orders`
   会把队列里**所有** pending 订单一律标 done/failed（输入是 `:1111`）——
   若审批状态放在执行队列的 status 机上，「自愈跑一轮」就等于「批量批准底线变更」。
I3 **fail-closed**：存储读不到 ⇒ `is_approved()` False，且 `submit()` **拒绝写入**
   （否则读失败 + 写成功 = 静默覆盖别人的订单）。
I4 **迁移只读**：旧 `state/board_requests.json` 只读合并，**不删、不改**。
I5 **签名不变**：submit/approve/reject/expire_stale/is_approved/pending 六个对外函数
   的签名逐字不变（调用方 `ceo_review.py` 不受影响）。
"""
import inspect
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "agent"
for _p in (str(AGENT), str(AGENT / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config  # noqa: E402
from agent import board_request as BR  # noqa: E402

SIX_PUBLIC = ("submit", "approve", "reject", "expire_stale", "is_approved", "pending")


class _Base(unittest.TestCase):
    def setUp(self):
        self._env = mock.patch.dict(os.environ, {"DSH_TEST_MODE": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

        td = tempfile.TemporaryDirectory(prefix="board_store_")
        self.addCleanup(td.cleanup)
        self.tmp = Path(td.name)
        self.orders = self.tmp / "ceo_orders.json"
        self.legacy = self.tmp / "board_requests.json"

        self._old_env = {k: os.environ.get(k) for k in ("DSH_STATE_DIR",
                                                        "DSH_BOARD_ORDERS_FILE")}
        os.environ["DSH_STATE_DIR"] = str(self.tmp)
        os.environ["DSH_BOARD_ORDERS_FILE"] = str(self.orders)
        self.addCleanup(self._restore_env)

        # 告警节流/计数记账指向 temp（§零写闸门：不得写生产 state/）
        self._d_state = config.D_STATE
        config.D_STATE = self.tmp / "notify_state"
        self.addCleanup(setattr, config, "D_STATE", self._d_state)

        BR._SANDBOX_WARNED = True     # 免掉一次性的沙箱 warning 噪声

    def _restore_env(self):
        for k, v in self._old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def _cc(self):
        return BR._ceo_controls()

    def _orders(self):
        if not self.orders.exists():
            return []
        return json.loads(self.orders.read_text(encoding="utf-8"))

    def _record(self, rec_id):
        return [r for r in self._orders() if r.get("id") == rec_id][0]


class TestSingleStore(_Base):
    """I1：只写 ceo_controls 的那一份。"""

    def test_submit_uses_ceo_orders_and_creates_no_second_json(self):
        r = BR.submit("F1", 2.0, 1.5, "样本不足，想放宽验证")
        self.assertTrue(self.orders.exists(), "申请必须落进 ceo_controls 的订单存储")
        self.assertFalse(self.legacy.exists(), "不得再生成 state/board_requests.json 第二份存储")
        top_jsons = sorted(n for n in os.listdir(self.tmp) if n.endswith(".json"))
        self.assertEqual(top_jsons, ["ceo_orders.json"],
                         "目录顶层只允许一个 JSON 存储，实际=%r" % (top_jsons,))
        rec = self._record(r["id"])
        self.assertEqual(rec["task"], "board_request")
        for key in ("item", "from_value", "to_value", "reason", "expected_effect",
                    "risk", "reversible", "expires_at", "cycle"):
            self.assertIn(key, rec["params"], "params 必须带 %s" % key)
        self.assertTrue(str(rec["status"]).startswith("board_"),
                        "顶层 status 必须落在 board_* 命名空间（不得是执行队列的 pending）")

    def test_storage_path_is_ceo_controls_path(self):
        self.assertEqual(Path(BR._orders_path()), self.orders)

    def test_pending_and_digest_expose_flat_view(self):
        BR.submit("F1", 2.0, 1.5, "理由")
        pend = BR.pending()
        self.assertEqual(len(pend), 1)
        for key in ("id", "item", "status", "expires_at", "reason", "from_value", "to_value"):
            self.assertIn(key, pend[0], "对外形状必须与旧 API 一致：缺 %s" % key)
        d = BR.digest()
        self.assertTrue(d["available"])
        self.assertEqual(d["n_pending"], 1)
        self.assertEqual(d["pending_items"], ["F1"])


class TestNotInExecutorQueue(_Base):
    """I2：执行队列看不见董事会记录（否则自愈层会「执行/批量关闭」审批）。"""

    def test_board_record_invisible_to_pending_orders(self):
        r = BR.submit("F1", 2.0, 1.5, "理由")
        with BR._store():
            ids = [o.get("id") for o in self._cc().pending_orders()]
        self.assertNotIn(r["id"], ids,
                         "董事会记录进入了执行队列 ⇒ self_improve 会把它当命令执行")

    def test_control_real_ceo_order_still_visible(self):
        """对照组：真·CEO 订单必须仍然可见（证明不是把队列整个关掉）。"""
        with BR._store():
            oid = self._cc().append_order("some_task", {"x": 1}, priority=1)
            ids = [o.get("id") for o in self._cc().pending_orders()]
        self.assertIn(oid, ids)

    def test_bulk_close_cannot_flip_approval(self):
        """自愈层 `_mark_orders` 的两种批量动作都不得改变审批结果。"""
        r = BR.submit("F1", 2.0, 1.5, "理由")
        with BR._store():
            cc = self._cc()
            cc.mark_order_done(r["id"], cycle=1, note="批量关闭")
            cc.mark_order_failed(r["id"], cycle=1, note="批量关闭")
        self.assertFalse(BR.is_approved("F1"), "未批准的申请绝不能被批量动作弄成已批准")
        self.assertTrue(BR.approve(r["id"]))
        self.assertTrue(BR.is_approved("F1"))
        with BR._store():
            cc = self._cc()
            cc.mark_order_done(r["id"], cycle=2, note="批量关闭")
            cc.mark_order_failed(r["id"], cycle=2, note="批量关闭")
        self.assertTrue(BR.is_approved("F1"), "已批准的申请也不得被批量动作弄回未批准")


class TestFailClosed(_Base):
    """I3：读不到 ⇒ 不批准；读不到 ⇒ 不写入。"""

    def test_corrupt_store_is_not_approved_and_not_overwritten(self):
        self.orders.write_text("{not json", encoding="utf-8")
        before = self.orders.read_bytes()
        self.assertFalse(BR.is_approved("F1"), "存储损坏必须 fail-closed")
        self.assertEqual(BR.pending(), [])
        d = BR.digest()
        self.assertFalse(d["available"])
        self.assertIn("读不到", d["note"])
        with self.assertRaises(RuntimeError):
            BR.submit("F1", 2.0, 1.5, "理由")
        self.assertEqual(self.orders.read_bytes(), before,
                         "读不到时**禁止**写入（否则等于用一条新申请覆盖整个订单队列）")

    def test_missing_store_is_not_approved(self):
        self.assertFalse(BR.is_approved("F1"))


class TestLegacyMigration(_Base):
    """I4：旧文件只读合并，不删不改。"""

    def _write_legacy(self, **rec):
        base = {"id": "BR-1700000000000", "at": "2026-11-01 00:00:00", "ts": 1.0,
                "cycle": 1, "item": "F3", "item_label": "周内持仓（底线）",
                "from_value": 7.0, "to_value": 14.0, "reason": "旧申请",
                "expected_effect": "", "risk": "", "reversible": True,
                "status": "approved", "expires_at": 9e18}
        base.update(rec)
        self.legacy.write_text(json.dumps({"requests": [base]}, ensure_ascii=False),
                               encoding="utf-8")
        return base

    def test_legacy_approval_is_visible_and_file_untouched(self):
        self._write_legacy()
        before = self.legacy.read_bytes()
        self.assertTrue(BR.is_approved("F3"), "旧文件的批准必须在迁移期继续生效")
        self.assertEqual(self.legacy.read_bytes(), before, "旧文件必须逐字节不变（只读）")

    def test_first_write_persists_the_merge(self):
        legacy = self._write_legacy()
        BR.submit("F1", 2.0, 1.5, "新申请")
        ids = [r.get("id") for r in self._orders()]
        self.assertIn(legacy["id"], ids, "第一次写操作应把旧记录合并进新存储")
        self.assertTrue(self.legacy.exists(), "合并后**不得删除**旧文件")
        self.assertEqual(len([i for i in ids if i == legacy["id"]]), 1, "合并必须按 id 去重")
        self.assertTrue(BR.is_approved("F3"))

    def test_legacy_pending_does_not_resurrect_after_approval(self):
        legacy = self._write_legacy(status="pending", item="F1")
        self.assertTrue(BR.approve(legacy["id"]))
        self.assertTrue(BR.is_approved("F1"))
        # 再读一次：旧文件仍是 pending，但按 id 去重后不得把它翻回 pending
        self.assertEqual([p["id"] for p in BR.pending()], [])
        self.assertTrue(BR.is_approved("F1"))


class TestSignatureStable(unittest.TestCase):
    """I5：六个对外函数签名逐字不变（ceo_review 等调用方不受影响）。"""

    def test_signatures(self):
        want = {
            "submit": (["item", "from_value", "to_value", "reason", "expected_effect",
                        "risk", "reversible", "cycle", "ttl"],
                       {"expected_effect": "", "risk": "", "reversible": True,
                        "cycle": None, "ttl": BR.DEFAULT_TTL}),
            "approve": (["req_id", "by"], {"by": "board"}),
            "reject": (["req_id", "by", "note"], {"by": "board", "note": ""}),
            "expire_stale": (["now"], {"now": None}),
            "is_approved": (["item"], {}),
            "pending": ([], {}),
        }
        self.assertEqual(set(want), set(SIX_PUBLIC))
        for name, (names, defaults) in want.items():
            sig = inspect.signature(getattr(BR, name))
            self.assertEqual([p.name for p in sig.parameters.values()], names,
                             "%s 的参数名变了" % name)
            got = dict((k, v.default) for k, v in sig.parameters.items()
                       if v.default is not inspect.Parameter.empty)
            self.assertEqual(got, defaults, "%s 的默认值变了" % name)

    def test_no_http_client_imported(self):
        """通知仍只走 notify.board（事故教训：不得自建外发通道）。"""
        src = inspect.getsource(BR)
        for bad in ("import requests", "from requests", "urllib.request", "httpx", "aiohttp"):
            self.assertNotIn(bad, src, "不得自建 HTTP 通知通道：%s" % bad)


if __name__ == "__main__":
    unittest.main()
