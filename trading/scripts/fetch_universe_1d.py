#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch 1d klines for a point-in-time *candidate pool* (read-only w.r.t. the repo).

Purpose
-------
Support the 施工总纲 §6 #7 ruling ("how large must the candidate pool N_cand be?").

The pool is defined by a **time-invariant** criterion -- Binance USDT-M perp
`onboardDate <= horizon` -- and NOT by any single-day turnover snapshot, so it
carries no look-ahead (see 施工总纲 §4).  This script then downloads the daily
bars needed to *demonstrate* that a pool of this size makes the monthly
top-N ranking non-degenerate, where a pool of 10 made it degenerate
(average fixed-point ratio 1.000, §4.2 (2)).

What it writes
--------------
`<out-dir>/<tf>/<SYMBOL>.csv` with the exact production header
    ts,open,high,low,close,volume,taker_buy
so that the *unmodified* `scripts/pit_universe_probe.py` can read the result.
It writes nothing else and touches no repository file.

Discipline
----------
* stdlib only; does NOT import production code;
* only public market-data GETs; no order entry, no account endpoints;
* intended to be pointed at a scratch dir such as /tmp/... so the production
  data mirror is left untouched.

Usage
-----
    python3 - --out-dir /tmp/u1d --tf 1d --start 2021-09-17 --years 5
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = "https://fapi.binance.com"
UA = "universe-1d-fetch/1.0 (research; read-only)"
MAX_PAGE = 1500
ALLOWED_CONTRACT_TYPES = ("PERPETUAL", "TRADIFI_PERPETUAL")
STABLECOIN_BASES = frozenset({
    "USDC", "FDUSD", "USDE", "TUSD", "USDP", "DAI", "BUSD",
    "EUR", "AEUR", "USTC", "USD1", "BFUSD", "PYUSD", "RLUSD",
})
DEFAULT_MIN_AGE_DAYS = 120
HEADER = "ts,open,high,low,close,volume,taker_buy,quote_volume"


def get_json(path, params=None, retries=4, timeout=25, opener=None):
    url = BASE + path
    if params:
        url += "?" + "&".join(
            "%s=%s" % (k, urllib.parse.quote_plus(str(v))) for k, v in params.items())
    open_fn = opener or urllib.request.urlopen
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with open_fn(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, urllib.error.HTTPError, ValueError,
                TimeoutError) as exc:
            last = exc
            time.sleep(1.0 * (attempt + 1))
    raise RuntimeError("GET %s failed: %s" % (path, last))


def eligible_pool(horizon, info=None, opener=None):
    """Time-invariant pool: USDT-M PERPETUAL + TRADIFI_PERPETUAL whose onboardDate <= horizon.

    Excludes stablecoin base assets. Non-TRADING contracts are kept on purpose --
    dropping them would be survivorship bias, and the local dataset already
    deliberately retains delisted samples (FTT/LUNA).
    """
    if info is None:
        info = get_json("/fapi/v1/exchangeInfo", opener=opener)
    pool, status = [], {}
    for s in info.get("symbols") or []:
        if s.get("contractType") not in ALLOWED_CONTRACT_TYPES or s.get("quoteAsset") != "USDT":
            continue
        if (s.get("baseAsset") or "").upper() in STABLECOIN_BASES:
            continue
        ms = s.get("onboardDate")
        if not ms:
            continue
        dt = datetime.fromtimestamp(int(ms) / 1000.0, tz=timezone.utc)
        if dt <= horizon:
            pool.append(s["symbol"])
            status[s["symbol"]] = s.get("status")
    pool.sort()
    return pool, status


def fetch_symbol(sym, tf, start_dt, end_ms, opener=None):
    rows, cur = [], int(start_dt.timestamp() * 1000)
    while cur < end_ms:
        kl = get_json("/fapi/v1/klines",
                      {"symbol": sym, "interval": tf, "startTime": cur,
                       "limit": MAX_PAGE}, opener=opener)
        if not kl:
            break
        for k in kl:
            rows.append(k)
        nxt = int(kl[-1][0]) + 1
        if nxt <= cur:
            break
        cur = nxt
        if len(kl) < MAX_PAGE:
            break
        time.sleep(0.12)
    # de-dup on open time, keep order
    seen, out = set(), []
    for k in rows:
        t = int(k[0])
        if t not in seen:
            seen.add(t)
            out.append(k)
    out.sort(key=lambda k: int(k[0]))
    return out


