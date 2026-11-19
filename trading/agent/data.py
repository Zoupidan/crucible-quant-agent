"""行情数据层：多周期(5m/15m/1h/4h/1d) + 5年以上历史 + 增量缓存复用。

设计要点（D-015 永续限定纪律，2026-08-24 董事会拍板）：
- 只专注合约本身：加密行情唯一主源 = Binance USDT-M 永续(fapi)。旧现货链
  (Binance spot/Coinbase/Kraken)退役出链——现货价混入永续序列会在切换点产生假缺口，
  违反「同一根K线 OHLC 同口径」铁律。宁可 stale，不混口径。
- fapi K 线自带 taker_buy(第10字段,主动买量) → 缓存 7 列，供 CVD(主动买卖流)计算；
  现货源无此字段也是退役原因之一。
- 合约原生数据：资金费率全历史(fapi fundingRate)、跨所基差(Binance vs OKX 永续，
  跨所数据是引入其他交易所的唯一例外场景；OKX Agent 开放生态 okx/agent-trade-kit
  等仅作参考，能在 Binance 拿到的数据一律只走 Binance)。
- 每个周期独立缓存 data/crypto_perp/{tf}/{symbol}.csv（新 kind：与旧 spot 混源缓存
  隔离，首次接入全量重拉，之后增量补齐），刷新时只补缺失的新K线。
- 质量检查：缺口/异常跳变/零成交量标记，透传到回测结果
- 失败降级链：远端失败 → 旧缓存（标 stale）→ 拒绝返回合成数据（回测层自己跳过该标的该周期，
  不再造假数据——2026-08-16 方法论升级：宁可缺数据，不可用假数据）
"""
import logging
import csv
from collections import deque
import datetime as dt
import json
import os
import math
import time
import urllib.error
import urllib.request

from config import (CRYPTO_STALE_TF, D_DATA, DATA_CLASH_HOST, DATA_CLASH_PORT,
                    DATA_CONNECT_PROBE_S, DATA_DIRECT_TIMEOUT_S,
                    DATA_RELAY_HEALTH_URL, DATA_RELAY_URL, DATA_ROUTE_TTL_S,
                    DATA_TOPUP_MAX_PAGES, DATA_TOPUP_MIN_GAP_S,
                    STOCK_STALE_DAYS, TF_TARGET_BARS, TF_MINUTES)

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) trading-research-agent/2.0"}

log = logging.getLogger("data")

# ---------- 数据路由（第一性原理：按可用性选路，短超时快失败） ----------
# 路由优先级（用户拍板）：① clash 可达→本地代理 ② clash 不可达→经SSH隧道用服务器中继
# ③ 都不行→直连+硬短超时。路由决策缓存 TTL，避免每根K线都探测。
_route_cache = {"t": 0.0, "mode": "direct", "opener": None}

def _tcp_probe(host, port, timeout):
    try:
        import socket
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False

def _proxy_opener():
    ph = urllib.request.ProxyHandler({
        "http": f"http://{DATA_CLASH_HOST}:{DATA_CLASH_PORT}",
        "https": f"http://{DATA_CLASH_HOST}:{DATA_CLASH_PORT}"})
    return urllib.request.build_opener(ph)

