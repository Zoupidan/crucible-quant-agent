"""
================================================================================
Factor Combination Engine (Pure Python Standard Library)
================================================================================

Module: trading/agent/factor_combo.py
Language: Pure Python 3.11 Standard Library (Zero External Dependencies)
Constitutional Compliance:
- Constraint 1: Single Symbol Hard Constraint (BTCUSDT)
- Constraint 2: Physical Locked Set Isolation
- Constraint 4: Production Zero-Dependency Rule (ZERO imports of pandas, numpy, scipy, sklearn, etc.)
- Constraint 5: Zero Lookahead & Strict Causality (All rolling calculations strictly causal)
- Constraint 6: Forbidden Root Files Untouched

Features:
1. Continuous Normalized Weighted Score Synthesis:
   - Causal rolling z-scores / rolling ranking using past window data only.
   - L1-normalized weight allocation (sum |w_i| == 1.0).
   - Directional prior adjustment (d_i in {-1, +1}).
   - Composite score: S_t = sum_i (w_i * d_i * z_{i, t}).
   - Symmetric / asymmetric score thresholding (+/- theta).
2. Discrete Factor Voting & Consensus Synthesis:
   - Weighted voting: V_t = sum_i (w_i * s_{i, t}).
   - Quorum thresholding (|V_t| >= quorum).
3. Regime / State Gating:
   - Conditional signal execution based on market regimes (vol_squeeze, vol_expand, trend_up, trend_down).
4. Intrabar Risk Filtering:
   - Volatility filters, spread filters, and drawdown circuit breakers.
5. Signal Dispatch & Integration:
   - Pure Python standard library factor execution matching AST sandbox and backtest contracts.
================================================================================
"""

import json
import logging
import math
import os
import sys
from collections import OrderedDict
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

log = logging.getLogger("factor_combo")

# 多因子假设族全集（D-091）。**全仓唯一真源**——`params` / `backtest_lib` /
# `evolve_gate` / `evolve_inplace` / `combo_structure` / 各 node 都只 import 它，
# 禁止再写第二份字面量（D-090：判据只能有一份实现）。
# 定义放在文件头而不是 §7 末尾：`factor_combo` 自己的 `_NON_COMPONENT_NAMES`（§1b
# 附近）也要引用它，而那处在 §7 之前。
MULTIFACTOR_TEMPLATES = ("factor_combo", "factor_rank", "factor_consensus")

VALID_EVENT_GATES = frozenset((
    "funding_extreme",
    "session_open",
    "pair_divergence",
    "vol_breakout",
))

_PAIR_BENCHMARKS = {
    "ETHUSDT": "BTCUSDT",
    "SOLUSDT": "ETHUSDT",
    "BNBUSDT": "BTCUSDT",
    "DOGEUSDT": "BTCUSDT",
    "LINKUSDT": "ETHUSDT",
    "XAGUSDT": "XAUUSDT",
    "XAUUSDT": "BTCUSDT",
    "NVDAUSDT": "QQQUSDT",
    "QQQUSDT": "SPYUSDT",
}


# ==============================================================================
# 1.4 Tier-2 内容寻址缓存（UPGRADE v5.0 §2.5.2 / ComfyUI 式脏节点惰性求值）
# ==============================================================================
# 因子原始序列与滚动标准化只依赖「数据内容 + 因子名 + 因子参数 + 窗口 + 标准化口径」，
# 与下游的 w_i / score_threshold / state_gate / 出场几何**完全无关**。因此 optimize
# 微调权重与阈值时这两层 100% 命中，整个因子计算被跳过。
# 三条铁律（§2.5 陷阱 11/12）：
#   ① Key 必须是**内容指纹**，绝不用 id(rows)——单点篡改必须立即失效；
#   ② 缓存内一律存不可变 tuple，出缓存浅拷贝成 list，物理根除下游原地污染；
#   ③ OrderedDict 硬上限 LRU，杜绝内存泄漏。
_FACTOR_CACHE: OrderedDict = OrderedDict()
_NORM_FACTOR_CACHE: OrderedDict = OrderedDict()
_FACTOR_CACHE_MAXSIZE = 256
_NORM_FACTOR_CACHE_MAXSIZE = 256


def _cache_take(cache: OrderedDict, key: tuple) -> Optional[List[Any]]:
    """LRU 读：命中移到队尾并返回**浅拷贝 list**（缓存本体是不可变 tuple）。"""
    hit = cache.get(key)
    if hit is None:
        return None
    cache.move_to_end(key)
    return list(hit)


def _cache_store(cache: OrderedDict, key: tuple, values: Sequence[Any], maxsize: int) -> None:
    """LRU 写：冻结为 tuple 入缓存，超上限从队首淘汰。"""
    cache[key] = tuple(values)
    cache.move_to_end(key)
    while len(cache) > maxsize:
        cache.popitem(last=False)


def clear_factor_caches() -> None:
    """清空 Tier-2 缓存（验收 A6a 的冷算对照轨 / 单测隔离用）。"""
    _FACTOR_CACHE.clear()
    _NORM_FACTOR_CACHE.clear()
    _BTC_SERIES_CACHE.clear()
    _REF_SERIES_CACHE.clear()
    _FLOW_SERIES_CACHE.clear()
    _BASIS_SERIES_CACHE.clear()


def _rows_aux_fingerprint(rows: Sequence[Dict[str, Any]]) -> tuple:
    """非 OHLC 列内容哈希：volume / taker_buy / funding_rate / ts。"""
    if not rows:
        return (0, 0, 0, 0)
    try:
        import backtest_lib
        return backtest_lib._rows_aux_fingerprint(rows)
    except (ImportError, AttributeError, KeyError, TypeError, ValueError):
        return (hash(tuple(r.get("volume") for r in rows)),
                hash(tuple(r.get("taker_buy") for r in rows)),
                hash(tuple(r.get("funding_rate") for r in rows)),
                hash(tuple(r.get("ts") for r in rows)))


def _seq_fingerprint(
    rows: Optional[Sequence[Dict[str, Any]]],
    closes: Sequence[float],
    highs: Optional[Sequence[float]],
    lows: Optional[Sequence[float]],
    volumes: Optional[Sequence[float]],
    row_fp: Optional[tuple] = None,
    aux_fp: Optional[tuple] = None,
) -> tuple:
    """序列内容指纹（§2.5.2）。

    rows 存在时并入 `backtest_lib._rows_fingerprint` 的全量 row_fp **与
    `_rows_aux_fingerprint`（volume/taker_buy/funding_rate/ts）**：7 参 flow 因子读
    cvd、3 参资金费率因子读 funding_rate/ts，只用 OHLCV 哈希会让「同 OHLCV 但不同
    flow/时间轴」的两个数据集撞键 ⇒ 脏读（陷阱 11 的变体）。
    `row_fp / aux_fp` 由上游 DatasetCtx 透传时直接复用，避免每策略重算 O(N) 指纹。
    """
    base = (len(closes), hash(tuple(closes)),
            hash(tuple(highs)) if highs is not None else 0,
            hash(tuple(lows)) if lows is not None else 0,
            hash(tuple(volumes)) if volumes is not None else 0)
    if not rows:
        return base
    try:
        import backtest_lib
        if row_fp is None:
            row_fp = backtest_lib._rows_fingerprint(rows)
    except (ImportError, KeyError, TypeError, ValueError):
        row_fp = (len(rows), rows[0].get("ts"), rows[-1].get("ts"))
    if aux_fp is None:
        aux_fp = _rows_aux_fingerprint(rows)
    return (row_fp, aux_fp, base)


def _cached_market_states(
    rows: Optional[Sequence[Dict[str, Any]]],
    closes: Sequence[float],
    row_fp: Optional[tuple] = None,
    aux_fp: Optional[tuple] = None,
) -> Optional[Sequence[Optional[str]]]:
    """复用 Tier-1 DatasetCtx 的 market_states（不再每策略重算 classify_market_states）。

    取不到 ctx（rows 缺失 / 缺 OHLC 列）时返回 None，由调用方自行计算——保持裸调兼容。
    """
    if not rows:
        return None
    try:
        import backtest_lib
        return backtest_lib.ctx_market_states(rows, row_fp=row_fp, aux_fp=aux_fp)
    except (ImportError, KeyError, TypeError, ValueError):
        return None


# ==============================================================================
# 1.5 资金费率因子（D-083）
# ==============================================================================
# 为什么需要它：`COMBO_COMPONENTS` 的 8 个分量实测只读 closes/highs/lows/vols
# ⇒ 8 个因子的有效信息维度约 3~4，**不是 8**。本因子是第一个
# **不来自价格/成交量**的信息源（永续的杠杆成本与拥挤度）。
#
# 选它的实测依据（其他非价格序列都被否掉了）：
#   · `openInterestHist`（持仓量）：真机探测 **HTTPError**，且历史深度硬上限 30 天
#   · `takerlongshortRatio`：信息上**已包含**在 K 线的 `taker_buy` 列里（orderflow_imbalance 已在用）
#   · `global/topLongShortAccountRatio`：同属 futures/data/*，同 ~30 天深度，已停摆
#   · `fundingRate`：**无 30 天限制**（2020~2025 各段探针均返回满 1000 条），
#     已增量补齐 10 个标的至 2026-09-29，覆盖全部 K 线窗口
#
# ── 因果性（唯一要紧的地方）──
# 资金费率每 8h 结算一次，而 K 线更密。对时间 t 的 bar：
#     只允许使用「结算时间 <= t - lag_periods × 28800」的记录
# 默认 lag_periods=1 ⇒ 至少滞后一个完整结算周期，**当期费率不可能泄漏给当期 bar**。
# 然后**前向填充**（只向后看）到每根 bar —— 这是 8h 序列接到更密 bar 的标准做法。
# **绝不用向后填充**（那等于把已知未来带回过去）。
_FUNDING_PERIOD_S = 8 * 3600
_FUNDING_CACHE: Dict[str, List[Tuple[int, float]]] = {}
_BTC_SERIES_CACHE: Dict[Tuple[str, str], List[Tuple[int, float]]] = {}
_REF_SERIES_CACHE: Dict[Tuple[str, str, str], List[Tuple[int, float]]] = {}
_FLOW_SERIES_CACHE: Dict[Tuple[str, str, str, str], List[Tuple[int, float]]] = {}
_BASIS_SERIES_CACHE: Dict[Tuple[str, str], List[Tuple[int, float]]] = {}
_TF_SECONDS = (
    ("1m", 60),
    ("5m", 300),
    ("15m", 900),
    ("1h", 3600),
    ("4h", 14400),
    ("1d", 86400),
)


def _funding_dir() -> str:
    try:
        import config
        d = getattr(config, "D_DATA", None)
        if d:
            return os.path.join(str(d), "funding")
    except Exception:
        pass
    return os.path.join("data", "funding")


def _crypto_perp_dir() -> str:
    try:
        import config
        d = getattr(config, "D_DATA", None)
        if d:
            return os.path.join(str(d), "crypto_perp")
    except Exception:
        pass
    return os.path.join("data", "crypto_perp")


def _flow_dir() -> str:
    try:
        import config
        d = getattr(config, "D_DATA", None)
        if d:
            return os.path.join(str(d), "flow")
    except Exception:
        pass
    return os.path.join("data", "flow")


def _basis_dir() -> str:
    try:
        import config
        d = getattr(config, "D_DATA", None)
        if d:
            return os.path.join(str(d), "basis", "4h")
    except Exception:
        pass
    return os.path.join("data", "basis", "4h")


def _epoch_of(ts):
    """ISO 字符串或 epoch → epoch 秒。**不带时区的一律按 UTC 解释**（数据层惯例）。"""
    if ts in (None, ""):
        return None
    if isinstance(ts, (int, float)) and not isinstance(ts, bool):
        return int(ts)
    import datetime as _dt
    try:
        d = _dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if d.tzinfo is not None:
        d = d.astimezone(_dt.timezone.utc).replace(tzinfo=None)
    return int(d.timestamp())


def _utc_hour_of(ts) -> Optional[int]:
    """Extract UTC hour (0..23) causally from an ISO string or epoch timestamp."""
    if ts in (None, ""):
        return None
    import datetime as _dt
    if isinstance(ts, (int, float)) and not isinstance(ts, bool):
        try:
            return _dt.datetime.fromtimestamp(float(ts), tz=_dt.timezone.utc).hour
        except (OSError, OverflowError, ValueError):
            return None
    try:
        d = _dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if d.tzinfo is not None:
        d = d.astimezone(_dt.timezone.utc)
    return int(d.hour)


