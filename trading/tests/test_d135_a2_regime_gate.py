#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-135 / UPGRADE v5.0 验收锁 A2 —— 非门控 Regime 零泄漏锁。

## 锁什么（SPEC §5.1 第 2 条，原文判据）

带 `state_gate="trend_up"` 的 `factor_combo` 策略，在 `trend_up` 区间触发 `+1` 后进入
`vol_squeeze` 区间并止损。硬判据：**`vol_squeeze` 区间内不会产生任何新开仓或止损后重入**
——非门控 Regime 的信号必须被 `apply_regime_gating` 干净地清零（跨 Regime 泄漏 = 陷阱 6
的姊妹缺陷：把持仓/信号涂抹进被门控屏蔽的死水区）。

## 判据怎么才能变红（自证）

1. **前提逐条显式断言**：入场 bar 的状态确实是 `trend_up`、止损确实以 `exit_kind=="sl"`
   触发、`vol_squeeze` 区间确实非空——前提不成立判据空转，先红在前提上。
2. **零泄漏的归因对照**：同一条原始因子（ramp，全程 +1）在**无门控**（`signal_mode="pulse"`,
   `state_gate=None`）下于 vol_squeeze 区间**必须非零**——证明区间内 sig==0 是门控干的事，
   不是因子自己没信号。若门控泄漏（state != active_gate 时放行），主判据的 `sig==0` 转红。
3. **判据的已知答案自检**（`TestComparators`）：对 `apply_regime_gating` 喂已知
   (信号, 状态) 组合，断言已知输出——证明比较器本身活着。
4. 状态分段用**生产路径同一实现** `factor_combo.classify_market_states`
   （经 `backtest_lib.ctx_market_states` ← DatasetCtx 缓存，`_post_synthesis` 的
   `state_gate` 分支读的就是它），并额外断言 ctx 路径与直调路径逐位一致——
   若有人把门控换成另一套状态源，这里转红。

⚠️ 简报勘误：SPEC 原文写 `state_labels`（backtest_lib.py:2039），但 `_post_synthesis` 的
门控实际消费的是 `classify_market_states`（factor_combo.py:1226）；两者语义同族（ER+波动分位）
但实现独立。按「以源码实测为准」，本锁对**实际被消费的那个**下断言。

纯 Python 3.11 标准库 + 被测模块；合成数据全内存；无网络/LLM/随机；不写运行时目录。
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

import backtest_lib as B  # noqa: E402
import factor_combo  # noqa: E402

SL_PCT = 0.03
GATE = "trend_up"


# ---------------------------------------------------------------------------
# 合成数据：trend_up 段（稳定爬升）→ 跳空击穿止损 → 平台段（ER 崩塌 + 低波分位 ⇒ vol_squeeze）
# ---------------------------------------------------------------------------

def mkrows(closes):
    import datetime as dt
    base = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
    rows = []
    prev = closes[0]
    for i, c in enumerate(closes):
        o = prev
        rows.append({"ts": (base + dt.timedelta(minutes=5 * i)).isoformat(),
                     "open": o, "high": max(o, c) * 1.001, "low": min(o, c) * 0.999,
                     "close": float(c), "volume": 1000.0})
        prev = c
    return rows


def f_ramp_d135a2(closes, p):
    """线性爬坡因子：原始脉冲全程 +1（与 Regime 状态无关——泄漏与否全看门控）。"""
    return [float(i) for i in range(len(closes))]


_FACTORS_D135A2 = {"syn_ramp_d135a2": f_ramp_d135a2}


def _loader(name):
    return _FACTORS_D135A2.get(name)


def _params(gate=GATE, signal_mode=None):
    p = {"factors": [{"name": "syn_ramp_d135a2", "weight": 1.0, "direction": 1}],
         "method": "weighted_score", "score_threshold": 0.5, "z_window": 20,
         "direction_mode": "long", "risk_filters": {}, "sl": SL_PCT,
         "state_gate": gate}
    if signal_mode is not None:
        p["signal_mode"] = signal_mode
    return p


def _spec(gate=GATE):
    return {"template": "factor_combo", "symbol": "SYNTHUSDT", "tf": "5m",
            "params": _params(gate=gate)}


def _build_rows():
    """130 根稳定爬升（trend_up）→ 跳空击穿止损 → 70 根平台（vol_squeeze）。"""
    n1, n2 = 130, 70
    closes = [100.0 + 0.5 * i for i in range(n1)]
    closes += [95.0] * n2          # bar 130 跳空跌破 sl（entry≈101, sl_px≈97.97）
    return mkrows(closes)


class _SimSpy:
    def __init__(self):
        self.sig = None
        self.pos = None
        self.td = None
        self._orig = B._simulate

    def __call__(self, rows, sig, **kw):
        res = self._orig(rows, sig, **kw)
        self.sig = list(sig)
        self.pos = list(res.pos_trace)
        self.td = list(res.trades_detail)
        return res


def _run_e2e(rows, spec):
    B.clear_backtest_caches()
    factor_combo.clear_factor_caches()
    spy = _SimSpy()
    with mock.patch.object(factor_combo, "_load_factor_function", side_effect=_loader), \
         mock.patch.object(B, "_simulate", side_effect=spy):
        out = B.run_backtest(rows, spec, mode="full")
    return out, spy


# ---------------------------------------------------------------------------
# 比较器（判据自身的已知答案自检）
# ---------------------------------------------------------------------------

