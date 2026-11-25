"""D-149：self_improve 在 CLI 不可用时走 llm API 通道新建信号文件（离线、临时目录）。"""
import os
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

_AGENT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent")
for _p in (_AGENT, os.path.join(_AGENT, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nodes.self_improve as si  # noqa: E402

GOOD = '''def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):
    n = len(closes)
    w = int((p or {}).get("w", 20))
    out = [0] * n
    for i in range(w, n):
        m = sum(closes[i - w:i]) / w
        if closes[i] > m:
            out[i] = 1
        elif closes[i] < m:
            out[i] = -1
    return out
'''


class TestD149ApiCodegen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "signals_custom")
        self._p = mock.patch.object(si, "SIGNALS_ROOT", self.root)
        self._p.start()
        del si._CREATED_FILES[:]

    def tearDown(self):
        self._p.stop()
        del si._CREATED_FILES[:]
        self.tmp.cleanup()

    def test_mock_llm_writes_valid_aux_signal(self):
        resp = {"tool": "write_signal", "reason": "假设H1",
                "files": [{"path": "signals_custom/d149_mean_cross.py", "content": GOOD}]}
        with mock.patch.object(si, "_chat_tool_json", return_value=resp):
            out = si._agent_edit_via_llm("实现假设")
        fp = os.path.join(self.root, "d149_mean_cross.py")
        self.assertIn("signals_custom/d149_mean_cross.py", out)
        self.assertTrue(os.path.isfile(fp))
        import signal_sandbox
        with open(fp, encoding="utf-8") as f:
            signal_sandbox.compile_signal(f.read())
        self.assertEqual(si._CREATED_FILES, [fp])

    def test_reject_bad_paths(self):
        for path in ("llm.py", "ocexec.py", "signals_custom/../llm.py", "../x.py",
                     "nodes/self_improve.py", "/etc/x.py", "signals_custom/Bad-Name.py",
                     "signals_custom/sub/x_y.py"):
            applied, errs = si._apply_signal_files([{"path": path, "content": GOOD}])
            self.assertEqual(applied, [], path)
            self.assertTrue(errs, path)
        self.assertFalse(os.path.exists(self.root) and os.listdir(self.root))

    def test_reject_sandbox_violations(self):
        bad_import = "import os\n" + GOOD
        seven = GOOD.replace(", aux=None", "")
        for code in (bad_import, seven):
            applied, errs = si._apply_signal_files(
                [{"path": "signals_custom/d149_bad.py", "content": code}])
            self.assertEqual(applied, [])
            self.assertTrue(errs)

    def test_no_overwrite_and_cleanup(self):
        f = [{"path": "signals_custom/d149_once.py", "content": GOOD}]
        self.assertEqual(si._apply_signal_files(f)[0], ["signals_custom/d149_once.py"])
        self.assertEqual(si._apply_signal_files(f)[0], [])
        self.assertEqual(si._remove_created(list(si._CREATED_FILES)), [])
        self.assertFalse(os.path.exists(os.path.join(self.root, "d149_once.py")))

    def test_cli_missing_disables_oc_without_budget(self):
        import llm
        fake_oc = types.SimpleNamespace(OC_BIN=os.path.join(self.tmp.name, "no_opencode"))
        with mock.patch.dict(sys.modules, {"ocexec": fake_oc}), \
                mock.patch.object(llm, "OC_ENABLED", True), \
                mock.patch.object(si, "_CLI_PROBE", None):
            t0 = time.time()
            with self.assertLogs("self_improve", level="WARNING") as cm:
                r = si.probe_cli()
            self.assertFalse(r["ok"])
            self.assertIn("fail_reason", "".join(cm.output))
            self.assertFalse(llm.OC_ENABLED)
            self.assertIs(si.probe_cli(), r)  # 缓存
            self.assertLess(time.time() - t0, 5.0)


if __name__ == "__main__":
    unittest.main()