def fmt_ts(ms, tf):
    d = datetime.fromtimestamp(int(ms) / 1000.0, tz=timezone.utc)
    if tf == "1d":
        return d.strftime("%Y-%m-%d")
    return d.strftime("%Y-%m-%dT%H:%M+00:00")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fetch pool 1d klines (read-only)")
    ap.add_argument("--out-dir", required=True, help="scratch root; writes <out>/<tf>/*.csv")
    ap.add_argument("--tf", default="1d")
    ap.add_argument("--start", default="2021-09-17", help="window start, YYYY-MM-DD UTC")
    ap.add_argument("--min-age-days", type=int, default=DEFAULT_MIN_AGE_DAYS,
                    help="minimum listing age in days (default: 120)")
    ap.add_argument("--max", type=int, default=0, help="limit number of symbols (0 = all)")
    args = ap.parse_args(argv)

    now = datetime.now(timezone.utc)
    horizon = now - timedelta(days=args.min_age_days)
    start_dt = datetime.strptime(args.start, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    end_ms = int(now.timestamp() * 1000)

    pool, status = eligible_pool(horizon)
    if args.max:
        pool = pool[: args.max]

    outdir = os.path.join(os.path.abspath(args.out_dir), args.tf)
    os.makedirs(outdir, exist_ok=True)

    print("=" * 88)
    print("POOL 1D FETCH  tf=%s  start=%s  now=%s UTC" % (args.tf, args.start, now.strftime("%Y-%m-%d")))
    print("pool horizon: onboardDate <= %s (min_age_days=%d)" % (horizon.strftime("%Y-%m-%d"), args.min_age_days))
    print("pool size   : %d  (TRADING=%d, non-TRADING=%d)"
          % (len(pool), sum(1 for s in pool if status[s] == "TRADING"),
             sum(1 for s in pool if status[s] != "TRADING")))
    print("out dir     : %s" % outdir)
    print("=" * 88)

    manifest, failed = {}, []
    for i, sym in enumerate(pool, 1):
        try:
            kl = fetch_symbol(sym, args.tf, start_dt, end_ms)
        except RuntimeError as exc:
            failed.append((sym, str(exc)))
            print("  %3d/%-3d %-16s FAILED" % (i, len(pool), sym))
            continue
        if not kl:
            failed.append((sym, "no klines"))
            print("  %3d/%-3d %-16s EMPTY" % (i, len(pool), sym))
            continue
        path = os.path.join(outdir, sym + ".csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            f.write(HEADER + "\n")
            for k in kl:
                f.write("%s,%s,%s,%s,%s,%s,%s,%s\n" % (
                    fmt_ts(k[0], args.tf), k[1], k[2], k[3], k[4], k[5], k[9], k[7]))
        manifest[sym] = {"bars": len(kl),
                         "first": fmt_ts(kl[0][0], args.tf),
                         "last": fmt_ts(kl[-1][0], args.tf),
                         "status": status.get(sym)}
        if i % 10 == 0 or i == len(pool):
            print("  %3d/%-3d ... last=%s bars=%d" % (i, len(pool), sym, len(kl)))

    with open(os.path.join(os.path.abspath(args.out_dir), "manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump({"generated_at": now.isoformat(), "tf": args.tf,
                   "start": args.start, "horizon": horizon.date().isoformat(),
                   "min_age_days": args.min_age_days,
                   "pool_size": len(pool), "ok": len(manifest),
                   "failed": failed, "symbols": manifest}, f,
                  ensure_ascii=False, indent=1, sort_keys=True)

    print("-" * 88)
    print("written : %d/%d" % (len(manifest), len(pool)))
    if failed:
        print("failed  : %d -> %s" % (len(failed), ", ".join(s for s, _ in failed)))
    print("manifest: %s" % os.path.join(os.path.abspath(args.out_dir), "manifest.json"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
