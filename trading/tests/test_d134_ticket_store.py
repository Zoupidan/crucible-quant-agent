# -*- coding: utf-8 -*-
"""D134 T2/T3：工单账本 `ticket_store` 生命周期机械锁（≥12 用例）。

覆盖 04 清单里的 TC-10 / TC-29 / TC-11 / TC-12 / TC-13 / TC-14 / TC-15 /
TC-16 / TC-17 / TC-34，外加：并发串行化、损坏行回放、归档后重建、终态去重放行。
（TC-18 影子不改行为 / TC-19 五通道映射 / TC-30 影子期不删 user_tasks 属 T7 适配器，
在 `test_d134_tickets_adapters.py` 里覆盖。）

## 隔离（闸门 15）

本模块**不写任何真实运行目录**：每个用例 `setUp` 用 `tempfile.mkdtemp()` 建临时根，
`ticket_store.init({"state_dir": tmp/state, "evolution_dir": tmp/evolution})` 注入；
`tearDown` 清空模块级 `_paths_cache`/`_snap` 并删除临时根。TC-34 的"未配置"用例
显式把 `_paths_cache` 置 None 且清 `TICKETS_DIR`，断言抛 `TicketError("invalid_status")`
——**结构上不可能落到运行态**。
"""
import ast
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
AGENT = os.path.join(TRADING, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import ticket_store as T  # noqa: E402


def _submit(source_id, payload=None, kind="factor", source="learn", cycle=0):
    return T.submit(kind, "工单 %s" % source_id, payload or {"name": source_id},
                    source=source, source_id=source_id, cycle=cycle)


def _find(tid):
    for tk in T.tickets():
        if tk["id"] == tid:
            return tk
    raise AssertionError("ticket %s not found" % tid)


class TicketStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tix_")
        self.sd = os.path.join(self.tmp, "state")
        self.ed = os.path.join(self.tmp, "evolution")
        T.init({"state_dir": self.sd, "evolution_dir": self.ed})
        self._env = {k: os.environ.get(k)
                     for k in ("TICKETS_DIR", "TICKET_STALE_S", "TICKET_MAX_EVENTS")}

    def tearDown(self):
        T._paths_cache = None
        T._snap = None
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _snapshot_file(self):
        with open(os.path.join(self.sd, "tickets.json"), encoding="utf-8") as f:
            return json.load(f)

    def _jsonl_lines(self):
        with open(os.path.join(self.ed, "tickets.jsonl"), encoding="utf-8") as f:
            return [json.loads(x) for x in f if x.strip()]

    # ---- TC-10 幂等 ----
    def test_tc10_idempotent_submit(self):
        r1 = _submit("A_v1", {"name": "A_v1", "cycle": 10})
        r2 = _submit("A_v1", {"name": "A_v1", "cycle": 10})
        self.assertFalse(r1["duplicate"])
        self.assertTrue(r2["duplicate"])
        self.assertEqual(r1["ticket"]["id"], r2["ticket"]["id"])
        self.assertEqual(T.stats()["by_status"].get("open"), 1)

    # ---- TC-29 同名不同 cycle 仍 duplicate（source_id 相同即同一单） ----
    def test_tc29_same_source_diff_cycle_still_duplicate(self):
        _submit("S1", {"name": "S1", "cycle": 10})
        r2 = _submit("S1", {"name": "S1", "cycle": 99})
        self.assertTrue(r2["duplicate"], "source_id 相同即同一单，cycle 变化不影响")
        self.assertEqual(T.stats()["events"], 1)

    # ---- TC-11 同 payload 不同 entity → 两单 ----
    def test_tc11_same_payload_diff_entity_two_tickets(self):
        payload = {"name": "same", "cycle": 5}
        r1 = _submit("ent1", payload)
        r2 = _submit("ent2", payload)
        self.assertFalse(r1["duplicate"])
        self.assertFalse(r2["duplicate"])
        self.assertEqual(T.stats()["by_status"].get("open"), 2)

    # ---- TC-12 非法状态转移一律 TicketError("invalid_status") ----
    def test_tc12_illegal_transitions(self):
        tid = _submit("t12")["ticket"]["id"]
        for fn in (lambda: T.start(tid),               # start 要求 claimed
                   lambda: T.report(tid, "done"),       # report 要求 running
                   lambda: T.heartbeat(tid),            # heartbeat 要求 claimed/running
                   lambda: T.retry(tid)):               # retry 要求 blocked/failed/waiting_person
            with self.assertRaises(T.TicketError) as cm:
                fn()
            self.assertEqual(cm.exception.code, "invalid_status")

    # ---- TC-13 中断恢复：claimed/running 全回 open + recovery_note ----
    def test_tc13_resume_all_reopens_claimed_and_running(self):
        a = _submit("r-a")["ticket"]["id"]
        b = _submit("r-b")["ticket"]["id"]
        T.claim(limit=2)
        T.start(a)                        # a=running, b=claimed
        n = T.resume_all()
        self.assertEqual(n, 2)
        for tid in (a, b):
            tk = _find(tid)
            self.assertEqual(tk["status"], "open")
            self.assertIn("check side effects", tk["recovery_note"])
            self.assertEqual(tk["attempts"], 1)

    def test_tc13b_tick_stale_only_clears_stale(self):
        t0 = T._now()
        a = _submit("st-a")["ticket"]["id"]
        T.claim(limit=1)                     # a claimed 于"真实 now"（≈t0）
        with mock.patch.object(T, "_now", return_value=t0 + 3600.0), \
                mock.patch.dict(os.environ, {"TICKET_STALE_S": "1800"}):
            b = _submit("st-b")["ticket"]["id"]   # 在"未来"落单
            T.claim(limit=1)                      # b 心跳=未来（新鲜）
            n = T.tick_stale()
        self.assertEqual(n, 1, "只有心跳超时的 a 被清")
        self.assertEqual(_find(a)["status"], "open")
        self.assertIn("stale heartbeat", _find(a)["recovery_note"])
        self.assertEqual(_find(b)["status"], "claimed", "新鲜心跳不得被清")

    # ---- TC-14 恢复不重复副作用：消费者先看 note 再决定是否执行 ----
    def test_tc14_recovery_note_reaches_consumer(self):
        tid = _submit("c14")["ticket"]["id"]
        T.claim()
        T.start(tid)
        T.resume_all()
        claimed = T.claim()
        self.assertEqual(len(claimed), 1)
        note = claimed[0]["recovery_note"]
        self.assertTrue(note and "check side effects" in note)

        order = []

        def consume(tk):
            order.append("check")
            if tk.get("recovery_note"):
                return "skipped"            # 先检查后执行 ⇒ 不重复副作用
            order.append("execute")
            return "executed"

        self.assertEqual(consume(claimed[0]), "skipped")
        self.assertEqual(order, ["check"])

    # ---- TC-15 retry：attempts+1→open；超 max_attempts 转 failed 锁死 ----
    def test_tc15_retry_and_locked_after_max(self):
        tid = _submit("retry")["ticket"]["id"]
        T.claim()
        T.start(tid)
        T.report(tid, "failed")
        r = T.retry(tid)
        self.assertEqual(r["status"], "open")
        self.assertEqual(r["attempts"], 1)
        for expect in (2, 3):
            T.claim()
            T.start(tid)
            T.report(tid, "failed")
            r = T.retry(tid)
            self.assertEqual(r["attempts"], expect)
        T.claim()
        T.start(tid)
        T.report(tid, "failed")
        with self.assertRaises(T.TicketError) as cm:
            T.retry(tid)
        self.assertEqual(cm.exception.code, "locked")
        self.assertEqual(_find(tid)["status"], "failed")

    # ---- TC-16 stop 后不可领取 + 终态不可 retry ----
    def test_tc16_stop_then_claim_empty(self):
        tid = _submit("stopme")["ticket"]["id"]
        tk = T.stop(tid, by="operator", reason="用户取消")
        self.assertEqual(tk["status"], "stopped")
        self.assertEqual(T.claim(), [])
        with self.assertRaises(T.TicketError) as cm:
            T.retry(tid)
        self.assertEqual(cm.exception.code, "duplicate_terminal")

    # ---- TC-17 rebuild 一致：回放快照 == 增量快照（逐字段） ----
    def test_tc17_rebuild_equals_incremental(self):
        a = _submit("rb-a")["ticket"]["id"]
        T.claim()
        T.start(a)
        T.report(a, "done", result={"ok": True})
        _submit("rb-b")
        incremental = self._snapshot_file()
        os.remove(os.path.join(self.sd, "tickets.json"))
        T._snap = None
        rebuilt = T.rebuild()
        self.assertEqual(rebuilt, incremental, "回放快照必须与增量快照逐字段一致")

    def test_tc17b_snapshot_seq_mismatch_rebuilds(self):
        _submit("mm-a")
        _submit("mm-b")
        snap = self._snapshot_file()
        snap["seq"] = 0                     # 伪造落后快照
        with open(os.path.join(self.sd, "tickets.json"), "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False)
        T._snap = None
        stats = T.stats()                   # _load 检测 seq 不符 ⇒ 回放修正
        self.assertEqual(stats["events"], 2)
        self.assertEqual(len(T.tickets()), 2)

    # ---- 损坏行回放：崩溃半行被跳过，不崩、不污染 ----
    def test_corrupt_line_replay_skips_torn_write(self):
        tid = _submit("corrupt")["ticket"]["id"]
        with open(os.path.join(self.ed, "tickets.jsonl"), "a", encoding="utf-8") as f:
            f.write('{"seq": 999, "event": "created", "ticket": "tk-bad"\n')   # 半行
        T._snap = None
        rebuilt = T.rebuild()
        self.assertEqual(rebuilt["seq"], 1, "半行不推进 seq")
        self.assertEqual(list(rebuilt["tickets"]), [tid])

    # ---- TC-34 路径注入：init(tmp) 后读写全落 tmp ----
    def test_tc34_path_injection_writes_tmp(self):
        _submit("pi")
        self.assertTrue(os.path.exists(os.path.join(self.ed, "tickets.jsonl")))
        self.assertTrue(os.path.exists(os.path.join(self.sd, "tickets.json")))
        self.assertTrue(os.path.exists(os.path.join(self.sd, "tickets.lock")))

    def test_tc34_unconfigured_raises(self):
        saved = T._paths_cache
        saved_dir = os.environ.get("TICKETS_DIR")
        try:
            T._paths_cache = None
            os.environ.pop("TICKETS_DIR", None)
            with self.assertRaises(T.TicketError) as cm:
                _submit("nope")
            self.assertEqual(cm.exception.code, "invalid_status")
        finally:
            T._paths_cache = saved
            if saved_dir is not None:
                os.environ["TICKETS_DIR"] = saved_dir

    # ---- 并发串行化：多线程写不丢、seq 连续、事件均合法 ----
    def test_concurrent_submits_serialized(self):
        results, errors = [], []

        def worker(i):
            try:
                results.append(_submit("w-%d" % i, {"i": i}))
            except Exception as e:  # noqa: BLE001
                errors.append(e)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(len(results), 5)
        self.assertEqual(T.stats()["events"], 5)
        seqs = sorted(ev["seq"] for ev in self._jsonl_lines())
        self.assertEqual(seqs, [1, 2, 3, 4, 5], "seq 连续且无损坏行")

    # ---- 归档后重建：>TICKET_MAX_EVENTS 整卷归档、rebuild 读归档+当前 ----
    def test_archive_then_rebuild_reads_all(self):
        with mock.patch.dict(os.environ, {"TICKET_MAX_EVENTS": "4"}):
            for i in range(6):
                _submit("arc-%d" % i)
        ad = os.path.join(self.ed, "archive")
        files = [f for f in os.listdir(ad) if f.startswith("tickets-") and f.endswith(".jsonl")]
        self.assertTrue(files, "超过上限必须整卷归档")
        T._snap = None
        rebuilt = T.rebuild()
        self.assertEqual(len(rebuilt["tickets"]), 6)
        self.assertEqual(rebuilt["seq"], 6)

    # ---- H1：主循环必须调用 tick_stale（运行期孤儿回收） ----
    def test_h1_main_loop_wires_tick_stale(self):
        p = os.path.join(TRADING, "agent", "main.py")
        with open(p, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        calls = [n.lineno for n in ast.walk(tree)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and n.func.attr == "tick_stale"]
        self.assertTrue(calls, "main.py 运行期必须调用 ticket_store.tick_stale()（孤儿回收）")

    # ---- 终态去重放行：同键旧轨已终态 ⇒ 允许新建 ----
    def test_dedupe_terminal_allows_new(self):
        r1 = _submit("term")
        tid = r1["ticket"]["id"]
        T.claim()
        T.start(tid)
        T.report(tid, "done")
        r2 = _submit("term")
        self.assertFalse(r2["duplicate"])
        self.assertNotEqual(r2["ticket"]["id"], tid)


if __name__ == "__main__":
    unittest.main(verbosity=2)
