"""D-013 董事会呼叫权回归测试：预算/节流/紧急绕过/跨日落盘。

隔离 TRADING_HOME（计数文件落在临时目录），mock send 避免真发 Telegram。
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "trading", "agent") if os.path.exists(os.path.join(ROOT, "trading", "agent")) else os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

from pathlib import Path
import config
import notify

_TMP = tempfile.mkdtemp(prefix="boardtest_")
_STATE_DIR = Path(_TMP) / "state"
_STATE_DIR.mkdir(parents=True, exist_ok=True)
_ORIG_D_STATE = config.D_STATE
config.D_STATE = _STATE_DIR
notify.D_STATE = _STATE_DIR

def tearDownModule():
    config.D_STATE = _ORIG_D_STATE
    shutil.rmtree(_TMP, ignore_errors=True)


def _counters():
    p = _STATE_DIR / "board_calls.json"
    if p.exists():
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return {}


class TestBoardCall(unittest.TestCase):
    def setUp(self):
        config.D_STATE = _STATE_DIR
        notify.D_STATE = _STATE_DIR
        p = _STATE_DIR / "board_calls.json"
        if p.exists():
            p.unlink()

    def test_budget_exhausts_at_3(self):
        with mock.patch.object(notify, "send", return_value=True) as ms:
            r = [notify.board(f"msg{i}", tag=f"t{i}") for i in range(5)]
        self.assertEqual(r, [True, True, True, False, False])
        self.assertEqual(ms.call_count, 3)
        self.assertEqual(_counters()["count"], 3)

    def test_tag_cooldown_6h(self):
        with mock.patch.object(notify, "send", return_value=True) as ms:
            self.assertTrue(notify.board("a", tag="same"))
            self.assertFalse(notify.board("b", tag="same"))     # 同主题节流
            self.assertTrue(notify.board("c", tag="other"))     # 不同主题不受影响
        self.assertEqual(ms.call_count, 2)

    def test_high_bypasses_budget_and_cooldown(self):
        with mock.patch.object(notify, "send", return_value=True) as ms:
            for i in range(3):
                self.assertTrue(notify.board(f"m{i}", tag=f"t{i}"))
            self.assertFalse(notify.board("normal", tag="t0"))  # 预算满
            self.assertTrue(notify.board("URGENT", tag="t0", high=True))  # 紧急绕过
        self.assertEqual(ms.call_count, 4)
        # 紧急呼叫也记账（第4次）
        self.assertEqual(_counters()["count"], 4)

    def test_day_rollover_resets_budget(self):
        with mock.patch.object(notify, "send", return_value=True):
            for i in range(3):
                notify.board(f"m{i}", tag=f"t{i}")
        # 手动把计数文件日期改成昨天
        p = _STATE_DIR / "board_calls.json"
        with open(p, "r", encoding="utf-8") as f:
            c = json.load(f)
        c["date"] = "2000-01-01"
        with open(p, "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False)
        with mock.patch.object(notify, "send", return_value=True) as ms:
            self.assertTrue(notify.board("new day", tag="fresh"))
        self.assertEqual(ms.call_count, 1)
        self.assertEqual(_counters()["count"], 1)

    def test_message_format(self):
        with mock.patch.object(notify, "send", return_value=True) as ms:
            notify.board("内容具体到数字", tag="重大发现")
        text = ms.call_args[0][0]
        self.assertIn("📣 董事会呼叫[重大发现]", text)
        self.assertIn("内容具体到数字", text)


if __name__ == "__main__":
    try:
        unittest.main()
    finally:
        shutil.rmtree(_TMP, ignore_errors=True)