def _load_funding_series(symbol: str) -> List[Tuple[int, float]]:
    """读 `data/funding/{symbol}.csv` → [(epoch, rate)]，升序，进程内缓存。

    读不到/为空 ⇒ 返回空列表（**不抛**）：是否可用由 `funding_crowding` 按覆盖率判定，
    这样「缓存 miss」与「文件不存在」不会在缓存层就炸掉。
    """
    if symbol in _FUNDING_CACHE:
        return _FUNDING_CACHE[symbol]
    import csv as _csv
    out: List[Tuple[int, float]] = []
    try:
        path = os.path.join(_funding_dir(), "%s.csv" % symbol)
        with open(path, encoding="utf-8") as fh:
            for row in _csv.DictReader(fh):
                t = _epoch_of(row.get("ts"))
                raw = row.get("funding_rate")
                if t is None or raw in (None, ""):
                    continue
                try:
                    out.append((t, float(raw)))
                except (TypeError, ValueError):
                    continue
    except OSError:
        out = []
    out.sort()
    _FUNDING_CACHE[symbol] = out
    return out


def funding_crowding(closes, params=None, rows=None):
    """资金费率拥挤度：逐 bar 的**严格滞后**真实资金费率（前向填充）。

    参数：
      `lag_periods` (int, 默认 1)：额外滞后的 8h 结算周期数。1 = 最保守。

    诚实失败（D-015 同款）：覆盖率 < 90% ⇒ raise ValueError 并带可诊断信息，
    **绝不**用 0 静默补齐（0 是一个真实的中性费率值，冒充缺失会让因子看起来"正常"）。
    """
    n = len(closes or [])
    if not n:
        return []
    p = dict(params or {})
    sym = str(p.get("_symbol") or "").strip().upper()
    if not sym:
        raise ValueError(
            "funding_crowding 拿不到标的：params._symbol 为空。"
            "K 线 rows 里没有 symbol 键（实测行键 close/high/low/open/taker_buy/ts/volume），"
            "故必须由调用方以 _symbol 注入 —— 缺失即诚实失败，不猜标的")
    series = _load_funding_series(sym)
    if not series:
        raise ValueError(
            "funding_crowding: 无 %s 的资金费率历史（%s/%s.csv）——"
            "拒绝以 0 伪造（D-015：宁可缺数据不可造数据）" % (sym, _funding_dir(), sym))
    try:
        lag = max(1, int(p.get("lag_periods", 1)))
    except (TypeError, ValueError):
        lag = 1
    fts = [t for t, _ in series]
    rates = [r for _, r in series]
    cutoff_span = lag * _FUNDING_PERIOD_S
    out: List[float] = []
    covered = 0
    for r in (rows or []):
        t = _epoch_of(r.get("ts")) if isinstance(r, dict) else None
        if t is None:
            out.append(0.0)
            continue
        hi = t - cutoff_span                       # ★严格早于 t - lag 个周期
        import bisect as _bi
        j = _bi.bisect_right(fts, hi) - 1
        if j < 0:
            out.append(0.0)                        # 窗口起点之前无数据（warmup）
            continue
        out.append(float(rates[j]))
        covered += 1
    if not rows:
        raise ValueError("funding_crowding 需要 rows 取 bar 时间轴（params 含 _symbol 也不够）")
    if covered < 0.9 * n:
        raise ValueError(
            "funding_crowding: %s 的资金费率只覆盖 %d/%d 根 bar（%.1f%% < 90%%）"
            "——拒绝用 0 补齐（D-015）。请先跑 data.get_funding('%s') 补历史。"
            % (sym, covered, n, 100.0 * covered / max(1, n), sym))
    return out


def funding_momentum(closes, params=None, rows=None):
    """Strictly causal 8h funding-rate momentum: mean(last fast_periods) - mean(last slow_periods).

    Only settlements with ts <= bar_ts are visible at each bar.
    Fail-closed (D-015): missing _symbol, missing CSV, missing rows, or <90% coverage raises ValueError.
    """
    n = len(closes or [])
    if not n:
        return []
    p = dict(params or {})
    sym = str(p.get("_symbol") or "").strip().upper()
    if not sym:
        raise ValueError(
            "funding_momentum 拿不到标的：params._symbol 为空。"
            "必须由调用方以 _symbol 注入——缺失即诚实失败，不猜标的")
    if not rows:
        raise ValueError("funding_momentum 需要 rows 取 bar 时间轴（params 含 _symbol 也不够）")
    series = _load_funding_series(sym)
    if not series:
        raise ValueError(
            "funding_momentum: 无 %s 的资金费率历史（%s/%s.csv）——"
            "拒绝以 0 伪造（D-015：宁可缺数据不可造数据）" % (sym, _funding_dir(), sym))
    try:
        fast = max(1, int(p.get("fast_periods", 3)))
    except (TypeError, ValueError):
        fast = 3
    try:
        slow = max(2, int(p.get("slow_periods", 12)))
    except (TypeError, ValueError):
        slow = 12
    if fast >= slow:
        fast = max(1, slow - 1)
        if fast >= slow:
            slow = fast + 1

    import bisect as _bi
    fts = [t for t, _ in series]
    rates = [r for _, r in series]
    pref = [0.0] * (len(rates) + 1)
    for idx_r, r_val in enumerate(rates):
        pref[idx_r + 1] = pref[idx_r] + float(r_val)

    out: List[float] = []
    covered = 0
    for r in rows[:n]:
        t = _epoch_of(r.get("ts")) if isinstance(r, dict) else None
        if t is None:
            out.append(0.0)
            continue
        cnt = _bi.bisect_right(fts, t)
        if cnt <= 0:
            out.append(0.0)
            continue
        covered += 1
        if cnt < 2:
            out.append(0.0)
            continue
        k_fast = min(fast, cnt)
        k_slow = min(slow, cnt)
        m_fast = (pref[cnt] - pref[cnt - k_fast]) / k_fast
        m_slow = (pref[cnt] - pref[cnt - k_slow]) / k_slow
        out.append(float(m_fast - m_slow))
    if len(out) < n:
        out.extend([0.0] * (n - len(out)))
    if covered < 0.9 * n:
        raise ValueError(
            "funding_momentum: %s 的资金费率只覆盖 %d/%d 根 bar（%.1f%% < 90%%）"
            "——拒绝用 0 补齐（D-015）。"
            % (sym, covered, n, 100.0 * covered / max(1, n)))
    return out


def session_open_drift(closes, params=None, rows=None):
    """Strictly causal UTC session-open drift normalized by rolling return volatility.

    Active only inside [session_utc, (session_utc + window_hours) % 24) (midnight wrap safe);
    outputs 0.0 outside the session window or during warmup (i < lookback).
    Works across all symbols (Crypto + TradFi) with zero external file dependency.
    """
    n = len(closes or [])
    if not n:
        return []
    if not rows:
        raise ValueError("session_open_drift 需要 rows 取 bar 时间轴 ts")
    p = dict(params or {})
    try:
        session_utc = max(0, min(23, int(p.get("session_utc", 13))))
    except (TypeError, ValueError):
        session_utc = 13
    try:
        window_hours = max(1, min(6, int(p.get("window_hours", 3))))
    except (TypeError, ValueError):
        window_hours = 3
    try:
        lookback = max(3, min(24, int(p.get("lookback", 6))))
    except (TypeError, ValueError):
        lookback = 6

    vol_win = max(lookback, 24)
    rets = [0.0] * n
    win_sum = 0.0
    win_sq = 0.0
    cnt = 0
    out = [0.0] * n

    for i in range(n):
        c_i = float(closes[i])
        if i >= 1:
            c_prev = float(closes[i - 1])
            r_i = (c_i / c_prev - 1.0) if c_prev > 0 else 0.0
            rets[i] = r_i
            win_sum += r_i
            win_sq += r_i * r_i
            cnt += 1
            if cnt > vol_win:
                old_r = rets[i - vol_win]
                win_sum -= old_r
                win_sq -= old_r * old_r
                cnt = vol_win

        if i < lookback or i >= len(rows) or not isinstance(rows[i], dict):
            continue
        hour = _utc_hour_of(rows[i].get("ts"))
        if hour is None or ((hour - session_utc) % 24) >= window_hours:
            continue
        c_lb = float(closes[i - lookback])
        if c_lb <= 0:
            continue
        drift = c_i / c_lb - 1.0
        if cnt >= 2:
            m_r = win_sum / cnt
            var_r = max(0.0, win_sq / cnt - m_r * m_r)
            scale = math.sqrt(var_r) * math.sqrt(lookback)
            if scale > 1e-8:
                out[i] = max(-10.0, min(10.0, drift / scale))
    return out