class TestComparators(unittest.TestCase):
    """`apply_regime_gating` 的已知答案：门控只放行 active_gate 状态下的信号。"""

    def test_gating_known_answers(self):
        sig = [1, 1, -1, 0, 1]
        states = ["trend_up", "vol_squeeze", "trend_up", "vol_squeeze", None]
        self.assertEqual(factor_combo.apply_regime_gating(sig, states, "trend_up"),
                         [1, 0, -1, 0, 0])
        self.assertEqual(factor_combo.apply_regime_gating(sig, states, "vol_squeeze"),
                         [0, 1, 0, 0, 0])

    def test_gating_none_passthrough(self):
        sig = [1, 0, -1]
        self.assertEqual(factor_combo.apply_regime_gating(sig, ["vol_squeeze"] * 3, None), sig)
        self.assertEqual(factor_combo.apply_regime_gating(sig, ["trend_up"] * 3, "all"), sig)

    def test_this_comparator_can_go_red(self):
        # 泄漏的（错误）实现会把非门控状态下的信号原样放行——本判据对它必须给得出差异
        leaky = list(zip([1, 1], ["trend_up", "vol_squeeze"]))
        gated = factor_combo.apply_regime_gating([1, 1], ["trend_up", "vol_squeeze"], "trend_up")
        self.assertEqual([s for s, _st in leaky], [1, 1])
        self.assertNotEqual(gated, [1, 1], "判据连『门控清零』都测不出来 ⇒ 不是判据")


# ---------------------------------------------------------------------------
# 主判据（端到端）
# ---------------------------------------------------------------------------

class TestRegimeZeroLeakage(unittest.TestCase):

    def test_no_entry_no_leak_in_vol_squeeze(self):
        """硬判据：vol_squeeze 区间零新开仓、零止损后重入、门控信号恒 0。"""
        rows = _build_rows()
        closes = [float(r["close"]) for r in rows]
        out, spy = _run_e2e(rows, _spec())

        states = factor_combo.classify_market_states(closes)
        squeeze = [i for i, s in enumerate(states) if s == "vol_squeeze"]

        # ── 前提 1：入场发生在 trend_up 区间 ──
        td = spy.td
        self.assertEqual(len(td), 1)
        self.assertEqual(states[td[0]["entry_bar"]], "trend_up",
                         "入场 bar 不在 trend_up ⇒ 场景设计错误，判据空转")
        # ── 前提 2：止损确实触发（本条锁的是「止损后不泄漏重入」，必须先有止损）──
        self.assertEqual(td[0]["exit_kind"], "sl")
        # ── 前提 3：vol_squeeze 区间非空且在止损之后 ──
        self.assertTrue(squeeze, "本数据未产生 vol_squeeze 区间 ⇒ 前提不成立")
        self.assertGreater(squeeze[0], td[0]["exit_bar"])

        # ── 硬判据 1：门控信号在 vol_squeeze 区间恒 0（零泄漏）──
        sig_in_squeeze = [spy.sig[i] for i in squeeze if i < len(spy.sig)]
        self.assertTrue(all(v == 0 for v in sig_in_squeeze),
                        f"非门控 Regime 信号泄漏：{[v for v in sig_in_squeeze if v != 0][:5]}")
        # ── 硬判据 2：该区间零持仓（零新开仓、零止损后重入）──
        pos_in_squeeze = [spy.pos[i - 1] for i in squeeze if 1 <= i < len(spy.pos) + 1]
        self.assertTrue(all(v == 0 for v in pos_in_squeeze),
                        f"vol_squeeze 区间出现持仓（新开仓/重入）: "
                        f"{[i for i, v in zip(squeeze, pos_in_squeeze) if v != 0][:5]}")
        # ── 硬判据 3：全程只有入场那一笔交易（止损后任何区间都不重入）──
        self.assertEqual(out["trades"], 1, f"出现止损后重入：{[t['entry_bar'] for t in td]}")

    def test_gate_is_what_zeroes_signals(self):
        """归因对照：同一因子无门控时脉冲在 vol_squeeze 区间必须非零。"""
        rows = _build_rows()
        closes = [float(r["close"]) for r in rows]
        states = factor_combo.classify_market_states(closes)
        squeeze = [i for i, s in enumerate(states) if s == "vol_squeeze"]
        self.assertTrue(squeeze, "前提不成立：无 vol_squeeze 区间")

        B.clear_backtest_caches()
        factor_combo.clear_factor_caches()
        with mock.patch.object(factor_combo, "_load_factor_function", side_effect=_loader):
            raw = factor_combo.compute_signals(
                rows, closes, _params(gate=None, signal_mode="pulse"), family="factor_combo")
        nonzero = [i for i in squeeze if raw[i] != 0]
        self.assertTrue(nonzero,
                        "无门控时原始脉冲在 vol_squeeze 区间也是 0 ⇒ 主判据的『零泄漏』无从归因于门控")
        gated = factor_combo.apply_regime_gating(raw, states, GATE)
        self.assertTrue(all(gated[i] == 0 for i in squeeze),
                        "门控后的信号在 vol_squeeze 区间仍非零 ⇒ 泄漏实锤")

    def test_ctx_state_path_matches_direct_call(self):
        """生产门控读的是 DatasetCtx 缓存路径（ctx_market_states）——必须与直调逐位一致。"""
        rows = _build_rows()
        B.clear_backtest_caches()
        via_ctx = B.ctx_market_states(rows)
        direct = factor_combo.classify_market_states([float(r["close"]) for r in rows])
        self.assertEqual(list(via_ctx), direct,
                         "门控状态源出现第二份实现（ctx 路径与直调不一致）⇒ 两套状态机")


if __name__ == "__main__":
    unittest.main(verbosity=2)
