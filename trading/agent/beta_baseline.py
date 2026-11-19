# -*- coding: utf-8 -*-
"""Beta 基线策略：长期持有 + 波动率目标 + 趋势过滤（**不依赖任何 alpha 因子**）。

================================================================================
为什么有这个模块
================================================================================
本项目全部因子策略的实测结果（38,676 条试次）：净 Sharpe **−1.17**、毛利 **−0.88**，
同期买入持有 **+0.61**，跑赢买入持有的比例 **9.0%**（1h/4h 上 **0%**）。
⇒ alpha 已被证伪；唯一有正收益预期的东西是「**把 beta 拿到手，用风险控制降低回撤**」。

因此本模块刻意做成**独立基线**：
  · 只 `import math`，不 import 本项目任何模块（不是 factor_combo / evolve / 门禁链的一部分）；
  · 规则写死、可解释、**不调参寻优**（调参寻优正是被证伪的那条路）；
  · 输出与 `backtest_lib._win_metrics` 同口径的 Sharpe（日频 NAV 重采样 × sqrt(365.25)），
    这样策略与买入持有的对照是**同窗口同计价**。

================================================================================
规则（固定）
================================================================================
1. 基础仓位 = 满仓（1.0）。没有 alpha ⇒ 默认永远做多。
2. 波动率目标：`杠杆 = min(max_leverage, vol_target / 已实现年化波动率)`
   已实现波动率 = 最近 `vol_win` 根**收盘对数收益**的样本标准差(ddof=1) × sqrt(bars_per_year)。
   按周再平衡（1h = 每 168 根，4h = 每 42 根；由 `bars_per_year/52` 推出，日历等价）。
3. 趋势过滤：`close[t] > SMA(trend_ma)[t]` ⇒ 允许持仓；否则仓位降到 `trend_floor`。
   **每根 bar 判定**（趋势是「状态」，不是调仓节奏；只有波动率目标按周更新）。
   代价是趋势翻转带来的换手：1h/5 年实测约 1,600 次调仓、换手 600~900，按 1.6bps/边计
   **1.9%~2.9%/年**（4h 约 0.5%/年）—— 这是这条规则的主要成本，已含在下面所有数字里
   （不是额外加项）。
   **本实现选 0.0（全平），不是 0.3** —— 理由见下节。
4. 费率：每次调仓按「成交名义 × fee_bps/1e4」从权益里扣（默认 1.6 bps/边，
   与 `config.FEE_BPS` 同口径）。买入持有默认 0 费（与项目 `bh_rets` 口径一致）。
5. 时序（严格无前视）：`t` 收盘决策 → `t+1` 开盘成交。
   `t+1` 的收益从**开盘价**算起；`close[t] → open[t+1]` 的隔夜跳空属于**上一笔**仓位
   （`p_prev`），不属于新仓位 —— 所以「用 t+1 的高开/暴涨来赚钱」在结构上不可能。

--------------------------------------------------------------------------------
为什么趋势过滤降到 0（而不是 0.3）
--------------------------------------------------------------------------------
· 验收判据的**约束项是回撤**（平均 MaxDD ≤ 买入持有的 0.75 倍）。确认下跌趋势里
  保留 30% beta，恰恰是在「趋势说期望漂移为负」的时段里暴露 —— 它只让净值曲线看起来
  更平滑，换不来判据要的回撤削减，反而在 200 根均线反复穿越时多一层解释成本。
· 0.3 是**第三个旋钮**，没有任何先验能定它，只能靠拟合历史定 —— 那正是被证伪的那条路。
· 「均线之下不做多」是唯一一种让这个过滤成为**风险过滤**而不是「仓位微调」的解释。
  （`trend_floor` 仍可覆盖，便于做敏感性对照，但默认 0。）

--------------------------------------------------------------------------------
口径说明（避免第二套定义）
--------------------------------------------------------------------------------
· `sharpe`：日频 NAV 重采样后 `mean/std(ddof=1) × sqrt(365.25)`，与
  `backtest_lib._win_metrics` 一致（`bars_per_day = round(ppy/365.25)`：1h=24、4h=6）。
· `vol`：**逐 bar** 收益的样本标准差 × sqrt(bars_per_year) —— 即波动率目标真正控制的
  那个量，可直接和 `vol_target` 对照。
· `sharpe_bar`：逐 bar 口径的夏普（仅供核对，不用于验收）。
· `max_dd`：负值（`min(eq/cummax - 1)`），与项目一致。
· `exposure`：持仓的时间加权均值（`mean(positions[first_open:])`）。
· `turnover`：Σ|Δpos|（单边名义换手合计）；`n_rebalance`：实际发生变化的调仓次数。
· **不强制期末平仓**：最后一笔仓位按收盘价盯市，因此 `turnover` 少算一次退出（≤1.0），
  对应成本 ≤1.6bps —— 已在验收数字里显式说明，不做隐式补偿。
· 热身期（`max(trend_ma, vol_win)` 根）仓位恒为 0，权益恒为 1.0；首笔成交 = `start_index`
  那根的开盘价。买入持有对照由调用方传同一个 `first_index`，保证**同起点**。

================================================================================
输入 / 输出
================================================================================
`bars` 支持三种形态（长度必须相等）：
  · `list[dict]`：每项含 `open` `close`（可选 `ts` `high` `low` `volume`）；
  · `dict[str, Sequence]`：键 `open` `close`（可选 `ts`）；
  · `(opens, closes)` 或 `(opens, closes, ts)` 两条/三条序列。

返回 dict（必需键 + 便于审计的附加键）：
  cagr / sharpe / max_dd / vol / exposure / turnover / n_rebalance / equity_curve
  + total_return / sharpe_bar / turnover_annual / years / n_bars / start_index /
    bars_per_year / positions / vol_win_used / rebalance_every_used / 参数回显。

无前视保证：任意位置 `i` 的仓位只由 `closes[0..i-1]` 决定，权益 `eq[i]` 只用
`opens[i]` `closes[i]` `closes[i-1]`。⇒ 截断未来数据不会改变任何历史值
（`tests/test_beta_baseline.py` 用前缀不变性与「未来暴涨 bar」钉死）。
"""
from __future__ import annotations

