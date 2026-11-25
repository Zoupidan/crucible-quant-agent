# -*- coding: utf-8 -*-
"""D-141: Telegram 董事会 <-> CEO 对话桥全离线测试套件（零真实网络套接字）。"""
from __future__ import annotations

import importlib
import io
import json
import logging
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock
import urllib.error

_TESTS_DIR = Path(__file__).resolve().parent
_TRADING_DIR = _TESTS_DIR.parent
_AGENT_DIR = _TRADING_DIR / "agent"
_NODES_DIR = _AGENT_DIR / "nodes"
for _p in (str(_AGENT_DIR), str(_NODES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ.setdefault("DSH_TEST_MODE", "1")

import board_request  # noqa: E402
import ceo_controls  # noqa: E402
import config  # noqa: E402
import guard  # noqa: E402
import llm  # noqa: E402
import relax_ladder  # noqa: E402
import state  # noqa: E402
import stats  # noqa: E402
import tg_ceo_bridge as bridge  # noqa: E402


# 带 TESTPLACEHOLDER 标记，符合 scripts/secret_scan.py 脱敏占位约定
FAKE_TOKEN = "9988776655:TESTPLACEHOLDER_bot_token_for_unit_tests_only"


class _BaseTempEnv(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="d141_tg_"))
        self.d_state = self.tmp / "state"
        self.d_evo = self.tmp / "evolution"
        self.d_strat = self.tmp / "strategies"
        self.d_bt = self.tmp / "backtests"
        self.d_state.mkdir(parents=True, exist_ok=True)
        self.d_evo.mkdir(parents=True, exist_ok=True)
        self.d_strat.mkdir(parents=True, exist_ok=True)
        self.d_bt.mkdir(parents=True, exist_ok=True)

        self.state_file = self.d_state / "state.json"
        self.initial_state_bytes = json.dumps(
            {
                "cycle": 15200,
                "generation": 42,
                "validated_count": 0,
                "population": [{"id": "s1"}, {"id": "s2"}],
                "node": "learn",
            },
            ensure_ascii=False,
        ).encode("utf-8")
        self.state_file.write_bytes(self.initial_state_bytes)

        self.orders_file = self.d_evo / "ceo_orders.json"
        self.zone_file = self.d_evo / "zone_proposals.json"
        self.audit_file = self.d_evo / "write_guard_audit.json"

        self._env_patch = mock.patch.dict(
            os.environ,
            {
                "DSH_TEST_MODE": "1",
                "DSH_STATE_DIR": str(self.d_state),
                "DSH_BOARD_ORDERS_FILE": str(self.orders_file),
                "TG_BOT_TOKEN": FAKE_TOKEN,
                "TG_CHAT_ID": "-1001234567890",
                "TG_OWNER_USER_IDS": "10001,10002",
                "TG_BOT_USERNAME": "cruciblespeakerbot",
            },
            clear=False,
        )
        self._env_patch.start()

        self._patches = [
            mock.patch.object(config, "D_STATE", self.d_state),
            mock.patch.object(config, "D_EVOLUTION", self.d_evo),
            mock.patch.object(config, "D_STRATEGIES", self.d_strat),
            mock.patch.object(config, "D_BACKTESTS", self.d_bt),
            mock.patch.object(state, "D_STATE", self.d_state),
            mock.patch.object(state, "STATE_FILE", self.state_file),
            mock.patch.object(ceo_controls, "ORDERS_FILE", self.orders_file),
            mock.patch.object(guard, "PROPOSAL_FILE", self.zone_file),
            mock.patch.object(guard, "AUDIT_FILE", self.audit_file),
        ]
        for p in self._patches:
            p.start()

        # 防止先序测试（如 test_d132c_ladder_approval.py）遗留对 board_request.pending 的猴补丁
        importlib.reload(board_request)
        relax_ladder.clear_cache()

    def tearDown(self):
        for p in reversed(self._patches):
            p.stop()
        self._env_patch.stop()
        relax_ladder.clear_cache()
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestAuthAndTrigger(unittest.TestCase):
    def test_authorized_message_checks(self):
        allowed = "-1001234567890"
        owners = {10001, 10002}

        ok_group = {
            "from": {"id": 10001, "is_bot": False},
            "chat": {"id": -1001234567890, "type": "supergroup"},
            "text": "@cruciblespeakerbot 状态",
        }
        self.assertTrue(bridge.is_authorized_message(ok_group, allowed, owners))

        # 拒绝 bot 发送
        bot_msg = {
            "from": {"id": 10001, "is_bot": True},
            "chat": {"id": -1001234567890, "type": "supergroup"},
            "text": "@cruciblespeakerbot 状态",
        }
        self.assertFalse(bridge.is_authorized_message(bot_msg, allowed, owners))

        # 拒绝未授权群组
        wrong_chat = {
            "from": {"id": 10001, "is_bot": False},
            "chat": {"id": -1009999999999, "type": "supergroup"},
            "text": "@cruciblespeakerbot 状态",
        }
        self.assertFalse(bridge.is_authorized_message(wrong_chat, allowed, owners))

        # 拒绝非 owner 用户
        wrong_user = {
            "from": {"id": 99999, "is_bot": False},
            "chat": {"id": -1001234567890, "type": "supergroup"},
            "text": "@cruciblespeakerbot 状态",
        }
        self.assertFalse(bridge.is_authorized_message(wrong_user, allowed, owners))

        # 允许 owner 私聊
        priv_owner = {
            "from": {"id": 10002, "is_bot": False},
            "chat": {"id": 10002, "type": "private"},
            "text": "汇报进展",
        }
        self.assertTrue(bridge.is_authorized_message(priv_owner, allowed, owners))

        # allowed_chat_id 为空时 fail-closed
        self.assertFalse(bridge.is_authorized_message(ok_group, "", owners))

    def test_addressing_and_strip(self):
        bot_id = 777001
        uname = "cruciblespeakerbot"

        # @mention 实体触发（大小写无关）
        m_entity = {
            "chat": {"id": -1001, "type": "supergroup"},
            "text": "请 @CrucibleSpeakerBot 汇报 24h 战况",
            "entities": [{"type": "mention", "offset": 2, "length": 19}],
        }
        self.assertTrue(bridge.is_addressed_to_ceo(m_entity, uname, bot_id))

        # reply_to_message 回复机器人触发
        m_reply = {
            "chat": {"id": -1001, "type": "supergroup"},
            "text": "批准",
            "reply_to_message": {"from": {"id": bot_id, "is_bot": True}, "text": "申请 LADDER_5"},
        }
        self.assertTrue(bridge.is_addressed_to_ceo(m_reply, uname, bot_id))

        # /ceo, /status, /approve, /reject 命令触发
        for cmd in ("/ceo 现状如何", "/ceo@CrucibleSpeakerBot 现状", "/status", "/approve LADDER_5", "/reject"):
            self.assertTrue(
                bridge.is_addressed_to_ceo({"chat": {"id": -1001, "type": "group"}, "text": cmd}, uname, bot_id),
                msg=cmd,
            )

        # 未提及机器人的普通群聊应忽略
        m_unaddressed = {
            "chat": {"id": -1001, "type": "supergroup"},
            "text": "今天行情波动好大",
        }
        self.assertFalse(bridge.is_addressed_to_ceo(m_unaddressed, uname, bot_id))

        # strip_addressing 保留核心指令而不破坏文本
        self.assertEqual(bridge.strip_addressing("/ceo@cruciblespeakerbot 看一下状态", uname), "看一下状态")
        self.assertEqual(bridge.strip_addressing("@CrucibleSpeakerBot 批准 LADDER_5", uname), "批准 LADDER_5")
        self.assertEqual(bridge.strip_addressing("/approve LADDER_5", uname), "/approve LADDER_5")


class TestBoardActionsAndRouting(_BaseTempEnv):
    def test_board_approve_and_reject_resolution(self):
        # 空队列安全处理
        receipts, _ = bridge.execute_actions([{"type": "board_approve"}], sender_label="boss")
        self.assertIn("pending=0", receipts[0])

        # 提交两条待批申请
        r1 = board_request.submit("LADDER_5", "p<=0.05", "p99", "连续停滞需要放宽 DSR")
        r2 = board_request.submit("F1", "2.0", "1.5", "放宽盈亏比底线")
        self.assertEqual(len(board_request.pending()), 2)

        # 多条待批且未指明目标 -> 拒绝猜测
        receipts_amb, _ = bridge.execute_actions(
            [{"type": "board_approve", "req_id": "", "item": ""}],
            reply_to_text="早上好",
            sender_label="boss",
        )
        self.assertIn("无法确定批复目标", receipts_amb[0])
        self.assertFalse(board_request.is_approved("LADDER_5"))
        self.assertFalse(board_request.is_approved("F1"))

        # 通过 reply_to_text 唯一命中 r1 (LADDER_5) 并批准
        receipts_rt, _ = bridge.execute_actions(
            [{"type": "board_approve", "req_id": "", "item": ""}],
            reply_to_text=f"董事会申请 {r1['id']} (LADDER_5)：连续停滞",
            sender_label="boss",
        )
        self.assertIn("已批准", receipts_rt[0])
        self.assertTrue(board_request.is_approved("LADDER_5"))
        self.assertFalse(board_request.is_approved("F1"))

        # 仅剩 1 条 pending (F1) 时，无指定 id/item 也可唯一批复驳回
        receipts_single, _ = bridge.execute_actions(
            [{"type": "board_reject", "req_id": "", "item": "", "note": "底线不可降"}],
            sender_label="boss",
        )
        self.assertIn("已驳回", receipts_single[0])
        self.assertEqual(len(board_request.pending()), 0)
        self.assertFalse(board_request.is_approved("F1"))

        # 再建两条测试 exact req_id 与 case-insensitive item 匹配
        r3 = board_request.submit("LADDER_2", 30, 20, "放宽样本地板")
        r4 = board_request.submit("F2", 300, 150, "放宽换手")
        rec_id, _ = bridge.execute_actions(
            [{"type": "board_approve", "req_id": r3["id"], "item": ""}],
            sender_label="boss",
        )
        self.assertIn("已批准", rec_id[0])
        self.assertTrue(board_request.is_approved("LADDER_2"))

        rec_item, _ = bridge.execute_actions(
            [{"type": "board_reject", "req_id": "", "item": "f2", "note": "保持高频"}],
            sender_label="boss",
        )
        self.assertIn("已驳回", rec_item[0])
        self.assertEqual(len(board_request.pending()), 0)

        # 缺有效 id 的脏记录绝不调用 board_request.approve("")
        with mock.patch.object(board_request, "approve") as m_app:
            rec_noid, aud_noid = bridge.execute_actions(
                [{"type": "board_approve", "req_id": "", "item": "LADDER_2"}],
                pending_list=[{"item": "LADDER_2"}],
                sender_label="boss",
            )
        m_app.assert_not_called()
        self.assertIn("缺少有效 id", rec_noid[0])
        self.assertEqual(aud_noid[0]["reason"], "missing_id")

    def test_dispatch_self_improve_allowed_vs_forbidden(self):
        # 1) 允许的工程白名单文件 stats.py -> 写入 audit_hotfixes.json
        recs, audits = bridge.execute_actions(
            [{
                "type": "dispatch_self_improve",
                "task": "修复 stats.py 中窗口为空时的边界日志",
                "files_hint": "stats.py",
                "severity": "P1",
            }],
            sender_label="boss",
            cycle=15200,
        )
        self.assertIn("已派发 self_improve 修复单", recs[0])
        self.assertTrue(audits[0]["ok"])

        hotfixes = json.loads((self.d_evo / "audit_hotfixes.json").read_text(encoding="utf-8"))
        self.assertEqual(len(hotfixes), 1)
        self.assertEqual(hotfixes[0]["source"], "tg_board_ceo")
        self.assertEqual(hotfixes[0]["status"], "pending")
        self.assertEqual(hotfixes[0]["allowed_files"], ["stats.py"])

        # 2) 禁区文件 config.py / evolve_gate.py / daily_report.py -> 拦截并转 zone_proposals.json，绝不写 audit_hotfixes.json
        for bad_file in ("config.py", "nodes/evolve_gate.py", "daily_report.py", "nodes/strategy.py"):
            recs_b, audits_b = bridge.execute_actions(
                [{
                    "type": "dispatch_self_improve",
                    "task": f"修改 {bad_file} 阈值",
                    "files_hint": bad_file,
                    "severity": "P0",
                }],
                sender_label="boss",
                cycle=15201,
            )
            self.assertIn("zone_proposals.json", recs_b[0], msg=bad_file)
            self.assertFalse(audits_b[0]["ok"])

        hotfixes_after = json.loads((self.d_evo / "audit_hotfixes.json").read_text(encoding="utf-8"))
        self.assertEqual(len(hotfixes_after), 1, "禁区/越权请求绝不能写入 audit_hotfixes.json")

        zp = json.loads(self.zone_file.read_text(encoding="utf-8"))
        proposed_files = {p["file"] for p in zp.get("proposals", [])}
        self.assertEqual(
            proposed_files,
            {"config.py", "nodes/evolve_gate.py", "daily_report.py", "nodes/strategy.py"},
        )

    def test_dispatch_user_task(self):
        recs, audits = bridge.execute_actions(
            [
                {"type": "dispatch_user_task", "task": "重点测试 15m 动量突破因子", "directive": ""},
                {"type": "dispatch_user_task", "task": "暂停参数搜索3天", "directive": "pause_param_search", "days": 3},
            ],
            sender_label="boss",
            cycle=15200,
        )
        self.assertEqual(len(recs), 2)
        self.assertTrue(all(a["ok"] for a in audits))
        tasks = json.loads((self.d_strat / "user_tasks.json").read_text(encoding="utf-8"))
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["source"], "tg_board_ceo")
        self.assertEqual(tasks[1]["directive"], "pause_param_search")
        self.assertEqual(tasks[1]["days"], 3.0)

    def test_zone_proposal_reject_and_approve(self):
        # 1) 空队列安全返回
        rec_empty, aud_empty = bridge.execute_actions(
            [{"type": "zone_proposal_reject"}],
            sender_label="boss",
        )
        self.assertIn("pending=0", rec_empty[0])
        self.assertFalse(aud_empty[0]["ok"])
        self.assertEqual(aud_empty[0]["reason"], "empty")

        # 2) 写入 3 条待裁定禁区提案：其中 CR-2026-11-25-01 跨 2 个文件，CR-2026-11-25-02 占 1 个文件
        self.zone_file.write_text(
            json.dumps(
                {
                    "proposals": [
                        {
                            "file": "daily_report.py",
                            "why": "[CR-2026-11-25-01] 修复日报汇总渲染",
                            "cycle": 15200,
                            "at": "2026-11-25 06:00:00",
                            "status": "pending",
                        },
                        {
                            "file": "config.py",
                            "why": "[CR-2026-11-25-01] 修复日报汇总渲染",
                            "cycle": 15200,
                            "at": "2026-11-25 06:00:00",
                            "status": "pending",
                        },
                        {
                            "file": "llm.py",
                            "why": "[CR-2026-11-25-02] 调整超时重试",
                            "cycle": 15201,
                            "at": "2026-11-25 06:05:00",
                            "status": "pending",
                        },
                    ]
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        # 3) 多条不同提案且无指明 -> 拒绝猜测
        rec_amb, aud_amb = bridge.execute_actions(
            [{"type": "zone_proposal_reject", "proposal_id": "", "file": ""}],
            reply_to_text="收到",
            sender_label="boss",
        )
        self.assertIn("无法确定目标", rec_amb[0])
        self.assertFalse(aud_amb[0]["ok"])
        self.assertEqual(aud_amb[0]["reason"], "ambiguous")

        # 4) 按 proposal_id="CR-2026-11-25-01" 批量驳回关联的 2 个文件
        rec_batch, aud_batch = bridge.execute_actions(
            [{"type": "zone_proposal_reject", "proposal_id": "CR-2026-11-25-01", "note": "暂不动日报与配置"}],
            sender_label="boss",
        )
        self.assertIn("已驳回禁区提案", rec_batch[0])
        self.assertIn("daily_report.py", rec_batch[0])
        self.assertIn("config.py", rec_batch[0])
        self.assertTrue(aud_batch[0]["ok"])

        zp_after_reject = json.loads(self.zone_file.read_text(encoding="utf-8"))["proposals"]
        self.assertEqual(zp_after_reject[0]["status"], "rejected")
        self.assertEqual(zp_after_reject[1]["status"], "rejected")
        self.assertEqual(zp_after_reject[0]["reject_reason"], "暂不动日报与配置")
        self.assertEqual(zp_after_reject[2]["status"], "pending")

        # 5) 仅剩 1 条 pending (CR-2026-11-25-02) 时：先验 reply_to_text 命中，再验单条 pending 兜底
        # 先加回一条别的 pending 测 reply_to_text 精确命中 llm.py
        zp_after_reject.append({
            "file": "deliver.py",
            "why": "[CR-2026-11-25-03] 交付包检查",
            "cycle": 15202,
            "at": "2026-11-25 06:08:00",
            "status": "pending",
        })
        self.zone_file.write_text(json.dumps({"proposals": zp_after_reject}, ensure_ascii=False), encoding="utf-8")

        rec_rt, aud_rt = bridge.execute_actions(
            [{"type": "zone_proposal_reject", "proposal_id": "", "file": "", "note": "先不改交付"}],
            reply_to_text="🚧 禁区提案 [CR-2026-11-25-03] deliver.py 申请",
            sender_label="boss",
        )
        self.assertIn("已驳回禁区提案", rec_rt[0])
        self.assertIn("CR-2026-11-25-03", rec_rt[0])
        self.assertTrue(aud_rt[0]["ok"])

        # 6) 现在只剩 CR-2026-11-25-02 一条 pending：测试单条兜底 + zone_proposal_approve 绝不调 guard.grant 且不写 audit_hotfixes.json
        hotfix_file = self.d_evo / "audit_hotfixes.json"
        self.assertFalse(hotfix_file.exists())
        with mock.patch.object(guard, "grant") as m_grant:
            rec_app, aud_app = bridge.execute_actions(
                [{"type": "zone_proposal_approve", "proposal_id": "", "file": "", "note": "同意人工跟进"}],
                sender_label="boss",
            )
        m_grant.assert_not_called()
        self.assertFalse(hotfix_file.exists(), "zone_proposal_approve 绝不能写入 audit_hotfixes.json")
        self.assertIn("approved_manual", json.dumps(
            json.loads(self.zone_file.read_text(encoding="utf-8"))["proposals"][2]
        ))
        self.assertIn("不会自动派给 self_improve", rec_app[0])
        self.assertTrue(aud_app[0]["ok"])
        final_row = json.loads(self.zone_file.read_text(encoding="utf-8"))["proposals"][2]
        self.assertEqual(final_row["status"], "approved_manual")
        self.assertEqual(final_row["approve_note"], "同意人工跟进")


class TestPollOnceAndResilience(_BaseTempEnv):
    def test_poll_once_flow_stale_typing_chunking_and_state_immutability(self):
        now_ts = 1700000500.0
        bstate = bridge._default_bridge_state()
        sent_calls = []

        def fake_tg_api(method, payload=None, timeout=40):
            if method == "getUpdates":
                return {
                    "ok": True,
                    "result": [
                        {
                            "update_id": 100,
                            "message": {
                                "message_id": 10,
                                "date": now_ts - 600,  # >300s 过期消息
                                "from": {"id": 10001, "is_bot": False, "username": "boss"},
                                "chat": {"id": -1001234567890, "type": "supergroup"},
                                "text": "@cruciblespeakerbot 过期指令",
                            },
                        },
                        {
                            "update_id": 101,
                            "message": {
                                "message_id": 11,
                                "date": now_ts - 10,
                                "from": {"id": 10001, "is_bot": False, "username": "boss"},
                                "chat": {"id": -1001234567890, "type": "supergroup"},
                                "text": "@cruciblespeakerbot 汇报详报",
                            },
                        },
                    ],
                }
            sent_calls.append((method, payload))
            return {"ok": True, "result": {"message_id": 900 + len(sent_calls)}}

        long_reply = "\n".join(f"第{i}行：实时状态汇报与检验结论_alpha_beta_[ok]" for i in range(250))
        self.assertGreater(len(long_reply), 4500)

        with mock.patch.object(bridge, "_tg_api", side_effect=fake_tg_api), \
             mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}), \
             mock.patch.object(llm, "chat", return_value=json.dumps({"reply": long_reply, "actions": []}, ensure_ascii=False)):
            count = bridge.poll_once(
                bstate,
                bot_id=777001,
                bot_username="cruciblespeakerbot",
                now=now_ts,
            )

        self.assertEqual(count, 1)
        self.assertEqual(bstate["last_update_id"], 101)
        # 确认发送了 typing + 分片纯文本回复（无 parse_mode）
        self.assertEqual(sent_calls[0][0], "sendChatAction")
        self.assertEqual(sent_calls[0][1]["action"], "typing")
        msg_calls = [c for c in sent_calls if c[0] == "sendMessage"]
        self.assertGreaterEqual(len(msg_calls), 2)
        for idx, (_m, pl) in enumerate(msg_calls):
            self.assertNotIn("parse_mode", pl)
            self.assertLessEqual(len(pl["text"]), 3900)
            if idx == 0:
                self.assertEqual(pl.get("reply_to_message_id"), 11)
            else:
                self.assertNotIn("reply_to_message_id", pl)

        # 确认桥接状态已写盘，且 state/state.json 字节完全未被改动
        persisted = json.loads((self.d_state / "tg_ceo_bridge_state.json").read_text(encoding="utf-8"))
        self.assertEqual(persisted["last_update_id"], 101)
        self.assertEqual(len(persisted["recent_turns"]), 1)
        self.assertEqual(self.state_file.read_bytes(), self.initial_state_bytes)

    def test_poll_once_llm_failure_graceful_fallback(self):
        now_ts = 1700000500.0
        bstate = bridge._default_bridge_state()
        sent_texts = []

        def fake_tg_api(method, payload=None, timeout=40):
            if method == "getUpdates":
                return {
                    "ok": True,
                    "result": [{
                        "update_id": 205,
                        "message": {
                            "message_id": 21,
                            "date": now_ts - 5,
                            "from": {"id": 10001, "is_bot": False, "username": "boss"},
                            "chat": {"id": -1001234567890, "type": "supergroup"},
                            "text": "/status",
                        },
                    }],
                }
            if method == "sendMessage":
                sent_texts.append(payload["text"])
            return {"ok": True, "result": {"message_id": 1}}

        with mock.patch.object(bridge, "_tg_api", side_effect=fake_tg_api), \
             mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}), \
             mock.patch.object(llm, "chat", side_effect=RuntimeError("upstream 503")):
            count = bridge.poll_once(
                bstate,
                bot_id=777001,
                bot_username="cruciblespeakerbot",
                now=now_ts,
            )

        self.assertEqual(count, 1)
        self.assertEqual(len(sent_texts), 1)
        self.assertIn("cycle=15200", sent_texts[0])
        self.assertIn("validated=0", sent_texts[0])
        self.assertEqual(self.state_file.read_bytes(), self.initial_state_bytes)

    def test_token_never_leaked_in_errors_or_logs(self):
        secret_url = f"https://api.telegram.org/bot{FAKE_TOKEN}/getUpdates"
        err = urllib.error.URLError(f"failed connecting to {secret_url}")

        log_buf = io.StringIO()
        handler = logging.StreamHandler(log_buf)
        bridge.log.addHandler(handler)
        try:
            with mock.patch("urllib.request.urlopen", side_effect=err):
                with self.assertRaises(RuntimeError) as ctx:
                    bridge._tg_api("getUpdates", {"timeout": 1})
        finally:
            bridge.log.removeHandler(handler)

        exc_msg = str(ctx.exception)
        log_msg = log_buf.getvalue()
        self.assertNotIn(FAKE_TOKEN, exc_msg)
        self.assertNotIn(FAKE_TOKEN, log_msg)
        self.assertIn("bot<REDACTED>", exc_msg)
        self.assertIn("bot<REDACTED>", log_msg)

    def test_direct_cli_import_without_pythonpath(self):
        clean_env = dict(os.environ)
        clean_env["PYTHONPATH"] = ""
        proc = subprocess.run(
            [sys.executable, "-c", "import tg_ceo_bridge; print('OK')"],
            cwd=str(_AGENT_DIR),
            env=clean_env,
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"直接导入 tg_ceo_bridge 失败: stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertIn("OK", proc.stdout)

    def test_recent_6h_context_and_natural_prompt(self):
        now_ts = time.time()
        # 1) 创建 2 个 6 小时内的 c*-ctrl 目录与 1 个 >6 小时的旧目录
        c1 = self.d_bt / "c15201-ctrl"
        c2 = self.d_bt / "c15202-ctrl"
        c_old = self.d_bt / "c15100-ctrl"
        for d in (c1, c2, c_old):
            d.mkdir(parents=True, exist_ok=True)

        (c1 / "controlled.json").write_text(
            json.dumps([
                {"verdict": "pass", "why": ""},
                {"verdict": "overfit", "why": "邻点不稳定"},
            ]),
            encoding="utf-8",
        )
        (c2 / "controlled.json").write_text(
            json.dumps([
                {"verdict": "insufficient", "why": "样本不足"},
            ]),
            encoding="utf-8",
        )
        (c_old / "controlled.json").write_text(
            json.dumps([{"verdict": "pass"}, {"verdict": "pass"}]),
            encoding="utf-8",
        )
        os.utime(c1, (now_ts - 600, now_ts - 600))
        os.utime(c2, (now_ts - 3600, now_ts - 3600))
        os.utime(c_old, (now_ts - 8 * 3600, now_ts - 8 * 3600))

        # 2) 创建 audit.json：含 6 小时内事件与 >6 小时旧事件
        t_recent_1 = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now_ts - 1200))
        t_recent_2 = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now_ts - 2400))
        t_stale = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now_ts - 9 * 3600))
        (self.d_evo / "audit.json").write_text(
            json.dumps([
                {"action": "reject", "why": "旧数据超窗口", "at": t_stale},
                {"action": "reject", "why": "年化频次不足", "at": t_recent_1},
                {"action": "reject", "why": "年化频次不足", "at": t_recent_2},
                {"action": "ladder_advance", "at": t_recent_1},
            ], ensure_ascii=False),
            encoding="utf-8",
        )

        with mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}):
            ctx = bridge.collect_live_context(paths={"now_ts": now_ts})

        r6 = ctx["recent_6h"]
        self.assertEqual(r6["hours"], 6)
        self.assertEqual(r6["cycles_tested"], 2)
        self.assertEqual(r6["candidates"], 3)
        self.assertEqual(r6["by_verdict"]["pass"], 1)
        self.assertEqual(r6["by_verdict"]["overfit"], 1)
        self.assertEqual(r6["by_verdict"]["insufficient"], 1)
        self.assertEqual(r6["audit_actions"], {"reject": 2, "ladder_advance": 1})
        self.assertEqual(r6["top_reject_reasons"], [{"reason": "年化频次不足", "count": 2}])

        prompt = bridge._build_ceo_prompt("最近的情况如何，6小时的", ctx, "", [])
        self.assertIn("recent_6h", prompt)
        self.assertIn("年化频次不足", prompt)
        # 验证自然口语分段指令、禁吐裸字段名，且不含生硬字数上限
        self.assertIn("初筛过了一半多", prompt)
        self.assertIn("赚得太薄", prompt)
        self.assertIn("绝不出现裸 JSON 字段名", prompt)
        self.assertNotIn("字数限制", prompt)
        self.assertNotIn("字以内", prompt)

        # 验证 handle_message 走 worker 档 + temperature=0.6（避免 supervisor 审计腔后缀与高延迟）
        with mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}), \
             mock.patch.object(llm, "chat", return_value='{"reply": "这6小时跑了两轮，还在磨。", "actions": []}') as m_chat:
            res = bridge.handle_message("最近的情况如何，6小时的")
        self.assertEqual(res["reply"], "这6小时跑了两轮，还在磨。")
        _, kwargs = m_chat.call_args
        self.assertEqual(kwargs.get("tier"), "worker")
        self.assertAlmostEqual(float(kwargs.get("temperature")), 0.6, places=3)
        self.assertEqual(kwargs.get("max_tokens"), 1400)

    def test_parse_ceo_json_literal_newlines_prose_and_fallback(self):
        # 1) 字符串内含未转义真实换行符与制表符（复现生产 14:40:37 Invalid control character 故障）
        raw_ctrl = (
            '```json\n'
            '{"reply": "第一段：初筛过了一半多。\n\n第二段：\t指标还在磨。", '
            '"actions": [{"type": "dispatch_user_task", "task": "重点测试 15m 动量突破", "directive": ""}]}\n'
            '```'
        )
        # 确认 llm.extract_json 确实会因控制字符拒绝该文本
        with self.assertRaises(ValueError):
            llm.extract_json(raw_ctrl)

        parsed_ctrl = bridge._parse_ceo_json(raw_ctrl)
        self.assertEqual(parsed_ctrl["reply"], "第一段：初筛过了一半多。\n\n第二段：\t指标还在磨。")
        self.assertEqual(len(parsed_ctrl["actions"]), 1)

        with mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}), \
             mock.patch.object(llm, "chat", return_value=raw_ctrl):
            out_ctrl = bridge.handle_message("情况如何，顺便测试15m动量突破")
        self.assertFalse(out_ctrl["fallback"])
        self.assertIn("第一段：初筛过了一半多。\n\n第二段：\t指标还在磨。", out_ctrl["reply"])
        self.assertEqual(len(out_ctrl["actions"]), 1)
        tasks = json.loads((self.d_strat / "user_tasks.json").read_text(encoding="utf-8"))
        self.assertEqual(tasks[0]["task"], "重点测试 15m 动量突破")

        # 2) 模型跳过 JSON 包装直接输出自然口语文本 -> 无降级正常返回且 actions=[]
        plain_prose = "这6小时跑了两轮，初筛过了一半多，但终审一个没过。\n\n还在磨，暂不用动参数。"
        parsed_prose = bridge._parse_ceo_json(plain_prose)
        self.assertEqual(parsed_prose, {"reply": plain_prose, "actions": []})

        with mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}), \
             mock.patch.object(llm, "chat", return_value=plain_prose):
            out_prose = bridge.handle_message("现在怎么样")
        self.assertFalse(out_prose["fallback"])
        self.assertEqual(out_prose["reply"], plain_prose)
        self.assertEqual(out_prose["actions"], [])

        # 3) 损坏的 JSON 对象（非自然文本）仍应抛错并触发 handle_message 降级兜底
        with self.assertRaises(ValueError):
            bridge._parse_ceo_json('{"reply": "未闭合且含未完成动作", "actions": [{"type": "board_approve"')

        # 4) llm.chat 真实异常（如 upstream 503）仍触发 _fallback_reply 且 fallback=True
        with mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}), \
             mock.patch.object(llm, "chat", side_effect=RuntimeError("upstream 503")):
            out_err = bridge.handle_message("汇报状态")
        self.assertTrue(out_err["fallback"])
        self.assertIn("cycle=15200", out_err["reply"])
        self.assertIn("upstream 503", out_err["reply"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
