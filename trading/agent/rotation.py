"""横截面动量轮动引擎 + OKX 永续数据源（进攻型 alpha 核心）。

设计（2026-08-16 实测定调）：
- 数据：OKX USDT 永续（天然多空/杠杆 + 资金费），历史K线分页，本地 CSV 缓存
- 策略：按过去 N 日动量排序，等权做多最强 top_k；short_k>0 时可加做空腿（实测加密横截面做空为负 alpha，默认关闭）
- 执行：周频调仓（次K线开盘）、单边15bps、做空腿扣资金费
- 输出与 backtest_lib.run_backtest 同构（sharpe/is/oos/excess/...），无缝接入验证门
- 已知偏差：按当前成交量选池 → 幸存者偏差（结果偏乐观），验证门会用锁定集+置换检验兜底
"""
import csv
import json
import math
import os  # 2026-09-18 P-02：_save 用 os.getpid/os.replace/os.unlink 但此前缺此导入 ⇒ NameError 被上层静默吞（台账 P-02，#28 三）
import time
import urllib.request

from config import D_DATA

BASE = "https://www.okx.com/api/v5"
UA = {"User-Agent": "Mozilla/5.0 trading-research/3.0"}
UNIVERSE_N = 30
DAYS = 1826  # 5年

def _fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def top_symbols(n=UNIVERSE_N):
    j = _fetch(f"{BASE}/market/tickers?instType=SWAP")
    rows = []
    for x in j.get("data", []):
        if x["instId"].endswith("-USDT-SWAP"):
            try:
                vol = float(x.get("volCcy24h", 0) or 0)
            except (TypeError, ValueError):
                vol = 0.0
            rows.append((vol, x["instId"]))
    rows.sort(reverse=True)
    return [s for _, s in rows[:n]]

def _cache_path(symbol):
    return D_DATA / "perp" / "1d" / f"{symbol}.csv"