def _relay_fetch(relay_url, url, timeout):
    """经服务器中继取 URL（服务器在港直连交易所）。中继返回上游原始 body。"""
    from urllib.parse import quote
    req = urllib.request.Request(f"{relay_url}?u={quote(url, safe='')}", headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

def _route():
    """返回按优先级排序的路由 [(mode, opener), ...]。

    第一性原理：路由=管道，实测谁通得快用谁（auto=健康候选做一次小请求计时排序），
    而非教条固定顺序；DATA_ROUTE_ORDER=clash|relay|direct 可强制覆盖。
    请求失败时 _fetch_json 沿序降级。决策缓存 DATA_ROUTE_TTL_S。"""
    import time as _t
    now = _t.time()
    if _route_cache.get("order") and now - _route_cache["t"] < DATA_ROUTE_TTL_S:
        return _route_cache["order"]

    proxy_ok = _tcp_probe(DATA_CLASH_HOST, DATA_CLASH_PORT, DATA_CONNECT_PROBE_S)
    relay_ok = False
    try:
        with urllib.request.urlopen(urllib.request.Request(DATA_RELAY_HEALTH_URL),
                                    timeout=1.5) as r:
            relay_ok = (r.status == 200)
    except Exception:  # noqa: BLE001
        pass

    order_env = os.environ.get("DATA_ROUTE_ORDER", "relay")   # 实测: 香港中继最快最稳(直连交易所); clash 对K线批量拉取慢且易失败, 作备选
    probe_url = "https://api.binance.com/api/v3/ping"
    if order_env in ("clash", "relay", "direct"):
        prio = {"clash": ["proxy", "relay", "direct"],
                "relay": ["relay", "proxy", "direct"],
                "direct": ["direct"]}[order_env]
        okmap = {"proxy": proxy_ok, "relay": relay_ok}
        ranked = [m for m in prio if m == "direct" or okmap.get(m)]
    else:  # auto：小探测实测延迟排序，失败者沉底，direct 永远兜底
        timed = []
        if proxy_ok:
            t0 = _t.time()
            ok = True
            try:
                with _proxy_opener().open(urllib.request.Request(probe_url, headers=UA),
                                          timeout=4):
                    pass
            except Exception:  # noqa: BLE001
                ok = False
            if ok:
                timed.append((_t.time() - t0, "proxy"))
        if relay_ok:
            t0 = _t.time()
            ok = True
            try:
                _relay_fetch(DATA_RELAY_URL, probe_url, 4)
            except Exception:  # noqa: BLE001
                ok = False
            if ok:
                timed.append((_t.time() - t0, "relay"))
        timed.sort()
        ranked = [m for _, m in timed] + ["direct"]

    order = []
    for m in ranked:
        opener = _proxy_opener() if m == "proxy" else None
        order.append((m, opener))
    _route_cache.update(t=now, order=order)
    log.info("data_route order=%s proxy_ok=%s relay_ok=%s",
             [m for m, _ in order], proxy_ok, relay_ok)
    return order


def _fetch_json(url, timeout=30):
    last = None
    for mode, opener in _route():
        try:
            if mode == "relay":
                return _relay_fetch(DATA_RELAY_URL, url, timeout)
            eff_timeout = timeout if mode == "proxy" else min(timeout,
                                                              DATA_DIRECT_TIMEOUT_S)
            req = urllib.request.Request(url, headers=UA)
            open_fn = opener.open if opener else urllib.request.urlopen
            with open_fn(req, timeout=eff_timeout) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001 —— 本路失败沿序降级下一路
            last = e
            log.warning("fetch_fail mode=%s host=%s err=%s; degrade",
                        mode, urllib.parse.urlsplit(url).hostname,
                        type(e).__name__)
            continue
    raise last if last else urllib.error.URLError("no data route available")


def _epoch(ts_str):
    if "T" in ts_str:
        d = dt.datetime.fromisoformat(ts_str)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.timestamp()
    return dt.datetime.fromisoformat(ts_str + "T00:00:00+00:00").timestamp()

def _iso(epoch_s, tf):
    d = dt.datetime.fromtimestamp(float(epoch_s), dt.timezone.utc)
    return d.date().isoformat() if tf == "1d" else d.isoformat(timespec="minutes")

def _bar(epoch_s, o, h, l, c, v, tf, taker=None):
    row = {"ts": _iso(epoch_s, tf), "open": float(o), "high": float(h),
           "low": float(l), "close": float(c), "volume": float(v)}
    if taker is not None and taker != "":
        row["taker_buy"] = round(float(taker), 8)
    return row

def _target_for(kind, tf):
    """加密货币目标5年；美股日线10年≈2520个交易日（EODHD有数十年历史，覆盖多轮牛熊）。"""
    return 2520 if (kind == "stocks") else TF_TARGET_BARS[tf]

# ---------- Binance USDT-M 永续（唯一加密主源，D-015：只专注合约本身） ----------
# fapi K 线 12 字段，第 10 字段(index 9)=takerBuyBaseAssetVolume(主动买量)——CVD 原料。
# 已退市标的(LUNA/FTT 等)历史仍可查，黑天鹅样本不丢。1000根/页翻页。

def _drop_unclosed(uniq, tf, now_ms):
    """P1-4 单一实现：丢弃最后一根未收盘 bar（open+tf 未到 now ⇒ 进行中）。

    2026-09-13 审计 P1-4 修复引入；否则"抓取时刻快照"入缓存且 old-wins 合并
    令其永久冻结（前视/重绘）。2026-09-14 修复 639c067(P1-4) 引入的类型错：
    _bar() 的 "ts" 是 _iso() 文本不是 epoch 数字，必须用 _epoch() 还原再比较。
    2026-11-11 AUDIT-M-2：判据提取为本函数（**单一实现**），主链 crypto /
    现货旁路 get_spot_bars / flow 旁路 get_flow_series 三处共用——兄弟函数
    各自复制判据已被实证必然漂移（spot/flow 两处漏同步即本轮审计缺陷）。
    """
    tf_ms = TF_MINUTES.get(tf, 1) * 60 * 1000
    out = list(uniq)
    while out and _epoch(out[-1]["ts"]) * 1000.0 + tf_ms > now_ms:
        out.pop()
    return out

def _binance_fapi_tf(pair, tf, since_epoch, max_pages=200):
    sym = pair.upper()
    target = TF_TARGET_BARS.get(tf, 2000)
    now_ms = int(time.time() * 1000)
    start_ms = int(since_epoch * 1000)
    rows = []
    curr_start = start_ms
    guard = 0
    while guard < max_pages and len(rows) < target:
        guard += 1
        url = (f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}"
               f"&interval={tf}&startTime={curr_start}&limit=1000")
        try:
            j = _fetch_json(url, timeout=15)
        except Exception:
            raise ValueError(f"fapi 请求失败 {sym}@{tf}")  # 无备源：诚实降级到 stale 链路
        if not j or not isinstance(j, list):
            break
        for b in j:
            rows.append(_bar(b[0] / 1000.0, b[1], b[2], b[3], b[4], b[5], tf,
                             taker=b[9]))
        last_ms = j[-1][0]
        if len(j) < 1000 or last_ms >= now_ms - 60000:
            break
        curr_start = last_ms + 1
        time.sleep(0.08)

    seen, uniq = set(), []
    for r in rows:
        if r["ts"] not in seen:
            seen.add(r["ts"])
            uniq.append(r)
    # 2026-09-13 审计 P1-4：丢弃未收盘 bar（含 639c067 类型错修复史，注释随
    # 实现迁入 _drop_unclosed）。2026-11-11 AUDIT-M-2：判据迁入单一实现。
    uniq = _drop_unclosed(uniq, tf, now_ms)
    # 2026-09-13 审计 P1-5 修复：仅空响应才判异常。旧"<50 根 raise"使增量
    # 场景（1h/4h/1d 死区内 <50 根）永远 raise → 缓存以 ≥50 根为步长跳变刷新。
    if not uniq:
        raise ValueError(f"binance_perp empty {pair}@{tf}")
    return uniq[-target:]

