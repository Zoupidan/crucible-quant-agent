"""通知治理与分级体系全量验证测试 (Notification & Governance Taxonomy Tests)。

覆盖维度：
1. Tier 0: CEO 战术自治语义拦截（暂停因子/调参/回滚 100% 拦截不发董事会）；
2. Tier 1: 日常静默巡检 (silent=True)；
3. Tier 2: 业务里程碑 (🎉 正常通知)；
4. Tier 3: 董事会宪法呼叫 (每日预算<=3次、6h冷却、紧急high=True通道、30分钟磁盘归一化节流)；
5. 机械零依赖测试：notify.py 纯标准库。
"""
import ast
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "trading", "agent") if os.path.exists(os.path.join(ROOT, "trading", "agent")) else os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import config
import notify

_TMP = tempfile.mkdtemp(prefix="notify_gov_test_")
_STATE_DIR = Path(_TMP) / "state"
_STATE_DIR.mkdir(parents=True, exist_ok=True)
_ORIG_D_STATE = config.D_STATE
config.D_STATE = _STATE_DIR
notify.D_STATE = _STATE_DIR


def tearDownModule():
    config.D_STATE = _ORIG_D_STATE
    shutil.rmtree(_TMP, ignore_errors=True)


class TestTier0CEOSilentAutonomy(unittest.TestCase):
    """Tier 0: CEO 内部战术自治（100% 静默闭环，严禁外发通知）。"""

    def setUp(self):
        config.D_STATE = _STATE_DIR
        notify.D_STATE = _STATE_DIR
        p_board = _STATE_DIR / "board_calls.json"
        if p_board.exists():
            p_board.unlink()

    def test_ceo_autonomy_keywords_intercepted(self):
        """带有暂停因子、调参、淘汰策略等战术关键词的 board 呼叫必须被拦截。"""
        tactical_messages = [
            ("因 IC 下降，拟冻结 alpha101_006 因子", "factor_eval"),
            ("暂停因子 cvd_momentum 并记录教训", "general"),
            ("策略淘汰：多段回测过拟合", "evolve"),
            ("自进化回滚：触碰禁区代码", "self_improve"),
            ("对 factor_combo 进行调参和微调参数", "param_search"),
            ("未知节点降级到strategy", "graph"),
        ]
        with mock.patch.object(notify, "send", return_value=True) as ms:
            for text, tag in tactical_messages:
                res = notify.board(text, tag=tag)
                self.assertFalse(res, f"Message '{text}' should be intercepted by CEO gatekeeper")
            self.assertEqual(ms.call_count, 0, "No external Telegram calls should be made for CEO autonomy")

    def test_ceo_autonomy_tags_intercepted(self):
        """带有 factor_pause, param_tune, rollback 等战术 tag 的 board 呼叫必须被拦截。"""
        with mock.patch.object(notify, "send", return_value=True) as ms:
            res1 = notify.board("因子表现不佳进行调整", tag="factor_pause")
            res2 = notify.board("优化网格步长", tag="param_tune")
            res3 = notify.board("回滚未通过的代码", tag="rollback")
            self.assertFalse(res1)
            self.assertFalse(res2)
            self.assertFalse(res3)
            self.assertEqual(ms.call_count, 0)

    def test_t3_heal_internal_remediation(self):
        """t3_heal 自愈拦截接口在内部记录自愈状态，不向外发 Telegram 告警。"""
        with mock.patch.object(notify, "send", return_value=True) as ms:
            remediated = []
            res = notify.t3_heal(
                incident_type="factor_low_ic",
                text="alpha_020 IC < 0.01",
                remediate_fn=lambda ctx: remediated.append("ok") or True,
            )
            self.assertTrue(res)
            self.assertEqual(remediated, ["ok"])
            self.assertEqual(ms.call_count, 0, "t3_heal must not call notify.send")


