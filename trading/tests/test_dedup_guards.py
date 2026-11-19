"""三层去重对抗审计修复的回归测试（2026-08-23，全量三层对抗审计产物）。

覆盖：
  - L0 在位保护：_upsert_candidate 不降级 validated（c359→c361 / c364→c372 事故模式）
  - L0 key 规范化：normalize 后插入序/int-float 不影响身份 key
  - L1 出场可见性：param_distance 纳入 tp/sl/trail（同信号区不同出场不再判 0 距离）
  - L1 combo 融合：顶层出场差异对阈值可见
  - L1 区域入口记账：_final_gate 受理即记账（早拒不再绕过，精确重复二次入闸即拦）
  - 兼容性：双侧均无出场参数时距离与旧行为一致
"""
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 布局容错（2026-09-14）：镜像树为 <ROOT>/trading/agent，生产树为 <ROOT>/agent。
# 原先硬编码 "trading/agent"，生产上解析为 /home/ubuntu/trading/trading/agent（不存在）
# → ModuleNotFoundError: No module named 'params'，本测试在生产恒失败。
_CANDS = (os.path.join(ROOT, "trading", "agent"), os.path.join(ROOT, "agent"))
AGENT = next((c for c in _CANDS if os.path.isdir(c)), _CANDS[0])
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import data            # noqa: E402
import params          # noqa: E402
import population      # noqa: E402
import nodes.evolve as evolve  # noqa: E402
import tempfile        # noqa: E402

# ---------------------------------------------------------------------------
# 测试隔离（2026-09-12 · 测试污染事故根因修复）
#
# 本模块调用 evolve._final_gate()（区域入口记账用例）；_final_gate 内部经
# evolve.py:248 调用 trials_ledger.record_discard()，而
# trials_ledger.ledger_dir() 在未设 DSR_LEDGER_DIR 时回落到
# config.D_EVOLUTION —— 即**生产 evolution/**。
# 后果：每跑一次本模块，合成拒绝记录就被灌进生产
# evolution/trials_discards.jsonl（本文件的 ema_cross 夹具对应 2026-09-12
# 实测污染中 template='ema_cross' 那批记录）。此处模块级重定向到临时目录。
# ---------------------------------------------------------------------------
_LEDGER_TMP = None
_LEDGER_ENV_PREV = None
_BARS_PATCH = None


def setUpModule():
    """把 DSR 台账重定向到临时目录，并屏蔽外部取数避免触发网络绊线。"""
    global _LEDGER_TMP, _LEDGER_ENV_PREV, _BARS_PATCH
    _LEDGER_TMP = tempfile.TemporaryDirectory(prefix="dsr_ledger_isolated_")
    _LEDGER_ENV_PREV = os.environ.get("DSR_LEDGER_DIR")
    os.environ["DSR_LEDGER_DIR"] = _LEDGER_TMP.name
    _BARS_PATCH = mock.patch.object(data, "get_bars", return_value=([], "stub"))
    _BARS_PATCH.start()


def tearDownModule():
    """恢复原 DSR_LEDGER_DIR、关闭取数桩并清理临时目录。"""
    global _LEDGER_TMP, _LEDGER_ENV_PREV, _BARS_PATCH
    if _BARS_PATCH is not None:
        _BARS_PATCH.stop()
        _BARS_PATCH = None
    if _LEDGER_ENV_PREV is None:
        os.environ.pop("DSR_LEDGER_DIR", None)
    else:
        os.environ["DSR_LEDGER_DIR"] = _LEDGER_ENV_PREV
    if _LEDGER_TMP is not None:
        _LEDGER_TMP.cleanup()
        _LEDGER_TMP = None


def _spec(fast=18, slow=69, **exits):
    p = {"fast": fast, "slow": slow}
    p.update(exits)
    return {"template": "ema_cross", "symbol": "BTCUSDT", "tf": "1h",
            "params": params.normalize("ema_cross", p)}