# ---------- OKX 永续（仅跨所数据场景使用，D-015 例外；免 key 公共端点） ----------
# /market/history-candles 返回降序，用 after=<最旧ts> 向更老翻页；末根 confirm=0 为未收盘 bar，丢弃。
# OKX K 线无主动买卖拆分（这也是跨所之外不依赖 OKX 的原因之一）。

OKX_BAR = {"5m": "5m", "15m": "15m", "1h": "1H", "4h": "4H", "1d": "1D"}

def _okx_inst(symbol):
    return f"{symbol[:-4]}-USDT-SWAP"

def okx_swap_klines(symbol, tf, since_epoch, max_pages=30):
    inst = _okx_inst(symbol)
    bar = OKX_BAR.get(tf)
    if bar is None:
        raise ValueError(f"okx 不支持 {tf}")
    oldest = ""
    rows = {}
    guard = 0
    while guard < max_pages:
        guard += 1
        url = (f"https://www.okx.com/api/v5/market/history-candles?instId={inst}"
               f"&bar={bar}&limit=100" + (f"&after={oldest}" if oldest else ""))
        j = _fetch_json(url, timeout=20)
        data = j.get("data") or []
        if not data:
            break
        for b in data:
            if len(b) > 8 and b[8] == "0":
                continue  # 未收盘
            rows[b[0]] = _bar(int(b[0]) / 1000.0, b[1], b[2], b[3], b[4], b[5], tf)
        oldest = data[-1][0]
        if int(data[-1][0]) <= since_epoch * 1000:
            break
        time.sleep(0.2)
    out = [rows[k] for k in sorted(rows) if int(k) / 1000 >= since_epoch]
    if len(out) < 50:
        raise ValueError(f"okx too few {inst}@{tf}: {len(out)}")
    return out

def basis_path(symbol, tf):
    return D_DATA / "basis" / tf / f"{symbol}.csv"

def get_cross_basis(symbol, tf="4h", max_pages=30):
    """跨所基差率（D-015 跨所例外）：binance永续close/okx永续close - 1（%）。
    只在两所重叠时间戳上对齐，增量合并缓存 data/basis/{tf}/{symbol}.csv(ts,basis_pct)。
    返回 (rows, note)。消费方后续接入；先让数据积累起来。"""
    mine, note = get_bars(symbol, tf)
    if not mine:
        return [], f"no-local:{note}"
    since = _epoch(mine[0]["ts"])
    theirs = okx_swap_klines(symbol, tf, since, max_pages=max_pages)
    okx_by_ts = {}
    # okx_swap_klines 返回 _bar dict（ts 已按本所口径格式化），直接按 ts 对齐
    for r in theirs:
        okx_by_ts[r["ts"]] = r["close"]
    path = basis_path(symbol, tf)
    cached = _load_cache(path)
    merged = {r["ts"]: r for r in cached}
    new_n = 0
    for r in mine:
        oc = okx_by_ts.get(r["ts"])
        if not oc:
            continue
        b = round((float(r["close"]) / float(oc) - 1.0) * 100.0, 6)
        if r["ts"] not in merged:
            new_n += 1
        merged[r["ts"]] = {"ts": r["ts"], "basis_pct": b}
    out = [merged[k] for k in sorted(merged)]
    if out:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["ts", "basis_pct"])
            w.writeheader()
            w.writerows(out)
    return out, f"basis:{len(out)}点(+{new_n}) vs OKX {_okx_inst(symbol)}"

# ---------- 合约原生数据：资金费率全历史（fapi fundingRate，1000条/页） ----------

FUNDING_EPOCH_DEFAULT_MS = 1567900800000   # BTCUSDT 永续上线日附近；各标的自动从其首条起拉

def funding_path(symbol):
    return D_DATA / "funding" / f"{symbol}.csv"

def get_funding(symbol, max_pages=400):
    """资金费率历史（合约原生成本，永续专属）。增量翻页缓存 funding/{symbol}.csv(ts,funding_rate)。
    返回 rows。注意：资金费率尚未接入回测撮合成本（待董事会拍板），当前仅供特征/研究。"""
    path = funding_path(symbol)
    cached = _load_cache(path)
    rows = list(cached)
    if cached:
        since_ms = int((_epoch(cached[-1]["ts"]) + 1) * 1000)
    else:
        since_ms = FUNDING_EPOCH_DEFAULT_MS
    guard = 0
    while guard < max_pages:
        guard += 1
        url = (f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={symbol}"
               f"&startTime={since_ms}&limit=1000")
        try:
            j = _fetch_json(url, timeout=20)
        except Exception:  # noqa: BLE001
            break
        if not isinstance(j, list) or not j:
            break
        seen = {r["ts"] for r in rows}
        for e in j:
            ts = _iso(int(e["fundingTime"]) / 1000.0, "1h")
            if ts not in seen:
                seen.add(ts)
                rows.append({"ts": ts, "funding_rate": float(e["fundingRate"])})
        if len(j) < 1000:
            break
        since_ms = int(j[-1]["fundingTime"]) + 1
        time.sleep(0.12)
    rows.sort(key=lambda r: _epoch(r["ts"]))
    if rows and len(rows) != len(cached):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["ts", "funding_rate"])
            w.writeheader()
            w.writerows(rows)
    return rows

