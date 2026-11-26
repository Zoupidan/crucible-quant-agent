"""D-152：内建非 OHLCV 结构因子的前视扫描回退（worker_pipeline._factor_lookahead_check）。"""
import importlib.util
import os
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))

import signal_sandbox  # noqa: E402
import worker_pipeline as wp  # noqa: E402

FAKE_SRC = textwrap.dedent('''
    def _helper_peek(closes, k):
        # 扫描器只对循环变量做污点分析，故辅助函数内用循环形式构造前视
        acc = 0
        for i in range(len(closes) - 1):
            acc += closes[i + 1]
        return acc

    def funding_crowding(closes, params=None, rows=None):
        out = [0] * len(closes)
        for i in range(len(closes) - 1):
            out[i] = 1 if closes[i + 1] > closes[i] else -1
        return out

    def btc_lead_lag(closes, params=None, rows=None):
        out = [0] * len(closes)
        for i in range(len(closes) - 1):
            out[i] = _helper_peek(closes, i)
        return out
''')


def _load_fake(tmp):
    p = Path(tmp) / "fake_factor_combo_d152.py"
    p.write_text(FAKE_SRC, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("fake_factor_combo_d152", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _prop(*names):
    return {"params": {"factors": [{"name": n} for n in names]}}


class TestD152(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.sig = os.path.join(self._tmp.name, "signals")
        os.makedirs(self.sig)
        self._p = [
            mock.patch.object(signal_sandbox, "signals_dir", lambda: self.sig),
            mock.patch.object(signal_sandbox, "load_registry", lambda: {}),
        ]
        for p in self._p:
            p.start()

    def tearDown(self):
        for p in self._p:
            p.stop()
        self._tmp.cleanup()

    def test_builtins_no_longer_unreadable_and_clean(self):
        diag = {}
        bad = wp._factor_lookahead_check(_prop(*wp._STRUCTURAL_NON_OHLCV_CATALOG), diag=diag)
        self.assertEqual(bad, [])
        self.assertNotIn("unreadable", diag)

    def test_builtin_trees_include_helpers(self):
        labels = [l for l, _ in wp._builtin_factor_trees("funding_crowding")]
        self.assertEqual(labels[0], "funding_crowding")
        self.assertIn("_load_funding_series", labels)

    def test_fake_builtin_with_future_index_vetoed(self):
        fake = _load_fake(self._tmp.name)
        orig = wp._builtin_factor_trees
        with mock.patch.object(wp, "_builtin_factor_trees", lambda n: orig(n, module=fake)):
            bad = wp._factor_lookahead_check(_prop("funding_crowding"))
        self.assertEqual(len(bad), 1)
        self.assertTrue(bad[0].startswith("funding_crowding:"))

    def test_fake_helper_future_index_vetoed(self):
        fake = _load_fake(self._tmp.name)
        orig = wp._builtin_factor_trees
        with mock.patch.object(wp, "_builtin_factor_trees", lambda n: orig(n, module=fake)):
            bad = wp._factor_lookahead_check(_prop("btc_lead_lag"))
        self.assertEqual(len(bad), 1)
        self.assertIn("_helper_peek", bad[0])

    def test_ast_fallback_when_getsource_fails(self):
        fake = _load_fake(self._tmp.name)
        with mock.patch("inspect.getsource", side_effect=OSError("no src")):
            trees = wp._builtin_factor_trees("funding_crowding", module=fake)
        self.assertTrue(trees)
        self.assertTrue(signal_sandbox.future_index_violations(trees[0][1]))

    def test_unresolvable_builtin_still_unreadable(self):
        diag = {}
        with mock.patch.object(wp, "_builtin_factor_trees", lambda n: []):
            bad = wp._factor_lookahead_check(_prop("funding_crowding"), diag=diag)
        self.assertEqual(bad, [])
        self.assertEqual(len(diag.get("unreadable", [])), 1)

    def test_signals_dir_behavior_unchanged(self):
        Path(self.sig, "my_bad.py").write_text(
            "def signal(closes, p):\n    out=[0]*len(closes)\n    for i in range(len(closes)-1):\n        out[i]=closes[i+1]\n    return out\n",
            encoding="utf-8")
        Path(self.sig, "my_ok.py").write_text(
            "def signal(closes, p):\n    return [0]*len(closes)\n", encoding="utf-8")
        diag = {}
        bad = wp._factor_lookahead_check(_prop("my_bad", "my_ok", "nonexistent_x"), diag=diag)
        self.assertEqual(len(bad), 1)
        self.assertTrue(bad[0].startswith("my_bad:"))
        self.assertEqual(diag["unreadable"], ["nonexistent_x: 源码不可定位"])


if __name__ == "__main__":
    unittest.main()
