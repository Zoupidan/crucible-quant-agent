"""终审门禁 `_final_gate` 的回归防线（2026-09-12 审计产物）。

## 为什么需要这个文件

`agent/nodes/evolve.py::_final_gate` 是策略晋升的**终审关卡**（26 道一票否决门）。
2026-09-12 审计发现：`tests/test_t4_payoff_gates.py` 的 27 个测试**全部只覆盖
challenge/optimize 节点的前置门**（`_passes_payoff_floor` / `_is_dual_gated`），
**零处引用 `evolve._final_gate`**（grep "evolve" 计数 = 0）——
最关键的终审关卡**没有任何回归测试保护**，其中最易被误改的正是 T4 新增的赔率门（门禁 4b）。

已修复的真实漏洞（本文件的核心防回归目标）：修复前
    WR = 60% && Payoff = 1.05  →  E = 0.60×1.05 − 0.40 = +0.23R ≥ +0.20R  →  终审放行
而 Payoff=1.05 与 D-001「极致高盈亏比非对称（2.5:1~6:1）」及「严禁微小固定止盈自废武功」
直接冲突。现在由门禁 4b 显式一票否决，本文件锁定该行为，防止回归。

## 被测量的真实契约（以源码为准，非猜测）

- 签名：`_final_gate(state, r)`（无关键字参数；轮次从 `state["cycle"]` 取）
- 返回值：拒绝 → `(None, why:str)`；通过 → `(info:dict, "pass")`
- 赔率门 4b 阈值来源：`config.VALIDATE_RULE["payoff_ratio_floor"]`（v5.0 §2.3.1：实测 = 1.50，原 2.0）
- 门禁 4 期望阈值：`config.VALIDATE_RULE["min_expectancy_r"]`（实测 = 0.20）
- 门禁顺序：4b 赔率门 **先于** 门禁 5（DSR）→ 4b 可被独立观测（无需打桩台账）
- 样本量护栏：OOS 赔率需 `oos_trades >= 10`，否则退到全样本需 `trades >= 30`；
  两者皆不足 → 门禁 4b **不适用**（不误杀），与源码注释设计意图一致。
"""
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import data                        # noqa: E402
import population                  # noqa: E402
import config                      # noqa: E402
import nodes.evolve as evolve      # noqa: E402
import tempfile                    # noqa: E402

# ---------------------------------------------------------------------------
# 测试隔离（2026-09-12 · 测试污染事故根因修复）
#
# 本模块是 _final_gate 的专项回归防线，必然大量调用它；而 _final_gate 内部
# 经 evolve.py:248 调用 trials_ledger.record_discard()，
# trials_ledger.ledger_dir() 在未设 DSR_LEDGER_DIR 时回落到
# config.D_EVOLUTION —— 即**生产 evolution/**。
# 后果：每跑一次本模块，合成拒绝记录就被灌进生产
# evolution/trials_discards.jsonl。此处模块级重定向到临时目录。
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


# ---- 实测阈值（单一真源，不硬编码）----
PAYOFF_FLOOR = float(config.VALIDATE_RULE["payoff_ratio_floor"])
MIN_EXPECTANCY = float(config.VALIDATE_RULE["min_expectancy_r"])

# 赔率门拒绝理由的稳定标识（源码门禁 4b 的文案前缀）
PAYOFF_REJECT_MARK = "盈亏比塌陷"