# ---------- 合约原生数据：情绪/持仓流通用前向累积（futures/data/*，均仅~30天深度） ----------
# D-021 扩展：OI/主动买卖比/大户与全市场多空比统一采集，布局随 K 线：
# data/flow/{kind}/{tf}/{symbol}.csv；增量翻页渐进填充（数据量随周期自适应）。

FLOW_SERIES = {
    "oi": ("openInterestHist",
           {"oi": "sumOpenInterest", "oi_value": "sumOpenInterestValue"},
           "持仓量（派发识别：价涨OI不增）"),
    "taker_ls": ("takerlongshortRatio",
                 {"ratio": "buySellRatio", "buy_vol": "buyVol", "sell_vol": "sellVol"},
                 "主动买卖量比（订单流核心）"),
    "top_pos_ls": ("topLongShortPositionRatio",
                   {"long_acct": "longAccount", "short_acct": "shortAccount",
                    "lsr": "longShortRatio"},
                   "大户持仓多空比"),
    "top_acct_ls": ("topLongShortAccountRatio",
                    {"long_acct": "longAccount", "short_acct": "shortAccount",
                     "lsr": "longShortRatio"},
                    "大户账户多空比"),
    "global_acct_ls": ("globalLongShortAccountRatio",
                       {"long_acct": "longAccount", "short_acct": "shortAccount",
                        "lsr": "longShortRatio"},
                       "全市场账户多空比（散户情绪反向参考）"),
}
_FLOW_OK_TF = {"5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d"}

def flow_path(kind, tf, symbol):
    return D_DATA / "flow" / kind / tf / f"{symbol}.csv"

def get_flow_series(symbol, kind, tf="1h", max_pages=6):
    """futures/data 免费情绪/持仓序列的通用前向累积采集器。
    端点仅约30天历史深度（D-015 当初搁置 OI 的原因），策略为渐进填充、攒一天是一天；
    周期跟随 CRYPTO_TFS（端点支持 5m~1d）。尚未接入回测特征列（插件签名升级另议）。"""
    if kind not in FLOW_SERIES:
        raise ValueError(f"未知 flow 序列: {kind}")
    endpoint, fields, _desc = FLOW_SERIES[kind]
    tf = tf if tf in _FLOW_OK_TF else "1h"
    path = flow_path(kind, tf, symbol)
    cached = _load_cache(path)
    rows = {r["ts"]: r for r in cached}
    since_ms = (int((_epoch(cached[-1]["ts"]) + 1) * 1000) if cached
                else int(time.time() * 1000) - 29 * 86400 * 1000)
    guard = 0
    while guard < max_pages:
        guard += 1
        url = (f"https://fapi.binance.com/futures/data/{endpoint}"
               f"?symbol={symbol}&period={tf}&startTime={since_ms}&limit=500")
        try:
            j = _fetch_json(url, timeout=20)
        except Exception:  # noqa: BLE001
            break
        if not isinstance(j, list) or not j:
            break
        for e in j:
            ts = _iso(int(e["timestamp"]) / 1000.0, tf)
            if ts in rows:
                continue
            row = {"ts": ts}
            for col, src in fields.items():
                row[col] = float(e[src])
            rows[ts] = row
        if len(j) < 500:
            break
        since_ms = int(j[-1]["timestamp"]) + 1
        time.sleep(0.12)
    merged = sorted(rows.values(), key=lambda r: _epoch(r["ts"]))
    # AUDIT-M-2：flow 旁路同判据（末根为进行中聚合期，快照值会永久冻结）
    merged = _drop_unclosed(merged, tf, int(time.time() * 1000))
    if merged and len(merged) != len(cached):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["ts"] + list(fields))
            w.writeheader()
            w.writerows(merged)
    return merged

def get_open_interest(symbol, tf="1h", max_pages=6):
    """兼容包装：OI = flow 序列之一。"""
    return get_flow_series(symbol, "oi", tf=tf, max_pages=max_pages)

# ---------- 现货K线：仅作「现货-合约价差」原料，口径隔离，绝不入回测价格链路 ----------
# 枪十七 C-07「现货不认价」（2026-08-26 董事会指令交由进化层研究评判）：合约冲新高而
# 现货不跟 = 无真实买盘，派发前兆。源 = data-api.binance.vision（Binance 官方行情
# 公开镜像，免 key）。D-015 同口径铁律不受影响：现货序列是独立数据集（同 basis_/flow_），
# 永续回测价格链仍唯一走 fapi。现货符号无 1000X 命名（1000PEPEUSDT↔PEPEUSDT），
# 缓存文件保持合约命名以便与永续 ts 直接对齐。

def spot_symbol(symbol):
    return symbol[4:] if symbol.startswith("1000") else symbol

def spot_path(tf, symbol):
    return D_DATA / "spot" / tf / f"{symbol}.csv"