import math
from datetime import datetime as _datetime

__all__ = ["run_beta_baseline", "buy_and_hold", "bars_per_year", "weekly_bars",
           "DEFAULTS"]

# ---------------------------------------------------------------------------
# 默认参数（写死；可覆盖，但**默认值本身是规则的一部分，不做寻优**）
# ---------------------------------------------------------------------------
DEFAULTS = {
    "vol_target": 0.25,       # 年化波动率目标
    "trend_ma": 200,          # 趋势过滤均线（根）
    "vol_win": None,          # None ⇒ 1 周（1h=168 / 4h=42），见 weekly_bars
    "max_leverage": 1.0,      # 现货口径，不加杠杆
    "fee_bps": 1.6,           # 单边费率（与 config.FEE_BPS 一致）
    "rebalance_every": None,  # None ⇒ 1 周
    "trend_floor": 0.0,       # 趋势之下降到 0（理由见模块 docstring）
}

_YEAR_DAYS = 365.0            # 与 1h=168 根/周 恰好整除；Sharpe 的年化另用 365.25（项目口径）
_BARS_PER_YEAR = {
    "1d": 365,
    "4h": 6 * 365,            # 2190
    "1h": 24 * 365,           # 8760
    "15m": 96 * 365,          # 35040
    "5m": 288 * 365,          # 105120
}
_DEFAULT_PPY = 24 * 365       # 1h


def bars_per_year(tf):
    """周期 → 每年 bar 数（未知周期回落到 1h，不抛错：基线不该因周期名崩）。"""
    return int(_BARS_PER_YEAR.get(str(tf), _DEFAULT_PPY))


def weekly_bars(ppy):
    """一年 bar 数 → 「一周」的 bar 数（1h=168、4h=42；日历等价，不是调参）。"""
    return max(1, int(round(float(ppy) / 52.0)))


# ---------------------------------------------------------------------------
# 输入归一化与校验
# ---------------------------------------------------------------------------
def _to_ts_list(raw):
    if raw is None:
        return None
    out = []
    for v in raw:
        if isinstance(v, (int, float)):
            out.append(float(v))
            continue
        stamp = getattr(v, "timestamp", None)      # datetime
        if callable(stamp):
            out.append(float(stamp()))
            continue
        try:
            out.append(float(v))                   # 数字字符串
            continue
        except (TypeError, ValueError):
            # 不是数字 ⇒ 按 ISO8601 解析；**两条路都失败就抛**（绝不静默回填 0/当前时间）
            try:
                out.append(_datetime.fromisoformat(str(v)).timestamp())
            except ValueError as exc:
                raise ValueError("ts 无法解析为时间戳: %r (%s)" % (v, exc)) from None
    return out