def _cand(**overrides):
    """构造一个携带完整生产频次证据的 factor_combo 候选（合法出线形态）。

    默认值刻意设计为"能顺利走到 DSR 门"——即通过前置的硬门禁 A/A2/B、门禁 1~4b，
    如此才能把 DSR 门当作"未死于赔率门"的哨兵。所有测试的差异只在赔率相关字段。
    """
    r = {
        "template": "factor_combo",
        "symbol": "BTCUSDT",
        "tf": "1h",
        "params": {
            "factors": [{"name": "f1", "weight": 0.6, "params": {}},
                        {"name": "f2", "weight": 0.4, "params": {}}],
            "sl": 0.02, "tp": 0.06,   # tp>1% 且带 sl → 不触发门禁 4c
        },
        # 完整频次证据（trades 与 trades_per_year 双在场）
        "trades": 400, "trades_per_year": 400.0,
        # D-129（门禁 4d）：董事会 F3「平均持仓 ≤ 7 天」的**分母**。
        # `objective_floor.hold_days` 优先读 `avg_hold_days`，缺失时按
        # `365.25*years/trades` 推算；本夹具此前没有 `years`，
        # 于是门禁 4d 把 F3 判成 UNKNOWN 并一票否决（"度量不到 ≠ 通过"）。
        # 补的是**缺失的度量证据**：`years=1.0` 与 `trades_per_year=400` 自洽
        # （400 笔/年 ⇔ 1 年跨度），持仓 ≈ 0.91 天/笔，且**不改动任何断言**。
        "years": 1.0,
        # 通过门禁 1/2/3 的合法统计量
        "equity_r2": 0.95, "recovery_factor": 3.0, "cpcv_ratio": 0.80,
        # OOS 保持率安全带（is_sharpe=1.5 → oos_sharpe=1.5 远超 0.3×1.5）
        "is_sharpe": 1.5, "oos_sharpe": 1.5,
        # 实绩赔率来源（payoff_ratio 优先；avg_win/avg_loss 为降级链备胎）
        "avg_win": 0.03, "avg_loss": -0.01,
    }
    r.update(overrides)
    return r


def _gate(r):
    """调用终审门禁，返回 (info, why)。每次用全新 state 隔离区域记账副作用。"""
    return evolve._final_gate({"cycle": 5}, r)


class TestPayoffGateRejectsLowOdds(unittest.TestCase):
    """测试 1：低价率候选必须被终审拒绝（D-001 非对称赔率第一前提的机械执法）。"""

    def test_low_payoff_high_winrate_classic_counterexample_rejected(self):
        """经典反例：WR=60% && Payoff=1.05 → E=+0.23R ≥ +0.20R（修复前能过终审）。

        断言：终审拒绝，且拒绝理由明确指向赔率门（非期望门/其他门）。
        这是本文件最核心的断言——证明 D-001 的 Payoff 硬地板被真实执行，
        期望值(+0.23R)不足以掩护赔率塌陷策略。
        """
        r = _cand(win_rate=0.60, payoff_ratio=1.05)
        # 前置校验：该反例的 E 确实越过门禁 4 的期望线（否则测不到 4b 的独立性）
        e = 0.60 * 1.05 - (1.0 - 0.60)
        self.assertGreaterEqual(e, MIN_EXPECTANCY,
                                "反例设计前提：E 必须 ≥ 期望门，方可证明 4b 独立生效")
        info, why = _gate(r)
        self.assertIsNone(info, f"低赔率候选竟被放行，终审赔率门失效！why={why!r}")
        self.assertIn(PAYOFF_REJECT_MARK, why,
                      f"拒绝理由应指向赔率门(4b)，实际: {why!r}")
        self.assertIn("D-001", why, f"拒绝理由应援引 D-001 宪法依据，实际: {why!r}")

    def test_negative_expectancy_rejected(self):
        """赔率与胜率双低时，拒绝必须发生（可由期望门或赔率门任一拦截，绝不放行）。"""
        r = _cand(win_rate=0.30, payoff_ratio=1.0)
        info, why = _gate(r)
        self.assertIsNone(info)
        self.assertTrue(why, "拒绝必须给出可审计原因")


class TestPayoffGateDoesNotKillValidCandidates(unittest.TestCase):
    """测试 2：合法高赔率候选不得死于赔率门（防止阈值误伤）。"""

    def test_high_payoff_not_killed_by_payoff_gate(self):
        """合规候选：WR=45% && Payoff=3.0（满足 D-001 非对称结构）。

        该候选可能因其他门（此处为 DSR，因无台账样本）被拒，属正常；
        关键契约：**绝不能死于赔率门**。
        哨兵设计：赔率门 4b 先于 DSR 门，若其在赔率门被拒，
        why 必含 PAYOFF_REJECT_MARK。
        """
        r = _cand(win_rate=0.45, payoff_ratio=3.0)
        info, why = _gate(r)
        self.assertIsNone(info)  # 无台账样本 → 止步于 DSR（fail-closed）
        self.assertNotIn(PAYOFF_REJECT_MARK, why,
                         f"合法高赔率(Payoff=3.0)候选不该死于赔率门，实际: {why!r}")
        # 事件时序契约：赔率门先于 DSR 门，故未死于赔率门 ⇒ 必死在 DSR 或更后
        self.assertIn("DSR", why, f"应止步于 DSR 门（赔率门之后的下一道），实际: {why!r}")