def get_spot_bars(symbol, tf="1h", max_pages=14):
    """Binance 现货K线（价差研究专用数据集，非回测源）。增量合并缓存 spot/{tf}/{symbol}.csv。
    首次接入只取近 45 天（价差判别力研究以近期市场结构为准，不背 5 年全历史），之后增量。"""
    tf = tf if tf in TF_MINUTES else "1h"
    path = spot_path(tf, symbol)
    cached = _load_cache(path)
    if cached and (time.time() - _epoch(cached[-1]["ts"])) <= CRYPTO_STALE_TF.get(tf, 86400):
        return cached
    curr = int((_epoch(cached[-1]["ts"]) - TF_MINUTES[tf] * 60) * 1000) if cached \
        else int(time.time() * 1000) - 45 * 86400 * 1000
    now_ms = int(time.time() * 1000)
    rows = list(cached)
    seen = {r["ts"] for r in rows}
    guard = 0
    while guard < max_pages:
        guard += 1
        url = (f"https://data-api.binance.vision/api/v3/klines?symbol={spot_symbol(symbol)}"
               f"&interval={tf}&startTime={curr}&limit=1000")
        try:
            j = _fetch_json(url, timeout=15)
        except Exception:  # noqa: BLE001 —— 失败即返回已得部分（stale 链路自会兜底）
            break
        if not isinstance(j, list) or not j:
            break
        for b in j:
            ts = _iso(b[0] / 1000.0, tf)
            if ts not in seen:
                seen.add(ts)
                rows.append(_bar(b[0] / 1000.0, b[1], b[2], b[3], b[4], b[5], tf))
        last_ms = j[-1][0]
        if len(j) < 1000 or last_ms >= now_ms - TF_MINUTES[tf] * 60000:
            break
        curr = last_ms + 1
        time.sleep(0.08)
    rows.sort(key=lambda r: _epoch(r["ts"]))
    # AUDIT-M-2：旁路同样丢弃未收盘 bar（公共端点末根恒"进行中"，否则快照冻结）
    rows = _drop_unclosed(rows, tf, now_ms)
    if len(rows) != len(cached):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=_CACHE_FIELDS, restval="")
            w.writeheader()
            w.writerows(rows)
    return rows

def get_spot_perp_basis(symbol, tf="1h"):
    """现货-合约价差率：basis_pct=(永续close/现货close-1)*100，仅在重叠 ts 上对齐。
    缓存 basis_spot/{tf}/{symbol}.csv(ts,basis_pct)。返回 (rows, note)。消费方=进化层研究。"""
    perp, note = get_bars(symbol, tf)
    if not perp:
        return [], f"no-local:{note}"
    spot = {r["ts"]: float(r["close"]) for r in get_spot_bars(symbol, tf)}
    path = D_DATA / "basis_spot" / tf / f"{symbol}.csv"
    cached = {r["ts"]: r for r in _load_cache(path)}
    new_n = 0
    for r in perp:
        sc = spot.get(r["ts"])
        if sc is None:
            continue
        b = round((float(r["close"]) / sc - 1.0) * 100.0, 6)
        if r["ts"] not in cached:
            new_n += 1
        cached[r["ts"]] = {"ts": r["ts"], "basis_pct": b}
    out = [cached[k] for k in sorted(cached)]
    if out and new_n:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["ts", "basis_pct"])
            w.writeheader()
            w.writerows(out)
    return out, f"basis_spot:{len(out)}点(+{new_n}) spot={spot_symbol(symbol)}"

# ---------- 美股日线（EODHD demo，10年） ----------

def _eodhd_demo_daily(symbol, since_epoch):
    j = _fetch_json(f"https://eodhistoricaldata.com/api/eod/{symbol}.US"
                    f"?api_token=demo&fmt=json&order=a&from="
                    f"{dt.datetime.fromtimestamp(since_epoch, dt.timezone.utc).date().isoformat()}")
    # 金融铁律：同一根K线的所有价格必须同口径。EODHD 的 open/high/low 未复权、
    # adjusted_close 复权——必须用 close/adjusted_close 比例同步复权 open/high/low，
    # 否则拆股/分红处出现 ±300% 假缺口（2026-08-16 实测 AAPL 1018 根被污染）。
    rows = []
    for r in j:
        if not r.get("close") or not r.get("adjusted_close"):
            continue
        factor = r["adjusted_close"] / r["close"]
        rows.append(_bar(dt.datetime.strptime(r["date"], "%Y-%m-%d").timestamp(),
                         r["open"] * factor, r["high"] * factor, r["low"] * factor,
                         r["adjusted_close"], r["volume"], "1d"))
    if len(rows) < 200:
        raise ValueError(f"eodhd too few: {len(rows)}")
    return rows[-_target_for("stocks", "1d"):]

