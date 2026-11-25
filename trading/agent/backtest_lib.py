"""向量化回测引擎 v3（纯 Python 3.11 标准库，金融级多空撮合与真实指标体系）。

防未来函数（look-ahead bias）设计与量化第一性原理：
1. 信号只用 <= t 收盘价计算（指标全部为滞后窗口，杜绝隐性前视）
2. 成交在 t+1 的开盘价（open-to-open 计价），持仓作用于 [Open_{t+1}, Open_{t+2}]
3. 离散三态 {-1, 0, +1} 真·多空对冲与 2x 换手手续费（Turnover = |S_t - S_{t-1}| in {0, 1, 2}）
4. 柱内 High/Low 触发止损 (SL)、止盈 (TP) 与移动追踪止损 (Trailing Stop)，保守止损优先 (SL First)
5. 真实 Daily NAV 年化夏普 (Sharpe) 与索提诺 (Sortino)，彻底根除 K 线零收益方差稀释
6. 稳健多空获利因子 (Robust PF)、非对称大赔率 (Payoff Ratio) 与多空胜率解耦
7. 纯 Python 3.11 标准库零外部依赖，O(N) 单遍流式极速计算
"""
import bisect as _bisect
import datetime as dt
import json
import logging
import math
import random
from collections import Counter, OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import config
from config import (FEE_BPS, LOCKED_FRACTION, OOS_FRACTION, PERM_BLOCK, PERM_K,
                    SLIPPAGE_BPS, SLIPPAGE_BPS_BY_TF, SLIPPAGE_BPS_DEFAULT, WF_FOLDS)

log = logging.getLogger("backtest_lib")

# ==============================================================================
# 窗口归属契约 (Window Attribution Contract) — D-003 选择面诚实性 / DECISIONS 铁律 3
# ==============================================================================
# 时间线（mode="search"：rows 已在 :1606 物理截断锁定段）：
#
#   [0, warm)          预热区   指标未成形，不做任何统计
#   [warm, split)      IS 窗口  搜索选择面的**唯一**允许证据来源
#   [split, n)         OOS 窗口 选择面不可见（真·第一层留出集），仅终审门禁读取
#   [warm, n)          full     物理上 = IS + OOS 合并（**已被选择面拟合**）
#   locked 段          末段 LOCKED_FRACTION，从未进入 search 视野，每 key 只测一次（第二层留出集）
#
# 2026-09-12 修复的「选择-验证集污染」缺陷（select-on-validation）：
# `population.fitness` 曾读取 full 窗口字段（profit_factor / win_rate / excess_sharpe /
# max_drawdown / equity_r2 / range_pf / trades / trades_per_year / avg_win / avg_loss），
# 而 full 物理上包含终审门禁具名宣称的 "OOS" 窗口 [split, n)。
# 后果：门禁的 oos_sharpe / oos_profit_factor / oos_win_rate / oos崩溃(keep=) 全部在
# 「搜索已拟合的窗口」上执行，泛化检验失效；选择目标里 96.4% 权重落在被污染的 full 上。
# 更隐蔽的第二处泄漏：fitness 的 _exit_keep 乘子读取 exit_review，而 exit_review 当时
# 以 (split, n) 为窗口 —— **纯 OOS 派生字段直接进入适应度目标**（把留出集喂给搜索）。
#
# 现行契约（由 tests/test_selection_window_honesty.py 机械锁死，非约定而是断言）：
#   ① 搜索面（population.fitness 及其全部乘子）只准读 window=="is" 的字段；
#   ② 每个由 run_backtest / rotation.run_rotation 输出的字段都必须在 FIELD_WINDOW 登记，
#      未登记字段一律视为契约违规（新字段必须显式声明窗口归属）。
FIELD_WINDOW = {
    # ---- IS 窗口：搜索选择面唯一可用证据 ----
    "is_sharpe": "is", "is_total_return": "is", "is_sortino": "is",
    "is_max_drawdown": "is", "is_trades": "is", "is_trades_per_year": "is",
    "is_years": "is", "is_avg_hold_days": "is",
    "is_win_rate": "is", "is_win_rate_long": "is", "is_win_rate_short": "is",
    "is_profit_factor": "is", "is_long_profit_factor": "is", "is_short_profit_factor": "is",
    "is_avg_win": "is", "is_avg_loss": "is", "is_payoff_ratio": "is",
    "is_expected_payoff_r": "is", "is_net_expected_payoff": "is",
    "is_skewness": "is", "is_kurtosis": "is",
    "is_equity_r2": "is", "is_k_ratio": "is", "is_pos_slope_ratio": "is",
    "is_k_smooth": "is", "is_recovery_factor": "is", "is_m_tail": "is",
    "is_excess_sharpe": "is", "bh_is_sharpe": "is", "bh_is_total_return": "is",
    "is_bull_pf": "is", "is_bull_wr": "is", "is_bull_trades": "is",
    "is_range_pf": "is", "is_range_wr": "is", "is_range_trades": "is",
    "is_bear_pf": "is", "is_bear_wr": "is", "is_bear_trades": "is",
    "is_k_regime": "is", "is_exit_review": "is",
    "is_worst_trade": "is", "is_max_consec_stops": "is",
    # cost_sensitivity 的 IS 口径成本比率（搜索面 _cost_keep 乘子的合法输入）
    "cost_is_ratio": "is", "is_base": "is", "is_stress": "is",
    "flips_negative_is": "is",
    # ---- full 窗口（IS+OOS 合并，已被选择面拟合；仅供门禁做样本内一致性约束与人类报告）----
    "tf": "full", "ppy": "full", "years": "full",
    "total_return": "full", "sharpe": "full", "sortino": "full",
    "max_drawdown": "full", "trades": "full", "trades_per_year": "full",
    "avg_hold_days": "full", "win_rate": "full", "profit_factor": "full",
    "avg_win": "full", "avg_loss": "full", "payoff_ratio": "full",
    "long_trades": "full", "short_trades": "full",
    "trades_long": "full", "trades_short": "full",
    "long_win_rate": "full", "short_win_rate": "full",
    "win_rate_long": "full", "win_rate_short": "full",
    "long_profit_factor": "full", "short_profit_factor": "full",
    "expected_payoff_r": "full", "net_expected_payoff": "full",
    "return_skewness": "full", "return_kurtosis": "full",
    "equity_r2": "full", "k_ratio": "full", "pos_slope_ratio": "full",
    "k_smooth": "full", "recovery_factor": "full", "m_tail": "full",
    "gross_exposure": "full", "net_exposure": "full", "exposure": "full",
    "worst_trade": "full", "max_consec_stops": "full",
    "bh_sharpe": "full", "bh_total_return": "full", "excess_sharpe": "full",
    "bull_pf": "full", "bull_wr": "full", "bull_trades": "full",
    "range_pf": "full", "range_wr": "full", "range_trades": "full",
    "bear_pf": "full", "bear_wr": "full", "bear_trades": "full",
    "k_regime": "full", "regime": "full",
    "beta": "full", "up_capture": "full", "down_capture": "full",
    "cvar5": "full", "worst5_bars": "full",
    "perm_p": "full", "wf_pos_ratio": "full", "wf_worst_dd": "full",
    # ---- OOS 窗口 [split, n)：选择面绝对不可读，仅终审门禁 ----
    "oos_sharpe": "oos", "oos_total_return": "oos", "oos_trades": "oos",
    "oos_win_rate": "oos", "oos_profit_factor": "oos", "oos_payoff_ratio": "oos",
    "oos_max_drawdown": "oos", "oos_equity_r2": "oos", "oos_k_smooth": "oos",
    "oos_expected_payoff_r": "oos", "oos_net_expected_payoff": "oos",
    "oos_skewness": "oos", "oos_kurtosis": "oos",
    "degradation": "oos", "exit_review": "oos",
    # cost_sensitivity 的 OOS 口径（终审 O-004 安全轨专用；搜索面禁读）
    "cost_oos_ratio": "oos", "oos_base": "oos", "oos_stress": "oos",
    "flips_negative": "oos",
    # ---- LOCKED 段：从未进入搜索视野 ----
    "locked_sharpe": "locked", "locked_return": "locked", "locked_dd": "locked",
    # ---- 非窗口派生（与时间切片无关的结构/元信息字段）----
    "template": "agnostic", "symbol": "agnostic", "params": "agnostic",
    "slippage_recheck": "agnostic", "trades_detail": "agnostic",
    "state_edge": "agnostic", "exit_ledger": "agnostic",
    "data_note": "agnostic", "rationale": "agnostic", "error": "agnostic",
    "idx": "agnostic",
}

# 搜索面可读字段（window == "is"）；population.fitness 的输入必须全部落在此集合内。
SELECTION_READABLE_FIELDS = frozenset(f for f, w in FIELD_WINDOW.items() if w == "is")
# 搜索面禁读字段（full / oos / locked）——含 OOS 切片的一切字段在此，机械锁死。
SELECTION_FORBIDDEN_FIELDS = frozenset(
    f for f, w in FIELD_WINDOW.items() if w in ("full", "oos", "locked"))

# IS 窗口的合法字段名集合（含 "is_" 前缀），由 FIELD_WINDOW 单一真源派生。
# backtest_lib.run_backtest 的 IS 导出块据此做契约驱动映射 —— 契约与实现同源。
IS_FIELD_NAMES = frozenset(f for f, w in FIELD_WINDOW.items() if w == "is")

# ==============================================================================
# 内容寻址增量缓存（UPGRADE v5.0 §2.5：ComfyUI 式脏节点惰性求值）
# ==============================================================================
# 只缓存**与策略参数无关**的上游子图：Tier-1 数据集派生量、Tier-3 信号合成。
# 执行层 `_simulate` 永远现算（它只占单次回测 ~15% 耗时，且是全部出场变体的差异所在）。
# 三条铁律：
#   ① Key 必须是**内容指纹**，绝不用 (id(rows), len(rows))——单点篡改必须立即失效
#      （陷阱 11 / §5.4 一票否决：脏缓存 = 前视检测失明）；
#   ② 缓存内一律存不可变 tuple，出缓存浅拷贝成 list（陷阱 12：防下游原地污染跨变体）；
#   ③ OrderedDict 硬上限 LRU（8 / 128 / 8），杜绝内存泄漏。

# 纯下游执行/出场/成本键：改这些**不改信号**，故 Tier-3 信号缓存必须把它们剥掉。
_EXEC_ONLY_KEYS = frozenset({
    "tp", "sl", "trail", "trail_act", "tp_pct", "sl_pct", "trail_pct",
    "sl_atr", "tp_atr", "trail_atr",
    "breakeven_r", "ignore_signal_exit", "max_hold_bars",
    "confirm_pct", "confirm_max_wait",
    "target_risk_pct", "max_leverage", "min_leverage", "mmr",
    "funding_rate_8h", "_island_probe_mult",
})

_DATASET_CTX_CACHE: OrderedDict = OrderedDict()
_DATASET_CTX_MAXSIZE = 8
_SIGNAL_CACHE: OrderedDict = OrderedDict()
_SIGNAL_CACHE_MAXSIZE = 128
_CVD_CACHE: OrderedDict = OrderedDict()
_CVD_CACHE_MAXSIZE = 8

def _rows_fingerprint(rows) -> tuple:
    """全量内容指纹（§2.5.1）：单遍解包 + C 层 `tuple.__hash__`，**无任何短路**。

    任何单根 K 线的 open/high/low/close 改动都必然改变指纹 ⇒ 缓存立即失效重算。
    `audit_lookahead.py` 的 `tampered[80]["close"] = 999.0` 与验收 A6b 的
    `rows[len(rows)//2]["close"] *= 1.25` 都在此被拦下。

    §2.5.1 第 1 条末尾的「`_LAST_ROWS_ID` 快速短路探针」前提**不成立**：只采样
    mid/last 两根 close 的探针无法感知其它位置的单点篡改（实测 rows[80] 篡改后
    指纹不变 ⇒ 脏读，正是陷阱 11 / §5.4 否决项）。故探针降级为 DatasetCtx 内的
    纯诊断字段 `_LAST_ROWS_ID`，**绝不参与命中判定**；重复 O(N) 开销改由调用链
    透传 `row_fp`（同一次回测只算一遍指纹）消除，既省时又不牺牲防篡改性。
    """
    n = len(rows)
    if n == 0:
        return (0, "", "", 0, 0, 0, 0)
    opens = tuple(float(r["open"]) for r in rows)
    highs = tuple(float(r["high"]) for r in rows)
    lows = tuple(float(r["low"]) for r in rows)
    closes = tuple(float(r["close"]) for r in rows)
    return (n, rows[0].get("ts"), rows[-1].get("ts"),
            hash(closes), hash(highs), hash(lows), hash(opens))


def _rows_aux_fingerprint(rows) -> tuple:
    """非 OHLC 列的内容哈希：`volume / taker_buy / funding_rate / ts` 全序列。

    为什么必须单列一份：`_rows_fingerprint` 按 §2.5.1 只覆盖 OHLC，但被缓存的派生量
    还读这些列——`cvd_features` 读 taker_buy+volume、`_funding_rate_for_rows` 读
    funding_rate、`_ppy`/`_regime_tags` 读内部 ts。实测只改 `rows[50]["taker_buy"]`
    或 `["volume"]` 时 OHLC 指纹不变 ⇒ CVD/DatasetCtx 脏读（陷阱 11 的同族变体）。
    故所有缓存的真实 Key 一律是 `(row_fp, aux_fp)`。原样哈希（不转 float）是**保守
    超集**：`1.0` 与 `"1.0"` 视为不同 ⇒ 只会多 miss，绝不会错 hit。
    """
    if not rows:
        return (0, 0, 0, 0)
    return (hash(tuple(r.get("volume") for r in rows)),
            hash(tuple(r.get("taker_buy") for r in rows)),
            hash(tuple(r.get("funding_rate") for r in rows)),
            hash(tuple(r.get("ts") for r in rows)))


def _compute_atr14(highs, lows, closes) -> List[float]:
    """14 周期 ATR（真实波幅 TR 的滑动均值，纯标准库 O(N) 增量，Wilder/SMA 口径）。

    因果律（陷阱 8）：`atr14[i]` 只用 `<= i` 的 K 线（TR[i] 需要已收盘的 close[i-1]）。
    建仓发生在 `opens[i]`，故撮合层只准读 `atr14[i-1]` —— 绝不偷看当根盘中波动。
    预热期（i < 13）用**已见** TR 的均值，绝不前补未来值、绝不伪造 0 波动。
    """
    n = len(closes)
    out = [0.0] * n
    if n == 0:
        return out
    win = 14
    trs = [0.0] * n
    tr_sum = 0.0
    cnt = 0
    prev_c = float(closes[0])
    for i in range(n):
        h = float(highs[i])
        lo = float(lows[i])
        c = float(closes[i])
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


