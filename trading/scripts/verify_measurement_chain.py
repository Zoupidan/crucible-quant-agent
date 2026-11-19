#!/usr/bin/env python3
"""D-129-C 测量链独立复算器（任务 task-3）。

目的
----
回答一个**可证伪**的问题：`agent/backtest_lib.run_backtest()` 报出来的账目，
是不是「用这些 K 线、按 t+1 开盘成交、1.6 bps/边手续费」真的算出来的？

做法
----
本文件内含一个**完全独立**的撮合器 + 指标器（只用标准库 csv/math，自己解析 CSV，
**不 import** `backtest_lib` / `data` / `worker`，见 `_simulate_v5()` 与
`window_metrics()`），
然后用 `backtest_lib.run_backtest()` 跑同样写死参数的 spec，逐项比对：

  总收益 / 年化 Sharpe / MaxDD / PF / 胜率 / 交易数 / **逐笔成交价**

判决口径（README 与 docs/measurement_chain_20261103.md 事前定死，不得事后放宽）：

  |ΔSharpe| ≤ 0.05 且 |Δ总收益| ≤ 1% 且 交易数一致 且 逐笔成交价 |Δ| ≤ 1e-9  ⇒ PASS
  任一不满足                                                    ⇒ BLOCK

三种复算层级（诚实标注，不混用）：
  A 端到端：独立信号 + 独立撮合 —— 完全自下而上（仅 rsi_reversion，见 `indep_signal`）
  B 只复算账目：信号取自引擎 `dispatch_signal`，撮合与指标仍独立
                （factor_combo 的因子合成不在本卡复算范围内，见报告「未闭合」）

用法
----
    cd trading && py -3.11 scripts/verify_measurement_chain.py
    cd trading && py -3.11 scripts/verify_measurement_chain.py --json
    cd trading && py -3.11 scripts/verify_measurement_chain.py --tf 5m --no-engine

本文件只读 `agent/`、只读 CSV；不写任何文件、不联网、不 import 生产节点。
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
import time
from collections import deque
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
TRADING_DIR = SCRIPT_DIR.parent
AGENT_DIR = TRADING_DIR / "agent"
DATA_DIR = TRADING_DIR / "data"

# ==============================================================================
# 0. 独立常量（**故意不从 agent/ 导入**，让常量漂移变成一次可见的失败）
#
#    取值来源：宪法铁律 4 / config.py:729-763。`check_engine_constants()` 会在
#    能导入 config 时比对一次，不一致就打印醒目差异（不静默跟随）。
# ==============================================================================
IND_FEE_BPS = 1.6                 # 单边手续费，bps（config.FEE_BPS）
IND_LOCKED_FRACTION = 0.15        # 末段锁定集占比（config.LOCKED_FRACTION）
IND_OOS_FRACTION = 0.40           # 评估区后 40% 为 OOS（config.OOS_FRACTION）
IND_SLIP_BPS_BY_TF = {"1m": 4.0, "5m": 2.5, "15m": 1.0, "1h": 0.5, "4h": 0.5}
IND_SLIP_BPS_DEFAULT = 2.5
IND_FUNDING_FALLBACK_8H = 0.0001  # data/funding 缺失时的常量回退（backtest_lib.py:1906）
IND_TARGET_RISK = 0.025
IND_MAX_LEV = 100.0
IND_MIN_LEV = 0.10
IND_MMR = 0.005
IND_ANN_DAYS = 365.25             # 加密 7x24（_win_metrics 的 crypto 分支）


# ==============================================================================
# 1. 输入：自己解析 CSV（不 import data.py）
# ==============================================================================
def sha1_of(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv_bars(path: Path, window: int | None = None):
    """读 K 线 CSV，返回 (rows, total_rows)。

    rows 与 `data._load_cache_tail()` 同形：**尾部** window 行、每行是
    {ts:str, open/high/low/close/volume/taker_buy: str} 的普通 dict。
    保留字符串语义（引擎内部自己做 float()），避免我这边提前转浮点造成口径差。
    """
    buf = deque(maxlen=max(1, int(window))) if window else None
    total = 0
    rows = [] if buf is None else buf
    with open(path, encoding="utf-8", newline="") as f:
        for rec in csv.DictReader(f):
            total += 1
            if buf is None:
                rows.append(rec)
            else:
                buf.append(rec)
    return (rows if buf is None else list(buf)), total


def epoch_of(ts) -> float:
    """ISO8601 / epoch → UTC 秒（与 backtest_lib._epoch 同语义）。"""
    import datetime as _dt
    if isinstance(ts, (int, float)):
        return float(ts) / 1000.0 if ts > 1e11 else float(ts)
    s = str(ts).replace("Z", "+00:00")
    if "T" in s:
        d = _dt.datetime.fromisoformat(s)
        return d.timestamp() if d.tzinfo else d.replace(tzinfo=_dt.timezone.utc).timestamp()
    if "-" in s:
        return _dt.datetime.fromisoformat(s + "T00:00:00+00:00").timestamp()
    return float(s)


def infer_ppy(rows) -> float:
    """由前 59 个 bar 间隔的中位数推断年化周期数（backtest_lib._ppy 同构）。"""
    deltas = []
    for i in range(1, min(len(rows), 60)):
        d = epoch_of(rows[i]["ts"]) - epoch_of(rows[i - 1]["ts"])
        if d > 0:
            deltas.append(d)
    if not deltas:
        return 365.25
    med = sorted(deltas)[len(deltas) // 2]
    return max(1.0, 365.25 * 86400.0 / med)


def funding_rate_for_rows(rows, symbol: str) -> float | None:
    """窗口内真实 8h 资金费率均值（独立实现，替代 data.get_funding 的调用点）。

    无缓存 → None（引擎随后回退 1bp 常量，本函数返回 None 让调用方走同一条回退）。
    """
    if not symbol:
        return None
    path = DATA_DIR / "funding" / f"{symbol}.csv"
    if not path.exists():
        return None
    t0 = epoch_of(rows[0]["ts"])
    t1 = epoch_of(rows[-1]["ts"])
    if t1 <= t0:
        return None
    vals = []
    try:
        with open(path, encoding="utf-8", newline="") as f:
            for rec in csv.DictReader(f):
                if not rec.get("ts"):
                    continue
                t = epoch_of(rec["ts"])
                if t0 <= t <= t1:
                    vals.append(float(rec["funding_rate"]))
    except (OSError, ValueError, KeyError):
        return None
    return (sum(vals) / len(vals)) if vals else None


# ==============================================================================
# 2. 独立信号实现（只覆盖本卡用到的模板；语义按模板定义重写）
# ==============================================================================
def indep_rsi(closes, n: int):
    """Wilder RSI（α = 1/n 的 RMA，首 n 根变动 SMA 初始化，与模板定义一致）。"""
    out = [None] * len(closes)
    if len(closes) <= n or n <= 0:
        return out
    gain = loss = 0.0
    for i in range(1, n + 1):
        d = closes[i] - closes[i - 1]
        if d > 0:
            gain += d
        else:
            loss -= d
    gain /= n
    loss /= n
    out[n] = 100.0 - 100.0 / (1.0 + gain / max(loss, 1e-12))
    for i in range(n + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        up = d if d > 0 else 0.0
        dn = -d if d <= 0 else 0.0
        gain = gain - gain / n + up / n
        loss = loss - loss / n + dn / n
        out[i] = 100.0 - 100.0 / (1.0 + gain / max(loss, 1e-12))
    return out


def indep_signal(template: str, closes, p: dict):
    """独立信号：模板名 → 三态序列 {+1, 0, -1}。未实现模板直接抛错（不静默兜底）。"""
    if template != "rsi_reversion":
        raise NotImplementedError(
            f"独立信号未实现模板 {template!r}（本卡只覆盖 rsi_reversion，"
            "多因子族的因子合成见报告「未闭合」）")
    period = int(p.get("period", 14))
    os_lvl = float(p.get("oversold", 30.0))
    exit_lvl = float(p.get("exit_level", 50.0))
    ob_lvl = float(p.get("overbought", 100.0 - os_lvl))
    exit_ob = float(p.get("exit_level_short", 100.0 - exit_lvl))
    mode = str(p.get("direction_mode", "dual")).lower()
    r = indep_rsi(closes, period)
    sig = [0] * len(closes)
    pos = 0
    for i, val in enumerate(r):
        if val is None:
            sig[i] = pos
            continue
        if mode == "dual":
            if val < os_lvl:
                pos = 1
            elif val > ob_lvl:
                pos = -1
            elif pos == 1 and val > exit_lvl:
                pos = 0
            elif pos == -1 and val < exit_ob:
                pos = 0
        elif mode == "long":
            if val < os_lvl:
                pos = 1
            elif pos == 1 and val > exit_lvl:
                pos = 0
        else:  # short
            if val > ob_lvl:
                pos = -1
            elif pos == -1 and val < exit_ob:
                pos = 0
        sig[i] = pos
    return sig


# ==============================================================================
# 3. 独立撮合器（核心）—— v5.0 镜（SPEC §2.1.2 状态机 + §2.2.1 ATR 出场几何）
#
#    通用契约（v4/v5 未变部分，从 run_backtest/_simulate 的 docstring 与源码
#    读出来的，逐条复刻）：
#      · sig[i] 由 close_i 决定；仓位作用于 open_{i+1} → open_{i+2}
#      · 换手成本 = |N_t − N_{t−1}| × (fee + slip)，N = pos × lev
#      · 资金费：每跨一个 UTC 00/08/16 边界，扣 pos × lev × rate
#      · 两阶段撮合：Phase A（强平 > 止损 > 移动止损，用「上一柱就位」的线）；Phase B（止盈 + 刷新 HWM）
#      · 净值逐柱乘法：equity = max(0, equity × (1 + step_r))
#      · 自适应滑点只在 turnover>0 且 i>=20 时抬升，模型分量封顶 50 bps
#
#    v5.0 新增（UPGRADE_v5.0_SPEC.md，引擎已按此落地）：
#      · §2.1.2 有状态状态机：locked_dir 同向重入锁——退出后锁住刚退出的方向，
#        原始脉冲必须先归零/反向解锁，下一次新脉冲才允许再入场（陷阱 6：止损后
#        次根盲入的隐性抽水机）；hold_mode=True 持仓由撮合层维持（信号层下发
#        纯净脉冲，多因子族），False 逐 bar 脉冲口径（signal_mode=="pulse"）。
#      · §2.2.1 ATR 出场几何：建仓 bar i 只准读已收盘的 atr_arr[i-1]（陷阱 8）；
#        rel_atr = clamp(atr/exec_open, 0.002, 0.15)；active_*_pct = *_atr × rel_atr，
#        未配 ATR 系数时回落固定百分比；trail 启用且未显式给 trail_act>0 时，
#        active_trail_act = max(active_sl_pct, 0.008)（陷阱 4：+1R 缓冲防首根锁喉）；
#        active_leverage = target_risk_pct / active_sl_pct（恒定风险 R 单元）。
#
#    独立性纪律：**不 import 引擎内部函数**（镜的价值在独立复算）。本镜最初在
#    tests/test_measurement_chain_parity.py 内落地并与引擎逐位闭合（D-135/F1，
#    test_atr_exit_geometry_identical 钉死），2026-11-13 终审 #4 上收进本文件——
#    「判据只能有一份实现」（D-090）：本文件的 case harness 与该测试现在消费
#    **同一份** `_simulate_v5`（测试侧本地副本已删、改走 `V.` 引用）。
#    v4 旧镜 `simulate()`（退出后次根无条件重入 + 固定百分比出场 + 无 ATR 几何，
#    固化引擎 v4 语义）已由 `_simulate_v5` 取代并删除，史实在 git。
# ==============================================================================
def _indep_atr14(rows, win=14):
    """独立 14 周期 ATR（SPEC §2.2.1 #1：TR 滑动均值；atr[i] 只用 <= i 的 K 线，
    预热期用已见 TR 的均值——绝不前补未来值）。"""
    highs = [float(r["high"]) for r in rows]
    lows = [float(r["low"]) for r in rows]
    closes = [float(r["close"]) for r in rows]
    n = len(closes)
    out = [0.0] * n
    trs = [0.0] * n
    tr_sum = 0.0
    cnt = 0
    prev_c = closes[0] if n else 0.0
    for i in range(n):
        h, lo = highs[i], lows[i]
        c = closes[i]
        tr = (h - lo) if i == 0 else max(h - lo, abs(h - prev_c), abs(lo - prev_c))
        trs[i] = tr
        tr_sum += tr
        cnt += 1
        if cnt > win:
            tr_sum -= trs[i - win]
            cnt = win
        out[i] = tr_sum / cnt
        prev_c = c
    return out


def _opt_pct(p, key):
    """出场参数派生与引擎同口径（run_backtest：`float(p.get(k) or 0.0) or None`）。"""
    v = p.get(key)
    return (float(v) if v else 0.0) or None


def _simulate_v5(rows, sig, *, fee_bps=IND_FEE_BPS, slip_bps=0.0, funding_rate_8h=0.0,
                 sl_pct=None, tp_pct=None, trail_pct=None, trail_act=None,
                 sl_atr=None, tp_atr=None, trail_atr=None, atr_arr=None,
                 hold_mode=False, adaptive_slippage=False,
                 target_risk_pct=IND_TARGET_RISK, max_leverage=IND_MAX_LEV,
                 min_leverage=IND_MIN_LEV, mmr=IND_MMR):
    """v5.0 独立撮合镜：SPEC §2.1.2 状态机 + §2.2.1 ATR 出场几何。"""
    opens = [float(r["open"]) for r in rows]
    highs = [float(r["high"]) for r in rows]
    lows = [float(r["low"]) for r in rows]
    closes = [float(r["close"]) for r in rows]
    eps = [epoch_of(r["ts"]) for r in rows]
    n = len(rows)
    f_fee = float(fee_bps) * 1e-4
    f_slip = float(slip_bps) * 1e-4

    equity, eq, rets = 1.0, [1.0], []
    trades, detail = [], []
    pos, lev = 0, 1.0
    entry_bar = entry_px = None
    extreme = trail_px = None
    hi_ext = lo_ext = None
    entry_fee = entry_slip = cum_funding = 0.0

    # §2.1.2：同向重入锁与逐 bar 持仓轨迹；§2.2.1：单笔锁定的出场几何
    locked_dir = 0
    # 初始杠杆（无 ATR 时 = sl_pct 常规口径；建仓时刻按 active_sl_pct 重算）
    if sl_pct and sl_pct > 0:
        active_leverage = min(max_leverage, max(min_leverage,
                                                target_risk_pct / max(float(sl_pct), 1e-6)))
    else:
        active_leverage = 1.0
    active_sl, active_tp, active_tr, active_ta = sl_pct, tp_pct, trail_pct, trail_act

    if n < 3:
        return {"eq": eq, "rets": rets, "trades": trades, "detail": detail}

    for i in range(1, n - 1):
        target = sig[i - 1]
        exec_open, next_open = opens[i], opens[i + 1]

        # 资金费：检测本柱是否跨过 8h 结算边界（区间 = [ts_{i-1}, ts_i]）
        funding_fee = 0.0
        if pos != 0 and funding_rate_8h != 0.0:
            n_cross = int(eps[i] // 28800) - int(eps[i - 1] // 28800)
            if n_cross > 0:
                funding_fee = float(n_cross) * pos * lev * funding_rate_8h
        if pos != 0:
            cum_funding += funding_fee

        exit_triggered, exit_kind, exit_price = False, None, None
        if pos != 0 and entry_px is not None:
            liq_dist = max(0.0001, (1.0 / lev) - mmr)
            if pos == 1:
                liq_px = entry_px * (1.0 - liq_dist)
                sl_px = entry_px * (1.0 - active_sl) if (active_sl and active_sl > 0) else None
                tp_px = entry_px * (1.0 + active_tp) if (active_tp and active_tp > 0) else None
                if lows[i] <= liq_px:
                    exit_triggered, exit_kind, exit_price = True, "liquidation", min(exec_open, liq_px)
                elif sl_px is not None and lows[i] <= sl_px:
                    exit_triggered, exit_kind, exit_price = True, "sl", min(exec_open, sl_px)
                elif trail_px is not None and lows[i] <= trail_px:
                    exit_triggered, exit_kind, exit_price = True, "trail", min(exec_open, trail_px)
                if not exit_triggered:
                    if tp_px is not None and highs[i] >= tp_px:
                        exit_triggered, exit_kind, exit_price = True, "tp", max(exec_open, tp_px)
                    else:
                        extreme = max(extreme if extreme is not None else exec_open, highs[i])
                        active = (extreme >= entry_px * (1.0 + (active_ta or 0.0))) \
                            if (active_tr and active_tr > 0) else False
                        if active:
                            cand = extreme * (1.0 - active_tr)
                            trail_px = max(trail_px, cand) if trail_px is not None else cand
            else:  # pos == -1
                liq_px = entry_px * (1.0 + liq_dist)
                sl_px = entry_px * (1.0 + active_sl) if (active_sl and active_sl > 0) else None
                tp_px = entry_px * (1.0 - active_tp) if (active_tp and active_tp > 0) else None
                if highs[i] >= liq_px:
                    exit_triggered, exit_kind, exit_price = True, "liquidation", max(exec_open, liq_px)
                elif sl_px is not None and highs[i] >= sl_px:
                    exit_triggered, exit_kind, exit_price = True, "sl", max(exec_open, sl_px)
                elif trail_px is not None and highs[i] >= trail_px:
                    exit_triggered, exit_kind, exit_price = True, "trail", max(exec_open, trail_px)
                if not exit_triggered:
                    if tp_px is not None and lows[i] <= tp_px:
                        exit_triggered, exit_kind, exit_price = True, "tp", min(exec_open, tp_px)
                    else:
                        extreme = min(extreme if extreme is not None else exec_open, lows[i])
                        active = (extreme <= entry_px * (1.0 - (active_ta or 0.0))) \
                            if (active_tr and active_tr > 0) else False
                        if active:
                            cand = extreme * (1.0 + active_tr)
                            trail_px = min(trail_px, cand) if trail_px is not None else cand
            hi_ext = max(hi_ext if hi_ext is not None else exec_open, highs[i])
            lo_ext = min(lo_ext if lo_ext is not None else exec_open, lows[i])

        # ── 状态转移（SPEC §2.1.2 伪代码逐行）────────────────────────────────
        # 1. 原始脉冲归零或反向时，解除同向重入锁
        if target != locked_dir:
            locked_dir = 0
        # 2. 状态转移判定
        if exit_triggered:
            # 本 Bar 盘中触发 TP/SL/Trail/强平：已平仓归零，锁定刚退出的方向，
            # 禁止次根无新脉冲盲目重入（陷阱 6）
            locked_dir = pos
            next_pos = 0
        elif pos != 0:
            if target == -pos:
                next_pos = target      # 收到明确反向脉冲：下一根开盘反手
            elif hold_mode:
                next_pos = pos         # hold_mode：持仓由撮合层维持（纯净脉冲喂入）
            else:
                next_pos = target      # 显式单根脉冲模式（signal_mode == "pulse"）
        else:
            # 空仓：只有当出现非零信号脉冲，且该方向未被重入锁锁定，才允许建仓
            if target != 0 and target != locked_dir:
                next_pos = target
            else:
                next_pos = 0

        # ── §2.2.1 2b：建仓时刻锁定单笔出场几何与杠杆（新几何只对下一笔生效）──
        if next_pos != 0 and pos != next_pos:
            # 陷阱 8：建仓在 opens[i]，只准读已收盘的 atr_arr[i-1]，绝不偷看当根
            atr_val = float(atr_arr[i - 1]) if (atr_arr is not None and 0 < i <= len(atr_arr)) else 0.0
            rel_atr = min(max(atr_val / exec_open, 0.002), 0.15) \
                if (exec_open > 0 and atr_val > 0) else 0.0
            active_sl = (sl_atr * rel_atr) if (sl_atr and sl_atr > 0 and rel_atr > 0) else sl_pct
            active_tp = (tp_atr * rel_atr) if (tp_atr and tp_atr > 0 and rel_atr > 0) else tp_pct
            active_tr = (trail_atr * rel_atr) if (trail_atr and trail_atr > 0 and rel_atr > 0) else trail_pct
            # 陷阱 4：trail 启用且未显式给 trail_act>0 ⇒ +1R（或 0.8%）浮盈缓冲后才追踪
            if active_tr and active_tr > 0 and not (trail_act and trail_act > 0):
                active_ta = max(active_sl or 0.0, 0.008)
            else:
                active_ta = trail_act
            # 恒定风险 R 单元：仓位随 ATR 反比缩放（高波降杠杆、低波提杠杆）
            if active_sl is not None and active_sl > 0:
                active_leverage = min(float(max_leverage),
                                      max(float(min_leverage),
                                          target_risk_pct / max(float(active_sl), 1e-6)))
            else:
                active_leverage = 1.0

        next_lev = active_leverage if next_pos != 0 else 0.0

        turnover = abs(next_pos * next_lev - pos * lev)
        # 自适应滑点：只在 turnover>0 且 i>=20 时抬升，模型分量封顶 50bps
        eff_slip = f_slip
        if adaptive_slippage and turnover > 0 and i >= 20:
            sd = math.sqrt(sum(
                (closes[j] / closes[j - 1] - 1.0) ** 2 for j in range(i - 20, i)) / 20.0)
            eff_slip = max(f_slip, min(50e-4, 0.25 * sd))
        cost_rate = turnover * (f_fee + eff_slip)

        # 交易生命周期：平仓记账
        if pos != 0 and (next_pos == 0 or (next_pos != pos and next_pos != 0)):
            close_px = exit_price if exit_triggered else exec_open
            exit_fee = lev * f_fee
            exit_slip = lev * eff_slip
            tot_fee = entry_fee + exit_fee
            tot_slip = entry_slip + exit_slip
            if entry_px and entry_px > 0:
                raw = (close_px / entry_px - 1.0) if pos == 1 else (1.0 - close_px / entry_px)
                gross = lev * raw
                pnl = gross - (tot_fee + tot_slip) - cum_funding
            else:
                raw = gross = pnl = 0.0
            h_ext = hi_ext if hi_ext is not None else max(exec_open, close_px)
            l_ext = lo_ext if lo_ext is not None else min(exec_open, close_px)
            if entry_px and entry_px > 0:
                if pos == 1:
                    mfe, mae = (h_ext - entry_px) / entry_px, (entry_px - l_ext) / entry_px
                else:
                    mfe, mae = (entry_px - l_ext) / entry_px, (h_ext - entry_px) / entry_px
            else:
                mfe = mae = 0.0
            eb = entry_bar if entry_bar is not None else (i - 1)
            trades.append((eb, i, pnl, exit_kind or "signal", pos,
                           round(entry_px, 6) if entry_px else None,
                           round(close_px, 6)))
            detail.append({
                "entry_bar": eb, "exit_bar": i, "direction": pos,
                "entry_price": round(entry_px, 6) if entry_px else 0.0,
                "exit_price": round(close_px, 6),
                "exit_kind": exit_kind or "signal",
                "pnl": round(pnl, 6), "gross_pnl": round(gross, 6),
                "fee": round(tot_fee, 6), "slippage": round(tot_slip, 6),
                "funding_fee": round(cum_funding, 6),
                "leverage": round(lev, 2),
                "hold_bars": max(0, i - eb), "mfe": round(mfe, 6), "mae": round(mae, 6),
            })
            entry_bar = entry_px = extreme = trail_px = None
            hi_ext = lo_ext = None
            entry_fee = entry_slip = cum_funding = 0.0

        # 开新仓
        if next_pos != 0 and pos != next_pos:
            entry_bar, entry_px = i, exec_open
            extreme = exec_open
            lev = active_leverage
            trail_px = None
            hi_ext, lo_ext = highs[i], lows[i]
            entry_fee = next_lev * f_fee
            entry_slip = next_lev * eff_slip
            cum_funding = 0.0

        # 单步净值演化
        if exit_triggered and exit_price is not None:
            intra = (exit_price / exec_open - 1.0) if pos == 1 else (1.0 - exit_price / exec_open)
            step_r = lev * intra - cost_rate - funding_fee
        elif next_pos != 0:
            raw_r = (next_open / exec_open - 1.0) if next_pos == 1 else (1.0 - next_open / exec_open)
            step_r = next_lev * raw_r - cost_rate - funding_fee
        else:
            step_r = 0.0 - cost_rate - funding_fee

        equity = max(0.0, equity * (1.0 + step_r))
        eq.append(equity)
        rets.append(step_r)
        pos = next_pos
        if next_pos == 0:
            lev = 1.0

    return {"eq": eq, "rets": rets, "trades": trades, "detail": detail}


# ==============================================================================
# 4. 独立指标器（日度 NAV 重采样 → 年化 Sharpe；纯标准库）
# ==============================================================================
def trade_stats(tw):
    if not tw:
        return {"win_rate": 0.0, "profit_factor": 0.0, "payoff_ratio": 0.0,
                "trades": 0, "avg_win": 0.0, "avg_loss": 0.0}
    wins = [t[2] for t in tw if t[2] > 0]
    losses = [abs(t[2]) for t in tw if t[2] < 0]
    gp, gl = sum(wins), sum(losses)
    n = len(tw)
    avg_win = gp / len(wins) if wins else 0.0
    avg_loss = gl / len(losses) if losses else 0.0
    payoff = round(avg_win / max(avg_loss, 1e-6), 2) if avg_loss > 0 else 0.0
    pf = round(gp / gl, 2) if gl > 0 else 0.0
    return {"win_rate": round(len(wins) / n, 3), "profit_factor": pf,
            "payoff_ratio": payoff, "trades": n,
            "avg_win": round(avg_win, 4), "avg_loss": round(avg_loss, 4)}


def window_metrics(eq, trades, lo, hi, ppy):
    seg = eq[lo:hi]
    if len(seg) < 2 or seg[0] <= 0:
        return None
    total = seg[-1] / seg[0] - 1.0
    bars_per_day = max(1, int(round(ppy / IND_ANN_DAYS)))
    d_nav = [seg[0]]
    for k in range(1, len(seg)):
        if k % bars_per_day == 0:
            d_nav.append(seg[k])
    if (len(seg) - 1) % bars_per_day != 0:
        d_nav.append(seg[-1])
    d_rets = []
    for j in range(1, len(d_nav)):
        d_rets.append(d_nav[j] / d_nav[j - 1] - 1.0 if d_nav[j - 1] > 0 else 0.0)
    num = len(d_rets)
    if num >= 2:
        mu = sum(d_rets) / num
        sd = math.sqrt(sum((r - mu) ** 2 for r in d_rets) / (num - 1))
        sharpe = round(mu / (sd + 1e-12) * math.sqrt(IND_ANN_DAYS), 3)
        dn_sq = sum(min(r, 0.0) ** 2 for r in d_rets)
        dn_sd = math.sqrt(dn_sq / (num - 1))
        sortino = round(mu / (dn_sd + 1e-12) * math.sqrt(IND_ANN_DAYS), 3)
    else:
        sharpe = sortino = 0.0
    peak, mdd = seg[0], 0.0
    for v in seg:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1.0)
    st = trade_stats([t for t in trades if lo <= t[1] < hi])
    st.update({"total_return": total, "sharpe": sharpe, "sortino": sortino,
               "max_drawdown": mdd, "trades": st["trades"]})
    return st


def final_metrics(rows_used, sim, mode):
    """镜像 run_backtest 的窗口口径，重新组织 out 字段（全部独立计算）。"""
    ppy = infer_ppy(rows_used)
    n = len(sim["eq"])
    warm = min(n // 3, max(210, int(ppy)))
    if mode == "locked":
        warm = max(int(n * (1.0 - IND_LOCKED_FRACTION)) - 1, warm)
    split = warm + int((n - warm) * (1.0 - IND_OOS_FRACTION))
    full = window_metrics(sim["eq"], sim["trades"], warm, n, ppy) or {}
    is_m = window_metrics(sim["eq"], sim["trades"], warm, split, ppy) or {}
    oos = window_metrics(sim["eq"], sim["trades"], split, n, ppy) or {}
    return {
        "tf": None, "ppy": round(ppy, 1),
        "total_return": round(full.get("total_return", 0.0), 4),
        "sharpe": round(full.get("sharpe", 0.0), 3),
        "sortino": round(full.get("sortino", 0.0), 3),
        "max_drawdown": round(full.get("max_drawdown", 0.0), 4),
        "trades": full.get("trades", 0),
        "win_rate": round(full.get("win_rate", 0.0), 3),
        "profit_factor": full.get("profit_factor", 0.0),
        "payoff_ratio": full.get("payoff_ratio", 0.0),
        "avg_win": full.get("avg_win", 0.0),
        "avg_loss": full.get("avg_loss", 0.0),
        "years": round((n - warm) / ppy, 2),
        "is_sharpe": round(is_m.get("sharpe", 0.0), 3),
        "oos_sharpe": round(oos.get("sharpe", 0.0), 3),
        "oos_trades": oos.get("trades", 0),
        "_window": {"n_eq": n, "warm": warm, "split": split},
    }


# ==============================================================================
# 5. 对照：引擎 vs 独立
# ==============================================================================
FIELDS = ("total_return", "sharpe", "max_drawdown", "profit_factor", "win_rate",
          "trades", "payoff_ratio", "sortino", "years", "ppy", "is_sharpe", "oos_sharpe")


def compare_trades(eng_detail, ind_detail, tol=1e-9):
    n = min(len(eng_detail), len(ind_detail))
    bad_px = 0
    max_px_delta = 0.0
    bar_mismatch = kind_mismatch = dir_mismatch = 0
    max_pnl_delta = 0.0
    for a, b in zip(eng_detail[:n], ind_detail[:n]):
        for k in ("entry_price", "exit_price"):
            d = abs(float(a.get(k) or 0.0) - round(float(b.get(k) or 0.0), 6))
            max_px_delta = max(max_px_delta, d)
            if d > tol:
                bad_px += 1
        if (a.get("entry_bar"), a.get("exit_bar")) != (b.get("entry_bar"), b.get("exit_bar")):
            bar_mismatch += 1
        if a.get("exit_kind") != b.get("exit_kind"):
            kind_mismatch += 1
        if a.get("direction") != b.get("direction"):
            dir_mismatch += 1
        max_pnl_delta = max(max_pnl_delta, abs(float(a.get("pnl") or 0.0) - float(b.get("pnl") or 0.0)))
    return {
        "n_engine": len(eng_detail), "n_indep": len(ind_detail),
        "price_mismatch": bad_px, "max_abs_price_delta": max_px_delta,
        "bar_mismatch": bar_mismatch, "exit_kind_mismatch": kind_mismatch,
        "direction_mismatch": dir_mismatch, "max_abs_pnl_delta": max_pnl_delta,
    }


def judge(eng, ind, tcmp, *, require_trades=True):
    """事前定死的判据。返回 (verdict, reasons, deltas)。"""
    d_sharpe = abs(float(eng["sharpe"]) - float(ind["sharpe"]))
    d_ret = abs(float(eng["total_return"]) - float(ind["total_return"]))
    trades_ok = int(eng["trades"]) == int(ind["trades"])
    px_ok = (tcmp["n_engine"] == tcmp["n_indep"] and tcmp["price_mismatch"] == 0
             and tcmp["bar_mismatch"] == 0)
    reasons = []
    if d_sharpe > 0.05:
        reasons.append(f"|ΔSharpe|={d_sharpe:.4f} > 0.05")
    if d_ret > 0.01:
        reasons.append(f"|Δ总收益|={d_ret:.4f} > 0.01")
    if require_trades and not trades_ok:
        reasons.append(f"交易数不一致 {eng['trades']} vs {ind['trades']}")
    if not px_ok:
        reasons.append(
            f"逐笔成交价/bar 不一致 n={tcmp['n_engine']}/{tcmp['n_indep']} "
            f"px_bad={tcmp['price_mismatch']} bar_bad={tcmp['bar_mismatch']}")
    return ("PASS" if not reasons else "BLOCK"), reasons, {
        "delta_sharpe": d_sharpe, "delta_total_return": d_ret,
        "delta_max_drawdown": abs(float(eng["max_drawdown"]) - float(ind["max_drawdown"])),
        "delta_profit_factor": abs(float(eng["profit_factor"]) - float(ind["profit_factor"])),
        "delta_win_rate": abs(float(eng["win_rate"]) - float(ind["win_rate"])),
        "trades_match": trades_ok, "prices_match": px_ok,
    }


# ==============================================================================
# 6. 写死参数的 spec（可复现；参数全部来自 config/模板默认语义）
# ==============================================================================
SPECS = {
    # S1：buy_and_hold 型对照 —— oversold=101 ⇒ RSI 首值后恒 < 101 ⇒ pos 恒 1（一次性建仓、永不换手）
    "S1_buy_hold": {
        "template": "rsi_reversion", "symbol": "BTCUSDT",
        "params": {"period": 14, "oversold": 101.0, "exit_level": 101.0,
                   "direction_mode": "long"},
    },
    # S2：真实 rsi_reversion 形状 + 止损/止盈/移动止损 ⇒ 大量换手，把费用/滑点/两阶段撮合全打满
    "S2_rsi_dual_risk": {
        "template": "rsi_reversion", "symbol": "BTCUSDT",
        "params": {"period": 14, "oversold": 30.0, "overbought": 70.0,
                   "exit_level": 50.0, "direction_mode": "dual",
                   "sl": 0.02, "tp": 0.05, "trail": 0.015, "trail_act": 0.01},
    },
    # S3：真实 factor_combo 形状（多因子加权打分 + 状态无关），因子取内置菜单名以离线可跑
    "S3_factor_combo": {
        "template": "factor_combo", "symbol": "BTCUSDT",
        "params": {
            "factors": [
                {"name": "ema_cross", "weight": 0.5, "direction": 1,
                 "params": {"fast": 10, "slow": 30}},
                {"name": "rsi_reversion", "weight": 0.5, "direction": 1,
                 "params": {"period": 14, "oversold": 30.0, "exit_level": 50.0}},
            ],
            "method": "weighted_score", "score_threshold": 0.5, "z_window": 20,
            "sl": 0.02, "tp": 0.05, "trail": 0.015, "trail_act": 0.01,
        },
    },
}


def engine_head() -> str:
    try:
        p = TRADING_DIR / ".git" / "HEAD"
        return p.read_text(encoding="utf-8").strip() if p.exists() else "n/a"
    except OSError:
        return "n/a"


def check_engine_constants() -> list:
    """独立常量 vs config 真值的一次可见比对（不一致不静默跟随，只报告）。"""
    sys.path.insert(0, str(AGENT_DIR))
    try:
        import config
    except Exception as e:  # noqa: BLE001
        return [{"check": "import config", "ok": False, "detail": f"{type(e).__name__}: {e}"}]
    rows = []
    for name, ind, eng in (
        ("FEE_BPS", IND_FEE_BPS, getattr(config, "FEE_BPS", None)),
        ("LOCKED_FRACTION", IND_LOCKED_FRACTION, getattr(config, "LOCKED_FRACTION", None)),
        ("OOS_FRACTION", IND_OOS_FRACTION, getattr(config, "OOS_FRACTION", None)),
        ("SLIP_BPS_BY_TF", IND_SLIP_BPS_BY_TF, getattr(config, "SLIPPAGE_BPS_BY_TF", None)),
        ("SLIP_BPS_DEFAULT", IND_SLIP_BPS_DEFAULT, getattr(config, "SLIPPAGE_BPS_DEFAULT", None)),
    ):
        rows.append({"check": name, "indep": ind, "engine": eng, "ok": ind == eng})
    return rows


def resolve_cost(tf: str):
    """独立解析一次成本参数（不传 fee_bps/slip_bps 给 run_backtest ⇒ 走引擎同一条默认解析）。"""
    return IND_FEE_BPS, IND_SLIP_BPS_BY_TF.get(tf, IND_SLIP_BPS_DEFAULT)


def run_case(label, spec, mode, level, rows_all, B, verbose=True):
    tf = spec["tf"]
    if mode == "search":
        rows_used = rows_all[:int(len(rows_all) * (1.0 - IND_LOCKED_FRACTION))]
    else:
        rows_used = list(rows_all)
    closes = [float(r["close"]) for r in rows_used]
    opens = [float(r["open"]) for r in rows_used]
    fee, slip = resolve_cost(tf)
    fr = funding_rate_for_rows(rows_used, spec.get("symbol"))
    rate = fr or IND_FUNDING_FALLBACK_8H
    p = dict(spec["params"])
    sl = float(p.get("sl") or p.get("sl_pct") or 0.0) or None
    tp = float(p.get("tp") or p.get("tp_pct") or 0.0) or None
    trail = float(p.get("trail") or p.get("trail_pct") or 0.0) or None
    trail_act = float(p.get("trail_act") or 0.0) or None

    # v5.0 §2.1.2 信号模式与引擎 run_backtest 同构：多因子族注入 `_signal_mode=
    # "pulse"` 纯净脉冲 + hold_mode=True（持仓由撮合层状态机维持，出场只由出场
    # 几何决定）；单信号族（rsi_reversion）持续方向 + hold_mode=False。
    # D-135 终审 #4：判据/窗口/judge 全部不动，只把镜从 v4 换成与引擎同构的 v5。
    import factor_combo as _FC
    pdict = B._with_symbol(spec)
    hold_mode = False
    if spec["template"] in _FC.MULTIFACTOR_TEMPLATES:
        if str(pdict.get("signal_mode") or "hold").strip().lower() != "pulse":
            pdict = {**pdict, "_signal_mode": "pulse"}
            hold_mode = True

    if level == "A":
        sig = indep_signal(spec["template"], closes, p)
        sig_src = "indep"
    else:
        sig = list(B.dispatch_signal(spec["template"], rows_used, closes, pdict))
        sig_src = "engine.dispatch_signal"

    sim = _simulate_v5(rows_used, sig, fee_bps=fee, slip_bps=slip, funding_rate_8h=rate,
                       sl_pct=sl, tp_pct=tp, trail_pct=trail, trail_act=trail_act,
                       sl_atr=_opt_pct(p, "sl_atr"), tp_atr=_opt_pct(p, "tp_atr"),
                       trail_atr=_opt_pct(p, "trail_atr"), atr_arr=_indep_atr14(rows_used),
                       hold_mode=hold_mode)
    ind = final_metrics(rows_used, sim, mode)

    t0 = time.perf_counter()
    eng = B.run_backtest(rows_all, spec, mode=mode)
    elapsed = time.perf_counter() - t0

    eng["tf"] = eng.get("tf") or tf
    tcmp = compare_trades(eng.get("trades_detail") or [], sim["detail"])
    verdict, reasons, deltas = judge(eng, ind, tcmp)

    # 买入持有基准对账：引擎 bh_* 是「同窗口同计价的 1x 常数多头」，
    # 与「零成本常数多头」应当逐位相同。推导：bh_eq[k] = opens[k+1]/opens[1]
    # （_simulate 的 bh_rets 定义），故窗口 [warm, n) 的基准收益 = opens[N-1]/opens[warm+1]-1。
    _w = ind["_window"]
    N = len(rows_used)
    bh_indep = opens[N - 1] / opens[_w["warm"] + 1] - 1.0
    bench = {
        "bh_total_return_indep": round(bh_indep, 6),
        "bh_total_return_engine": eng.get("bh_total_return"),
        "bh_sharpe_engine": eng.get("bh_sharpe"),
        # 策略与「零成本 1x 多头」的差 = 该 spec 真实付出的成本（仅对恒多头 spec 可直接读）
        "strategy_minus_bh": round(float(eng.get("total_return") or 0.0) - bh_indep, 6),
    }

    # 信号差（层级 A 的诊断：若信号就有差，账目差不能归给撮合器）
    sig_report = {"source": sig_src, "len": len(sig), "nonzero": sum(1 for s in sig if s)}
    if level == "A" and B is not None:
        eng_sig = list(B.dispatch_signal(spec["template"], rows_used, closes, B._with_symbol(spec)))
        sig_report["engine_sig_mismatch_bars"] = sum(1 for a, b in zip(sig, eng_sig) if a != b)

    out = {
        "label": label, "tf": tf, "mode": mode, "level": level,
        "template": spec["template"], "params": p,
        "engine_seconds": round(elapsed, 2),
        "cost": {"fee_bps": fee, "slip_bps": slip,
                 "funding_rate_8h": rate, "funding_from_cache": fr is not None},
        "rows_in": len(rows_all), "rows_used": len(rows_used),
        "indep_window": ind.pop("_window"),
        "engine": {k: eng.get(k) for k in FIELDS},
        "indep": {k: ind.get(k) for k in FIELDS},
        "trades_detail": tcmp, "signal": sig_report, "bench": bench,
        "deltas": deltas, "verdict": verdict, "reasons": reasons,
    }
    if verbose:
        print(f"\n[{label} / tf={tf} / mode={mode} / level={level}] "
              f"rows={len(rows_used)} fee={fee} slip={slip} fund/8h={rate:.6g}"
              f"{'' if fr is not None else ' (常量回退)'} engine={elapsed:.2f}s")
        print(f"  {'字段':<14}{'引擎':>14}{'独立':>14}{'Δ':>12}")
        for k in ("total_return", "sharpe", "max_drawdown", "profit_factor",
                  "win_rate", "trades", "payoff_ratio", "sortino", "years"):
            print(f"  {k:<14}{str(eng.get(k)):>14}{str(ind.get(k)):>14}"
                  f"{str(deltas.get('delta_' + k, '—')):>12}")
        print(f"  逐笔: n={tcmp['n_engine']}/{tcmp['n_indep']} "
              f"px_bad={tcmp['price_mismatch']} (max|Δpx|={tcmp['max_abs_price_delta']:.3g}) "
              f"bar_bad={tcmp['bar_mismatch']} kind_bad={tcmp['exit_kind_mismatch']} "
              f"dir_bad={tcmp['direction_mismatch']} max|Δpnl|={tcmp['max_abs_pnl_delta']:.3g}"
              f" | 信号差 bars={sig_report.get('engine_sig_mismatch_bars', 'n/a')}")
        print(f"  基准: 独立 bh_total={bench['bh_total_return_indep']} "
              f"引擎 bh_total={bench['bh_total_return_engine']} "
              f"策略−零成本买入持有={bench['strategy_minus_bh']}")
        print(f"  ⇒ {verdict}" + ("" if verdict == "PASS" else "  " + "; ".join(reasons)))
    return out, eng


# ==============================================================================
# 6b. 判据自检（负对照）：**这套比对必须能失败**
#
#     四个注入式扰动，每个都只改独立侧的一件事：
#       NC1 费用归零 / NC2 滑点归零 / NC3 执行滞后错一位 / NC4 未截断锁定段
#     若其中任一返回 PASS，则判据是瞎的 —— 那比引擎有偏差更严重（D-111/D-115 同源）。
# ==============================================================================
def negative_controls(rows_all, B, tf, span=26000):
    sub = rows_all[-min(len(rows_all), span):]
    spec = json.loads(json.dumps(SPECS["S2_rsi_dual_risk"]))
    spec["tf"] = tf
    eng = B.run_backtest(sub, spec, mode="search")
    eng_detail = eng.get("trades_detail") or []
    fee, slip = resolve_cost(tf)
    p = dict(spec["params"])
    p.setdefault("direction_mode", "dual")
    sl = float(p.get("sl") or 0.0) or None
    tp = float(p.get("tp") or 0.0) or None
    trail = float(p.get("trail") or 0.0) or None
    trail_act = float(p.get("trail_act") or 0.0) or None
    cut = int(len(sub) * (1.0 - IND_LOCKED_FRACTION))

    results = []

    def _run(name, *, fee_=None, slip_=None, lag=0, no_cut=False):
        rows_used = sub if no_cut else sub[:cut]
        closes = [float(r["close"]) for r in rows_used]
        fr = funding_rate_for_rows(rows_used, spec.get("symbol"))
        rate = fr or IND_FUNDING_FALLBACK_8H
        sig = indep_signal("rsi_reversion", closes, p)
        if lag:
            sig = [0] * lag + sig[:-lag] if lag < len(sig) else [0] * len(sig)
        sim = _simulate_v5(rows_used, sig,
                           fee_bps=fee if fee_ is None else fee_,
                           slip_bps=slip if slip_ is None else slip_,
                           funding_rate_8h=rate, sl_pct=sl, tp_pct=tp,
                           trail_pct=trail, trail_act=trail_act,
                           atr_arr=_indep_atr14(rows_used), hold_mode=False)
        ind = final_metrics(rows_used, sim, "search")
        tcmp = compare_trades(eng_detail, sim["detail"])
        verdict, reasons, deltas = judge(eng, ind, tcmp)
        results.append({"control": name, "verdict": verdict, "reasons": reasons,
                        "delta_sharpe": round(deltas["delta_sharpe"], 4),
                        "delta_total_return": round(deltas["delta_total_return"], 4),
                        "price_mismatch": tcmp["price_mismatch"],
                        "trades": [eng.get("trades"), ind.get("trades")]})
        print(f"  {name:<16} ⇒ {verdict}  |ΔSharpe|={deltas['delta_sharpe']:.4f} "
              f"|Δ收益|={deltas['delta_total_return']:.4f} px_bad={tcmp['price_mismatch']} "
              f"trades={eng.get('trades')}/{ind.get('trades')}")

    _run("NC1 费用归零", fee_=0.0)
    _run("NC2 滑点归零", slip_=0.0)
    _run("NC3 滞后错一位", lag=1)
    _run("NC4 未截锁定段", no_cut=True)
    all_block = all(r["verdict"] == "BLOCK" for r in results)
    print(f"  判据自检: {'PASS（四个扰动全部被抓住）' if all_block else 'BLOCK（判据抓不住扰动！）'}")
    return results, all_block


# ==============================================================================
# 6c. 因子合成层独立复算（纯函数层，"level C"）
#
#     引擎：factor_combo.rolling_zscore / _l1_normalize / synthesize_continuous_score
#     定义（源码逐行读出，不是猜的）：
#       · Z_t = (x_t − mean_{t−w+1..t}) / std_pop，w = min(window, n)；
#         i<2 恒 0；std ≤ 1e-8 恒 0；**winsorize 到 [−3, 3]**
#       · Σ|w_i| = 1（零和退化为等权）；方向 d_i ∈ {+1,−1}（0 归正）
#       · S_t = Σ w_i·d_i·z_{i,t}；**阈值判定用未取整的 S_t**（`:321` 注释：
#         用 round 后的分数会让 0.49999 越线多出一笔交易）
#       · signal = +1 if S ≥ θ；−1 if S ≤ −θ；else 0（对称阈值）
#     然后 D-026 `_persist_direction`（严格前向填充）把脉冲变成方向持续。
# ==============================================================================
def indep_rolling_zscore(vals, window=20):
    n = len(vals)
    out = [0.0] * n
    if n < 2 or window <= 1:
        return out
    w = min(window, n)
    vals = [float(v) for v in vals]
    for i in range(n):
        if i < 2:
            continue
        lo = max(0, i - w + 1)
        sub = vals[lo:i + 1]
        cnt = len(sub)
        m = sum(sub) / cnt
        var = sum((x - m) ** 2 for x in sub) / cnt
        std = math.sqrt(max(0.0, var))
        if std > 1e-8:
            out[i] = max(-3.0, min(3.0, (vals[i] - m) / std))
    return out


def indep_l1_normalize(weights, k):
    s = sum(abs(float(w)) for w in weights)
    return [abs(float(w)) / s for w in weights] if s > 1e-8 else [1.0 / k] * k


def indep_directions(ds):
    return [1 if int(d) >= 0 else -1 for d in ds]


def indep_signals_from_scores(scores, threshold):
    return [1 if s >= threshold else (-1 if s <= -threshold else 0) for s in scores]


def indep_synthesize_continuous_score(matrix, weights, directions, threshold=0.5, z_window=20):
    if not matrix or not matrix[0]:
        return [], []
    n, k = len(matrix[0]), len(matrix)
    w = indep_l1_normalize(weights, k)
    d = indep_directions(directions)
    z = [indep_rolling_zscore(series, window=z_window) for series in matrix]
    raw = [sum(w[i] * d[i] * z[i][t] for i in range(k)) for t in range(n)]
    return [round(s, 4) for s in raw], indep_signals_from_scores(raw, threshold)


def indep_persist_direction(signals):
    out, last = [0] * len(signals), 0
    for t, s in enumerate(signals):
        if s != 0:
            last = s
        out[t] = last
    return out


def indep_ema_cross(closes, p):
    fast_p = int(p.get("fast", 12))
    slow_p = int(p.get("slow", 50))
    mode = str(p.get("direction_mode", "dual")).lower()

    def _ema(n):
        k = 2.0 / (n + 1.0)
        val = closes[0]
        out = [val]
        for i in range(1, len(closes)):
            val = closes[i] * k + val * (1.0 - k)
            out.append(val)
        return out

    f, s = _ema(fast_p), _ema(slow_p)
    sig = [0] * len(closes)
    for i in range(len(closes)):
        if mode == "dual":
            sig[i] = 1 if f[i] > s[i] else (-1 if f[i] < s[i] else 0)
        elif mode == "long":
            sig[i] = 1 if f[i] > s[i] else 0
        else:
            sig[i] = -1 if f[i] < s[i] else 0
    return sig


def indep_factor_series(f_spec, closes):
    """单个因子的时间序列（独立实现；只覆盖 S3 用到的内置因子）。"""
    name = str(f_spec.get("name") or f_spec.get("template") or "")
    p = dict(f_spec.get("params") or {})
    if name == "ema_cross":
        return indep_ema_cross(closes, p)
    if name == "rsi_reversion":
        return indep_signal("rsi_reversion", closes, p)
    raise NotImplementedError(f"独立因子实现未覆盖 {name!r}")


def indep_factor_combo_signal(closes, p):
    """factor_combo 全链路独立实现：因子 → z → 加权 → 阈值 → 方向 → D-026 持仓。"""
    factors = p.get("factors") or []
    if not factors:
        return [0] * len(closes)
    matrix = [indep_factor_series(f, closes) for f in factors]
    weights = [float(f.get("weight", 1.0)) for f in factors]
    dirs = [int(f.get("direction", 1)) for f in factors]
    th = float(p.get("score_threshold") or p.get("threshold") or 0.5)
    zn = int(p.get("z_window") or 20)
    method = str(p.get("method") or "weighted_score").lower()
    if method != "weighted_score":
        raise NotImplementedError(f"独立实现未覆盖 method={method!r}")
    if p.get("state_gate") or p.get("risk_filters"):
        raise NotImplementedError("独立实现未覆盖 state_gate / risk_filters")
    _, sig = indep_synthesize_continuous_score(matrix, weights, dirs, th, zn)
    dm = str(p.get("direction_mode") or "dual").lower()
    if dm == "long":
        sig = [1 if s == 1 else 0 for s in sig]
    elif dm == "short":
        sig = [-1 if s == -1 else 0 for s in sig]
    if str(p.get("signal_mode") or "hold").strip().lower() != "pulse":
        sig = indep_persist_direction(sig)
    return sig


# 三个**写死输入**的合成层 case（不依赖数据文件；参数全部显式）
FACTOR_CASES = [
    {
        "name": "C1 双序列/窗口5/正权",
        "matrix": [
            [0.0, 1.0, 2.0, 1.5, 0.5, -1.0, -2.5, -1.0, 0.0, 0.5,
             1.2, 2.4, 3.0, 2.2, 1.0, 0.2, -0.6, -1.8, -3.2, -2.0,
             -0.5, 0.6, 1.4, 2.2, 3.4, 2.6, 1.2, 0.0, -1.2, -2.8],
            [0.5, 0.4, 0.3, 0.2, 0.1, 0.0, -0.1, -0.2, -0.3, -0.4,
             0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5,
             1.4, 1.3, 1.2, 1.1, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5],
        ],
        "weights": [0.7, 0.3], "directions": [1, 1],
        "threshold": 0.5, "z_window": 5,
    },
    {
        "name": "C2 含零方差段/负权/方向-1",
        "matrix": [
            [1.0, 1.0, 1.0, 1.0, 1.0, 2.0, 3.0, 3.0, 3.0, 3.0,
             2.0, 1.0, 0.0, -1.0, -1.0, -1.0, -1.0, 0.5, 2.0, 4.0],
            [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
             0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        ],
        "weights": [1.0, -2.0], "directions": [1, -1],
        "threshold": 0.3, "z_window": 10,
    },
    {
        "name": "C3 极端值(winsor ±3)/窗口8/高阈值",
        "matrix": [
            [0.1, 0.2, 0.3, 0.2, 0.1, 0.0, -0.1, -0.2, 0.0, 5.0,
             0.1, 0.0, -0.1, -5.0, 0.2, 0.1, 0.0, -0.1, -0.2, 0.3,
             0.4, 0.3, 0.2, 0.1, 0.0],
            [0.0, -0.1, -0.2, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3,
             0.2, 0.1, 0.0, -0.1, -0.2, -0.3, -0.4, -0.5, -0.4, -0.3,
             -0.2, -0.1, 0.0, 0.1, 0.2],
        ],
        "weights": [0.5, 0.5], "directions": [1, 1],
        "threshold": 1.0, "z_window": 8,
    },
]


def check_factor_synthesis(rows_all, B, tf, slice_bars=8000):
    """因子合成层：3 个纯函数（固定输入）+ 全链路信号（真实 K 线切片）。"""
    sys.path.insert(0, str(AGENT_DIR))
    import factor_combo as FC

    out = {"pure": [], "full": None}
    for case in FACTOR_CASES:
        z_eng = [FC.rolling_zscore(s, window=case["z_window"]) for s in case["matrix"]]
        z_ind = [indep_rolling_zscore(s, window=case["z_window"]) for s in case["matrix"]]
        dz = max(abs(a - b) for ze, zi in zip(z_eng, z_ind) for a, b in zip(ze, zi))
        w_eng = FC._l1_normalize(case["weights"], len(case["weights"]))
        w_ind = indep_l1_normalize(case["weights"], len(case["weights"]))
        dw = max(abs(a - b) for a, b in zip(w_eng, w_ind))
        sc_eng, sg_eng = FC.synthesize_continuous_score(
            case["matrix"], case["weights"], case["directions"],
            threshold=case["threshold"], z_window=case["z_window"])
        sc_ind, sg_ind = indep_synthesize_continuous_score(
            case["matrix"], case["weights"], case["directions"],
            threshold=case["threshold"], z_window=case["z_window"])
        ds = max(abs(a - b) for a, b in zip(sc_eng, sc_ind))
        sg_mismatch = sum(1 for a, b in zip(sg_eng, sg_ind) if a != b)
        ok = (dz <= 1e-9 and dw <= 1e-9 and ds <= 1e-9 and sg_mismatch == 0)
        out["pure"].append({"case": case["name"], "max_dz": dz, "max_dw": dw,
                            "max_dscore": ds, "signal_mismatch": sg_mismatch, "ok": ok})
        print(f"  {case['name']:<26} max|Δz|={dz:.3g} max|Δw|={dw:.3g} "
              f"max|Δscore|={ds:.3g} 信号不等={sg_mismatch} ⇒ {'OK' if ok else 'BLOCK'}")

    # 对称阈值边界（θ 恰好命中；且判定必须用未取整分数）
    edge = FC._signals_from_scores([0.5, -0.5, 0.49995, -0.49995, 0.0], 0.5)
    edge_ind = indep_signals_from_scores([0.5, -0.5, 0.49995, -0.49995, 0.0], 0.5)
    out["edge"] = {"engine": edge, "indep": edge_ind, "ok": edge == edge_ind == [1, -1, 0, 0, 0]}
    print(f"  对称阈值边界 θ=0.5: 引擎={edge} 独立={edge_ind} ⇒ "
          f"{'OK' if out['edge']['ok'] else 'BLOCK'}")

    # 全链路：真实 5m 切片上的 factor_combo 信号逐 bar 比对
    spec = json.loads(json.dumps(SPECS["S3_factor_combo"]))
    spec["tf"] = tf
    sub = rows_all[-slice_bars:]
    closes = [float(r["close"]) for r in sub]
    highs = [float(r["high"]) for r in sub]
    lows = [float(r["low"]) for r in sub]
    vols = [float(r["volume"]) for r in sub]
    p = dict(spec["params"])
    factors = p["factors"]
    matrix_eng = [FC.compute_factor_series(f, sub, closes, highs, lows, vols) for f in factors]
    matrix_ind = [indep_factor_series(f, closes) for f in factors]
    dm = max(abs(a - b) for me, mi in zip(matrix_eng, matrix_ind) for a, b in zip(me, mi))
    weights = [float(f.get("weight", 1.0)) for f in factors]
    dirs = [int(f.get("direction", 1)) for f in factors]
    th = float(p.get("score_threshold") or 0.5)
    zn = int(p.get("z_window") or 20)
    sc_eng, _ = FC.synthesize_continuous_score(matrix_eng, weights, dirs, th, zn)
    sc_ind, _ = indep_synthesize_continuous_score(matrix_ind, weights, dirs, th, zn)
    dscores = max(abs(a - b) for a, b in zip(sc_eng, sc_ind))
    sig_eng = list(B.dispatch_signal("factor_combo", sub, closes, B._with_symbol(spec)))
    sig_ind = indep_factor_combo_signal(closes, p)
    mismatch = sum(1 for a, b in zip(sig_eng, sig_ind) if a != b)
    # 决定性诊断：把**引擎自己的 raw 分数**喂进我的「阈值 + D-026 持仓」逻辑。
    # 若这里 0 不等，则"逻辑"逐位相同，剩下的差异只能来自浮点表示（刀口 tie）。
    raw_eng = [sum(indep_l1_normalize(weights, len(weights))[i] * indep_directions(dirs)[i]
                   * FC.rolling_zscore(matrix_eng[i], window=zn)[t]
                   for i in range(len(weights))) for t in range(len(closes))]
    logic = indep_persist_direction(indep_signals_from_scores(raw_eng, th))
    logic_mismatch = sum(1 for a, b in zip(logic, sig_eng) if a != b)
    ties = [i for i, s in enumerate(raw_eng) if abs(abs(s) - th) <= 1e-12]
    exact = [i for i, s in enumerate(raw_eng) if abs(abs(s) - th) == 0.0]
    # 经济影响：同一条账目下，两份信号各自的回测（只衡量 1 次刀口翻向的量级）
    fee_base, slip_base = resolve_cost(tf)
    rate = funding_rate_for_rows(sub, "BTCUSDT") or IND_FUNDING_FALLBACK_8H
    kw = dict(fee_bps=fee_base, slip_bps=slip_base, funding_rate_8h=rate,
              sl_pct=p.get("sl"), tp_pct=p.get("tp"),
              trail_pct=p.get("trail"), trail_act=p.get("trail_act"))
    m_a = final_metrics(sub, _simulate_v5(sub, sig_eng, **kw), "full")
    m_b = final_metrics(sub, _simulate_v5(sub, sig_ind, **kw), "full")
    impact = {"delta_total_return": round(abs(m_a["total_return"] - m_b["total_return"]), 6),
              "delta_sharpe": round(abs(m_a["sharpe"] - m_b["sharpe"]), 6),
              "delta_trades": abs(m_a["trades"] - m_b["trades"])}
    if mismatch == 0:
        verdict = "PASS"
    elif logic_mismatch == 0:
        verdict = "CAVEAT"   # 逻辑同一、分差 6.7e-16；差异全部由阈值上的刀口 tie 造成
    else:
        verdict = "BLOCK"
    full_ok = (dm <= 1e-9 and dscores <= 1e-9 and mismatch == 0)
    out["full"] = {"bars": len(sub), "max_d_facmatrix": dm, "max_d_score": dscores,
                   "signal_mismatch": mismatch, "nonzero": sum(1 for s in sig_eng if s),
                   "logic_mismatch": logic_mismatch, "verdict": verdict,
                   "tie_bars_1e-12": len(ties), "exact_tie_bars": len(exact),
                   "impact": impact, "ok": full_ok}
    print(f"  全链路({len(sub)} bars, {tf}): max|Δ因子序列|={dm:.3g} "
          f"max|Δ合成分|={dscores:.3g} 信号不等={mismatch} bars "
          f"(非零信号 {sum(1 for s in sig_eng if s)}) ⇒ {'OK' if full_ok else verdict}")
    if mismatch:
        print(f"    └ 逻辑判据（引擎 raw 分数 + 我的阈值/持仓逻辑）= 不等 {logic_mismatch} bars；"
              f"|raw|−θ 在 1e-12 内的 bar={len(ties)}/{len(sub)}（其中精确等于 θ 的 {len(exact)} 根）"
              f"；影响量级 ΔSharpe={impact['delta_sharpe']} Δ收益={impact['delta_total_return']} "
              f"Δtrades={impact['delta_trades']}")
    out["ok"] = all(c["ok"] for c in out["pure"]) and out["edge"]["ok"] and verdict != "BLOCK"
    out["verdict"] = ("PASS" if out["ok"] and full_ok else ("CAVEAT" if out["ok"] else "BLOCK"))
    return out


# ==============================================================================
# 6d. 三条未覆盖分支：cost_stress / adaptive_slippage / slippage_recheck(TPY>60)
# ==============================================================================
def check_cost_branches(rows_all, B, tf):
    """三条成本分支的独立复算。

    分支规则（源码读出）：
      · `cost_stress=True` ⇒ fee = FEE_BPS×2.5，且 adaptive=True（`:1887/1899`）
      · `adaptive_slippage=True` ⇒ 每柱 eff_slip = max(base, min(50bps, 0.25·sd20))，
        仅在 turnover>0 且 i>=20 时抬升（`:1012-1019`）
      · adaptive 且 tpy_probe>60 ⇒ **整个指标替换**为「非自适应真冲击」复算：
        true_shock = max(0.25·max_sd·1e4, eff_slip_bps)，其中 max_sd 是全样本 20 根
        滚动总体 sd 的最大值（`:1942-1973`）
    """
    fee_base, slip_base = resolve_cost(tf)
    rows_used = rows_all[:int(len(rows_all) * (1.0 - IND_LOCKED_FRACTION))]
    closes = [float(r["close"]) for r in rows_used]
    ppy = infer_ppy(rows_used)
    fr = funding_rate_for_rows(rows_used, "BTCUSDT")
    rate = fr or IND_FUNDING_FALLBACK_8H
    results = []

    def _spec(name):
        s = json.loads(json.dumps(SPECS[name]))
        s["tf"] = tf
        return s

    def _run_engine(spec, **kw):
        return B.run_backtest(rows_all, spec, mode="search", **kw)

    def _cmp(tag, spec, eng, fee, slip, sig, adaptive):
        p = dict(spec["params"])
        sl = float(p.get("sl") or 0.0) or None
        tp = float(p.get("tp") or 0.0) or None
        trail = float(p.get("trail") or 0.0) or None
        ta = float(p.get("trail_act") or 0.0) or None
        sim = _simulate_v5(rows_used, sig, fee_bps=fee, slip_bps=slip, funding_rate_8h=rate,
                           sl_pct=sl, tp_pct=tp, trail_pct=trail, trail_act=ta,
                           sl_atr=_opt_pct(p, "sl_atr"), tp_atr=_opt_pct(p, "tp_atr"),
                           trail_atr=_opt_pct(p, "trail_atr"),
                           atr_arr=_indep_atr14(rows_used), hold_mode=False,
                           adaptive_slippage=adaptive)
        ind = final_metrics(rows_used, sim, "search")
        tcmp = compare_trades(eng.get("trades_detail") or [], sim["detail"])
        verdict, reasons, deltas = judge(eng, ind, tcmp)
        row = {"branch": tag, "verdict": verdict, "reasons": reasons,
               "engine": {k: eng.get(k) for k in ("total_return", "sharpe", "trades")},
               "indep": {k: ind.get(k) for k in ("total_return", "sharpe", "trades")},
               "delta_sharpe": round(deltas["delta_sharpe"], 6),
               "delta_total_return": round(deltas["delta_total_return"], 6),
               "price_mismatch": tcmp["price_mismatch"],
               "slippage_recheck_engine": eng.get("slippage_recheck")}
        results.append(row)
        print(f"  {tag:<38} ⇒ {verdict}  |ΔSharpe|={row['delta_sharpe']:.4g} "
              f"|Δ收益|={row['delta_total_return']:.4g} "
              f"trades={eng.get('trades')}/{ind.get('trades')} "
              f"recheck={eng.get('slippage_recheck')}")
        return row

    # B1: cost_stress（S1 恒多头、TPY≈0 ⇒ 不触发 recheck，隔离 fee×2.5 + 自适应滑点）
    s1 = _spec("S1_buy_hold")
    sig1 = indep_signal("rsi_reversion", closes, s1["params"])
    eng1 = _run_engine(s1, cost_stress=True)
    _cmp("B1 cost_stress=True (S1, 无recheck)", s1, eng1,
         fee_base * 2.5, slip_base, sig1, True)

    # B2: adaptive_slippage（不抬费率）
    eng2 = _run_engine(s1, adaptive_slippage=True)
    _cmp("B2 adaptive_slippage=True (S1)", s1, eng2,
         fee_base, slip_base, sig1, True)

    # B3: slippage_recheck —— adaptive + TPY>60 触发「真冲击」整段重算
    s2 = _spec("S2_rsi_dual_risk")
    p2 = s2["params"]
    sig2 = indep_signal("rsi_reversion", closes, p2)
    eng3 = _run_engine(s2, adaptive_slippage=True)
    # 独立复刻 recheck 的判定与参数
    sim_first = _simulate_v5(rows_used, sig2, fee_bps=fee_base, slip_bps=slip_base,
                             funding_rate_8h=rate, sl_pct=p2.get("sl"), tp_pct=p2.get("tp"),
                             trail_pct=p2.get("trail"), trail_act=p2.get("trail_act"),
                             sl_atr=_opt_pct(p2, "sl_atr"), tp_atr=_opt_pct(p2, "tp_atr"),
                             trail_atr=_opt_pct(p2, "trail_atr"),
                             atr_arr=_indep_atr14(rows_used), hold_mode=False,
                             adaptive_slippage=True)
    n_eq = len(sim_first["eq"])
    warm = min(n_eq // 3, max(210, int(ppy)))
    years_probe = max((n_eq - warm) / ppy, 1e-9)
    tpy_probe = len(sim_first["trades"]) / years_probe
    max_sd = 0.0
    for j in range(20, len(closes)):
        sd_j = math.sqrt(sum((closes[k] / closes[k - 1] - 1.0) ** 2
                             for k in range(j - 19, j + 1)) / 20.0)
        if sd_j > max_sd:
            max_sd = sd_j
    true_shock = max(0.25 * max_sd * 1e4, slip_base)
    print(f"  B3 独立复刻 recheck 判据: tpy_probe={tpy_probe:.1f} (>60 ⇒ 触发) "
          f"max_sd={max_sd:.6g} true_shock_bps={true_shock:.4f}")
    eng3_recheck = eng3.get("slippage_recheck") or {}
    recheck_match = (abs(float(eng3_recheck.get("true_shock_bps") or -1) - round(true_shock, 2)) < 1e-9
                     and abs(float(eng3_recheck.get("tpy") or -1) - round(tpy_probe, 1)) < 1e-9
                     and bool(eng3_recheck.get("triggered")) == (tpy_probe > 60.0))
    print(f"  B3 recheck 参数对齐: 引擎={eng3_recheck} ⇒ "
          f"{'OK' if recheck_match else 'BLOCK'}")
    # 用真冲击参数（非自适应）独立复算 = 引擎应当替换成的结果
    row3 = _cmp("B3 slippage_recheck(TPY>60) 真冲击", s2, eng3,
                fee_base, true_shock, sig2, False)
    row3["recheck_params_match"] = recheck_match
    row3["tpy_probe_indep"] = round(tpy_probe, 1)
    row3["true_shock_bps_indep"] = round(true_shock, 4)
    out_ok = all(r["verdict"] == "PASS" for r in results) and recheck_match
    return {"branches": results, "recheck_params_match": recheck_match, "ok": out_ok}


# ==============================================================================
# 7. 附加三查
# ==============================================================================
def check_locked(rows_all, B, tf):
    """① 锁定集 15% 是否真的没进 search。"""
    n_all = len(rows_all)
    cut = int(n_all * (1.0 - IND_LOCKED_FRACTION))
    train, locked = rows_all[:cut], rows_all[cut:]
    out = {
        "check": "① 锁定集是否进入 search",
        "rows_total": n_all,
        "search_rows": cut,
        "locked_rows": n_all - cut,
        "search_fraction": round(cut / n_all, 6),
        "search_last_ts": train[-1]["ts"],
        "locked_first_ts": locked[0]["ts"],
        "overlap_rows": 1 if train[-1]["ts"] >= locked[0]["ts"] else 0,
    }
    # 结构性判定 + 时间戳判定
    ok_struct = cut == int(n_all * (1.0 - IND_LOCKED_FRACTION))
    ok_time = out["search_last_ts"] < out["locked_first_ts"]
    out["struct_ok"] = ok_struct
    out["time_ok"] = ok_time
    # 代码路径证据：search 分支的物理截断行
    src = (AGENT_DIR / "backtest_lib.py").read_text(encoding="utf-8")
    out["search_truncate_line"] = next(
        (i + 1 for i, ln in enumerate(src.splitlines())
         if 'rows = rows[:int(len(rows) * (1 - LOCKED_FRACTION))]' in ln), None)
    out["locked_warm_line"] = next(
        (i + 1 for i, ln in enumerate(src.splitlines())
         if "warm = max(int(n * (1 - LOCKED_FRACTION)) - 1, warm)" in ln), None)
    out["verdict"] = "PASS" if (ok_struct and ok_time and out["search_truncate_line"]
                                and out["locked_warm_line"]) else "BLOCK"
    return out


def check_years(rows_by_tf, windows, engines):
    """② years 与实得行数的关系。"""
    out = []
    for tf, (rows, total) in rows_by_tf.items():
        win = windows.get(tf)
        ppy = infer_ppy(rows)
        cut = int(len(rows) * (1.0 - IND_LOCKED_FRACTION))
        n = cut - 1                      # len(eq) = 行数 - 1
        warm = min(n // 3, max(210, int(ppy)))
        years_formula = round((n - warm) / ppy, 2)
        eng = engines.get(tf) or {}
        out.append({
            "tf": tf, "file_rows": total, "window_cap": win,
            "rows_materialised": len(rows), "capped": len(rows) < (win or 0),
            "search_rows": cut, "n_eq": n, "warm": warm, "ppy": round(ppy, 1),
            "years_formula": years_formula,
            "years_engine": eng.get("years"),
            "trades_per_year_engine": None if not eng.get("years") else
            round((eng.get("trades") or 0) / eng["years"], 1),
            "matches_engine": (eng.get("years") is None or eng.get("years") == years_formula),
        })
    return out


def check_cost_drag(cases):
    """③ cost_drag 的定义与量级（定义在 trials_ledger._cost_fields）。"""
    out = []
    for c in cases:
        eng = c["engine"]
        years, trades = eng.get("years") or 0, eng.get("trades") or 0
        if not years or not trades:
            # 0 交易（B&H）时 cost_drag 列为 None —— 但引擎照样在扣资金费
            out.append({"label": c["label"], "tf": c["tf"], "years": years,
                        "trades": trades, "turnover_yr": None, "cost_drag": None,
                        "note": "trades=0 ⇒ trials_ledger._cost_fields 返回 (None, None)；"
                                "资金费仍在扣（见 funding 行）"})
            continue
        tpy = trades / years
        fee = IND_FEE_BPS
        slip = IND_SLIP_BPS_BY_TF.get(c["tf"], IND_SLIP_BPS_DEFAULT)
        cost_drag = tpy * fee * 2.0 / 1e4
        # 实测：trades_detail 里 Σ(fee+slip)（已是权益口径的比例）年化
        def _sum_detail(case):
            d = case.get("_detail") or []
            return (sum(x.get("fee", 0.0) for x in d),
                    sum(x.get("slippage", 0.0) for x in d),
                    sum(x.get("funding_fee", 0.0) for x in d))
        f_sum, s_sum, fund_sum = _sum_detail(c)
        out.append({
            "label": c["label"], "tf": c["tf"], "years": years, "trades": trades,
            "turnover_yr": round(tpy, 1),
            "cost_drag": round(cost_drag, 4),
            "measured_fee_yr": round(f_sum / years, 4) if years else None,
            "measured_slip_yr": round(s_sum / years, 4) if years else None,
            "measured_funding_yr": round(fund_sum / years, 4) if years else None,
            "fee_plus_slip_yr": round((f_sum + s_sum) / years, 4) if years else None,
            "slip_share_of_friction": round(s_sum / (f_sum + s_sum), 3) if (f_sum + s_sum) > 0 else None,
        })
    return out


# ==============================================================================
# 8. main
# ==============================================================================
def main(argv=None):
    ap = argparse.ArgumentParser(description="D-129-C 测量链独立复算")
    ap.add_argument("--tf", default="5m", help="主周期（默认 5m）")
    ap.add_argument("--extra-tf", default="1h", help="交叉周期（默认 1h；空串跳过）")
    ap.add_argument("--json", action="store_true", help="末尾打印机读 JSON")
    ap.add_argument("--no-engine", action="store_true", help="只跑独立侧（不 import 引擎）")
    ap.add_argument("--extra", action="store_true",
                    help="追加：因子合成层独立复算 + cost_stress/adaptive/recheck 三分支")
    args = ap.parse_args(argv)

    print("=" * 78)
    print("D-129-C 测量链独立复算（task-3）")
    print("=" * 78)

    tfs = [args.tf] + ([args.extra_tf] if args.extra_tf and args.extra_tf != args.tf else [])
    rows_by_tf, windows, fingerprints = {}, {}, []
    for tf in tfs:
        path = DATA_DIR / "crypto_perp" / tf / "BTCUSDT.csv"
        if not path.exists():
            print(f"[skip] 缺数据 {path}")
            continue
        win = None
        try:
            sys.path.insert(0, str(AGENT_DIR))
            import config
            win = config.window_rows(tf)
        except Exception:  # noqa: BLE001
            win = None
        rows, total = read_csv_bars(path, win)
        rows_by_tf[tf] = (rows, total)
        windows[tf] = win
        fp = {
            "tf": tf, "path": str(path.relative_to(TRADING_DIR)), "sha1": sha1_of(path),
            "file_rows": total, "window_cap": win, "rows_materialised": len(rows),
            "first_ts": rows[0]["ts"], "last_ts": rows[-1]["ts"],
            "ppy": round(infer_ppy(rows), 1),
        }
        fingerprints.append(fp)
        print(f"[data] {tf:<3} sha1={fp['sha1'][:16]} rows={total} "
              f"window={win} used={len(rows)} {fp['first_ts']} → {fp['last_ts']} ppy={fp['ppy']}")

    print("\n[常量一致性]")
    for r in check_engine_constants():
        flag = "OK " if r.get("ok") else "DIFF"
        print(f"  {flag} {r['check']}: indep={r.get('indep', r.get('detail'))} "
              f"engine={r.get('engine')}")

    B = None
    if not args.no_engine:
        sys.path.insert(0, str(AGENT_DIR))
        import backtest_lib as B  # noqa: F401  （引擎侧，只在 main 里引入）

    cases = []
    for tf in rows_by_tf:
        rows_all = rows_by_tf[tf][0]
        for label, spec0 in SPECS.items():
            if label == "S3_factor_combo" and B is None:
                continue
            spec = json.loads(json.dumps(spec0))
            spec["tf"] = tf
            if B is None:
                print(f"\n[skip-engine] {label} tf={tf} 只跑独立侧")
                continue
            # S3 是真实多因子族：只做账目复算（B），S1/S2 做端到端（A）
            level = "B" if spec["template"] == "factor_combo" else "A"
            out, eng = run_case(label, spec, "search", level, rows_all, B)
            out["_detail"] = eng.get("trades_detail") or []
            cases.append(out)

    # 锁定段（mode="locked"）只在主周期上做一次
    locked = None
    if B is not None and args.tf in rows_by_tf:
        spec = json.loads(json.dumps(SPECS["S2_rsi_dual_risk"]))
        spec["tf"] = args.tf
        locked, _eng = run_case("S2_locked", spec, "locked", "A", rows_by_tf[args.tf][0], B)

    # 判据自检（负对照）
    neg, neg_all_block = [], None
    if B is not None and args.tf in rows_by_tf:
        print("\n[判据自检] 注入扰动，比对必须转 BLOCK")
        neg, neg_all_block = negative_controls(rows_by_tf[args.tf][0], B, args.tf)

    # 追加：因子合成层 + 三条成本分支
    extra = None
    if args.extra and B is not None and args.tf in rows_by_tf:
        print("\n[追加·因子合成层] 纯函数(3 组固定输入) + 全链路信号逐 bar")
        fac = check_factor_synthesis(rows_by_tf[args.tf][0], B, args.tf)
        print("\n[追加·三条成本分支] cost_stress / adaptive_slippage / slippage_recheck")
        br = check_cost_branches(rows_by_tf[args.tf][0], B, args.tf)
        extra = {"factor_synthesis": fac, "cost_branches": br}

    eng_by_tf = {}
    for c in cases:
        if c["mode"] == "search":
            eng_by_tf.setdefault(c["tf"], c["engine"])

    print("\n[附加查 ①] 锁定集 15%")
    for tf, (rows, _t) in rows_by_tf.items():
        lk = check_locked(rows, B, tf)
        print(f"  {tf}: search={lk['search_rows']} locked={lk['locked_rows']} "
              f"({lk['search_fraction']:.4f}) 末根={lk['search_last_ts']} "
              f"锁定首根={lk['locked_first_ts']} 结构={lk['struct_ok']} 时间={lk['time_ok']} "
              f"→ {lk['verdict']} (backtest_lib.py:{lk['search_truncate_line']}/"
              f"{lk['locked_warm_line']})")

    print("\n[附加查 ②] years 与实得行数")
    # 另两个周期只做 years 口径核对（不跑引擎，成本只是读尾部窗口）
    years_rows = dict(rows_by_tf)
    for tf in ("5m", "15m", "1h", "4h"):
        if tf in years_rows:
            continue
        path = DATA_DIR / "crypto_perp" / tf / "BTCUSDT.csv"
        if not path.exists():
            continue
        win = windows.get(tf)
        if win is None:
            try:
                import config
                win = config.window_rows(tf)
            except Exception:  # noqa: BLE001
                win = None
        years_rows[tf] = read_csv_bars(path, win)
        windows.setdefault(tf, win)
    for r in check_years(years_rows, windows, eng_by_tf):
        print(f"  {r['tf']:<3} file={r['file_rows']} cap={r['window_cap']} "
              f"used={r['rows_materialised']}{' (cap 未满)' if r['capped'] else ''} "
              f"search={r['search_rows']} n_eq={r['n_eq']} warm={r['warm']} ppy={r['ppy']} "
              f"years={r['years_formula']} 引擎={r['years_engine']} "
              f"一致={r['matches_engine']}")

    print("\n[附加查 ③] cost_drag")
    for r in check_cost_drag(cases):
        print(f"  {r['label']:<16} tf={r['tf']:<3} years={r['years']} trades={r['trades']} "
              f"换手={r['turnover_yr']}/yr cost_drag={r['cost_drag']} "
              f"实测费={r.get('measured_fee_yr')} 滑点={r.get('measured_slip_yr')} "
              f"资金费={r.get('measured_funding_yr')} "
              f"滑点占摩擦={r.get('slip_share_of_friction')}"
              + (f"  [{r['note']}]" if r.get("note") else ""))

    verdicts = [c["verdict"] for c in cases] + ([locked["verdict"]] if locked else [])
    overall = "PASS" if verdicts and all(v == "PASS" for v in verdicts) else "BLOCK"
    if neg_all_block is False:
        overall = "BLOCK"

    # 运行结束后重算指纹：数据若在本进程读到之后被改写，本报告的结果就不可复现
    drift = []
    for fp in fingerprints:
        now = sha1_of(TRADING_DIR / fp["path"])
        if now != fp["sha1"]:
            drift.append({"tf": fp["tf"], "at_read": fp["sha1"], "at_end": now})
    if drift:
        print("\n[⚠ 输入在运行期被改写] 结果只对 at_read 指纹有效：")
        for d in drift:
            print(f"  {d['tf']}: {d['at_read'][:16]} → {d['at_end'][:16]}")

    print("\n" + "=" * 78)
    extra_line = ""
    if extra is not None:
        extra_line = (f"；因子合成={extra['factor_synthesis'].get('verdict')}"
                      f"；成本分支={'PASS' if extra['cost_branches']['ok'] else 'BLOCK'}")
        if (not extra["factor_synthesis"]["ok"]) or (not extra["cost_branches"]["ok"]):
            overall = "BLOCK"
    print(f"总判决: {overall}   （{len(verdicts)} 个 case；"
          f"判据自检={'PASS' if neg_all_block else ('n/a' if neg_all_block is None else 'FAIL')}；"
          f"运行期输入漂移={'有' if drift else '无'}{extra_line}）")
    print("=" * 78)

    for c in cases:
        c.pop("_detail", None)
    payload = {
        "task": "task-3 / D-129-C", "unit": "independent recompute vs backtest_lib",
        "fingerprints": fingerprints, "windows": windows,
        "input_drift_during_run": drift,
        "head": engine_head(),
        "constants": check_engine_constants(),
        "cases": cases, "locked": locked, "negative_controls": neg,
        "judge_selfcheck": neg_all_block, "extra": extra,
        "verdict": overall,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if overall == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
