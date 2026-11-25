"""D-148 回归：任何测试上下文里 notify 真实外发次数恒为 0（fail-closed）。

事故（2026-11-26 06:12–06:16）：单独跑 test_relax_ladder.py 时不加载 _gate15_guard，
`mark_exhausted → _notify_terminal → board(high=True) → send → _deliver →
_deliver_external → _send_direct → urlopen` 用 agent.env 凭据真发 Telegram 5 条。
根因：`_deliver()` 只认显式 env（DSH_TEST_MODE/NOTIFY_SINK），从不看 pytest/unittest
运行标记。修复：`_send_via_bridge/_send_direct` 本体触网前自查 `_test_runner_marker()`。

本文件**故意不 import _gate15_guard**（复刻事故场景），并把 urlopen / socket 换成计数器。
断言的是最底层 `urllib.request.urlopen` 与 socket 调用次数 = 0。
"""
import os
import socket
import sys
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

_AGENT = Path(__file__).resolve().parent.parent / "agent"
if str(_AGENT) not in sys.path:
    sys.path.insert(0, str(_AGENT))

import notify  # noqa: E402
import relax_ladder as R  # noqa: E402


class TestD148NoRealNotify(unittest.TestCase):
    def setUp(self):
        self.net = []

        def _urlopen(req, *a, **k):
            self.net.append(("urlopen", getattr(req, "full_url", str(req))[:30]))
            raise OSError("d148-counter")

        def _connect(sock, addr):
            self.net.append(("connect", str(addr)))
            raise OSError("d148-counter")

        def _create(addr, *a, **k):
            self.net.append(("create_connection", str(addr)))
            raise OSError("d148-counter")

        # 复刻事故：不设任何测试 env，凭据存在，走桥也开着
        env = {k: v for k, v in os.environ.items()
               if k not in ("DSH_TEST_MODE", "NOTIFY_SINK", "PYTEST_CURRENT_TEST", "DSH_ENV")}
        env.update(TG_BOT_TOKEN="x", TG_CHAT_ID="y", NOTIFY_VIA_BRIDGE="1")
        self._ps = [
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(urllib.request, "urlopen", _urlopen),
            mock.patch.object(socket.socket, "connect", _connect),
            mock.patch.object(socket, "create_connection", _create),
            mock.patch.object(notify.time, "sleep", lambda s: None),
            # 绕开去重/预算/落盘，只测出口
            mock.patch.object(notify, "_dedup_should_send", lambda t: True),
            mock.patch.object(notify, "_board_counters",
                              lambda: {"count": 0, "tags": {}, "carryover": {}}),
            mock.patch.object(notify, "_save_board_counters", lambda c: None),
        ]
        # D-148b 根因：全量下 _gate15_guard 已把两个真实出口换成记录器 ⇒ 本文件测到的是
        # 记录器（REAL_NET_BLOCKED 不涨、反控不走 urlopen），且污染 NETWORK_CALLS 让 test_zz 红。
        # 修：同进程装过 guard 时，用例期间临时还原真实出口（urlopen/socket 已被计数器替换，不会触网）。
        # 本文件故意清掉 DSH_TEST_MODE ⇒ _deliver 会走 _deliver_external 并把
        # external_calls +1（随后被硬闸拦下）；这是本用例的刻意场景，用例结束还原记账，
        # 防止污染 test_zz 的套件级“外发计数=0”判据。
        self._ps.append(mock.patch.dict(notify.DELIVERY_STATS))
        g = sys.modules.get("_gate15_guard")
        for n in ("_send_via_bridge", "_send_direct"):
            real = (getattr(g, "ORIGINALS", {}) or {}).get(n) if g else None
            if real is not None:
                self._ps.append(mock.patch.object(notify, n, real))
        for p in self._ps:
            p.start()
        notify.reset_sink()
        self.blocked0 = len(notify.REAL_NET_BLOCKED)

    def tearDown(self):
        for p in reversed(self._ps):
            p.stop()

    def _assert_zero(self):
        self.assertEqual(self.net, [], "测试上下文出现真实外发: %r" % self.net)

    def test_marker_detected(self):
        self.assertIsNotNone(notify._test_runner_marker())

    def test_board_high_zero(self):
        notify.board("d148 high", tag="d148", high=True)
        self._assert_zero()
        self.assertGreater(len(notify.REAL_NET_BLOCKED), self.blocked0)

    def test_send_zero(self):
        notify.send("d148 send")
        self._assert_zero()

    def test_alert_error_zero(self):
        notify.alert_error("d148 alert")
        self._assert_zero()

    def test_real_exits_called_directly_zero(self):
        """绕过 _deliver（如自检路径）直调最底层出口也不能触网。"""
        self.assertFalse(notify._send_direct("d148 direct"))
        self.assertFalse(notify._send_via_bridge("d148 bridge"))
        notify._deliver_external("d148 ext", False)
        self._assert_zero()

    def test_mark_exhausted_first_terminal_zero(self):
        st = {"level": 5, "terminal": False, "history": []}
        with mock.patch.object(R, "_notify_terminal", wraps=R._notify_terminal) as nt:
            try:
                R.mark_exhausted(st, "5 级走完仍无解", 500)
            except Exception as e:  # noqa: BLE001
                self.skipTest("mark_exhausted 前置不满足: %s" % e)
        self.assertTrue(nt.called, "首次进入终态必须尝试通知（否则本用例无鉴别力）")
        self._assert_zero()

    def test_negative_control_prod_context_would_send(self):
        """反控：去掉测试标记 ⇒ 底层确实会走 urlopen（证明计数器有鉴别力）。"""
        with mock.patch.object(notify, "_test_runner_marker", lambda: None):
            notify._send_direct("d148 ctrl")
        self.assertTrue(any(k == "urlopen" for k, _ in self.net))


if __name__ == "__main__":
    unittest.main()
