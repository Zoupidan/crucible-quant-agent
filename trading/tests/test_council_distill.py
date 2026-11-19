"""Unit tests for Council Memos Distillation and Compaction (闭门会议备忘录压缩蒸馏机制).

验证内容:
1. 原始备忘录滑动窗口限制 (最多保留 20 场原始记录，防文件膨胀)
2. 满 3 场未蒸馏会议自动触发智能经验蒸馏
3. 蒸馏成果 (禁忌库、破局战法、重点因子) 格式与原子落盘
4. 经验反哺 Strategy 节点的提示词格式化输出
"""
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
import council_distill
import llm


class TestCouncilDistill(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.d_evolution = Path(self.tmp_dir.name) / "evolution"
        self.d_evolution.mkdir(parents=True, exist_ok=True)
        self.patcher_raw = mock.patch.object(council_distill, "RAW_MEMOS_FILE", self.d_evolution / "council_memos_raw.json")
        self.patcher_dist = mock.patch.object(council_distill, "DISTILLED_FILE", self.d_evolution / "council_distilled.json")
        self.patcher_raw.start()
        self.patcher_dist.start()

    def tearDown(self):
        self.patcher_dist.stop()
        self.patcher_raw.stop()
        self.tmp_dir.cleanup()

    def test_01_sliding_window_compaction(self):
        """测试原始备忘录滑动窗口上限严格为 20 条。"""
        for i in range(25):
            entry = {
                "topic": f"议题-{i}",
                "debate_focus": f"争议-{i}",
                "verdict": "ACCEPT",
                "summary": f"总结-{i}"
            }
            # 避免触发模型蒸馏
            with mock.patch.object(council_distill, "distill_memos") as m_dist:
                council_distill.record_council_meeting(entry, cycle=i)

        raw_file = self.d_evolution / "council_memos_raw.json"
        self.assertTrue(raw_file.exists())
        data = json.loads(raw_file.read_text(encoding="utf-8"))
        self.assertEqual(len(data), council_distill.MAX_RAW_MEMOS)
        self.assertEqual(data[-1]["topic"], "议题-24")
        self.assertEqual(data[0]["topic"], "议题-5")  # 0~4 被滑动窗口移出

    def test_02_distillation_auto_trigger(self):
        """测试达到阈值（3场）时自动触发 distill_memos。"""
        with mock.patch.object(council_distill, "distill_memos") as m_dist:
            council_distill.record_council_meeting({"topic": "m1"}, cycle=1)
            self.assertEqual(m_dist.call_count, 0)
            council_distill.record_council_meeting({"topic": "m2"}, cycle=2)
            self.assertEqual(m_dist.call_count, 0)
            council_distill.record_council_meeting({"topic": "m3"}, cycle=3)
            self.assertEqual(m_dist.call_count, 1)

    def test_03_distill_memos_extraction(self):
        """测试大模型蒸馏提炼出禁忌库与战法库。"""
        mock_distilled_json = {
            "taboo_patterns": ["严禁对单因子进行CVD连续微调，必遭防透支锁死", "严禁年化低于120笔策略出线"],
            "breakthrough_heuristics": ["必须引入持仓量(OI)状态门控", "以大单脉冲作为突破确认"],
            "active_target_factors": ["oi_pulse_v1", "alpha101_006_v1"]
        }

        with mock.patch.object(llm, "chat", return_value=json.dumps(mock_distilled_json)):
            for i in range(3):
                council_distill.record_council_meeting({
                    "topic": f"停滞破局-{i}",
                    "debate_focus": "同质化CVD微调导致过拟合",
                    "challenger_memo": {"breakout_tactics": "引入OI与订单簿失衡"},
                    "compliance_memo": {"risk_flags": ["测试集透支"]},
                    "final_ruling": {"verdict": "PIVOT", "ceo_orders": ["严禁同参数微调"]}
                }, cycle=10 + i)

            res = council_distill.distill_memos(cycle=15, force=True)
            self.assertEqual(len(res["taboo_patterns"]), 2)
            self.assertEqual(len(res["breakthrough_heuristics"]), 2)
            self.assertGreaterEqual(res["distillation_count"], 1)

            # 验证落盘文件
            dist_file = self.d_evolution / "council_distilled.json"
            self.assertTrue(dist_file.exists())
            saved = json.loads(dist_file.read_text(encoding="utf-8"))
            self.assertIn("严禁对单因子进行CVD连续微调", saved["taboo_patterns"][0])

    def test_04_format_for_strategy_prompt(self):
        """测试反哺 strategy.py 提示词的格式化输出。"""
        custom_dist = {
            "taboo_patterns": ["禁止连续微调CVD参数"],
            "breakthrough_heuristics": ["优先使用多周期成交量加权"],
            "active_target_factors": ["factor_x_v1"]
        }
        with mock.patch.object(council_distill, "load_distilled", return_value=custom_dist):
            prompt_chunk = council_distill.format_rules_for_strategy_prompt()
            self.assertIn("核心战法与禁忌红线", prompt_chunk)
            self.assertIn("禁止连续微调CVD参数", prompt_chunk)
            self.assertIn("优先使用多周期成交量加权", prompt_chunk)
            self.assertIn("factor_x_v1", prompt_chunk)


if __name__ == "__main__":
    unittest.main()
