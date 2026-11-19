"""D-012 信号插件机制回归测试。

覆盖：
  - 沙箱拦截：import/文件/反射/危险内建，全部在编译期被拒
  - 输出契约：长度/值域校验
  - 因果双算门：全序列统计的未来函数必须被拒；增量因果信号必须通过
  - 性能预算：病态慢信号被拒
  - 注册表回环：版本化、params 泛化（normalize/param_distance/neighborhood schema 驱动）
  - 端到端：自定义信号经 backtest_lib.run_backtest 全链路回测（合成行情）
"""
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

_TMP = None
_ORIG_SIGNALS_DIR = None


def setUpModule():
    global _TMP, _ORIG_SIGNALS_DIR
    _ORIG_SIGNALS_DIR = os.environ.get("SIGNALS_DIR")
    _TMP = tempfile.mkdtemp(prefix="sigtest_")
    os.environ["SIGNALS_DIR"] = _TMP


def tearDownModule():
    global _TMP, _ORIG_SIGNALS_DIR
    if _ORIG_SIGNALS_DIR is None:
        os.environ.pop("SIGNALS_DIR", None)
    else:
        os.environ["SIGNALS_DIR"] = _ORIG_SIGNALS_DIR
    if _TMP and os.path.exists(_TMP):
        shutil.rmtree(_TMP, ignore_errors=True)


import signal_sandbox  # noqa: E402
import params          # noqa: E402

GOOD_CAUSAL = """def signal(closes, highs, lows, volumes, p):
    n = int(p['up_bars']); thr = float(p['min_gain'])
    out = [0]*len(closes)
    for i in range(n, len(closes)):
        gain = closes[i]/closes[i-n] - 1.0
        out[i] = 1 if gain > thr else (-1 if gain < -thr else 0)
    return out
"""

LOOKAHEAD = """def signal(closes, highs, lows, volumes, p):
    avg = sum(closes)/len(closes)
    thr = float(p['thr'])
    out = [0]*len(closes)
    for i in range(len(closes)):
        out[i] = 1 if closes[i] > avg*thr else 0
    return out
"""

SCHEMA = [{"name": "up_bars", "default": 3, "low": 2, "high": 10, "is_int": True},
          {"name": "min_gain", "default": 0.02, "low": 0.001, "high": 0.2, "is_int": False}]


class TestSandboxBlocking(unittest.TestCase):
    def test_import_blocked(self):
        with self.assertRaises(ValueError):
            signal_sandbox.compile_signal("import os\ndef signal(closes,highs,lows,volumes,p):\n    return [0]*len(closes)")

    def test_open_blocked(self):
        with self.assertRaises(ValueError):
            signal_sandbox.compile_signal("def signal(closes,highs,lows,volumes,p):\n    open('/etc/passwd')\n    return [0]*len(closes)")

    def test_reflection_blocked(self):
        with self.assertRaises(ValueError):
            signal_sandbox.compile_signal("def signal(closes,highs,lows,volumes,p):\n    x = (1).__class__\n    return [0]*len(closes)")

    def test_missing_signal_fn(self):
        with self.assertRaises(ValueError):
            signal_sandbox.compile_signal("def not_signal(closes):\n    return []")