class TestPayoffThresholdBoundary(unittest.TestCase):
    """测试 3：赔率门阈值的精确边界（等于通过 / 略低拒绝），并记录实测阈值。"""

    def test_threshold_value_is_1_50(self):
        """锁定实测阈值 = 1.50（配置真源，UPGRADE_v5.0_SPEC §2.3.1），防止有人悄悄改动。

        v4.0 沿革：D-028 Tier-1 实证准入线为 2.0；v5.0 §2.3.1 授权下调至 1.50
        （ATR 自适应出场令实绩赔率系统性低于设计几何，2.0 会误杀几何上已非对称的候选；
        1.50 仍显著高于盈亏平衡 1.0，并与 workshop_payoff_floor=1.15 构成两级漏斗）。
        断言强度不变：仍是"等于"锁，不是区间/下界锁。
        """
        self.assertEqual(PAYOFF_FLOOR, 1.50,
                         f"实测赔率地板 = {PAYOFF_FLOOR}，与 UPGRADE_v5.0_SPEC §2.3.1 "
                         f"授权值 1.50 不符（原 D-028 Tier-1 线 2.0 已被规格修订取代）")

    def test_just_below_floor_rejected(self):
        """略低于阈值（1.49 < 1.50）→ 必须被赔率门拒绝。"""
        info, why = _gate(_cand(win_rate=0.60, payoff_ratio=PAYOFF_FLOOR - 0.01))
        self.assertIsNone(info)
        self.assertIn(PAYOFF_REJECT_MARK, why, f"边界下侧应被赔率门拦截，实际: {why!r}")

    def test_exactly_at_floor_passes_payoff_gate(self):
        """恰等于阈值（1.50）→ 不得死于赔率门（严格小于才拒）。"""
        info, why = _gate(_cand(win_rate=0.60, payoff_ratio=PAYOFF_FLOOR))
        self.assertIsNone(info)
        self.assertNotIn(PAYOFF_REJECT_MARK, why,
                         f"Payoff 恰等于地板应放行赔率门，实际: {why!r}")

    def test_just_above_floor_passes_payoff_gate(self):
        """略高于阈值（1.51 > 1.50）→ 不得死于赔率门。"""
        info, why = _gate(_cand(win_rate=0.60, payoff_ratio=PAYOFF_FLOOR + 0.01))
        self.assertIsNone(info)
        self.assertNotIn(PAYOFF_REJECT_MARK, why,
                         f"Payoff 高于地板应放行赔率门，实际: {why!r}")

    def test_oos_evidence_takes_priority_over_full_sample(self):
        """证据面优先级：OOS 笔数 ≥10 时以 OOS 赔率执法（源码设计口径）。

        OOS 赔率塌陷(1.49，恰低于 v5.0 §2.3.1 新地板 1.50)但全样本赔率合规(4.0) →
        应按 OOS 口径拒绝，证明门禁读的是 OOS 实绩而非被全样本平均稀释后的数字。
        （v4.0 边界样本取 1.5 对旧地板 2.0；v5.0 地板 1.50 后 1.5 恰在线上不再塌陷，
        边界样本随之取 1.49——"OOS 证据优先"的语义原样保留。）
        """
        r = _cand(win_rate=0.60, payoff_ratio=4.0,
                  oos_win_rate=0.60, oos_payoff_ratio=1.49, oos_trades=50)
        info, why = _gate(r)
        self.assertIsNone(info)
        self.assertIn(PAYOFF_REJECT_MARK, why,
                      f"OOS 赔率塌陷应被赔率门拦截，实际: {why!r}")
        self.assertIn("OOS", why, f"拒绝理由应标明证据面为 OOS，实际: {why!r}")