def _dataset_ctx(rows, crypto: bool = True, row_fp: Optional[tuple] = None,
                 aux_fp: Optional[tuple] = None) -> Dict[str, Any]:
    """Tier-1 DatasetCtx：一次性冻结与策略参数无关的数据集派生量（LRU maxsize=8）。

    消灭单次 run_backtest 内部十余次重复遍历 rows 字典；派生量全部为不可变 tuple。
    `market_states / state_labels / regime_tags / cvd_pair / funding` 惰性求值后就地冻结。

    `row_fp / aux_fp` 只接受**同一调用链上刚由 `_rows_fingerprint(rows)` /
    `_rows_aux_fingerprint(rows)` 算出的**指纹（透传省算），不得跨数据集复用；
    缺省 None ⇒ 本函数自行全量计算，永远防篡改。
    """
    fp = _rows_fingerprint(rows) if row_fp is None else row_fp
    aux = _rows_aux_fingerprint(rows) if aux_fp is None else aux_fp
    key = (fp, aux)
    ctx = _DATASET_CTX_CACHE.get(key)
    if ctx is not None:
        _DATASET_CTX_CACHE.move_to_end(key)
        return ctx
    opens = tuple(float(r["open"]) for r in rows)
    highs = tuple(float(r["high"]) for r in rows)
    lows = tuple(float(r["low"]) for r in rows)
    closes = tuple(float(r["close"]) for r in rows)
    try:
        volumes = tuple(float(r["volume"]) for r in rows)
    except (KeyError, TypeError, ValueError):
        volumes = None      # 缺列 = None，绝不以常量伪造（D-015）
    ctx = {
        "row_fp": fp,
        "aux_fp": aux,
        # §2.5.1 要求挂载的采样探针：**仅诊断/遥测**，绝不参与缓存命中判定
        # （mid/last 两点采样感知不到其它位置的单点篡改，见 _rows_fingerprint 注释）。
        "_LAST_ROWS_ID": (id(rows), len(rows),
                          closes[len(closes) // 2] if closes else 0.0,
                          closes[-1] if closes else 0.0),
        "opens": opens, "highs": highs, "lows": lows, "closes": closes, "volumes": volumes,
        "ppy": _ppy(rows, crypto=True),
        "ppy_stock": _ppy(rows, crypto=False),
        "atr14": tuple(_compute_atr14(highs, lows, closes)),
        "bh_rets": tuple(opens[i + 1] / opens[i] - 1.0 for i in range(1, len(rows) - 1)),
        "market_states": None,
        "state_labels": None,
        "regime_tags": {},
        "cvd_pair": None,
        "funding": {},
    }
    _DATASET_CTX_CACHE[key] = ctx
    while len(_DATASET_CTX_CACHE) > _DATASET_CTX_MAXSIZE:
        _DATASET_CTX_CACHE.popitem(last=False)
    return ctx


def _lazy_market_states(ctx: Dict[str, Any]) -> tuple:
    ms = ctx.get("market_states")
    if ms is None:
        import factor_combo
        ms = tuple(factor_combo.classify_market_states(ctx["closes"]))
        ctx["market_states"] = ms
    return ms


def _lazy_state_labels(ctx: Dict[str, Any]) -> tuple:
    sl = ctx.get("state_labels")
    if sl is None:
        sl = tuple(state_labels(ctx["closes"]))
        ctx["state_labels"] = sl
    return sl


def ctx_market_states(rows, row_fp: Optional[tuple] = None,
                      aux_fp: Optional[tuple] = None) -> tuple:
    """`factor_combo.classify_market_states(closes)` 的 Tier-1 缓存读取（默认 48/96 窗口）。"""
    return _lazy_market_states(_dataset_ctx(rows, row_fp=row_fp, aux_fp=aux_fp))


def ctx_state_labels(rows, row_fp: Optional[tuple] = None,
                     aux_fp: Optional[tuple] = None) -> tuple:
    """`state_labels(closes)` 的 Tier-1 缓存读取（供 compute_state_edge=True 直接取）。"""
    return _lazy_state_labels(_dataset_ctx(rows, row_fp=row_fp, aux_fp=aux_fp))


def ctx_regime_tags(ctx: Dict[str, Any], rows, ppy) -> tuple:
    """`_regime_tags` 按 ppy 缓存（牛/熊/震荡窗口 w 随 ppy 变，故 ppy 进子键）。"""
    key = round(float(ppy), 6)
    tags = ctx["regime_tags"].get(key)
    if tags is None:
        tags = tuple(_regime_tags(rows, ppy, closes=ctx["closes"]))
        ctx["regime_tags"][key] = tags
    return tags


def ctx_cvd(ctx: Dict[str, Any], rows) -> Tuple[Optional[list], Optional[list]]:
    """`cvd_features(rows)` 惰性算一次并冻结；出缓存浅拷贝（陷阱 12）。"""
    pair = ctx.get("cvd_pair")
    if pair is None:
        d, c = cvd_features(rows)
        pair = (None if d is None else tuple(d), None if c is None else tuple(c))
        ctx["cvd_pair"] = pair
    return (None if pair[0] is None else list(pair[0]),
            None if pair[1] is None else list(pair[1]))


def cvd_features_cached(rows, window=None, row_fp: Optional[tuple] = None,
                        aux_fp: Optional[tuple] = None):
    """`cvd_features` 的内容寻址包装：同一数据集只解包/前缀和一次，供所有 7 参因子复用。

    `window=None` ⇒ 用 `CVD_WINDOW` 单一真源（该常量定义在本节之后，故不能做默认实参）。
    非默认窗口不缓存（窗口是键的一部分，避免键空间膨胀）；rows 缺 OHLC 列时
    退回原函数——保持 `cvd_features` 只要求 taker_buy/volume 的既有契约。
    Key 必须含 `aux_fp`：CVD 只读 taker_buy/volume，OHLC 指纹感知不到 flow 篡改。
    `row_fp / aux_fp` 同 `_dataset_ctx`：只接受本调用链刚算出的同一 rows 的指纹。
    """
    if window is None:
        window = CVD_WINDOW
    if window != CVD_WINDOW:
        return cvd_features(rows, window=window)
    try:
        fp = _rows_fingerprint(rows) if row_fp is None else row_fp
        aux = _rows_aux_fingerprint(rows) if aux_fp is None else aux_fp
    except (KeyError, TypeError, ValueError):
        return cvd_features(rows, window=window)
    key = (fp, aux)
    hit = _CVD_CACHE.get(key)
    if hit is None:
        d, c = cvd_features(rows, window=window)
        hit = (None if d is None else tuple(d), None if c is None else tuple(c))
        _CVD_CACHE[key] = hit
        while len(_CVD_CACHE) > _CVD_CACHE_MAXSIZE:
            _CVD_CACHE.popitem(last=False)
    else:
        _CVD_CACHE.move_to_end(key)
    return (None if hit[0] is None else list(hit[0]),
            None if hit[1] is None else list(hit[1]))


def ctx_funding_rate(ctx: Dict[str, Any], rows, symbol=None):
    """按 symbol 缓存 `_funding_rate_for_rows`，消灭每次回测重复读盘解析 CSV。

    窗口口径由 ctx 的 row_fp 承载（同一 symbol 不同时间窗 ⇒ 不同 ctx ⇒ 不同均值）。
    """
    key = str(symbol or "").strip().upper()
    if key in ctx["funding"]:
        return ctx["funding"][key]
    val = _funding_rate_for_rows(rows, symbol)
    ctx["funding"][key] = val
    return val


def warm_dataset_ctx(rows, sym=None) -> Dict[str, Any]:
    """Fork 前 CoW 预热（§2.5.1 第 3 条）：把该数据集的全部静态派生量算好并冻结。

    Linux `fork` 下内层 Pool 的子进程通过操作系统页表**零拷贝**继承这些不可变 tuple，
    连 IPC 都不需要。Windows（spawn）下本函数只把主进程缓存填热，无副作用、可安全调用。
    """
    ctx = _dataset_ctx(rows)
    _lazy_market_states(ctx)
    _lazy_state_labels(ctx)
    ctx_regime_tags(ctx, rows, ctx["ppy"])
    ctx_regime_tags(ctx, rows, ctx["ppy_stock"])
    ctx_cvd(ctx, rows)
    ctx_funding_rate(ctx, rows, sym)
    return ctx


def clear_backtest_caches() -> None:
    """清空 Tier-1/Tier-3/CVD 缓存（验收 A6a 的冷算对照轨 / 单测隔离用）。"""
    _DATASET_CTX_CACHE.clear()
    _SIGNAL_CACHE.clear()
    _CVD_CACHE.clear()


def _sig_struct_json(params_dict: Dict[str, Any]) -> str:
    """剥离纯下游执行/出场键后的规范化信号结构 JSON（Tier-3 键的第三分量）。"""
    stripped = {k: v for k, v in params_dict.items() if k not in _EXEC_ONLY_KEYS}
    return json.dumps(stripped, sort_keys=True, ensure_ascii=False, default=str)


# ---------- 指标（全部滞后窗口，无前视，纯 Python 3.11 标准库 O(N) 单遍算法，TradingView 同构） ----------

def sma(xs, n):
    """简单移动平均 SMA (O(N) 增量滑动更新)。"""
    l_x = len(xs)
    out = [None] * l_x
    if l_x < n or n <= 0:
        return out
    s = sum(xs[:n])
    inv_n = 1.0 / n
    out[n - 1] = s * inv_n
    for i in range(n, l_x):
        s += xs[i] - xs[i - n]
        out[i] = s * inv_n
    return out

def ema(xs, n):
    """指数移动平均 EMA (alpha = 2 / (n + 1))。"""
    l_x = len(xs)
    out = [None] * l_x
    if l_x == 0 or n <= 0:
        return out
    k = 2.0 / (n + 1.0)
    one_minus_k = 1.0 - k
    val = xs[0]
    out[0] = val
    for i in range(1, l_x):
        val = xs[i] * k + val * one_minus_k
        out[i] = val
    return out

def rsi(xs, n):
    """Wilder's RMA RSI (与 TradingView ta.rsi 100% 对齐，首 n 根变动 SMA 初始化)。"""
    l_x = len(xs)
    out = [None] * l_x
    if l_x <= n or n <= 0:
        return out
    ag, al = 0.0, 0.0
    for i in range(1, n + 1):
        d = xs[i] - xs[i - 1]
        if d > 0:
            ag += d
        else:
            al -= d
    ag /= n
    al /= n
    rs = ag / max(al, 1e-12)
    out[n] = 100.0 - (100.0 / (1.0 + rs))
    inv_n = 1.0 / n
    n_minus_1 = n - 1
    for i in range(n + 1, l_x):
        d = xs[i] - xs[i - 1]
        if d > 0:
            ag = (ag * n_minus_1 + d) * inv_n
            al = (al * n_minus_1) * inv_n
        else:
            ag = (ag * n_minus_1) * inv_n
            al = (al * n_minus_1 - d) * inv_n
        rs = ag / max(al, 1e-12)
        out[i] = 100.0 - (100.0 / (1.0 + rs))
    return out

def roc(xs, n):
    """价格变动率 (Rate of Change)。"""
    out = [None] * len(xs)
    for i in range(len(xs)):
        if i < n:
            continue
        prev = xs[i - n]
        out[i] = (xs[i] / prev - 1.0) if prev else None
    return out

def stdev_win(xs, n):
    """总体标准差 (Population Stdev, ddof=0，与 TradingView ta.stdev(..., true) 对齐)。"""
    l_x = len(xs)
    out = [None] * l_x
    if l_x < n or n <= 0:
        return out
    s = sum(xs[:n])
    s2 = sum(x * x for x in xs[:n])
    inv_n = 1.0 / n
    m = s * inv_n
    var = max(0.0, (s2 * inv_n) - (m * m))
    out[n - 1] = math.sqrt(var)
    for i in range(n, l_x):
        new_v = xs[i]
        old_v = xs[i - n]
        s += new_v - old_v
        s2 += new_v * new_v - old_v * old_v
        m = s * inv_n
        var = max(0.0, (s2 * inv_n) - (m * m))
        out[i] = math.sqrt(var)
    return out

def bollinger_bands(xs, n, k):
    """布林带 (总体标准差 ddof=0，O(N) 增量滑动算法)。"""
    l_x = len(xs)
    mid = [None] * l_x
    upper = [None] * l_x
    lower = [None] * l_x
    if l_x < n or n <= 0:
        return mid, upper, lower
    s = sum(xs[:n])
    s2 = sum(x * x for x in xs[:n])
    inv_n = 1.0 / n
    m = s * inv_n
    var = max(0.0, (s2 * inv_n) - (m * m))
    sd = math.sqrt(var)
    mid[n - 1] = m
    upper[n - 1] = m + k * sd
    lower[n - 1] = m - k * sd
    for i in range(n, l_x):
        new_v = xs[i]
        old_v = xs[i - n]
        s += new_v - old_v
        s2 += new_v * new_v - old_v * old_v
        m = s * inv_n
        var = max(0.0, (s2 * inv_n) - (m * m))
        sd = math.sqrt(var)
        mid[i] = m
        upper[i] = m + k * sd
        lower[i] = m - k * sd
    return mid, upper, lower

# ---------- 信号 (离散三态空间 {-1, 0, +1} 真·多空对冲与 direction_mode 路由) ----------

def signal_sma_cross(closes, p):
    fast_p = int(p.get("fast", 15))
    slow_p = int(p.get("slow", 60))
    direction_mode = str(p.get("direction_mode", "dual")).lower()
    f, s = sma(closes, fast_p), sma(closes, slow_p)
    sig = [0] * len(closes)
    for i in range(len(closes)):
        if f[i] is not None and s[i] is not None:
            if direction_mode == "dual":
                sig[i] = 1 if f[i] > s[i] else (-1 if f[i] < s[i] else 0)
            elif direction_mode == "long":
                sig[i] = 1 if f[i] > s[i] else 0
            elif direction_mode == "short":
                sig[i] = -1 if f[i] < s[i] else 0
    return sig

def signal_ema_cross(closes, p):
    fast_p = int(p.get("fast", 12))
    slow_p = int(p.get("slow", 50))
    direction_mode = str(p.get("direction_mode", "dual")).lower()
    f, s = ema(closes, fast_p), ema(closes, slow_p)
    sig = [0] * len(closes)
    for i in range(len(closes)):
        if f[i] is not None and s[i] is not None:
            if direction_mode == "dual":
                sig[i] = 1 if f[i] > s[i] else (-1 if f[i] < s[i] else 0)
            elif direction_mode == "long":
                sig[i] = 1 if f[i] > s[i] else 0
            elif direction_mode == "short":
                sig[i] = -1 if f[i] < s[i] else 0
    return sig

def signal_rsi_reversion(closes, p):
    period = int(p.get("period", 14))
    os_lvl = float(p.get("oversold", 30.0))
    exit_lvl = float(p.get("exit_level", 50.0))
    direction_mode = str(p.get("direction_mode", "dual")).lower()
    ob_lvl = float(p.get("overbought", 100.0 - os_lvl))
    exit_ob = float(p.get("exit_level_short", 100.0 - exit_lvl))
    r = rsi(closes, period)
    sig = [0] * len(closes)
    pos = 0
    for i in range(len(closes)):
        val = r[i]
        if val is not None:
            if direction_mode == "dual":
                if val < os_lvl:
                    pos = 1
                elif val > ob_lvl:
                    pos = -1
                elif pos == 1 and val > exit_lvl:
                    pos = 0
                elif pos == -1 and val < exit_ob:
                    pos = 0
            elif direction_mode == "long":
                if val < os_lvl:
                    pos = 1
                elif pos == 1 and val > exit_lvl:
                    pos = 0
            elif direction_mode == "short":
                if val > ob_lvl:
                    pos = -1
                elif pos == -1 and val < exit_ob:
                    pos = 0
        sig[i] = pos
    return sig

def signal_bollinger_breakout(closes, p):
    n = int(p.get("n", 30))
    k = float(p.get("k", 2.2))
    exit_mid = bool(p.get("exit_mid", True))
    direction_mode = str(p.get("direction_mode", "dual")).lower()
    mid, up, dn = bollinger_bands(closes, n, k)
    sig = [0] * len(closes)
    pos = 0
    for i in range(len(closes)):
        m, u, d = mid[i], up[i], dn[i]
        if m is not None and u is not None and d is not None:
            c = closes[i]
            if direction_mode == "dual":
                if c > u:
                    pos = 1
                elif c < d:
                    pos = -1
                elif exit_mid:
                    if pos == 1 and c < m:
                        pos = 0
                    elif pos == -1 and c > m:
                        pos = 0
            elif direction_mode == "long":
                if c > u:
                    pos = 1
                elif exit_mid and pos == 1 and c < m:
                    pos = 0
            elif direction_mode == "short":
                if c < d:
                    pos = -1
                elif exit_mid and pos == -1 and c > m:
                    pos = 0
        sig[i] = pos
    return sig

def signal_momentum(closes, p):
    lookback = int(p.get("lookback", 24))
    thresh = abs(float(p.get("threshold", 0.015)))
    direction_mode = str(p.get("direction_mode", "dual")).lower()
    m = roc(closes, lookback)
    sig = [0] * len(closes)
    for i in range(len(closes)):
        if m[i] is not None:
            if direction_mode == "dual":
                sig[i] = 1 if m[i] > thresh else (-1 if m[i] < -thresh else 0)
            elif direction_mode == "long":
                sig[i] = 1 if m[i] > thresh else 0
            elif direction_mode == "short":
                sig[i] = -1 if m[i] < -thresh else 0
    return sig

SIGNALS = {
    "sma_cross": signal_sma_cross,
    "ema_cross": signal_ema_cross,
    "rsi_reversion": signal_rsi_reversion,
    "bollinger_breakout": signal_bollinger_breakout,
    "momentum": signal_momentum,
}


_OHLCV_TEMPLATES = frozenset(("liquidity_grab", "orderflow_imbalance", "iceberg_detection"))


def _derive_ohlcv(rows, consumer):
    """D-015 诚实数据纪律：OHLCV 需求路径的 high/low/volume 派生（唯一合法入口）。

    缺列 / None / rows 缺失 → log.warning + ValueError（经 worker.py 单 spec error 记拒因），
    绝不以 close 顶替或常量伪造（旧版 `r.get("high") or r["close"]` / `volume or 0.0`
    的静默顶替与零填充全部废除）。调用方显式提供的真实序列（5 参插件签名路径）不受此约束。
    """
    if rows is None:
        log.warning("%s honest-fail: rows 缺失，无法派生 OHLCV", consumer)
        raise ValueError(
            f"{consumer} 需要 OHLCV rows（high/low/volume），但 rows 缺失"
            "——拒绝以 closes/常量伪造（D-015：宁可诚实失败绝不造假）")
    try:
        highs = [float(r["high"]) for r in rows]
        lows = [float(r["low"]) for r in rows]
        vols = [float(r["volume"]) for r in rows]
    except (KeyError, TypeError) as exc:
        log.warning("%s honest-fail: rows 缺 OHLCV 列(%s)，拒绝 close 顶替", consumer, exc)
        raise ValueError(
            f"{consumer} 数据集缺 OHLCV 列({exc})——拒绝以 close 顶替/常量伪造"
            "（D-015 诚实数据纪律：由 worker 记为该 spec 的 error 拒因；"
            "closes-only 策略请改用菜单 2 参模板路径）") from exc
    if len(highs) != len(rows) or len(lows) != len(rows) or len(vols) != len(rows):
        raise ValueError(
            f"{consumer} OHLCV 派生长度与 bar 数不符——拒绝补零/截断对齐（诚实失败）")
    return highs, lows, vols


def _call_signal(template, closes, params, rows=None, highs=None, lows=None, vols=None):
    """统一调用 SIGNALS 中的信号函数，自动适配 2-arg 与 5-arg 签名。

    D-111 诚实数据纪律：模板不在 SIGNALS ⇒ **诚实失败**（KeyError + log.warning），
    与 dispatch_signal「未知模板保持 KeyError 语义」同向；**不再**回退到全零信号
    （那会让「模板不可解析」在台账里长成一条「跑完了、0 笔」的正常试次）。
    """
    fn = SIGNALS.get(template)
    if fn is None:
        log.warning("backtest_lib honest-fail: 未知菜单模板 %r 不可调用，拒绝伪造零信号", template)
        raise KeyError(
            f"_call_signal: 模板 {template!r} 不在 SIGNALS 注册表内"
            "——拒绝以全零信号伪造（D-111 诚实数据纪律）")
    if template == "combo":
        # 组合信号透传 rows，由组合内部对各子模板按需诚实派生 OHLCV（closes-only 子组合零要求）
        return fn(closes, params, rows=rows)
    if template in _OHLCV_TEMPLATES:
        if highs is None and rows is not None:
            highs, lows, vols = _derive_ohlcv(rows, f"signal[{template}]")
        if highs is not None:
            return fn(closes, highs, lows, vols, params)
    return fn(closes, params)


def signal_combo(closes, p, rows=None, highs=None, lows=None, vols=None):
    """组合信号（结构级合成，D-003 自主探索开放维度）：
    主信号 gate 提供方向，过滤门 filter 方向一致才放行（方向冲突/中性则空仓）。

    p 结构: {"gate": {"template": <tpl>, "params": {...}},
             "filter": {"template": <tpl>, "params": {...}},
             ... 其余字段(tp/sl/trail/direction_mode 等)透传}
    filter 缺省时退化为纯 gate 信号（向后兼容单模板）。
    D-111：gate/filter 声明了却不在 SIGNALS ⇒ **诚实失败**（KeyError + log.warning），
    两种旧写法都是静默伪造——gate 不可解析时回全零信号（该 spec 长得像「没信号」），
    filter 不可解析时**丢掉过滤门照跑**（跑的是另一个 spec，收益却记在原 spec 头上）。
    """
    gate = p.get("gate") or {}
    filt = p.get("filter") or {}
    g_tpl = str(gate.get("template") or "ema_cross").strip()
    if g_tpl not in SIGNALS:
        log.warning("backtest_lib honest-fail: combo 的 gate 模板 %r 不可解析，拒绝伪造零信号", g_tpl)
        raise KeyError(
            f"signal_combo: gate 模板 {g_tpl!r} 不在 SIGNALS 注册表内"
            "——拒绝以全零信号伪造（D-111 诚实数据纪律）")
    g_p = dict(gate.get("params") or {})
    for k in ("direction_mode", "tp", "sl", "trail", "trail_act", "exit_mid"):
        if k in p:
            g_p.setdefault(k, p[k])
    g_sig = _call_signal(g_tpl, closes, g_p, rows=rows, highs=highs, lows=lows, vols=vols)

    f_tpl = str((filt.get("template") or "")).strip()
    if not f_tpl:
        return g_sig          # 刻意保留：确实没声明 filter = 无过滤门（向后兼容）
    if f_tpl not in SIGNALS:
        log.warning("backtest_lib honest-fail: combo 的 filter 模板 %r 不可解析，拒绝丢掉过滤门照跑",
                    f_tpl)
        raise KeyError(
            f"signal_combo: filter 模板 {f_tpl!r} 不在 SIGNALS 注册表内"
            "——拒绝静默丢掉过滤门（D-111 诚实数据纪律）")
    f_p = dict(filt.get("params") or {})
    f_p.setdefault("direction_mode", str(p.get("direction_mode", "dual")).lower())
    f_sig = _call_signal(f_tpl, closes, f_p, rows=rows, highs=highs, lows=lows, vols=vols)

    out = []
    for g, f in zip(g_sig, f_sig):
        if g != 0 and f == g:
            out.append(g)
        else:
            out.append(0)
    return out


def signal_factor_combo(closes, p):
    """多因子组合中台信号（R3）：连续归一化加权得分与离散投票共识。"""
    import factor_combo
    return factor_combo.signal_factor_combo(closes, p)


SIGNALS["combo"] = signal_combo
SIGNALS["factor_combo"] = signal_factor_combo

CVD_WINDOW = 288   # cvdn 滚动归一窗口（约24h@5m）；固定值保证截尾/全量逐bar一致


def cvd_features(rows, window=CVD_WINDOW):
    """主动买卖盘特征（D-015）：每根 δ=2×taker_buy−volume（主动买−主动卖），
    cvdn=滚动 window 根净流入/总成交量 ∈[-1,1]。
    数据无 taker_buy 列 → 返回 (None, None)，绝不伪造（宁可缺数据不可造假）。
    前缀和实现只看截至当前 bar：截尾/全量逐 bar 一致，可过信号沙箱因果双算门。"""
    n = len(rows)
    if not n:
        return None, None
    deltas, vols = [], []
    for r in rows:
        tb = r.get("taker_buy")
        if tb is None or tb == "":
            return None, None
        v = float(r.get("volume") or 0.0)
        vols.append(v)
        deltas.append(2.0 * float(tb) - v)
    pv = [0.0] * (n + 1)
    pd = [0.0] * (n + 1)
    for i in range(n):
        pv[i + 1] = pv[i] + vols[i]
        pd[i + 1] = pd[i] + deltas[i]
    out = []
    for i in range(n):
        j = max(0, i + 1 - window)
        vv = pv[i + 1] - pv[j]
        out.append((pd[i + 1] - pd[j]) / vv if vv > 0 else 0.0)
    return deltas, out


def _with_symbol(spec):
    """返回 `spec["params"]` 的**副本**，并以 `_symbol` 注入 `spec["symbol"]`（D-083）。

    为什么需要：K 线 rows 里**没有 symbol 键**（实测行键 =
    close/high/low/open/taker_buy/ts/volume），所以任何需要按标的取外部序列的因子
    （当前只有 `funding_crowding`）都无处得知自己在算哪个标的。
    为什么用副本：`params.jsonable_key()` 读的是**存储的** spec["params"]，
    若就地写入会改变去重键 ⇒ 让「同一结构不同标的」不再被判为重复（行为变更）。
    `dict(...)` 复制把这件事挡掉。
    键名带下划线前缀：与真实搜索参数命名空间隔离，`params._normalize_factor_combo`
    只读白名单键，多出的 `_symbol` 会被忽略。
    """
    out = dict(spec.get("params") or {})
    sym = spec.get("symbol")
    if sym:
        out.setdefault("_symbol", str(sym).strip().upper())
    return out


def dispatch_signal(template, rows, closes, params_dict, row_fp=None, aux_fp=None):
    """Tier-3 SignalSynthesis 缓存外壳（v5.0 §2.5.3）+ 原信号分发契约。

    Key = `(row_fp, aux_fp, template, sig_struct_json, hash(closes))`：
    - `sig_struct_json` 已剥离 `_EXEC_ONLY_KEYS` ⇒ 只改 tp/sl/trail/*_atr/trail_act/
      confirm/杠杆/资金费的出场变体 **100% 跳过整个 factor_combo**；
    - 同一策略连跑 search → cost_sensitivity → walk_forward → cpcv 四道大闸时后三道全命中；
    - `aux_fp` 覆盖 volume/taker_buy/funding_rate/ts：flow 因子与资金费率因子读这些列，
      只靠 OHLC 指纹会脏读（陷阱 11）；
    - 追加 `hash(closes)` 是**保守超集**：调用方传入的 closes 若与 rows 内容不一致
      （历史契约只校验长度），也绝不会命中脏缓存。只会多 miss，不会错 hit。
    缓存内只存不可变 tuple，出缓存浅拷贝 list（陷阱 12）；失败（KeyError/ValueError）
    不入缓存 ⇒ D-111 诚实失败语义逐字保留。
    `row_fp / aux_fp` 由调用方（run_backtest / walk_forward / cpcv_evaluate）从同一 rows
    的 DatasetCtx 透传，省掉重复 O(N) 指纹；裸调时本函数自行全量计算。
    """
    if len(rows) != len(closes):
        # 长度不符的诚实失败判据只有一份实现，交给 _dispatch_signal_raw 抛
        return _dispatch_signal_raw(template, rows, closes, params_dict)
    try:
        fp = _rows_fingerprint(rows) if row_fp is None else row_fp
        aux = _rows_aux_fingerprint(rows) if aux_fp is None else aux_fp
        key = (fp, aux, template, _sig_struct_json(params_dict), hash(tuple(closes)))
    except (KeyError, TypeError, ValueError):
        return _dispatch_signal_raw(template, rows, closes, params_dict)
    hit = _SIGNAL_CACHE.get(key)
    if hit is not None:
        _SIGNAL_CACHE.move_to_end(key)
        return list(hit)
    sig = _dispatch_signal_raw(template, rows, closes, params_dict, row_fp=fp, aux_fp=aux)
    _SIGNAL_CACHE[key] = tuple(sig)
    _SIGNAL_CACHE.move_to_end(key)
    while len(_SIGNAL_CACHE) > _SIGNAL_CACHE_MAXSIZE:
        _SIGNAL_CACHE.popitem(last=False)
    return sig


def _dispatch_signal_raw(template, rows, closes, params_dict, row_fp=None, aux_fp=None):
    """信号分发（D-012/D-015/R3）：菜单信号只吃 closes；多因子假设族（factor_combo /
    factor_rank / factor_consensus）吃 rows/closes/params；
    插件信号按签名双约定——5 参吃 OHLCV；7 参额外获得 (taker_delta, cvd_norm) 主动买卖流（仅永续源数据集有，
    缺列时诚实抛错由上游记拒因，绝不喂零伪造）。未知模板保持 KeyError 语义。

    D-015 诚实数据纪律（对抗审计 Worker B 转介项）：本分发层与 _call_signal 懒派生路径
    一律经 _derive_ohlcv 取真实 high/low/volume——缺列/None/rows 缺失/长度不符均
    ValueError+log，绝不以 close 顶替或常量伪造；closes-only 菜单模板（2 参签名）保持零要求兼容。

    D-111：**「未知模板保持 KeyError 语义」现在覆盖 combo 的子模板**（gate/filter）。
    顶层模板在本层判，combo 的 gate/filter 模板由 signal_combo 判——两处都只认 SIGNALS，
    不可解析一律 KeyError+log（经 worker.py 单 spec except 记为 error 拒因），不再伪造信号。
    """
    if len(rows) != len(closes):
        log.warning("backtest_lib honest-fail: dispatch rows/closes 长度不符 (%d != %d)",
                    len(rows), len(closes))
        raise ValueError(
            f"dispatch_signal: rows({len(rows)}) 与 closes({len(closes)}) 长度不符"
            "——拒绝错位喂入（D-015 诚实数据纪律）")
    import factor_combo
    if template in factor_combo.MULTIFACTOR_TEMPLATES:
        return factor_combo.compute_signals(rows, closes, params_dict, family=template,
                                            row_fp=row_fp, aux_fp=aux_fp)
    if template == "combo":
        # rows 透传，OHLCV 由 _call_signal 对 OHLCV 子模板按需诚实派生（closes-only 子组合零要求）
        return signal_combo(closes, params_dict, rows=rows)
    fn = SIGNALS.get(template)
    if fn is not None:
        return _call_signal(template, closes, params_dict, rows=rows)
    import signal_sandbox
    fn = signal_sandbox.load_signal(template)
    highs, lows, vols = _derive_ohlcv(rows, f"plugin[{template}]")
    total_args = fn.__code__.co_argcount + len(fn.__defaults__ or ())
    if total_args >= 7:
        delta, cvdn = cvd_features_cached(rows, row_fp=row_fp, aux_fp=aux_fp)
        if delta is None:
            raise ValueError(
                f"数据集缺主动买卖量列(taker_buy)，CVD 插件 {template} 无法计算"
                "——该标的该周期需 Binance 合约(fapi)源重拉")
        return fn(closes, highs, lows, vols, delta, cvdn, params_dict)
    return fn(closes, highs, lows, vols, params_dict)



def entry_confirm(sig, closes, confirm_pct=0.0, max_wait=0):
    """入场确认后处理（阶段2反问：同样的信号，有没有更好的入场时机）。

    对原始信号序列做入场时机过滤：
      - 信号 +1/-1 出现后，不立即持仓，而是等待价格沿信号方向继续移动 confirm_pct
        （突破确认/动量确认），或等待最多 max_wait 根 bar（回踩确认窗口）；
      - 窗口内未确认 → 放弃该信号（0）；
      - confirm_pct=0 且 max_wait=0 → 原样返回（立即入场，向后兼容）。
    返回与 sig 等长的处理后信号序列。
    """
    n = len(sig)
    if confirm_pct <= 0 and max_wait <= 0:
        return list(sig)
    out = [0] * n
    pending = 0      # 待确认信号方向
    pending_bar = 0  # 信号出现 bar
    for i in range(n):
        s = sig[i]
        if s != 0 and pending == 0:
            pending, pending_bar = s, i
        if pending != 0:
            # 方向反转 → 放弃旧信号，接受新方向
            if s != 0 and s != pending:
                pending, pending_bar = s, i
            elif i > pending_bar + 1:
                if pending == 1 and closes[i] >= closes[pending_bar] * (1.0 + confirm_pct):
                    out[i] = 1
                    pending = 0
                elif pending == -1 and closes[i] <= closes[pending_bar] * (1.0 - confirm_pct):
                    out[i] = -1
                    pending = 0
                elif max_wait and i - pending_bar >= max_wait:
                    pending = 0
            # 信号出现的当根不立即执行（等待确认）
    return out


# ---------- 工具与数学精算（DSR、正态分布分位数、偏度与峰度、期望收益） ----------

EULER_GAMMA = 0.5772156649015328606065


def norm_cdf(x: float) -> float:
    """标准正态累积分布函数 Phi(x)（纯标准库 math.erfc 实现）。"""
    return 0.5 * math.erfc(-float(x) / math.sqrt(2.0))


def norm_ppf(p: float) -> float:
    """标准正态分位数函数 (Inverse CDF) Phi^{-1}(p)（Acklam 高精度有理逼近，误差 < 1.15e-9）。"""
    p = float(p)
    if p <= 0.0 or p >= 1.0:
        if p == 0.0:
            return -float("inf")
        if p == 1.0:
            return float("inf")
        raise ValueError("p must be in (0, 1)")

    a = (-39.69683028665376, 220.9460984245205, -275.9285104469687,
         138.3577518672690, -30.66479806614716, 2.506628277459239)
    b = (-54.47609879822406, 161.5858368580409, -155.6989798598866,
         66.80131188771972, -13.28068155288572)
    c = (-0.007784894002430293, -0.3223964580411365, -2.400758277161838,
         -2.549732539343734, 4.374664141464968, 2.938163982698783)
    d = (0.007784695709041462, 0.3224671290700398, 2.445134137142996,
         3.754408661907416)

    p_low = 0.02425
    p_high = 1.0 - p_low
    if p < p_low:
        q = math.sqrt(-2.0 * math.log(p))
        x = (((((c[0]*q + c[1])*q + c[2])*q + c[3])*q + c[4])*q + c[5]) / ((((d[0]*q + d[1])*q + d[2])*q + d[3])*q + 1.0)
    elif p <= p_high:
        q = p - 0.5
        r = q * q
        x = (((((a[0]*r + a[1])*r + a[2])*r + a[3])*r + a[4])*r + a[5])*q / (((((b[0]*r + b[1])*r + b[2])*r + b[3])*r + b[4])*r + 1.0)
    else:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        x = -(((((c[0]*q + c[1])*q + c[2])*q + c[3])*q + c[4])*q + c[5]) / ((((d[0]*q + d[1])*q + d[2])*q + d[3])*q + 1.0)
    return x


def calc_skewness_kurtosis(xs: List[float]) -> Tuple[float, float]:
    """计算样本收益率偏度 (gamma_3) 与皮尔逊峰度 (gamma_4，正态分布=3.0)。"""
    n = len(xs)
    if n < 3:
        return 0.0, 3.0
    mean = sum(xs) / n
    m2 = sum((x - mean) ** 2 for x in xs) / n
    if m2 < 1e-12:
        return 0.0, 3.0
    m3 = sum((x - mean) ** 3 for x in xs) / n
    m4 = sum((x - mean) ** 4 for x in xs) / n
    std = math.sqrt(m2)
    skew = m3 / (std ** 3)
    kurt = m4 / (m2 ** 2)
    return skew, kurt


def expected_max_sharpe(n_trials: int, var_trials: float = 1.0) -> float:
    """计算在零假设与多重检验下，N 次试验的最大夏普比率理论期望值 E[max(SR_N)]。
    
    采用 Bailey & Lopez de Prado (2014) 分位数闭式解结合欧拉-马歇罗尼常数 gamma：
    E[max(SR_N)] ≈ sqrt(V) * ((1 - gamma) * Phi^{-1}(1 - 1/N) + gamma * Phi^{-1}(1 - 1/(N * e)))
    """
    if n_trials <= 1:
        return 0.0
    gamma = EULER_GAMMA
    std_v = math.sqrt(max(0.0, float(var_trials)))
    p1 = max(1e-12, min(1.0 - 1e-12, 1.0 - 1.0 / n_trials))
    p2 = max(1e-12, min(1.0 - 1e-12, 1.0 - 1.0 / (n_trials * math.e)))
    return std_v * ((1.0 - gamma) * norm_ppf(p1) + gamma * norm_ppf(p2))


def deflated_sharpe_ratio(
    observed_sharpe: float,
    n_trials: int,
    returns: Optional[List[float]] = None,
    skew: Optional[float] = None,
    kurt: Optional[float] = None,
    t_samples: Optional[int] = None,
    var_trials: float = 1.0,
    ann_factor: float = 365.25,
) -> Dict[str, Any]:
    """Deflated Sharpe Ratio (DSR) 多重检验降准与显著性检验。
    
    扣除 N 次累积试验选择偏差带来的幸运噪声期望，并结合非正态分布偏度 (gamma_3) 与肥尾峰度 (gamma_4) 调整夏普估计方差。
    """
    if returns is not None and len(returns) >= 3:
        calc_s, calc_k = calc_skewness_kurtosis(returns)
        skew = calc_s if skew is None else skew
        kurt = calc_k if kurt is None else kurt
        t_samples = len(returns) if t_samples is None else t_samples

    skew = 0.0 if skew is None else float(skew)
    kurt = 3.0 if kurt is None else float(kurt)
    t_samples = 1095 if (t_samples is None or t_samples < 2) else int(t_samples)

    sr0_ann = expected_max_sharpe(n_trials, var_trials=var_trials)

    sqrt_ann = math.sqrt(max(1.0, ann_factor))
    sr_period = observed_sharpe / sqrt_ann
    sr0_period = sr0_ann / sqrt_ann

    # Lo / Mertens 统计量渐近方差
    var_term = (1.0 - skew * sr_period + ((kurt - 1.0) / 4.0) * (sr_period ** 2)) / max(1, t_samples - 1)
    se_sr = math.sqrt(max(1e-12, var_term))

    z_dsr = (sr_period - sr0_period) / se_sr
    p_val = norm_cdf(-z_dsr)
    haircut_sr = observed_sharpe - sr0_ann

    return {
        "dsr_stat": round(z_dsr, 4),
        "dsr_pvalue": round(p_val, 4),
        "expected_max_sr": round(sr0_ann, 4),
        "deflated_sharpe": round(haircut_sr, 4),
        "se_sr": round(se_sr, 6),
        "skewness": round(skew, 4),
        "kurtosis": round(kurt, 4),
        "t_samples": t_samples,
        "n_trials": n_trials,
        "is_significant": bool(p_val <= 0.05),
    }


def expected_payoff_per_r(win_rate: float, payoff_ratio: float) -> float:
    """计算单位风险 R 的单笔数学期望：E = W * Payoff - (1 - W)。"""
    w = max(0.0, min(1.0, float(win_rate)))
    p = max(0.0, float(payoff_ratio))
    return round(w * p - (1.0 - w), 4)


def _epoch(ts):
    if isinstance(ts, (int, float)):
        if ts > 1e11:
            return float(ts) / 1000.0
        return float(ts)
    ts_clean = str(ts).replace("Z", "+00:00")
    if "T" in ts_clean:
        d = dt.datetime.fromisoformat(ts_clean)
        return d.timestamp() if d.tzinfo else d.replace(tzinfo=dt.timezone.utc).timestamp()
    if "-" in ts_clean:
        return dt.datetime.fromisoformat(ts_clean + "T00:00:00+00:00").timestamp()
    try:
        val = float(ts)
        if val > 1e11:
            return val / 1000.0
        return val
    except Exception:
        return 0.0

def _ppy(rows, crypto=True):
    """由 K 线间距推断年化周期数（Sharpe 年化因子随周期自适应）。

    金融铁律：股票日线一年只有 252 个交易日，年化必须用 252（用 365 会虚高 ~20%）；
    加密 7×24 按实际 K 线间距（1d→365.25, 1h→8766, 5m→105192）。
    """
    deltas = []
    for i in range(1, min(len(rows), 60)):
        d = _epoch(rows[i]["ts"]) - _epoch(rows[i - 1]["ts"])
        if d > 0:
            deltas.append(d)
    if not deltas:
        return 252.0 if not crypto else 365.25
    med = sorted(deltas)[len(deltas) // 2]
    if not crypto and med >= 0.9 * 86400:
        return 252.0
    return max(1.0, 365.25 * 86400 / med)

def _slip_bps(closes, i, win=20, base_bps=None):
    """自适应滑点：近 win 根收益波动越大，滑点越高（bps/单边）。

    base_bps：该周期的**滑点下限**（config.SLIPPAGE_BPS_BY_TF）。
    此前下限硬绑 SLIPPAGE_BPS=0，使"零滑点假设"实际隐含为 0.25*sd（≈2.5bps）；
    现由调用方按 tf 显式传入，下限变成可见、可校验的配置值。
    """
    lo = max(1, i - win)
    rets = [closes[j] / closes[j - 1] - 1.0 for j in range(lo, i + 1)] if i > lo else [0.0]
    sd = math.sqrt(sum(r * r for r in rets) / max(len(rets), 1))
    floor = SLIPPAGE_BPS if base_bps is None else float(base_bps)
    return min(50.0, max(floor, 0.25 * sd * 1e4))


class TradeList(list):
    """10-元组交易记录列表，附加 trades_detail 属性以实现向后兼容与富元数据导出。"""
    def __init__(self, iterable=(), trades_detail=None):
        super().__init__(iterable)
        self.trades_detail = list(trades_detail) if trades_detail is not None else []


class SimulationResult(tuple):
    """_simulate 的 4-元组返回结果容器，支持解包 (eq, rets, trades, bh_rets) 及 .trades_detail 属性访问。

    v5.0 §2.1.2：新增 `.pos_trace`（逐 bar **实际持仓**轨迹，与 rets 等长对齐），
    供 run_backtest 计算真实 gross/net_exposure（陷阱 7：脉冲化后 sig 占比 ≠ 敞口）。
    元组本体仍是 4 元，历史解包 100% 向后兼容。
    """
    def __new__(cls, eq, rets, trades, bh_rets, trades_detail=None, pos_trace=None,
                active_bars=0, net_bars=0):
        inst = super().__new__(cls, (eq, rets, trades, bh_rets))
        inst._trades_detail = list(trades_detail) if trades_detail is not None else []
        inst._pos_trace = tuple(pos_trace) if pos_trace is not None else ()
        inst._active_bars = int(active_bars)
        inst._net_bars = int(net_bars)
        return inst

    @property
    def trades_detail(self):
        return self._trades_detail

    @property
    def pos_trace(self):
        return self._pos_trace

    @property
    def active_bars(self):
        """Σ|pos|：持仓 bar 数（O(1) 敞口分子，免遍历 pos_trace）。"""
        return self._active_bars

    @property
    def net_bars(self):
        """Σpos：净方向 bar 数。"""
        return self._net_bars


# ---------- 模拟（open-to-open 执行，支持多空双向与翻转换手计费） ----------

def _simulate(
    rows,
    sig,
    sl_pct=None,
    tp_pct=None,
    trail_pct=None,
    trail_act=None,
    fee_bps=FEE_BPS,
    slippage_bps=0.0,
    adaptive_slippage=False,
    target_risk_pct=0.025,
    max_leverage=100.0,
    min_leverage=0.10,
    mmr=0.005,
    funding_rate_8h=0.0,
    return_detail=False,
    hold_mode=False,
    atr_arr=None,
    sl_atr=None,
    tp_atr=None,
    trail_atr=None,
    dataset_ctx=None,
    breakeven_r=0.0,
    ignore_signal_exit=0,
    max_hold_bars=0,
    **kwargs,
):
    """sig[i] 基于 close_i；仓位作用于 open_{i+1}→open_{i+2}（次开盘成交）。

    支持离散三态空间 {-1, 0, +1}、1-100x 动态杠杆 (止损与净值目标风险解耦)、名义头寸换手摩擦与 MMR 维持保证金率强平。
    两阶段悲观撮合顺序 (Phase A 既有止损/强平优先，Phase B 止盈与单调移动止损刷新)。
    返回 (eq, rets, trades, bh_rets) 4-元组，具备 .trades_detail 属性且向后兼容 10-元组 trades。

    v5.0 新增（§2.1.2 / §2.2.1）：
    - `hold_mode`：持仓由**本撮合层的状态机**维持（信号层此时必须下发纯净脉冲）。
      False = 历史逐 bar 脉冲口径，行为逐位不变。
    - `atr_arr` / `sl_atr` / `tp_atr` / `trail_atr`：建仓时刻按 `atr_arr[i-1]` 锁定
      **单笔**有效出场距离与杠杆（恒定风险 R 单元）。只读已收盘的 i-1，零前视（陷阱 8）。
    - `dataset_ctx`：Tier-1 DatasetCtx，复用已冻结的 opens/highs/lows/closes 与 cvd 向量。
    - `.pos_trace`：逐 bar 实际持仓轨迹（与 rets 对齐），供真实敞口统计（陷阱 7）。
    """
    if dataset_ctx is not None and len(dataset_ctx["closes"]) == len(rows):
        opens = dataset_ctx["opens"]
        highs = dataset_ctx["highs"]
        lows = dataset_ctx["lows"]
        closes = dataset_ctx["closes"]
    else:
        opens = [float(r["open"]) for r in rows]
        highs = [float(r["high"]) for r in rows]
        lows = [float(r["low"]) for r in rows]
        closes = [float(r["close"]) for r in rows]
    n = len(rows)
    # 2026-09-14 修复（死诊断缺陷，D-046 授权）：entry_cvd 此前读 rows[eb]["cvd_norm"]
    # 等三个键，而**这三个键从未被写入任何 row**（cvd_features() 返回元组，从不落 rows），
    # 故实测 3394/3394 笔恒为 0.0 —— 消费者（analyze 的 ΔCVD、因子归因）拿到的永远是 0。
    # 正确处理是**把算好的向量串进来**（而非改键名）：此处按需派生一次并按下标取值。
    # 数据缺 taker_buy 列时 cvd_features 返回 (None, None)，保持 0.0 缺省，绝不伪造（D-015）。
    _cvd_vec = (ctx_cvd(dataset_ctx, rows)[1] if dataset_ctx is not None
                else cvd_features_cached(rows)[1])
    if n < 3:
        empty_trades = TradeList([], trades_detail=[])
        if return_detail:
            return [1.0], [], empty_trades, [], []
        return SimulationResult([1.0], [], empty_trades, [], trades_detail=[], pos_trace=[])

    equity = 1.0
    eq = [1.0]
    rets = []
    trades = []
    trades_detail = []
    curr_pos = 0
    curr_leverage = 1.0
    entry_bar = None
    entry_price = None
    extreme_price = None
    trail_px = None
    trade_high_extreme = None
    trade_low_extreme = None
    trade_entry_fee = 0.0
    trade_entry_slip = 0.0
    trade_cum_funding = 0.0

    # ── v5.0 §2.1.2：有状态持仓状态机 ──────────────────────────────────────────
    locked_dir = 0      # 同向重入锁：退出后锁住刚退出的方向，直到原始脉冲先归零/反向才解锁
    pos_trace = []      # 逐 bar 实际持仓（与 rets 对齐）——真实敞口的唯一合法来源（陷阱 7）
    active_bars = 0     # 持仓 bar 计数（Σ|pos|）
    net_bars = 0        # 净方向 bar 计数（Σpos）
    # ── v5.0 §2.2.1：单笔锁定的出场几何（建仓时刻按 atr_arr[i-1] 重算，持仓期间恒定）──
    active_sl_pct = sl_pct
    active_tp_pct = tp_pct
    active_trail_pct = trail_pct
    active_trail_act = trail_act
    breakeven_r = float(breakeven_r or 0.0)
    ignore_signal_exit = int(ignore_signal_exit or 0)
    max_hold_bars = int(max_hold_bars or 0)
    be_armed = False
    peak_fav_dist = 0.0
    active_risk_dist = 0.0

    f_fee = float(fee_bps) * 1e-4
    f_slip_base = float(slippage_bps) * 1e-4

    # 动态杠杆计算：标的价格止损 sl_pct 与账户净值目标风险预算 target_risk_pct 解耦
    if sl_pct is not None and sl_pct > 0:
        delta_stop = max(float(sl_pct), 1e-6)
        base_leverage = target_risk_pct / delta_stop
        active_leverage = min(float(max_leverage), max(float(min_leverage), base_leverage))
    else:
        active_leverage = 1.0

    eff_funding_rate_8h = float(
        kwargs.get("funding_fee_rate", kwargs.get("funding_rate_8h", funding_rate_8h)) or 0.0
    )

    for i in range(1, n - 1):          # 持有期 open_i → open_{i+1}，由 sig[i-1] 决定
        target_sig = sig[i - 1]
        exec_open = opens[i]
        next_open = opens[i + 1]

        # 8h 资金费率结算检测：物理 UTC 00:00, 08:00, 16:00 边界跨越
        funding_fee_rate = 0.0
        if curr_pos != 0 and eff_funding_rate_8h != 0.0:
            ts_curr = rows[i].get("ts")
            ts_prev = rows[i - 1].get("ts") if i > 0 else None
            if ts_curr is not None and ts_prev is not None:
                try:
                    ep_curr = _epoch(ts_curr)
                    ep_prev = _epoch(ts_prev)
                    n_cross = int(ep_curr // 28800) - int(ep_prev // 28800)
                    if n_cross > 0:
                        funding_fee_rate = float(n_cross) * curr_pos * curr_leverage * eff_funding_rate_8h
                except Exception:
                    funding_fee_rate = 0.0

        if curr_pos != 0:
            trade_cum_funding += funding_fee_rate

        # 1. 柱内两阶段悲观撮合判定 (两阶段无前视匹配)
        exit_triggered = False
        exit_kind = None
        exit_price = None

        if curr_pos != 0 and entry_price is not None:
            if max_hold_bars > 0 and entry_bar is not None and (i - entry_bar) >= max_hold_bars:
                exit_triggered = True
                exit_kind = "time_stop"
                exit_price = exec_open
            else:
                lev = curr_leverage
                # 维持保证金率 (MMR) 强平逆向距离: (1/lev - mmr)
                liq_dist = max(0.0001, (1.0 / lev) - mmr)

                if curr_pos == 1:
                    liq_px = entry_price * (1.0 - liq_dist)
                    sl_px = entry_price * (1.0 - active_sl_pct) if (active_sl_pct and active_sl_pct > 0) else None
                    tp_px = entry_price * (1.0 + active_tp_pct) if (active_tp_pct and active_tp_pct > 0) else None
                    eff_sl_px = sl_px
                    eff_sl_kind = "sl"
                    if be_armed and breakeven_r > 0:
                        be_px = entry_price * (1.0 + 0.0005)
                        if eff_sl_px is None or be_px > eff_sl_px:
                            eff_sl_px = be_px
                            eff_sl_kind = "breakeven"

                    # 阶段 A (Phase A): 基于上一柱就位的止损线/保本线/移动止损线优先判定 (严禁前视刷新 HWM / be_armed)
                    if lows[i] <= liq_px:
                        exit_triggered = True
                        exit_kind = "liquidation"
                        exit_price = min(exec_open, liq_px)
                    elif eff_sl_px is not None and lows[i] <= eff_sl_px:
                        exit_triggered = True
                        exit_kind = eff_sl_kind
                        exit_price = min(exec_open, eff_sl_px)
                    elif trail_px is not None and lows[i] <= trail_px:
                        exit_triggered = True
                        exit_kind = "trail"
                        exit_price = min(exec_open, trail_px)

                    # 阶段 B (Phase B): 仅在阶段 A 未触发时判定止盈与刷新极值 HWM / 单调移动止损 / be_armed
                    if not exit_triggered:
                        if tp_px is not None and highs[i] >= tp_px:
                            exit_triggered = True
                            exit_kind = "tp"
                            exit_price = max(exec_open, tp_px)
                        else:
                            extreme_price = max(extreme_price or exec_open, highs[i])
                            trail_active = (extreme_price >= entry_price * (1.0 + (active_trail_act or 0.0))) if (active_trail_pct and active_trail_pct > 0) else False
                            if trail_active:
                                new_trail_px = extreme_price * (1.0 - active_trail_pct)
                                trail_px = max(trail_px, new_trail_px) if trail_px is not None else new_trail_px
                            if breakeven_r > 0 and active_risk_dist > 0:
                                peak_fav_dist = max(peak_fav_dist, highs[i] - entry_price)
                                if peak_fav_dist >= breakeven_r * active_risk_dist:
                                    be_armed = True

                elif curr_pos == -1:
                    liq_px = entry_price * (1.0 + liq_dist)
                    sl_px = entry_price * (1.0 + active_sl_pct) if (active_sl_pct and active_sl_pct > 0) else None
                    tp_px = entry_price * (1.0 - active_tp_pct) if (active_tp_pct and active_tp_pct > 0) else None
                    eff_sl_px = sl_px
                    eff_sl_kind = "sl"
                    if be_armed and breakeven_r > 0:
                        be_px = entry_price * (1.0 - 0.0005)
                        if eff_sl_px is None or be_px < eff_sl_px:
                            eff_sl_px = be_px
                            eff_sl_kind = "breakeven"

                    # 阶段 A (Phase A): 基于上一柱就位的止损线/保本线/移动止损线优先判定 (严禁前视刷新 LWM / be_armed)
                    if highs[i] >= liq_px:
                        exit_triggered = True
                        exit_kind = "liquidation"
                        exit_price = max(exec_open, liq_px)
                    elif eff_sl_px is not None and highs[i] >= eff_sl_px:
                        exit_triggered = True
                        exit_kind = eff_sl_kind
                        exit_price = max(exec_open, eff_sl_px)
                    elif trail_px is not None and highs[i] >= trail_px:
                        exit_triggered = True
                        exit_kind = "trail"
                        exit_price = max(exec_open, trail_px)

                    # 阶段 B (Phase B): 仅在阶段 A 未触发时判定止盈与刷新极值 LWM / 单调移动止损 / be_armed
                    if not exit_triggered:
                        if tp_px is not None and lows[i] <= tp_px:
                            exit_triggered = True
                            exit_kind = "tp"
                            exit_price = min(exec_open, tp_px)
                        else:
                            extreme_price = min(extreme_price or exec_open, lows[i])
                            trail_active = (extreme_price <= entry_price * (1.0 - (active_trail_act or 0.0))) if (active_trail_pct and active_trail_pct > 0) else False
                            if trail_active:
                                new_trail_px = extreme_price * (1.0 + active_trail_pct)
                                trail_px = min(trail_px, new_trail_px) if trail_px is not None else new_trail_px
                            if breakeven_r > 0 and active_risk_dist > 0:
                                peak_fav_dist = max(peak_fav_dist, entry_price - lows[i])
                                if peak_fav_dist >= breakeven_r * active_risk_dist:
                                    be_armed = True

                trade_high_extreme = max(trade_high_extreme if trade_high_extreme is not None else exec_open, highs[i])
                trade_low_extreme = min(trade_low_extreme if trade_low_extreme is not None else exec_open, lows[i])

        # 2. 确定目标持仓与名义杠杆（v5.0 §2.1.2：有状态状态机 + 同向重入锁）
        # 原始脉冲归零或反向 ⇒ 解除同向重入锁。陷阱 6：止损后因子条件（如 rsi<30）
        # 往往连续多根仍满足，若不锁方向，次根就会盲目重入 ⇒ 隐性抽水机。
        if target_sig != locked_dir:
            locked_dir = 0

        if exit_triggered:
            # 本 bar 盘中触发 TP/SL/Trail/BE/TimeStop/强平：已平仓归零，锁定刚退出的方向
            locked_dir = curr_pos
            next_pos = 0
        elif curr_pos != 0:
            if ignore_signal_exit:
                next_pos = curr_pos          # 屏蔽反向/归零脉冲出场，只由 SL/BE/Trail/TP/时间止损控制
            elif target_sig == -curr_pos:
                next_pos = target_sig        # 明确反向脉冲 ⇒ 下一根开盘反手
            elif hold_mode:
                next_pos = curr_pos          # 持仓由撮合层维持，出场只由出场几何决定（D-026）
            else:
                next_pos = target_sig        # 显式单根脉冲模式（signal_mode == "pulse"）
        else:
            # 空仓：只有出现非零脉冲且该方向未被重入锁锁定，才允许下一根开盘建仓
            if target_sig != 0 and target_sig != locked_dir:
                next_pos = target_sig
            else:
                next_pos = 0

        # 2b. 建仓时刻锁定**单笔**出场几何与杠杆（v5.0 §2.2.1）。
        # 位置必须在 next_pos 判定之后、next_leverage 之前：本 bar 的出场阶段仍用上一笔
        # 锁定的几何（严禁盘中浮动重算自掐仓位），新几何只对下一笔生效。
        if next_pos != 0 and curr_pos != next_pos:
            # 陷阱 8：建仓在 opens[i]，只准读**已收盘**的 atr_arr[i-1]，绝不偷看当根 High/Low
            atr_val = float(atr_arr[i - 1]) if (atr_arr is not None and 0 < i <= len(atr_arr)) else 0.0
            rel_atr = min(max(atr_val / exec_open, 0.002), 0.15) if (exec_open > 0 and atr_val > 0) else 0.0
            active_sl_pct = (sl_atr * rel_atr) if (sl_atr and sl_atr > 0 and rel_atr > 0) else sl_pct
            active_tp_pct = (tp_atr * rel_atr) if (tp_atr and tp_atr > 0 and rel_atr > 0) else tp_pct
            active_trail_pct = (trail_atr * rel_atr) if (trail_atr and trail_atr > 0 and rel_atr > 0) else trail_pct
            active_risk_dist = (float(active_sl_pct) * exec_open) if (active_sl_pct and active_sl_pct > 0 and exec_open > 0) else 0.0
            # 陷阱 4：trail < sl 且 trail_act 缺省 0.0 时，建仓首根浮盈 0 就激活追踪，
            # 把初始止损架空成高频假止损 ⇒ 强制 +1R（或 0.8%）浮盈缓冲后才启动移动止损。
            if active_trail_pct and active_trail_pct > 0 and not (trail_act and trail_act > 0):
                active_trail_act = max(active_sl_pct or 0.0, 0.008)
            else:
                active_trail_act = trail_act
            # 恒定风险 R 单元：仓位随 ATR 反比缩放（高波自动降杠杆、低波自动提杠杆）
            if active_sl_pct is not None and active_sl_pct > 0:
                active_leverage = min(float(max_leverage),
                                      max(float(min_leverage),
                                          target_risk_pct / max(float(active_sl_pct), 1e-6)))
            else:
                active_leverage = 1.0

        next_leverage = active_leverage if next_pos != 0 else 0.0

        # 3. 广义名义头寸换手率与交易摩擦成本精算 (|N_t - N_{t-1}|)
        curr_notional = curr_pos * curr_leverage
        next_notional = next_pos * next_leverage
        turnover = abs(next_notional - curr_notional)

        eff_slip = f_slip_base
        if adaptive_slippage and turnover > 0 and i >= 20:
            sd = math.sqrt(sum((closes[j] / closes[j - 1] - 1.0) ** 2 for j in range(i - 20, i)) / 20.0)
            # V-D-04a（Worker D 红军发现）：50bps 是自适应模型（0.25·sd 线性化）的外推边界
            # （:617 方案①），只准封顶模型自估分量，不得钳制审计显式压力参数。
            # base ≤ 50bps 时与旧式 min(50e-4, max(base, 0.25sd)) 逐位等价；base > 50bps
            # （显式压力输入）原样生效——静默下调审计参数违反 D-015 诚实纪律。
            eff_slip = max(f_slip_base, min(50e-4, 0.25 * sd))
        cost_rate = turnover * (f_fee + eff_slip)

        # 4. 交易生命周期记录 (权益口径收益率写入 trades 10-元组与 trades_detail 字典)
        if curr_pos != 0 and (next_pos == 0 or (next_pos != curr_pos and next_pos != 0)):
            close_px = exit_price if exit_triggered else exec_open

            # 出场摩擦精算 (按当前平仓名义头寸扣除手续费与滑点)
            exit_fee = curr_leverage * f_fee
            exit_slip = curr_leverage * eff_slip
            total_trade_fee = trade_entry_fee + exit_fee
            total_trade_slip = trade_entry_slip + exit_slip
            total_trade_friction = total_trade_fee + total_trade_slip

            if entry_price and entry_price > 0:
                raw_asset_ret = (close_px / entry_price - 1.0) if curr_pos == 1 else (1.0 - close_px / entry_price)
                gross_trade_ret = curr_leverage * raw_asset_ret
                trade_equity_ret = gross_trade_ret - total_trade_friction - trade_cum_funding
            else:
                raw_asset_ret = 0.0
                gross_trade_ret = 0.0
                trade_equity_ret = 0.0

            h_ext = trade_high_extreme if trade_high_extreme is not None else max(exec_open, close_px)
            l_ext = trade_low_extreme if trade_low_extreme is not None else min(exec_open, close_px)

            if entry_price and entry_price > 0:
                if curr_pos == 1:
                    mfe = (h_ext - entry_price) / entry_price
                    mae = (entry_price - l_ext) / entry_price
                else:
                    mfe = (entry_price - l_ext) / entry_price
                    mae = (h_ext - entry_price) / entry_price
            else:
                mfe, mae = 0.0, 0.0

            eb = entry_bar if entry_bar is not None else (i - 1)
            entry_cvd = 0.0
            if _cvd_vec is not None and 0 <= eb < len(_cvd_vec):
                entry_cvd = float(_cvd_vec[eb] or 0.0)

            trades.append((
                eb,
                i,
                trade_equity_ret,
                exit_kind or "signal",
                curr_pos,
                round(entry_price, 6) if entry_price else None,
                round(close_px, 6),
                round(h_ext, 6) if h_ext is not None else None,
                round(l_ext, 6) if l_ext is not None else None,
                round(curr_leverage, 2),
            ))

            trades_detail.append({
                "entry_bar": eb,
                "exit_bar": i,
                "direction": curr_pos,
                "entry_price": round(entry_price, 6) if entry_price else 0.0,
                "exit_price": round(close_px, 6),
                "exit_kind": exit_kind or "signal",
                "pnl": round(trade_equity_ret, 6),
                "net_pnl": round(trade_equity_ret, 6),
                "gross_pnl": round(gross_trade_ret, 6),
                "fee": round(total_trade_fee, 6),
                "slippage": round(total_trade_slip, 6),
                "funding_fee": round(trade_cum_funding, 6),
                "leverage": round(curr_leverage, 2),
                "hold_bars": max(0, i - eb),
                "mfe": round(mfe, 6),
                "mae": round(mae, 6),
                "entry_cvd": round(entry_cvd, 4),
            })

            entry_bar, entry_price, extreme_price = None, None, None
            trail_px = None
            be_armed = False
            peak_fav_dist = 0.0
            if next_pos == 0:
                active_risk_dist = 0.0
            trade_high_extreme, trade_low_extreme = None, None
            trade_entry_fee = 0.0
            trade_entry_slip = 0.0
            trade_cum_funding = 0.0

        if next_pos != 0 and curr_pos != next_pos:
            entry_bar = i
            entry_price = exec_open
            extreme_price = exec_open
            curr_leverage = active_leverage
            trail_px = None
            be_armed = False
            peak_fav_dist = 0.0
            trade_high_extreme = highs[i]
            trade_low_extreme = lows[i]
            trade_entry_fee = next_leverage * f_fee
            trade_entry_slip = next_leverage * eff_slip
            trade_cum_funding = 0.0

        # 5. 单步净值演化 (带穿仓清零防爆保护与柱内平仓资产收益吸收)
        if exit_triggered and exit_price is not None:
            intra_raw_r = (exit_price / exec_open - 1.0) if curr_pos == 1 else (1.0 - exit_price / exec_open)
            step_r = curr_leverage * intra_raw_r - cost_rate - funding_fee_rate
        elif next_pos != 0:
            raw_r = (next_open / exec_open - 1.0) if next_pos == 1 else (1.0 - next_open / exec_open)
            step_r = next_leverage * raw_r - cost_rate - funding_fee_rate
        else:
            step_r = 0.0 - cost_rate - funding_fee_rate

        equity = max(0.0, equity * (1.0 + step_r))
        eq.append(equity)
        rets.append(step_r)
        pos_trace.append(next_pos)
        active_bars += abs(next_pos)
        net_bars += next_pos
        curr_pos = next_pos
        if next_pos == 0:
            curr_leverage = 1.0

    trade_list = TradeList(trades, trades_detail=trades_detail)
    bh_rets = (list(dataset_ctx["bh_rets"])
               if dataset_ctx is not None and len(dataset_ctx["bh_rets"]) == max(n - 2, 0)
               else [opens[i + 1] / opens[i] - 1.0 for i in range(1, n - 1)])
    if return_detail:
        return eq, rets, trade_list, bh_rets, trades_detail
    return SimulationResult(eq, rets, trade_list, bh_rets, trades_detail=trades_detail,
                            pos_trace=pos_trace, active_bars=active_bars, net_bars=net_bars)

# ==============================================================================
# 5. 交易统计与指标计算 (_trade_stats, _equity_curve_health, _win_metrics)
# ==============================================================================

def _trade_stats(tw):
    """交易品质指标：多空胜率解耦、严格获利因子(无人工50.0截断)、非对称赔率与期望收益率。

    tw 元素格式: (entry_bar, exit_bar, pnl, exit_kind, direction) 或 (entry_bar, exit_bar, pnl)
    """
    if not tw:
        return {
            "win_rate": 0.0,
            "win_rate_long": 0.0,
            "win_rate_short": 0.0,
            "long_win_rate": 0.0,
            "short_win_rate": 0.0,
            "trades_long": 0,
            "trades_short": 0,
            "long_trades": 0,
            "short_trades": 0,
            "profit_factor": 0.0,
            "long_profit_factor": 0.0,
            "short_profit_factor": 0.0,
            "payoff_ratio": 0.0,
            "expected_payoff_r": 0.0,
            "net_expected_payoff": 0.0,
            "avg_win": 0.0,
            "avg_loss": 0.0,
            "trades": 0,
        }

    wins = [tr[2] for tr in tw if tr[2] > 0]
    losses = [abs(tr[2]) for tr in tw if tr[2] < 0]
    gp = sum(wins)
    gl = sum(losses)
    n_trades = len(tw)

    avg_win = (gp / len(wins)) if wins else 0.0
    avg_loss = (gl / len(losses)) if losses else 0.0
    # 零亏损 → payoff 0.0（防作弊：无亏损样本=下行风险未被市场证伪，禁止 avg_win*100.0 人造后门刷期望值）
    payoff = round(avg_win / max(avg_loss, 1e-6), 2) if avg_loss > 0 else 0.0

    # 获利因子 (严格 GP / GL 真实精算，彻底移除 50.0 假象截断与零亏损刷分漏洞)
    if gl > 0:
        pf = round(gp / gl, 2)
    else:
        # 当全无亏损时：若无盈利则为 0.0；若有盈利则因未被市场证伪、样本不足，设为 0.0 防作弊
        pf = 0.0

    def _dir(t):
        if len(t) >= 5:
            return t[4]
        if len(t) >= 4 and isinstance(t[3], int):
            return t[3]
        return 1

    long_trades = [t for t in tw if _dir(t) == 1]
    short_trades = [t for t in tw if _dir(t) == -1]

    l_wins = [t[2] for t in long_trades if t[2] > 0]
    l_losses = [abs(t[2]) for t in long_trades if t[2] < 0]
    l_gp = sum(l_wins)
    l_gl = sum(l_losses)
    l_pf = round(l_gp / l_gl, 2) if l_gl > 0 else 0.0

    s_wins = [t[2] for t in short_trades if t[2] > 0]
    s_losses = [abs(t[2]) for t in short_trades if t[2] < 0]
    s_gp = sum(s_wins)
    s_gl = sum(s_losses)
    s_pf = round(s_gp / s_gl, 2) if s_gl > 0 else 0.0

    wr = round(len(wins) / n_trades, 3)
    wr_l = round(len(l_wins) / len(long_trades), 3) if long_trades else 0.0
    wr_s = round(len(s_wins) / len(short_trades), 3) if short_trades else 0.0
    exp_payoff_r = round(wr * payoff - (1.0 - wr), 3) if n_trades > 0 else 0.0
    net_exp_payoff = round(wr * payoff - (1.0 - wr), 4) if n_trades > 0 else 0.0

    return {
        "win_rate": wr,
        "win_rate_long": wr_l,
        "win_rate_short": wr_s,
        "long_win_rate": wr_l,
        "short_win_rate": wr_s,
        "trades_long": len(long_trades),
        "trades_short": len(short_trades),
        "long_trades": len(long_trades),
        "short_trades": len(short_trades),
        "profit_factor": pf,
        "long_profit_factor": l_pf,
        "short_profit_factor": s_pf,
        "payoff_ratio": payoff,
        "expected_payoff_r": exp_payoff_r,
        "net_expected_payoff": net_exp_payoff,
        "avg_win": round(avg_win, 4),
        "avg_loss": round(avg_loss, 4),
        "trades": n_trades,
    }


def check_net_pnl_conservation(eq, trades, non_trade_funding=0.0, tol=1e-4):
    """检验净值守恒不变量（双口径 + 台账表征误差补偿，V-D-03 修复）。

    口径 1（几何乘积）: prod(1+R_k) - 1 ≈ eq[-1]/eq[0] - 1 - non_trade_funding
    口径 2（对数和）  : sum(log1p(R_k)) ≈ log1p(eq[-1]/eq[0] - 1 - non_trade_funding)

    V-D-03（Worker D 红军发现；主控授权处置=方案②增强：成分精确补偿，非放水）：
    加法台账（R_k = lev·m − C − F，由成交价精算，:873-875）与逐柱乘法净值路径
    （:951-961）之间存在可证明的二阶表征误差，主项 = |move|×成本：
        A_k = (1 + lev·m)(1 − C − F) − 1 − R_k
    正常行情 |A| ~ 1e-5（R1.1 的 ≤0.01% 硬要求按构造不受影响）；穿仓级跳空
    （如 -30% 持仓跨越，lev 1.0/1.25 实测 delta 2.2e-4/3.9e-4）属台账表征极限，
    非做账泄漏。处置：用台账自身成分（leverage/entry/exit/fee/slippage/
    funding_fee/hold_bars）重构乘法等价序列 R̃_k = R_k + A_hat_k，对 R̃ 做双口径
    校验得补偿后异常度 delta_comp；并设歧义余量（逐柱路径信息台账不可得，取保守界）：
        amb = Σ_k [ C·lev·|m|（冲击与摩擦腿同柱歧义） + (lev·m)²(1−1/hold)/2（多柱阴跌路径依赖界） ]
    判定为双门（缺一不可，杜绝以补偿放水）：
        补偿门  delta_comp ≤ tol + amb          （真异常仍在 1e-4 量级被识别）
        原始门  delta_raw ≤ tol + Σ|A_hat| + amb （原始超额必须被表征误差完全解释）
    破产地板保护：min(eq) ≤ 0 或存在 R_k ≤ −1（债务/截断域，乘法表征数学上断裂）
    时补偿机制整体停用，维持原始判定——破产边界诚实 False（Suite 6 锁死）。
    裸元组 trades（无 trades_detail）自动退化为原始双口径（向后兼容）。

    返回 (is_conserved: bool, delta: float, sum_trade_pnl: float, net_equity_return: float)
    其中 delta = 补偿后双口径异常度 max(几何, 对数)；sum_trade_pnl 保留算术和仅供诊断。
    """
    if not eq or len(eq) < 1:
        return True, 0.0, 0.0, 0.0
    total_eq_return = (eq[-1] / eq[0] - 1.0) if eq[0] > 0 else 0.0
    target_return = total_eq_return - non_trade_funding
    sum_trade_pnl = sum(t[2] for t in trades)

    def _dual_delta(seq):
        """对收益率序列做双口径误差（几何 + 对数，债务域安全退化）。"""
        compounded = math.prod(1.0 + r for r in seq) - 1.0
        d_geo = abs(compounded - target_return)
        d_log = 0.0
        if seq and target_return > -1.0:
            log_sum = 0.0
            log_valid = True
            for r in seq:
                if r <= -1.0:
                    log_valid = False
                    break
                log_sum += math.log1p(r)
            if log_valid:
                d_log = abs(log_sum - math.log1p(target_return))
        return max(d_geo, d_log)

    raw_seq = [float(t[2]) for t in trades]
    delta_raw = _dual_delta(raw_seq)

    # ---- V-D-03 表征误差补偿（破产/债务域停用；无 detail 退化原始口径）----
    details = getattr(trades, "trades_detail", None)
    representable = (min(eq) > 0.0) and all(r > -1.0 for r in raw_seq)
    details = details if (details and len(details) == len(trades)) else None
    delta_comp = delta_raw
    amb = 0.0
    a_hat_abs_total = 0.0
    if representable and details and trades:
        comp_seq = []
        for t, d in zip(trades, details):
            r = float(t[2])
            try:
                lev = float(d.get("leverage") or 1.0)
                ep = float(d.get("entry_price") or 0.0)
                xp = float(d.get("exit_price") or 0.0)
                c = float(d.get("fee") or 0.0) + float(d.get("slippage") or 0.0)
                f = float(d.get("funding_fee") or 0.0)
                hold = max(int(d.get("hold_bars") or 1), 1)
            except (TypeError, ValueError):
                comp_seq.append(r)
                continue
            if ep > 0.0 and xp > 0.0:
                m_raw = xp / ep - 1.0
                m = m_raw if int(d.get("direction") or 1) == 1 else -m_raw
                # 台账自洽反解精确杠杆：R = lev·m − C − F ⇒ lev = (R+C+F)/m。
                # 禁用 detail 的 leverage 字段（round(...,2) 舍入会在 1+lev·m 项引入
                # 最高 0.005·|m| ~ 1e-4 级补偿误差——V-D-03 实测教训）。
                if abs(m) > 1e-12:
                    lev = (r + c + f) / m
                else:
                    lev = float(d.get("leverage") or 1.0)  # m=0 ⇒ a_hat=−C−F−R=0，lev 不参与
                a_hat = (1.0 + lev * m) * (1.0 - c - f) - 1.0 - r
                lm = lev * m
                amb += c * lev * abs(m) + 0.5 * lm * lm * (1.0 - 1.0 / hold)
            else:
                a_hat = 0.0
            a_hat_abs_total += abs(a_hat)
            comp_seq.append(r + a_hat)
        if all(r > -1.0 for r in comp_seq):
            delta_comp = _dual_delta(comp_seq)

    is_conserved = (delta_comp <= tol + amb) and (delta_raw <= tol + a_hat_abs_total + amb)
    delta = delta_comp
    return is_conserved, delta, sum_trade_pnl, target_return


def _equity_curve_health(eq, ppy=8766.0, trades=None):
    """计算净值曲线的对数拟合 R^2、区间斜率一致性、平滑度指数、稳健恢复因子与左尾惩罚 (O-009 / BD-026)。"""
    n = len(eq)
    if n < 2:
        return {
            "equity_r2": 0.0,
            "k_ratio": 0.0,
            "pos_slope_ratio": 0.0,
            "k_smooth": 1.0,
            "recovery_factor": 0.0,
            "m_tail": 1.0,
        }

    # 1. 对数拟合 R^2 (Log-Linear R^2)
    # y_i = ln(max(eq_i, 1e-6))
    y = [math.log(max(float(v), 1e-6)) for v in eq]
    sum_y = sum(y)
    mean_y = sum_y / n
    sum_x = n * (n - 1) / 2.0
    s_xx = n * (n * n - 1.0) / 12.0
    sum_xy = sum(i * y_val for i, y_val in enumerate(y))
    s_xy = sum_xy - sum_x * mean_y
    beta = s_xy / s_xx if s_xx > 0 else 0.0
    ss_tot = sum((y_val - mean_y) ** 2 for y_val in y)

    if ss_tot > 1e-12 and beta > 0 and s_xx > 0:
        r2 = max(0.0, min(1.0, (beta * s_xy) / ss_tot))
    else:
        r2 = 0.0

    ss_res = max(0.0, ss_tot - beta * s_xy)
    if n > 2 and s_xx > 0 and ss_res > 0:
        se_beta = math.sqrt((ss_res / (n - 2)) / s_xx)
        k_ratio = round(beta / (se_beta * math.sqrt(n)) * 1000.0, 3) if se_beta > 0 else 0.0
    else:
        k_ratio = 0.0

    # 2. 稳健恢复因子 (Recovery Factor with strict sign isolation)
    if eq[0] > 0:
        total_return = eq[-1] / eq[0] - 1.0
    else:
        total_return = 0.0

    peak = eq[0]
    mdd = 0.0
    for v in eq:
        if v > peak:
            peak = v
        if peak > 0:
            dd = v / peak - 1.0
            if dd < mdd:
                mdd = dd

    if total_return <= 0.0:
        recovery_factor = 0.0
    else:
        # 真实精算无截断：分母 1e-9 仅作零回撤数值地板（防除零），严禁任何人造 50.0 上限
        recovery_factor = total_return / max(abs(mdd), 1e-9)

    # 3. 区间斜率一致性 (季度区间 pos_slope_ratio)
    span = max(30, int(ppy / 4))
    k_segs = max(3, n // span)
    seg_len = max(1, n // k_segs)
    pos_count = 0
    for k in range(k_segs):
        lo = k * seg_len
        hi = (k + 1) * seg_len if k < k_segs - 1 else n
        if hi > lo and eq[hi - 1] > eq[lo]:
            pos_count += 1
    pos_slope_ratio = round(pos_count / k_segs, 3)

    # 4. 凸性左尾惩罚 (Convex Left-Tail Penalty M_tail)
    d_rets = []
    for j in range(1, n):
        prev = eq[j - 1]
        if prev > 0:
            d_rets.append(eq[j] / prev - 1.0)
        else:
            d_rets.append(0.0)

    num_d = len(d_rets)
    if num_d >= 2:
        mu_d = sum(d_rets) / num_d
        var_d = sum((r - mu_d) ** 2 for r in d_rets) / (num_d - 1)
        sigma_d = math.sqrt(max(0.0, var_d))
        if sigma_d > 1e-9:
            skew = (sum((r - mu_d) ** 3 for r in d_rets) / num_d) / (sigma_d ** 3 + 1e-12)
            if skew >= 0:
                m_tail = 1.0
            else:
                m_tail = max(0.01, math.exp(0.5 * skew))
        else:
            m_tail = 1.0
    else:
        m_tail = 1.0

    # 5. 平滑乘子 k_smooth
    if r2 > 0:
        k_smooth = round(max(0.40, min(1.20, (r2 ** 0.5) * (0.6 + 0.4 * pos_slope_ratio) * m_tail)), 3)
    else:
        k_smooth = 0.40

    return {
        "equity_r2": round(r2, 4),
        "k_ratio": k_ratio,
        "pos_slope_ratio": pos_slope_ratio,
        "k_smooth": k_smooth,
        "recovery_factor": round(recovery_factor, 2),
        "m_tail": round(m_tail, 4),
    }


def _win_metrics(eq, rets, trades, lo, hi, ppy, crypto=True):
    """基于每日收盘资产净值 (Daily NAV) 采样计算国际标准年化夏普与索提诺比率。

    彻底根除 K 线零收益方差稀释 Bug，实现跨时间周期尺度不变性。
    """
    seg_eq = eq[lo:hi]
    if len(seg_eq) < 2:
        return None
    # 权益基座为零/负（全亏爆仓起点或 OOS 切片起点归零）：无法计算收益率，返回 None 由调用方兜底
    if seg_eq[0] <= 0:
        return None
    total = seg_eq[-1] / seg_eq[0] - 1.0

    # 1. 确定年化基准与日度步长
    ann_days = 365.25 if crypto else 252.0
    bars_per_day = max(1, int(round(ppy / ann_days)))

    # 2. 每日收盘净值重采样 (Daily NAV Resampling)
    d_nav = [seg_eq[0]]
    for k in range(1, len(seg_eq)):
        if k % bars_per_day == 0:
            d_nav.append(seg_eq[k])
    if (len(seg_eq) - 1) % bars_per_day != 0:
        d_nav.append(seg_eq[-1])

    # 日收益：前一日净值为零（爆仓归零后）无法计算收益率，记 0 避免除零
    d_rets = []
    for j in range(1, len(d_nav)):
        prev = d_nav[j - 1]
        if prev <= 0:
            d_rets.append(0.0)
        else:
            d_rets.append(d_nav[j] / prev - 1.0)
    num_days = len(d_rets)

    # 3. 贝塞尔无偏样本方差与日度年化夏普/索提诺
    if num_days >= 2:
        mu = sum(d_rets) / num_days
        sd = math.sqrt(sum((r - mu) ** 2 for r in d_rets) / (num_days - 1))
        sharpe = round(mu / (sd + 1e-12) * math.sqrt(ann_days), 3)

        # 下行半方差与索提诺比率
        downside_sq = sum(min(r, 0.0) ** 2 for r in d_rets)
        downside_sd = math.sqrt(downside_sq / (num_days - 1))
        sortino = round(mu / (downside_sd + 1e-12) * math.sqrt(ann_days), 3)
    else:
        sharpe = 0.0
        sortino = 0.0

    peak, mdd = seg_eq[0], 0.0
    for v in seg_eq:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1.0)

    tw = [tr for tr in trades if lo <= tr[1] < hi]
    stats = _trade_stats(tw)
    health = _equity_curve_health(seg_eq, ppy, trades=tw)
    ret_skew, ret_kurt = calc_skewness_kurtosis(d_rets)

    stats.update({
        "total_return": total,
        "sharpe": sharpe,
        "sortino": sortino,
        "max_drawdown": mdd,
        "trades": len(tw),
        "skewness": round(ret_skew, 4),
        "kurtosis": round(ret_kurt, 4),
        **health,
    })
    return stats


def _bench_stats(strat_r, bh_r):
    """超额/beta/上下捕获率（同窗口同计价）。"""
    n = min(len(strat_r), len(bh_r))
    if n < 30:
        return {}
    s, b = strat_r[-n:], bh_r[-n:]
    ms, mb = sum(s) / n, sum(b) / n
    cov = sum((s[i] - ms) * (b[i] - mb) for i in range(n)) / n
    var = sum((b[i] - mb) ** 2 for i in range(n)) / n or 1e-12
    up_s = [s[i] for i in range(n) if b[i] > 0]
    up_b = [b[i] for i in range(n) if b[i] > 0]
    dn_s = [s[i] for i in range(n) if b[i] < 0]
    dn_b = [b[i] for i in range(n) if b[i] < 0]
    return {
        "beta": round(cov / var, 3),
        "up_capture": round((sum(up_s) / len(up_s)) / (sum(up_b) / len(up_b)), 3)
                      if up_s and up_b and sum(up_b) != 0 else None,
        "down_capture": round((sum(dn_s) / len(dn_s)) / (sum(dn_b) / len(dn_b)), 3)
                        if dn_s and dn_b and sum(dn_b) != 0 else None,
    }


def _tail_stats(rets):
    if not rets:
        return {}
    sr = sorted(rets)
    k = max(1, int(len(sr) * 0.05))
    worst5 = [round(x, 4) for x in sr[:5]]
    return {"cvar5": round(sum(sr[:k]) / k, 4), "worst5_bars": worst5}


def _regime_tags(rows, ppy, closes=None):
    """市场状态标签序列（牛/熊/震荡），一次 O(N) 计算供多个窗口切片复用。

    2026-09-12 窗口归属重构：IS 与 full 两个切片必须同源同式，故把标签计算
    从 _regime_slice_stats 中抽出，避免两窗口各自重算（且防止口径漂移）。
    `closes` 可由 Tier-1 DatasetCtx 预算复用（v5.0 §2.5.1），不传则就地解包。
    """
    w = max(30, int(ppy / 4))
    if closes is None:
        closes = [float(r["close"]) for r in rows]
    tags = []
    for i in range(len(closes)):
        if i >= w:
            prev = closes[i - w]
            tr = (closes[i] / prev - 1.0) if prev else 0.0
            tags.append("bull" if tr > 0.20 else ("bear" if tr < -0.20 else "range"))
        else:
            tags.append(None)
    return tags


def _regime_slice_stats(rows, trades, lo, hi, ppy, tags=None):
    """按市场状态（牛/熊/震荡）切片评估交易品质，输出各状态下的 PF/胜率/交易数及抗震荡乘子 k_regime (D-010 / O-008)。

    窗口语义：统计 [lo, hi) 内平仓的交易。full 调用 (warm, n)，IS 调用 (warm, split)。
    """
    if tags is None:
        tags = _regime_tags(rows, ppy)

    tw = [tr for tr in trades if lo <= tr[1] < hi]
    t_bull = [tr for tr in tw if tr[0] < len(tags) and tags[tr[0]] == "bull"]
    t_bear = [tr for tr in tw if tr[0] < len(tags) and tags[tr[0]] == "bear"]
    t_range = [tr for tr in tw if tr[0] < len(tags) and tags[tr[0]] == "range"]

    st_bull = _trade_stats(t_bull)
    st_bear = _trade_stats(t_bear)
    st_range = _trade_stats(t_range)

    # 震荡市抗磨损指数 k_regime
    range_pf = st_range.get("profit_factor", 0.0)
    range_n = len(t_range)
    if range_n >= 5:
        if range_pf < 1.0:
            k_regime = 1.0 / (1.0 + (1.0 - range_pf) ** 2)
        else:
            k_regime = min(1.20, 1.0 + 0.1 * (range_pf - 1.0))
    else:
        k_regime = 1.0

    from collections import Counter
    _recent_span = max((hi - lo) // 2, 30)
    recent = [t for t in tags[max(hi - _recent_span, 0):hi] if t]

    return {
        "bull_pf": st_bull.get("profit_factor", 0.0),
        "bull_wr": st_bull.get("win_rate", 0.0),
        "bull_trades": len(t_bull),
        "range_pf": range_pf,
        "range_wr": st_range.get("win_rate", 0.0),
        "range_trades": range_n,
        "bear_pf": st_bear.get("profit_factor", 0.0),
        "bear_wr": st_bear.get("win_rate", 0.0),
        "bear_trades": len(t_bear),
        "k_regime": round(k_regime, 3),
        "regime": dict(Counter(recent)),
    }


def state_labels(closes, er_win=48, vol_win=96):
    """市场状态识别器（无前视，只用截至当前 bar 的数据）。

    基于两个可观测特征把行情切成 4 个离散状态（第一性原理：先识别状态，再选打法）：
      - 效率比 ER = |C_t - C_{t-n}| / Σ|ΔC| ：定向运动占路径比例，趋势强度（高=趋势，低=震荡）
      - 波动率分位：近 vol_win 根已实现波动率处于历史分位（高=扩张，低=压缩）
    状态定义：
      - trend_up   : ER 高且方向向上（趋势牛）
      - trend_down : ER 高且方向向下（趋势熊）
      - vol_expand : ER 低且波动率高分位（高波震荡/恐慌插针）
      - vol_squeeze: 波动率低分位（压缩蓄势，突破前夜）
    返回与 closes 等长的状态列表（预热期 None）。
    实现：增量 O(N)（滑动窗口求和，无每 bar 全量重算）。
    """
    n = len(closes)
    out = [None] * n
    if n < max(er_win, vol_win) + 5:
        return out

    # 1. 滑动已实现波动率（增量平方和，O(N)）
    sq_sum = 0.0
    vol_hist = [None] * n
    for i in range(1, n):
        r = closes[i] / closes[i - 1] - 1.0
        sq_sum += r * r
        if i > vol_win:
            r_out = closes[i - vol_win] / closes[i - vol_win - 1] - 1.0
            sq_sum -= r_out * r_out
        if i >= vol_win and i - vol_win >= 7:
            vol_hist[i] = math.sqrt(max(sq_sum, 0.0) / vol_win)

    # 2. 滑动路径和（增量，O(N)），ER = |净变动| / 路径长
    # 波动率分位改用**增量有序缓冲 + bisect**（v5.0 §2.5.1）：原式每 bar `sorted(window)`
    # 是 O(N·W log W)。`bisect_left(buf, vh)` 与原式 `sum(1 for v in past_sorted if v < vh)`
    # 逐位等价（同为"严格小于 vh 的元素个数"），故状态标签逐 bar 不变（regime_eval 有机械锁）。
    path_sum = 0.0
    sorted_buf: List[float] = []
    buf_lo = er_win      # 不变量：本轮开始前 sorted_buf = sort(vol_hist[buf_lo : i-1] 非 None)
    for i in range(1, n):
        path_sum += abs(closes[i] - closes[i - 1])
        if i > er_win:
            path_sum -= abs(closes[i - er_win] - closes[i - er_win - 1])
        # 波动率分位窗口 = vol_hist[max(er_win, i-vol_win) : i]（无前视）：先淘汰左端、再纳入右端
        new_lo = max(er_win, i - vol_win)
        while buf_lo < new_lo:
            v_out = vol_hist[buf_lo]
            if v_out is not None:
                sorted_buf.pop(_bisect.bisect_left(sorted_buf, v_out))
            buf_lo += 1
        if i - 1 >= buf_lo:
            v_in = vol_hist[i - 1]
            if v_in is not None:
                _bisect.insort(sorted_buf, v_in)
        if i < er_win:
            continue
        vh = vol_hist[i]
        if vh is None:
            continue
        if not sorted_buf:
            continue
        q = _bisect.bisect_left(sorted_buf, vh) / len(sorted_buf)
        net = abs(closes[i] - closes[i - er_win])
        er = (net / path_sum) if path_sum > 0 else 0.0
        if er >= 0.35:
            out[i] = "trend_up" if closes[i] >= closes[i - er_win] else "trend_down"
        elif q >= 0.70:
            out[i] = "vol_expand"
        else:
            out[i] = "vol_squeeze"
    return out


def state_edge_table(trades, states, labels=("trend_up", "trend_down", "vol_expand", "vol_squeeze")):
    """分状态期望表：每笔交易按【开仓 bar 时的市场状态】分组，输出各状态下的
    笔数/胜率/平均单笔收益(含成本)/PF。这是'识别状态→选打法'的数据基础，
    纯信息输出，不做任何筛选/门禁。"""
    out = {}
    for lab in labels:
        grp = [t for t in trades if t[0] < len(states) and states[t[0]] == lab]
        if not grp:
            out[lab] = {"trades": 0}
            continue
        wins = [t[2] for t in grp if t[2] > 0]
        losses = [t[2] for t in grp if t[2] < 0]
        wr = len(wins) / len(grp)
        avg_pnl = sum(t[2] for t in grp) / len(grp)
        gl = abs(sum(losses))
        pf = round(sum(wins) / gl, 2) if gl > 0 else 0.0
        out[lab] = {
            "trades": len(grp),
            "win_rate": round(wr, 3),
            "avg_pnl": round(avg_pnl, 6),
            "profit_factor": pf,
            "net_pnl": round(sum(t[2] for t in grp), 6),
        }
    return out


def exit_ledger(rows, trades, lo, hi, mid_band=None, opens=None):
    """出场账本（阶段2数据基础：拿到策略→回测→看每笔怎么出场→优化进出场位置）。

    基于 _simulate 的逐笔记录 (entry_bar, exit_bar, pnl, exit_kind, direction,
    entry_px, exit_px, exit_high, exit_low)，输出：
      - ledger: 每笔交易的入场/出场价、出场类型、持仓时长、盈亏、方向
      - by_kind: 各出场类型(TP/SL/trail/signal)的笔数/胜率/平均盈亏/平均持仓
      - fake_break: 假突破统计（方向性突破后短持仓快速反转出场，如布林突破后跌破中轨）
    mid_band: 可选，按 bar 提供中轨价格的函数（如 bollinger 中轨），用于假突破识别。
    """
    from collections import Counter
    if opens is None:
        opens = [float(r["open"]) for r in rows]
    led = []
    for t in trades:
        eb, xb = t[0], t[1]
        if not (lo <= xb < hi):
            continue
        pnl = t[2] if len(t) > 2 else 0.0
        kind = t[3] if len(t) > 3 else "signal"
        direction = t[4] if len(t) > 4 else 1
        entry_px = t[5] if len(t) > 5 and t[5] else (opens[eb] if eb < len(opens) else None)
        exit_px = t[6] if len(t) > 6 else None
        led.append({
            "entry_bar": eb, "exit_bar": xb, "direction": direction,
            "kind": kind, "pnl": round(pnl, 6),
            "entry_px": entry_px, "exit_px": exit_px,
            "hold_bars": max(0, xb - eb),
            "win": pnl > 0,
        })
    if not led:
        return {"ledger": [], "by_kind": {}, "fake_break": {}}
    by_kind = {}
    for k in ("tp", "sl", "trail", "breakeven", "time_stop", "signal"):
        grp = [x for x in led if x["kind"] == k]
        if not grp:
            continue
        wins = [x["pnl"] for x in grp if x["win"]]
        losses = [x["pnl"] for x in grp if not x["win"]]
        by_kind[k] = {
            "trades": len(grp),
            "win_rate": round(len(wins) / len(grp), 3),
            "avg_pnl": round(sum(x["pnl"] for x in grp) / len(grp), 6),
            "avg_hold_bars": round(sum(x["hold_bars"] for x in grp) / len(grp), 1),
        }
    # 假突破识别: 方向性入场(tp/sl 前快速结束)且盈亏为负或极小 → 疑似被市场拒绝的突破
    fake = [x for x in led if x["kind"] == "signal" and x["hold_bars"] <= 3 and x["pnl"] <= 0]
    fake_break = {
        "count": len(fake),
        "ratio": round(len(fake) / max(len(led), 1), 3),
        "avg_pnl": round(sum(x["pnl"] for x in fake) / len(fake), 6) if fake else 0.0,
        "note": "方向性入场后<=3根内反向离场且亏损 → 疑似假突破(突破被市场拒绝)",
    }
    return {"ledger": led, "by_kind": by_kind, "fake_break": fake_break,
            "total": len(led), "kind_dist": dict(Counter(x["kind"] for x in led))}


# ==============================================================================
# 6. 回测主入口 (run_backtest)
# ==============================================================================

def _funding_rate_for_rows(rows, symbol=None):
    """从**真实资金费历史缓存**推导回测窗口内的平均 8h 资金费率（D-046 授权，替代硬编码常量）。

    `data.get_funding()` 的 docstring 早已自陈「资金费率尚未接入回测撮合成本（待董事会拍板）」——
    本函数即该拍板结果：不再用写死的 `or 0.0001`，改为读 `data/funding/{symbol}.csv` 真实历史。

    做法保持**逐笔成本模型零改动**：只把「常量」换成「该回测窗口的真实均值」。
    这样跨 8h 边界的计费次数仍由现有 `//28800` 逻辑决定，符号仍由 `pos×lev` 决定，
    唯一变化是费率取值来自真实数据，而非一个永不更新的常数。

    实测依据（2026-09-14）：常量 1.0bps 相对评测窗口真实均值 0.249(bps/8h @5m)~0.477(@1h)
    高出 2~4 倍 ⇒ 原常量是**在过度惩罚**而非掩盖亏损；且 17~28% 的时点真实费率为负。
    1h 策略上资金费占净收益 155%，故此项对持仓久的周期是**决定性**的。

    无缓存/符号未知/字段缺失 → 返回 None，调用方回退原常量，绝不伪造（D-015）。
    """
    sym = symbol or (rows[0].get("symbol") if rows else None)
    if not sym:
        return None
    try:
        path = Path(config.D_DATA) / "funding" / f"{sym}.csv"
    except Exception:
        return None

    def _ep(s):
        try:
            d = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        except Exception:
            return None
        if d.tzinfo is not None:
            d = d.astimezone(dt.timezone.utc).replace(tzinfo=None)
        return d

    t0 = t1 = None
    for r in rows:
        t = _ep(r.get("ts"))
        if t is not None:
            t0 = t
            break
    for r in reversed(rows):
        t = _ep(r.get("ts"))
        if t is not None:
            t1 = t
            break
    if t0 is None or t1 is None or t1 <= t0:
        return None

    try:
        with open(path, encoding="utf-8") as f:
            import csv as _csv
            recs = list(_csv.DictReader(f))
    except (OSError, ValueError):
        return None
    vals = []
    for r in recs:
        t = _ep(r.get("ts"))
        if t is None or not (t0 <= t <= t1):
            continue
        try:
            vals.append(float(r.get("funding_rate")))
        except (TypeError, ValueError):
            continue
    if not vals:
        return None
    return sum(vals) / len(vals)


def run_backtest(
    rows,
    spec,
    mode="search",
    cost_stress=False,
    fee_bps=None,
    slip_bps=None,
    compute_state_edge=False,
    return_oos_series=False,
    **kwargs,
):
    """金融级向量化回测统一主入口。

    compute_state_edge=True 时额外输出 market state 分状态期望表（识别状态→选打法，
    纯信息无门禁；有 ~1s 开销，仅回测节点需要时开启）。
    

    mode: search (截断锁定段) / locked (只在锁定段评估) / full (全样本)
    """
    if mode == "search":
        rows = rows[:int(len(rows) * (1 - LOCKED_FRACTION))]
    sym = str(spec.get("symbol", ""))
    crypto = (not sym) or sym.upper().endswith("USDT")
    # Tier-1 DatasetCtx：opens/highs/lows/closes/atr14/ppy/bh_rets 一次冻结，全函数复用
    _ctx = _dataset_ctx(rows, crypto=crypto)
    closes = list(_ctx["closes"])
    params_dict = _with_symbol(spec)
    # ── v5.0 §2.1.2：多因子族启用「纯净脉冲 + 撮合层有状态持仓」解耦 ──────────────
    # 仅当调用方未显式要求 pulse 时注入内部契约键 `_signal_mode`。params_dict 已是
    # _with_symbol 的副本，这里再拷一份 —— 绝不就地写调用方的 spec["params"]
    # （那会改变 params.jsonable_key 的去重键，D-083 已有先例）。
    import factor_combo
    hold_mode = False
    if spec["template"] in factor_combo.MULTIFACTOR_TEMPLATES:
        if str(params_dict.get("signal_mode") or "hold").strip().lower() != "pulse":
            params_dict = {**params_dict, "_signal_mode": "pulse"}
            hold_mode = True
    sig = dispatch_signal(spec["template"], rows, closes, params_dict,
                          row_fp=_ctx["row_fp"], aux_fp=_ctx["aux_fp"])
    # 入场确认后处理（阶段2反问：入场时机优化，默认关闭完全向后兼容）
    confirm_pct = float(params_dict.get("confirm_pct") or 0.0)
    confirm_wait = int(params_dict.get("confirm_max_wait") or 0)
    if confirm_pct > 0 or confirm_wait > 0:
        sig = entry_confirm(sig, closes, confirm_pct=confirm_pct, max_wait=confirm_wait)

    # 提取风险出场与杠杆参数
    sl_pct = float(params_dict.get("sl") or params_dict.get("sl_pct") or 0.0) or None
    tp_pct = float(params_dict.get("tp") or params_dict.get("tp_pct") or 0.0) or None
    trail_pct = float(params_dict.get("trail") or params_dict.get("trail_pct") or 0.0) or None
    trail_act = float(params_dict.get("trail_act") or 0.0) or None
    # ATR 动态出场系数（v5.0 §2.2.1）：用 .get 安全缺省，不依赖 params.py 白名单是否已补齐
    sl_atr = float(params_dict.get("sl_atr") or 0.0) or None
    tp_atr = float(params_dict.get("tp_atr") or 0.0) or None
    trail_atr = float(params_dict.get("trail_atr") or 0.0) or None
    # D-143 现代波段出场（全缺省为 0，100% 向后兼容）
    breakeven_r = float(params_dict.get("breakeven_r") or 0.0)
    ignore_signal_exit = int(params_dict.get("ignore_signal_exit") or 0)
    max_hold_bars = int(params_dict.get("max_hold_bars") or 0)

    target_risk_pct = float(
        params_dict.get("target_risk_pct")
        or kwargs.get("target_risk_pct")
        or getattr(config, "LEVERAGE_CONFIG", {}).get("target_risk_pct")
        or getattr(config, "RISK_RULE", {}).get("target_risk_pct")
        or 0.025
    )
    max_leverage = float(
        params_dict.get("max_leverage")
        or kwargs.get("max_leverage")
        or getattr(config, "LEVERAGE_CONFIG", {}).get("max_leverage")
        or 100.0
    )
    min_leverage = float(
        params_dict.get("min_leverage")
        or kwargs.get("min_leverage")
        or getattr(config, "LEVERAGE_CONFIG", {}).get("min_leverage")
        or 0.10
    )
    mmr = float(
        params_dict.get("mmr")
        or kwargs.get("mmr")
        or getattr(config, "LEVERAGE_CONFIG", {}).get("mmr")
        or 0.005
    )

    eff_fee_bps = fee_bps if fee_bps is not None else (kwargs.get("fee_bps") or (FEE_BPS * 2.5 if cost_stress else FEE_BPS))
    # 【2026-09-14 用户批准】滑点下限按周期分级（config.SLIPPAGE_BPS_BY_TF）。
    # 修正此前注释的错误归因：常规轨滑点**并非**"隐含 2.5bps"，而是**恒为 0**。
    # 实测依据：`_simulate` 的自适应分支为 `if adaptive_slippage and ...`（第 969 行），
    # 而常规轨从不传 adaptive_slippage（仅 cost_stress 传 True）⇒ 自适应项从未激活；
    # 同时 eff_slip_bps 此前恒为 0 ⇒ 逐笔 `slippage` 字段全为 0.000000（179/179 笔实测）。
    # `_slip_bps()` 为**死代码**（全库无调用点，项目自查 RECHECK_REPORT.md:163 亦如此记载），
    # 故其 `max(SLIPPAGE_BPS, 0.25*sd)` 对生产从未生效。本表是**新增**成本项，非显式化。
    # 仅影响**未显式传入** slip_bps 的路径；显式传入（审计压力 cost_sensitivity=5bps）原样生效。
    _tf = str(spec.get("tf") or "")
    _slip_floor = SLIPPAGE_BPS_BY_TF.get(_tf, SLIPPAGE_BPS_DEFAULT)
    eff_slip_bps = slip_bps if slip_bps is not None else (kwargs.get("slip_bps") or _slip_floor)
    adaptive = kwargs.get("adaptive_slippage", False) or cost_stress

    funding_rate_8h = (
        params_dict.get("funding_rate_8h")
        or kwargs.get("funding_rate_8h")
        or kwargs.get("funding_fee_rate")
        or ctx_funding_rate(_ctx, rows, spec.get("symbol"))
        or 0.0001
    )
    funding_rate_8h = float(funding_rate_8h)

    _sim = _simulate(
        rows,
        sig,
        sl_pct=sl_pct,
        tp_pct=tp_pct,
        trail_pct=trail_pct,
        trail_act=trail_act,
        fee_bps=eff_fee_bps,
        slippage_bps=eff_slip_bps,
        adaptive_slippage=adaptive,
        target_risk_pct=target_risk_pct,
        max_leverage=max_leverage,
        min_leverage=min_leverage,
        mmr=mmr,
        funding_rate_8h=funding_rate_8h,
        hold_mode=hold_mode,
        atr_arr=_ctx["atr14"],
        sl_atr=sl_atr,
        tp_atr=tp_atr,
        trail_atr=trail_atr,
        dataset_ctx=_ctx,
        breakeven_r=breakeven_r,
        ignore_signal_exit=ignore_signal_exit,
        max_hold_bars=max_hold_bars,
    )
    eq, rets, trades, bh_rets = _sim
    pos_trace = _sim.pos_trace
    trades_detail = getattr(trades, "trades_detail", [])

    ppy = _ctx["ppy"] if crypto else _ctx["ppy_stock"]
    n = len(eq)
    warm = min(n // 3, max(210, int(ppy)))
    if mode == "locked":
        warm = max(int(n * (1 - LOCKED_FRACTION)) - 1, warm)
    split = warm + int((n - warm) * (1 - OOS_FRACTION))

    # ---- V-D-04b 缓解（Worker D 红军发现 + Worker D 缓解设计，主控指令落地）----
    # 自适应滑点模型带 50bps 物理边界（:617 方案①）。剥头皮类高频候选（TPY>60）的
    # 利润可能 100% 依赖该边界。此类候选强制"非自适应真冲击复算"：用未封顶真冲击
    # （0.25 × 样本内最大滚动 sd，与显式基准取大）单值复算，并以复算结果替换全部
    # 上报指标——依赖钳制的利润在复算中自然消失。仅自适应+高频路径触发，常规回测零开销。
    slippage_recheck = {"triggered": False}
    if adaptive:
        years_probe = max((n - warm) / ppy, 1e-9)
        tpy_probe = len(trades) / years_probe
        if tpy_probe > 60.0:
            closes_rc = _ctx["closes"]
            max_sd = 0.0
            for j in range(20, len(closes_rc)):
                sd_j = math.sqrt(sum(
                    (closes_rc[k] / closes_rc[k - 1] - 1.0) ** 2
                    for k in range(j - 19, j + 1)) / 20.0)
                if sd_j > max_sd:
                    max_sd = sd_j
            true_shock_bps = max(0.25 * max_sd * 1e4, eff_slip_bps)
            _sim = _simulate(
                rows,
                sig,
                sl_pct=sl_pct,
                tp_pct=tp_pct,
                trail_pct=trail_pct,
                trail_act=trail_act,
                fee_bps=eff_fee_bps,
                slippage_bps=true_shock_bps,
                adaptive_slippage=False,
                target_risk_pct=target_risk_pct,
                max_leverage=max_leverage,
                min_leverage=min_leverage,
                mmr=mmr,
                funding_rate_8h=funding_rate_8h,
                hold_mode=hold_mode,
                atr_arr=_ctx["atr14"],
                sl_atr=sl_atr,
                tp_atr=tp_atr,
                trail_atr=trail_atr,
                dataset_ctx=_ctx,
                breakeven_r=breakeven_r,
                ignore_signal_exit=ignore_signal_exit,
                max_hold_bars=max_hold_bars,
            )
            eq, rets, trades, bh_rets = _sim
            pos_trace = _sim.pos_trace
            slippage_recheck = {"triggered": True, "tpy": round(tpy_probe, 1),
                                "true_shock_bps": round(true_shock_bps, 2)}

    full = _win_metrics(eq, rets, trades, warm, n, ppy, crypto=crypto) or {}
    is_m = _win_metrics(eq, rets, trades, warm, split, ppy, crypto=crypto) or {}
    oos = _win_metrics(eq, rets, trades, split, n, ppy, crypto=crypto) or {}

    bh_eq = [1.0]
    for r in bh_rets:
        bh_eq.append(bh_eq[-1] * (1.0 + r))
    bh_full = _win_metrics(bh_eq, bh_rets, [], warm, min(n, len(bh_eq)), ppy, crypto=crypto) or {}
    # IS 窗口基准（买入持有同窗口同计价）：搜索面超额夏普的唯一合法对照
    bh_is = _win_metrics(bh_eq, bh_rets, [], warm, min(split, len(bh_eq)), ppy, crypto=crypto) or {}

    strat_r = rets[max(warm - 1, 0):]
    bench = _bench_stats(strat_r, bh_rets[warm - 1:])
    # 市场状态标签与价格表只算一次，供 full / IS 两个窗口切片复用（零额外 O(N) 成本）
    _tags = ctx_regime_tags(_ctx, rows, ppy)
    _exit_arrays = (_ctx["opens"], _ctx["highs"], _ctx["lows"])
    reg_stats = _regime_slice_stats(rows, trades, warm, n, ppy, tags=_tags)
    is_reg_stats = _regime_slice_stats(rows, trades, warm, split, ppy, tags=_tags)
    # IS 窗口出场复盘：搜索面 _exit_keep 乘子的合法输入（历史 full/OOS 口径见 exit_rev）
    is_exit_rev = exit_review(rows, trades, warm, split, arrays=_exit_arrays)

    # 陷阱 7：脉冲化后 sig 的非零占比 ≠ 真实敞口。一律用撮合层导出的**实际持仓轨迹**。
    _exp_src = pos_trace if pos_trace else sig
    gross_exposure = round(sum(abs(x) for x in _exp_src) / max(len(_exp_src), 1), 3)
    net_exposure = round(sum(_exp_src) / max(len(_exp_src), 1), 3)
    exit_rev = exit_review(rows, trades, split, n, arrays=_exit_arrays)
    # D-016 风控红线指标：单笔最差亏损 + 最长连续止损（评估窗，入场 bar ≥ warm）
    eval_trades = [t for t in trades if t[0] >= warm]
    worst_trade = min((t[2] for t in eval_trades), default=0.0)
    _run = _mx_stops = 0
    for t in eval_trades:
        if t[3] == "sl":
            _run += 1
            if _run > _mx_stops:
                _mx_stops = _run
        else:
            _run = 0
    # IS 窗口风控红线（搜索面读取；full 口径的 worst_trade / max_consec_stops 保留给门禁）
    _is_eval_trades = [t for t in trades if warm <= t[0] < split]
    is_worst_trade = min((t[2] for t in _is_eval_trades), default=0.0)
    _irun = _imx = 0
    for t in _is_eval_trades:
        if t[3] == "sl":
            _irun += 1
            if _irun > _imx:
                _imx = _irun
        else:
            _irun = 0
    # 市场状态识别（无前视特征）+ 分状态期望表 + 出场账本
    # （识别状态→选打法、拿到策略→看出场→优化进出场，纯信息无门禁）
    state_edge = {}
    exit_led = {}
    if compute_state_edge:
        states = _lazy_state_labels(_ctx)
        state_edge = state_edge_table(trades, states)
        exit_led = exit_ledger(rows, trades, warm, n, opens=_ctx["opens"])

    out = {
        "tf": spec.get("tf", "1d"),
        "ppy": round(ppy, 1),
        "total_return": round(full.get("total_return", 0.0), 4),
        "sharpe": round(full.get("sharpe", 0.0), 3),
        "sortino": round(full.get("sortino", 0.0), 3),
        "max_drawdown": round(full.get("max_drawdown", 0.0), 4),
        "trades": full.get("trades", 0),
        "win_rate": round(full.get("win_rate", 0.0), 3),
        "profit_factor": full.get("profit_factor", 0.0),
        "avg_win": full.get("avg_win", 0.0),
        "avg_loss": full.get("avg_loss", 0.0),
        "payoff_ratio": full.get("payoff_ratio", 0.0),
        "long_trades": full.get("long_trades", 0),
        "short_trades": full.get("short_trades", 0),
        "trades_long": full.get("trades_long", 0),
        "trades_short": full.get("trades_short", 0),
        "long_win_rate": full.get("long_win_rate", 0.0),
        "short_win_rate": full.get("short_win_rate", 0.0),
        "win_rate_long": full.get("win_rate_long", 0.0),
        "win_rate_short": full.get("win_rate_short", 0.0),
        "long_profit_factor": full.get("long_profit_factor", 0.0),
        "short_profit_factor": full.get("short_profit_factor", 0.0),
        "years": round((n - warm) / ppy, 2),
        # 无人造分母托底（与 cpcv max(0.1,...) 根除同原则）：years<=0 → 0.0，否则真实年化除法
        "trades_per_year": round(full.get("trades", 0) / ((n - warm) / ppy), 1)
                           if (n - warm) > 0 else 0.0,
        "avg_hold_days": round(((n - warm) / ppy) * 365.25 / max(full.get("trades", 1), 1), 1),
        "gross_exposure": gross_exposure,
        "net_exposure": net_exposure,
        "exposure": net_exposure,  # 兼容旧代码敞口字段
        "is_sharpe": round(is_m.get("sharpe", 0.0), 3),
        # ==================================================================
        # IS 窗口指标块 (Window Attribution Contract)
        # 搜索选择面 (population.fitness 及其全部乘子) 的**唯一**合法证据来源。
        #
        # 2026-09-12 修复记录（P1 选择-验证集污染 第 1/3 层 · 完整性缺陷）：
        # _win_metrics 返回的是**裸名**键（profit_factor / win_rate / avg_win / ...），
        # 上一版只把 sharpe 单条映射为 is_sharpe，其余键在 out 中与下方 full 块
        # **同名覆盖**，等价于 IS 证据从未导出。故改为契约表驱动：凡 FIELD_WINDOW
        # 中窗口归属为 "is" 的字段，一律按 "is_<裸名>" 从 is_m 取值。
        # 契约与实现同源，新增 IS 字段只需改 FIELD_WINDOW 一处。
        # ==================================================================
        **{
            f"is_{k}": round(v, 4) if isinstance(v, float) else v
            for k, v in is_m.items()
            if f"is_{k}" in IS_FIELD_NAMES
        },
        # IS 窗口派生字段（无裸名对应，需显式计算）
        "is_years": round((split - warm) / ppy, 2),
        "is_trades_per_year": round(is_m.get("trades", 0) / ((split - warm) / ppy), 1)
                              if (split - warm) > 0 else 0.0,
        "is_avg_hold_days": round(((split - warm) / ppy) * 365.25
                                  / max(is_m.get("trades", 1), 1), 1),
        "is_win_rate_long": is_m.get("win_rate_long", 0.0),
        "is_win_rate_short": is_m.get("win_rate_short", 0.0),
        # IS 窗口超额夏普：搜索面唯一合法的"跑赢买入持有"对照（同窗口同计价）
        "bh_is_sharpe": round(bh_is.get("sharpe", 0.0), 3),
        "bh_is_total_return": round(bh_is.get("total_return", 0.0), 4),
        "is_excess_sharpe": round(is_m.get("sharpe", 0.0) - bh_is.get("sharpe", 0.0), 3),
        # IS 窗口风控红线（搜索面读 is_*；full 口径保留给门禁）
        "is_worst_trade": round(is_worst_trade, 4),
        "is_max_consec_stops": _imx,
        # IS 窗口状态切片与出场复盘（搜索面乘子输入；full/OOS 口径见 reg_stats / exit_rev）
        **{f"is_{k}": v for k, v in is_reg_stats.items() if k != "regime"},
        "is_exit_review": is_exit_rev,
        "oos_sharpe": round(oos.get("sharpe", 0.0), 3),
        "oos_total_return": round(oos.get("total_return", 0.0), 4),
        "oos_trades": oos.get("trades", 0),
        "oos_win_rate": oos.get("win_rate", 0.0),
        "oos_profit_factor": oos.get("profit_factor", 0.0),
        "oos_max_drawdown": round(oos.get("max_drawdown", 0.0), 4),
        "degradation": round(oos.get("sharpe", 0.0) - is_m.get("sharpe", 0.0), 3),
        # V-D-04b 缓解留痕：高频候选（TPY>60）是否已强制非自适应真冲击复算及其参数
        "slippage_recheck": slippage_recheck,
        # D-016 风控红线指标（董事会批复：单笔灾难亏损/连续止损熔断）
        "worst_trade": round(worst_trade, 4),
        "max_consec_stops": _mx_stops,
        # 基准对比（识别 beta 伪装）
        "bh_sharpe": round(bh_full.get("sharpe", 0.0), 3),
        "bh_total_return": round(bh_full.get("total_return", 0.0), 4),
        "excess_sharpe": round(full.get("sharpe", 0.0) - bh_full.get("sharpe", 0.0), 3),
        # 市场状态切片与全天候抗震荡指数 (D-010 / O-008)
        **reg_stats,
        # 净值曲线平滑度与斜率健康度 (O-009 / BD-026)
        "equity_r2": full.get("equity_r2", 0.0),
        "k_ratio": full.get("k_ratio", 0.0),
        "pos_slope_ratio": full.get("pos_slope_ratio", 0.0),
        "k_smooth": full.get("k_smooth", 1.0),
        "recovery_factor": full.get("recovery_factor", 0.0),
        "m_tail": full.get("m_tail", 1.0),
        "oos_equity_r2": oos.get("equity_r2", 0.0),
        "oos_k_smooth": oos.get("k_smooth", 1.0),
        "expected_payoff_r": full.get("expected_payoff_r", 0.0),
        "net_expected_payoff": full.get("net_expected_payoff", 0.0),
        "oos_expected_payoff_r": oos.get("expected_payoff_r", 0.0),
        "oos_net_expected_payoff": oos.get("net_expected_payoff", 0.0),
        "oos_payoff_ratio": oos.get("payoff_ratio", 0.0),
        "return_skewness": full.get("skewness", 0.0),
        "return_kurtosis": full.get("kurtosis", 3.0),
        "oos_skewness": oos.get("skewness", 0.0),
        "oos_kurtosis": oos.get("kurtosis", 3.0),
        # 尾部风险
        **_tail_stats(rets[warm:] if len(rets) > warm else rets),
        **{k: v for k, v in bench.items() if v is not None},
        "trades_detail": trades_detail,
        "exit_review": exit_rev,
        "state_edge": state_edge,
        "exit_ledger": exit_led,
    }
    if return_oos_series:
        # D-149：可选输出（默认关闭 ⇒ 既有输出逐位不变）。OOS 窗口逐 bar：
        # pos=实际持仓方向，ret=标的 open→open 收益，cost=pos*ret-策略净收益（含杠杆/费/资金费），
        # 使 pos*ret-cost 恰等于策略净 bar 收益；置换只打乱 ret、pos/cost 原位不动。
        _ser_ts, _ser_pos, _ser_ret, _ser_cost = [], [], [], []
        for _k in range(max(split, 0), min(len(rets), len(pos_trace), len(bh_rets))):
            _p = float(pos_trace[_k])
            _u = float(bh_rets[_k])
            _ser_ts.append(rows[_k + 1].get("ts") if _k + 1 < len(rows) else _k)
            _ser_pos.append(_p)
            _ser_ret.append(_u)
            _ser_cost.append(_p * _u - float(rets[_k]))
        out["oos_series"] = {"ts": _ser_ts, "pos": _ser_pos, "ret": _ser_ret,
                             "cost": _ser_cost, "window": "oos", "ppy": ppy}
    return out


# ==============================================================================
# 7. 交叉验证与辅助分析 (walk_forward, exit_review, cost_sensitivity, permutation)
# ==============================================================================

def walk_forward(rows, spec, folds=WF_FOLDS, **kwargs):
    """Walk-Forward 滚动折叠验证。"""
    rows = rows[:int(len(rows) * (1 - LOCKED_FRACTION))]
    _ctx = _dataset_ctx(rows)
    closes = list(_ctx["closes"])
    params_dict = _with_symbol(spec)
    # v5.0 §2.1.2：与 run_backtest 同一套脉冲/持仓解耦契约（四道大闸口径必须一致）
    import factor_combo
    hold_mode = False
    if spec["template"] in factor_combo.MULTIFACTOR_TEMPLATES:
        if str(params_dict.get("signal_mode") or "hold").strip().lower() != "pulse":
            params_dict = {**params_dict, "_signal_mode": "pulse"}
            hold_mode = True
    sig = dispatch_signal(spec["template"], rows, closes, params_dict,
                          row_fp=_ctx["row_fp"], aux_fp=_ctx["aux_fp"])

    sl_pct = float(params_dict.get("sl") or params_dict.get("sl_pct") or 0.0) or None
    tp_pct = float(params_dict.get("tp") or params_dict.get("tp_pct") or 0.0) or None
    trail_pct = float(params_dict.get("trail") or params_dict.get("trail_pct") or 0.0) or None
    trail_act = float(params_dict.get("trail_act") or 0.0) or None
    sl_atr = float(params_dict.get("sl_atr") or 0.0) or None
    tp_atr = float(params_dict.get("tp_atr") or 0.0) or None
    trail_atr = float(params_dict.get("trail_atr") or 0.0) or None
    breakeven_r = float(params_dict.get("breakeven_r") or 0.0)
    ignore_signal_exit = int(params_dict.get("ignore_signal_exit") or 0)
    max_hold_bars = int(params_dict.get("max_hold_bars") or 0)

    target_risk_pct = float(
        params_dict.get("target_risk_pct")
        or kwargs.get("target_risk_pct")
        or getattr(config, "LEVERAGE_CONFIG", {}).get("target_risk_pct")
        or getattr(config, "RISK_RULE", {}).get("target_risk_pct")
        or 0.025
    )
    max_leverage = float(
        params_dict.get("max_leverage")
        or kwargs.get("max_leverage")
        or getattr(config, "LEVERAGE_CONFIG", {}).get("max_leverage")
        or 100.0
    )
    min_leverage = float(
        params_dict.get("min_leverage")
        or kwargs.get("min_leverage")
        or getattr(config, "LEVERAGE_CONFIG", {}).get("min_leverage")
        or 0.10
    )
    mmr = float(
        params_dict.get("mmr")
        or kwargs.get("mmr")
        or getattr(config, "LEVERAGE_CONFIG", {}).get("mmr")
        or 0.005
    )

    eq, rets, trades, _ = _simulate(
        rows,
        sig,
        sl_pct=sl_pct,
        tp_pct=tp_pct,
        trail_pct=trail_pct,
        trail_act=trail_act,
        target_risk_pct=target_risk_pct,
        max_leverage=max_leverage,
        min_leverage=min_leverage,
        mmr=mmr,
        hold_mode=hold_mode,
        atr_arr=_ctx["atr14"],
        sl_atr=sl_atr,
        tp_atr=tp_atr,
        trail_atr=trail_atr,
        dataset_ctx=_ctx,
        breakeven_r=breakeven_r,
        ignore_signal_exit=ignore_signal_exit,
        max_hold_bars=max_hold_bars,
    )
    crypto = str(spec.get("symbol", "")).upper().endswith("USDT")
    ppy = _ctx["ppy"] if crypto else _ctx["ppy_stock"]
    n = len(eq)
    warm = min(n // 3, max(210, int(ppy)))
    span = (n - warm) // folds
    blocks = []
    for f in range(folds):
        lo = warm + f * span
        hi = warm + (f + 1) * span if f < folds - 1 else n
        m = _win_metrics(eq, rets, trades, lo, hi, ppy, crypto=crypto)
        if m:
            blocks.append({
                "ret": round(m["total_return"], 4),
                "sharpe": round(m["sharpe"], 3),
                "dd": round(m["max_drawdown"], 4),
            })
    return blocks


def exit_review(rows, trades, lo, hi, win=12, arrays=None):
    """出场复盘 (D-007)：全真支持多头与空头双向止损/移动止损反转精算。

    窗口语义：仅统计在 [lo, hi) 内平仓的交易。full 调用 (split, n) 为历史口径
    （OOS 段）；2026-09-12 起 IS 调用 (warm, split) 供搜索选择面使用——该函数
    产物 exit_review 是 OOS 派生字段，绝不可作为搜索面输入（见 FIELD_WINDOW）。
    arrays = (opens, highs, lows) 可由调用方预算复用，避免多窗口重复 O(N) 建表。
    """
    if not trades:
        return {}
    if arrays is None:
        arrays = ([float(r["open"]) for r in rows],
                  [float(r["high"]) for r in rows],
                  [float(r["low"]) for r in rows])
    opens, highs, lows = arrays
    n = len(rows)
    sl_exits, trail_exits, all_exits = [], [], []

    for t in trades:
        eb, xb = t[0], t[1]
        ret = t[2] if len(t) > 2 else 0.0
        kind = t[3] if len(t) > 3 else "signal"
        pos_dir = t[4] if len(t) > 4 else 1  # 1 为多头, -1 为空头

        if not (lo <= xb < hi):
            continue
        a = xb + 1
        # 2026-09-13 审计 P1-8 修复：复盘窗口 clamp 到本窗口右边界 hi——
        # 旧实现 b=min(a+win, n) 使临近 hi 出场的交易向后读窗口外（OOS/锁定段）数据
        b = min(a + win, hi)
        if b - a < 3:
            continue

        base_px = opens[a - 1] if a >= 1 else 0.0
        if base_px <= 0:
            continue
        post = (opens[b - 1] / base_px - 1.0)
        entry_px = opens[eb] if eb < n else None
        best = (min(lows[a - 1:b]) / base_px - 1.0)
        record = {"kind": kind, "post_ret": post, "best_rin": best, "dir": pos_dir}
        all_exits.append(record)

        if kind == "sl" and entry_px:
            if pos_dir == 1:
                rev = (max(highs[a - 1:b]) >= entry_px)
            else:
                rev = (min(lows[a - 1:b]) <= entry_px)
            record["reversal"] = rev
            sl_exits.append(record)

        elif kind == "trail" and entry_px:
            exit_px = entry_px * (1.0 + ret) if pos_dir == 1 else entry_px * (1.0 - ret)
            if pos_dir == 1:
                rev = (max(highs[a - 1:b]) > exit_px)
            else:
                rev = (min(lows[a - 1:b]) < exit_px)
            record["reversal"] = rev
            trail_exits.append(record)

    if not all_exits:
        return {}
    post_rets = [r["post_ret"] for r in all_exits]
    best_rin = [r["best_rin"] for r in all_exits]
    _kinds = {k: sum(1 for r in all_exits if r["kind"] == k) for k in ("signal", "tp", "sl", "trail")}
    for _extra_k in ("breakeven", "time_stop"):
        _cnt = sum(1 for r in all_exits if r["kind"] == _extra_k)
        if _cnt > 0:
            _kinds[_extra_k] = _cnt
    out = {
        "n": len(all_exits),
        "post_ret_avg": round(sum(post_rets) / len(post_rets), 4),
        "post_ret_pos_ratio": round(sum(1 for x in post_rets if x > 0) / len(post_rets), 3),
        "best_rin_avg": round(sum(best_rin) / len(best_rin), 4),
        "kinds": _kinds,
    }
    if sl_exits:
        out["sl_reversal_rate"] = round(sum(1 for r in sl_exits if r.get("reversal")) / len(sl_exits), 3)
        out["sl_post_ret_avg"] = round(sum(r["post_ret"] for r in sl_exits) / len(sl_exits), 4)
    if trail_exits:
        out["trail_reversal_rate"] = round(sum(1 for r in trail_exits if r.get("reversal")) / len(trail_exits), 3)
        out["trail_post_ret_avg"] = round(sum(r["post_ret"] for r in trail_exits) / len(trail_exits), 4)
    return out


def cost_sensitivity(
    rows,
    spec,
    fee_mult=2.5,
    slip_bps=5.0,
    base_oos=None,
):
    """安全轨（O-004 成本口径真实）：按真实 taker 口径重算 OOS 表现。

    窗口归属：本函数是**门禁专用**安全轨（O-004），其 oos_* 口径字段
    （oos_base/oos_stress/cost_oos_ratio/flips_negative）为 OOS 派生，
    搜索面禁读（见 FIELD_WINDOW）。2026-09-12 追加 IS 口径对照
    （is_base/is_stress/cost_is_ratio/flips_negative_is）供适应度乘子
    _cost_keep 使用——该乘子历史上读取 OOS 派生比率，属选择-验证集污染。
    """
    stress_fee = FEE_BPS * fee_mult + slip_bps
    if base_oos is None:
        base = run_backtest(rows, spec, mode="search")
        base_oos = base.get("oos_total_return", 0.0) or 0.0
        base_is = base.get("is_total_return", 0.0) or 0.0
    else:
        # 调用方自带 OOS 基线：不再重跑（零额外回测开销），IS 口径按"证据不足"返回中性 1.0
        base_is = None
    stress = run_backtest(rows, spec, mode="search", fee_bps=stress_fee)
    stress_oos = stress.get("oos_total_return", 0.0) or 0.0
    stress_is = stress.get("is_total_return", 0.0) or 0.0
    ratio = 1.0 if base_oos <= 0 else round(max(0.0, stress_oos / base_oos), 3)
    if base_is is None:
        is_ratio = 1.0
    else:
        is_ratio = 1.0 if base_is <= 0 else round(max(0.0, stress_is / base_is), 3)
    return {
        "oos_base": round(base_oos, 4),
        "oos_stress": round(stress_oos, 4),
        "stress_fee_bps": round(stress_fee, 2),
        "cost_oos_ratio": ratio,
        "flips_negative": base_oos > 0 and stress_oos <= 0,
        # IS 口径（搜索面 _cost_keep 乘子的合法输入）
        "is_base": None if base_is is None else round(base_is, 4),
        "is_stress": round(stress_is, 4),
        "cost_is_ratio": is_ratio,
        "flips_negative_is": (base_is is not None and base_is > 0 and stress_is <= 0),
    }


def _block_shuffle(xs, block, rnd):
    nb = max(1, len(xs) // block)
    blocks = [xs[i * block:(i + 1) * block] for i in range(nb)]
    rnd.shuffle(blocks)
    flat = [v for b in blocks for v in b]
    off = rnd.randrange(max(1, len(flat)))
    return flat[off:] + flat[:off]


def permutation_pvalue(
    rows,
    spec,
    observed_sharpe,
    k=PERM_K,
    block=PERM_BLOCK,
    seed=7,
):
    """open-to-open 收益分块打乱重跑 k 次，p = P(随机数据 sharpe >= 观测)。

    T11 修复（2026-09-12）：合成 permuted 行必须**携带 volume / taker_buy**，
    否则任何依赖 CVD/taker 的 factor_combo 因子在 run_backtest 里 honest-fail
    （"rows 缺 volume 列"）抛 ValueError → 被 except 吞掉 → done=0 → 返回
    `hit/max(done,1)=0.0`，门禁对这类策略**恒通过（fail-open 空操作）**。
    修复语义：只置换**收益率序列**，volume/taker 按**原始位置**原样携带——
    信号计算（依赖成交量/CVD）看到原始量能流，仅价格路径被置乱。这正是
    "信号对价格收益是否预测性"的零假设。
    AUDIT-M1（2026-11-11）：k 次置换**全部异常**（done=0）时旧实现返回
    `hit/max(done,1)=0.0`，门禁 `p>p_th⇒reject` 把 0.0 当"零假设最强通过"
    ——fail-open 空操作。现改 **fail-closed：done=0 ⇒ 返回 1.0（按"不显著"
    拒绝）**并 log.warning 显式化；done>0 路径行为逐位不变（hit/done）。
    """
    opens = [float(r["open"]) for r in rows]
    o2o = [opens[i + 1] / opens[i] - 1.0 for i in range(1, len(opens) - 1)]
    rnd = random.Random(seed + int(observed_sharpe * 1000))
    hit = done = 0
    for _ in range(k):
        perm = _block_shuffle(o2o, block, rnd)
        po, c = [opens[1]], opens[1]
        for r in perm:
            c = c * (1.0 + r)
            po.append(c)
        prows = []
        for j in range(len(po)):
            src = rows[min(j + 1, len(rows) - 1)]
            close = po[j + 1] if j + 1 < len(po) else po[j]
            prow = {"ts": src["ts"], "open": po[j], "close": close,
                    "high": max(po[j], close) * 1.001,
                    "low": min(po[j], close) * 0.999,
                    "volume": src.get("volume", 0.0)}
            if src.get("taker_buy") not in (None, ""):
                prow["taker_buy"] = src["taker_buy"]
            prows.append(prow)
        try:
            m = run_backtest(prows, spec)
        except Exception:  # noqa: BLE001
            continue
        done += 1
        if m["sharpe"] >= observed_sharpe:
            hit += 1
    if done == 0:
        # AUDIT-M1（2026-11-11）：k 次置换全部异常 ⇒ 检验不可判。旧实现
        # `hit/max(done,1)` 返回 0.0，门禁 `p>p_th⇒reject` 把 0.0 当"零假设
        # 最强通过"——fail-open 空操作（T11 只堵了 volume 缺失一类，其它
        # 异常仍逐次 continue 静默消失）。改 fail-closed：p=1.0 ⇒ 按
        # "不显著"拒绝，并 log.warning 显式化（D-110：降级必须可见）。
        log.warning("permutation_pvalue done=0/%d（全部置换异常）⇒ fail-closed "
                    "p=1.0 spec=%s observed_sharpe=%.3f",
                    k, str(spec)[:80], observed_sharpe)
        return 1.0
    return hit / done


def cpcv_evaluate(
    rows: List[Dict[str, Any]],
    spec: Dict[str, Any],
    n_blocks: int = 6,
    k_test: int = 2,
    embargo_bars: int = 12,
    **kwargs,
) -> Dict[str, Any]:
    """Combinatorial Purged Cross-Validation (CPCV) 组合交叉样本外评估。
    
    在搜索段 [0 .. 0.85N] 内划分为 n_blocks 个分块，遍历全部 C(n_blocks, k_test) 组合路径，
    并施加 embargo 防前向溢出泄露，评估样本外稳定性与效率。
    """
    import itertools

    search_rows = rows[:int(len(rows) * (1 - LOCKED_FRACTION))]
    n = len(search_rows)
    if n < n_blocks * 30:
        return {"cpcv_ratio": 1.0, "cpcv_efficiency": 1.0, "cpcv_pos_ratio": 1.0, "cpcv_paths": 0, "cpcv_pass": True}

    _ctx = _dataset_ctx(search_rows)
    closes = list(_ctx["closes"])
    params_dict = _with_symbol(spec)
    # v5.0 §2.1.2：与 run_backtest 同一套脉冲/持仓解耦契约（四道大闸口径必须一致）
    import factor_combo
    hold_mode = False
    if spec["template"] in factor_combo.MULTIFACTOR_TEMPLATES:
        if str(params_dict.get("signal_mode") or "hold").strip().lower() != "pulse":
            params_dict = {**params_dict, "_signal_mode": "pulse"}
            hold_mode = True
    sig = dispatch_signal(spec["template"], search_rows, closes, params_dict,
                          row_fp=_ctx["row_fp"], aux_fp=_ctx["aux_fp"])

    sl_pct = float(params_dict.get("sl") or params_dict.get("sl_pct") or 0.0) or None
    tp_pct = float(params_dict.get("tp") or params_dict.get("tp_pct") or 0.0) or None
    trail_pct = float(params_dict.get("trail") or params_dict.get("trail_pct") or 0.0) or None
    trail_act = float(params_dict.get("trail_act") or 0.0) or None
    sl_atr = float(params_dict.get("sl_atr") or 0.0) or None
    tp_atr = float(params_dict.get("tp_atr") or 0.0) or None
    trail_atr = float(params_dict.get("trail_atr") or 0.0) or None
    breakeven_r = float(params_dict.get("breakeven_r") or 0.0)
    ignore_signal_exit = int(params_dict.get("ignore_signal_exit") or 0)
    max_hold_bars = int(params_dict.get("max_hold_bars") or 0)

    # setdefault：调用方显式传入的同名 kwargs 优先（保持既有覆盖语义，不产生重复关键字）
    _sim_kw = dict(kwargs)
    _sim_kw.setdefault("hold_mode", hold_mode)
    _sim_kw.setdefault("atr_arr", _ctx["atr14"])
    _sim_kw.setdefault("sl_atr", sl_atr)
    _sim_kw.setdefault("tp_atr", tp_atr)
    _sim_kw.setdefault("trail_atr", trail_atr)
    _sim_kw.setdefault("dataset_ctx", _ctx)
    _sim_kw.setdefault("breakeven_r", breakeven_r)
    _sim_kw.setdefault("ignore_signal_exit", ignore_signal_exit)
    _sim_kw.setdefault("max_hold_bars", max_hold_bars)
    eq, rets, trades, _ = _simulate(
        search_rows,
        sig,
        sl_pct=sl_pct,
        tp_pct=tp_pct,
        trail_pct=trail_pct,
        trail_act=trail_act,
        **_sim_kw,
    )

    sym = str(spec.get("symbol", ""))
    crypto = (not sym) or sym.upper().endswith("USDT")
    ppy = _ctx["ppy"] if crypto else _ctx["ppy_stock"]

    warm = min(n // 3, max(210, int(ppy)))
    eval_n = n - warm
    if eval_n < n_blocks * 20:
        return {"cpcv_ratio": 1.0, "cpcv_efficiency": 1.0, "cpcv_pos_ratio": 1.0, "cpcv_paths": 0, "cpcv_pass": True}

    block_len = eval_n // n_blocks
    blocks = []
    for b in range(n_blocks):
        b_lo = warm + b * block_len
        b_hi = warm + (b + 1) * block_len if b < n_blocks - 1 else n
        blocks.append((b_lo, b_hi))

    combos = list(itertools.combinations(range(n_blocks), k_test))
    full_m = _win_metrics(eq, rets, trades, warm, n, ppy, crypto=crypto) or {}
    # 无人造地板：full_sharpe 取真实值（旧版 max(0.05,...) 托底会给负/零 Sharpe 策略发放 OOS 一致性学分）
    full_sharpe = float(full_m.get("sharpe", 0.0) or 0.0)

    oos_sharpes = []
    oos_returns = []

    for test_indices in combos:
        test_drets = []
        for idx in test_indices:
            b_lo, b_hi = blocks[idx]
            b_lo_emb = min(b_hi, b_lo + embargo_bars)
            seg_eq = eq[b_lo_emb:b_hi]
            if len(seg_eq) >= 2 and seg_eq[0] > 0:
                ann_days = 365.25 if crypto else 252.0
                bars_per_day = max(1, int(round(ppy / ann_days)))
                d_nav = [seg_eq[0]]
                for k in range(1, len(seg_eq)):
                    if k % bars_per_day == 0:
                        d_nav.append(seg_eq[k])
                if (len(seg_eq) - 1) % bars_per_day != 0:
                    d_nav.append(seg_eq[-1])
                for j in range(1, len(d_nav)):
                    if d_nav[j - 1] > 0:
                        test_drets.append(d_nav[j] / d_nav[j - 1] - 1.0)

        if len(test_drets) >= 2:
            mu = sum(test_drets) / len(test_drets)
            sd = math.sqrt(sum((r - mu) ** 2 for r in test_drets) / (len(test_drets) - 1))
            ann_days = 365.25 if crypto else 252.0
            test_s = (mu / (sd + 1e-12)) * math.sqrt(ann_days)
            test_ret = math.prod(1.0 + r for r in test_drets) - 1.0
        else:
            test_s = 0.0
            test_ret = 0.0

        oos_sharpes.append(test_s)
        oos_returns.append(test_ret)

    mean_oos_s = sum(oos_sharpes) / max(1, len(oos_sharpes))
    # 真实数学 + 符号隔离守卫（与 recovery_factor / PF 防作弊同原则）：
    # full_sharpe <= 0 → 全路径无正边际，OOS 一致性学分必须为 0.0（无 0.05/0.1 人造托底）；
    # full_sharpe > 0 → 严格除以真实 full_sharpe（正数除法天然安全，无需 max(0.1,...) 分母注水/缩水）
    if full_sharpe > 0.0:
        cpcv_efficiency = round(mean_oos_s / full_sharpe, 3)
        cpcv_ratio = round(sum(1 for s in oos_sharpes if s >= 0.50 * full_sharpe) / max(1, len(oos_sharpes)), 3)
    else:
        cpcv_efficiency = 0.0
        cpcv_ratio = 0.0
    cpcv_pos_ratio = round(sum(1 for r in oos_returns if r > 0) / max(1, len(oos_returns)), 3)

    return {
        "cpcv_ratio": cpcv_ratio,
        "cpcv_efficiency": cpcv_efficiency,
        "cpcv_pos_ratio": cpcv_pos_ratio,
        "cpcv_mean_sharpe": round(mean_oos_s, 3),
        "cpcv_paths": len(combos),
        "cpcv_pass": bool(cpcv_efficiency >= 0.60 or cpcv_ratio >= 0.60),
    }