class TestIncumbentProtection(unittest.TestCase):
    def test_candidate_cannot_demote_validated(self):
        spec = _spec()
        full = {"win_rate": 0.5, "profit_factor": 2.0, "trades": 100,
                "trades_per_year": 200, "k_regime": 1.1, "k_smooth": 0.85,
                "pos_slope_ratio": 0.6, "range_pf": 1.2, "max_drawdown": -0.15}
        pop = [population.entry(spec, full, status="validated", cycle=10)]
        # 同 key 重测结果更差 → 只吸收测量，不降级身份
        worse = dict(full, win_rate=0.4, profit_factor=1.1)
        pop = evolve._upsert_candidate(pop, population.entry(
            spec, worse, status="candidate", cycle=11))
        self.assertEqual(pop[0]["status"], "validated")
        self.assertEqual(pop[0]["cycle"], 11)
        self.assertEqual(pop[0]["metrics"]["profit_factor"], 1.1)

    def test_normal_upsert_semantics_preserved(self):
        a, b = _spec(10, 30), _spec(20, 60)
        pop = [population.entry(a, {"win_rate": 0.5}, status="candidate", cycle=1)]
        pop = evolve._upsert_candidate(pop, population.entry(
            a, {"win_rate": 0.6}, status="candidate", cycle=2))
        pop = evolve._upsert_candidate(pop, population.entry(
            b, {"win_rate": 0.7}, status="candidate", cycle=3))
        self.assertEqual(len(pop), 2)
        self.assertEqual(pop[0]["metrics"]["win_rate"], 0.6)

    def test_key_canonical_after_normalize(self):
        # 同逻辑参数（插入序不同 + tp 写成 int 5 与 float 5.0，均被钳位到 0.2）→ 同一身份
        k1 = population.key_of({"template": "ema_cross", "symbol": "BTCUSDT", "tf": "1h",
                                "params": params.normalize("ema_cross",
                                        {"tp": 5, "fast": 18, "slow": 69})})
        k2 = population.key_of({"template": "ema_cross", "symbol": "BTCUSDT", "tf": "1h",
                                "params": params.normalize("ema_cross",
                                        {"slow": 69, "fast": 18, "tp": 5.0})})
        self.assertEqual(k1, k2)


class TestExitParamVisibility(unittest.TestCase):
    def test_exits_visible_in_distance(self):
        d = params.param_distance(
            "ema_cross", {"fast": 10, "slow": 30, "tp": 0.05, "sl": 0.02},
            {"fast": 10, "slow": 30, "tp": 0.20, "sl": 0.005})
        self.assertGreater(d, 0.0)
        self.assertFalse(params.is_micro_neighbor(
            "ema_cross", {"fast": 10, "slow": 30, "tp": 0.05, "sl": 0.02},
            {"fast": 10, "slow": 30, "tp": 0.20, "sl": 0.005}))

    def test_no_exits_backward_compatible(self):
        d = params.param_distance("ema_cross", {"fast": 36, "slow": 82},
                                  {"fast": 38, "slow": 84})
        self.assertAlmostEqual(d, 0.0224, places=3)  # 与修复前口径一致

    def test_combo_top_level_exits_visible(self):
        base = {"gate": {"template": "ema_cross", "params": {"fast": 18, "slow": 69}}}
        c1 = dict(base, tp=0.05)
        c2 = dict(base, tp=0.20, sl=0.005)
        d = params.param_distance("combo", c1, c2)
        self.assertGreater(d, 0.0)


