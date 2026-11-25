# -*- coding: utf-8 -*-
"""D-144: 增量替代数据采集器 + CEO 工程简报上下文注入 + systemd 单元离线单测。"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

_TESTS_DIR = Path(__file__).resolve().parent
_TRADING_DIR = _TESTS_DIR.parent
_AGENT_DIR = _TRADING_DIR / "agent"
_NODES_DIR = _AGENT_DIR / "nodes"
_SCRIPTS_DIR = _TRADING_DIR / "scripts"
for _p in (str(_AGENT_DIR), str(_NODES_DIR), str(_SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ.setdefault("DSH_TEST_MODE", "1")

import ceo_review  # noqa: E402
import collect_alt_data  # noqa: E402
import config  # noqa: E402
import data  # noqa: E402
import llm  # noqa: E402
import state  # noqa: E402
import stats  # noqa: E402
import tg_ceo_bridge as bridge  # noqa: E402


def _sample_briefs():
    return [
        {
            "id": "D-141",
            "at": "2026-11-24 10:00:00",
            "title": "Telegram CEO 对话桥上线",
            "summary": "支持老板在群里直接与 CEO 对话并审批提案。",
            "capabilities": ["tg_ceo_bridge"],
            "ceo_action_notes": ["普通问答勿下发 action"],
            "next_roadmap": "补充工程升级记忆",
        },
        {
            "id": "D-142",
            "at": "2026-11-25 08:00:00",
            "title": "6h 窗口实时战况观测",
            "summary": "新增 recent_6h 回测与审计聚合。",
            "capabilities": ["recent_6h"],
            "ceo_action_notes": ["区分初筛与终审"],
            "next_roadmap": "接入替代数据流水线",
        },
        {
            "id": "D-143",
            "at": "2026-11-25 14:00:00",
            "title": "Token 瘦身与审批路由加固",
            "summary": "区隔董事会申请与禁区提案两类路由。",
            "capabilities": ["zone_proposal_routing"],
            "ceo_action_notes": ["禁区文件必须人工批准"],
            "next_roadmap": "D-144 替代数据与工程简报",
        },
        {
            "id": "D-144",
            "at": "2026-11-25 20:00:00",
            "title": "替代数据增量采集与 CEO 工程简报记忆",
            "summary": "每6小时增量采集 funding/flow/basis 并持久化工程升级简报。",
            "capabilities": ["collect_alt_data", "engineering_briefs"],
            "ceo_action_notes": ["知晓最新已落地能力，勿重复下修单"],
            "next_roadmap": "上线后核查 alt_data_status.json 覆盖率",
        },
    ]


class TestCollectAltData(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d144_alt_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.d_data = self.root / "data"
        perp_1h = self.d_data / "crypto_perp" / "1h"
        perp_1h.mkdir(parents=True, exist_ok=True)
        for sym in ("ETHUSDT", "BTCUSDT", "XAUUSDT"):
            (perp_1h / f"{sym}.csv").write_text("ts,open,high,low,close,volume\n", encoding="utf-8")

        self._saved_data = config.D_DATA
        self._saved_data_mod = data.D_DATA
        config.D_DATA = self.d_data
        data.D_DATA = self.d_data
        self.addCleanup(self._restore)

    def _restore(self):
        config.D_DATA = self._saved_data
        data.D_DATA = self._saved_data_mod

    def test_collect_all_isolates_errors_and_writes_status_atomically(self):
        def fake_funding(sym, max_pages=5):
            if sym == "XAUUSDT":
                raise RuntimeError("TradFi symbol has no funding")
            return [{"ts": "2026-11-25 00:00:00", "funding_rate": 0.0001}] * 3

        def fake_flow(sym, kind, tf="1h", max_pages=2):
            if sym == "XAUUSDT" and kind in ("oi", "taker_ls"):
                raise ValueError(f"{sym} unsupported for {kind}")
            return [{"ts": "2026-11-25 00:00:00"}] * 2

        def fake_basis(sym, tf="4h", max_pages=2):
            if sym == "XAUUSDT":
                raise ValueError("no OKX swap instrument")
            return ([{"ts": "2026-11-25 00:00:00", "basis_pct": 0.02}] * 4, "ok")

        with mock.patch.object(data, "get_funding", side_effect=fake_funding), \
             mock.patch.object(data, "get_flow_series", side_effect=fake_flow), \
             mock.patch.object(data, "get_cross_basis", side_effect=fake_basis), \
             self.assertLogs(collect_alt_data.log, level="WARNING") as cm:
            status = collect_alt_data.collect_all(tf="1h", skip_basis=False)

        self.assertEqual(status["symbols_total"], 3)
        self.assertEqual(status["counts"]["funding"], {"ok": 2, "rows": 6})
        self.assertEqual(status["counts"]["oi"], {"ok": 2, "rows": 4})
        self.assertEqual(status["counts"]["taker_ls"], {"ok": 2, "rows": 4})
        self.assertEqual(status["counts"]["top_pos_ls"], {"ok": 3, "rows": 6})
        self.assertEqual(status["counts"]["top_acct_ls"], {"ok": 3, "rows": 6})
        self.assertEqual(status["counts"]["basis"], {"ok": 2, "rows": 8})
        self.assertEqual(len(status["errors"]), 4)
        self.assertTrue(any("XAUUSDT/basis" in e for e in status["errors"]))
        self.assertTrue(any("XAUUSDT" in m for m in cm.output))

        status_file = self.d_data / "alt_data_status.json"
        self.assertTrue(status_file.exists())
        on_disk = json.loads(status_file.read_text(encoding="utf-8"))
        self.assertEqual(on_disk["symbols_total"], 3)
        self.assertEqual(on_disk["counts"]["basis"], {"ok": 2, "rows": 8})

    def test_cli_flags_symbols_and_skip_basis_and_error_cap(self):
        # 构造 >30 条错误以验证 errors 上限截断在 30
        syms = [f"SYM{i:02d}USDT" for i in range(12)]
        with mock.patch.object(data, "get_funding", side_effect=RuntimeError("f_err")), \
             mock.patch.object(data, "get_flow_series", side_effect=RuntimeError("flow_err")), \
             mock.patch.object(data, "get_cross_basis") as m_basis:
            rc = collect_alt_data.main(["--symbols", ",".join(syms), "--tf", "4h", "--skip-basis"])

        self.assertEqual(rc, 0)
        m_basis.assert_not_called()
        on_disk = json.loads((self.d_data / "alt_data_status.json").read_text(encoding="utf-8"))
        self.assertEqual(on_disk["symbols_total"], 12)
        self.assertEqual(on_disk["tf"], "4h")
        self.assertTrue(on_disk["skip_basis"])
        self.assertEqual(len(on_disk["errors"]), 30)


class TestTgCeoBridgeEngineeringBriefs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d144_tg_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.d_state = self.root / "state"
        self.d_evo = self.root / "evolution"
        self.d_strat = self.root / "strategies"
        self.d_bt = self.root / "backtests"
        for d in (self.d_state, self.d_evo, self.d_strat, self.d_bt):
            d.mkdir(parents=True, exist_ok=True)
        (self.d_state / "state.json").write_text(
            json.dumps({"cycle": 15210, "generation": 43, "validated_count": 0, "population": []}),
            encoding="utf-8",
        )
        self._patches = [
            mock.patch.object(config, "D_STATE", self.d_state),
            mock.patch.object(config, "D_EVOLUTION", self.d_evo),
            mock.patch.object(config, "D_STRATEGIES", self.d_strat),
            mock.patch.object(config, "D_BACKTESTS", self.d_bt),
            mock.patch.object(state, "D_STATE", self.d_state),
            mock.patch.object(state, "STATE_FILE", self.d_state / "state.json"),
        ]
        for p in self._patches:
            p.start()
        self.addCleanup(self._stop_patches)

    def _stop_patches(self):
        for p in reversed(self._patches):
            p.stop()

    def test_collect_live_context_and_prompt_include_latest_3_briefs(self):
        briefs_file = self.d_evo / "engineering_briefs.json"
        briefs_file.write_text(json.dumps({"briefs": _sample_briefs()}, ensure_ascii=False), encoding="utf-8")

        with mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}):
            ctx = bridge.collect_live_context()

        eb = ctx["engineering_briefs"]
        self.assertEqual([b["id"] for b in eb], ["D-142", "D-143", "D-144"])
        self.assertEqual(eb[-1]["title"], "替代数据增量采集与 CEO 工程简报记忆")
        self.assertEqual(eb[-1]["ceo_action_notes"], ["知晓最新已落地能力，勿重复下修单"])

        captured = []

        def fake_chat(msgs, **kw):
            captured.append(msgs[0]["content"])
            return '{"reply": "最近刚上线了替代数据增量采集和工程简报。", "actions": []}'

        with mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}), \
             mock.patch.object(llm, "chat", side_effect=fake_chat):
            res = bridge.handle_message("最近系统有什么新工程进展？")

        self.assertFalse(res["fallback"])
        self.assertEqual(len(captured), 1)
        self.assertIn("D-144", captured[0])
        self.assertIn("替代数据增量采集与 CEO 工程简报记忆", captured[0])
        self.assertIn("知晓最新已落地能力，勿重复下修单", captured[0])

    def test_missing_and_malformed_briefs_degrade_safely(self):
        # 1) 文件缺失 -> 返回空列表，不报错
        with mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}):
            ctx_missing = bridge.collect_live_context()
        self.assertEqual(ctx_missing["engineering_briefs"], [])
        self.assertEqual(ctx_missing["errors"], {})

        # 2) JSON 损坏 -> 记 warning 并安全降级为 []
        (self.d_evo / "engineering_briefs.json").write_text("{corrupt json", encoding="utf-8")
        with mock.patch.object(stats, "collect", return_value={"window_24h": {}, "final_gate": {}, "cost_period": {}}), \
             self.assertLogs(ceo_review.log, level="WARNING") as cm:
            ctx_bad = bridge.collect_live_context()
        self.assertEqual(ctx_bad["engineering_briefs"], [])
        self.assertTrue(any("JSON" in m for m in cm.output))


class TestCeoReviewEngineeringBriefs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d144_ceo_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.d_evo = self.root / "evolution"
        self.d_evo.mkdir(parents=True, exist_ok=True)
        self.d_state = self.root / "state"
        self.d_state.mkdir(parents=True, exist_ok=True)

        self._saved_cfg_evo = config.D_EVOLUTION
        self._saved_cfg_state = config.D_STATE
        config.D_EVOLUTION = self.d_evo
        config.D_STATE = self.d_state
        self.addCleanup(self._restore)

    def _restore(self):
        config.D_EVOLUTION = self._saved_cfg_evo
        config.D_STATE = self._saved_cfg_state

    def test_digest_and_prompt_injection_with_config_and_module_patch(self):
        briefs_path = self.d_evo / "engineering_briefs.json"
        briefs_path.write_text(json.dumps(_sample_briefs(), ensure_ascii=False), encoding="utf-8")

        # 1) 仅 patch config.D_EVOLUTION 时即可读取最新 3 条
        digest = ceo_review._engineering_briefs_digest(top=3)
        self.assertNotIn("D-141", digest)
        self.assertIn("D-142", digest)
        self.assertIn("D-143", digest)
        self.assertIn("D-144", digest)
        self.assertIn("知晓最新已落地能力", digest)

        # 2) patch ceo_review.D_EVOLUTION 也生效
        alt_dir = self.root / "alt_evo"
        alt_dir.mkdir(parents=True, exist_ok=True)
        (alt_dir / "engineering_briefs.json").write_text(
            json.dumps([{"id": "D-999", "at": "2026-11-26", "title": "模块变量覆盖测试", "summary": "ok"}], ensure_ascii=False),
            encoding="utf-8",
        )
        with mock.patch.object(ceo_review, "D_EVOLUTION", alt_dir):
            alt_digest = ceo_review._engineering_briefs_digest(top=3)
        self.assertIn("D-999", alt_digest)
        self.assertIn("模块变量覆盖测试", alt_digest)

        # 3) run_ceo_system_review prompt 注入验证
        captured_prompts = []

        def fake_chat_json(msgs, **kw):
            captured_prompts.append(msgs[0]["content"])
            return {
                "assessment": "ok",
                "bugs": [],
                "procurement": {"need": False, "want": 0, "families": [], "reason": "ok"},
                "no_fix_reason": "无缺陷",
            }

        with mock.patch.object(ceo_review, "HOTFIX_FILE", str(self.d_evo / "audit_hotfixes.json")), \
             mock.patch.object(ceo_review, "REVIEW_FILE", str(self.d_evo / "ceo_review_latest.json")), \
             mock.patch.object(ceo_review, "ORDERS_FILE", str(self.d_evo / "ceo_orders.json")), \
             mock.patch.object(ceo_review, "_collect_materials", return_value={"cycle_now": 100}), \
             mock.patch.object(ceo_review.llm, "chat_json", side_effect=fake_chat_json), \
             mock.patch("learn.apply_ceo_procurement", lambda *a, **k: None):
            ceo_review.run_ceo_system_review({"cycle": 100}, force=True, dry_run=True)

        self.assertEqual(len(captured_prompts), 1)
        self.assertIn("D-144", captured_prompts[0])
        self.assertIn("替代数据增量采集与 CEO 工程简报记忆", captured_prompts[0])
        self.assertIn("上线后核查 alt_data_status.json 覆盖率", captured_prompts[0])

    def test_missing_and_malformed_briefs_in_ceo_review(self):
        self.assertEqual(ceo_review._engineering_briefs_digest(top=3), "")
        (self.d_evo / "engineering_briefs.json").write_text("not valid json!", encoding="utf-8")
        with self.assertLogs(ceo_review.log, level="WARNING"):
            self.assertEqual(ceo_review._engineering_briefs_digest(top=3), "")


class TestAltDataSystemdUnits(unittest.TestCase):
    def test_service_and_timer_units_format_and_lf(self):
        svc_path = _TRADING_DIR / "deploy" / "trading-alt-data.service"
        tmr_path = _TRADING_DIR / "deploy" / "trading-alt-data.timer"
        self.assertTrue(svc_path.exists(), f"missing {svc_path}")
        self.assertTrue(tmr_path.exists(), f"missing {tmr_path}")

        svc_bytes = svc_path.read_bytes()
        tmr_bytes = tmr_path.read_bytes()
        self.assertNotIn(b"\r", svc_bytes)
        self.assertNotIn(b"\r", tmr_bytes)
        self.assertTrue(svc_bytes.endswith(b"\n"))
        self.assertTrue(tmr_bytes.endswith(b"\n"))

        svc_txt = svc_bytes.decode("utf-8")
        self.assertIn("After=network-online.target", svc_txt)
        self.assertIn("Type=oneshot", svc_txt)
        self.assertIn("User=ubuntu", svc_txt)
        self.assertIn("WorkingDirectory=/home/ubuntu/trading", svc_txt)
        self.assertIn("Environment=PYTHONUNBUFFERED=1", svc_txt)
        self.assertIn("ExecStart=/usr/bin/python3 /home/ubuntu/trading/scripts/collect_alt_data.py", svc_txt)
        self.assertIn("TimeoutStartSec=600", svc_txt)

        tmr_txt = tmr_bytes.decode("utf-8")
        self.assertIn("OnBootSec=5min", tmr_txt)
        self.assertIn("OnUnitActiveSec=6h", tmr_txt)
        self.assertIn("Persistent=true", tmr_txt)
        self.assertIn("WantedBy=timers.target", tmr_txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
