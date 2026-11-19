"""Super-agent CEO-Worker 治理闭环（v2 红队加固版）离线单测。

覆盖：
1. ceo_review 准入分流：禁区/超白名单转 guard.record_zone_proposal，合法白名单带 allowed_files 进 HOTFIX_FILE；
2. self_improve 遇到瞬态 LLM 异常时不调用 ceo_controls.mark_order_failed 白烧订单次数；
3. self_improve._mark_orders("done", ...) 按 addressed / 文件交集 / 无文件名通用单定向核销；
4. ticket_store.tick_stale() 在 next_att >= max_attempts 时转终态 failed，防止僵尸单无限复活。
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import ceo_controls            # noqa: E402
import ceo_review              # noqa: E402
import guard                   # noqa: E402
import nodes.self_improve as si  # noqa: E402
import ticket_store as ts      # noqa: E402


class TestSuperagentCeoWorker(unittest.TestCase):
    def test_ceo_review_routes_forbidden_and_out_of_scope_to_zone_proposals(self):
        with tempfile.TemporaryDirectory() as tmp:
            hotfix_f = os.path.join(tmp, "audit_hotfixes.json")
            review_f = os.path.join(tmp, "ceo_review_latest.json")
            prop_f = Path(tmp) / "zone_proposals.json"
            audit_f = Path(tmp) / "write_guard_audit.json"
            llm_out = {
                "assessment": "ok",
                "bugs": [
                    {"id": "CR-1", "severity": "P0", "task": "修 config.py 报价", "files_hint": "config.py"},
                    {"id": "CR-3", "severity": "P1", "task": "联动修 stats.py 和 daily_report.py", "files_hint": "stats.py, daily_report.py"},
                    {"id": "CR-4", "severity": "P1", "task": "修 stats.py 口径", "files_hint": "agent/stats.py"},
                ],
                "procurement": {"need": False, "want": 0, "families": [], "reason": "ok"},
                "no_fix_reason": "",
            }
            state = {"cycle": 17500}
            with mock.patch.object(ceo_review, "HOTFIX_FILE", hotfix_f), \
                 mock.patch.object(ceo_review, "REVIEW_FILE", review_f), \
                 mock.patch.object(guard, "PROPOSAL_FILE", prop_f), \
                 mock.patch.object(guard, "AUDIT_FILE", audit_f), \
                 mock.patch.object(ceo_review, "_collect_materials", return_value={}), \
                 mock.patch.object(ceo_review.llm, "chat_json", return_value=llm_out), \
                 mock.patch("learn.apply_ceo_procurement", lambda *a, **k: None):
                summary = ceo_review.run_ceo_system_review(state, force=True, dry_run=False)

            self.assertIn("转禁区提案 2 条", summary)
            with open(hotfix_f, encoding="utf-8") as fh:
                hotfixes = json.load(fh)
            self.assertEqual([h["id"] for h in hotfixes], ["CR-4"])
            self.assertEqual(hotfixes[0]["allowed_files"], ["stats.py"])

            proposals = json.loads(prop_f.read_text(encoding="utf-8"))["proposals"]
            prop_files = {p["file"] for p in proposals}
            self.assertIn("config.py", prop_files)
            self.assertIn("daily_report.py", prop_files)

            with open(review_f, encoding="utf-8") as fr:
                rev = json.load(fr)
            self.assertEqual(len(rev["proposals_recorded"]), 2)
            self.assertEqual(len(rev["orders_dispatched"]), 1)

    def test_self_improve_transient_llm_error_preserves_orders(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            orders_f = tmp_path / "ceo_orders.json"
            orders_f.write_text(json.dumps([
                {"id": "ord-1", "task": "修 stats.py", "status": "pending", "priority": 1}
            ]), encoding="utf-8")
            hotfix_f = tmp_path / "audit_hotfixes.json"
            hotfix_f.write_text("[]", encoding="utf-8")

            state = {"cycle": 17501, "generation": 17501}
            with mock.patch.object(si, "D_EVOLUTION", tmp_path), \
                 mock.patch.object(si, "HOTFIX_FILE", hotfix_f), \
                 mock.patch.object(ceo_controls, "ORDERS_FILE", orders_f), \
                 mock.patch.object(ceo_controls, "is_frozen", return_value=False), \
                 mock.patch.object(si, "_quota_exhausted", return_value=False), \
                 mock.patch.object(si, "_quota_consume", return_value=None), \
                 mock.patch.object(si, "_engineering_probe_safe", return_value={"ok": True}), \
                 mock.patch.object(si, "_agent_edit_via_llm", side_effect=RuntimeError("LLM 429 down")), \
                 mock.patch.object(si.notify, "t3_heal", return_value=None):
                res = si.run(state, "")

            self.assertIn("执行失败", res["digest"])
            orders = json.loads(orders_f.read_text(encoding="utf-8"))
            self.assertEqual(orders[0]["status"], "pending")
            self.assertEqual(orders[0].get("attempts", 0), 0)
            self_evo = json.loads((tmp_path / "self_evolution.json").read_text(encoding="utf-8"))
            self.assertEqual(self_evo[-1]["action"], "self_fail")

    def test_self_improve_mark_orders_done_targeted_and_generic(self):
        with tempfile.TemporaryDirectory() as tmp:
            orders_f = Path(tmp) / "ceo_orders.json"
            orders_f.write_text(json.dumps([
                {"id": "o_stats", "task": "修复 stats.py 统计", "status": "pending", "priority": 1},
                {"id": "o_notify", "task": "修复 notify.py 限流", "status": "pending", "priority": 2},
                {"id": "o_generic", "task": "保持周频底线关注", "status": "pending", "priority": 3},
                {"id": "o_addr", "task": "修复 data.py 超时", "status": "pending", "priority": 2},
            ]), encoding="utf-8")
            with mock.patch.object(ceo_controls, "ORDERS_FILE", orders_f):
                si._mark_orders("done", cycle=17502, note="ok",
                                addressed=["o_addr"], changed=["stats.py"])
            by_id = {o["id"]: o["status"] for o in json.loads(orders_f.read_text(encoding="utf-8"))}
            self.assertEqual(by_id["o_stats"], "done")
            self.assertEqual(by_id["o_generic"], "done")
            self.assertEqual(by_id["o_addr"], "done")
            self.assertEqual(by_id["o_notify"], "pending")

    def test_ticket_store_tick_stale_caps_at_max_attempts(self):
        with tempfile.TemporaryDirectory() as tmp:
            sdir = os.path.join(tmp, "state")
            edir = os.path.join(tmp, "evolution")
            old_cache = ts._paths_cache
            ts.init({"state_dir": sdir, "evolution_dir": edir})
            try:
                def _find(target_id):
                    for tk in ts.tickets():
                        if tk["id"] == target_id:
                            return tk
                    raise AssertionError(f"ticket {target_id} not found")

                t0 = ts._now()
                sub = ts.submit("hotfix", "test stale cap", {"id": "H1"},
                                source="audit", source_id="H1", dedupe_key="hotfix:H1")
                tid = sub["ticket"]["id"]

                # 1) attempts 0 -> 1: interrupted returns to open
                ts.claim(worker="w1")
                with mock.patch.object(ts, "_now", return_value=t0 + 3600.0), \
                     mock.patch.dict(os.environ, {"TICKET_STALE_S": "1800"}):
                    self.assertEqual(ts.tick_stale(), 1)
                self.assertEqual(_find(tid)["status"], "open")
                self.assertEqual(_find(tid)["attempts"], 1)

                # 2) attempts 1 -> 2: interrupted still < 3, returns to open
                ts.claim(worker="w1")
                with mock.patch.object(ts, "_now", return_value=t0 + 7200.0), \
                     mock.patch.dict(os.environ, {"TICKET_STALE_S": "1800"}):
                    self.assertEqual(ts.tick_stale(), 1)
                self.assertEqual(_find(tid)["status"], "open")
                self.assertEqual(_find(tid)["attempts"], 2)

                # 3) attempts 2 -> 3 == max_attempts: terminal failed
                ts.claim(worker="w1")
                with mock.patch.object(ts, "_now", return_value=t0 + 10800.0), \
                     mock.patch.dict(os.environ, {"TICKET_STALE_S": "1800"}):
                    self.assertEqual(ts.tick_stale(), 1)
                tk = _find(tid)
                self.assertEqual(tk["status"], "failed")
                self.assertEqual(tk["attempts"], 3)

                # Survives event-log rebuild
                rebuilt = ts.rebuild()
                self.assertEqual(rebuilt["tickets"][tid]["status"], "failed")
                self.assertEqual(rebuilt["tickets"][tid]["attempts"], 3)
            finally:
                ts._paths_cache = old_cache
                ts._snap = None

    def test_ticket_store_resume_all_caps_at_max_attempts(self):
        with tempfile.TemporaryDirectory() as tmp:
            sdir = os.path.join(tmp, "state")
            edir = os.path.join(tmp, "evolution")
            old_cache = ts._paths_cache
            ts.init({"state_dir": sdir, "evolution_dir": edir})
            try:
                def _find(target_id):
                    for tk in ts.tickets():
                        if tk["id"] == target_id:
                            return tk
                    raise AssertionError(f"ticket {target_id} not found")

                tid = ts.submit("hotfix", "test resume cap", {"id": "R1"},
                                source="audit", source_id="R1", dedupe_key="hotfix:R1")["ticket"]["id"]
                for expected_att in (1, 2):
                    ts.claim(worker="w1")
                    self.assertEqual(ts.resume_all(), 1)
                    self.assertEqual(_find(tid)["status"], "open")
                    self.assertEqual(_find(tid)["attempts"], expected_att)

                ts.claim(worker="w1")
                self.assertEqual(ts.resume_all(), 1)
                self.assertEqual(_find(tid)["status"], "failed")
                self.assertEqual(_find(tid)["attempts"], 3)
                self.assertEqual(ts.rebuild()["tickets"][tid]["status"], "failed")
            finally:
                ts._paths_cache = old_cache
                ts._snap = None


if __name__ == "__main__":
    unittest.main()
