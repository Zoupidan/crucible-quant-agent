"""D-147：DSR 有效 N（结构簇）+ 分层 null 离散度 V 的负/正对照（硬门）。

(a) 负对照：2000 个零 edge 随机符号策略 × 合成 GBM 日收益（T=1095，3 年日频），
    按新口径从台账估 N/V，再逐个过 backtest_lib.deflated_sharpe_ratio，
    假阳性率必须 ≤ 5%（名义 α），且打印实际值。
(b) 正对照：同一框架注入年化 SR 1.5 / 2.0 / 3.0 的策略，报告过门率。
"""
import math
import os
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

AGENT = Path(__file__).resolve().parent.parent / "agent"
sys.path.insert(0, str(AGENT))

import backtest_lib  # noqa: E402
import trials_ledger  # noqa: E402
import dsr_effective  # noqa: E402

T = 1095
ANN = 365.25
N_NULL = 2000
SYMS = ["S%02d" % i for i in range(20)]


def _sharpe(xs):
    m = sum(xs) / len(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
    return m / (sd + 1e-12) * math.sqrt(ANN)


def _gbm(rng, n, vol=0.03):
    return [rng.gauss(0.0, vol) for _ in range(n)]


class _Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._env = mock.patch.dict(os.environ, {"DSR_LEDGER_DIR": self._tmp.name})
        self._env.start()
        trials_ledger.reset()

    def tearDown(self):
        self._env.stop()
        self._tmp.cleanup()


def _run_null(rng):
    """返回 (每个策略的日收益, 台账行)。100 个结构 × 20 标的 = 2000 次试验。"""
    mkt = {s: _gbm(rng, T) for s in SYMS}
    rets, rows = [], []
    for i in range(N_NULL):
        sym = SYMS[i % len(SYMS)]
        struct = i // len(SYMS)
        sig = [rng.choice((-1.0, 1.0)) for _ in range(T)]
        r = [a * b for a, b in zip(sig, mkt[sym])]
        rets.append(r)
        rows.append({"template": "tpl%d" % (struct % 4), "symbol": sym,
                     "tf": "1d", "params": {"s": struct}, "sharpe": _sharpe(r),
                     "trades": 500.0, "years": T / ANN})
    return rets, rows


class TestNegativeControl(_Base):
    def test_null_false_positive_rate_le_alpha(self):
        rng = random.Random(147)
        rets, rows = _run_null(rng)
        trials_ledger.record_results(rows, cycle=1)
        n, v, diag = trials_ledger.derive_dsr_inputs({"tested_count": 0})
        self.assertEqual(diag["n_effective_clusters"], 100, "20 标的同结构 = 1 簇")
        self.assertEqual(n, 2500, "簇数 < 下限 ⇒ 下限真实生效")
        self.assertTrue(diag["n_floor_binding"])
        self.assertEqual(diag["n_trials_legacy"], 2500)
        passed = 0
        for r in rets:
            d = backtest_lib.deflated_sharpe_ratio(_sharpe(r), n, returns=r,
                                                   var_trials=v, ann_factor=ANN)
            passed += d["dsr_pvalue"] <= 0.05
        fpr = passed / len(rets)
        print("\n[D147 negative] N=%d V=%.4f SR0=%.4f V_strata=%.4f | FPR=%.4f (%d/%d)"
              % (n, v, diag["expected_max_sr"], diag["var_strata"], fpr, passed, len(rets)))
        self.assertLessEqual(fpr, 0.05)


class TestPositiveControl(_Base):
    def test_injected_sr_pass_rates(self):
        rng = random.Random(2147)
        _, rows = _run_null(rng)
        trials_ledger.record_results(rows, cycle=1)
        n, v, diag = trials_ledger.derive_dsr_inputs({"tested_count": 0})
        vol = 0.01
        rates = {}
        for sr in (1.5, 2.0, 3.0):
            mu = sr / math.sqrt(ANN) * vol
            k = 0
            reps = 200
            for _ in range(reps):
                r = [rng.gauss(mu, vol) for _ in range(T)]
                d = backtest_lib.deflated_sharpe_ratio(_sharpe(r), n, returns=r,
                                                       var_trials=v, ann_factor=ANN)
                k += d["dsr_pvalue"] <= 0.05
            rates[sr] = k / reps
        print("\n[D147 positive] N=%d V=%.4f SR0=%.4f | pass rate %s"
              % (n, v, diag["expected_max_sr"], rates))
        self.assertGreaterEqual(rates[3.0], rates[2.0])
        self.assertGreaterEqual(rates[2.0], rates[1.5])
        # 过门率是**报告量**（功效），不设人为阈值；只要求单调且 SR=3 可过门（非 0）。
        self.assertGreater(rates[3.0], 0.0, "SR=3 必须存在过门可能（门禁不得 fail-closed）")


class TestStructureCluster(_Base):
    def test_symbol_removed_and_reruns_not_counted(self):
        base = {"template": "t", "tf": "1h", "params": {"a": 1}, "sharpe": 0.3,
                "trades": 10.0, "years": 1.0}
        rows = [dict(base, symbol=s) for s in SYMS]
        trials_ledger.record_results(rows, cycle=1)
        trials_ledger.record_results(rows, cycle=2)       # 重跑
        self.assertEqual(dsr_effective.effective_n(
            dsr_effective._read_window_rows(), dsr_effective._load_clusters()), 1)

    def test_clusters_persist_after_prune(self):
        trials_ledger.record_results(
            [{"template": "t", "tf": "1h", "params": {"a": i}, "symbol": "X",
              "sharpe": 0.1 * i + 0.1, "trades": 5.0, "years": 1.0} for i in range(7)],
            cycle=1)
        os.remove(trials_ledger.ledger_path())            # 模拟裁剪掉全部在库行
        self.assertEqual(len(dsr_effective._load_clusters()), 7)

    def test_stratified_var_removes_between_strata_mean(self):
        rng = random.Random(1)
        rows = []
        for tf, mu in (("5m", -3.0), ("4h", 0.0)):
            rows += [{"template": "t", "tf": tf, "sharpe": rng.gauss(mu, 1.0)}
                     for _ in range(2000)]
        v, n, ns, _ = dsr_effective.stratified_var(rows)
        self.assertEqual(ns, 2)
        self.assertLess(abs(v - 1.0), 0.15, "层间均值差不得进入 V")


if __name__ == "__main__":
    unittest.main()