def _normalize_bars(bars):
    """→ (opens, closes, ts|None)。不合法一律 ValueError（不静默补数据）。"""
    if bars is None:
        raise ValueError("bars 不能为 None")
    if isinstance(bars, dict):
        low = {str(k).lower(): v for k, v in bars.items()}
        if "open" not in low or "close" not in low:
            raise ValueError("bars dict 必须含 'open' 与 'close'（可选 'ts'）")
        opens = list(low["open"])
        closes = list(low["close"])
        ts = low.get("ts")
    elif isinstance(bars, (list, tuple)):
        if len(bars) == 0:
            return [], [], None
        if isinstance(bars[0], dict):
            rows = list(bars)
            opens, closes, raw_ts = [], [], []
            for idx, r in enumerate(rows):
                if "open" not in r or "close" not in r:
                    raise ValueError("bars[%d] 缺 'open'/'close'" % idx)
                opens.append(r["open"])
                closes.append(r["close"])
                raw_ts.append(r.get("ts"))
            ts = None if all(t is None for t in raw_ts) else raw_ts
        elif len(bars) in (2, 3) and all(isinstance(x, (list, tuple)) for x in bars):
            opens, closes = list(bars[0]), list(bars[1])
            ts = list(bars[2]) if len(bars) == 3 else None
        else:
            raise ValueError("bars 序列形态只支持 (opens, closes[, ts])")
    else:
        raise ValueError("bars 必须是 list[dict] / dict[str,Seq] / (opens, closes[, ts])")

    opens = [float(x) for x in opens]
    closes = [float(x) for x in closes]
    ts = _to_ts_list(ts)
    if len(opens) != len(closes):
        raise ValueError("open/close 长度不一致: %d vs %d" % (len(opens), len(closes)))
    if ts is not None and len(ts) != len(closes):
        raise ValueError("ts 长度不一致: %d vs %d" % (len(ts), len(closes)))
    for i in range(len(closes)):
        o, c = opens[i], closes[i]
        if not (math.isfinite(o) and math.isfinite(c)):
            raise ValueError("第 %d 根 bar 的 open/close 非有限数: %r/%r" % (i, o, c))
        if o <= 0.0 or c <= 0.0:
            raise ValueError("第 %d 根 bar 的 open/close 非正: %r/%r" % (i, o, c))
    return opens, closes, ts


