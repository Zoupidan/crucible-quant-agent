#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-135 / UPGRADE v5.0 验收锁 A3 —— ATR 动态出场与零未来函数锁。

## 锁什么（SPEC §5.1 第 3 条，原文判据）

两段价格**均值相同**但波动率（ATR）相差 3 倍的 K 线，跑 `{"sl_atr": 1.5, "tp_atr": 4.5,
"trail_atr": 2.0}`。硬判据：
① 正常产出交易，且**实际止损幅度与动态杠杆随 ATR 成比例自适应缩放**；
② `audit_lookahead.py` 全部项 `FAIL == []`（零前视偏差）。

## 可观测口径（判据落在哪，先读码再断言）

撮合层建仓时刻锁定单笔出场几何（backtest_lib.py ~:1399-1421，v5.0 §2.2.1）：
    rel_atr      = clamp(atr14[i-1] / open[i], 0.002, 0.15)      # 只读已收盘 i-1，零前视
    active_sl    = sl_atr * rel_atr
    leverage     = clamp(target_risk_pct / active_sl, min_lev, max_lev)   # 恒定风险 R 单元
退出价 exit_price = min(open, entry*(1-active_sl))（多头 sl 盘中触发）。
⇒ 本锁的判据：
  a. 逐位精确：`exit_price == round(entry*(1-sl_atr*rel_atr), 6)`、`mae == dist`、
     `leverage == round(target_risk/dist, 2)` —— 预测值用**被测引擎同一实现**
     `B._compute_atr14`（判据只能有一份实现）复算，任何「ATR 没接上/读错 bar/ clamp 丢失」
     都让等式转红；
  b. 比例性：`dist_high/dist_low == rel_atr_high/rel_atr_low ∈ [2.6, 3.4]`（数据 ATR 恰 3 倍：
     TR = drift + 2*wick，两段只差一个 3× 乘子）；
  c. 杠杆反向缩放：`|lev*dist − target_risk_pct| ≤ 0.002`（2dp 舍入容差）且 lev_low > lev_high。
  若实现退化为固定百分比止损（无视 ATR），(a) 的等式与 (b) 的比例同时转红。

## 判据怎么才能变红（自证）

- (a) 的预测若与实现脱节（比如我复算用的公式和引擎不同），mae/exit_price/leverage 三条
  独立等式**不可能同时碰巧成立**——三条互相印证。
- 前提显式断言：两段 closes 均值逐位相同（「均值相同」是规格前提）；每段恰好 1 笔交易、
  exit_kind=="sl"（没有止损发生的场景判据空转）。
- ② 进程内执行 `agent/audit_lookahead.py`（D-135-RW 起改用只读数据桩，见测试方法
  docstring——原子进程形态会经 `data.get_bars` 的 TTL 刷新写真实 1d 缓存），断言
  无 SystemExit(1) 且输出无失败项标记——审计自身失败会让本测试转红。

纯 Python 3.11 标准库 + 被测模块；合成数据全内存；无网络/LLM/随机；不写运行时目录。
（audit 段只读本地数据缓存与插件目录。）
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

SL_ATR, TP_ATR, TRAIL_ATR = 1.5, 4.5, 2.0
N_BARS = 120
CRASH_BAR = 55          # 工程化触损 bar（≥ warm=39 ⇒ out["trades"] 可见）
TARGET_RISK = 0.025     # config.LEVERAGE_CONFIG["target_risk_pct"]（与 run_backtest 同源）
LEV_TOL = 0.002         # trades_detail["leverage"] 舍入到 2dp 的容差


# ---------------------------------------------------------------------------
# 合成数据：均值相同的两段，波动率恰 3 倍（TR = drift + 2*wick）
# ---------------------------------------------------------------------------

def mkrows(closes, wick, lows_override=None):
    import datetime as dt
    base = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
    rows = []
    prev = closes[0]
    for i, c in enumerate(closes):
        o = prev
        lo = c - wick
        if lows_override and i in lows_override:
            lo = lows_override[i]
        rows.append({"ts": (base + dt.timedelta(minutes=5 * i)).isoformat(),
                     "open": o, "high": max(o, c) + wick, "low": lo,
                     "close": float(c), "volume": 1000.0})
        prev = c
    return rows


def f_step_ramp_d135a3(closes, p):
    """前 45 根恒 0（信号静默，让 ATR 完成 14 根预热），之后线性爬坡 ⇒ z=3.0 ⇒ bar46 起脉冲 +1。"""
    return [0.0 if i < 45 else float(i) for i in range(len(closes))]


_FACTORS_D135A3 = {"syn_step_ramp_d135a3": f_step_ramp_d135a3}


def _loader(name):
    return _FACTORS_D135A3.get(name)


def _spec_params():
    return {"factors": [{"name": "syn_step_ramp_d135a3", "weight": 1.0, "direction": 1}],
            "method": "weighted_score", "score_threshold": 0.5, "z_window": 20,
            "direction_mode": "long", "risk_filters": {},
            "sl_atr": SL_ATR, "tp_atr": TP_ATR, "trail_atr": TRAIL_ATR}