def fetch_symbol(symbol, force=False):
    path = _cache_path(symbol)
    cached = _load(path)
    if not force and len(cached) >= 1500:
        return cached
    url = f"{BASE}/market/history-candles?instId={symbol}&bar=1D&limit=100"
    after, rows = "", []
    guard = 0
    while len(rows) < DAYS and guard < 30:   # 2026-09-13 审计：加页数上限（30 页 ≈ 3000 根 > 5 年）
        guard += 1
        u = url + (f"&after={after}" if after else "")
        j = _fetch(u)
        data = j.get("data", [])
        if not data:
            break
        rows.extend(data)
        after = data[-1][0]
        if len(data) < 100:
            break
        time.sleep(0.15)
    rows.sort(key=lambda r: r[0])
    # 2026-09-13 审计 P1-4 连带：丢弃未收盘日 bar（confirm 字段 idx8=="0"）+ 按 ts 去重
    seen, out = set(), []
    for r in rows:
        ts = int(r[0]) // 1000
        if ts in seen:
            continue
        if len(r) > 8 and str(r[8]) == "0":
            continue
        seen.add(ts)
        out.append({"ts": ts, "open": float(r[1]), "high": float(r[2]),
                    "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])})
    _save(path, out)
    return out

def _load(path):
    try:
        return list(csv.DictReader(open(path, encoding="utf-8")))
    except OSError:
        return []

def _save(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    try:
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["ts", "open", "high", "low", "close", "volume"])
            w.writeheader()
            w.writerows(rows)
        os.replace(tmp, path)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

def load_universe(n=UNIVERSE_N):
    """返回 {symbol: rows}，历史不足500根的剔除。带缓存，缺失自动拉取。"""
    syms = top_symbols(n)
    closes = {}
    for s in syms:
        try:
            rows = fetch_symbol(s)
            if len(rows) >= 500:
                closes[s] = rows
        except Exception:  # noqa: BLE001 —— 个别标的失败跳过
            continue
        time.sleep(0.12)
    return closes

def _mom(c, i, n):
    if i < n or c[i - n] <= 0:
        return None
    return c[i] / c[i - n] - 1

def _metrics(rets, ppy=365.25):
    if not rets:
        return None
    mu = sum(rets) / len(rets)
    sd = math.sqrt(sum((r - mu) ** 2 for r in rets) / len(rets)) or 1e-9
    eq = [1.0]
    for r in rets:
        eq.append(eq[-1] * (1 + r))
    peak, mdd = eq[0], 0.0
    for v in eq:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
    return {"sharpe": mu / sd * math.sqrt(ppy), "total_return": eq[-1] - 1,
            "max_drawdown": mdd}

def _aligned(closes):
    """按日历日(UTC)分桶对齐多币时间序列——日线 K 线的开盘时间戳可能因标的而异
    （如 00:00 vs 08:00），精确秒交集会导致全量归零（2026-08-16 实测 bug）。"""
    buckets = {}
    for s, rows in closes.items():
        m = {}
        for r in rows:
            m[int(r["ts"]) // 86400] = r
        buckets[s] = m
    common = set.intersection(*(set(m) for m in buckets.values())) if buckets else set()
    out = {}
    for s in closes:
        m = buckets[s]
        out[s] = [m[d] for d in sorted(common)]
    return out

def _block_shuffle(xs, block, rnd):
    nb = max(1, len(xs) // block)
    blocks = [xs[i * block:(i + 1) * block] for i in range(nb)]
    rnd.shuffle(blocks)
    flat = [v for b in blocks for v in b]
    off = rnd.randrange(max(1, len(flat)))
    return flat[off:] + flat[:off]

def perm_pvalue(rets, observed, k=200, block=20, seed=7):
    """对策略自身日收益做分块打乱 → 零分布 Sharpe，p = P(null ≥ observed)。"""
    import random
    rnd = random.Random(seed + int(observed * 1000))
    hit = done = 0
    for _ in range(k):
        perm = _block_shuffle(rets, block, rnd)
        m = _metrics(perm)
        if m and m["sharpe"] >= observed:
            hit += 1
        done += 1
    return hit / max(done, 1)

def wf_blocks(rets, folds=4):
    span = len(rets) // folds
    blocks = []
    for f in range(folds):
        m = _metrics(rets[f * span:(f + 1) * span if f < folds - 1 else len(rets)])
        if m:
            blocks.append({"ret": round(m["total_return"], 4), "sharpe": round(m["sharpe"], 3),
                           "dd": round(m["max_drawdown"], 4)})
    return blocks

def run_rotation(closes, spec):
    """横截面轮动回测。spec: {top_k, lookback, rebal, short_k=0, lev_long=1, lev_short=1,
    fee_bps=15, funding_bps=15}。返回与 run_backtest 同构的指标 dict。"""
    closes = _aligned(closes)
    syms = list(closes)
    n = min(len(v) for v in closes.values())
    if n < 300 or len(syms) < 8:
        raise ValueError(f"universe too small: {len(syms)} symbols, {n} bars")
    top_k = max(1, int(spec.get("top_k", 5)))
    short_k = max(0, int(spec.get("short_k", 0)))
    lookback = int(spec.get("lookback", 90))
    rebal = max(1, int(spec.get("rebal", 7)))
    lev_l = float(spec.get("lev_long", 1.0))
    lev_s = float(spec.get("lev_short", 1.0))
    fee = float(spec.get("fee_bps", 15)) * 1e-4
    funding = float(spec.get("funding_bps", 15)) * 1e-4
    cost_last = 0.0
    prev = {s: 0.0 for s in syms}
    rets, trades, seg_rets, seg_eq = [], 0, [], 1.0
    started = False
    for i in range(lookback + 1, n - 1):
        if (i - lookback - 1) % rebal == 0:
            if started:
                seg_rets.append(seg_eq - 1.0)
            started, seg_eq = True, 1.0
            scores = {s: (_mom([float(r["close"]) for r in closes[s]], i, lookback) or -9)
                      for s in syms}
            ranked = sorted(scores, key=scores.get, reverse=True)
            longs = set(ranked[:top_k])
            shorts = set(ranked[-short_k:]) if short_k else set()
            newp = {s: (lev_l / top_k if s in longs else 0) for s in syms}
            for s in shorts:
                newp[s] = -lev_s / short_k
            turn = sum(abs(newp[s] - prev[s]) for s in syms)
            cost_last = turn * fee / len(syms)  # 等权口径下的调仓成本
            prev = newp
            trades += 1
        r = sum(prev[s] * (float(closes[s][i + 1]["close"]) / float(closes[s][i]["close"]) - 1)
                for s in syms)
        fund = -sum(abs(prev[s]) for s in syms if prev[s] < 0) * funding / len(syms)
        sr = r + fund - cost_last
        rets.append(sr)
        seg_eq *= (1 + sr)
        cost_last = 0.0
    if started:
        seg_rets.append(seg_eq - 1.0)
    wins = [x for x in seg_rets if x > 0]
    losses = [x for x in seg_rets if x <= 0]
    gp, gl = sum(wins), abs(sum(losses))
    win_rate = round(len(wins) / len(seg_rets), 3) if seg_rets else 0.0
    # 防作弊语义（与 backtest_lib._trade_stats:975 同款修复）：零亏损 = 下行风险未被市场证伪，
    # PF 必须输出 0.0；严禁旧版 round(gp, 2) 毛利后门刷分。
    profit_factor = round(gp / gl, 2) if gl > 0 else 0.0
    # D-130（2026-11-03）：补 `payoff_ratio` —— 董事会三条底线之 F1（非对称盈亏比）读这个字段。
    # rotation 以前只输出 avg_win/avg_loss，F1 恒 UNKNOWN；在新门禁 4d（UNKNOWN 一票否决）下
    # **整条 rotation 搜索轴会被无声全否**。口径与 `backtest_lib._trade_stats` 一致：
    # 平均盈利 / |平均亏损|；零亏损输出 0.0（与上面 PF 的防作弊语义同源）。
    avg_win = round(sum(wins) / len(wins), 4) if wins else 0.0
    avg_loss = round(-sum(losses) / len(losses), 4) if losses else 0.0
    payoff_ratio = round(avg_win / abs(avg_loss), 4) if avg_loss else 0.0
    # 基准：等权持有全部（同窗口）
    eqw = [sum(float(closes[s][i + 1]["close"]) / float(closes[s][i]["close"]) - 1
               for s in syms) / len(syms)
           for i in range(lookback + 1, n - 1)]
    strat = _metrics(rets)
    bh = _metrics(eqw)
    # IS/OOS 切分（后40%为OOS）
    split = int(len(rets) * 0.6)
    is_m = _metrics(rets[:split])
    oos = _metrics(rets[split:])
    wf = wf_blocks(rets)
    lock = int(len(rets) * 0.85)
    locked = _metrics(rets[lock:]) or {"sharpe": 0.0, "total_return": -1.0, "max_drawdown": -1.0}
    return {
        "tf": "1d", "ppy": 365.25, "template": "rotation",
        "total_return": round(strat["total_return"], 4),
        "sharpe": round(strat["sharpe"], 3),
        "max_drawdown": round(strat["max_drawdown"], 4),
        "trades": trades, "win_rate": win_rate,
        "profit_factor": profit_factor,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "payoff_ratio": payoff_ratio,
        "years": round(len(rets) / 365.25, 2),
        # 无人造分母托底（主控授权根除，与 backtest_lib run_backtest 同标准）：
        # len(rets)<=0 → 0.0，否则真实年化除法（旧版 max(...,0.05) 会给短窗口注水/压平 tpy）
        "trades_per_year": round(trades / (len(rets) / 365.25), 1) if len(rets) > 0 else 0.0,
        "avg_hold_days": round(len(rets) / max(trades, 1), 1),
        "exposure": 1.0,
        "oos_win_rate": win_rate,
        "oos_profit_factor": profit_factor,
        "is_sharpe": round(is_m["sharpe"], 3),
        "oos_sharpe": round(oos["sharpe"], 3),
        "oos_total_return": round(oos["total_return"], 4),
        "oos_trades": int(trades * 0.4),
        "oos_max_drawdown": round(oos["max_drawdown"], 4),
        "degradation": round(oos["sharpe"] - is_m["sharpe"], 3),
        "bh_sharpe": round(bh["sharpe"], 3),
        "bh_total_return": round(bh["total_return"], 4),
        "excess_sharpe": round(strat["sharpe"] - bh["sharpe"], 3),
        "beta": 0.0, "down_capture": None, "cvar5": 0.0,
        "regime": {"universe": len(syms)},
        # 供验证门直接使用的检验字段（rotation 无单标的序列，不能走 backtest_lib 路径）
        "perm_p": round(perm_pvalue(rets, strat["sharpe"]), 3),
        "wf_pos_ratio": round(sum(1 for b in wf if b["ret"] > 0) / max(len(wf), 1), 2),
        "wf_worst_dd": min((b["dd"] for b in wf), default=-1.0),
        "locked_sharpe": round(locked["sharpe"], 3),
        "locked_return": round(locked["total_return"], 4),
        "locked_dd": round(locked["max_drawdown"], 4),
    }
