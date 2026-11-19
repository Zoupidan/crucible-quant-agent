# -*- coding: utf-8 -*-
"""机械锁 · 生产进程被静音时 notify 必须自己叫出来（2026-11-02，安全项）。

缺陷形状
--------
`notify.py` 新增了 `DSH_TEST_MODE` / `NOTIFY_SINK=null` 两个开关，打开后
`delivery_stats()["external_calls"]` 恒为 0（测试隔离用）。若这两个开关被**误写进
生产 systemd drop-in**，生产告警会被静音，而修复前只有一个 `log.warning` 和一个
计数——**没有人会读到它**。缺的是**启动期自检**。

被锁死的不变量
--------------
I1 **自指陷阱**：自检告警**不得**经 `_deliver()` / `send()` / `_null_sink`（那三者
   正是被静音的通道），必须直接调 `_deliver_external()`（真实出口）。
I2 **生产上下文 + 误设开关 ⇒ 告警一次**（每进程一次，不重复刷屏）。
I3 **测试上下文 ⇒ 不告警**（测试进程即便误设开关也不得给用户发消息）。
I4 **判据不误伤测试**：测试上下文优先于 systemd 标记——`INVOCATION_ID` 存在
   也只当测试（systemd 里跑测试也不得外发）。
I5 **默认路径不变**：一个开关都不设时自检静默空转，不新增任何外发。
"""
import ast
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "agent"
for _p in (str(AGENT), str(AGENT / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config  # noqa: E402
import notify  # noqa: E402

NOTIFY_SRC = (AGENT / "notify.py").read_text(encoding="utf-8")


class _Env(object):
    """临时改/删 env，退出时逐键复原。"""

    def __init__(self, **kv):
        self.kv = kv
        self.old = {}

    def __enter__(self):
        for k, v in self.kv.items():
            self.old[k] = os.environ.get(k)
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        return self

    def __exit__(self, *exc):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        return False


class _Base(unittest.TestCase):
    def setUp(self):
        self._stats0 = notify.delivery_stats()
        self._done0 = notify._SELFCHECK_DONE
        self._sink0 = notify._SINK
        td = tempfile.TemporaryDirectory(prefix="notify_selfcheck_")
        self.addCleanup(td.cleanup)
        self._d_state = config.D_STATE
        config.D_STATE = Path(td.name)
        self.addCleanup(setattr, config, "D_STATE", self._d_state)

    def tearDown(self):
        notify._SELFCHECK_DONE = self._done0
        notify._SINK = self._sink0
        notify.DELIVERY_STATS.clear()
        notify.DELIVERY_STATS.update(self._stats0)

    def _delta(self, key):
        return notify.delivery_stats()[key] - self._stats0.get(key, 0)


class TestProductionWithSwitchAlerts(_Base):
    """I2 + I1：生产上下文 + 开关 ⇒ 告警一次，且走真实出口。"""

    def test_switch_fires_exactly_once(self):
        sent = []
        with _Env(DSH_TEST_MODE="1", NOTIFY_SINK=None):
            with mock.patch.object(notify, "_deliver_external",
                                   side_effect=lambda t, s=False: sent.append(t) or True):
                first = notify.audit_silent_test_mode(
                    force=True, _prod=(True, "注入：systemd INVOCATION_ID=abc"))
                second = notify.audit_silent_test_mode()      # 不带 force ⇒ 已检查过
        self.assertTrue(first["fired"], "生产 + 开关必须告警")
        self.assertTrue(first["delivered"])
        self.assertEqual(len(sent), 1, "每进程只允许告警一次")
        self.assertFalse(second["fired"])
        self.assertEqual(second["reason"], "already_checked")
        self.assertEqual(self._delta("selfcheck_alerts"), 1)
        text = sent[0]
        self.assertIn("告警静音自检", text)
        self.assertIn("DSH_TEST_MODE", text, "告警正文必须点出是哪个变量")
        self.assertIn("绕过", text, "正文必须说明它绕过了该开关")
        self.assertIn("pid=", text)

    def test_alarm_never_goes_through_the_muted_channel(self):
        """I1：把被静音的三个入口换成「踩到就炸」，告警仍必须发出去。"""
        sent = []

        def _boom(*a, **k):
            raise AssertionError("自检告警不得走被静音的通道")

        with _Env(DSH_TEST_MODE="1", NOTIFY_SINK=None):
            with mock.patch.object(notify, "_null_sink", side_effect=_boom), \
                    mock.patch.object(notify, "_deliver", side_effect=_boom), \
                    mock.patch.object(notify, "send", side_effect=_boom), \
                    mock.patch.object(notify, "_deliver_external",
                                      side_effect=lambda t, s=False: sent.append(t) or True):
                res = notify.audit_silent_test_mode(
                    force=True, _prod=(True, "注入：DSH_ENV=prod"))
        self.assertTrue(res["fired"])
        self.assertEqual(len(sent), 1, "告警必须真的出去（不是被静音通道吞掉）")
        self.assertEqual(self._delta("suppressed"), 0,
                         "告警不得被 null sink 记账（那说明它走了静音通道）")

    def test_notify_sink_null_alone_fires(self):
        sent = []
        with _Env(DSH_TEST_MODE=None, NOTIFY_SINK="null"):
            with mock.patch.object(notify, "_deliver_external",
                                   side_effect=lambda t, s=False: sent.append(t) or True):
                res = notify.audit_silent_test_mode(
                    force=True, _prod=(True, "注入：systemd"))
        self.assertTrue(res["fired"])
        self.assertIn("NOTIFY_SINK", sent[0])

    def test_unknown_value_fails_safe_and_still_alerts(self):
        """`DSH_TEST_MODE=maybe` 这种拼错取值同样静音 ⇒ 同样必须在生产里叫出来。"""
        with _Env(DSH_TEST_MODE="maybe", NOTIFY_SINK=None):
            with mock.patch.object(notify, "_deliver_external", return_value=True):
                res = notify.audit_silent_test_mode(force=True, _prod=(True, "注入"))
        self.assertTrue(res["fired"])
        self.assertIn("maybe", res["muted_by"])

    def test_delivery_failure_is_reported_not_hidden(self):
        with _Env(DSH_TEST_MODE="1", NOTIFY_SINK=None):
            with mock.patch.object(notify, "_deliver_external", return_value=False):
                res = notify.audit_silent_test_mode(force=True, _prod=(True, "注入"))
        self.assertTrue(res["fired"])
        self.assertFalse(res["delivered"], "外发失败必须如实返回 False（不许伪造成功）")


class TestTestContextNeverAlerts(_Base):
    """I3 + I4：测试上下文 ⇒ 不告警（哪怕有 systemd 标记）。"""

    def test_test_context_suppresses_even_with_systemd_marker(self):
        sent = []
        with _Env(DSH_TEST_MODE="1", NOTIFY_SINK=None, INVOCATION_ID="deadbeef" * 4):
            self.assertEqual(notify.production_context()[0], False,
                             "测试上下文必须先于 systemd 标记判定")
            with mock.patch.object(notify, "_deliver_external",
                                   side_effect=lambda t, s=False: sent.append(t) or True):
                res = notify.audit_silent_test_mode(force=True)
        self.assertFalse(res["fired"])
        self.assertEqual(sent, [], "测试进程绝不允许外发告警")
        self.assertEqual(self._delta("external_calls"), 0)
        self.assertEqual(self._delta("selfcheck_alerts"), 0)

    def test_no_switch_means_no_alert(self):
        sent = []
        with _Env(DSH_TEST_MODE=None, NOTIFY_SINK=None):
            with mock.patch.object(notify, "_deliver_external",
                                   side_effect=lambda t, s=False: sent.append(t) or True):
                res = notify.audit_silent_test_mode(force=True, _prod=(True, "注入"))
        self.assertFalse(res["fired"])
        self.assertEqual(sent, [])
        self.assertIn("未检测到", res["reason"])


class TestProductionDetector(unittest.TestCase):
    """生产判据本身：`INVOCATION_ID` 是零配置的 systemd 标记（子进程里验证，无测试框架干扰）。"""

    def test_invocation_id_is_production_outside_test_runner(self):
        env = dict(os.environ)
        for k in ("DSH_TEST_MODE", "NOTIFY_SINK", "PYTEST_CURRENT_TEST"):
            env.pop(k, None)
        env["INVOCATION_ID"] = "0123456789abcdef0123456789abcdef"
        code = ("import sys; sys.path.insert(0, 'agent'); import notify; "
                "print(notify.production_context())")
        out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env,
                             capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr[-800:])
        self.assertIn("(True,", out.stdout, "systemd 进程必须被判为生产")
        self.assertIn("systemd", out.stdout)

    def test_no_marker_outside_test_runner_is_not_production(self):
        env = dict(os.environ)
        for k in ("DSH_TEST_MODE", "NOTIFY_SINK", "PYTEST_CURRENT_TEST",
                  "INVOCATION_ID", "DSH_ENV"):
            env.pop(k, None)
        code = ("import sys; sys.path.insert(0, 'agent'); import notify; "
                "print(notify.production_context())")
        out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env,
                             capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr[-800:])
        self.assertIn("(False,", out.stdout, "既非 systemd 也没显式声明 ⇒ 不猜、不告警")