class TestTier1DailySilentHeartbeat(unittest.TestCase):
    """Tier 1: 日常静默巡检与健康心跳 (强制 silent=True)。"""

    def test_heartbeat_sends_silently(self):
        # 2026-10-25 用户令（OPS_20261025_wsl §四.1）：心跳挂 NOTIFY_HEARTBEAT 环境闸、
        # 默认关（notify.heartbeat 自陈"一天近 2000 条把真正需要看的信息淹掉"）。
        # 本用例测的是文档化行为「开闸后按 silent=True 静默外发」；默认关由下方对照用例锁。
        with mock.patch.dict(os.environ, {"NOTIFY_HEARTBEAT": "1"}), \
                mock.patch.object(notify, "send", return_value=True) as ms:
            notify.heartbeat("cycle 100 | G10 | 种群30")
        self.assertEqual(ms.call_count, 1)
        text, kwargs = ms.call_args[0][0], ms.call_args[1]
        self.assertTrue(kwargs.get("silent"), "Heartbeat must be sent with silent=True")
        self.assertIn("💓", text)

    def test_heartbeat_default_off(self):
        # 对照（防倒退回无条件外发）：默认关闸时心跳不得外发 —— 这是 2026-10-25 用户令的语义。
        with mock.patch.dict(os.environ, {}, clear=False), \
                mock.patch.object(notify, "send", return_value=True) as ms:
            os.environ.pop("NOTIFY_HEARTBEAT", None)
            notified = notify.heartbeat("cycle 100 | G10 | 种群30")
        self.assertFalse(notified, "心跳默认关：不得外发")
        self.assertEqual(ms.call_count, 0)


class TestTier2MilestoneCelebration(unittest.TestCase):
    """Tier 2: 业务战略里程碑 (正常推送，振奋人心)。"""

    def test_milestone_sends_with_proper_emoji(self):
        with mock.patch.object(notify, "send", return_value=True) as ms:
            notify.milestone("cycle 50 首次突破新生态位: vol_squeeze (PF: 2.3)")
        self.assertEqual(ms.call_count, 1)
        text = ms.call_args[0][0]
        self.assertIn("🎉", text)
        self.assertIn("里程碑", text)


class TestTier3BoardEscalationAndCrisis(unittest.TestCase):
    """Tier 3: 董事会宪法级危机呼叫与风控节流。"""

    def setUp(self):
        config.D_STATE = _STATE_DIR
        notify.D_STATE = _STATE_DIR
        p_board = _STATE_DIR / "board_calls.json"
        if p_board.exists():
            p_board.unlink()
        p_thr = _STATE_DIR / "alert_throttle.json"
        if p_thr.exists():
            p_thr.unlink()

    def test_board_daily_budget_max_3(self):
        """每日最多 3 次董事会呼叫。"""
        with mock.patch.object(notify, "send", return_value=True) as ms:
            r1 = notify.board("严重数据缺失警告", tag="data_1")
            r2 = notify.board("回测引擎内存溢出风险", tag="mem_1")
            r3 = notify.board("D-017 Token 上限到达", tag="token_1")
            r4 = notify.board("第四次呼叫应被预算拦截", tag="extra_1")
        self.assertTrue(r1)
        self.assertTrue(r2)
        self.assertTrue(r3)
        self.assertFalse(r4)
        self.assertEqual(ms.call_count, 3)

    def test_high_priority_bypasses_budget(self):
        """high=True 紧急通道绕过每日 3 次上限（用于 D-009/D-015 致命危机）。"""
        with mock.patch.object(notify, "send", return_value=True) as ms:
            for i in range(3):
                notify.board(f"事件{i}", tag=f"t{i}")
            # 第 4 次常规呼叫被拦截
            self.assertFalse(notify.board("常规呼叫", tag="norm"))
            # 第 5 次紧急呼叫通过
            self.assertTrue(notify.board("D-015 伪造数据致命红线警报", tag="fatal", high=True))
        self.assertEqual(ms.call_count, 4)

    def test_alert_error_normalization_and_disk_throttling(self):
        """alert_error 对数字归一化，同签名 30 分钟内只发 1 次。"""
        with mock.patch.object(notify, "send", return_value=True) as ms:
            res1 = notify.alert_error("cycle 10 节点 strategy 失败第 1 次: Timeout 10.5s")
            res2 = notify.alert_error("cycle 10 节点 strategy 失败第 2 次: Timeout 12.8s")
        self.assertTrue(res1)
        self.assertFalse(res2, "Normalized identical error should be suppressed within 30m window")
        self.assertEqual(ms.call_count, 1)


class TestPureStdlibZeroDependency(unittest.TestCase):
    """AST 机械测试：验证 notify.py 零第三方依赖。"""

    FORBIDDEN_MODULES = {
        "pandas", "numpy", "scipy", "sklearn", "requests", "aiohttp",
        "httpx", "yaml", "toml", "pydantic", "fastapi"
    }

    def test_notify_pure_stdlib_ast(self):
        notify_path = Path(AGENT) / "notify.py"
        with open(notify_path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(notify_path))

        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported.add(node.module.split(".")[0])

        violations = imported.intersection(self.FORBIDDEN_MODULES)
        self.assertEqual(violations, set(), f"notify.py contains forbidden 3rd-party imports: {violations}")


if __name__ == "__main__":
    unittest.main()