class TestGates(unittest.TestCase):
    def test_lookahead_rejected_by_causality(self):
        entry, why = signal_sandbox.register(
            "lookahead_demo", LOOKAHEAD,
            [{"name": "thr", "default": 1.0, "low": 0.9, "high": 1.1, "is_int": False}])
        self.assertIsNone(entry)
        self.assertIn("因果", why)

    def test_causal_signal_registers(self):
        entry, key = signal_sandbox.register("upbar_momo", GOOD_CAUSAL, SCHEMA)
        self.assertIsNotNone(entry)
        self.assertEqual(key, "upbar_momo_v1")
        self.assertEqual(entry["gate"]["causality_match"], 1.0)

    def test_version_bump(self):
        for _ in range(2):
            signal_sandbox.register("upbar_momo", GOOD_CAUSAL, SCHEMA)
        self.assertTrue(signal_sandbox.known("upbar_momo_v3"))

    def test_perf_budget_rejects_pathological(self):
        slow = ("def signal(closes, highs, lows, volumes, p):\n"
                "    out=[0]*len(closes)\n"
                "    for i in range(len(closes)):\n"
                "        s=0.0\n"
                "        for j in range(220):\n"
                "            s += closes[i-j] if i-j>=0 else closes[0]\n"
                "        out[i] = 1 if s > closes[i]*220 else 0\n"
                "    return out\n")
        entry, why = signal_sandbox.register("slow_demo", slow,
                                             [{"name": "x", "default": 1, "low": 1, "high": 2, "is_int": True}])
        # 220 次内层/bar 在 2 万根上 >> 预算外推值；若机器极快未超预算，跳过断言
        if entry is None:
            self.assertIn("性能", why)
        else:
            self.skipTest("机器过快，慢信号未触发预算")


class TestParamsGeneralization(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entry, cls.key = signal_sandbox.register("gen_demo", GOOD_CAUSAL, SCHEMA)

    def test_normalize_clamps_by_schema(self):
        p = params.normalize(self.key, {"up_bars": 99, "min_gain": 5.0})
        self.assertEqual(p["up_bars"], 10)      # clamp 到 high
        self.assertEqual(p["min_gain"], 0.2)
        self.assertIn("up_bars", p)

    def test_param_distance_uses_schema_spans(self):
        d = params.param_distance(self.key, {"up_bars": 2, "min_gain": 0.001},
                                  {"up_bars": 10, "min_gain": 0.2})
        self.assertGreater(d, 0.5)

    def test_neighborhood_generates_variants(self):
        neigh = params.neighborhood(self.key, {"up_bars": 3, "min_gain": 0.02})
        self.assertGreater(len(neigh), 1)

    def test_unknown_template_safe(self):
        self.assertEqual(params.normalize("nope_unknown", {"a": 1}), {})
        self.assertEqual(params.neighborhood("nope_unknown", {}), [])
        self.assertEqual(params.mutate("nope_unknown", {}), [])


class TestEndToEndBacktest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entry, cls.key = signal_sandbox.register("e2e_demo", GOOD_CAUSAL, SCHEMA)

    def _rows(self, n=4000):
        base = datetime(2024, 1, 1)
        rows, px = [], 100.0
        seed = 12345
        for i in range(n):
            seed = (seed * 48271) % 0x7FFFFFFF
            r1 = seed / 0x7FFFFFFF
            seed = (seed * 48271) % 0x7FFFFFFF
            r2 = seed / 0x7FFFFFFF
            drift = 0.0004 if (i // 400) % 2 == 0 else -0.0004
            px *= (1.0 + drift + (r1 - 0.5) * 0.02)
            rows.append({"ts": (base + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M:%S"),
                         "open": px * 0.999, "high": px * 1.005, "low": px * 0.995,
                         "close": px, "volume": 1000 + r2 * 500})
        return rows

    def test_custom_signal_backtests(self):
        import backtest_lib
        rows = self._rows()
        spec = {"template": self.key, "symbol": "BTCUSDT", "tf": "1h",
                "params": params.normalize(self.key, {"up_bars": 3, "min_gain": 0.01})}
        m = backtest_lib.run_backtest(rows, spec, mode="search")
        self.assertIn("sharpe", m)
        self.assertIn("profit_factor", m)
        self.assertGreater(m.get("trades", 0), 0, "合成趋势行情上该信号应有交易")

    def test_unknown_template_raises_like_menu(self):
        import backtest_lib
        rows = self._rows(200)
        spec = {"template": "ghost_unknown", "symbol": "X", "tf": "1h", "params": {}}
        with self.assertRaises(KeyError):
            backtest_lib.run_backtest(rows, spec, mode="search")


if __name__ == "__main__":
    unittest.main()
