# -*- coding: utf-8 -*-
"""D134 T7：五通道适配器影子双写单测（TC-18 / TC-19 / TC-30 + 映射/幂等/不一致）。

全程把源队列与工单账本都指向 `tempfile.mkdtemp()`（env 注入 + `ticket_store.init`），
**不读写任何真实运行态**（闸门 15）。影子四约束：只读源、失败只告警、user_tasks 不删、
启动导入存量。
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
AGENT = os.path.join(TRADING, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import ticket_store as T  # noqa: E402
import tickets_adapters as A  # noqa: E402


class AdaptersTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="adp_")
        self.evo = os.path.join(self.tmp, "evolution")
        self.strat = os.path.join(self.tmp, "strategies")
        os.makedirs(self.evo)
        os.makedirs(self.strat)
        self._env = {k: os.environ.get(k) for k in
                     ("TICKETS_ADAPTER_EVOLUTION", "TICKETS_ADAPTER_STRATEGIES",
                      "TICKETS_DIR", "TICKETS_ENABLED")}
        os.environ["TICKETS_ADAPTER_EVOLUTION"] = self.evo
        os.environ["TICKETS_ADAPTER_STRATEGIES"] = self.strat
        os.environ.pop("TICKETS_DIR", None)
        T.init({"state_dir": os.path.join(self.tmp, "state"), "evolution_dir": self.evo})

    def tearDown(self):
        T._paths_cache = None
        T._snap = None
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ---- helpers ----
    def _write(self, rel_dir, name, obj):
        with open(os.path.join(rel_dir, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)

    def _write_all(self):
        self._write(self.evo, "implement_queue.json", [{"name": "F1", "cycle": 5}])
        self._write(self.evo, "audit_hotfixes.json", [{"id": "h-1", "task": "修 A", "status": "pending"}])
        self._write(self.evo, "procurement.json", {"need": True, "cycle": 7, "reason": "缺因子"})
        self._write(self.strat, "user_tasks.json", [{"task": "做多 BTC"}])
        self._write(self.evo, "ceo_orders.json", [{"id": "o-1", "subject": "批准 X", "status": "pending"}])

    def _kinds(self):
        return sorted({tk["kind"] for tk in T.tickets()})

    # ---- TC-19 五通道映射 ----
    def test_tc19_five_channel_mapping(self):
        self._write_all()
        counts = A.import_pending()
        for k in ("factor", "hotfix", "procurement", "user_task", "ceo_order"):
            self.assertEqual(counts.get(k), 1, "五通道各建 1 单: %s in %r" % (k, counts))
        by_kind = {tk["kind"]: tk for tk in T.tickets()}
        self.assertEqual(by_kind["factor"]["source"], "learn")
        self.assertEqual(by_kind["hotfix"]["source"], "audit")
        self.assertEqual(by_kind["procurement"]["source"], "ceo_review")
        self.assertEqual(by_kind["user_task"]["source"], "user")
        self.assertEqual(by_kind["ceo_order"]["source"], "ceo_controls")
        self.assertEqual(by_kind["hotfix"]["dedupe_key"], "hotfix:h-1")

    def test_tc19_dedupe_key_stable_and_idempotent(self):
        self._write_all()
        A.import_pending()
        n1 = len(T.tickets())
        counts2 = A.import_pending()      # 再导入一次 ⇒ 全 duplicate
        self.assertEqual(len(T.tickets()), n1, "重复导入不得新建")
        self.assertTrue(all(v == 0 for k, v in counts2.items() if k != "errors"), counts2)
        self.assertEqual(A.k_factor("F1"), "factor:F1")
        self.assertEqual(A.k_ceo("o-1"), "ceo:o-1")

    # ---- TC-19 影子期一致性：比 key 集合，不比总数 ----
    def test_tc19_mismatch_zero_then_detects_new(self):
        self._write_all()
        A.import_pending()
        self.assertEqual(A.mismatch(), [], "导入后 key 集合应完全一致")
        self._write(self.evo, "implement_queue.json",
                    [{"name": "F1", "cycle": 5}, {"name": "F2", "cycle": 6}])
        self.assertEqual(A.mismatch(), [A.k_factor("F2")], "新增 pending 应被识别为缺口")

    # ---- TC-18 影子不改行为：源文件逐字节不变 + 失败只告警不抛 ----
    def test_tc18_shadow_does_not_touch_source(self):
        self._write_all()
        before = {}
        for d, n in ((self.evo, "implement_queue.json"), (self.evo, "audit_hotfixes.json"),
                     (self.strat, "user_tasks.json")):
            with open(os.path.join(d, n), "rb") as f:
                before[n] = f.read()
        A.shadow_factor("F1", 5)
        A.shadow_hotfix({"id": "h-1", "task": "修 A"})
        A.shadow_user_task("做多 BTC")
        for d, n in ((self.evo, "implement_queue.json"), (self.evo, "audit_hotfixes.json"),
                     (self.strat, "user_tasks.json")):
            with open(os.path.join(d, n), "rb") as f:
                self.assertEqual(f.read(), before[n], "影子不得改写源 %s" % n)

    def test_tc18_shadow_failure_only_warns(self):
        saved = T._paths_cache
        try:
            T._paths_cache = None        # 未配置 ⇒ submit 抛 invalid_status
            os.environ.pop("TICKETS_DIR", None)
            r = A.shadow_factor("F1", 5)  # 不得抛
            self.assertIsNone(r)
        finally:
            T._paths_cache = saved

    # ---- TC-30 影子期不删除 user_tasks ----
    def test_tc30_user_tasks_not_deleted(self):
        self._write(self.strat, "user_tasks.json", [{"task": "做多 BTC"}])
        A.import_pending()
        A.shadow_user_task("做多 BTC")
        p = os.path.join(self.strat, "user_tasks.json")
        self.assertTrue(os.path.exists(p), "影子期不得删除 user_tasks.json")
        with open(p, encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"task": "做多 BTC"}])

    # ---- procurement 是单条记录：need=False ⇒ 不建单 ----
    def test_procurement_single_record(self):
        self._write(self.evo, "procurement.json", {"need": False, "cycle": 9})
        A.import_pending()
        self.assertNotIn("procurement", self._kinds())
        self._write(self.evo, "procurement.json", {"need": True, "cycle": 9, "reason": "r"})
        A.import_pending()
        self.assertIn("procurement", self._kinds())

    # ---- 源损坏不崩（只读容错） ----
    def test_corrupt_source_tolerated(self):
        with open(os.path.join(self.evo, "implement_queue.json"), "w", encoding="utf-8") as f:
            f.write("{not json")
        counts = A.import_pending()          # 不得抛
        self.assertNotIn("errors", counts)

    # ---- T8 消费切换：on 模式 claim/start/report(done) ----
    def test_t8_on_mode_claim_and_report_done(self):
        os.environ["TICKETS_ENABLED"] = "on"
        self._write(self.evo, "implement_queue.json",
                    [{"name": "F9", "formula": "f", "params": []}])
        A.import_pending()
        cards = A.consume_factor(limit=1)
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]["name"], "F9")
        tid = cards[0]["_ticket_id"]
        tk = [t for t in T.tickets() if t["id"] == tid][0]
        self.assertEqual(tk["status"], "running")
        A.report_factor_done(tid, cycle=1)
        tk = [t for t in T.tickets() if t["id"] == tid][0]
        self.assertEqual(tk["status"], "done")

    # ---- T8 回退：切回 shadow ⇒ 旧队列未被改写、可继续旧消费 ----
    def test_t8_rollback_to_shadow_preserves_old_queue(self):
        os.environ["TICKETS_ENABLED"] = "on"
        self._write(self.evo, "implement_queue.json", [{"name": "F8"}])
        A.import_pending()
        p = os.path.join(self.evo, "implement_queue.json")
        with open(p, "rb") as f:
            before = f.read()
        os.environ["TICKETS_ENABLED"] = "shadow"     # 回退
        self.assertFalse(A.on_enabled())
        self.assertTrue(A.shadow_enabled())
        with open(p, "rb") as f:
            self.assertEqual(f.read(), before, "on/shadow 不得改写旧队列 ⇒ 回退后可继续旧消费")
        c = A.import_pending()
        self.assertTrue(all(v == 0 for k, v in c.items() if k != "errors"), c)


if __name__ == "__main__":
    unittest.main(verbosity=2)
