# -*- coding: utf-8 -*-
"""缺陷 A 机械锁 · 测试模式下 notify **不得**外发（2026-11-02）。

## 事故

2026-11-01 23:29 / 23:37，用户实收 3 条真实 Telegram：
「🚨 宇宙排程重生成失败（闸门7 自愈失效）…/tmp/universe_regen_test_*/nonexistent.json」。
来源是 `tests/test_universe_regen.py` 的"排程缺失"反控用例——它**故意**造失败路径，
而告警链路没有测试隔离 ⇒ 告警真的发出去了。**单独跑该模块**时不加载
`tests/_gate15_guard.py`（全量套件 a00 才装），所以套件级的网兜不住。

## 被锁死的不变量

I1 **默认行为不变**：`DSH_TEST_MODE` / `NOTIFY_SINK` 都不设 ⇒ `send()` 仍走
   桥→直连（旧行为逐字节不变），`delivery_stats()["external_calls"]` 自增。
I2 **测试模式外发计数 = 0**：`DSH_TEST_MODE=1` 或 `NOTIFY_SINK=null` ⇒ 无论调用
   `send()` / `alert_error()` / `board()`，真实外发计数增量恒 0。
I3 **单一出口**：`notify.py` 里 `_send_via_bridge` / `_send_direct` 只在
   `_deliver_external()` 内被调用；`send()` 只经 `_deliver()`（AST 断言）。
I4 **fail-safe**：env 取值认不出 ⇒ 按测试模式处理（不外发）且计数留痕；
   sink 抛异常 ⇒ **不回落真网**。
I5 **可替换 sink**：`notify.set_sink()` 之后 `send()` 不再触网，`reset_sink()` 复原。
"""
import ast
import os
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

_SEQ = [0]


def _uniq(prefix="msg"):
    """唯一正文：避开 send() 的 120s 逐字去重（否则第二次调用根本不进投递层）。"""
    _SEQ[0] += 1
    return "%s-%d-%d" % (prefix, os.getpid(), _SEQ[0])


class _Env(object):
    """临时改/删 env，退出时逐键复原（套件的 DSH_TEST_MODE=1 不会被永久改坏）。"""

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
        self._sink0 = notify._SINK
        td = tempfile.TemporaryDirectory(prefix="notify_iso_")
        self.addCleanup(td.cleanup)
        self._orig_d_state = config.D_STATE
        config.D_STATE = Path(td.name)
        self.addCleanup(setattr, config, "D_STATE", self._orig_d_state)

    def tearDown(self):
        notify.reset_sink()
        notify._SINK = self._sink0
        notify.DELIVERY_STATS.clear()
        notify.DELIVERY_STATS.update(self._stats0)

    def _delta(self, key):
        return notify.delivery_stats()[key] - self._stats0.get(key, 0)

    def _trap(self):
        """两个真实出口换成"踩到就炸"的桩：proof by exception。"""
        return (mock.patch.object(notify, "_send_via_bridge",
                                  side_effect=AssertionError("测试模式不得走桥")),
                mock.patch.object(notify, "_send_direct",
                                  side_effect=AssertionError("测试模式不得直连")))


class TestProductionDefaultUnchanged(_Base):
    """I1：不设任何 env ⇒ 生产行为不变（这是"默认必须不变"的机械证明）。"""

    def test_no_env_goes_through_real_exit(self):
        with _Env(DSH_TEST_MODE=None, NOTIFY_SINK=None, NOTIFY_VIA_BRIDGE=None):
            self.assertFalse(notify.test_mode_active(),
                             "不设任何 env 时不得进入测试模式")
            with mock.patch.object(notify, "_send_direct", return_value=True) as md, \
                    mock.patch.object(notify, "_send_via_bridge", return_value=True) as mb:
                ok = notify.send(_uniq("prod"))
        self.assertTrue(ok, "生产路径发送成功必须回 True")
        self.assertEqual(md.call_count, 1, "不设 env ⇒ 必须走直连出口（旧行为）")
        self.assertEqual(mb.call_count, 0, "NOTIFY_VIA_BRIDGE 未设 ⇒ 不得走桥")
        self.assertEqual(self._delta("external_calls"), 1,
                         "生产路径必须计入真实外发计数（供闸门15 判 0）")

    def test_test_mode_explicitly_off_still_sends(self):
        """对照：`DSH_TEST_MODE=0` 是"已认出的生产取值"，不得被当成测试模式。"""
        with _Env(DSH_TEST_MODE="0", NOTIFY_SINK=None, NOTIFY_VIA_BRIDGE=None):
            self.assertFalse(notify.test_mode_active())
            with mock.patch.object(notify, "_send_direct", return_value=True) as md:
                notify.send(_uniq("off"))
        self.assertEqual(md.call_count, 1)
        self.assertEqual(self._delta("external_calls"), 1)


