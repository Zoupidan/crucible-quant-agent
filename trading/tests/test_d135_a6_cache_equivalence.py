#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-135 / UPGRADE v5.0 验收锁 A6 —— 三级缓存逐位等价、篡改失效与增量提速锁。

## 锁什么（SPEC §5.1 第 6 条，原文判据）

三级内容寻址缓存（v5.0 §2.5 / ComfyUI 式脏节点惰性求值）：
  Tier-1 `backtest_lib._DATASET_CTX_CACHE`（8）：DatasetCtx（opens/highs/lows/closes/atr14/ppy/bh_rets）
  Tier-2 `factor_combo._FACTOR_CACHE`/`_NORM_FACTOR_CACHE`（各 256）：因子序列与滚动标准化
  Tier-3 `backtest_lib._SIGNAL_CACHE`（128）：信号合成（键剥 `_EXEC_ONLY_KEYS` ⇒ 出场变体全命中）
  统一清理：`backtest_lib.clear_backtest_caches()`（Tier-1/3/CVD）+ `factor_combo.clear_factor_caches()`（Tier-2）

- **6a（逐位等价锁）**：同一 factor_combo 策略 + ≥15 个 (sl, tp, trail, sl_atr, tp_atr,
  trail_atr, w_i) 变体；每变体「清缓存冷算」与「热缓存」两遍 ⇒ 全部共同指标键
  **逐位相等（assertEqual，误差必须 == 0，禁止 approx）**，至少覆盖 sharpe/total_return/
  trades/payoff_ratio/gross_exposure/is_sharpe/oos_sharpe。
- **6b（篡改自动失效锁）**：跑一次填缓存 → 原地 `rows[mid]["close"] *= 1.25` ⇒
  `_rows_fingerprint` 变化 ⇒ 再跑结果**必须**与篡改前不同（绝不返回脏缓存）。
  对照：**同内容不同对象**的拷贝必须命中缓存（结果逐位相同）——内容寻址的正确性。
- **6c（增量提速锁）**：10,000 根 K 线、同一入场结构 20 个出场变体；第 1 次冷启动计时，
  第 2~20 次热跑计时 ⇒ **平均(热) ≤ 0.30 × 冷**。

## 判据怎么才能变红（自证）

- 6a：若缓存返回了**变换过的**值（浮点重算、浅拷贝污染、键撞车），冷热两遍的任一共同键
  不等 ⇒ assertEqual 当场转红。前提自检：16 变体在冷算下的结果**确实互不相同**
  （≥8 个互异结果）——否则「相等」可能是「所有变体都算出同一个东西」的空转绿。
- 6b：前提自检——动量型（价格敏感）因子 + 双向信号，使 mid 点 +25% 的单点篡改
  **必然**改变后续信号与指标（先在断言里证明结果对数据敏感，再看指纹）。
  对照轨证明指纹判据**不会**把同内容不同 id 误判为篡改（不误伤）。
- 6c：因子用**窗口化实现**（O(N·W)，与真实 rsi/bollinger 同族）⇒ 冷启动显著重于
  （纯撮合+指标的）热路径。若 Tier-3 失效（出场变体不再命中信号缓存），热跑退化为
  全量重算 ⇒ 比值 ≈1.0 ≫ 0.30 ⇒ 转红。前提自检：冷跑 trades ≥ 1 且 20 变体结果互异
  ——证明「20 个变体」不是 20 次同一次计算。