class TestRegionLedgerAtGateEntry(unittest.TestCase):
    def _cand(self, oos_sharpe=-5.0):
        return {"template": "ema_cross", "symbol": "BTCUSDT", "tf": "1h",
                "params": params.normalize("ema_cross", {"fast": 18, "slow": 69}),
                "is_sharpe": 1.5, "oos_sharpe": oos_sharpe}

    def test_early_reject_still_records_region(self):
        st = {"cycle": 5}
        info, why = evolve._final_gate(st, self._cand(oos_sharpe=-5.0))
        self.assertIsNone(info)
        # 断言意图（不变）：**早拒也必须消耗区域预算**，与拒绝原因无关。
        # T5（2026-09-12）把 DSR 门从"硬编码 var_trials=0.5 的空操作"改为实测输入后，
        # 本 fixture（无 trades 频次证据 → 台账缺样）优先在 DSR 门被拒，
        # 因此不再命中下游"oos崩溃"文案。此处放宽为"确有一条早拒原因"，
        # 真正的契约断言是下面那行区域记账。
        self.assertTrue(why, "早拒必须给出可审计原因")
        regs = st.get("locked_tested_regions", {})
        self.assertEqual(sum(len(v) for v in regs.values()), 1,
                         "早拒也必须消耗区域预算（L1-4：c337/c322 精确重复重走漏斗）")

    def test_late_gates_reachable_only_after_dsr(self):
        """结构契约（T5 后稳定）：门禁 5(DSR) 先于 OOS 保持率门(见 evolve.py 行序)。

        本用例不再构造"恰好走到 OOS 门"的脆弱候选（需真实行情+注册因子+台账样本，
        随门禁级联演进极易失效）。改为断言**顺序契约**本身：
        - DSR 门禁源码位置 < OOS 保持率门禁源码位置；
        - 带完整频次证据但无台账样本的候选，必然止步于 DSR 门（fail-closed）。
        OOS 门自身的行为由 test_red_team_full_code_adversarial 覆盖。
        """
        src = (os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "agent", "nodes", "evolve_gate.py"))
        with open(src, encoding="utf-8") as f:
            text = f.read()
        i_dsr = text.index("门禁 5: Deflated Sharpe Ratio")
        i_oos = text.index("oos崩溃")
        self.assertLess(i_dsr, i_oos, "DSR 门必须先于 OOS 保持率门（T5 后顺序契约）")

        st = {"cycle": 5}
        cand = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h",
                "params": {"factors": [{"name": "f1", "weight": 0.6, "params": {}},
                                       {"name": "f2", "weight": 0.4, "params": {}}],
                           "sl": 0.02, "tp": 0.06},
                "is_sharpe": 1.5, "oos_sharpe": -5.0,
                "trades": 400, "trades_per_year": 400.0,
                # D-129（门禁 4d）：F3「平均持仓 ≤ 7 天」的分母。
                # `objective_floor.hold_days` 在缺 `avg_hold_days` 时按
                # `365.25*years/trades` 推算；本夹具此前没有 `years` ⇒ F3=UNKNOWN
                # ⇒ 门禁 4d 一票否决（"度量不到 ≠ 通过"），挡住后面要断言的 DSR 门。
                # 补的是**缺失的度量证据**：`years=1.0` 与 `trades_per_year=400` 自洽
                # （400 笔/年 ⇔ 1 年跨度，持仓 ≈0.91 天/笔）；断言一字未改。
                "years": 1.0,
                "win_rate": 0.60, "payoff_ratio": 3.0,
                "avg_win": 0.03, "avg_loss": -0.01, "profit_factor": 4.5,
                "cpcv_ratio": 0.80, "equity_r2": 0.95, "recovery_factor": 3.0}
        info, why = evolve._final_gate(st, cand)
        self.assertIsNone(info)
        self.assertIn("DSR", why, "无台账样本时 DSR 门 fail-closed 拦截（绝不静默放行）")

    def test_exact_duplicate_blocked_on_retry(self):
        st = {"cycle": 5}
        evolve._final_gate(st, self._cand(oos_sharpe=-5.0))   # 第一次：早拒+记账
        _, why2 = evolve._final_gate(st, self._cand(oos_sharpe=-5.0))  # 第二次：应被区域拦
        self.assertIn("已测过", why2)


if __name__ == "__main__":
    unittest.main()
