# -*- coding: utf-8 -*-
"""D134 T5：健康看门狗单元测试 + 故障注入（≥15 用例）。

覆盖 04 清单 TC-01~09 / TC-25 / TC-26 / TC-27 / TC-28 / TC-31 / TC-32。
驱动 `scripts/health_watchdog.py` 的**纯函数测试缝**：
`decide_actions(alerts, d, flags)` 与 `run_once(d, prev, wd, flags, restart_fn, now)`
（`restart_fn` 由测试注入假函数，绝不真跑 `systemctl`）。**不写任何真实运行态**。
"""
import ast
import io
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
SCRIPTS = os.path.join(TRADING, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import health_watchdog as hw  # noqa: E402

_HW_SRC = os.path.join(SCRIPTS, "health_watchdog.py")


def D(**kw):
    """健康基线数据；按需覆盖。"""
    d = {
        "cycle": 100, "state_age_s": 0.0, "ledger_age_s": 0.0, "archive_age_s": 0.0,
        "service_state": "active", "system_running": "running",
        "loop_done_age_s": 0.0, "logs_readable": True,
        "rejected_at_gate_max": 100, "structure_reject_max": 100, "self_evolution_max": 100,
        "population_size": 10, "validated_n": 0, "locked_tested_n": 0, "main_pid_alive": True,
        "pause_exists": False, "armed_exists": True,
    }
    d.update(kw)
    return d


def F(**kw):
    """动作门禁 flags 基线；按需覆盖。"""
    f = {
        "armed": True, "pause": False, "escalated": False, "system_running": "running",
        "now": 10000.0, "last_restart_at": None, "restarts_in_window": 0,
        "cooldown_s": 300, "max_restarts": 3, "window_s": 1800,
    }
    f.update(kw)
    return f


class FakeRestart:
    def __init__(self, ok=True):
        self.calls = 0
        self.ok = ok

    def __call__(self):
        self.calls += 1
        return (self.ok, "fake-restart")


class WatchdogTest(unittest.TestCase):
    # ---- TC-01 服务非 active 连续 2 次 ⇒ restart 1 次 ----
    def test_tc01_two_inactive_then_restart(self):
        fr = FakeRestart()
        d = D(service_state="inactive")
        ec1, a1, _, act1, eff1, wd = hw.run_once(d, None, {}, F(), restart_fn=fr)
        self.assertEqual(fr.calls, 0, "第一次 inactive 不得动作（需连续 2 次）")
        self.assertEqual(wd["svc_bad_streak"], 1)
        ec2, a2, _, act2, eff2, wd = hw.run_once(d, None, wd, F(), restart_fn=fr)
        self.assertEqual(fr.calls, 1)
        self.assertEqual(ec2, 10)
        self.assertTrue(any(e["event"] == "restart" for e in eff2))

    # ---- TC-02 循环完成 91min 前 ⇒ 重启（证据含 age_s） ----
    def test_tc02_loop_done_91min_restart(self):
        fr = FakeRestart()
        d = D(loop_done_age_s=5460.0)   # 91 min
        ec, alerts, _, act, eff, wd = hw.run_once(d, None, {}, F(), restart_fn=fr, now=10000.0)
        self.assertEqual(fr.calls, 1)
        self.assertEqual(ec, 10)
        r = [e for e in eff if e["event"] == "restart"][0]
        self.assertEqual(r["age_s"], 5460.0)

    # ---- TC-03 循环完成 89min 前 ⇒ 不动 ----
    def test_tc03_loop_done_89min_no_restart(self):
        fr = FakeRestart()
        d = D(loop_done_age_s=5340.0)   # 89 min
        ec, alerts, _, act, eff, wd = hw.run_once(d, None, {}, F(), restart_fn=fr, now=10000.0)
        self.assertEqual(fr.calls, 0)
        self.assertEqual(act, [])
        self.assertEqual(ec, 0)

    # ---- TC-04 正常回收空窗（activating）⇒ 不动 ----
    def test_tc04_activating_no_restart(self):
        fr = FakeRestart()
        d = D(service_state="activating", loop_done_age_s=120.0, state_age_s=60.0)
        wd = {}
        for _ in range(2):
            ec, alerts, _, act, eff, wd = hw.run_once(d, None, wd, F(), restart_fn=fr)
        self.assertEqual(fr.calls, 0)

    # ---- TC-05 节点 46min 未变 ⇒ 只记 stalled，restart 0 ----
    def test_tc05_stalled_event_only(self):
        fr = FakeRestart()
        t = time.time()
        prev = {"cycle": 100, "at": t - 46 * 60}
        d = D(cycle=100, loop_done_age_s=10.0)
        ec, alerts, _, act, eff, wd = hw.run_once(d, prev, {}, F(now=t), restart_fn=fr, now=t)
        self.assertEqual(fr.calls, 0)
        self.assertTrue(any("C1 循环停滞" in a for a in alerts))
        self.assertTrue(any(e["event"] == "stalled" for e in eff))

    # ---- TC-06 日志不可读 3 次 ⇒ 只记录，不重启 ----
    def test_tc06_logs_unreadable_three_times(self):
        fr = FakeRestart()
        d = D(logs_readable=False, loop_done_age_s=None)
        wd = {}
        effects = []
        for _ in range(3):
            ec, alerts, _, act, eff, wd = hw.run_once(d, None, wd, F(), restart_fn=fr)
            effects.extend(eff)
        self.assertEqual(fr.calls, 0)
        self.assertEqual(wd["log_unreadable_streak"], 3)
        self.assertTrue(any(e["event"] == "unreadable" for e in effects))

    # ---- TC-07 30min 内第 4 次触发 ⇒ 只记录 escalated ----
    def test_tc07_fourth_in_window_escalates(self):
        fr = FakeRestart()
        now = 10000.0
        wd = {"restarts": [now - 10, now - 20, now - 30]}
        d = D(loop_done_age_s=5460.0)
        ec, alerts, _, act, eff, wd = hw.run_once(d, None, wd, F(now=now), restart_fn=fr, now=now)
        self.assertEqual(fr.calls, 0)
        self.assertTrue(any(a["action"] == "escalate" for a in act))
        self.assertTrue(wd.get("escalated"))

    # ---- TC-08 冷却 300s 内不重复动作 ----
    def test_tc08_cooldown_blocks(self):
        fr = FakeRestart()
        now = 10000.0
        wd = {"last_restart_at": now - 100, "restarts": [now - 100]}
        d = D(loop_done_age_s=5460.0)
        ec, alerts, _, act, eff, wd = hw.run_once(d, None, wd, F(now=now), restart_fn=fr, now=now)
        self.assertEqual(fr.calls, 0)
        self.assertTrue(any(a["action"] == "cooldown" for a in act))
        self.assertEqual(len(wd["restarts"]), 1, "冷却期不得追加新重启")

    # ---- 重启后宽限：C4 旧心搏不得在宽限内二次重启（慢轮 > 冷却 300s 的真实场景） ----
    def test_post_restart_grace_suppresses_c4_restart(self):
        fr = FakeRestart()
        now = 20000.0
        wd = {"last_restart_at": now - 600, "restarts": [now - 600]}  # 已过冷却，仍在宽限
        d = D(loop_done_age_s=9999.0)
        ec, alerts, _, act, eff, wd = hw.run_once(d, None, wd, F(now=now), restart_fn=fr, now=now)
        self.assertEqual(fr.calls, 0, "宽限期内不得重启")
        self.assertTrue(any(a["action"] == "post_restart_wait" for a in act))
        self.assertEqual(len(wd["restarts"]), 1)

    def test_post_restart_grace_does_not_cover_c0(self):
        fr = FakeRestart()
        now = 20000.0
        wd = {"last_restart_at": now - 600, "restarts": [now - 600], "svc_bad_streak": 1}
        d = D(service_state="inactive")  # C0：进程真死，宽限不适用
        ec, alerts, _, act, eff, wd = hw.run_once(d, None, wd, F(now=now), restart_fn=fr, now=now)
        self.assertEqual(fr.calls, 1, "C0 不得被宽限压住")
        self.assertTrue(any(a["action"] == "restart" for a in act))

    # ---- TC-09 默认不发外部消息；无网络库 ----
    def test_tc09_no_network_no_top_notify(self):
        with io.open(_HW_SRC, encoding="utf-8") as f:
            src = f.read()
        for bad in ("import socket", "import urllib", "import requests",
                    "import httpx", "import http.client", "from socket"):
            self.assertNotIn(bad, src)
        tree = ast.parse(src)
        top = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                top.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                top.add(node.module.split(".")[0])
        self.assertNotIn("notify", top, "顶层不得 import notify（仅 --notify 分支惰性导入）")
        self.assertNotIn("deliver", top)

    # ---- TC-25 主进程重启后 watchdog 状态文件连续 ----
    def test_tc25_state_continuity_across_reload(self):
        tmp = tempfile.mkdtemp(prefix="wd_")
        p = os.path.join(tmp, "watchdog.json")
        fr = FakeRestart()
        d = D(service_state="inactive")
        wd = {}
        for _ in range(2):
            _, _, _, _, _, wd = hw.run_once(d, None, wd, F(), restart_fn=fr)
        self.assertTrue(hw._write_json_atomic(p, wd))
        reloaded = hw._read_json(p)             # 模拟进程重启后读回
        self.assertEqual(reloaded["svc_bad_streak"], 2)
        _, _, _, _, _, wd2 = hw.run_once(d, None, reloaded, F(), restart_fn=fr)
        self.assertGreaterEqual(wd2["svc_bad_streak"], 3, "状态跨重启连续累积")

    # ---- TC-26 停用 watchdog 不影响主服务（无 stop 动作；只重启 trading-agent） ----
    def test_tc26_only_restart_trading_agent(self):
        with io.open(_HW_SRC, encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn('"stop"', src.replace("'", '"'), "看门狗不得停止任何服务")
        self.assertIn('"restart", "trading-agent"', src.replace("'", '"'))

    # ---- TC-27 维护标记 ⇒ paused，restart 0 ----
    def test_tc27_pause_blocks(self):
        fr = FakeRestart()
        d = D(loop_done_age_s=5460.0)
        ec, alerts, _, act, eff, wd = hw.run_once(
            d, None, {}, F(pause=True), restart_fn=fr, now=10000.0)
        self.assertEqual(fr.calls, 0)
        self.assertTrue(any(a["action"] == "paused" for a in act))

    # ---- TC-28 关机中 ⇒ 0 动作 ----
    def test_tc28_stopping_skips(self):
        fr = FakeRestart()
        d = D(loop_done_age_s=5460.0, system_running="stopping")
        ec, alerts, _, act, eff, wd = hw.run_once(
            d, None, {}, F(system_running="stopping"), restart_fn=fr, now=10000.0)
        self.assertEqual(fr.calls, 0)
        self.assertTrue(any(a["action"] == "skip" for a in act))

    # ---- TC-31 activating 连续 2 次 ⇒ 0 动作 ----
    def test_tc31_activating_consecutive_no_action(self):
        fr = FakeRestart()
        d = D(service_state="activating")
        wd = {}
        for _ in range(2):
            _, _, _, _, _, wd = hw.run_once(d, None, wd, F(), restart_fn=fr)
        self.assertEqual(fr.calls, 0)

    # ---- TC-32 未 armed ⇒ 不重启，记 not_armed ----
    def test_tc32_not_armed(self):
        fr = FakeRestart()
        d = D(loop_done_age_s=5460.0, armed_exists=False)
        ec, alerts, _, act, eff, wd = hw.run_once(
            d, None, {}, F(armed=False), restart_fn=fr, now=10000.0)
        self.assertEqual(fr.calls, 0, "未布防必须零动作")
        self.assertTrue(any(a["action"] == "not_armed" for a in act))

    # ---- H2：删 state/watchdog.escalated 即恢复（wm 残留不得永久 hold） ----
    def test_h2_escalation_recoverable_by_deleting_marker(self):
        tmp = tempfile.mkdtemp(prefix="esc_")
        saved = hw.WD_ESCALATED
        try:
            hw.WD_ESCALATED = Path(os.path.join(tmp, "watchdog.escalated"))  # 不存在
            fl = dict(hw._build_flags({}, {"escalated": True}), armed=True)
            self.assertFalse(fl["escalated"], "marker 不存在 ⇒ 不得视为熔断")
            fr = FakeRestart()
            d = D(loop_done_age_s=5460.0)
            ec, alerts, _, act, eff, wd = hw.run_once(
                d, None, {"escalated": True}, dict(fl, now=10000.0),
                restart_fn=fr, now=10000.0)
            self.assertFalse(any(a["action"] == "escalated_hold" for a in act))
            self.assertEqual(fr.calls, 1, "删 marker 后应可恢复重启")
        finally:
            hw.WD_ESCALATED = saved

    def test_h2_escalation_held_when_marker_present(self):
        tmp = tempfile.mkdtemp(prefix="esc2_")
        marker = Path(os.path.join(tmp, "watchdog.escalated"))
        marker.write_text("x", encoding="utf-8")
        saved = hw.WD_ESCALATED
        try:
            hw.WD_ESCALATED = marker
            fl = dict(hw._build_flags({}, {}), armed=True)
            self.assertTrue(fl["escalated"])
            fr = FakeRestart()
            d = D(loop_done_age_s=5460.0)
            ec, alerts, _, act, eff, wd = hw.run_once(
                d, None, {}, dict(fl, now=10000.0), restart_fn=fr, now=10000.0)
            self.assertEqual(fr.calls, 0, "熔断中不得重启")
            self.assertTrue(any(a["action"] == "escalated_hold" for a in act))
        finally:
            hw.WD_ESCALATED = saved


if __name__ == "__main__":
    unittest.main(verbosity=2)
