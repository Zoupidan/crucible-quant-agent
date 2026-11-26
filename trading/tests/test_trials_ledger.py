"""DSR 门禁治本修复的回归测试：试验台账 + 实测 N / var_trials + fail-loud 护栏。

修复背景见 agent/trials_ledger.py 与 agent/nodes/evolve.py 门禁 5 的注释：
  * 旧实现 `var_trials=0.5` 是与数据无关的硬编码常数（DSR 的 SR0 ∝ sqrt(var_trials)，
    该参数是一阶控制量）；
  * 旧实现 `n_trials=max(state.tested_count, 1)` 无下限 → state.json 丢失即静默退化为
    N=1，门禁变空操作（fail-open）。

三条必备回归（对应任务要求 a/b/c）：
  a. test_ledger_records_every_trial_with_metrics
  b. test_var_trials_derived_from_ledger_not_constant
  c. test_missing_ledger_does_not_silently_yield_n1
"""
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "trading" / "agent"
if not AGENT.exists():
    AGENT = ROOT / "agent"

sys.path.insert(0, str(AGENT))
sys.path.insert(0, str(AGENT / "nodes"))

import backtest_lib  # noqa: E402
import config  # noqa: E402
import trials_ledger  # noqa: E402


def _res(sharpe, tf="5m", tpl="sma_cross", sym="BTCUSDT", **extra):
    r = {"template": tpl, "symbol": sym, "tf": tf, "sharpe": sharpe,
         "trades": 300, "years": 3.25, "ppy": 105192.0}
    r.update(extra)
    return r