def _spec():
    return {"template": "factor_combo", "symbol": "SYNTHUSDT", "tf": "5m",
            "params": _spec_params()}


def _build_segment(mult):
    """mult=1 低波段 / mult=3 高波段。drift=0.05*mult, wick=0.25*mult，均值恒 100。

    入场 bar 不硬编码：由同一信号路径（compute_signals, _signal_mode="pulse"）
    的首次非零脉冲推得（撮合语义 = 脉冲次根开盘建仓），消除时序漂移脆弱性。
    """
    drift = 0.05 * mult
    wick = 0.25 * mult
    start = 100.0 + drift * (N_BARS - 1) / 2.0
    closes = [start - drift * i for i in range(N_BARS)]   # 缓慢单调下行（不触发 trail/tp）
    rows = mkrows(closes, wick)
    with mock.patch.object(factor_combo, "_load_factor_function", side_effect=_loader):
        sig = factor_combo.compute_signals(rows, [float(r["close"]) for r in rows],
                                           dict(_spec_params(), _signal_mode="pulse"),
                                           family="factor_combo")
    first = next(i for i, v in enumerate(sig) if v != 0)
    entry_bar = first + 1                     # sig[i] 基于 close_i，仓位 open[i+1] 起生效
    # 用引擎同一实现预测 sl_px，再把触损 bar 的 low 精确钉在该价位上
    atr = B._compute_atr14([float(r["high"]) for r in rows],
                           [float(r["low"]) for r in rows],
                           [float(r["close"]) for r in rows])
    entry = rows[entry_bar]["open"]
    rel = min(max(atr[entry_bar - 1] / entry, 0.002), 0.15)
    dist = SL_ATR * rel
    sl_px = entry * (1.0 - dist)
    rows = mkrows(closes, wick, lows_override={CRASH_BAR: sl_px})
    return rows, {"entry": entry, "rel": rel, "dist": dist, "sl_px": sl_px,
                  "entry_bar": entry_bar, "closes": closes, "wick": wick}


class _SimSpy:
    def __init__(self):
        self.td = None
        self._orig = B._simulate

    def __call__(self, rows, sig, **kw):
        res = self._orig(rows, sig, **kw)
        self.td = list(res.trades_detail)
        return res


def _run_segment(mult):
    rows, pred = _build_segment(mult)
    B.clear_backtest_caches()
    factor_combo.clear_factor_caches()
    spy = _SimSpy()
    with mock.patch.object(factor_combo, "_load_factor_function", side_effect=_loader), \
         mock.patch.object(B, "_simulate", side_effect=spy):
        out = B.run_backtest(rows, _spec(), mode="full")
    return out, spy.td, pred


# ---------------------------------------------------------------------------
# 主判据
# ---------------------------------------------------------------------------

