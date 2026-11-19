#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""拉取 Binance 官方归档 metrics（OI / 多空比 / taker 比），2021-01 起。

数据源：data.binance.vision/futures/um/daily/metrics/{SYM}/{SYM}-metrics-{YYYY-MM-DD}.zip
产物：data/flow_long/metrics/{SYM}.csv
      ts,oi_contracts,oi_usdt,top_acct_ls,top_pos_ls,global_acct_ls,taker_ls

★ 落盘纪律（v2 修复，v1 的教训）：
  1. 每 FLUSH_EVERY 条完成就落盘 —— v1 是每 20000 条，导致 13k 天数据全在内存、
     RSS 涨到 2.0 GB，差点 OOM 且崩溃即全丢。
  2. **"已完成"标记只在数据真的写进 CSV 之后才写** —— v1 是收到就写，
     中断会留下"标记说下过了、文件里没有"的永久空洞，续传时直接跳过。
"""
import argparse
import concurrent.futures as cf
import csv
import io
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile

BASE = "https://data.binance.vision/data/futures/um/daily/metrics"
OUT = os.path.expanduser("~/trading/data/flow_long/metrics")
STATE = os.path.expanduser("~/trading/data/flow_long/_done.txt")
SYMS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT", "NEARUSDT",
        "ZECUSDT", "BNBUSDT", "LINKUSDT", "UNIUSDT", "XRPUSDT"]
COLS = ["ts", "oi_contracts", "oi_usdt", "top_acct_ls", "top_pos_ls",
        "global_acct_ls", "taker_ls"]
FLUSH_EVERY = 200


def daterange(start, end):
    from datetime import date, timedelta
    y, m, d = map(int, start.split("-"))
    y2, m2, d2 = map(int, end.split("-"))
    cur, last = date(y, m, d), date(y2, m2, d2)
    while cur <= last:
        yield cur.isoformat()
        cur += timedelta(days=1)


def fetch(sym, day, retries=3):
    url = "%s/%s/%s-metrics-%s.zip" % (BASE, sym, sym, day)
    for i in range(retries):
        try:
            raw = urllib.request.urlopen(url, timeout=30).read()
            z = zipfile.ZipFile(io.BytesIO(raw))
            text = z.read(z.namelist()[0]).decode("utf-8", "replace")
            rows = []
            for r in csv.DictReader(io.StringIO(text)):
                rows.append([
                    (r.get("create_time") or "").strip(),
                    r.get("sum_open_interest", ""),
                    r.get("sum_open_interest_value", ""),
                    r.get("count_toptrader_long_short_ratio", ""),
                    r.get("sum_toptrader_long_short_ratio", ""),
                    r.get("count_long_short_ratio", ""),
                    r.get("sum_taker_long_short_vol_ratio", ""),
                ])
            return ("ok", sym, day, rows)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return ("missing", sym, day, None)
            time.sleep(0.5 * (i + 1))
        except Exception:
            time.sleep(0.5 * (i + 1))
    return ("fail", sym, day, None)


def flush(pending):
    """先写数据，再写标记。返回本次写入的天数。"""
    if not pending:
        return 0
    by_sym = {}
    for sym, day, rows in pending:
        by_sym.setdefault(sym, []).append((day, rows))
    written = 0
    for sym, items in by_sym.items():
        p = os.path.join(OUT, sym + ".csv")
        need_header = not (os.path.exists(p) and os.path.getsize(p) > 0)
        with open(p, "a", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            if need_header:
                w.writerow(COLS)
            for day, rows in items:
                if rows:
                    for r in rows:
                        w.writerow(r)
                written += 1
    # 数据落盘之后才写完成标记
    with open(STATE, "a", encoding="utf-8") as sf:
        for sym, day, _ in pending:
            sf.write("%s|%s\n" % (sym, day))
    print("  [flush] %d 天已落盘" % written, flush=True)
    return written


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2021-01-01")
    ap.add_argument("--end", default="2026-10-31")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--syms", default=",".join(SYMS))
    args = ap.parse_args()

    syms = [s.strip() for s in args.syms.split(",") if s.strip()]
    os.makedirs(OUT, exist_ok=True)
    done = set()
    if os.path.exists(STATE):
        done = set(x.strip() for x in open(STATE, encoding="utf-8") if x.strip())

    tasks = [(s, d) for s in syms for d in daterange(args.start, args.end)
             if "%s|%s" % (s, d) not in done]
    print("待下载 = %d （已完成 %d）" % (len(tasks), len(done)), flush=True)

    pending = []
    stat = {"ok": 0, "missing": 0, "fail": 0}
    t0 = time.time()
    n_done = 0
    try:
        with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(fetch, s, d): (s, d) for s, d in tasks}
            for fut in cf.as_completed(futs):
                kind, sym, day, rows = fut.result()
                stat[kind] += 1
                n_done += 1
                if kind in ("ok", "missing"):
                    pending.append((sym, day, rows))
                if len(pending) >= FLUSH_EVERY:
                    flush(pending)
                    pending = []
                if n_done % 1000 == 0:
                    el = time.time() - t0
                    rate = n_done / el if el else 0
                    print("  进度 %d/%d  %.1f/s  剩约 %.0f 分钟  ok=%d miss=%d fail=%d"
                          % (n_done, len(tasks), rate,
                             (len(tasks) - n_done) / rate / 60 if rate else 0,
                             stat["ok"], stat["missing"], stat["fail"]), flush=True)
    finally:
        flush(pending)
    print("完成 %s 用时 %.1f 分钟" % (stat, (time.time() - t0) / 60), flush=True)


if __name__ == "__main__":
    main()