class TestTestModeNeverEmits(_Base):
    """I2：测试模式外发计数恒 0 —— 事故路径（alert_error）也在内。"""

    def test_send_suppressed_with_zero_external_calls(self):
        with _Env(DSH_TEST_MODE="1", NOTIFY_SINK=None, NOTIFY_VIA_BRIDGE="1"):
            self.assertTrue(notify.test_mode_active())
            p1, p2 = self._trap()
            with p1, p2:
                ok = notify.send(_uniq("t"))
        self.assertTrue(ok, "null sink 视为已投递（不向上游制造失败风暴）")
        self.assertEqual(self._delta("external_calls"), 0, "测试模式必须零外发")
        self.assertEqual(self._delta("suppressed"), 1, "被拦下的消息必须记账")

    def test_alert_error_suppressed_with_zero_external_calls(self):
        """★事故形状：alert_error（universe_regen._fail 的出口）在测试模式下不得外发。"""
        with _Env(DSH_TEST_MODE="1", NOTIFY_SINK=None, NOTIFY_VIA_BRIDGE=None):
            p1, p2 = self._trap()
            with p1, p2:
                notify.alert_error(
                    "🚨 宇宙排程重生成失败（闸门7 自愈失效）\n"
                    "UNIVERSE_MODE=PIT 下宇宙排程缺失（/tmp/universe_regen_test_x/nonexistent.json）")
        self.assertEqual(self._delta("external_calls"), 0, "事故路径必须零外发")
        self.assertGreaterEqual(self._delta("suppressed"), 1)

    def test_notify_sink_null_alone_is_enough(self):
        """`NOTIFY_SINK=null` 是第二个显式开关（不依赖 DSH_TEST_MODE）。"""
        with _Env(DSH_TEST_MODE=None, NOTIFY_SINK="null", NOTIFY_VIA_BRIDGE=None):
            self.assertTrue(notify.test_mode_active())
            p1, p2 = self._trap()
            with p1, p2:
                notify.send(_uniq("sinknull"))
        self.assertEqual(self._delta("external_calls"), 0)


class TestFailSafe(_Base):
    """I4：拿不准就不发；sink 坏了也不回落真网。"""

    def test_ambiguous_test_mode_value_fails_safe(self):
        with _Env(DSH_TEST_MODE="maybe", NOTIFY_SINK=None, NOTIFY_VIA_BRIDGE=None):
            self.assertTrue(notify.test_mode_active(), "认不出的取值必须按测试模式处理")
            p1, p2 = self._trap()
            with p1, p2:
                notify.send(_uniq("ambig"))
        self.assertEqual(self._delta("external_calls"), 0)
        self.assertGreaterEqual(self._delta("ambiguous_env"), 1, "认不出必须留痕计数")

    def test_unknown_sink_name_fails_safe(self):
        with _Env(DSH_TEST_MODE=None, NOTIFY_SINK="telegramm", NOTIFY_VIA_BRIDGE=None):
            self.assertTrue(notify.test_mode_active(), "未知 sink 名必须按测试模式处理")
            p1, p2 = self._trap()
            with p1, p2:
                notify.send(_uniq("badsink"))
        self.assertEqual(self._delta("external_calls"), 0)

    def test_broken_sink_does_not_fall_back_to_network(self):
        def _boom(text, silent=False):
            raise RuntimeError("sink 坏了")

        with _Env(DSH_TEST_MODE=None, NOTIFY_SINK=None, NOTIFY_VIA_BRIDGE=None):
            notify.set_sink(_boom)
            p1, p2 = self._trap()
            with p1, p2:
                ok = notify.send(_uniq("boomsink"))
        self.assertFalse(ok, "sink 异常必须回 False（不许伪造成功）")
        self.assertEqual(self._delta("sink_errors"), 1)
        self.assertEqual(self._delta("external_calls"), 0,
                         "sink 异常**不得**回落真网（否则替换 sink 本身成了新外发缝）")

    def test_sink_must_be_callable(self):
        with _Env(DSH_TEST_MODE=None, NOTIFY_SINK=None, NOTIFY_VIA_BRIDGE=None):
            notify.set_sink("not-callable")
            p1, p2 = self._trap()
            with p1, p2:
                ok = notify.send(_uniq("badcall"))
        self.assertFalse(ok)
        self.assertEqual(self._delta("sink_errors"), 1)
        self.assertEqual(self._delta("external_calls"), 0)