def _yahoo_daily(symbol, since_epoch):
    j = _fetch_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
                    f"?range=10y&interval=1d")
    res = j["chart"]["result"][0]
    ts = res.get("timestamp") or []
    q = res["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(ts):
        c = q["close"][i]
        if c is None:
            continue
        rows.append(_bar(t, q["open"][i] or c, q["high"][i] or c,
                         q["low"][i] or c, c, q["volume"][i] or 0, "1d"))
    return rows

# ---------- 缓存（增量复用的核心） ----------

def _cache_path(kind, tf, symbol):
    return D_DATA / kind / tf / f"{symbol}.csv"

def _load_cache(path):
    try:
        with open(path, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        # 2026-09-13 审计 P1-3：残行（截断/损坏）行关键字段缺失时按空缓存处理，
        # 触发全量重拉自愈，而不是让 None 流到下游 float() 崩溃
        if rows and any((not r.get("ts")) or (not r.get("close")) for r in rows[-5:]):
            return []
        return rows
    except (OSError, csv.Error, TypeError, ValueError):
        return []


def _load_cache_tail(path, window):
    """只物化缓存**尾部** window 行，并返回真实总行数 —— (rows, total)。

    2026-09-18 路线丙：与 _load_cache 的关系是
        _load_cache_tail(p, W)[0] == _load_cache(p)[-W:]
    逐元素相等（同一个 csv.DictReader 的迭代序，每行都是新建的普通 dict），
    但内存与耗时只与 W 成正比：不再为了取尾部 10 万行，把 263 万行全造成 dict
    再丢掉 96%。实测 1m：`list(DictReader)`=119.8s/1002MB →
    `deque(maxlen=100000)`=18.0s/96MB（脚本 t_bound.py，服务同款 cgroup）。

    total 是流式计数的**真实总行数**，供调用方沿用"够不够多/够不够新"的原始判据——
    切不可用 len(rows) 代替，否则窗口读会被误判成"缓存太短"而触发全量重拉。
    残行自愈判据仍作用于尾部窗口的最后 5 行，那正是它本就要检查的区域。
    """
    buf = deque(maxlen=max(1, int(window)))
    total = 0
    try:
        with open(path, encoding="utf-8") as f:
            for rec in csv.DictReader(f):
                buf.append(rec)
                total += 1
    except (OSError, csv.Error, TypeError, ValueError):
        return [], 0
    rows = list(buf)
    if rows and any((not r.get("ts")) or (not r.get("close")) for r in rows[-5:]):
        return [], 0
    return rows, total


def _cache_reuse(cached, n_cached, target, stale_s, now):
    """缓存复用判据的**单一实现**（全量路径与窗口快路径共用，防两处口径漂移）。

    "够新 且 数量达标（85%）或源历史深度受限但已达一半（partial 源不反复重拉）"。
    返回 (fresh_enough, full_enough, partial_ok)；后两者供调用方做 mtime 守卫判断。
    """
    full_enough = n_cached >= int(target * 0.85)
    partial_ok = n_cached >= int(target * 0.5)
    fresh_enough = bool(cached) and ((full_enough or partial_ok)
                                    and (now - _epoch(cached[-1]["ts"])) <= stale_s)
    return fresh_enough, full_enough, partial_ok

_CACHE_FIELDS = ["ts", "open", "high", "low", "close", "volume", "taker_buy"]

def _save_cache(path, rows):
    """2026-09-13 审计 P1-3：原子落盘（tmp(pid 唯一)+os.replace），防进程被杀/竞态留截断文件。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    try:
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=_CACHE_FIELDS, restval="")
            w.writeheader()
            w.writerows(rows)
        os.replace(tmp, path)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

def _merge(old, new):
    # 2026-09-13 审计 P1-5 连带优化：增量刷新常态化后（P1-5 废除 50 根门槛），
    # 每 cycle 都会 merge 50 万行——纯追加（new 全部晚于 old 末根）走 O(N) 快速路径，
    # 省去每轮 50 万行 set 构建 + 全量排序；仅重叠/乱序时回退全量合并。
    if old and new:
        try:
            last_old = _epoch(old[-1]["ts"])
            first_new = min(_epoch(r["ts"]) for r in new)
            if first_new > last_old:
                return old + list(new)
        except (KeyError, TypeError, ValueError):
            pass
    seen = {r["ts"] for r in old}
    out = list(old) + [r for r in new if r["ts"] not in seen]
    out.sort(key=lambda r: _epoch(r["ts"]))
    return out

def quality(rows, tf):
    """数据质量检查：缺口/跳变/零量。返回 flag 字符串。"""
    if len(rows) < 100:
        return "insufficient"
    ival = TF_MINUTES[tf] * 60
    tol = ival * (7 if tf == "1d" else 6)  # 日线容忍节假日；盘中容忍维护窗口
    gaps = jumps = zerov = 0
    for i in range(1, len(rows)):
        d = _epoch(rows[i]["ts"]) - _epoch(rows[i - 1]["ts"])
        if d > tol:
            gaps += 1
        ret = float(rows[i]["close"]) / float(rows[i - 1]["close"]) - 1
        if abs(ret) > 0.30:
            jumps += 1
        if float(rows[i]["volume"]) <= 0:
            zerov += 1
    parts = []
    if gaps:
        parts.append(f"gaps={gaps}")
    if jumps:
        parts.append(f"jumps={jumps}")
    if zerov:
        parts.append(f"zerovol={zerov}")
    return ",".join(parts) if parts else "ok"

def get_bars(symbol, tf, window=None):
    """统一入口。返回 (rows, note)。note 含来源/新鲜度/质量。
    加密只走 Binance USDT-M 永续（D-015）；不再返回合成数据——数据拿不到就如实报告，
    回测层跳过。

    window（2026-09-18 路线丙）：**样本窗口的唯一读取入口**。
    - window=None：行为与历史完全一致（1d 行情、审计脚本等非环上消费方走这条）。
    - window=N  ：只物化尾部 N 行——1m 实测 119.8s/1002MB → 18.0s/96MB；且返回行数
      收敛为 ≤N，使 backtest_lib 的 search / locked 两侧拿到**同一个 rows**，恢复
      backtest_lib.py:35 写明的"locked 段从未进入 search 视野"留出集不变量。
    窗口值必须取自 config.window_rows(tf)；调用点不得自行硬编码或再截断。
    """
    w = 0
    if window is not None:
        try:
            w = int(window)
        except (TypeError, ValueError):
            w = 0
    if w > 0:
        fast = _try_windowed_cache(symbol, tf, w)
        if fast is not None:
            return _mark_window_shortfall(fast, symbol, tf, w)
        # 需刷新/合并 → 退回全量路径（_merge/_save_cache 会把内容写回缓存，
        # 若用"只剩窗口"的 rows 参与，必然把缓存截断 ⇒ 数据丢失）
        rows, note = _get_bars_full(symbol, tf)
        return _mark_window_shortfall(
            (rows[-w:] if len(rows) > w else rows, note), symbol, tf, w)
    return _get_bars_full(symbol, tf)


# AUDIT-M-3（2026-11-11）：窗口不足告警的进程内去重计数器 (symbol,tf) -> 次数。
# 动机：journal 实测 144 条/天多为同键重复（backtest/optimize/control/challenge
# 多批重复读同一窗口），D-112 自定义的失效模式是"告警噪声训练人忽略告警"。
# 仅进程内聚合（worker 每片一进程，跨片聚合属 M-3b/独立立项）；note 字段语义不变。
_shortfall_seen = {}

def _mark_window_shortfall(pair, symbol, tf, window):
    """取数产能达不到窗口上限时**必须留痕**（铁律 14③ 三件套：标来源 + 产物写明 + log.warning）。

    ⚠️ `window` 是**上限、不是配额**（`get_bars` 自身 docstring：「只物化尾部 N 行…返回行数
    收敛为 ≤N」；`config.py:679` 称 100,000 为「历史基线」）⇒ **「行数 < window」本身不是缺陷**。
    真机实测（生产 53 标的 × 4 周期）：1h/4h **53/53 全部取不满**（`TF_TARGET_BARS` 的 5 年
    目标 = 1h 43,830 / 4h 10,957，结构性低于 cap 100,000）。**按「n < window 就告警」判会
    每轮刷屏** ⇒ 那比不判更糟（把警告变成噪声，训练所有人忽略警告）。故判据分两档：

    - `n >= min(window, _target_for(kind, tf))`：**产能之内**，静默返回（正常情形）。
    - `n <  floor`：**真的丢了数据**（标的退市/晚上市/取数失败）⇒ note 加标记 + log.warning。

    修的方向是**显式化、不是 fail-closed**（D-110 的教训：方向不能照抄，须看退化到底伪不
    伪造「通过」）。这些行**是真的**，只是少；Sharpe/回撤不可跨窗口长度横比，但**拒绝返回**
    会让研究吞吐归零——那是把如实反映的短样本当缺陷。**缺的是可见性，不是许可。**
    `config.window_rows(tf)` 与 `TF_TARGET_BARS` **都不动**（前者是口径真源，后者是取数产能）。

    快/慢两条返回路径**共用本函数**——判据只能有一份实现，否则两处口径必然漂移。
    """
    rows, note = pair
    n = len(rows)
    kind = "crypto_perp" if str(symbol).upper().endswith("USDT") else "stocks"
    floor = min(int(window), _target_for(kind, tf))
    if n >= floor:
        return rows, note
    miss = (1.0 - n / float(floor)) * 100.0
    mark = "short-window:%d/%d(-%.0f%%)" % (n, floor, miss)
    seen_key = (str(symbol), str(tf))
    seen_cnt = _shortfall_seen.get(seen_key, 0) + 1
    _shortfall_seen[seen_key] = seen_cnt
    if seen_cnt == 1 or seen_cnt % 50 == 0:
        rep = "" if seen_cnt == 1 else "（同键第 %d 次重复，已聚合）" % seen_cnt
        log.warning("data 取数不足 %s@%s：实得 %d 行 < 产能 %d 行（缺 %.0f%%，上限 %d）"
                    "⇒ 本次评估的样本期短于其他候选，Sharpe 不可与之横比%s",
                    symbol, tf, n, floor, miss, window, rep)
    return rows, ("%s,%s" % (note, mark)) if note else mark


def _try_windowed_cache(symbol, tf, window):
    """窗口快路径：缓存命中时只物化尾部 window 行。
    需要刷新/合并时返回 None，由调用方退回全量路径。"""
    kind = "crypto_perp" if symbol.upper().endswith("USDT") else "stocks"
    if kind == "stocks" and tf != "1d":
        return [], "unsupported: 美股免费源无盘中历史（Yahoo被IP封锁）"
    stale_s = CRYPTO_STALE_TF.get(tf, 86400) if kind == "crypto_perp" else STOCK_STALE_DAYS * 86400
    target = _target_for(kind, tf)
    path = _cache_path(kind, tf, symbol)
    cached, n_cached = _load_cache_tail(path, window)
    now = time.time()
    fresh, _full, _part = _cache_reuse(cached, n_cached, target, stale_s, now)
    if fresh:
        return cached, f"cache[{quality(cached, tf)}]"
    return None


def _get_bars_full(symbol, tf):
    """全量路径：原 get_bars 实现，逐行为保持不变（负责刷新/合并/降级链）。
    说明：缓存命中时的 quality() 标注在此路径上覆盖全量行；窗口路径只覆盖窗口内——
    窗口语义下后者才是"实际被使用的那段数据"的质量，属预期差异。"""
    kind = "crypto_perp" if symbol.upper().endswith("USDT") else "stocks"
    if kind == "stocks" and tf != "1d":
        return [], "unsupported: 美股免费源无盘中历史（Yahoo被IP封锁）"
    stale_s = CRYPTO_STALE_TF.get(tf, 86400) if kind == "crypto_perp" else STOCK_STALE_DAYS * 86400
    target = _target_for(kind, tf)
    path = _cache_path(kind, tf, symbol)
    cached = _load_cache(path)
    now = time.time()
    # 缓存复用判定：够新 且 数量达标（85%）或源历史深度受限但已达一半（partial 源不反复重拉）
    # 判据实现收敛到 _cache_reuse（与窗口快路径共用，防两处口径漂移）
    fresh_enough, full_enough, partial_ok = _cache_reuse(
        cached, len(cached), target, stale_s, now)
    if fresh_enough:
        return cached, f"cache[{quality(cached, tf)}]"
    if full_enough or partial_ok:
        # 最小刷新间隔守卫（第一性原理：一个 cycle 内主回测/-opt/-ctrl/-challenge
        # 多批进程重复刷新同一数据集 = 纯浪费。缓存文件 mtime 在间隔内 → 直接用本地，
        # 代价是K线尾部最多滞后 DATA_TOPUP_MIN_GAP_S，远小于任何回测时间粒度影响）。
        try:
            age = now - os.path.getmtime(path)
            if age < DATA_TOPUP_MIN_GAP_S:
                log.debug("fresh_skip %s@%s age=%.0fs n=%d",
                          symbol, tf, age, len(cached))
                return cached, f"cache[fresh-skip {age:.0f}s][{quality(cached, tf)}]"
        except OSError:
            pass
        since = _epoch(cached[-1]["ts"]) - TF_MINUTES[tf] * 60  # 完整缓存→只增量补新
    elif cached:
        # 增量纪律（用户拍板：本地有历史就绝不重拉全量）。
        # 旧的 50% 阈值会把"部分历史"(上市较晚的山寨/中断过的回填)判成短缓存，
        # 导致每次触碰都从 5 年前全量下载——纯浪费，c336 批次 878s 实测放大。
        # 现在：一律从最后缓存K线向前重叠一格小步补齐，逐轮把缺口填到现在；
        # 全窗口拉取只属于"空缓存"的首次接入。
        since = _epoch(cached[-1]["ts"]) - TF_MINUTES[tf] * 60
    else:
        # 空缓存首次接入（D-015 换源后所有 crypto_perp 数据集从这里起步）
        since = time.time() - int(5.5 * 365.25 * 86400)
    # D-015：加密链只有一个源——Binance 永续。无现货备源：混口径=造假，宁可 stale。
    chain = ([_binance_fapi_tf] if kind == "crypto_perp"
             else [_eodhd_demo_daily, _yahoo_daily])
    err = None
    for fetcher in chain:
        try:
            kwargs = {"max_pages": DATA_TOPUP_MAX_PAGES} if kind == "crypto_perp" else {}
            new = (fetcher(symbol, tf, since, **kwargs) if kind == "crypto_perp"
                   else fetcher(symbol, since))
            # 2026-09-13 审计 P1-5 修复：增量刷新接受 ≥1 根（旧 ≥50 根门槛使
            # 1h/4h/1d 死区内永远 raise，缓存跳变式刷新）；数据质量由 quality() 标注
            if new:
                merged = _merge(cached, new)[-target:]
                _save_cache(path, merged)
                partial = "" if len(merged) >= int(target * 0.85) else ",partial"
                return merged, f"fresh:{fetcher.__name__}{partial}[{quality(merged, tf)}]"
        except Exception as e:  # noqa: BLE001 —— 链式降级
            err = e
            time.sleep(2)
    if cached:
        return cached, f"stale-cache[{quality(cached, tf)}](err:{type(err).__name__})"
    return [], f"unavailable:{type(err).__name__ if err else 'no-source'}"

def digest(symbol, tf, rows, note):
    """给 LLM 看的数据摘要（防爆：只给统计量）。"""
    closes = [float(r["close"]) for r in rows]
    n = len(closes)
    if not n:
        return f"{symbol}@{tf}: 无数据({note})"
    rets = [closes[i] / closes[i - 1] - 1 for i in range(1, n)]
    ppy = 525600 / TF_MINUTES[tf]  # 加密口径年化周期数
    ann_vol = math.sqrt(sum(r * r for r in rets) / max(len(rets), 1)) * math.sqrt(ppy)
    yrs = (n / ppy)
    return (f"{symbol}@{tf}: {n}根≈{yrs:.1f}年 {rows[0]['ts']}~{rows[-1]['ts']} "
            f"总涨幅={(closes[-1]/closes[0]-1)*100:.0f}% 年化波动={ann_vol*100:.0f}% 源={note}")

# 兼容旧接口（老代码调用 get_daily）
def get_daily(symbol):
    rows, note = get_bars(symbol, "1d")
    return rows, note
