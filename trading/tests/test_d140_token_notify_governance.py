"""D-140 核心治理与 Token 瘦身回归单测（纯离线，零外发、零运行区写入）。

覆盖：
1. nodes/analyze.py：200 行多标的嵌套 params 压缩（len(prompt) <= 12_000）、多标的池提示词、Epoch 前缀稳定性；
2. nodes/strategy.py：D-063 墓碑化仅记 log.info，不再调用 notify.board() 消耗每日预算；
3. relax_ladder.py：level=5/6 保留 LADDER_5 dsr_p99_snapshot，mark_exhausted 首次转终态发一次 high=True 通知且失败安全降级；
4. nodes/learn.py：procurement_proposal 在 queue_pending > 0 时仅触发 capacity_alert，不设 need_hint=True；
5. ceo_review.py：新 zone_proposals 发 notify.board(tag='zone_proposal') 且异常降级；triage_ceo_orders 驳回自杀式全模板隔离与 >6h 过期隔离单；
6. main.py：planned_recycle.flag 仅抑制新鲜（<=600s）主动回收重启通知，过期/损坏/缺失均正常发通知且清理标记。
"""
import datetime
import json
import logging
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TESTS_DIR = Path(__file__).resolve().parent
TRADING_DIR = TESTS_DIR.parent
AGENT_DIR = TRADING_DIR / "agent"
NODES_DIR = AGENT_DIR / "nodes"
for _p in (str(AGENT_DIR), str(NODES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ceo_review                   # noqa: E402
import config                       # noqa: E402
import guard                        # noqa: E402
import main as agent_main           # noqa: E402
import notify                       # noqa: E402
import relax_ladder as R            # noqa: E402
import state as st                  # noqa: E402
import nodes.analyze as analyze     # noqa: E402
import nodes.learn as learn         # noqa: E402
import nodes.strategy as strategy   # noqa: E402


class TestD140AnalyzeCompression(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d140_analyze_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for sub in ("state", "evo", "bt"):
            (self.root / sub).mkdir()
        self._saved = {
            "cfg_state": config.D_STATE,
            "cfg_evo": config.D_EVOLUTION,
            "cfg_bt": config.D_BACKTESTS,
            "an_evo": analyze.D_EVOLUTION,
            "an_state": analyze.D_STATE,
            "an_actions": analyze.ACTIONS_FILE,
        }
        config.D_STATE = self.root / "state"
        config.D_EVOLUTION = self.root / "evo"
        config.D_BACKTESTS = self.root / "bt"
        analyze.D_EVOLUTION = self.root / "evo"
        analyze.D_STATE = self.root / "state"
        analyze.ACTIONS_FILE = self.root / "evo" / "analysis_actions.json"
        analyze._ANALYZE_EPOCH_CACHE.clear()
        self.addCleanup(self._restore)

    def _restore(self):
        config.D_STATE = self._saved["cfg_state"]
        config.D_EVOLUTION = self._saved["cfg_evo"]
        config.D_BACKTESTS = self._saved["cfg_bt"]
        analyze.D_EVOLUTION = self._saved["an_evo"]
        analyze.D_STATE = self._saved["an_state"]
        analyze.ACTIONS_FILE = self._saved["an_actions"]
        analyze._ANALYZE_EPOCH_CACHE.clear()

    def _make_200_rows(self):
        symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XAUUSDT", "TSLAUSDT", "NVDAUSDT", "EURUSDT", "CLUSDT"]
        tfs = ["5m", "15m", "1h", "4h"]
        templates = ["factor_combo", "factor_consensus", "factor_rank"]
        gates = ["vol_expand", "vol_squeeze", "trend_up", "trend_down"]
        rows = []
        for i in range(200):
            sym = symbols[i % len(symbols)]
            tf = tfs[(i // len(symbols)) % len(tfs)]
            tpl = templates[i % len(templates)]
            oos_s = round(-0.8 + (i / 199.0) * 3.0, 3)
            pf = round(0.7 + (i / 199.0) * 1.9, 3)
            rows.append({
                "template": tpl,
                "symbol": sym,
                "tf": tf,
                "win_rate": round(0.38 + (i % 25) * 0.01, 3),
                "profit_factor": pf,
                "max_drawdown": round(0.06 + (i % 15) * 0.01, 3),
                "oos_sharpe": oos_s,
                "bh_sharpe": 0.45,
                "excess_sharpe": round(oos_s - 0.45, 3),
                "worst_trade": -0.021,
                "params": {
                    "factors": [
                        {"name": f"alpha101_{100 + (i % 20)}_v1", "weight": 0.42, "direction": 1, "lookback": 24, "extra": "nested_cfg"},
                        {"name": f"cvd_absorption_rev_{i % 7}_v2", "weight": 0.35, "direction": -1, "lookback": 48, "extra": "nested_cfg"},
                        {"name": f"oi_funding_skew_{i % 5}_v1", "weight": 0.23, "direction": 1, "lookback": 12, "extra": "nested_cfg"},
                    ],
                    "state_gate": gates[i % len(gates)],
                    "consensus_q": 0.55 if tpl == "factor_consensus" else None,
                    "sl": 0.018,
                    "tp": 0.072,
                    "trail": 0.035,
                    "meta": {"nested": [1, 2, 3, 4], "note": "verbose_search_metadata_" + str(i)},
                },
                "state_edge": {
                    "trend_up": {"trades": 30, "win_rate": 0.55, "profit_factor": 1.7, "avg_trade": 0.004},
                    "vol_expand": {"trades": 20, "win_rate": 0.50, "profit_factor": 1.4, "avg_trade": 0.002},
                },
                "trades_detail": [
                    {"pnl": 0.015, "mfe": 0.022, "mae": -0.005, "entry_cvd": 0.31},
                    {"pnl": -0.009, "mfe": 0.004, "mae": -0.011, "entry_cvd": -0.12},
                ],
            })
        return rows

    def test_analyze_200_row_prompt_compression_and_epoch_prefix(self):
        evals = [
            {"factor": f"factor_{i:02d}_v1", "ic": 0.04 + i * 0.002, "rank_ic": 0.05,
             "turnover": 0.22, "state_ic": {"trend_up": 0.06, "vol_expand": 0.03}}
            for i in range(10)
        ]
        (self.root / "evo" / "factor_eval.json").write_text(json.dumps(evals), encoding="utf-8")
        rows = self._make_200_rows()
        for cyc in (100, 101):
            bt_dir = self.root / "bt" / f"c{cyc:03d}"
            bt_dir.mkdir()
            (bt_dir / "done.json").write_text(json.dumps({"results": rows}), encoding="utf-8")

        captured = []

        def fake_chat_json(messages, **kw):
            captured.append(messages[0]["content"])
            return {
                "regime_notes": ["ok"], "state_observations": ["ok"],
                "overfit_risks": ["ok"], "entry_optimization": ["ok"],
                "recommendations": ["ok"], "actions": [],
            }

        ctx = "近期总结: 多标的探索中。" * 30
        with mock.patch("llm.chat_json", side_effect=fake_chat_json):
            analyze.run({"cycle": 100}, ctx)
            analyze.run({"cycle": 101}, ctx + " c101")

        self.assertEqual(len(captured), 2)
        p0, p1 = captured
        self.assertLessEqual(len(p0), 12000, f"200行 prompt 仍过大: len={len(p0)}")
        self.assertNotIn("BTCUSDT 单标的", p0)
        self.assertNotIn("严格限定于 BTCUSDT 永续合约口径", p0)
        self.assertIn("TradFi", p0)
        self.assertIn("[模板汇总 factor_combo]", p0)
        self.assertIn("[标的周期汇总]", p0)
        self.assertIn("[Top1]", p0)
        self.assertIn("[Top15]", p0)
        self.assertIn("[Tail1]", p0)
        self.assertIn("[Tail5]", p0)
        self.assertNotIn("[Top16]", p0)
        self.assertNotIn("verbose_search_metadata_", p0)
        self.assertLess(p0.index("【输出纪律"), p0.index("【Epoch 10 因子评价快照】"))
        self.assertLess(p0.index("【Epoch 10 因子评价快照】"), p0.index("历史摘要:"))
        self.assertEqual(p0[:p0.index("历史摘要:")], p1[:p1.index("历史摘要:")])


class TestD140StrategyTombstoneNoBoard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d140_strat_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for sub in ("state", "evo", "strat", "know"):
            (self.root / sub).mkdir()
        self._saved = {
            "cfg_state": config.D_STATE,
            "cfg_evo": config.D_EVOLUTION,
            "cfg_strat": config.D_STRATEGIES,
            "strat_evo": strategy.D_EVOLUTION,
            "strat_strat": strategy.D_STRATEGIES,
            "strat_know": strategy.D_KNOWLEDGE_ENTRIES,
            "notify_state": notify.D_STATE,
        }
        config.D_STATE = self.root / "state"
        config.D_EVOLUTION = self.root / "evo"
        config.D_STRATEGIES = self.root / "strat"
        strategy.D_EVOLUTION = self.root / "evo"
        strategy.D_STRATEGIES = self.root / "strat"
        strategy.D_KNOWLEDGE_ENTRIES = self.root / "know"
        notify.D_STATE = self.root / "state"
        strategy._EPOCH_CACHE.clear()
        strategy._STRATEGY_EPOCH_CACHE.clear()
        strategy._BURNED_CACHE["cycle"] = None
        strategy._BURNED_CACHE["factors"] = {}
        self.addCleanup(self._restore)

    def _restore(self):
        config.D_STATE = self._saved["cfg_state"]
        config.D_EVOLUTION = self._saved["cfg_evo"]
        config.D_STRATEGIES = self._saved["cfg_strat"]
        strategy.D_EVOLUTION = self._saved["strat_evo"]
        strategy.D_STRATEGIES = self._saved["strat_strat"]
        strategy.D_KNOWLEDGE_ENTRIES = self._saved["strat_know"]
        notify.D_STATE = self._saved["notify_state"]
        strategy._EPOCH_CACHE.clear()
        strategy._STRATEGY_EPOCH_CACHE.clear()

    def test_tombstone_logs_info_only_and_never_calls_board(self):
        state = {
            "cycle": 120,
            "generation": 1,
            "structure_reject": {
                "single:sma_cross": {"count": 18, "last_cyc": 10, "last_why": "stale"},
                "factor_combo:old_x": {"count": 12, "last_cyc": 20, "last_why": "stale"},
            },
            "locked_tested_regions": {},
            "locked_region_nb_visits": {},
        }
        logs = []

        class _H(logging.Handler):
            def emit(self, record):
                logs.append((record.levelno, record.getMessage()))

        h = _H()
        strategy.log.addHandler(h)
        self.addCleanup(lambda: strategy.log.removeHandler(h))

        with mock.patch("config.WORKER_PIPELINE_ENABLED", False), \
             mock.patch.object(notify, "board", side_effect=AssertionError("不得调用 notify.board")) as m_board, \
             mock.patch("llm.chat", return_value="[]"), \
             mock.patch.object(strategy, "_synthesize_factor_combos", return_value=[]), \
             mock.patch.object(strategy, "_steer_consensus_15m", return_value=[]), \
             mock.patch.object(strategy, "_plugin_rotation_specs", return_value=[]), \
             mock.patch.object(strategy, "_mutate_speciated_population", return_value=[]), \
             mock.patch.object(strategy, "_fallback_specs", return_value=[]):
            strategy.run(state, "ctx")

        m_board.assert_not_called()
        self.assertTrue(state["structure_reject"]["single:sma_cross"].get("archived"))
        self.assertTrue(state["structure_reject"]["factor_combo:old_x"].get("archived"))
        self.assertTrue(any(lvl == logging.INFO and "D-063 墓碑化" in msg for lvl, msg in logs))


class TestD140RelaxLadderGovernance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d140_ladder_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state_file = self.root / "relax_state.json"
        self.ledger_dir = self.root / "ledger"
        self.ledger_dir.mkdir()
        self._old_env = {k: os.environ.get(k) for k in ("RELAX_STATE_PATH", "DSH_STATE_DIR", "DSR_LEDGER_DIR")}
        os.environ["RELAX_STATE_PATH"] = str(self.state_file)
        os.environ["DSH_STATE_DIR"] = str(self.root)
        os.environ["DSR_LEDGER_DIR"] = str(self.ledger_dir)
        self._saved_audit = R.AUDIT_FILE
        self._saved_cfg_state = config.D_STATE
        self._saved_notify_state = notify.D_STATE
        R.AUDIT_FILE = self.root / "audit.json"
        config.D_STATE = self.root
        notify.D_STATE = self.root
        R.clear_cache()
        self.addCleanup(self._restore)

    def _restore(self):
        R.AUDIT_FILE = self._saved_audit
        config.D_STATE = self._saved_cfg_state
        notify.D_STATE = self._saved_notify_state
        for k, v in self._old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        R.clear_cache()

    def _approve_ladder5(self):
        (self.root / "board_requests.json").write_text(
            json.dumps({"requests": [{"id": "BR-5", "item": "LADDER_5", "status": "approved"}]}),
            encoding="utf-8",
        )
        R.clear_cache()

    def _write_ledger(self, xs):
        n = len(xs)
        mean = sum(xs) / n
        m2 = sum((x - mean) ** 2 for x in xs)
        (self.ledger_dir / "trials_ledger_stats.json").write_text(
            json.dumps({"version": 1, "n": n, "mean": mean, "m2": m2,
                        "min": min(xs), "max": max(xs), "sample": list(xs),
                        "n_pruned": 0, "duplicate_count": 0}),
            encoding="utf-8",
        )

    def test_level_6_preserves_ladder5_p99_snapshot_and_notifies_once(self):
        self._approve_ladder5()
        self._write_ledger([float(i) for i in range(1000)])  # p99 = 989.01

        st_init = R.load_state()
        st_init.update({"level": 4, "stall_streak": 60, "last_relax_cycle": 1})
        R.save_state(st_init)

        with mock.patch.object(notify, "board", return_value=True) as m_board:
            st5, _ = R.tick(100, 0)
            self.assertEqual(st5["level"], 5)
            self.assertAlmostEqual(float(st5["dsr_p99_snapshot"]["p99"]), 989.01, places=6)
            m_board.assert_not_called()

            # 观察满 30 轮仍无产出 -> 转 level 6 终态，仅发一次 high=True 通知
            st6, note6 = R.tick(130, 0)
            self.assertEqual(st6["level"], 6)
            self.assertTrue(st6["terminal"])
            self.assertIn("terminal", note6)
            self.assertEqual(m_board.call_count, 1)
            _, kw = m_board.call_args
            self.assertEqual(kw.get("tag"), "ladder_terminal")
            self.assertTrue(kw.get("high"))

            # level=6 必须保留 LADDER_5 的 p99 快照判定（而非退回 p<=0.05 或缺失拒绝）
            info6 = R.effective("dsr_min_sharpe")
            self.assertTrue(info6["available"], info6)
            self.assertAlmostEqual(float(info6["value"]), 989.01, places=6)
            self.assertTrue(R.dsr_pass(990.0, {"dsr_pvalue": 1.0}))
            self.assertFalse(R.dsr_pass(988.0, {"dsr_pvalue": 1.0}))

            # 再次调用 mark_exhausted / tick 绝不重复刷屏
            st6_again = R.mark_exhausted(st6, "repeat", 131)
            self.assertTrue(st6_again["terminal"])
            self.assertEqual(m_board.call_count, 1)

    def test_mark_exhausted_without_snapshot_captures_p99_and_survives_notify_error(self):
        self._approve_ladder5()
        self._write_ledger([float(i) for i in range(1000)])
        st5 = R.load_state()
        st5.update({"level": 5, "stall_streak": 60, "last_relax_cycle": 1, "dsr_p99_snapshot": {}})
        R.save_state(st5)

        with mock.patch.object(notify, "board", side_effect=RuntimeError("tg down")):
            st6, _ = R.tick(130, 0)
        self.assertEqual(st6["level"], 6)
        self.assertTrue(st6["terminal"])
        self.assertAlmostEqual(float(R.effective("dsr_min_sharpe")["value"]), 989.01, places=6)


class TestD140LearnProcurementProposal(unittest.TestCase):
    def test_queue_pending_sets_capacity_alert_without_need_hint(self):
        prop = learn.procurement_proposal({"new_30d": 5, "usage_ratio": 0.2, "queue_pending": 9})
        self.assertFalse(prop["need_hint"])
        self.assertEqual(prop["suggest_want"], 0)
        self.assertEqual(prop["reasons"], [])
        self.assertTrue(prop["capacity_alert"])
        self.assertEqual(prop["queue_pending"], 9)
        self.assertTrue(prop["capacity_reasons"])

        prop_low_pool = learn.procurement_proposal({"new_30d": 0, "usage_ratio": 0.2, "queue_pending": 4})
        self.assertTrue(prop_low_pool["need_hint"])
        self.assertEqual(prop_low_pool["suggest_want"], 3)
        self.assertTrue(prop_low_pool["capacity_alert"])
        self.assertFalse(any("积压" in r for r in prop_low_pool["reasons"]))

        prop_healthy = learn.procurement_proposal({"new_30d": 5, "usage_ratio": 0.2, "queue_pending": 0})
        self.assertFalse(prop_healthy["need_hint"])
        self.assertFalse(prop_healthy["capacity_alert"])
        self.assertEqual(prop_healthy["suggest_want"], 0)


class TestD140CeoReviewGovernance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d140_ceo_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self._saved_cfg_state = config.D_STATE
        self._saved_notify_state = notify.D_STATE
        config.D_STATE = self.root
        notify.D_STATE = self.root
        self.addCleanup(self._restore)

    def _restore(self):
        config.D_STATE = self._saved_cfg_state
        notify.D_STATE = self._saved_notify_state

    def test_zone_proposal_triggers_board_notify_and_degrades_safely(self):
        hotfix_f = str(self.root / "audit_hotfixes.json")
        review_f = str(self.root / "ceo_review_latest.json")
        orders_f = str(self.root / "ceo_orders.json")
        prop_f = self.root / "zone_proposals.json"
        audit_f = self.root / "write_guard_audit.json"
        Path(orders_f).write_text("[]", encoding="utf-8")

        llm_out = {
            "assessment": "ok",
            "bugs": [{"id": "CR-2026-11-24-01", "severity": "P0",
                      "task": "修复 config.py 参数校验", "files_hint": "config.py"}],
            "procurement": {"need": False, "want": 0, "families": [], "reason": "ok"},
            "no_fix_reason": "",
        }
        with mock.patch.object(ceo_review, "HOTFIX_FILE", hotfix_f), \
             mock.patch.object(ceo_review, "REVIEW_FILE", review_f), \
             mock.patch.object(ceo_review, "ORDERS_FILE", orders_f), \
             mock.patch.object(guard, "PROPOSAL_FILE", prop_f), \
             mock.patch.object(guard, "AUDIT_FILE", audit_f), \
             mock.patch.object(ceo_review, "_collect_materials", return_value={}), \
             mock.patch.object(ceo_review.llm, "chat_json", return_value=llm_out), \
             mock.patch("learn.apply_ceo_procurement", lambda *a, **k: None), \
             mock.patch.object(notify, "board", return_value=True) as m_board:
            ceo_review.run_ceo_system_review({"cycle": 100}, force=True, dry_run=False)

        m_board.assert_called_once()
        msg, kw = m_board.call_args[0][0], m_board.call_args[1]
        self.assertEqual(kw.get("tag"), "zone_proposal")
        self.assertIn("CR-2026-11-24-01", msg)
        self.assertIn("config.py", msg)

        # notify.board 抛异常时仍正常完成评估落盘
        with mock.patch.object(ceo_review, "HOTFIX_FILE", hotfix_f), \
             mock.patch.object(ceo_review, "REVIEW_FILE", review_f), \
             mock.patch.object(ceo_review, "ORDERS_FILE", orders_f), \
             mock.patch.object(guard, "PROPOSAL_FILE", prop_f), \
             mock.patch.object(guard, "AUDIT_FILE", audit_f), \
             mock.patch.object(ceo_review, "_collect_materials", return_value={}), \
             mock.patch.object(ceo_review.llm, "chat_json", return_value=llm_out), \
             mock.patch("learn.apply_ceo_procurement", lambda *a, **k: None), \
             mock.patch.object(notify, "board", side_effect=RuntimeError("notify down")):
            summary = ceo_review.run_ceo_system_review({"cycle": 101}, force=True, dry_run=False)
        self.assertIn("转禁区提案 1 条", summary)
        self.assertTrue(Path(review_f).exists())

    def test_triage_rejects_suicidal_all_template_and_stale_quarantine_orders(self):
        now_ts = time.time()
        fresh_ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now_ts - 600))
        stale_ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now_ts - 7 * 3600))
        today_str = datetime.date.today().isoformat()

        orders_f = self.root / "ceo_orders.json"
        hotfix_f = self.root / "audit_hotfixes.json"
        review_f = self.root / "ceo_review_latest.json"
        hotfix_f.write_text("[]", encoding="utf-8")
        review_f.write_text(json.dumps({
            "reviewed_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now_ts - 7 * 3600)),
            "reviewed_date": today_str,
            "reviewed_at_ts": now_ts - 7 * 3600,
            "daily_count": 1,
        }), encoding="utf-8")

        orders_f.write_text(json.dumps([
            {"id": "q1", "task": "quarantine_template: factor_combo", "status": "pending", "created_at": fresh_ts},
            {"id": "q2", "task": "quarantine_template: factor_rank", "status": "pending", "created_at": fresh_ts},
            {"id": "q3", "task": "quarantine_template: factor_consensus", "status": "pending", "created_at": fresh_ts},
            {"id": "q_stale", "task": "quarantine_template: factor_combo", "status": "pending", "created_at": stale_ts},
            {"id": "keep1", "task": "保持周频底线监控", "status": "pending", "created_at": stale_ts},
        ], ensure_ascii=False), encoding="utf-8")

        with mock.patch.object(ceo_review, "ORDERS_FILE", str(orders_f)), \
             mock.patch.object(ceo_review, "HOTFIX_FILE", str(hotfix_f)), \
             mock.patch.object(ceo_review, "REVIEW_FILE", str(review_f)):
            should_run = ceo_review.should_run_emergency_review({"last_ceo_review_date": today_str})

        self.assertFalse(should_run, "自杀式/过期隔离单被驳回后不应误触发每日紧急复评")
        after = {o["id"]: o for o in json.loads(orders_f.read_text(encoding="utf-8"))}
        for qid in ("q1", "q2", "q3", "q_stale"):
            self.assertEqual(after[qid]["status"], "rejected")
            self.assertTrue(after[qid].get("reject_reason"))
        self.assertEqual(after["keep1"]["status"], "pending")

        # 单条 quarantine_template 覆盖全部模板也必须被驳回；单模板新鲜隔离单应保留
        orders_f.write_text(json.dumps([
            {"id": "q_all", "task": "quarantine_template all", "params": {"action": "quarantine_template", "target": "all"},
             "status": "pending", "created_at": fresh_ts},
            {"id": "q_single_fresh", "task": "quarantine_template: factor_rank",
             "status": "pending", "created_at": fresh_ts},
        ], ensure_ascii=False), encoding="utf-8")
        res = ceo_review.triage_ceo_orders(str(orders_f), now=now_ts)
        self.assertEqual(res["suicidal_rejected"], 1)
        after2 = {o["id"]: o for o in json.loads(orders_f.read_text(encoding="utf-8"))}
        self.assertEqual(after2["q_all"]["status"], "rejected")
        self.assertEqual(after2["q_single_fresh"]["status"], "pending")


class TestD140MainPlannedRecycleFlag(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="d140_main_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self._saved_main_state = agent_main.D_STATE
        self._saved_cfg_state = config.D_STATE
        self._saved_st_state = st.D_STATE
        self._saved_st_file = st.STATE_FILE
        agent_main.D_STATE = self.root
        config.D_STATE = self.root
        st.D_STATE = self.root
        st.STATE_FILE = self.root / "state.json"
        self.addCleanup(self._restore)

    def _restore(self):
        agent_main.D_STATE = self._saved_main_state
        config.D_STATE = self._saved_cfg_state
        st.D_STATE = self._saved_st_state
        st.STATE_FILE = self._saved_st_file

    def test_fresh_planned_recycle_suppresses_notify_and_unlinks_flag(self):
        agent_main._write_planned_recycle_flag()
        flag = self.root / "planned_recycle.flag"
        self.assertTrue(flag.exists())

        state = {"cycle": 42, "node": "learn"}
        with mock.patch.object(agent_main.notify, "send") as m_send, \
             mock.patch.object(agent_main.st, "save") as m_save:
            agent_main.startup_notify(state)

        m_send.assert_not_called()
        m_save.assert_not_called()
        self.assertFalse(flag.exists(), "消费后必须清理 planned_recycle.flag")

    def test_stale_corrupt_or_missing_flag_still_sends_startup_notify(self):
        flag = self.root / "planned_recycle.flag"

        # 1) 过期标记 (>600s) -> 清理并正常发通知
        agent_main._write_planned_recycle_flag(now_ts=time.time() - 900)
        with mock.patch.object(agent_main.notify, "send", return_value=True) as m_send, \
             mock.patch.object(agent_main.st, "save") as m_save:
            agent_main.startup_notify({"cycle": 43, "node": "strategy"})
        m_send.assert_called_once()
        m_save.assert_called_once()
        self.assertFalse(flag.exists())

        # 2) 损坏标记 -> 清理并正常发通知
        flag.write_text("{broken json", encoding="utf-8")
        with mock.patch.object(agent_main.notify, "send", return_value=True) as m_send2, \
             mock.patch.object(agent_main.st, "save") as m_save2:
            agent_main.startup_notify({"cycle": 44, "node": "backtest"})
        m_send2.assert_called_once()
        m_save2.assert_called_once()
        self.assertFalse(flag.exists())

        # 3) 无标记（崩溃/OOM/首次启动）-> 正常发通知
        with mock.patch.object(agent_main.notify, "send", return_value=True) as m_send3, \
             mock.patch.object(agent_main.st, "save") as m_save3:
            agent_main.startup_notify({"cycle": 45, "node": "evolve"})
        m_send3.assert_called_once()
        m_save3.assert_called_once()


if __name__ == "__main__":
    unittest.main()
