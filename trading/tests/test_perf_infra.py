"""性能基建测试：数据集分片并行 / 指标 JIT 数值一致 / 指数退避曲线。

第一性原理红线：
- 并行只是执行编排，结果必须与串行逐字节一致（done.json results 语义）
- JIT 只是编译执行，数值必须与纯 Python 实现逐步等价（同运算顺序→逐位一致）
- 退避必须单调翻倍且有上限，总预算由 LLM_TOTAL_BUDGET_S 另行封顶
"""
import os
import random
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import worker  # noqa: E402
import backtest_lib as B  # noqa: E402
import config  # noqa: E402


def _series(n, seed=7):
    rnd = random.Random(seed)
    xs = [100.0]
    for _ in range(n - 1):
        xs.append(xs[-1] * (1.0 + rnd.uniform(-0.01, 0.01)))
    return xs


class TestShardGrouping(unittest.TestCase):
    def test_group_by_symbol_tf_preserve_order(self):
        specs = [
            {"template": "sma_cross", "symbol": "BTCUSDT", "tf": "1h", "params": {}},
            {"template": "ema_cross", "symbol": "ETHUSDT", "tf": "15m", "params": {}},
            {"template": "momentum", "symbol": "BTCUSDT", "tf": "1h", "params": {}},
            {"template": "rotation"},
        ]
        shards = worker.group_shards(specs)
        keys = [k for k, _ in shards]
        self.assertEqual(keys[0], ("BTCUSDT", "1h"))
        self.assertEqual(keys[1], ("ETHUSDT", "15m"))
        self.assertEqual(keys[-1], ("__rotation__",))
        btc = dict(shards)[("BTCUSDT", "1h")]
        self.assertEqual([i for i, _ in btc], [0, 2])   # 同数据集聚拢且 idx 保持

    def test_rotation_isolated(self):
        specs = [{"template": "rotation"}, {"template": "rotation"}]
        shards = worker.group_shards(specs)
        self.assertEqual(len(shards), 1)
        self.assertEqual(len(shards[0][1]), 2)

    def test_parallel_auto_gate(self):
        with mock.patch.object(config, "WORKER_PARALLEL", "auto"), \
             mock.patch.object(config, "WORKER_MAX_PROCS", 20):
            self.assertTrue(worker._parallel_enabled(4))
            self.assertFalse(worker._parallel_enabled(1))
        with mock.patch.object(config, "WORKER_PARALLEL", "off"):
            self.assertFalse(worker._parallel_enabled(8))


class TestJitParity(unittest.TestCase):
    """JIT 与纯 Python 数值必须一致（允许极小浮点容差；算法同序，实际应逐位相等）。"""

    def test_sma_ema_rsi_stdev_parity(self):
        if getattr(B, "_nb", None) is None:
            self.skipTest("numba 不可用（服务器零依赖环境），纯 Python 路径即唯一路径")
        xs = _series(3000)
        n_list = [5, 14, 30, 96]
        import math
        for n in n_list:
            # 关闭 JIT 走纯 Python（临时置空 numba 句柄）
            saved_nb, saved_np = B._nb, B._np
            try:
                B._nb = None
                pure_sma = B.sma(xs, n)
                pure_ema = B.ema(xs, n)
                pure_rsi = B.rsi(xs, n)
                pure_sd = B.stdev_win(xs, n)
            finally:
                B._nb, B._np = saved_nb, saved_np
            jit_sma = B.sma(xs, n)
            jit_ema = B.ema(xs, n)
            jit_rsi = B.rsi(xs, n)
            jit_sd = B.stdev_win(xs, n)
            for name, a, b in (("sma", pure_sma, jit_sma), ("ema", pure_ema, jit_ema),
                               ("rsi", pure_rsi, jit_rsi), ("stdev", pure_sd, jit_sd)):
                self.assertEqual(len(a), len(b), name)
                for i, (va, vb) in enumerate(zip(a, b)):
                    if va is None or vb is None:
                        self.assertIs(va, None) and self.assertIs(vb, None) if va is None and vb is None else self.fail(f"{name}[{i}] None 不对称: {va} vs {vb}")
                    else:
                        self.assertTrue(math.isclose(va, vb, rel_tol=1e-12, abs_tol=1e-12),
                                        f"{name}[{i}] {va} != {vb}")

    def test_small_series_bypass_jit(self):
        if getattr(B, "_nb", None) is None:
            self.skipTest("numba 不可用")
        xs = _series(100)          # < _JIT_MIN_BARS → 走纯 Python
        a = B.sma(xs, 5)
        self.assertEqual(len(a), 100)


class TestBackoffCurve(unittest.TestCase):
    def test_exponential_doubling_with_cap(self):
        import time as _t
        saved_sleep = __import__("llm").time.sleep
        waits = []
        try:
            __import__("llm").time.sleep = lambda s: waits.append(s)
            import llm
            seq = [llm._backoff_sleep(i, rate_limited=True) for i in range(6)]
        finally:
            __import__("llm").time.sleep = saved_sleep
        base = config.LLM_BACKOFF_429_BASE_S
        cap = config.LLM_BACKOFF_CAP_S
        for i in range(1, len(seq)):
            lo_i = min(cap, base * (2 ** i))
            lo_prev = min(cap, base * (2 ** (i - 1)))
            self.assertGreaterEqual(seq[i], lo_prev)          # 不低于上一档下限（翻倍语义）
        self.assertTrue(all(w <= cap * (1 + config.LLM_BACKOFF_JITTER) + 0.01 for w in seq))
        self.assertLess(sum(waits[:3]), sum(waits[3:]))       # 后段明显更长=退让


if __name__ == "__main__":
    unittest.main()