class TestStructure(unittest.TestCase):
    """I1 的源码级证明：自检函数直接调真实出口，绝不调被静音的入口。"""

    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(NOTIFY_SRC)

    def _fn(self, name):
        for node in self.tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == name:
                return node
        raise AssertionError("notify.py 里找不到函数 %s" % name)

    def test_selfcheck_calls_real_exit_not_muted_one(self):
        fn = self._fn("audit_silent_test_mode")
        called = {sub.func.id for sub in ast.walk(fn)
                  if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)}
        self.assertIn("_deliver_external", called,
                      "自检必须直接调真实出口（否则绕过不了静音开关）")
        for bad in ("send", "_deliver", "_null_sink", "set_sink"):
            self.assertNotIn(bad, called, "自检不得经被静音的通道：%s" % bad)

    def test_import_time_hook_exists(self):
        self.assertTrue(hasattr(notify, "SELFTEST_AT_IMPORT"),
                        "启动期自检必须在导入时真的跑过一次（否则等于没装）")
        self.assertIn("fired", notify.SELFTEST_AT_IMPORT)
        # 模块层调用（可包在 try/except 里，也可以是 `X = f()` 赋值）——
        # 逐节点走，但**不进入函数体**（进了函数就不是"启动期"了）。
        stack, found = list(self.tree.body), 0
        while stack:
            node = stack.pop()
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda,
                                 ast.ClassDef)):
                continue
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id == "audit_silent_test_mode":
                found += 1
            stack.extend(ast.iter_child_nodes(node))
        self.assertEqual(found, 1, "模块体里必须有且只有一次 audit_silent_test_mode() 调用")


if __name__ == "__main__":
    unittest.main()