def _infer_ppy(ts):
    """由 ts 中位间隔反推每年 bar 数（1h → 8760，4h → 2190）。"""
    if not ts or len(ts) < 2:
        return None
    diffs = sorted(ts[i + 1] - ts[i] for i in range(len(ts) - 1))
    med = diffs[len(diffs) // 2]
    if not (med > 0):
        return None
    return _YEAR_DAYS * 86400.0 / med


def _prepare(bars, ppy, tf):
    opens, closes, ts = _normalize_bars(bars)
    if ppy is None:
        if tf is not None:
            ppy = float(bars_per_year(tf))
        else:
            ppy = _infer_ppy(ts)
            if ppy is None:
                ppy = float(_DEFAULT_PPY)
    ppy = float(ppy)
    if not (math.isfinite(ppy) and ppy > 0):
        raise ValueError("bars_per_year 必须为正: %r" % (ppy,))
    return opens, closes, ts, ppy


def _check_params(vol_target, trend_ma, vol_win, max_leverage, fee_bps,
                  rebalance_every, trend_floor):
    if not (vol_target > 0):
        raise ValueError("vol_target 必须 > 0: %r" % (vol_target,))
    if int(trend_ma) < 1:
        raise ValueError("trend_ma 必须 >= 1: %r" % (trend_ma,))
    if int(vol_win) < 2:
        raise ValueError("vol_win 必须 >= 2: %r" % (vol_win,))
    if not (max_leverage > 0):
        raise ValueError("max_leverage 必须 > 0: %r" % (max_leverage,))
    if fee_bps < 0:
        raise ValueError("fee_bps 不能为负: %r" % (fee_bps,))
    if int(rebalance_every) < 1:
        raise ValueError("rebalance_every 必须 >= 1: %r" % (rebalance_every,))
    if trend_floor < 0:
        raise ValueError("trend_floor 不能为负: %r" % (trend_floor,))


def _blank(n, base):
    out = dict(base)
    out.update({
        "cagr": 0.0, "sharpe": 0.0, "sharpe_bar": 0.0, "max_dd": 0.0, "vol": 0.0,
        "total_return": 0.0, "exposure": 0.0, "turnover": 0.0,
        "turnover_annual": 0.0, "n_rebalance": 0, "years": 0.0,
        "start_index": 0, "equity_curve": [1.0] * n, "positions": [0.0] * n,
    })
    return out


# ---------------------------------------------------------------------------
# 指标
# ---------------------------------------------------------------------------
def _stdev(xs):
    n = len(xs)
    if n < 2:
        return 0.0
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def _realized_vol(logrets, t, win, ppy):
    """t 及之前 win 根对数收益的**已实现年化波动率**；窗不够或零波动 → None。"""
    lo = t - win + 1
    if lo < 1:
        return None
    seg = logrets[lo:t + 1]
    m = sum(seg) / win
    var = sum((x - m) ** 2 for x in seg) / (win - 1)
    if not (var > 0.0):
        return None
    return math.sqrt(var) * math.sqrt(ppy)


def _daily_nav_sharpe(seg, ppy):
    """项目口径（backtest_lib._win_metrics）：日频 NAV 重采样 → mean/std×sqrt(365.25)。"""
    if len(seg) < 2 or seg[0] <= 0:
        return 0.0
    ann_days = 365.25
    bars_per_day = max(1, int(round(ppy / ann_days)))
    d_nav = [seg[0]]
    for k in range(1, len(seg)):
        if k % bars_per_day == 0:
            d_nav.append(seg[k])
    if (len(seg) - 1) % bars_per_day != 0:
        d_nav.append(seg[-1])
    rets = []
    for j in range(1, len(d_nav)):
        prev = d_nav[j - 1]
        rets.append((d_nav[j] / prev - 1.0) if prev > 0 else 0.0)
    if len(rets) < 2:
        return 0.0
    m = sum(rets) / len(rets)
    sd = _stdev(rets)
    return m / (sd + 1e-12) * math.sqrt(ann_days)


# ---------------------------------------------------------------------------
# 引擎：给定「每根 bar 开盘执行的目标仓位」序列 → 权益曲线 + 指标
# ---------------------------------------------------------------------------
def _simulate(opens, closes, ts, ppy, positions, fee_bps, first_open, base):
    n = len(closes)
    eq = [1.0] * n
    p_prev = 0.0
    turnover = 0.0
    n_reb = 0
    fee_rate = float(fee_bps) / 1e4
    for i in range(first_open, n):
        p = positions[i]
        # ① close[i-1] → open[i]：**上一笔**仓位承担的隔夜跳空
        gap = 1.0 + p_prev * (opens[i] / closes[i - 1] - 1.0)
        # ② 调仓成本：按成交名义 |Δp| × 当时权益
        d = abs(p - p_prev)
        if d > 0.0:
            turnover += d
            n_reb += 1
        eq_open = eq[i - 1] * gap * (1.0 - d * fee_rate)
        # ③ open[i] → close[i]：**新**仓位承担（成交价是开盘价，不是收盘价）
        eq[i] = eq_open * (1.0 + p * (closes[i] / opens[i] - 1.0))
        p_prev = p

    rets = [eq[i] / eq[i - 1] - 1.0 for i in range(first_open, n)]
    seg = eq[first_open - 1:]                    # 起点权益恒为 1.0（热身期空仓）

    if ts is not None and len(ts) == n:
        span = (ts[-1] - ts[first_open]) / 86400.0 / _YEAR_DAYS
    else:
        span = (n - 1 - first_open) / ppy
    years = span if span > 0 else 0.0

    total_return = seg[-1] - 1.0
    if years > 0 and seg[-1] > 0:
        cagr = seg[-1] ** (1.0 / years) - 1.0
    else:
        cagr = 0.0

    peak = seg[0]
    mdd = 0.0
    for v in seg:
        if v > peak:
            peak = v
        dd = v / peak - 1.0
        if dd < mdd:
            mdd = dd

    vol = _stdev(rets) * math.sqrt(ppy) if len(rets) >= 2 else 0.0
    if len(rets) >= 2 and vol > 0:
        mu = sum(rets) / len(rets)
        sharpe_bar = mu / (_stdev(rets) + 1e-12) * math.sqrt(ppy)
    else:
        sharpe_bar = 0.0

    held = positions[first_open:n]
    exposure = (sum(held) / len(held)) if held else 0.0

    out = dict(base)
    out.update({
        "cagr": cagr,
        "sharpe": _daily_nav_sharpe(seg, ppy),
        "sharpe_bar": sharpe_bar,
        "max_dd": mdd,
        "vol": vol,
        "total_return": total_return,
        "exposure": exposure,
        "turnover": turnover,
        "turnover_annual": (turnover / years) if years > 0 else 0.0,
        "n_rebalance": n_reb,
        "years": years,
        "start_index": int(first_open),
        "n_bars": n,
        "equity_curve": eq,
        "positions": positions,
    })
    return out


# ---------------------------------------------------------------------------
# 策略
# ---------------------------------------------------------------------------
def run_beta_baseline(bars, *, vol_target=DEFAULTS["vol_target"],
                      trend_ma=DEFAULTS["trend_ma"], vol_win=None,
                      max_leverage=DEFAULTS["max_leverage"],
                      fee_bps=DEFAULTS["fee_bps"], rebalance_every=None,
                      trend_floor=DEFAULTS["trend_floor"],
                      bars_per_year=None, tf=None):
    """长期持有 + 波动率目标 + 趋势过滤。规则见模块 docstring（不调参）。"""
    opens, closes, ts, ppy = _prepare(bars, bars_per_year, tf)
    n = len(closes)
    if vol_win is None:
        vol_win = weekly_bars(ppy)
    if rebalance_every is None:
        rebalance_every = weekly_bars(ppy)
    vol_win = int(vol_win)
    rebalance_every = int(rebalance_every)
    _check_params(vol_target, trend_ma, vol_win, max_leverage, fee_bps,
                  rebalance_every, trend_floor)

    base = {
        "vol_target": float(vol_target), "trend_ma": int(trend_ma),
        "vol_win_used": vol_win, "max_leverage": float(max_leverage),
        "fee_bps": float(fee_bps), "rebalance_every_used": rebalance_every,
        "trend_floor": float(trend_floor), "bars_per_year": ppy, "n_bars": n,
    }
    if n < 3:
        return _blank(n, base)

    # 滚动均线（O(1)/bar）：sma(t) 只用 closes[0..t]
    csum = [0.0] * (n + 1)
    for i, v in enumerate(closes):
        csum[i + 1] = csum[i] + v
    # 收盘对数收益（用于已实现波动率）
    logret = [0.0] * n
    for i in range(1, n):
        logret[i] = math.log(closes[i] / closes[i - 1])

    # 首个可决策 bar：均线要看满 trend_ma 根，波动率要 vol_win 个收益
    s0 = max(trend_ma - 1, vol_win)
    if s0 >= n - 1:
        return _blank(n, base)

    positions = [0.0] * n
    lev_base = 0.0
    for t in range(s0, n - 1):
        if (t - s0) % rebalance_every == 0:
            rv = _realized_vol(logret, t, vol_win, ppy)
            if rv is None or rv <= 0.0:
                lev_base = float(max_leverage)   # 零波动：无法估风险，不缩仓也不加杠杆
            else:
                lev_base = min(float(max_leverage), float(vol_target) / rv)
        sma_t = (csum[t + 1] - csum[t + 1 - trend_ma]) / float(trend_ma)
        tgt = lev_base if closes[t] > sma_t else float(trend_floor)
        if tgt < 0.0:
            tgt = 0.0
        if tgt > max_leverage:
            tgt = float(max_leverage)
        positions[t + 1] = tgt            # t 收盘决策 → t+1 开盘执行

    return _simulate(opens, closes, ts, ppy, positions, fee_bps, s0 + 1, base)


def buy_and_hold(bars, *, fee_bps=0.0, first_index=1, bars_per_year=None, tf=None):
    """买入持有对照：`first_index` 开盘买入、一直持有到最后一根收盘（不强制平仓）。

    与策略用**同一个 first_index** 时是同起点、同窗口、同计价。默认 0 费
    （项目 `bh_rets` 口径）；传 fee_bps 可做「BH 也付一次进场费」的稳健性对照。
    """
    opens, closes, ts, ppy = _prepare(bars, bars_per_year, tf)
    n = len(closes)
    base = {"vol_target": None, "trend_ma": None, "vol_win_used": None,
            "max_leverage": 1.0, "fee_bps": float(fee_bps),
            "rebalance_every_used": None, "trend_floor": None,
            "bars_per_year": ppy, "n_bars": n}
    if n < 3:
        return _blank(n, base)
    fi = int(first_index)
    if fi < 0:
        raise ValueError("first_index 不能为负: %r" % (first_index,))
    fi = max(1, min(fi, n - 2))
    positions = [0.0] * n
    for i in range(fi, n):
        positions[i] = 1.0
    return _simulate(opens, closes, ts, ppy, positions, fee_bps, fi, base)