class TestReplaceableSink(_Base):
    """I5：唯一出口可被替换（生产路径用 recorder 替身，证明"可替换"不是空话）。"""

    def test_set_sink_replaces_exit_and_reset_restores(self):
        calls = []

        def _rec(text, silent=False):
            calls.append(text)
            return True

        with _Env(DSH_TEST_MODE=None, NOTIFY_SINK=None, NOTIFY_VIA_BRIDGE=None):
            notify.set_sink(_rec)
            with mock.patch.object(notify, "_send_direct", return_value=True) as md:
                notify.send(_uniq("sink"))
            self.assertEqual(md.call_count, 0, "set_sink 之后不得再碰真实出口")
            self.assertEqual(len(calls), 1)
            self.assertEqual(self._delta("external_calls"), 0)
            notify.reset_sink()
            with mock.patch.object(notify, "_send_direct", return_value=True) as md2:
                notify.send(_uniq("restored"))
            self.assertEqual(md2.call_count, 1, "reset_sink 必须复原默认出口")
        self.assertEqual(self._delta("external_calls"), 1)


class TestSingleExitStructure(unittest.TestCase):
    """I3：源码级钉死"所有外发只经一个出口"。"""

    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(NOTIFY_SRC)

    def test_network_exits_only_called_from_deliver_external(self):
        owners = {}
        for node in ast.walk(self.tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) \
                        and sub.func.id in ("_send_via_bridge", "_send_direct"):
                    owners.setdefault(node.name, set()).add(sub.func.id)
        self.assertEqual(
            set(owners), {"_deliver_external"},
            "真实出口只允许在 _deliver_external() 内被调用；现调用点为 %r" % (owners,))
        self.assertEqual(owners["_deliver_external"],
                         {"_send_via_bridge", "_send_direct"},
                         "_deliver_external 必须同时是桥/直连的唯一调用点")

    def test_send_goes_through_deliver(self):
        send_fn = next(n for n in self.tree.body
                       if isinstance(n, ast.FunctionDef) and n.name == "send")
        called = {sub.func.id for sub in ast.walk(send_fn)
                  if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)}
        self.assertIn("_deliver", called, "send() 必须经唯一出口 _deliver()")
        self.assertNotIn("_send_via_bridge", called, "send() 不得绕过 sink 直调出口")
        self.assertNotIn("_send_direct", called, "send() 不得绕过 sink 直调出口")

    def test_urllib_only_used_inside_the_two_exit_functions(self):
        """任何 HTTP 都只能出现在两个出口函数里（`import urllib` 之外零散用）。"""
        users = set()
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Attribute) and sub.attr in (
                            "urlopen", "Request") and isinstance(sub.value, ast.Attribute) \
                            and sub.value.attr == "request":
                        users.add(node.name)
        self.assertEqual(users, {"_send_via_bridge", "_send_direct"},
                         "HTTP 调用只允许在两个真实出口内；实际=%r" % (users,))

    def test_incident_module_keeps_isolation_wiring(self):
        src = (ROOT / "tests" / "test_universe_regen.py").read_text(encoding="utf-8")
        self.assertIn("DSH_TEST_MODE", src,
                      "test_universe_regen 必须在单独运行时就置测试模式（事故源）")
        self.assertIn("external_calls", src,
                      "test_universe_regen 必须断言真实外发计数为 0（机械锁）")
        self.assertIn("D_STATE", src,
                      "告警节流记账必须指到 temp（不得写生产 state/）")


if __name__ == "__main__":
    unittest.main()