纯 Python 3.11 标准库 + 被测模块；合成数据全内存；无网络/LLM/随机；不写运行时目录。
"""
import json
import os
import sys
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import backtest_lib as B  # noqa: E402
import factor_combo  # noqa: E402

SIX_KEYS = ("sharpe", "total_return", "trades", "payoff_ratio", "gross_exposure",
            "is_sharpe", "oos_sharpe")


def _clear_all():
    B.clear_backtest_caches()
    factor_combo.clear_factor_caches()


# ---------------------------------------------------------------------------
# 合成因子（每个测试文件独占前缀名，防 Tier-2 跨文件撞键）
# ---------------------------------------------------------------------------

def _f_ramp_d135a6(closes, p):
    """价格免疫的爬坡因子：z≈1.65 ⇒ 持续 +1 脉冲（保证入场结构恒定）。"""
    return [float(i) for i in range(len(closes))]


def _mk_step_ramp(start_bar):
    """延迟点火的爬坡因子：start_bar 前恒 0（信号静默，让交易落进评估窗 warm 之后）。"""
    def _f(closes, p):
        return [0.0 if i < start_bar else float(i) for i in range(len(closes))]
    return _f


def _mk_windowed(k, w=32):
    """窗口化因子（O(N·W)，与真实 rsi/bollinger 同族的价格敏感因子）。"""
    def _f(closes, p):
        out = []
        for i in range(len(closes)):
            lo = i - w + 1
            start = lo if lo > 0 else 0
            s = 0.0
            for j in range(start, i + 1):
                s += closes[j] * (1.0 + 0.001 * ((j + k) % 5))
            out.append(s / (i + 1 - start))
        return out
    return _f


def _f_mom_d135a6(closes, p):
    """价格动量因子：closes[i] - closes[i-10]（6b 的篡改敏感源）。"""
    return [closes[i] - closes[max(0, i - 10)] for i in range(len(closes))]


_FACTORS_D135A6 = {
    "syn_ramp_d135a6": _f_ramp_d135a6,
    "syn_step130_d135a6": _mk_step_ramp(130),
    "syn_step3400_d135a6": _mk_step_ramp(3400),
    "syn_w0_d135a6": _mk_windowed(0),
    "syn_w1_d135a6": _mk_windowed(1),
    "syn_w2_d135a6": _mk_windowed(2),
    "syn_mom_d135a6": _f_mom_d135a6,
}


def _loader(name):
    return _FACTORS_D135A6.get(name)


def mkrows(closes, lows=None, tf_minutes=5):
    import datetime as dt
    base = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
    rows = []
    prev = closes[0]
    for i, c in enumerate(closes):
        o = prev
        lo = lows[i] if lows is not None else min(o, c) * 0.999
        rows.append({"ts": (base + dt.timedelta(minutes=tf_minutes * i)).isoformat(),
                     "open": o, "high": max(o, c) * 1.001, "low": lo,
                     "close": float(c), "volume": 1000.0})
        prev = c
    return rows


def _spec(params, tf="5m"):
    return {"template": "factor_combo", "symbol": "SYNTHUSDT", "tf": tf,
            "params": params}


def _base_params(weights=(0.2, 0.2, 0.2, 0.4), ramp="syn_step130_d135a6", **over):
    names = ("syn_w0_d135a6", "syn_w1_d135a6", "syn_w2_d135a6", ramp)
    p = {"factors": [{"name": n, "weight": w, "direction": 1}
                     for n, w in zip(names, weights)],
         "method": "weighted_score", "score_threshold": 0.5, "z_window": 20,
         "direction_mode": "long", "risk_filters": {}}
    p.update(over)
    return p


def _closes_step_wave(flat_bars, n, amp, wave_len, ripple=0.01):
    """前 flat_bars 根严格平盘（⇒ 窗口化因子 z=0、信号静默），之后正弦波动。"""
    import math
    return ([100.0] * flat_bars
            + [100.0 + amp * math.sin((i - flat_bars) / wave_len) + ripple * (i % 7)
               for i in range(flat_bars, n)])


def _run(rows, spec):
    with mock.patch.object(factor_combo, "_load_factor_function", side_effect=_loader):
        return B.run_backtest(rows, spec, mode="full")


# ---------------------------------------------------------------------------
# 6a 逐位等价锁
# ---------------------------------------------------------------------------

class TestCacheBitwiseEquivalence(unittest.TestCase):
    """16 个 (sl, tp, trail, sl_atr, tp_atr, trail_atr, w_i) 变体 × 冷/热两遍逐位相等。"""

    def _variants(self):
        vs = []
        for k in range(16):
            v = {"sl": 0.02 + 0.001 * k, "tp": 0.06 + 0.002 * k,
                 "trail": 0.02 + 0.001 * (k % 5),
                 "sl_atr": 1.0 + 0.15 * k, "tp_atr": 3.0 + 0.3 * k,
                 "trail_atr": 1.5 + 0.1 * (k % 7)}
            if k % 4 == 3:      # 每 4 个变体动一次 w_i（Tier-3 miss、Tier-2 命中路径）
                v["_weights"] = (0.25, 0.15, 0.2, 0.4 + 0.01 * k)
            vs.append(v)
        return vs

    def _rows_6a(self):
        """130 根平盘（信号静默）+ 正弦波动；1h ⇒ ppy≈8766 ⇒ 评估窗 ~10 天，sharpe 有效。
        入场 = bar 131（step-ramp 在 130 点火），warm = 119 ⇒ 交易落在评估窗内。"""
        closes = _closes_step_wave(130, 360, amp=3.0, wave_len=30)
        return mkrows(closes, tf_minutes=60)

    def test_6a_cold_vs_hot_bitwise_equal(self):
        rows = self._rows_6a()
        results = []
        for v in self._variants():
            weights = v.pop("_weights", (0.2, 0.2, 0.2, 0.4))
            spec = _spec(_base_params(weights=weights, **v), tf="1h")
            _clear_all()
            cold = _run(rows, spec)                      # 冷算（两级缓存全空）
            hot = _run(rows, spec)                       # 热缓存（不清直接跑）
            common = sorted(set(cold) & set(hot))
            self.assertTrue(common)
            for k in common:
                self.assertEqual(hot[k], cold[k],
                                 f"变体 {v} 键 {k} 冷热不等：{cold[k]!r} != {hot[k]!r}")
            for k in SIX_KEYS:
                self.assertIn(k, common, f"共同键缺 {k}")
            results.append(cold)
        # 前提自检：变体确实互不相同（否则「相等」是空转绿）
        distinct = len({json.dumps(r, sort_keys=True, default=str) for r in results})
        self.assertGreaterEqual(distinct, 8,
                                f"16 个变体只有 {distinct} 种互异结果 ⇒ 变体退化，判据空转")

    def test_6a_spec_named_seven_keys_actually_differ_across_variants(self):
        """SPEC 点名的 7 键至少在一个维度上真的在变（证明比较的不是死数据）。"""
        rows = self._rows_6a()
        seen = {k: set() for k in SIX_KEYS}
        for v in self._variants():
            weights = v.pop("_weights", (0.2, 0.2, 0.2, 0.4))
            _clear_all()
            out = _run(rows, _spec(_base_params(weights=weights, **v), tf="1h"))
            for k in SIX_KEYS:
                seen[k].add(out[k])
        live = [k for k, s in seen.items() if len(s) > 1]
        self.assertGreaterEqual(len(live), 4,
                                f"7 键几乎全是常数 { {k: len(s) for k, s in seen.items()} } ⇒ 判据可疑")


# ---------------------------------------------------------------------------
# 6b 篡改自动失效锁
# ---------------------------------------------------------------------------

class TestCacheTamperInvalidation(unittest.TestCase):

    def _spec_mom(self):
        return _spec({"factors": [{"name": "syn_mom_d135a6", "weight": 1.0, "direction": 1}],
                      "method": "weighted_score", "score_threshold": 0.8, "z_window": 20,
                      "direction_mode": "dual", "risk_filters": {},
                      "sl": 0.02, "tp": 0.04})

    def _rows_mom(self, n=600):
        import math
        closes = [100.0 + 4.0 * math.sin(i / 18.0) for i in range(n)]
        return mkrows(closes, tf_minutes=60)      # 1h ⇒ ppy≈8766 ⇒ sharpe 窗口有效

    def test_6b_tamper_invalidates_cache(self):
        rows = self._rows_mom()
        spec = self._spec_mom()
        _clear_all()
        orig = _run(rows, spec)                   # 填满三级缓存
        # 对照轨：同内容不同对象 ⇒ 内容寻址命中 ⇒ 逐位相同（不得误伤）
        rows_copy = [dict(r) for r in rows]
        copy_out = _run(rows_copy, spec)
        common = set(orig) & set(copy_out)
        for k in common:
            self.assertEqual(copy_out[k], orig[k],
                             f"同内容不同 id 的 rows 未命中缓存（误伤）：键 {k}")
        # 篡改：原地改 mid 点 close
        fp_before = B._rows_fingerprint(rows)
        rows[len(rows) // 2]["close"] *= 1.25
        fp_after = B._rows_fingerprint(rows)
        self.assertNotEqual(fp_before, fp_after, "单点篡改未改变内容指纹 ⇒ 防篡改设计失效")
        tampered = _run(rows, spec)
        # 绝不返回脏缓存：结果必须与篡改前不同（全字典不等 + 核心指标确实变）
        self.assertNotEqual(tampered, orig, "篡改后返回了与原结果相同的字典 ⇒ 脏缓存读出")
        changed = [k for k in common if isinstance(orig[k], (int, float)) and tampered[k] != orig[k]]
        self.assertTrue(changed, f"篡改后所有数值指标都没变（{sorted(common)[:5]}…）⇒ 信号对数据不敏感，判据空转")
        self.assertTrue(any(k in changed for k in ("gross_exposure", "net_exposure",
                                                   "total_return", "is_total_return",
                                                   "is_win_rate_short", "is_trades")),
                        f"核心敞口/收益指标对 +25% 单点篡改无响应：changed={changed[:8]}")

    def test_6b_this_lock_can_go_red(self):
        """反向锁：把同一 rows 原样重跑，上面的「结果必须不同」判据必须给得出『相同』
        ——证明不等判据对真的篡改才有牙，不是逢跑必红的坏判据。"""
        rows = self._rows_mom()
        spec = self._spec_mom()
        _clear_all()
        a = _run(rows, spec)
        b = _run(rows, spec)          # 未篡改的热跑
        common = set(a) & set(b)
        same = [k for k in common if a[k] == b[k]]
        self.assertGreater(len(same), len(common) * 0.9,
                           "未篡改的两次运行大部分键都不等 ⇒ 引擎不确定，6b 的『不同』判据失义")


# ---------------------------------------------------------------------------
# 6c 增量提速锁
# ---------------------------------------------------------------------------

class TestCacheIncrementalSpeedup(unittest.TestCase):

    def test_6c_hot_runs_le_30pct_of_cold(self):
        """10,000 根 K 线 × 20 个出场变体：mean(hot[2..20]) ≤ 0.30 × cold。

        数据：前 3400 根平盘（信号静默）+ 正弦波动；step-ramp 在 3400 点火 ⇒
        入场 bar 3401 落在评估窗（warm=3333）内。出场键全在 `_EXEC_ONLY_KEYS`
        ⇒ 20 个变体 100% 命中 Tier-3 信号缓存。
        """
        import datetime as dt
        n, flat = 10000, 3400
        closes = _closes_step_wave(flat, n, amp=2.0, wave_len=50)
        base = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
        rows = []
        prev = closes[0]
        for i, c in enumerate(closes):
            o = prev
            rows.append({"ts": (base + dt.timedelta(minutes=5 * i)).isoformat(),
                         "open": o, "high": max(o, c) * 1.002, "low": min(o, c) * 0.998,
                         "close": c, "volume": 1000.0})
            prev = c

        def params_for(v):
            p = _base_params(ramp="syn_step3400_d135a6")
            p.update(v)
            return p

        variants = [{"sl": 0.02 + 0.001 * k, "tp": 0.06 + 0.002 * k,
                     "sl_atr": 1.0 + 0.1 * k, "tp_atr": 3.0 + 0.2 * k,
                     "trail_atr": 1.5 + 0.1 * k} for k in range(20)]

        with mock.patch.object(factor_combo, "_load_factor_function", side_effect=_loader):
            _clear_all()
            t0 = time.perf_counter()
            out0 = _run(rows, _spec(params_for(variants[0])))
            cold = time.perf_counter() - t0
            hot = []
            outs = [out0]
            for k in range(1, 20):
                spec = _spec(params_for(variants[k]))
                t0 = time.perf_counter()
                outs.append(_run(rows, spec))
                hot.append(time.perf_counter() - t0)
        # 前提自检：变体真的在变（结果互异）且冷跑在评估窗内有真实交易
        distinct = len({json.dumps(o, sort_keys=True, default=str) for o in outs})
        self.assertGreaterEqual(distinct, 10, f"20 个出场变体只有 {distinct} 种互异结果 ⇒ 判据空转")
        self.assertGreaterEqual(out0["trades"], 1, "冷跑评估窗内没有产出交易 ⇒ 出场变体无意义")
        hot_mean = sum(hot) / len(hot)
        self.assertLessEqual(hot_mean, 0.30 * cold,
                             f"提速不足：cold={cold:.4f}s, hot_mean={hot_mean:.4f}s, "
                             f"ratio={hot_mean / cold:.3f} > 0.30（Tier-3 出场变体命中失效？）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
