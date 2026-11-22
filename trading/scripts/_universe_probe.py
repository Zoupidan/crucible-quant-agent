#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只读侦察：Binance USDT-M 永续「成交量前 N」+ 上市日期 + 本地缓存准入评估。

只读：仅 2 次 GET（ticker/24hr、exchangeInfo），不改任何文件。
输出全部为实测值。
"""
import json
import os
import sys
import glob
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if not os.path.isfile(os.path.join(ROOT, "agent", "config.py")):
    cand = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trading")
    if os.path.isfile(os.path.join(cand, "agent", "config.py")):
        ROOT = cand
sys.path.insert(0, os.path.join(ROOT, "agent"))
import config  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (research-probe)"}
FAPI = "https://fapi.binance.com"
NOW_MS = int(time.time() * 1000)
ALLOWED_CONTRACT_TYPES = ("PERPETUAL", "TRADIFI_PERPETUAL")
STABLECOIN_BASES = frozenset({
    "USDC", "FDUSD", "USDE", "TUSD", "USDP", "DAI", "BUSD",
    "EUR", "AEUR", "USTC", "USD1", "BFUSD", "PYUSD", "RLUSD",
})


def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def filter_exchange_symbols(symbols):
    """Filter Binance exchangeInfo symbols to non-stablecoin USDT perpetual/TradFi contracts."""
    meta = {}
    for s in symbols or []:
        if s.get("quoteAsset") != "USDT":
            continue
        if s.get("contractType") not in ALLOWED_CONTRACT_TYPES:
            continue
        if (s.get("baseAsset") or "").upper() in STABLECOIN_BASES:
            continue
        meta[s["symbol"]] = {
            "onboard_ms": int(s.get("onboardDate") or 0),
            "status": s.get("status"),
            "contractType": s.get("contractType"),
        }
    return meta


def main():
    print("=" * 100)
    print("Binance USDT-M 永续成交量排名 + 上市日期 + 本地缓存准入  (采集时刻 %s)" %
          time.strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 100)

    info = get(FAPI + "/fapi/v1/exchangeInfo")
    meta = filter_exchange_symbols(info.get("symbols", []))
    print("USDT 永续合约总数 = %d" % len(meta))

    tick = get(FAPI + "/fapi/v1/ticker/24hr")
    rows = []
    for t in tick:
        sym = t.get("symbol")
        if sym not in meta:
            continue
        try:
            qv = float(t.get("quoteVolume") or 0)
            last = float(t.get("lastPrice") or 0)
        except (TypeError, ValueError):
            continue
        rows.append((sym, qv, last))
    rows.sort(key=lambda r: -r[1])
    print("有 24h 报价的 USDT 永续 = %d" % len(rows))

    # ---- 本地缓存覆盖 ----
    def cache_rows(sym, tf):
        p = os.path.join(ROOT, "data", "crypto_perp", tf, "%s.csv" % sym)
        if not os.path.isfile(p):
            return None
        n = 0
        try:
            with open(p, "rb") as f:
                n = f.read().count(b"\n")
        except OSError:
            return None
        return n - 1 if n > 0 else 0  # 减表头

    tfs = config.CRYPTO_TFS
    minbars = config.MIN_BARS_PER_TF
    print("\n准入闸门 MIN_BARS_PER_TF = %s" % minbars)
    print("缓存目标 TF_TARGET_BARS    = %s" % {t: config.TF_TARGET_BARS[t] for t in tfs})
    print("样本窗口 window_rows(tf)   = %s" % {t: config.window_rows(t) for t in tfs})

    hdr = "%-4s %-15s %10s %8s %9s  %-9s %s" % (
        "rk", "symbol", "24hVol(B$)", "price", "age(d)", "状态", "缓存行数 tf=" + "/".join(tfs))
    print("\n" + "=" * 100)
    print("■ 成交量前 20（含上市天数与本地缓存覆盖）")
    print("=" * 100)
    print(hdr)
    for i, (sym, qv, last) in enumerate(rows[:20]):
        ob = meta[sym]["onboard_ms"]
        age = (NOW_MS - ob) / 86400000.0 if ob else -1
        cs = []
        for tf in tfs:
            n = cache_rows(sym, tf)
            if n is None:
                cs.append("%s:-" % tf)
            else:
                ok = "ok" if n >= minbars.get(tf, 0) else "SHORT"
                cs.append("%s:%d%s" % (tf, n, "" if ok == "ok" else "(SHORT)"))
        print("%-4d %-15s %10.2f %8.4f %9.0f  %-9s %s" % (
            i + 1, sym, qv / 1e9, last, age, meta[sym]["status"], " ".join(cs)))

    print("\n" + "=" * 100)
    print("■ 当前 config.CRYPTO 的覆盖（对照）")
    print("=" * 100)
    for sym in config.CRYPTO:
        ob = meta.get(sym, {}).get("onboard_ms", 0)
        age = (NOW_MS - ob) / 86400000.0 if ob else -1
        cs = []
        for tf in tfs:
            n = cache_rows(sym, tf)
            cs.append("%s:%s" % (tf, "-" if n is None else n))
        rk = next((j + 1 for j, (s2, _, _) in enumerate(rows) if s2 == sym), None)
        print("  %-15s 排名=%-4s 上市=%.0f天前  %s" % (sym, rk, age, " ".join(cs)))

    print("\n" + "=" * 100)
    print("■ 数据目录里已有缓存的所有标的")
    print("=" * 100)
    d = os.path.join(ROOT, "data", "crypto_perp")
    for tf in tfs:
        fs = sorted(glob.glob(os.path.join(d, tf, "*.csv")))
        print("  %-5s %d 个: %s" % (tf, len(fs),
                                   ", ".join(os.path.basename(f)[:-4] for f in fs)))

    # 落地 JSON 供后续施工引用（写入 stdout 之外的文件由调用方决定，这里只打印）
    print("\n" + "=" * 100)
    print("■ 前10 名单（本次裁定依据，可复现）")
    print("=" * 100)
    top10 = [s for s, _, _ in rows[:10]]
    print("  " + json.dumps(top10, ensure_ascii=False))
    print("  quoteVolume(USDT) = " + json.dumps(
        {s: round(qv, 2) for s, qv, _ in rows[:10]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