class TestAtrAdaptiveExits(unittest.TestCase):

    def test_premise_same_mean_3x_vol(self):
        """规格前提：两段均值相同、TR 相差恰 3 倍（数据侧自检）。"""
        lo = _build_segment(1.0)[1]
        hi = _build_segment(3.0)[1]
        mean_lo = sum(lo["closes"]) / len(lo["closes"])
        mean_hi = sum(hi["closes"]) / len(hi["closes"])
        self.assertAlmostEqual(mean_lo, mean_hi, places=9, msg="两段均值不同 ⇒ 违反规格前提")
        self.assertAlmostEqual((hi["wick"] * 2 + 0.15) / (lo["wick"] * 2 + 0.05), 3.0, places=9)
        self.assertAlmostEqual(hi["dist"] / lo["dist"], 3.0, delta=0.35,
                               msg="预测止损距离未随数据 ATR 缩放 ⇒ 前提 broken")

    def _one_segment(self, mult, tag):
        out, td, pred = _run_segment(mult)
        self.assertEqual(len(td), 1, f"[{tag}] 应恰有 1 笔交易（正常产出交易）")
        t = td[0]
        self.assertEqual(t["exit_kind"], "sl", f"[{tag}] 该笔必须由 ATR 止损离场")
        # (a) 逐位精确：退出价 = entry*(1 - sl_atr*rel_atr)，mae = dist，lev = risk/dist
        self.assertEqual(t["exit_price"], round(pred["sl_px"], 6),
                         f"[{tag}] 退出价 ≠ 预测 ATR 止损价 ⇒ ATR 出场几何没接上")
        self.assertLess(abs(t["mae"] - pred["dist"]), 5e-6,
                        f"[{tag}] mae {t['mae']} ≠ 预测止损距离 {pred['dist']}")
        self.assertLess(abs(t["leverage"] * pred["dist"] - TARGET_RISK), LEV_TOL,
                        f"[{tag}] lev*dist = {t['leverage'] * pred['dist']} ≠ 恒定风险 {TARGET_RISK}")
        self.assertEqual(out["trades"], 1, f"[{tag}] 评估窗交易数应为 1")
        return t, pred

    def test_stop_distance_and_leverage_scale_with_atr(self):
        """硬判据 ①：止损距离随 ATR 缩放（≈3×），杠杆反向缩放（恒定风险 R 单元）。"""
        t_lo, p_lo = self._one_segment(1.0, "LOW")
        t_hi, p_hi = self._one_segment(3.0, "HIGH")
        # (b) 比例性：引擎实际用的 rel_atr 比值 = dist 比值 ≈ 3
        ratio = p_hi["dist"] / p_lo["dist"]
        self.assertGreaterEqual(ratio, 2.6, f"高波段止损距离未按 ~3× 放大（ratio={ratio:.3f}）")
        self.assertLessEqual(ratio, 3.4, f"高波段止损距离放大过度（ratio={ratio:.3f}）")
        # (c) 杠杆反向缩放
        self.assertGreater(t_lo["leverage"], t_hi["leverage"],
                           "高波动应降杠杆、低波动应升杠杆（恒定风险单元被破坏）")
        # 预测杠杆与实际杠杆一致（等式第三重印证）
        self.assertEqual(t_lo["leverage"], round(TARGET_RISK / p_lo["dist"], 2))
        self.assertEqual(t_hi["leverage"], round(TARGET_RISK / p_hi["dist"], 2))

    def test_this_lock_can_go_red(self):
        """反向锁：把 ATR 系数换成另一个值，同一条等式必须给得出不同的预测价
        ——证明 exit_price==预测 的判据不是「任何价格都绿」的空转判据。"""
        rows_lo, p_lo = _build_segment(1.0)
        atr = B._compute_atr14([float(r["high"]) for r in rows_lo],
                               [float(r["low"]) for r in rows_lo],
                               [float(r["close"]) for r in rows_lo])
        entry = rows_lo[p_lo["entry_bar"]]["open"]
        rel = min(max(atr[p_lo["entry_bar"] - 1] / entry, 0.002), 0.15)
        px_15 = entry * (1.0 - 1.5 * rel)
        px_30 = entry * (1.0 - 3.0 * rel)
        self.assertNotEqual(round(px_15, 6), round(px_30, 6),
                            "判据对 sl_atr 的变化不敏感 ⇒ (a) 的等式无变红能力")


class TestZeroLookaheadAudit(unittest.TestCase):
    """硬判据 ②：audit_lookahead 全部项 FAIL == []。"""

    def test_audit_lookahead_fail_empty(self):
        """D-135-RW（2026-11-13）：由子进程改为**进程内执行 + 只读数据桩**。

        原以子进程跑 `agent/audit_lookahead.py`，其真实数据校验段（:65
        `data.get_bars("BTCUSDT","1d")`）在 CRYPTO_STALE_TF（86400s）过期时刷新并
        **写真实 `data\\crypto_perp\\1d\\BTCUSDT.csv`**（闸门15 子进程日志实证
        open.tmp+rename×2；24h 一红，此前被 d084 的红掩盖）。audit_lookahead 属
        禁区文件，不为测试改它；改为进程内 exec + `data.get_bars` 只读桩（
        `_load_cache` 解析实盘缓存：同内容、零刷新、零外发、零写盘），T1~T9
        判据全部原样跑。判据不变：无 SystemExit(1)（FAIL==[]）且输出含"全部通过"。
        """
        import importlib.util
        import io as _io
        from contextlib import redirect_stdout
        import data as _data

        real_csv = os.path.join(ROOT, "data", "crypto_perp", "1d", "BTCUSDT.csv")
        cached_rows = _data._load_cache(real_csv)
        self.assertTrue(cached_rows,
                        "1d 实盘缓存缺失——只读桩无法供数（不退化为刷新写实盘）")
        spec_ = importlib.util.spec_from_file_location(
            "_d135_audit_lookahead", os.path.join(AGENT, "audit_lookahead.py"))
        mod = importlib.util.module_from_spec(spec_)
        buf = _io.StringIO()
        exit_code = 0
        with mock.patch.object(_data, "get_bars",
                               lambda sym, tf, window=None: (cached_rows, "cache[readonly]")):
            with mock.patch.object(sys, "stdout", buf), \
                    mock.patch.object(sys, "stderr", buf):
                try:
                    spec_.loader.exec_module(mod)   # 成功路径：跑完不退出
                except SystemExit as exc:           # 失败路径：sys.exit(1)
                    exit_code = exc.code or 0
        self.assertEqual(exit_code, 0,
                         f"audit_lookahead 退出码 {exit_code}\n{buf.getvalue()[-2000:]}")
        self.assertNotIn("❌", buf.getvalue(), f"审计存在失败项:\n{buf.getvalue()[-2000:]}")
        self.assertIn("全部通过", buf.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
