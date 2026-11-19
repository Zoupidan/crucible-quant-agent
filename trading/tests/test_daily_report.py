"""Unit tests for Daily 08:00 AM CEO Autonomous Report (每日早8点CEO自主日报机制).

D-064 重写。**旧版测试编码的正是那个 bug**：它用 `reason` 键伪造
`controlled.json`（真源 `nodes/control.py` 写的是 `why`），并断言
`rejections_24h` 的旧分类 —— 于是"日报读不存在的键"这件事被测试**固化成了
正确行为**，全量绿而线上失真。

新版按 D-064 契约（`stats.collect()` 四类口径物理分离）重写，并补入
**能抓住原事故**的用例：
  · 墓碑族群不得出现在"活跃停滞"里（原 bug：2000 轮前的旧账冒充今天战况）
  · 终审门真实拒因必须能到达观测面（原 bug：闭环断点，从未流向任何报告）
  · control 的 verdict 必须被标注为"非终审"（原 bug：张冠李戴）
  · 降级简报不得把历史累计当 24h 战况
  · prompt 必须带"禁止编造 + 口径分栏"硬约束（prompt 自身撒谎是失真根因）
"""
import datetime
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

p1 = Path(__file__).resolve().parent.parent / "trading" / "agent"
p2 = Path(__file__).resolve().parent.parent / "agent"
AGENT_DIR = p1 if p1.exists() else p2
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

import config
import daily_report
import llm
import notify
import state as st
import token_usage