class TestPayoffGateSampleGuardAndFailClosed(unittest.TestCase):
    """测试 4：样本量护栏与非退化字段的 fail-closed 契约。

    设计意图（源码门禁 4b 注释原文）：赔率是比值统计量，样本不足即噪声，
    "两处证据皆不足 → 视为不适用（沿用本文件'字段缺失视为不适用'惯例），
    **绝不用噪声赔率误杀候选**"。本类锁定该意图，并区分它与"缺字段即放行"的 fail-open。
    """

    def test_insufficient_sample_is_not_applicable_not_killed(self):
        """样本不足（trades<30 且无 OOS 笔数）→ 赔率门不适用，不得以赔率理由误杀。

        该候选若无其他门拦截则应最终放行——此处因无台账样本止步 DSR，
        但**绝不能**死于赔率门（否则违反"不用噪声赔率误杀"的设计意图）。
        """
        r = _cand(win_rate=0.60, payoff_ratio=1.05, trades=20)
        r.pop("oos_payoff_ratio", None)
        info, why = _gate(r)
        self.assertIsNone(info)
        self.assertNotIn(PAYOFF_REJECT_MARK, why,
                         f"样本不足时赔率门应不适用，不得误杀，实际: {why!r}")

    def test_no_payoff_source_is_fail_closed_not_fail_open(self):
        """赔率三源全缺且有胜率证据 → 门禁 4 以 E=−0.40R 拦截（fail-closed）。

        源码辨析：`population.realized_payoff` 对"三源皆不可用"返回 None（不适用），
        但**门禁 4** 独立以 `full_wr*(0.0)-(1-full_wr)` 计算得负期望并拒绝——
        即缺失赔率**绝不等于**放行。本测试锁定"记录缺失 → 系统性拒绝"的诚实失败原则。
        """
        r = _cand(win_rate=0.60, payoff_ratio=1.05)
        r.pop("payoff_ratio", None)
        r.pop("avg_win", None)
        r.pop("avg_loss", None)
        # 反向确认：realized_payoff 判定为"证据不足"
        self.assertIsNone(
            population.realized_payoff({k: r.get(k) for k in
                                        ("payoff_ratio", "profit_factor",
                                         "avg_win", "avg_loss", "win_rate")}),
            "三源全缺时 realized_payoff 应返回 None（不适用语义）")
        info, why = _gate(r)
        self.assertIsNone(info, "缺失赔率证据绝不可被静默放行（fail-closed）")
        self.assertTrue(why, "fail-closed 拒绝必须给出可审计原因")

    def test_payoff_gate_runs_before_dsr_gate_structural_contract(self):
        """结构契约：赔率门(4b) 源码位置必须先于 DSR 门禁 5。

        这是本文件其余用例可用 DSR 作"未死于赔率门"哨兵的前提；
        一旦门序被重排，本断言立即失败并给出明确信号。
        """
        src = os.path.join(AGENT, "nodes", "evolve_gate.py")
        with open(src, encoding="utf-8") as f:
            text = f.read()
        i_payoff = text.index("门禁 4b")
        i_dsr = text.index("门禁 5: Deflated Sharpe Ratio")
        self.assertLess(i_payoff, i_dsr,
                        "赔率门(4b) 必须先于 DSR 门禁 5（否则赔率失效会静默漂移到 DSR 之后）")


class TestFinalGateReturnContract(unittest.TestCase):
    """返回值契约：拒绝 = (None, str)；通过 = (dict, "pass")。"""

    def test_reject_returns_none_and_reason_string(self):
        info, why = _gate(_cand(win_rate=0.60, payoff_ratio=1.05))
        self.assertIsNone(info)
        self.assertIsInstance(why, str)
        self.assertTrue(why)

    def test_reject_consumes_region_budget_and_is_recorded(self):
        """拒绝必须记账到 state（区域预算 + rejected_at_gate），保证可审计。"""
        st = {"cycle": 5}
        evolve._final_gate(st, _cand(win_rate=0.60, payoff_ratio=1.05))
        self.assertIn("rejected_at_gate", st, "拒绝必须记入 rejected_at_gate")
        self.assertEqual(len(st["rejected_at_gate"]), 1)
        regs = st.get("locked_tested_regions", {})
        self.assertEqual(sum(len(v) for v in regs.values()), 1,
                         "终审受理即消耗区域预算（L1-4/C 契约）")


if __name__ == "__main__":
    unittest.main()