class _LedgerTestBase(unittest.TestCase):
    """每个测试用独立临时台账目录，绝不触碰真实 evolution/。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._env = mock.patch.dict(os.environ, {"DSR_LEDGER_DIR": self._tmp.name})
        self._env.start()
        trials_ledger.reset()

    def tearDown(self):
        try:
            trials_ledger.reset()
        finally:
            self._env.stop()
            self._tmp.cleanup()


# --------------------------------------------------------------- (a) 台账记录
class TestLedgerRecording(_LedgerTestBase):
    def test_ledger_records_every_trial_with_metrics(self):
        """(a) 台账记录生效：凡算出绩效指标的候选一律入库，失败条目不计入。"""
        batch = [
            _res(1.0, params={"i": 1}), _res(-2.0, params={"i": 2}),
            _res(3.5, params={"i": 3}),                            # 3 条有效
            {"template": "x", "symbol": "BTCUSDT", "tf": "5m", "error": "boom"},
            {"template": "y", "symbol": "BTCUSDT", "tf": "5m"},      # 无 sharpe
            {"template": "z", "symbol": "BTCUSDT", "tf": "5m", "sharpe": None},
        ]
        summary = trials_ledger.record_results(batch, cycle=42)
        self.assertEqual(summary["recorded"], 3, "只应登记产出有效 sharpe 的候选")
        self.assertEqual(summary["n_total"], 3)

        with open(trials_ledger.ledger_path(), encoding="utf-8") as f:
            lines = [json.loads(x) for x in f if x.strip()]
        self.assertEqual(len(lines), 3)
        for row in lines:
            for f in ("cycle", "stage", "key", "template", "symbol", "tf", "sharpe",
                      "trades", "years", "ppy", "discarded", "discard_reason",
                      "ts"):   # D-124：台账行必须有时间列，否则"近 N 天"不可答
                self.assertIn(f, row, f"台账行缺少字段 {f}")
        self.assertEqual(lines[0]["cycle"], 42)
        self.assertEqual(lines[0]["key"], trials_ledger.key_of(batch[0]))
        self.assertEqual([r["sharpe"] for r in lines], [1.0, -2.0, 3.5])

    def test_ledger_includes_candidates_later_discarded_by_pregate(self):
        """file-drawer 修补：被性能型 pre-gate 丢弃者已在 backtest 节点入库。"""
        batch = [_res(8.0, tpl="factor_combo", params={"i": 1}),
                 _res(0.1, tpl="factor_combo", params={"i": 2}),
                 _res(-5.0, tpl="sma_cross", params={"i": 3})]
        # 模拟 challenge/optimize 的 TPY>=120 & E>=+0.15R 性能型前置门禁
        kept = [r for r in batch if r["sharpe"] >= 0.2]
        self.assertEqual(len(kept), 1, "前置门禁确实丢弃了 2 条")
        trials_ledger.record_results(batch, cycle=7)
        self.assertEqual(trials_ledger.aggregate()["n"], 3,
                         "被丢弃的候选必须仍在 N 内（否则低估过拟合）")

    def test_welford_matches_batch_statistics(self):
        """Welford 在线聚合必须与批量统计一致（台账可裁剪的前提）。"""
        xs = [((i * 37) % 211) - 105.0 for i in range(1500)]
        trials_ledger.record_results(
            [_res(x, params={"i": i}) for i, x in enumerate(xs)], cycle=1)
        agg = trials_ledger.aggregate()
        mean = sum(xs) / len(xs)
        var = sum((x - mean) ** 2 for x in xs) / (len(xs) - 1)
        self.assertEqual(agg["n"], len(xs))
        self.assertAlmostEqual(agg["mean"], mean, places=9)
        self.assertAlmostEqual(agg["var_raw"], var, places=6)
        self.assertAlmostEqual(agg["min"], min(xs))
        self.assertAlmostEqual(agg["max"], max(xs))

    def test_pruning_preserves_n_and_variance(self):
        """裁剪台账不得丢失聚合量 N 与 V（只留 Welford 标量 + 保留样本）。"""
        xs = [((i * 13) % 97) - 48.0 for i in range(600)]
        trials_ledger.record_results(
            [_res(x, params={"i": i}) for i, x in enumerate(xs)], cycle=1)
        before = trials_ledger.aggregate()
        with mock.patch.object(config, "DSR_LEDGER_MAX_RECORDS", 100), \
             mock.patch.object(config, "DSR_LEDGER_RETAIN_RECORDS", 50):
            trials_ledger.record_results([_res(1.0)], cycle=2)   # 触发裁剪
        after = trials_ledger.aggregate()
        with open(trials_ledger.ledger_path(), encoding="utf-8") as f:
            nlines = sum(1 for x in f if x.strip())
        self.assertLessEqual(nlines, 51, "台账本体必须被裁剪到保留样本量")
        self.assertGreater(after["n_pruned"], 0, "必须记录被裁剪条数")
        self.assertEqual(after["n"], before["n"] + 1, "N 不得因裁剪而丢失")
        self.assertAlmostEqual(after["mean"], (before["mean"] * before["n"] + 1.0) / after["n"],
                               places=9, msg="mean 不得因裁剪而丢失")

    def test_discard_annotation_is_append_only(self):
        """丢弃标注只追加，不改写已落盘的试验记录。"""
        trials_ledger.record_results([_res(2.0)], cycle=5)
        with open(trials_ledger.ledger_path(), encoding="utf-8") as f:
            first = f.read()
        self.assertTrue(trials_ledger.record_discard(5, "k@S@5m", "DSR未过"))
        with open(trials_ledger.ledger_path(), encoding="utf-8") as f:
            self.assertEqual(f.read(), first)
        with open(trials_ledger.discards_path(), encoding="utf-8") as f:
            rows = [json.loads(x) for x in f if x.strip()]
        self.assertEqual(len(rows), 1)
        self.assertIn("DSR未过", rows[0]["reason"])

    def test_batch_internal_duplicates_deduped_with_count(self):
        """(自进化 2026-09-19 增强的回归) 批次内 (cycle,key,stage,source) 完全相同
        的重复登记必须幂等去重并计入 duplicate_count——断点续跑/重试不得虚增 N。"""
        dup = _res(1.0, params={"fast": 10, "slow": 30})
        summary = trials_ledger.record_results([dup, dict(dup), dict(dup)], cycle=9)
        self.assertEqual(summary["recorded"], 1, "批次内重复必须幂等去重")
        self.assertEqual(trials_ledger.aggregate()["n"], 1)
        self.assertEqual(trials_ledger.aggregate()["duplicate_count"], 2)
        # 跨批次同 cycle 同 key 同样去重（历史 _seen 从台账文件加载）
        summary2 = trials_ledger.record_results([dict(dup)], cycle=9)
        self.assertEqual(summary2["recorded"], 0, "已入账试验不得重复记账")
        self.assertEqual(trials_ledger.aggregate()["n"], 1)
        self.assertEqual(trials_ledger.aggregate()["duplicate_count"], 3)
        # 不同 cycle 是新一轮观测，不得被去重
        summary3 = trials_ledger.record_results([dict(dup)], cycle=10)
        self.assertEqual(summary3["recorded"], 1)
        self.assertEqual(trials_ledger.aggregate()["n"], 2)

    def test_same_template_different_params_not_deduped(self):
        """(2026-09-21 口径修复的回归) 同模板同标的同周期但 params 不同的试验是
        **不同试验**，不得互相去重——否则参数扫描（如 sma_cross ×18 场景）整批只剩
        1 条，台账 N 与 var_trials 样本多样性被低估，DSR 门禁输入失真。"""
        batch = [_res(1.0 + 0.1 * i, params={"fast": 5 + i, "slow": 30})
                 for i in range(10)]
        summary = trials_ledger.record_results(batch, cycle=9)
        self.assertEqual(summary["recorded"], 10,
                         "params 不同 = 不同试验，必须全部入账（key_of 含 params 段）")
        self.assertEqual(trials_ledger.aggregate()["n"], 10)
        self.assertEqual(trials_ledger.aggregate()["duplicate_count"], 0)


# --------------------------------------------- (b) var_trials 由台账测量而非常数
class TestVarTrialsDerived(_LedgerTestBase):
    def test_var_trials_derived_from_ledger_not_constant(self):
        """(b) var_trials 必须来自台账测量，且随数据变化——不是任何常数。"""
        # D-155c：本测试的"等于台账稳健估计值"是 D-147 口径契约 ⇒ 钉在 legacy；
        # denoised 口径（V = MAD² − Lo 噪声）由 test_d155c_dsr_denoise 覆盖。
        from unittest import mock
        _env = mock.patch.dict("os.environ", {"DSR_V_MODE": "legacy"})
        _env.start()
        self.addCleanup(_env.stop)
        # 低离散样本
        trials_ledger.record_results(
            [_res(1.0 + 0.01 * i, params={"i": i}) for i in range(300)], cycle=1)
        _, v_low, d_low = trials_ledger.derive_dsr_inputs({"tested_count": 10})
        agg_low = trials_ledger.aggregate()

        # 高离散样本（独立台账）。注意：幅度必须落在经济可实现上限以内，
        # 否则会正确触发 var_trials 上限护栏（那不是本测试要验证的）。
        trials_ledger.reset()
        trials_ledger.record_results(
            [_res((-1) ** i * (i % 6) * 0.4, params={"i": i}) for i in range(300)],
            cycle=1)
        _, v_high, d_high = trials_ledger.derive_dsr_inputs({"tested_count": 10})
        agg_high = trials_ledger.aggregate()

        self.assertNotAlmostEqual(v_low, v_high, places=3,
                                  msg="var_trials 必须随台账数据变化（常数即回归缺陷）")
        # 主路径 = 稳健估计（剔退化 + MAD）；winsor 降为诊断量（对抗审查 2026-09-12）
        self.assertEqual(d_low["var_source"], "ledger_robust_mad")
        self.assertEqual(d_high["var_source"], "ledger_robust_mad")
        self.assertAlmostEqual(v_low, agg_low["var_robust"], places=6,
                               msg="var_trials 必须等于台账稳健估计值")
        self.assertAlmostEqual(v_high, agg_high["var_robust"], places=6,
                               msg="var_trials 必须等于台账稳健估计值")
        # 明确不等于任何候选常数
        for const in (0.5, 1.0, 18.0, 20.853):
            self.assertNotAlmostEqual(v_high, const, places=3)

    def test_winsorisation_bounds_outliers(self):
        """winsor(1,99) 必须把极端离群压回分位点（选择理由见模块 docstring）。"""
        xs = [0.0] * 500 + [-5000.0, 5000.0]        # 两个极端离群
        trials_ledger.record_results(
            [_res(x, params={"i": i}) for i, x in enumerate(xs)], cycle=1)
        agg = trials_ledger.aggregate()
        self.assertGreater(agg["var_raw"], 1000.0, "原始方差被离群主导")
        self.assertLess(agg["var_winsor"], agg["var_raw"], "winsor 必须收缩离群影响")
        self.assertAlmostEqual(agg["winsor_lo"], 0.0, places=6)
        self.assertAlmostEqual(agg["winsor_hi"], 0.0, places=6)

    def test_robust_var_excludes_degenerate_zero_trade(self):
        """(对抗审查 2026-09-12) 退化记录（sharpe=0.0，未成交）不得污染 var_trials。

        构造：200 条正常 + 2 条退化（sharpe=0.0）。若退化被计入，会把方差
        向均值收缩；剔除后才是诚实的"策略离散度"估计。
        """
        trials_ledger.record_results(
            [_res(1.0 + 0.01 * (i % 40), params={"i": i}) for i in range(200)] +
            [_res(0.0, params={"i": 201}), _res(0.0, params={"i": 202})], cycle=1)
        agg = trials_ledger.aggregate()
        self.assertEqual(agg["n"], 202, "N 计数保留退化记录（被评估过）")
        self.assertEqual(agg["n_nonzero"], 200, "V 估计剔除退化记录")
        self.assertIsNotNone(agg["var_robust"])
        self.assertGreater(agg["var_robust"], 0.0)

    def test_robust_var_resists_single_outlier(self):
        """(对抗审查 2026-09-12) 单一极端离群不得主导 var_trials。

        实锤（生产 n=17）：var_winsor=118.5 由单条 1m 样本 -52.148 主导。
        关键点：winsor(1,99) 在**小样本**下几乎失效（p1≈min、p99≈max），
        而 MAD 稳健尺度在任何 n 下都有效。故此处**复现小样本**场景验证。
        """
        # 复现生产量级：16 条正常（sharpe ∈ [-1.5, 1.5]）+ 1 条极端 -52.148
        trials_ledger.record_results(
            [_res(-1.5 + 0.01 * (i % 300), params={"i": i}) for i in range(16)] +
            [_res(-52.148, params={"i": 16})], cycle=1)
        agg = trials_ledger.aggregate()
        # 小样本下 winsor 几乎不收缩，仍被极端值主导
        self.assertGreater(agg["var_winsor"], agg["var_robust"] * 5,
                           "小样本下 winsor 失效、MAD 应远更稳健")
        self.assertLess(agg["var_robust"], 10.0,
                        "MAD 稳健尺度必须把单点极端值压到个位数量级")
        self.assertGreater(agg["var_robust"], 0.0)
        self.assertEqual(agg["robust_method"], "mad*1.4826")

    def test_ceiling_guard_rejects_economically_absurd_var(self):
        """(对抗审查 2026-09-12) 经济荒谬的 var_trials 必须 fail-loud 炸掉。

        var_trials=118.54 ⇒ E[maxSR]=42.7，是不可实现的年化夏普量级。
        超过上限 DSR_VAR_TRIALS_CEIL 必须 raise，而不是让门禁静默变成
        "永不可能通过"（fail-closed 空操作）。
        """
        bad = {"n_trials": 13006, "var_trials": 118.54, "expected_max_sr": 42.73}
        with self.assertRaises(AssertionError):
            trials_ledger.assert_dsr_inputs_ok(bad)

    def test_sr0_ceiling_guard_rejects_absurd_expected_max(self):
        """(对抗审查 2026-09-12) E[maxSR] 超过经济可实现上限必须 fail-loud。"""
        bad = {"n_trials": 13006, "var_trials": 10.0, "expected_max_sr": 12.5}
        with self.assertRaises(AssertionError):
            trials_ledger.assert_dsr_inputs_ok(bad)
        # 正常量级应通过
        ok = {"n_trials": 13006, "var_trials": 6.28, "expected_max_sr": 9.8}
        self.assertTrue(trials_ledger.assert_dsr_inputs_ok(ok))

    def test_n_trials_uses_ledger_count_over_tested_count(self):
        """n_trials 是累计试验数（含被丢弃者），优先取台账。"""
        trials_ledger.record_results(
            [_res(0.5 + 0.05 * (i % 40), params={"i": i}) for i in range(3000)],
            cycle=1)
        n, _, diag = trials_ledger.derive_dsr_inputs({"tested_count": 1934})
        self.assertEqual(n, 3000)
        self.assertEqual(diag["n_from_ledger"], 3000)
        self.assertEqual(diag["n_from_tested_count"], 1934)

    def test_ignore_tested_count_when_smaller_than_floor(self):
        trials_ledger.record_results(
            [_res(0.5 + 0.05 * (i % 40), params={"i": i}) for i in range(300)],
            cycle=1)
        n, _, diag = trials_ledger.derive_dsr_inputs({"tested_count": 3})
        self.assertEqual(n, config.DSR_N_FLOOR)

    def test_expected_max_sr_matches_backtest_lib(self):
        """审计用 E[maxSR] 是独立实现，必须与生产 backtest_lib 交叉一致。

        两者的 norm_ppf 实现不同（本模块用 statistics.NormalDist 精确分位数，
        backtest_lib 用 Acklam 有理逼近），故只在 1e-6 量级一致——这正是把它
        当作**独立交叉校验**的价值：实测最大偏差 ~2.5e-9，证明生产公式无误。
        """
        worst = 0.0
        for n, v in ((1934, 0.5), (13006, 0.5), (2500, 12.0), (100, 1.0)):
            a = trials_ledger.expected_max_sr(n, v)
            b = backtest_lib.expected_max_sharpe(n, var_trials=v)
            worst = max(worst, abs(a - b))
            self.assertAlmostEqual(a, b, places=6)
        self.assertLess(worst, 1e-6, "两种 inv_cdf 实现偏差必须可忽略")


# ------------------------------------ (c) 台账缺失/损坏绝不静默退化为 N=1
class TestFailLoud(_LedgerTestBase):
    def test_missing_ledger_does_not_silently_yield_n1(self):
        """(c) 台账完全缺失时，必须 N>=下限 + 保守回退 + 大声告警，绝不出现 N=1。"""
        self.assertFalse(trials_ledger.ledger_path().exists())
        with self.assertLogs("trials_ledger", level="WARNING") as cm:
            n, v, diag = trials_ledger.derive_dsr_inputs({"tested_count": 0})
        self.assertNotEqual(n, 1, "N=1 是 fail-open，绝不允许")
        self.assertGreaterEqual(n, config.DSR_N_FLOOR)
        self.assertEqual(n, config.DSR_N_FLOOR)
        self.assertEqual(diag["var_source"], "fallback_insufficient_sample")
        self.assertGreaterEqual(v, config.DSR_VAR_TRIALS_FALLBACK)
        joined = "\n".join(cm.output)
        self.assertIn("样本不足", joined, "回退必须大声告警，便于 journalctl 审计")

    def test_lost_state_json_still_enforces_floor(self):
        """state.json 丢失（tested_count 缺失）不得让门禁变空操作。"""
        for state in (None, {}, {"tested_count": None}, {"tested_count": -5},
                      {"tested_count": "bad"}):
            n, v, _ = trials_ledger.derive_dsr_inputs(state)
            self.assertGreaterEqual(n, config.DSR_N_FLOOR)
            self.assertGreaterEqual(v, config.DSR_VAR_TRIALS_FLOOR)

    def test_corrupt_stats_file_falls_back_loudly(self):
        """台账 stats 损坏时回退 + 告警，而不是崩溃或静默给出 N=1。"""
        trials_ledger.ledger_dir().mkdir(parents=True, exist_ok=True)
        with open(trials_ledger.stats_path(), "w", encoding="utf-8") as f:
            f.write("{ this is not json")
        with self.assertLogs("trials_ledger", level="WARNING"):
            n, v, diag = trials_ledger.derive_dsr_inputs({"tested_count": 0})
        self.assertEqual(n, config.DSR_N_FLOOR)
        self.assertEqual(diag["var_source"], "fallback_insufficient_sample")

    def test_small_sample_falls_back_loudly(self):
        """样本不足（< DSR_LEDGER_MIN_SAMPLE）必须回退并告警。"""
        trials_ledger.record_results(
            [_res(1.0, params={"i": i}) for i in range(5)], cycle=1)
        with self.assertLogs("trials_ledger", level="WARNING"):
            _, v, diag = trials_ledger.derive_dsr_inputs({"tested_count": 0})
        self.assertEqual(diag["var_source"], "fallback_insufficient_sample")
        self.assertEqual(v, config.DSR_VAR_TRIALS_FALLBACK)

    def test_guard_rejects_degenerate_inputs(self):
        """断言护栏：任何会让门禁静默失效的输入都必须炸掉。"""
        ok = {"n_trials": config.DSR_N_FLOOR, "var_trials": 1.0}
        self.assertTrue(trials_ledger.assert_dsr_inputs_ok(ok))
        for bad in ({"n_trials": 1, "var_trials": 1.0},
                    {"n_trials": 0, "var_trials": 1.0},
                    {"n_trials": config.DSR_N_FLOOR, "var_trials": 0.0},
                    {"n_trials": config.DSR_N_FLOOR, "var_trials": -1.0},
                    {"n_trials": config.DSR_N_FLOOR, "var_trials": float("nan")},
                    {"n_trials": config.DSR_N_FLOOR,
                     "var_trials": config.DSR_VAR_TRIALS_FLOOR / 2}):
            with self.assertRaises(AssertionError):
                trials_ledger.assert_dsr_inputs_ok(bad)

    def test_var_floor_prevents_loosening_below_pre_fix_constant(self):
        """退化数据不得让门禁比修复前更宽松（下限 = 修复前硬编码 0.5）。

        零方差/常数列会让 winsor 方差为 0——此时既不采用 0.0（会让 E[maxSR]=0，
        门禁形同虚设），也不低于 0.5。不变量：var_trials >= 0.5 恒定成立。
        """
        trials_ledger.record_results(
            [_res(0.0, params={"i": i}) for i in range(500)], cycle=1)   # 零方差
        _, v, diag = trials_ledger.derive_dsr_inputs({"tested_count": 0})
        self.assertGreaterEqual(v, config.DSR_VAR_TRIALS_FLOOR)
        self.assertEqual(diag["var_source"], "fallback_insufficient_sample",
                         "零 winsor 方差必须走保守回退，绝不能采用 0.0")

        # 小但为正、且低于下限的实测方差 → 必须被下限抬起
        trials_ledger.reset()
        trials_ledger.record_results(
            [_res(0.30 if i % 2 else 0.34, params={"i": i}) for i in range(400)],
            cycle=1)
        _, v2, diag2 = trials_ledger.derive_dsr_inputs({"tested_count": 0})
        self.assertEqual(diag2["var_source"], "ledger_robust_mad")
        self.assertLess(diag2["var_measured"], config.DSR_VAR_TRIALS_FLOOR)
        self.assertEqual(v2, config.DSR_VAR_TRIALS_FLOOR)
        self.assertEqual(v2, 0.5, "下限必须恰为修复前的硬编码值")
        self.assertTrue(diag2["var_floored_to_floor"])


# ------------------------------------------------- 端到端：门禁调用点已改造
class TestFinalGateWiring(unittest.TestCase):
    """源码级回归：evolve._final_gate 不得再出现硬编码 var_trials 常数。"""

    def setUp(self):
        self.src = (AGENT / "nodes" / "evolve_gate.py").read_text(encoding="utf-8")

    @staticmethod
    def _code_lines(src):
        """剥离整行注释，只保留可执行源码。

        历史缺陷说明保留在注释里是正当的（可审计），不应被判为回归。
        与 test_t4_payoff_gates 的反硬编码护栏同一口径。
        """
        out = []
        for ln in src.splitlines():
            if ln.strip().startswith("#"):
                continue
            if "#" in ln:
                ln = ln.split("#", 1)[0]
            out.append(ln)
        return "\n".join(out)

    def test_final_gate_has_no_hardcoded_var_trials(self):
        code = self._code_lines(self.src)
        self.assertNotIn("var_trials=0.5", code,
                         "var_trials 硬编码是本次修复的根因，不得回归（注释豁免）")
        for const in ("var_trials=1.0", "var_trials=18", "var_trials=0.20"):
            self.assertNotIn(const, code, f"不得以另一常数替换旧常数: {const}（注释豁免）")
        # 反向确认：README 式的历史说明仍在，防"删注释再删测试"
        self.assertIn("var_trials=0.5", self.src, "历史缺陷说明注释应保留，便于审计")

    def test_final_gate_derives_inputs_from_ledger(self):
        self.assertIn("trials_ledger.derive_dsr_inputs(state)", self.src)
        self.assertIn("var_trials=var_trials", self.src)
        self.assertIn("[DSR]", self.src, "必须保留可 grep 的审计日志行")
        self.assertIn("dsr_inputs", self.src,
                      "DSR 全部输入必须落到候选身上（供 journalctl 事后复核）")

    def test_final_gate_no_longer_has_no_op_escape_hatch(self):
        """旧实现 `if tested_n >= 10 and p > 0.05` 在 N 丢失时会放行整道门禁。"""
        code = self._code_lines(self.src)
        self.assertNotIn("tested_n = max(state.get(\"tested_count\", 0), 1)", code,
                         "旧的无下限回退逻辑不得回归（注释豁免）")
        self.assertNotIn("if tested_n >= 10", code,
                         "N 缺失即短路的空操作逃逸口不得回归（注释豁免）")
        # 反向确认：注释确实记录了这段历史（避免有人误删注释后再删测试）
        self.assertIn("if tested_n >= 10", self.src,
                      "历史缺陷说明注释应保留，便于审计")

    def test_backtest_node_records_ledger(self):
        bt = (AGENT / "nodes" / "backtest.py").read_text(encoding="utf-8")
        self.assertIn("trials_ledger.record_results", bt,
                      "完整试验集必须在 backtest 节点落台账（含后续被丢弃者）")

    def test_ledger_module_is_pure_stdlib(self):
        """D-006：台账模块只允许 import 标准库（与 tests 的 AST 扫描同口径）。"""
        import ast
        tree = ast.parse((AGENT / "trials_ledger.py").read_text(encoding="utf-8"))
        local = {"config", "state", "trials_ledger", "dsr_effective"}  # D-147：同仓纯标准库子模块
        bad = []
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods = [node.module.split(".")[0]]
            for m in mods:
                if m not in sys.stdlib_module_names and m not in local:
                    bad.append(m)
        self.assertEqual(bad, [], f"发现非标准库依赖: {bad}")


# ---------------------------------- 后果量化：修复方向必须是"更严"而非"更松"
class TestGateStrictnessDirection(unittest.TestCase):
    def test_measured_variance_makes_gate_stricter_than_retired_constant(self):
        """在实测离散远大于旧常数时，修复后的 DSR 必须比修复前**更严**。

        这是本修复的诚实性检查：如果实测让 p 值下降（更易通过），说明方向反了。
        注意 p 值会饱和到 1.0（4 位舍入），故以 z 统计量为主判据。
        """
        obs = 6.0            # 年化夏普
        T = int(3.25 * 365.25)
        old = backtest_lib.deflated_sharpe_ratio(
            observed_sharpe=obs, n_trials=config.DSR_N_FLOOR, t_samples=T,
            var_trials=0.5)
        new = backtest_lib.deflated_sharpe_ratio(
            observed_sharpe=obs, n_trials=config.DSR_N_FLOOR, t_samples=T,
            var_trials=12.0)
        self.assertGreater(new["expected_max_sr"], old["expected_max_sr"])
        self.assertLess(new["dsr_stat"], old["dsr_stat"],
                        "实测方差 12.0 >> 0.5 ⇒ 门槛更高 ⇒ z 更小（更严）")
        self.assertGreaterEqual(new["dsr_pvalue"], old["dsr_pvalue"])
        self.assertFalse(new["is_significant"],
                         "本仓库历史最强候选也过不了这道门（诚实结论）")
        self.assertGreater(old["expected_max_sr"], 2.0)
        self.assertGreater(new["expected_max_sr"], 10.0)

    def test_e_max_sr_scales_with_sqrt_variance(self):
        """E[maxSR] ∝ sqrt(var_trials)：证明 var_trials 是一阶控制量。"""
        a = backtest_lib.expected_max_sharpe(1934, var_trials=0.5)
        b = backtest_lib.expected_max_sharpe(1934, var_trials=1.0)
        c = backtest_lib.expected_max_sharpe(1934, var_trials=2.0)
        self.assertAlmostEqual(b / a, math.sqrt(2.0), places=9)
        self.assertAlmostEqual(c / a, 2.0, places=9)
        # 2 倍 sd 误差即可把 p 值从"通过"摆到"完全不过"——故必须测量而非硬编码
        self.assertGreater(c, 2.0 * a - 1e-9)


if __name__ == "__main__":
    unittest.main()