class TestDailyReport(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.d_state = Path(self.tmp_dir.name) / "state"
        self.d_backtests = Path(self.tmp_dir.name) / "backtests"
        self.d_evolution = Path(self.tmp_dir.name) / "evolution"
        self.d_state.mkdir(parents=True, exist_ok=True)
        self.d_backtests.mkdir(parents=True, exist_ok=True)
        self.d_evolution.mkdir(parents=True, exist_ok=True)

        os.environ["TRADING_ALLOW_REGRESS"] = "1"
        self.patcher_st = mock.patch.object(config, "D_STATE", self.d_state)
        self.patcher_sf = mock.patch.object(st, "STATE_FILE", self.d_state / "state.json")
        self.patcher_bt = mock.patch.object(config, "D_BACKTESTS", self.d_backtests)
        self.patcher_ev = mock.patch.object(config, "D_EVOLUTION", self.d_evolution)
        # token_usage.FILE 是模块级常量（导入期绑定 config.D_STATE），
        # 不打桩则 summary() 会把基线写到**真实** state/ 目录 → 触发零写总闸。
        self.patcher_tu = mock.patch.object(
            token_usage, "FILE", self.d_state / "token_usage.json")
        for p in (self.patcher_st, self.patcher_sf, self.patcher_bt,
                  self.patcher_ev, self.patcher_tu):
            p.start()
        self._patchers = (self.patcher_st, self.patcher_sf, self.patcher_bt,
                          self.patcher_ev, self.patcher_tu)

    def tearDown(self):
        for p in reversed(self._patchers):
            p.stop()
        self.tmp_dir.cleanup()

    # ------------------------------------------------------------------
    def _seed_backtests(self):
        """伪造 24h 内的 control 对照产物（**用真源键 `why`**，不是 `reason`）。"""
        bt_sub = self.d_backtests / "c100-ctrl"
        bt_sub.mkdir(parents=True, exist_ok=True)
        ctrl = [
            {"verdict": "pass", "why": "邻点6/6保持",
             "template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m"},
            {"verdict": "overfit", "why": "邻点1/6保持，判刀锋",
             "template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m"},
            {"verdict": "overfit", "why": "对照异常:TimeoutError",
             "template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h"},
        ]
        (bt_sub / "controlled.json").write_text(
            json.dumps(ctrl, ensure_ascii=False), encoding="utf-8")
        return ctrl

    # ------------------------------------------------------------------
    def test_01_stats_collection_four_calibers(self):
        """口径四分栏 + 真源 `why` 键（而非从不存在的 `reason`）。"""
        self._seed_backtests()
        mock_state = {
            "cycle": 100,
            "generation": 25,
            "population": [{"id": 1}],
            "validated_count": 3,
            "structure_reject": {
                "hot:family": {"count": 6, "last_cyc": 96, "last_why": "锁定集近邻已测过"},
                "tomb:old": {"count": 108, "last_cyc": 3, "archived": True,
                             "archived_at_cyc": 90, "last_why": "老账"},
            },
        }
        snap = daily_report.get_past_24h_stats(mock_state)

        self.assertEqual(snap["cycle"], 100)
        # ① 滚动 24h 实测
        w24 = snap["window_24h"]
        self.assertEqual(w24["candidates"], 3)
        self.assertEqual(w24["cycles_tested"], 1)
        self.assertEqual(w24["by_verdict"], {"pass": 1, "overfit": 2})
        # 真源 `why` 被采到（归类而非原文照搬）
        self.assertTrue(w24["control_reasons"], "拒因未采集")
        self.assertTrue(any("刀锋" in k for k in w24["control_reasons"]),
                        "邻点稳健性拒因未归类: %s" % w24["control_reasons"])
        self.assertTrue(any("异常" in k for k in w24["control_reasons"]),
                        "对照异常拒因未归类: %s" % w24["control_reasons"])
        # 墓碑不得进活跃停滞；活跃的必须在
        fams = {a["family"] for a in w24["active_stagnation"]}
        self.assertIn("hot:family", fams)
        self.assertNotIn("tomb:old", fams, "墓碑族群不得出现在活跃停滞里")

        # ② 终审门真实拒因（此前从未流向任何报告）
        gate = snap["final_gate"]
        self.assertFalse(gate["empty"], "终审门真实拒因缺失（闭环断点）")
        self.assertTrue(any(r["family"] == "hot:family"
                            for r in gate["recent_rejections"]))
        self.assertNotIn("tomb:old", {r["family"] for r in gate["recent_rejections"]})

        # ③ 历史累计明确标注非 24h
        hist = snap["history_cum"]
        self.assertTrue(hist["tombstoned_families"])
        self.assertIn("不是过去24h的战况", hist["note"])

        # ④ 算力账带窗口边界
        self.assertIn("window", snap["cost_period"])
        self.assertIn("available", snap["cost_period"])

    def test_02_verdict_labelled_non_final_gate(self):
        """control 的 verdict 必须被标注"非终审"（防张冠李戴复发）。"""
        self._seed_backtests()
        snap = daily_report.get_past_24h_stats({"cycle": 100, "structure_reject": {}})
        sem = snap["window_24h"]["verdict_semantics"]
        self.assertIn("pass", sem)
        self.assertIn("非终审", sem["overfit"])
        self.assertIn("不是终审门", snap["window_24h"]["control_note"])

    def test_03_taboo_text_is_not_presented_as_rejection(self):
        """CEO 禁令文本必须与实测拒因**物理隔断**。

        原事故：taboo_patterns 与 rejections_24h 平级喂给 LLM，LLM 把
        "120单/负偏态微止盈/DSR" 这类禁令原文当成昨天的实测拒因编进日报。
        """
        self._seed_backtests()
        (self.d_evolution / "ceo_orders.json").write_text(
            json.dumps([{"id": "o1", "task": "转向OI因子"}]), encoding="utf-8")
        snap = daily_report.get_past_24h_stats({"cycle": 100, "structure_reject": {}})
        self.assertIn("council_taboos", snap)
        self.assertIn("不是过去24h的实测拒因", snap["council_taboos"]["note"])
        # 旧键不得复活（复活即意味着禁令又与实测拒因平级）
        self.assertNotIn("distilled_knowledge", snap)

    def test_04_prompt_carries_anti_fabrication_clause(self):
        """prompt 必须带口径分栏 + 禁止编造（prompt 自身撒谎是失真根因）。"""
        self._seed_backtests()
        snap = daily_report.get_past_24h_stats({"cycle": 100, "structure_reject": {}})
        captured = {}

        def _capture(msgs, **kw):
            captured["p"] = msgs[0]["content"]
            return "☀️ 【量化投研早报·CEO汇报】\n" + "老板早，" + "内容" * 60

        with mock.patch.object(llm, "chat", side_effect=_capture):
            daily_report.generate_ceo_report_text(snap)
        p = captured["p"]
        self.assertIn("禁止编造", p)
        self.assertIn("A_滚动24h实测", p)
        self.assertIn("B_终审门真实拒因", p)
        self.assertIn("C_历史累计_非24h", p)
        self.assertIn("历史累计", p)
        self.assertIn("非终审", p)

    def test_05_generate_report_by_ceo_llm_and_fallback(self):
        """CEO 正文生成 + LLM 异常时的降级事实简报。"""
        self._seed_backtests()
        stats_data = daily_report.get_past_24h_stats({
            "cycle": 1050, "generation": 30, "validated_count": 5,
            "structure_reject": {"hot:x": {"count": 8, "last_cyc": 1048,
                                          "last_why": "锁定集近邻区域已测过"}}})

        fake = ("☀️ 【量化投研早报·CEO汇报】\n"
                "老板早！过去24小时跑了12轮迭代，测试了40套候选策略。\n"
                "生产库里沉淀了5套通过宪法级全门禁的实战策略。\n"
                "【踩坑复盘】：卡在锁定集近邻防透支锁上，算法又想偷偷微调参数。\n"
                "【破局新招】：三CEO闭门会议已下达死命令，立即冻结同质化微调。\n"
                "【今日计划】：攻坚15m周期跨品种波动率相变。")
        with mock.patch.object(llm, "chat", return_value=fake) as m_chat:
            report = daily_report.generate_ceo_report_text(stats_data)
            self.assertEqual(report, fake)
            self.assertEqual(m_chat.call_count, 1)

        with mock.patch.object(llm, "chat", side_effect=Exception("LLM Timeout")):
            fb = daily_report.generate_ceo_report_text(stats_data)
        self.assertIn("CEO简报", fb)
        self.assertIn("Cycle 1050", fb)
        # 降级简报必须自带口径声明，且不得把历史累计当 24h 战况
        self.assertIn("口径声明", fb)
        self.assertIn("终审门真实拒因", fb)
        self.assertIn("历史累计", fb)

    def test_06_missing_data_not_invented(self):
        """数据缺失时降级简报必须说"无"，不得编造细分拒因。"""
        snap = daily_report.get_past_24h_stats(
            {"cycle": 7, "structure_reject": {}})
        with mock.patch.object(llm, "chat", side_effect=Exception("down")):
            fb = daily_report.generate_ceo_report_text(snap)
        self.assertIn("无", fb)
        self.assertNotIn("$", fb.replace("$0", ""), "无数据时不得出现美元金额")

    def test_07_timing_and_force_trigger(self):
        """早8点检查机制与 --force 触发。"""
        today = datetime.date.today().isoformat()
        state = {"cycle": 10, "last_daily_report_date": today}
        with mock.patch.object(notify, "send", return_value=True) as m_send, \
             mock.patch.object(daily_report, "generate_ceo_report_text",
                               return_value="早报内容"):
            self.assertFalse(daily_report.check_and_run_daily_report(state, force=False))
            self.assertEqual(m_send.call_count, 0)
            self.assertTrue(daily_report.check_and_run_daily_report(state, force=True))
            self.assertEqual(m_send.call_count, 1)
            self.assertEqual(state["last_daily_report_date"], today)


if __name__ == "__main__":
    unittest.main()