def _infer_tf_from_rows(rows: Sequence[Dict[str, Any]], default: str = "1h") -> str:
    """Infer timeframe causally from the first <=32 consecutive bar timestamp diffs."""
    if not rows or len(rows) < 2:
        return default
    diffs: List[int] = []
    prev_t = _epoch_of(rows[0].get("ts")) if isinstance(rows[0], dict) else None
    for r in rows[1:min(len(rows), 32)]:
        cur_t = _epoch_of(r.get("ts")) if isinstance(r, dict) else None
        if prev_t is not None and cur_t is not None and cur_t > prev_t:
            diffs.append(cur_t - prev_t)
        if cur_t is not None:
            prev_t = cur_t
    if not diffs:
        return default
    diffs.sort()
    med = diffs[len(diffs) // 2]
    best_tf = default
    best_dist = float("inf")
    for tf_name, tf_sec in _TF_SECONDS:
        dist = abs(med - tf_sec)
        if dist < best_dist:
            best_dist = dist
            best_tf = tf_name
    return best_tf


def _parse_btc_rows(raw_rows: Sequence[Dict[str, Any]]) -> List[Tuple[int, float]]:
    out: List[Tuple[int, float]] = []
    for row in raw_rows or ():
        if not isinstance(row, dict):
            continue
        t = _epoch_of(row.get("ts"))
        c_raw = row.get("close")
        if t is None or c_raw in (None, ""):
            continue
        try:
            c = float(c_raw)
        except (TypeError, ValueError):
            continue
        if c > 0 and math.isfinite(c):
            out.append((t, c))
    out.sort(key=lambda x: x[0])
    return out


def _load_btc_series(tf: str) -> List[Tuple[int, float]]:
    """Load cached BTCUSDT bars from local crypto_perp/{tf}/BTCUSDT.csv (zero network)."""
    base_dir = _crypto_perp_dir()
    ckey = (base_dir, tf)
    if ckey in _BTC_SERIES_CACHE:
        return _BTC_SERIES_CACHE[ckey]
    import csv as _csv
    out: List[Tuple[int, float]] = []
    try:
        path = os.path.join(base_dir, tf, "BTCUSDT.csv")
        with open(path, encoding="utf-8") as fh:
            out = _parse_btc_rows(list(_csv.DictReader(fh)))
    except OSError:
        out = []
    _BTC_SERIES_CACHE[ckey] = out
    return out


def btc_lead_lag(closes, params=None, rows=None):
    """Strictly causal cross-asset BTC lead-lag spread: lagged BTC return minus target return.

    Returns [0.0] * len(closes) cleanly if symbol is BTCUSDT, BTC cache is missing,
    or causal timestamp coverage < 80% (never crashes multi-symbol scans).
    """
    n = len(closes or [])
    if not n:
        return []
    p = dict(params or {})
    sym = str(p.get("_symbol") or "").strip().upper()
    if sym == "BTCUSDT" or not rows:
        return [0.0] * n
    try:
        lookback = max(2, min(24, int(p.get("lookback", 6))))
    except (TypeError, ValueError):
        lookback = 6
    try:
        lag_bars = max(1, min(6, int(p.get("lag_bars", 1))))
    except (TypeError, ValueError):
        lag_bars = 1

    tf_raw = str(p.get("_tf") or "").strip().lower()
    valid_tfs = {name for name, _ in _TF_SECONDS}
    tf = tf_raw if tf_raw in valid_tfs else _infer_tf_from_rows(rows, default="1h")

    if p.get("_btc_rows") is not None:
        btc_series = _parse_btc_rows(p.get("_btc_rows"))
    else:
        btc_series = _load_btc_series(tf)
    if not btc_series:
        return [0.0] * n

    import bisect as _bi
    btc_ts = [t for t, _ in btc_series]
    btc_cl = [c for _, c in btc_series]
    tf_sec = dict(_TF_SECONDS).get(tf, 3600)
    max_stale_s = max(tf_sec * 4, 3600)
    out = [0.0] * n
    covered = 0

    for i in range(min(n, len(rows))):
        r = rows[i]
        t_i = _epoch_of(r.get("ts")) if isinstance(r, dict) else None
        if t_i is None:
            continue
        k = _bi.bisect_right(btc_ts, t_i) - 1
        if k < 0 or (t_i - btc_ts[k]) > max_stale_s:
            continue
        covered += 1
        idx_hi = k - lag_bars
        idx_lo = k - lag_bars - lookback
        if i >= lookback and idx_lo >= 0:
            btc_lo = btc_cl[idx_lo]
            asset_lo = float(closes[i - lookback])
            if btc_lo > 0 and asset_lo > 0:
                btc_ret = btc_cl[idx_hi] / btc_lo - 1.0
                asset_ret = float(closes[i]) / asset_lo - 1.0
                out[i] = btc_ret - asset_ret
    if covered < 0.8 * n:
        return [0.0] * n
    return out


def _load_ref_series(symbol: str, tf: str) -> List[Tuple[int, float]]:
    """Load cached reference asset bars from local crypto_perp/{tf}/{symbol}.csv (zero network)."""
    sym = str(symbol or "").strip().upper()
    if not sym:
        return []
    base_dir = _crypto_perp_dir()
    ckey = (base_dir, tf, sym)
    if ckey in _REF_SERIES_CACHE:
        return _REF_SERIES_CACHE[ckey]
    import csv as _csv
    out: List[Tuple[int, float]] = []
    try:
        path = os.path.join(base_dir, tf, f"{sym}.csv")
        with open(path, encoding="utf-8") as fh:
            out = _parse_btc_rows(list(_csv.DictReader(fh)))
    except OSError:
        out = []
    _REF_SERIES_CACHE[ckey] = out
    return out


def pair_spread_zscore(closes, params=None, rows=None):
    """Strictly causal rolling z-score of log(close_sym / close_ref) over `lookback` bars.

    Gracefully returns [0.0] * n if sym == ref_sym, ref cache missing, or coverage < 80%.
    """
    n = len(closes or [])
    if not n:
        return []
    p = dict(params or {})
    sym = str(p.get("_symbol") or "").strip().upper()
    ref_sym = str(p.get("_ref_symbol") or _PAIR_BENCHMARKS.get(sym, "BTCUSDT")).strip().upper()
    if not rows or (sym and sym == ref_sym):
        return [0.0] * n
    try:
        lookback = max(3, min(240, int(p.get("lookback", 24))))
    except (TypeError, ValueError):
        lookback = 24

    tf_raw = str(p.get("_tf") or "").strip().lower()
    valid_tfs = {name for name, _ in _TF_SECONDS}
    tf = tf_raw if tf_raw in valid_tfs else _infer_tf_from_rows(rows, default="1h")

    if p.get("_ref_rows") is not None:
        ref_series = _parse_btc_rows(p.get("_ref_rows"))
    else:
        ref_series = _load_ref_series(ref_sym, tf)
    if not ref_series:
        return [0.0] * n

    import bisect as _bi
    ref_ts = [t for t, _ in ref_series]
    ref_cl = [c for _, c in ref_series]
    tf_sec = dict(_TF_SECONDS).get(tf, 3600)
    max_stale_s = max(tf_sec * 4, 3600)

    out = [0.0] * n
    spreads: List[Optional[float]] = [None] * n
    win_sum = 0.0
    win_sq = 0.0
    win_cnt = 0
    covered = 0
    min_cnt = max(3, lookback // 2)

    for i in range(min(n, len(rows))):
        r = rows[i]
        t_i = _epoch_of(r.get("ts")) if isinstance(r, dict) else None
        c_i = float(closes[i])
        sp: Optional[float] = None
        if t_i is not None and c_i > 0:
            k = _bi.bisect_right(ref_ts, t_i) - 1
            if k >= 0 and (t_i - ref_ts[k]) <= max_stale_s and ref_cl[k] > 0:
                sp = math.log(c_i / ref_cl[k])
                covered += 1

        spreads[i] = sp
        if sp is not None:
            win_sum += sp
            win_sq += sp * sp
            win_cnt += 1
        if i >= lookback:
            old_sp = spreads[i - lookback]
            if old_sp is not None:
                win_sum -= old_sp
                win_sq -= old_sp * old_sp
                win_cnt -= 1

        if sp is not None and i >= lookback - 1 and win_cnt >= min_cnt:
            m = win_sum / win_cnt
            var = max(0.0, win_sq / win_cnt - m * m)
            std = math.sqrt(var)
            if std > 1e-8:
                out[i] = max(-10.0, min(10.0, (sp - m) / std))

    if covered < 0.8 * n:
        return [0.0] * n
    return out


def _parse_flow_rows(raw_rows: Sequence[Dict[str, Any]], kind: str = "oi") -> List[Tuple[int, float]]:
    out: List[Tuple[int, float]] = []
    keys = ("oi", "sumOpenInterest", "open_interest", "oi_value") if kind == "oi" else (kind,)
    for row in raw_rows or ():
        if not isinstance(row, dict):
            continue
        t = _epoch_of(row.get("ts"))
        if t is None:
            continue
        raw_v = None
        for k in keys:
            if row.get(k) not in (None, ""):
                raw_v = row.get(k)
                break
        if raw_v is None:
            continue
        try:
            v = float(raw_v)
        except (TypeError, ValueError):
            continue
        if v > 0 and math.isfinite(v):
            out.append((t, v))
    out.sort(key=lambda x: x[0])
    return out


def _load_flow_series(symbol: str, kind: str = "oi", tf: str = "1h") -> List[Tuple[int, float]]:
    """Load cached flow series from local data/flow/{kind}/{tf}/{symbol}.csv (zero network)."""
    sym = str(symbol or "").strip().upper()
    if not sym:
        return []
    base_dir = _flow_dir()
    ckey = (base_dir, kind, tf, sym)
    if ckey in _FLOW_SERIES_CACHE:
        return _FLOW_SERIES_CACHE[ckey]
    import csv as _csv
    out: List[Tuple[int, float]] = []
    try:
        path = os.path.join(base_dir, kind, tf, f"{sym}.csv")
        with open(path, encoding="utf-8") as fh:
            out = _parse_flow_rows(list(_csv.DictReader(fh)), kind=kind)
    except OSError:
        out = []
    _FLOW_SERIES_CACHE[ckey] = out
    return out


_FLOW_DEGRADED_WARNED: set = set()


def _warn_flow_degraded(name: str, sym: str, tf: str, out, n: int, covered: int) -> None:
    """D-146：外部数据缺失/覆盖不足时可见降级；按 (因子, symbol, tf) 去重只告警一次。"""
    key = (name, sym, tf)
    if key in _FLOW_DEGRADED_WARNED:
        return
    _FLOW_DEGRADED_WARNED.add(key)
    nz = sum(1 for v in out if v != 0.0)
    log.warning("[FACTOR-DEGRADED] %s symbol=%s tf=%s 数据覆盖 %d/%d bar，非零覆盖率 %.2f%%"
                "（覆盖段外输出 0）", name, sym or "<injected>", tf, covered, n,
                100.0 * nz / max(1, n))


def oi_price_divergence(closes, params=None, rows=None):
    """Strictly causal price-return minus OI-return divergence: price_ret - oi_ret.

    缺 _symbol 且无 _oi_rows ⇒ raise ValueError（D-015/D-146 fail-closed）。
    有 symbol 但数据缺失/覆盖不足 ⇒ 覆盖段外输出 0，并 [FACTOR-DEGRADED] 告警一次。
    """
    n = len(closes or [])
    if not n:
        return []
    p = dict(params or {})
    sym = str(p.get("_symbol") or "").strip().upper()
    if not sym and p.get("_oi_rows") is None:
        raise ValueError(
            "oi_price_divergence 拿不到标的：params._symbol 为空且无 _oi_rows 注入——"
            "缺失即诚实失败，不猜标的（D-015/D-146）")
    if not rows:
        raise ValueError("oi_price_divergence 需要 rows 取 bar 时间轴")
    try:
        lookback = max(2, min(120, int(p.get("lookback", 12))))
    except (TypeError, ValueError):
        lookback = 12

    tf_raw = str(p.get("_tf") or "").strip().lower()
    valid_tfs = {name for name, _ in _TF_SECONDS}
    tf = tf_raw if tf_raw in valid_tfs else _infer_tf_from_rows(rows, default="1h")

    if p.get("_oi_rows") is not None:
        oi_series = _parse_flow_rows(p.get("_oi_rows"), kind="oi")
    elif sym:
        oi_series = _load_flow_series(sym, "oi", tf)
    else:
        oi_series = []
    if not oi_series:
        _warn_flow_degraded("oi_price_divergence", sym, tf, [], n, 0)
        return [0.0] * n

    import bisect as _bi
    oi_ts = [t for t, _ in oi_series]
    oi_vals = [v for _, v in oi_series]
    tf_sec = dict(_TF_SECONDS).get(tf, 3600)
    max_stale_s = max(tf_sec * 4, 3600)

    out = [0.0] * n
    covered = 0
    for i in range(min(n, len(rows))):
        r = rows[i]
        t_i = _epoch_of(r.get("ts")) if isinstance(r, dict) else None
        if t_i is None:
            continue
        k = _bi.bisect_right(oi_ts, t_i) - 1
        if k < 0 or (t_i - oi_ts[k]) > max_stale_s:
            continue
        covered += 1
        if i >= lookback:
            r_prev = rows[i - lookback]
            t_prev = _epoch_of(r_prev.get("ts")) if isinstance(r_prev, dict) else None
            if t_prev is None:
                continue
            k_prev = _bi.bisect_right(oi_ts, t_prev) - 1
            c_now = float(closes[i])
            c_prev = float(closes[i - lookback])
            if k_prev >= 0 and oi_vals[k_prev] > 0 and c_now > 0 and c_prev > 0:
                price_ret = c_now / c_prev - 1.0
                oi_ret = oi_vals[k] / oi_vals[k_prev] - 1.0
                diff = price_ret - oi_ret
                if math.isfinite(diff):
                    out[i] = max(-10.0, min(10.0, diff))

    # D-146：旧实现 `covered < 0.5*n ⇒ 全 0` 是根因——OI 只有 ~30 天、回测窗口数年，
    # 覆盖率永远 <50% ⇒ 覆盖段内的真实信号也被整体抹零（VPS 实测非零率 0.0%）。
    # 现改为：覆盖段输出真实值，覆盖段外为 0，并可见告警（AGENTS.md「降级必须可见」）。
    if covered < n:
        _warn_flow_degraded("oi_price_divergence", sym, tf, out, n, covered)
    return out


def _parse_basis_rows(raw_rows: Sequence[Dict[str, Any]]) -> List[Tuple[int, float]]:
    out: List[Tuple[int, float]] = []
    for row in raw_rows or ():
        if not isinstance(row, dict):
            continue
        t = _epoch_of(row.get("ts"))
        raw_v = row.get("basis_pct")
        if t is None or raw_v in (None, ""):
            continue
        try:
            v = float(raw_v)
        except (TypeError, ValueError):
            continue
        if math.isfinite(v):
            out.append((t, v))
    out.sort(key=lambda x: x[0])
    return out


def _load_basis_series(symbol: str) -> List[Tuple[int, float]]:
    """Load cached basis series from local data/basis/4h/{symbol}.csv (zero network)."""
    sym = str(symbol or "").strip().upper()
    if not sym:
        return []
    base_dir = _basis_dir()
    ckey = (base_dir, sym)
    if ckey in _BASIS_SERIES_CACHE:
        return _BASIS_SERIES_CACHE[ckey]
    import csv as _csv
    out: List[Tuple[int, float]] = []
    try:
        path = os.path.join(base_dir, f"{sym}.csv")
        with open(path, encoding="utf-8") as fh:
            out = _parse_basis_rows(list(_csv.DictReader(fh)))
    except OSError:
        out = []
    _BASIS_SERIES_CACHE[ckey] = out
    return out


def basis_mean_reversion(closes, params=None, rows=None):
    """Strictly causal rolling z-score of `basis_pct` over `lookback` causal observations.

    缺 _symbol 且无 _basis_rows ⇒ raise ValueError（D-015/D-146 fail-closed）。
    有 symbol 但数据缺失/覆盖不足 ⇒ 覆盖段外输出 0，并 [FACTOR-DEGRADED] 告警一次。
    """
    n = len(closes or [])
    if not n:
        return []
    p = dict(params or {})
    sym = str(p.get("_symbol") or "").strip().upper()
    if not sym and p.get("_basis_rows") is None:
        raise ValueError(
            "basis_mean_reversion 拿不到标的：params._symbol 为空且无 _basis_rows 注入——"
            "缺失即诚实失败，不猜标的（D-015/D-146）")
    if not rows:
        raise ValueError("basis_mean_reversion 需要 rows 取 bar 时间轴")
    try:
        lookback = max(3, min(120, int(p.get("lookback", 12))))
    except (TypeError, ValueError):
        lookback = 12

    tf_raw = str(p.get("_tf") or "").strip().lower()
    valid_tfs = {name for name, _ in _TF_SECONDS}
    tf = tf_raw if tf_raw in valid_tfs else _infer_tf_from_rows(rows, default="4h")

    if p.get("_basis_rows") is not None:
        basis_series = _parse_basis_rows(p.get("_basis_rows"))
    elif sym:
        basis_series = _load_basis_series(sym)
    else:
        basis_series = []
    if not basis_series:
        _warn_flow_degraded("basis_mean_reversion", sym, tf, [], n, 0)
        return [0.0] * n

    import bisect as _bi
    basis_ts = [t for t, _ in basis_series]
    basis_vals = [v for _, v in basis_series]
    m_len = len(basis_vals)
    pref_sum = [0.0] * (m_len + 1)
    pref_sq = [0.0] * (m_len + 1)
    for idx_b, bv in enumerate(basis_vals):
        pref_sum[idx_b + 1] = pref_sum[idx_b] + bv
        pref_sq[idx_b + 1] = pref_sq[idx_b] + bv * bv

    tf_sec = dict(_TF_SECONDS).get(tf, 14400)
    max_stale_s = max(4 * 14400, tf_sec * 4)
    min_cnt = min(lookback, max(3, lookback // 2))

    out = [0.0] * n
    covered = 0
    for i in range(min(n, len(rows))):
        r = rows[i]
        t_i = _epoch_of(r.get("ts")) if isinstance(r, dict) else None
        if t_i is None:
            continue
        k = _bi.bisect_right(basis_ts, t_i) - 1
        if k < 0 or (t_i - basis_ts[k]) > max_stale_s:
            continue
        covered += 1
        cnt = min(lookback, k + 1)
        if cnt >= min_cnt:
            lo_idx = k + 1 - cnt
            s = pref_sum[k + 1] - pref_sum[lo_idx]
            sq = pref_sq[k + 1] - pref_sq[lo_idx]
            m = s / cnt
            var = max(0.0, sq / cnt - m * m)
            std = math.sqrt(var)
            if std > 1e-8:
                z = (basis_vals[k] - m) / std
                out[i] = max(-10.0, min(10.0, z))

    if covered < n:
        _warn_flow_degraded("basis_mean_reversion", sym, tf, out, n, covered)
    return out


def flow_factor_coverage(name: str, rows, params=None) -> float:
    """诊断用（D-146）：返回 oi_price_divergence / basis_mean_reversion 非零输出 bar 占比。"""
    fn = {"oi_price_divergence": oi_price_divergence,
          "basis_mean_reversion": basis_mean_reversion}.get(name)
    if fn is None:
        raise ValueError("flow_factor_coverage: 不支持的因子 %r" % (name,))
    rows = list(rows or [])
    if not rows:
        return 0.0
    closes = [r.get("close") if isinstance(r, dict) else None for r in rows]
    out = fn(closes, params, rows=rows)
    return sum(1 for v in out if v != 0.0) / float(len(out)) if out else 0.0


_BUILTIN_FACTORS: Dict[str, Callable[..., Any]] = {
    "funding_crowding": funding_crowding,
    "funding_momentum": funding_momentum,
    "session_open_drift": session_open_drift,
    "btc_lead_lag": btc_lead_lag,
    "pair_spread_zscore": pair_spread_zscore,
    "oi_price_divergence": oi_price_divergence,
    "basis_mean_reversion": basis_mean_reversion,
}


# ==============================================================================
# 1. Causal Rolling Statistical Operators (Strict Zero Lookahead)
# ==============================================================================

def rolling_zscore(vals: Sequence[float], window: int = 20) -> List[float]:
    """Computes rolling z-score using strictly past observations up to index i.
    
    Z_t = (x_t - mean_{t-w+1..t}) / std_{t-w+1..t}
    Winsorized at [-3.0, 3.0] to prevent extreme outlier explosion.
    Returns 0.0 for warmup bars (i < 2) or zero-variance slices.
    
    O(N) incremental algorithm: maintains running sum and sum-of-squares
    instead of O(N*window) recomputation per bar.
    """
    n = len(vals)
    zscores = [0.0] * n
    if n < 2 or window <= 1:
        return zscores

    w = min(window, n)
    win_sum = 0.0
    win_sq = 0.0
    cnt = 0

    for i in range(n):
        v = float(vals[i])
        win_sum += v
        win_sq += v * v
        cnt += 1
        if cnt > w:
            old = float(vals[i - w])
            win_sum -= old
            win_sq -= old * old
            cnt = w
        if i < 2:
            continue
        if cnt >= 2:
            m = win_sum / cnt
            var = win_sq / cnt - m * m
            std = math.sqrt(max(0.0, var))
            if std > 1e-8:
                z = (v - m) / std
                zscores[i] = max(-3.0, min(3.0, z))
    return zscores


def rolling_rank(vals: Sequence[float], window: int = 20) -> List[float]:
    """Computes rolling percentile rank of x_t in past window [t-w+1..t] in [0.0, 1.0].
    
    Uses pure Python fractional ranking with tied rank averaging.
    O(N*window) — no closed-form incremental formula exists for rank.
    """
    n = len(vals)
    ranks = [0.5] * n
    if n < 2 or window <= 1:
        return ranks

    for i in range(n):
        if i < 1:
            ranks[i] = 0.5
            continue
        start_idx = max(0, i - window + 1)
        sub = vals[start_idx : i + 1]
        cnt = len(sub)
        curr = vals[i]
        less = sum(1 for x in sub if x < curr)
        equal = sum(1 for x in sub if abs(x - curr) < 1e-12)
        rank = (less + 0.5 * equal) / cnt
        ranks[i] = max(0.0, min(1.0, rank))
    return ranks


# ==============================================================================
# 1b. Family-shared primitives (D-091)
# ==============================================================================
# 为什么要抽成「全族共用」的原语：族之间的差异**只**允许发生在「原始信号怎么算」
# 这一步。权重归一 / 方向归一 / 对称阈值 / 方向模式 / 状态门 / 风控 / D-026 持仓，
# 若每个假设族各写一份，就会有 N 份规则，族间对比随即失效（判据只能有一份实现）。

def _l1_normalize(weights: Sequence[float], k: int) -> List[float]:
    """权重 L1 归一（Σ|w_i| == 1.0）；零和时退化为等权。**所有假设族共用**。"""
    w_sum = sum(abs(float(w)) for w in weights)
    if w_sum > 1e-8:
        return [abs(float(w)) / w_sum for w in weights]
    return [1.0 / k] * k


def _sanitize_directions(directions: Sequence[int]) -> List[int]:
    """方向归一为 ±1（0 归正）。**所有假设族共用**。"""
    return [1 if int(d) >= 0 else -1 for d in directions]


def _signals_from_scores(scores: Sequence[float], threshold: float) -> List[int]:
    """复合分 → 对称阈值信号：≥ θ 给 +1，≤ −θ 给 −1，之间为 0。**所有假设族共用**。

    ⚠️ **tie-break 契约（D-130，2026-11-03 定死；本条只定契约，不改行为）**
    比较是**闭区间含等号**：`s == θ` 给 **+1**、`s == −θ` 给 **−1**。
    这不是随手写的：因子是离散 {−1,0,1}，z 因此高度量子化，实测 **249/8000 根 raw 精确等于 ±θ**
    （3.1%）；这些 bar 上任何 1e-16 级的浮点尾数差都会翻向，并经 D-026 前向填充放大成整段持仓差
    （实测 54/8000 bar 不等、ΔSharpe≈0.22）。
    ⇒ **本函数是"信号面唯一的比较点"，任何重构（numpy 向量化、换求和顺序）都必须保持
    `>= / <=` 的含等号语义**，否则等于改了搜索面 = 门禁基线迁移（须独立回归）。
    契约由 `tests/test_d130_tie_break_contract.py` 机械锁死。
    """
    out: List[int] = []
    for s in scores:
        if s >= threshold:
            out.append(1)
        elif s <= -threshold:
            out.append(-1)
        else:
            out.append(0)
    return out


# ==============================================================================
# 2. Multi-Factor Synthesizers
# ==============================================================================

def synthesize_continuous_score(
    factor_matrix: Sequence[Sequence[float]],
    weights: Sequence[float],
    directions: Sequence[int],
    threshold: float = 0.5,
    z_window: int = 20,
    norm_matrix: Optional[Sequence[Sequence[float]]] = None,
) -> Tuple[List[float], List[int]]:
    """Synthesizes multiple continuous factor series into composite scores and discrete signals.

    Composite Score: S_t = sum_i (w_i * d_i * z_{i, t})
    Signal_t = +1 if S_t >= threshold else (-1 if S_t <= -threshold else 0)

    Weights are strictly L1-normalized (sum |w_i| == 1.0).

    `norm_matrix`（v5.0 §2.5.2）：调用方已算好/已缓存的 rolling_zscore 矩阵。
    传入时**逐字复用**，不传时按原式现算——公式与求和顺序均不变（D-130 tie-break 契约）。
    """
    if not factor_matrix or not factor_matrix[0]:
        return [], []

    n_bars = len(factor_matrix[0])
    k_factors = len(factor_matrix)

    # L1 weight normalization / direction sanitation / symmetric thresholding
    # —— 三步**所有多因子假设族共用**（D-091，见 `1b` 节原语）。
    norm_weights = _l1_normalize(weights, k_factors)
    norm_dirs = _sanitize_directions(directions)

    # Compute causal rolling z-scores
    z_matrix = (list(norm_matrix) if norm_matrix is not None and len(norm_matrix) == k_factors
                else [rolling_zscore(series, window=z_window) for series in factor_matrix])

    # ⚠️ 阈值判定必须用**未取整**的分数，对外只暴露 round 后的 ——
    #    否则 score=0.49999 会在 round 后越过 0.5 阈值而多出一笔交易（行为回归）。
    raw_scores = [sum(norm_weights[i] * norm_dirs[i] * z_matrix[i][t] for i in range(k_factors))
                  for t in range(n_bars)]
    composite_scores = [round(s, 4) for s in raw_scores]
    return composite_scores, _signals_from_scores(raw_scores, threshold)


def synthesize_discrete_voting(
    signal_matrix: Sequence[Sequence[int]],
    weights: Sequence[float],
    quorum: float = 0.6,
) -> List[int]:
    """Synthesizes discrete signals {-1, 0, 1} via weighted consensus voting.
    
    Vote Tally: V_t = sum_i (w_i * s_{i, t})
    Signal_t = +1 if V_t >= quorum else (-1 if V_t <= -quorum else 0)
    """
    if not signal_matrix or not signal_matrix[0]:
        return []
    
    n_bars = len(signal_matrix[0])
    k_signals = len(signal_matrix)
    
    w_sum = sum(abs(float(w)) for w in weights)
    if w_sum > 1e-8:
        norm_weights = [abs(float(w)) / w_sum for w in weights]
    else:
        norm_weights = [1.0 / k_signals] * k_signals

    out_signals = [0] * n_bars
    for t in range(n_bars):
        v_t = sum(norm_weights[i] * int(signal_matrix[i][t]) for i in range(k_signals))
        if v_t >= quorum:
            out_signals[t] = 1
        elif v_t <= -quorum:
            out_signals[t] = -1
        else:
            out_signals[t] = 0
    return out_signals


# ==============================================================================
# 3. Market Regime & State Classifier
# ==============================================================================

def classify_market_states(
    closes: Sequence[float],
    er_win: int = 48,
    vol_win: int = 96,
) -> List[Optional[str]]:
    """Classifies market regime into 4 states (strictly causal, zero lookahead):
    - trend_up: High Efficiency Ratio (ER >= 0.42) and upward direction
    - trend_down: High Efficiency Ratio (ER >= 0.42) and downward direction
    - vol_expand: Low ER and high historical volatility quantile (q >= 0.70)
    - vol_squeeze: Low volatility quantile (compression regime)

    O(N) incremental: sorted buffer + bisect replaces per-bar sorted(window).
    """
    import bisect as _bisect
    n = len(closes)
    out: List[Optional[str]] = [None] * n
    if n < 5:
        return out

    effective_er = min(er_win, max(4, n // 4))
    effective_vol = min(vol_win, max(8, n // 2))

    sq_sum = 0.0
    vol_hist: List[Optional[float]] = [None] * n
    for i in range(1, n):
        r = (closes[i] / closes[i - 1] - 1.0) if closes[i - 1] > 0 else 0.0
        sq_sum += r * r
        if i > effective_vol:
            r_out = (closes[i - effective_vol] / closes[i - effective_vol - 1] - 1.0) if closes[i - effective_vol - 1] > 0 else 0.0
            sq_sum -= r_out * r_out
        if i >= effective_vol and i - effective_vol >= 2:
            vol_hist[i] = math.sqrt(max(0.0, sq_sum) / effective_vol)

    path_sum = 0.0
    sorted_buf: List[float] = []  # 增量排序缓冲区（bisect 插入/删除，替代每 bar sorted()）
    buf_lo = -1  # 缓冲区左端对应的 vol_hist 索引
    buf_hi = -1  # 缓冲区右端（不含）对应的 vol_hist 索引

    for i in range(1, n):
        path_sum += abs(closes[i] - closes[i - 1])
        if i > effective_er:
            path_sum -= abs(closes[i - effective_er] - closes[i - effective_er - 1])
        if i < effective_er:
            out[i] = "trend_up" if closes[i] >= closes[i - 1] else "trend_down"
            continue

        vh = vol_hist[i]
        net = abs(closes[i] - closes[i - effective_er])
        er = (net / path_sum) if path_sum > 0 else 0.0

        if er >= 0.42:
            out[i] = "trend_up" if closes[i] >= closes[i - effective_er] else "trend_down"
        elif vh is not None:
            new_lo = max(effective_er, i - effective_vol)
            # 增量维护排序缓冲区：移除离开窗口的旧值，加入新值
            if buf_lo < 0:
                # 首次填充：一次性构建排序列表
                buf_lo = new_lo
                buf_hi = i
                sorted_buf = sorted(vol_hist[j] for j in range(buf_lo, buf_hi) if vol_hist[j] is not None)
            else:
                # 移除 [buf_lo, new_lo) 离开窗口的旧值
                for j in range(buf_lo, new_lo):
                    if vol_hist[j] is not None:
                        idx = _bisect.bisect_left(sorted_buf, vol_hist[j])
                        if idx < len(sorted_buf) and sorted_buf[idx] == vol_hist[j]:
                            sorted_buf.pop(idx)
                # 加入 [buf_hi, i) 新进入窗口的值
                for j in range(buf_hi, i):
                    if vol_hist[j] is not None:
                        _bisect.insort(sorted_buf, vol_hist[j])
                buf_lo = new_lo
                buf_hi = i

            if sorted_buf:
                q = _bisect.bisect_left(sorted_buf, vh) / len(sorted_buf)
                out[i] = "vol_expand" if q >= 0.70 else "vol_squeeze"
            else:
                out[i] = "vol_squeeze"
        else:
            out[i] = "vol_squeeze"

    return out


def apply_regime_gating(
    raw_signals: Sequence[int],
    states: Sequence[Optional[str]],
    active_gate: Optional[str] = None,
) -> List[int]:
    """Applies regime state gating: signal passes only if states[t] == active_gate."""
    if not active_gate or active_gate in ("all", "none", "None", ""):
        return list(raw_signals)
    return [sig if state == active_gate else 0 for sig, state in zip(raw_signals, states)]


# ==============================================================================
# 4. Risk Filtering
# ==============================================================================

def apply_risk_filters(
    signals: Sequence[int],
    closes: Sequence[float],
    highs: Optional[Sequence[float]] = None,
    lows: Optional[Sequence[float]] = None,
    volumes: Optional[Sequence[float]] = None,
    risk_filters: Optional[Dict[str, Any]] = None,
) -> List[int]:
    """Applies intrabar and volatility risk filters:
    - max_spread: (high - low) / close <= max_spread
    - min_vol / max_vol: rolling realized volatility in [min_vol, max_vol]
    - max_drawdown / dd_circuit_breaker: suppress signals under extreme rolling drawdown
    """
    if not risk_filters:
        return list(signals)
    
    n = len(signals)
    out = list(signals)
    max_spread = float(risk_filters.get("max_spread") or 0.0)
    min_vol = float(risk_filters.get("min_vol") or 0.0)
    max_vol = float(risk_filters.get("max_vol") or 0.0)
    max_dd = float(risk_filters.get("max_dd") or risk_filters.get("max_drawdown") or 0.0)

    # 1. Spread filter
    if max_spread > 0.0 and highs and lows:
        for i in range(n):
            if closes[i] > 0:
                spread = (highs[i] - lows[i]) / closes[i]
                if spread > max_spread:
                    out[i] = 0

    # 2. Volatility filter (O(N) incremental)
    if (min_vol > 0.0 or max_vol > 0.0) and n >= 10:
        vol_win = int(risk_filters.get("vol_window") or 20)
        vw = min(vol_win, n - 1)
        # Precompute all returns
        rets_all = [0.0] * n
        for k in range(1, n):
            if closes[k - 1] > 0:
                rets_all[k] = closes[k] / closes[k - 1] - 1.0
        # Incremental running sum/sq for returns in window [i-vw+1 .. i]
        win_sum = 0.0
        win_sq = 0.0
        cnt = 0
        for i in range(1, n):
            r = rets_all[i]
            win_sum += r
            win_sq += r * r
            cnt += 1
            if cnt > vw:
                old_r = rets_all[i - vw]
                win_sum -= old_r
                win_sq -= old_r * old_r
                cnt = vw
            if i >= vol_win and cnt >= 2:
                m = win_sum / cnt
                var = win_sq / cnt - m * m
                vol = math.sqrt(max(0.0, var))
                if min_vol > 0.0 and vol < min_vol:
                    out[i] = 0
                if max_vol > 0.0 and vol > max_vol:
                    out[i] = 0

    # 3. Drawdown circuit breaker
    if max_dd > 0.0 and n >= 20:
        dd_win = int(risk_filters.get("dd_window") or 50)
        for i in range(dd_win, n):
            sub = closes[i - dd_win : i + 1]
            peak = max(sub)
            if peak > 0:
                dd = (peak - closes[i]) / peak
                if dd > max_dd:
                    out[i] = 0

    return out


# ==============================================================================
# 5. Component Factor Loader & Signal Generation Engine
# ==============================================================================

def _load_factor_function(name: str) -> Optional[Callable[..., Any]]:
    """Loads factor function from built-in non-OHLCV factors, SIGNALS, or AST sandbox plugins."""
    if name in _BUILTIN_FACTORS:
        return _BUILTIN_FACTORS[name]
    try:
        import backtest_lib
        if name in backtest_lib.SIGNALS:
            return backtest_lib.SIGNALS[name]
    except Exception:
        pass

    try:
        import signal_sandbox
        # Try exact name, or with _v1 suffix
        if signal_sandbox.known(name):
            return signal_sandbox.load_signal(name)
        if signal_sandbox.known(f"{name}_v1"):
            return signal_sandbox.load_signal(f"{name}_v1")
    except Exception:
        pass

    return None


def get_factor_fn(name: str) -> Optional[Callable[..., Any]]:
    """Public alias for `_load_factor_function(name)`."""
    return _load_factor_function(name)


# ==============================================================================
# 因子存在性校验（T3 单一真源，2026-09-12）
# ==============================================================================
# 背景：生成层（strategy.py prompt）只硬编码 9 个因子名，LLM 视野被限死后开始
# 编造（实测：历史种群 4 条候选引用不存在的 taker_exhaustion_climax_v1 /
# taker_exhaustion_snapback_v1_v1，注册表 848 条中无此名）。
# 本模块提供**唯一**的存在性判据，供生成层硬门与 prompt 注入共同使用。
# 不变量：凡 factor_exists() 判真的名字，compute_factor_series() 必能加载成功。

def _canonical_factor_aliases(name: str) -> List[str]:
    """给出一个因子名的候选规范化别名（按优先级，**仅两种**）。

    实测反例（2026-09-12，推翻了初版假设）：
      - 127 个因子**真实地**以 `_v1_v1` 结尾（taker_exhaustion_fade_v1_v1）。
      - `X_v1` 与 `X_v1_v1` 是**不同**因子，可同时在册
        （taker_exhaustion_reversal_v1 vs taker_exhaustion_reversal_v1_v1）。
      所以"剥一层 _v1 后判等价"是错的 —— 会把一个真名硬掰成另一个真名。

    现行规则（严格两种）：
      1) 原名（第一优先，也是绝大多数命中路径）
      2) 补 `_v1` 后缀 —— 覆盖"作者漏写版本号"这一真实且无歧义的漂移
    刻意**不**做：剥后缀、模糊匹配、编辑距离。
    宁可判假（代价：一轮算力白跑）也不猜（代价：幻觉因子流入回测并固化成
    历史候选，污染证据链 —— 即 T2 回填失败的真因）。
    """
    out = [name]
    if not name.endswith("_v1"):
        out.append(name + "_v1")
    return out


# 明确排除：这些名字不是合法的组合组件（2026-09-12 逐个实测签名/传参路径后确定）
#   - "combo"：签名 (closes, p, rows=None, highs=None, lows=None, vols=None) 共 6 参。
#     compute_factor_series 的档位分派是 `co_args>=5 → fn(closes,highs,lows,volumes,f_params)`，
#     6 参正好落进该档位 → 形参 p 收到的是 highs（**list**）→ `p.get("gate")` 即
#     AttributeError: 'list' object has no attribute 'get'。唯一真正破坏
#     「判真即可加载」不变量的名字，必须排除。
#     （完整栈：factor_combo.py:623 fn(closes,highs,lows,volumes,f_params) → backtest_lib.py:434 p.get）
#   - 三个多因子族（factor_combo / factor_rank / factor_consensus）：签名 (closes, p)
#     可加载，但作为**组件**是语义自引用 —— 组件本身再触发一次族派发。实测
#     factor_combo 全参数路径下输出恒为全 0（非零计数=0），是无信息噪声。
#     D-003 的出线对象即多因子族，让任一族作自己的组件无意义。
#     ⇒ 排除集合由 `MULTIFACTOR_TEMPLATES` 派生，不写第二份字面量。
#
# 刻意**不**排除 sma_cross / ema_cross / rsi_reversion / bollinger_breakout /
# momentum：实测它们 argc==2，走 `fn(closes, f_params)` 档位，返回与 bar 数等长
# 的信号序列（momentum/sma_cross/ema_cross 实测唯一值 [-1,0,1]）。
# 它们作为 **多因子族的组件**使用不违反 D-003 —— D-003 禁止的是"单因子
# **独立出线**"（template 直接是 rsi_reversion），而 strategy._normalize 只接受
# `template in MULTIFACTOR_TEMPLATES`，单因子独立出线在生成层入口即被拒。
# （两次修正史：上一版把 5 个模板一并排除属**过度排除**；再上一版只并入注册表、
#   漏掉这 5 个属**遗漏**。判据锚定 `_load_factor_function` 的解析分支，不再凭推测。）
_NON_COMPONENT_NAMES = frozenset(("combo",)) | frozenset(MULTIFACTOR_TEMPLATES)


def known_factor_names() -> frozenset:
    """真实**组合组件**因子全集（= `_load_factor_function` 能解析出的一切）。

    契约（单一真源）：本集合必须与 `_load_factor_function` 的解析分支
    **完全等势** —— 即 `factor_exists(n) is True` ⟺ `_load_factor_function(n)`
    可返回可调用的组合组件。任何偏离都会破坏「判真即可加载」不变量。
    """
    names: set = set(_BUILTIN_FACTORS.keys())
    try:
        import signal_sandbox
        names |= set(signal_sandbox.load_registry().keys())
    except Exception:  # noqa: BLE001
        pass
    try:
        import backtest_lib
        names |= set(backtest_lib.SIGNALS.keys())
    except Exception:  # noqa: BLE001
        pass
    names -= _NON_COMPONENT_NAMES
    return frozenset(names)


def available_factors() -> frozenset:
    """Public alias returning all currently loadable component factor names."""
    return known_factor_names_cached()


_KNOWN_CACHE: Optional[Tuple[str, frozenset]] = None


def _known_cache_fingerprint() -> str:
    """缓存环境指纹：SIGNALS_DIR + 实际注册表路径 + registry 文件的 mtime/size。

    为什么必须带指纹（全量测试实测教训）：缓存曾是无失效机制的全局变量，
    被 `SIGNALS_DIR` 指向空目录的测试污染后判据大面积失效
    （单独跑 10/10 通过，混跑 9/10 失败）。真实运行中 SIGNALS_DIR 同样会变
    （沙箱注册新因子 / 换自定义信号目录），缓存必须对此敏感。

    2026-09-12 补强：`signal_sandbox.signals_dir()` 的解析是
    `SIGNALS_DIR or config.D_SIGNALS_CUSTOM`——即**两条**分支。此前指纹只覆盖
    第一分支（env 值），一旦被测模块污染了 `config.BASE`（import 时冻结、
    改 TRADING_HOME 不重算），第二分支会指向已删除的临时目录而指纹**不变**，
    缓存带着空注册表结果存活。故这里同时纳入 `id(config.D_SIGNALS_CUSTOM)`
    的实际取值，使 config 层污染同样能触发失效。
    """
    parts = [os.environ.get("SIGNALS_DIR", "")]
    try:
        import config
        parts.append(f"cfg={config.D_SIGNALS_CUSTOM}")
    except Exception:  # noqa: BLE001
        parts.append("cfg=?")
    try:
        import signal_sandbox
        p = signal_sandbox._registry_path()
        st = os.stat(p)
        parts.append(f"{p}:{int(st.st_mtime)}:{st.st_size}")
    except Exception:  # noqa: BLE001
        parts.append("no-registry")
    return "|".join(parts)


def known_factor_names_cached() -> frozenset:
    """进程内缓存版（prompt 每轮构造一次，855 条注册表读盘不必重复）。

    缓存绑定环境指纹 —— 指纹变化自动失效重算，杜绝跨环境污染。
    """
    global _KNOWN_CACHE
    fp = _known_cache_fingerprint()
    if _KNOWN_CACHE is None or _KNOWN_CACHE[0] != fp:
        _KNOWN_CACHE = (fp, known_factor_names())
    return _KNOWN_CACHE[1]


def invalidate_known_cache() -> None:
    """注册表变更后调用（新增因子/隔离因子）。指纹机制下通常无需显式调用。"""
    global _KNOWN_CACHE
    _KNOWN_CACHE = None


def factor_exists(name: str) -> bool:
    """因子名存在性判据（单一真源）。含机械别名纠正，不做模糊匹配。"""
    if not name:
        return False
    known = known_factor_names_cached()
    for alias in _canonical_factor_aliases(str(name).strip()):
        if alias in known:
            return True
    return False


def validate_factor_specs(factors) -> Tuple[bool, List[str]]:
    """校验 factors 列表的因子存在性。

    返回 (ok, unknown)：
      ok=True  全部因子均在册（允许别名纠正）
      unknown  不在册的因子名清单（去重保序），ok=False 时非空
    """
    unknown: List[str] = []
    if not isinstance(factors, (list, tuple)):
        return False, ["<factors 不是列表>"]
    for f in factors:
        nm = ""
        if isinstance(f, dict):
            nm = str(f.get("name") or f.get("template") or "").strip()
        else:
            nm = str(f or "").strip()
        if not nm:
            unknown.append("<空因子名>")
            continue
        if not factor_exists(nm):
            if nm not in unknown:
                unknown.append(nm)
    return (len(unknown) == 0), unknown


def resolve_factor_name(name: str) -> Optional[str]:
    """把一个（可能缺 _v1 的）因子名解析为注册表中的**真名**；不可解析返回 None。

    与 factor_exists 同源同序，保证「判真即可加载」不变量。
    注意：不做后缀剥离 —— `X_v1_v1` 与 `X_v1` 可能是两个不同的真实因子。
    """
    if not name:
        return None
    known = known_factor_names_cached()
    for alias in _canonical_factor_aliases(str(name).strip()):
        if alias in known:
            return alias
    return None


def _inject_default_params(entry: Dict[str, Any], f_params: Dict[str, Any], name: str) -> None:
    """把注册表条目声明的**参数默认值**写进 `f_params`（已存在的键不覆盖）。

    D-098：此处曾被一个覆盖了整段代码的 `except Exception: pass` 包住。
    条目 `params` 若不是 `[{...}]`（铁律 7），迭代 dict 拿到的是**字符串**，
    `p_info.get("name")` 抛 `AttributeError` 被吞 ⇒ 默认值**静默**丢失。
    写侧（`nodes/learn.normalize_entry_params`）已收敛形状；这里**再挡一次**，
    并且**丢弃即留痕**——不再有"读不出来就当没有"的静默路径。
    """
    raw = entry.get("params", []) if isinstance(entry, dict) else []
    if isinstance(raw, dict):                      # 写侧漏网的老数据（D-098 修复前 4 条）
        raw = [raw]
    if not isinstance(raw, list):
        log.warning("factor_combo: %s 的条目 params 形状非法（%s），跳过默认值注入",
                    name, type(raw).__name__)
        return
    items = [x for x in raw if isinstance(x, dict)]
    if len(items) != len(raw):
        log.warning("factor_combo: %s 的条目 params 有 %d 个非对象元素，已丢弃",
                    name, len(raw) - len(items))
    for p_info in items:
        p_name = p_info.get("name")
        if p_name and p_name not in f_params and "default" in p_info:
            f_params[p_name] = p_info["default"]


def compute_factor_series(
    f_spec: Dict[str, Any],
    rows: Optional[Sequence[Dict[str, Any]]],
    closes: Sequence[float],
    highs: Sequence[float],
    lows: Sequence[float],
    volumes: Sequence[float],
    row_fp: Optional[tuple] = None,
    aux_fp: Optional[tuple] = None,
) -> List[float]:
    """Computes time-series output for a single component factor.
    
    Strict Constitutional Enforcement:
    1. D-015 Data Discipline: Never fakes flow data (zero-fill). Raises ValueError if 7-arg flow is missing.
    2. Zero Silent Failure: Rejects unknown / unregistered factors with ValueError.
    """
    n = len(closes)
    if not n:
        return []
    
    name = str(f_spec.get("name") or f_spec.get("template") or "")
    if not name:
        raise ValueError("Factor specification missing 'name' or 'template' identifier")
    f_params = dict(f_spec.get("params") or {})
    try:
        import signal_sandbox
        reg = signal_sandbox.load_registry()
        entry = reg.get(name) or reg.get(f"{name}_v1") or {}
    except Exception as exc:
        # D-098：原来 try 包住了**下面整个 params 注入循环**，于是「条目 params 形状异形」
        # 抛的 AttributeError 被同一条 except 吞掉 ⇒ 默认值被静默丢弃（铁律 10 同罪）。
        # 边界收到"取不到注册表"为止；注入循环的失败**必须响**。
        entry = {}
        log.warning("factor_combo: 注册表不可用，无法注入 %s 的默认 params: %s", name, exc)
    _inject_default_params(entry, f_params, name)

    fn = _load_factor_function(name)
    if fn is None:
        raise ValueError(f"Unknown factor '{name}': factor is not registered in SIGNALS or signals_custom")


    # Check function signature
    co_args = fn.__code__.co_argcount if hasattr(fn, "__code__") else 5
    if co_args == 2:
        res = fn(closes, f_params)
    elif co_args >= 8:
        if not rows:
            raise ValueError(f"Factor '{name}' requires 8-arg flow+aux data, but rows are not provided (D-015 violation)")
        import backtest_lib
        import signal_sandbox
        delta, cvdn = backtest_lib.cvd_features_cached(rows, row_fp=row_fp, aux_fp=aux_fp)
        if delta is None or cvdn is None:
            raise ValueError(f"Factor '{name}' requires flow (CVD/taker) data, but dataset lacks flow columns (D-015: never fake zeros)")
        aux = signal_sandbox.build_aux_arrays(rows, symbol=f_params.get("_symbol"), tf=f_params.get("_tf"))
        res = fn(closes, highs, lows, volumes, delta, cvdn, f_params, aux)
    elif co_args >= 7:
        if not rows:
            raise ValueError(f"Factor '{name}' requires 7-arg flow (CVD/taker) data, but rows are not provided (D-015 violation)")
        import backtest_lib
        delta, cvdn = backtest_lib.cvd_features_cached(rows, row_fp=row_fp, aux_fp=aux_fp)
        if delta is None or cvdn is None:
            raise ValueError(f"Factor '{name}' requires flow (CVD/taker) data, but dataset lacks flow columns (D-015: never fake zeros)")
        res = fn(closes, highs, lows, volumes, delta, cvdn, f_params)
    elif co_args >= 5:
        res = fn(closes, highs, lows, volumes, f_params)
    elif co_args >= 3:
        # D-083：3~4 参签名 = (closes, params, rows=None) —— 需要 rows 拿 bar 时间轴，
        # 用于**非价格**序列（资金费率）。此前没有这一档，所以这类函数会被 `else`
        # 吞掉并以 rows=None 调用 ⇒ 静默拿不到数据。此处显式补上。
        res = fn(closes, f_params, rows=rows)
    else:
        res = fn(closes, f_params)
    
    return [float(v) for v in res]


def _factor_needs(fn: Callable[..., Any]) -> int:
    """因子函数签名档位：2=closes-only；5=需要真实 OHLCV；7=需要 rows+flow。"""
    try:
        c = fn.__code__.co_argcount
    except AttributeError:
        return 2
    if c >= 7:
        return 7
    if c >= 5:
        return 5
    return 2


def _persist_direction(signals: Sequence[int]) -> List[int]:
    """把脉冲式信号转换为**方向持续**信号（D-026 出场纪律修复，2026-09-12）。

    语义：脉冲只作**入场触发器**；之后保持该方向，直到出现反向信号才翻向。
    即 out[t] = 最后一个非零信号的符号（严格前向填充）。

    ## 为什么必须这样做（根因，实测）

    D-026 明文：「出场坚决执行单调确定性纪律（开仓初始止损锁定 + 严格单调 ATR
    移动追踪），**严禁盘中浮动重算自掐仓位**」——出场必须由**出场几何**
    （sl/tp/trail）决定，不得由信号翻转自掐。

    修复前（等价 pulse 模式）：`synthesize_continuous_score` 逐 bar **独立**比较
    阈值，而合成分数标准差仅 ~0.17、阈值 0.7（即 >4σ），故极端偏离只持续一根
    bar ⇒ 信号天生是 1-bar 脉冲。实测（BTCUSDT 15m/5m，100k bar）：
      · run-length 中位 1，runs=1 占 91.6%，逐笔**持仓中位 1 bar**
      · 出场 99.6% 是 "signal"，37085 次出场中 tp 仅 94 次、sl 仅 24 次
      · ⇒ sl/tp/trail **结构性无法触发**，实绩赔率被锁死在 1-bar 收益分布
        （1.30~1.35），永远够不到 `payoff_ratio_floor=2.0`
      · ⇒ 搜索端三元门饥饿，`_final_gate` 自 cycle 1166 起零次真实拒绝，产出为 0

    修复后（本函数）：持仓中位 1 → 45~90 bar，出场几何真正工作，
    赔率 1.30 → 2.11~2.80，TPY 168 → 194~290（落在 D-001 的 150~350 鼓励带）。

    ## 复杂度与因果
    O(N) 单遍、严格因果：out[t] 只依赖 signals[≤t]，无前视（D-006 O(1) 在线递推）。
    """
    out: List[int] = [0] * len(signals)
    last = 0
    for t, s in enumerate(signals):
        if s != 0:
            last = s
        out[t] = last
    return out


def compute_signals(
    rows: Optional[Sequence[Dict[str, Any]]],
    closes: Sequence[float],
    p: Dict[str, Any],
    highs: Optional[Sequence[float]] = None,
    lows: Optional[Sequence[float]] = None,
    volumes: Optional[Sequence[float]] = None,
    family: str = "factor_combo",
    row_fp: Optional[tuple] = None,
    aux_fp: Optional[tuple] = None,
) -> List[int]:
    """Main signal generation engine for the multi-factor hypothesis families.

    D-091：`family` 只决定「原始信号怎么算」这一步（`synthesize_*` 三选一），
    其余全部走 `_post_synthesis`（方向模式 → 状态门 → 风控 → D-026 持仓）。
    缺省 `"factor_combo"` 保持既有调用方逐位不变。

    D-015 诚实数据纪律（对抗审计 Worker E 追加项）：
    - 缺真实数据一律诚实失败（raise ValueError 并记录日志），由 worker 记为
      该 spec 的 error 拒因——绝不静默造假（旧实现 rows 缺失时 highs/lows=close、
      volume=[100.0]*n；rows 缺 high/low/volume 列时以 close 顶替）。
    - OHLCV 序列按需派生：组合内全部因子为 closes-only（2 参）时不要求 rows；
      任一因子需要 OHLCV/flow 时才要求真实 rows 或调用方显式序列。
    - 因子输出长度与 bar 数不符时诚实失败，绝不前补零/截断对齐。
    """
    n = len(closes)
    if not n:
        return []

    factors = p.get("factors") or []
    if not factors:
        return [0] * n

    # 探测组合内因子的最高数据需求档位
    needs_ohlcv = 2
    for f in factors:
        fn = _load_factor_function(str(f.get("name") or f.get("template") or ""))
        if fn is not None:
            needs_ohlcv = max(needs_ohlcv, _factor_needs(fn))

    if needs_ohlcv >= 5:
        for col in ("high", "low", "volume"):
            cur = {"high": highs, "low": lows, "volume": volumes}[col]
            if cur is not None:
                continue  # 调用方显式提供了真实序列（如 5 参插件签名路径）
            if not rows:
                log.warning("factor_combo honest-fail: 因子需要 %s 序列但 rows 缺失", col)
                raise ValueError(
                    f"factor_combo 因子需要真实 {col} 序列，但 rows 缺失且调用方未提供"
                    "——拒绝以 closes/常量伪造（D-015：宁可诚实失败绝不造假）")
            vals = []
            for r in rows:
                v = r.get(col)
                if v is None or v == "":
                    log.warning("factor_combo honest-fail: rows 缺 %s 列", col)
                    raise ValueError(
                        f"rows 缺 {col} 列，factor_combo OHLCV 因子无法计算——"
                        "拒绝以 close 顶替/常量伪造（D-015 诚实失败）")
                vals.append(float(v))
            if col == "high":
                highs = vals
            elif col == "low":
                lows = vals
            else:
                volumes = vals

    method = str(p.get("method") or "weighted_score").lower()
    score_threshold = float(p.get("score_threshold") or p.get("threshold") or 0.5)
    quorum = float(p.get("quorum") or score_threshold or 0.6)

    weights = [float(f.get("weight", 1.0)) for f in factors]
    directions = [int(f.get("direction", 1)) for f in factors]

    # ── Tier-2 内容寻址（v5.0 §2.5.2）：因子原始序列按内容指纹缓存 ──────────────
    seq_fp = _seq_fingerprint(rows, closes, highs, lows, volumes, row_fp=row_fp, aux_fp=aux_fp)
    z_win = int(p.get("z_window") or 20)
    # voting 路径刻意**不随族分派**（三族共用离散投票，test_families_axis 机械锁），
    # 故其标准化口径恒为 zscore；只有 weighted_score 的 factor_rank 才用 rank。
    norm_mode = "rank" if (method != "voting" and family == "factor_rank") else "zscore"

    # Compute series for each factor
    factor_matrix: List[List[float]] = []
    factor_keys: List[tuple] = []
    ctx_sym = str(p.get("_symbol") or "").strip().upper()
    ctx_tf = str(p.get("_tf") or "").strip().lower()
    ctx_btc_rows = p.get("_btc_rows")
    ctx_ref_rows = p.get("_ref_rows")
    ctx_oi_rows = p.get("_oi_rows")
    ctx_basis_rows = p.get("_basis_rows")
    has_ctx_override = (
        ctx_btc_rows is not None
        or ctx_ref_rows is not None
        or ctx_oi_rows is not None
        or ctx_basis_rows is not None
    )
    for f in factors:
        fname = str(f.get("name") or f.get("template") or "")
        f_call = f
        f_raw_params = f.get("params") or {}
        has_factor_override = any(
            k in f_raw_params for k in ("_btc_rows", "_ref_rows", "_oi_rows", "_basis_rows")
        )
        if ctx_sym or ctx_tf or has_ctx_override:
            fp_sub = dict(f_raw_params)
            if ctx_sym and "_symbol" not in fp_sub:
                fp_sub["_symbol"] = ctx_sym
            if ctx_tf and "_tf" not in fp_sub:
                fp_sub["_tf"] = ctx_tf
            if ctx_btc_rows is not None and "_btc_rows" not in fp_sub:
                fp_sub["_btc_rows"] = ctx_btc_rows
            if ctx_ref_rows is not None and "_ref_rows" not in fp_sub:
                fp_sub["_ref_rows"] = ctx_ref_rows
            if ctx_oi_rows is not None and "_oi_rows" not in fp_sub:
                fp_sub["_oi_rows"] = ctx_oi_rows
            if ctx_basis_rows is not None and "_basis_rows" not in fp_sub:
                fp_sub["_basis_rows"] = ctx_basis_rows
            f_call = dict(f, params=fp_sub)
        try:
            fp_json = json.dumps(f_raw_params, sort_keys=True, default=str)
        except (TypeError, ValueError):
            fp_json = repr(f_raw_params)
        sym_tag = ctx_sym if fname in _BUILTIN_FACTORS else ""
        tf_tag = ctx_tf if fname in (
            "btc_lead_lag", "pair_spread_zscore", "oi_price_divergence", "basis_mean_reversion"
        ) else ""
        fkey = (seq_fp, fname, fp_json, sym_tag, tf_tag)
        skip_cache = has_ctx_override or has_factor_override
        series = None if skip_cache else _cache_take(_FACTOR_CACHE, fkey)
        if series is None:
            series = compute_factor_series(f_call, rows, closes, highs, lows, volumes,
                                           row_fp=row_fp, aux_fp=aux_fp)
            if len(series) == n and not skip_cache:
                _cache_store(_FACTOR_CACHE, fkey, series, _FACTOR_CACHE_MAXSIZE)
        if len(series) != n:
            # D-015 诚实失败：长度不符绝不补零/截断对齐（伪造 warmup 信号）
            log.warning("factor_combo honest-fail: 因子 %s 输出长度 %d != bar 数 %d",
                        f.get("name"), len(series), n)
            raise ValueError(
                f"因子 '{f.get('name')}' 输出长度 {len(series)} != bar 数 {n}"
                "——拒绝补零/截断对齐（诚实失败，拒绝伪造数据）")
        factor_matrix.append(series)
        factor_keys.append(fkey)

    def _norm_series(idx: int) -> List[float]:
        """滚动标准化序列（Tier-2 第二层缓存）：Key 追加 z_window 与 norm_mode。"""
        fkey = factor_keys[idx]
        nkey = (fkey, z_win, norm_mode)
        vals = _cache_take(_NORM_FACTOR_CACHE, nkey)
        if vals is None:
            series = factor_matrix[idx]
            vals = (rolling_rank(series, window=z_win) if norm_mode == "rank"
                    else rolling_zscore(series, window=z_win))
            _cache_store(_NORM_FACTOR_CACHE, nkey, vals, _NORM_FACTOR_CACHE_MAXSIZE)
        return vals

    # Synthesize composite signals
    if method == "voting":
        # Convert continuous factor values to discrete signals {-1, 0, 1} if needed
        discrete_matrix: List[List[int]] = []
        for i, series in enumerate(factor_matrix):
            d = directions[i]
            # Check if already discrete {-1, 0, 1}
            is_discrete = all(v in (-1.0, 0.0, 1.0, -1, 0, 1) for v in series)
            if is_discrete:
                discrete_matrix.append([int(v) * d for v in series])
            else:
                z = _norm_series(i)
                discrete_matrix.append([1 if v * d >= 0.5 else (-1 if v * d <= -0.5 else 0) for v in z])
        raw_signals = synthesize_discrete_voting(discrete_matrix, weights, quorum=quorum)
    else:
        # weighted_score —— **族分派点**（D-091）。三个族共用同一份因子矩阵与
        # 同一份「权重/方向/阈值」原语，差异**只在分数怎么算**。
        norm_matrix = [_norm_series(i) for i in range(len(factors))]
        if family == "factor_rank":
            _, raw_signals = synthesize_rank_score(
                factor_matrix, weights, directions, threshold=score_threshold, z_window=z_win,
                norm_matrix=norm_matrix,
            )
        elif family == "factor_consensus":
            _cq = p.get("consensus_q")
            _, raw_signals = synthesize_consensus_score(
                factor_matrix, weights, directions, threshold=score_threshold, z_window=z_win,
                consensus_q=0.5 if _cq is None else float(_cq),
                norm_matrix=norm_matrix,
            )
        else:
            # 默认：z 分数加权（= 唯一的历史族，行为逐位不变）
            _, raw_signals = synthesize_continuous_score(
                factor_matrix, weights, directions, threshold=score_threshold, z_window=z_win,
                norm_matrix=norm_matrix,
            )

    # ── 族无关后处理：D-026 持仓 → 方向模式 → 状态门 → 事件门 → 风控 ──────────
    return _post_synthesis(raw_signals, p, closes, highs, lows, volumes,
                           market_states=_cached_market_states(rows, closes,
                                                               row_fp=row_fp, aux_fp=aux_fp),
                           rows=rows)


def _compute_event_gate_mask(
    event_gate: str,
    closes: Sequence[float],
    highs: Optional[Sequence[float]],
    lows: Optional[Sequence[float]],
    rows: Optional[Sequence[Dict[str, Any]]],
    p: Dict[str, Any],
) -> List[bool]:
    """Compute strictly causal boolean mask for opt-in `event_gate`."""
    n = len(closes)
    if not n:
        return []
    if event_gate == "session_open":
        if not rows:
            return [False] * n
        open_hours = (0, 1, 7, 8, 13, 14)
        mask = [False] * n
        for i in range(min(n, len(rows))):
            r = rows[i]
            hr = _utc_hour_of(r.get("ts")) if isinstance(r, dict) else None
            if hr in open_hours:
                mask[i] = True
        return mask

    if event_gate == "funding_extreme":
        abs_rates: Optional[List[float]] = None
        try:
            abs_rates = [abs(float(v)) for v in funding_crowding(closes, p, rows)]
        except ValueError:
            if rows and len(rows) >= n and all(
                isinstance(r, dict) and r.get("funding_rate") not in (None, "")
                for r in rows[:n]
            ):
                try:
                    abs_rates = [abs(float(r["funding_rate"])) for r in rows[:n]]
                except (TypeError, ValueError):
                    abs_rates = None
        if abs_rates is None:
            log.warning("event_gate='funding_extreme': funding data unavailable, masking signals to False")
            return [False] * n
        import bisect as _bi
        mask = [False] * n
        win_len = 240
        sorted_buf: List[float] = []
        for i in range(n):
            v = abs_rates[i]
            _bi.insort(sorted_buf, v)
            if i >= win_len:
                old = abs_rates[i - win_len]
                idx = _bi.bisect_left(sorted_buf, old)
                if idx < len(sorted_buf) and sorted_buf[idx] == old:
                    sorted_buf.pop(idx)
            if len(sorted_buf) >= 20:
                p85_idx = min(len(sorted_buf) - 1, int(0.85 * (len(sorted_buf) - 1)))
                p85 = sorted_buf[p85_idx]
                if p85 > 1e-12:
                    mask[i] = v > p85
                else:
                    mask[i] = v >= 0.0005
            else:
                mask[i] = v >= 0.0005
        return mask

    if event_gate == "pair_divergence":
        z_vals = pair_spread_zscore(closes, p, rows)
        return [abs(float(z)) >= 1.5 for z in z_vals]

    if event_gate == "vol_breakout":
        h_seq = highs
        l_seq = lows
        if (h_seq is None or l_seq is None) and rows and len(rows) >= n:
            try:
                h_seq = [float(r["high"]) for r in rows[:n]]
                l_seq = [float(r["low"]) for r in rows[:n]]
            except (KeyError, TypeError, ValueError):
                h_seq, l_seq = None, None
        if h_seq is None or l_seq is None:
            return [False] * n
        mask = [False] * n
        rngs = [0.0] * n
        win_sum = 0.0
        cnt = 0
        for i in range(1, n):
            c_prev = float(closes[i - 1])
            rng_i = max(0.0, (float(h_seq[i]) - float(l_seq[i])) / c_prev) if c_prev > 0 else 0.0
            rngs[i] = rng_i
            if i >= 20 and cnt > 0:
                mean_r = win_sum / cnt
                if mean_r > 0.0 and rng_i > 1.5 * mean_r:
                    mask[i] = True
            win_sum += rng_i
            cnt += 1
            if cnt > 20:
                win_sum -= rngs[i - 20]
                cnt = 20
        return mask

    return [True] * n


def _post_synthesis(
    raw_signals: List[int],
    p: Dict[str, Any],
    closes: Sequence[float],
    highs: Optional[Sequence[float]] = None,
    lows: Optional[Sequence[float]] = None,
    volumes: Optional[Sequence[float]] = None,
    market_states: Optional[Sequence[Optional[str]]] = None,
    rows: Optional[Sequence[Dict[str, Any]]] = None,
) -> List[int]:
    """D-026 持仓 → 方向模式 → 状态门 → 事件门 → 风控。**所有多因子假设族共用**（D-091）。

    抽成独立函数的理由（判据只能有一份实现）：族之间的差异只允许发生在
    「原始信号怎么算」这一步。这之后若每个族各写一份，就会出现 N 份
    方向/风控/持仓规则，族间对比随即失效 —— 而且失效是**静默**的：
    两族看起来都能跑、都能出交易，只是已经不可比了。

    v5.0 §2.1.1（信号/持仓状态机解耦）：
    - `_signal_mode` 是 `run_backtest` ↔ `_simulate(hold_mode=True)` 的**内部契约**。
      撮合层自己维持持仓时，信号层必须输出**纯净脉冲**，绝不能再前向填充——
      否则两层各持一份持仓状态，止损后次根盲目重入（陷阱 6）。
    - 兼容分支（裸调 `compute_signals`，默认 "hold"）下 `_persist_direction`
      **必须在 direction_mode / state_gate 之前**：放在门控之后会把信号涂抹进
      被 `state_gate` 屏蔽的死水区（跨 Regime 泄漏），并让 `direction_mode="long"`
      在首个 +1 之后变成永久死多。
    """
    direction_mode = str(p.get("direction_mode") or "dual").lower()
    state_gate = p.get("state_gate")
    event_gate = p.get("event_gate")
    risk_filters = p.get("risk_filters") or {}

    signal_mode = str(p.get("_signal_mode") or p.get("signal_mode") or "hold").strip().lower()
    if signal_mode != "pulse":
        raw_signals = _persist_direction(raw_signals)

    # Apply direction mode
    if direction_mode == "long":
        raw_signals = [1 if s == 1 else 0 for s in raw_signals]
    elif direction_mode == "short":
        raw_signals = [-1 if s == -1 else 0 for s in raw_signals]

    # Apply regime state gating
    if state_gate and state_gate not in ("all", "none", "None", ""):
        states = market_states if market_states is not None else classify_market_states(closes)
        raw_signals = apply_regime_gating(raw_signals, states, active_gate=state_gate)

    # Apply opt-in causal event gating
    if isinstance(event_gate, str) and event_gate in VALID_EVENT_GATES:
        ev_mask = _compute_event_gate_mask(event_gate, closes, highs, lows, rows, p)
        raw_signals = [s if ok else 0 for s, ok in zip(raw_signals, ev_mask)]

    # Apply risk filters
    if risk_filters:
        raw_signals = apply_risk_filters(
            raw_signals, closes, highs=highs, lows=lows, volumes=volumes, risk_filters=risk_filters
        )

    return raw_signals


# ==============================================================================
# 6. Standard Plugin & Dispatch Interfaces
# ==============================================================================

def signal(
    closes: Sequence[float],
    highs: Sequence[float],
    lows: Sequence[float],
    volumes: Sequence[float],
    p: Dict[str, Any],
) -> List[int]:
    """5-argument pure function signature for factor combination plugin."""
    return compute_signals(None, closes, p, highs=highs, lows=lows, volumes=volumes)


def signal_factor_combo(closes: Sequence[float], p: Dict[str, Any]) -> List[int]:
    """2-argument signature compatible with built-in SIGNALS dispatcher."""
    return compute_signals(None, closes, p)


# ==============================================================================
# 7. Hypothesis Families (D-091) — `template` 轴从 1 变 3
# ==============================================================================
# 背景（D-079 §47）：48194 次试验里 `template` 种类 = 1（全部 `factor_combo`），
# 41 个格子、平均每格 1054 组参数 ⇒ 这是**参数搜索**不是**假设搜索**，
# 与纯噪声不可区分（观测 max z 3.74 < 噪声期望 3.83）。
# 本节补上假设轴：下面两个族与 `factor_combo` 在**同一组因子/权重/阈值**下
# 产生的信号集合**逐点不同**，且这种差异**无法**由 `factor_combo` 的任何参数
# 选择表达出来（不是多一个旋钮）。
#
# 三族共用：因子矩阵构建、_l1_normalize、_sanitize_directions、
# _signals_from_scores、_post_synthesis（方向/状态门/风控/D-026）。
# 三族之间唯一的差异：**复合分 S_t 怎么算、以及是否附加合取条件**。
#
# ⚠️ 常量本体在文件头（`log = ...` 之下）：`_NON_COMPONENT_NAMES` 也要引用它，
#    而那处在 §7 之前 —— 放末尾会变成"读到未定义名字"。


def synthesize_rank_score(
    factor_matrix: Sequence[Sequence[float]],
    weights: Sequence[float],
    directions: Sequence[int],
    threshold: float = 0.5,
    z_window: int = 20,
    norm_matrix: Optional[Sequence[Sequence[float]]] = None,
) -> Tuple[List[float], List[int]]:
    """假设族 `factor_rank`：序数化（Mann–Whitney）因子合成。

    与 `synthesize_continuous_score` 的**唯一**结构差异：把每个因子的滚动
    z 分数换成**滚动百分位秩线性映射到 [-1, 1]**（`2·rank − 1`）。
    权重 L1 归一、方向归一、对称阈值三步逐字复用共享原语。

    主张：因子的**幅度**是重尾噪声（D-079 实测该分布 min=−179，禁正态近似），
    只有**相对位次**携带信息。
    ⇒ 该主张对因子的任意**单调变换**不变；而 `factor_combo` 的任何参数选择
      （权重/方向/阈值/z_window/method）都无法去掉「用均值与标准差定标」这一步，
      所以本族**不是** `factor_combo` 的某个参数点。

    量纲差异（务必随结果一起读）：本族分数恒在 [-1, 1]，`factor_combo` 的
    z 分数被 winsorize 到 [-3, 3]。因此**同一个 `score_threshold` 数值在两族
    含义不同**（阈值 0.5 在本族 ≈「加权秩均值进入前 75% 分位」）。
    `params._normalize_factor_combo` 依族分别 clamp 阈值上界，见其注释。

    退化角：`z_window=1` 时 `rolling_rank` 直接返回常数 0.5 ⇒ 分数恒 0 ⇒ 全 0 信号。
    这是本族可证伪的边界，不是缺陷（搜索空间里 `z_window` 有下界，见 `params`）。
    """
    if not factor_matrix or not factor_matrix[0]:
        return [], []

    n_bars = len(factor_matrix[0])
    k_factors = len(factor_matrix)
    norm_weights = _l1_normalize(weights, k_factors)
    norm_dirs = _sanitize_directions(directions)

    # 序数化：把每列换成 2·rank−1。rolling_rank 只看 [t-w+1 .. t]（含当根），
    # 与 rolling_zscore 同样严格因果（宪法铁律 5）。
    # `norm_matrix` 命中时直接复用已缓存的 rolling_rank（v5.0 §2.5.2），映射式逐字不变。
    _rank_src = (list(norm_matrix) if norm_matrix is not None and len(norm_matrix) == k_factors
                 else [rolling_rank(series, window=z_window) for series in factor_matrix])
    r_matrix = [[2.0 * r - 1.0 for r in ranks] for ranks in _rank_src]

    raw_scores = [sum(norm_weights[i] * norm_dirs[i] * r_matrix[i][t] for i in range(k_factors))
                  for t in range(n_bars)]
    return [round(s, 4) for s in raw_scores], _signals_from_scores(raw_scores, threshold)


def synthesize_consensus_score(
    factor_matrix: Sequence[Sequence[float]],
    weights: Sequence[float],
    directions: Sequence[int],
    threshold: float = 0.5,
    z_window: int = 20,
    consensus_q: float = 0.5,
    norm_matrix: Optional[Sequence[Sequence[float]]] = None,
) -> Tuple[List[float], List[int]]:
    """假设族 `factor_consensus`：一致性条件化（加权和 × 跨因子合取）。

    分数 `S_t` **逐字等于** `factor_combo` 的复合分（同一批 z 分数、同一套
    权重与方向、同一个对称阈值）。唯一差异是**追加一个合取条件**：

        disp_t = Σ_i w_i·|z_{i,t}|        跨因子离散度（加权平均绝对 z）
        cr_t   = rolling_rank(disp, z_window)[t]   disp 在过去 w 根内的分位
        仅当 cr_t ≤ consensus_q 时才允许 S_t 触发 ±1，否则该 bar 一律给 0

    为什么用「加权平均绝对 z」而不是标准差：标准差要再估一次二阶矩，而绝对值版
    与主分数**共享同一批 z**，量纲一致、且对窗口内单侧极值不敏感（重尾下更稳）。

    主张：加权和的预测力**不是均匀分布在全体 bar 上**的，而集中在
    「各因子彼此接近」的那个子集里。
    ⇒ 这是**合取**而非新的打分方式，因此**在完全相同的因子/权重/阈值下**，
      本族的非零信号必是 `factor_combo` 非零信号的**子集**。
      机械锁：`tests/test_families_axis.py::test_consensus_is_strict_subset_of_combo`
      （该锁必须能变红——见 §9 #39「不能区分被测物的测试」）。

    可证伪的退化角：`consensus_q == 1.0` 时 `cr_t ≤ 1.0` 恒真 ⇒ 本族与
    `factor_combo` **逐 bar 恒等**。机械锁 `test_consensus_degenerate_corner_is_identity`。
    反之 `consensus_q` → 0 只保留离散度最低的那一根（样本外几乎必然无交易）。

    ⚠️ `consensus_q` 是**被搜索的参数**，不是门禁。门禁仍是未改动的 DSR
      （AGENTS §1.2：不得拿拟合出来的阈值当门禁）。

    ⚠️ 子集关系**只在原始脉冲上成立**。`_post_synthesis` 里的 D-026 前向填充会把
      一次脉冲延长到下一根 0，因此最终持仓序列的子集关系**不保证**成立 ——
      测试必须用 `signal_mode="pulse"` 隔离出原始信号层，否则测的是填充层。
    """
    if not factor_matrix or not factor_matrix[0]:
        return [], []

    n_bars = len(factor_matrix[0])
    k_factors = len(factor_matrix)
    norm_weights = _l1_normalize(weights, k_factors)
    norm_dirs = _sanitize_directions(directions)
    z_matrix = (list(norm_matrix) if norm_matrix is not None and len(norm_matrix) == k_factors
                else [rolling_zscore(series, window=z_window) for series in factor_matrix])

    raw_scores = [sum(norm_weights[i] * norm_dirs[i] * z_matrix[i][t] for i in range(k_factors))
                  for t in range(n_bars)]

    disp = [sum(norm_weights[i] * abs(z_matrix[i][t]) for i in range(k_factors))
            for t in range(n_bars)]
    cr = rolling_rank(disp, window=z_window)

    base = _signals_from_scores(raw_scores, threshold)
    # 子集性质在这一行是**结构性**成立的（不是碰巧）：base 逐点照搬，cr 只做清零。
    signals = [s if cr[t] <= consensus_q else 0 for t, s in enumerate(base)]

    return [round(s, 4) for s in raw_scores], signals
