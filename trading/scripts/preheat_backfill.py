#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""U4 -- preheat backfill for the PIT universe (independent of the main loop).

Why this exists (施工总纲 §4.2⑧ / §5 U4)
---------------------------------------
The main loop cannot fill the cache: `DATA_TOPUP_MAX_PAGES=30` means a full
5-year 5m series (526 pages) takes ~18 cycles per symbol per timeframe.  And
`agent/data.py::_binance_fapi_tf` accumulates the whole series in memory
(~150-250 MB for 5m x 5y) before writing -- unacceptable next to a service
capped at MemoryMax=1200M on a 3.7 GB box.

So this tool is:
  * **independent**  -- stdlib only, does not import production code, does not
    go through the main loop; one run is reproducible and produces a manifest;
  * **streaming**    -- writes CSV page by page, never holds the series;
  * **polite**       -- mirrors data.py pacing, with 429/418 exponential
    backoff and a hard abort on 418 (IP ban);
  * **idempotent**   -- a symbol/timeframe already at the cache-reuse bar
    (85% of TF_TARGET_BARS, per data.py:596) is skipped, so re-running is safe;
  * **disk-guarded** -- aborts before writing if free space drops under the floor.

Target bar (decided 2026-09-18, 施工总纲 §4.2⑧): fill to the *cache-reuse*
bar, i.e. >= 85% of TF_TARGET_BARS -- that is what data.py actually checks, and
it stops the engine from re-fetching every cycle.  Measured cost for the
48-symbol set x 4 timeframes: ~36,300 pages / ~2.6 GB / ~1.7 h sequential.

Usage
-----
    python3 - --schedule <state/universe_schedule.json> \
              --out-dir /home/ubuntu/trading/data/crypto_perp \
              --tf 5m --tf 15m --tf 1h --tf 4h [--dry-run]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = "https://fapi.binance.com"
UA = "universe-preheat/1.0 (research; read-only)"
PAGE = 1000                       # == agent/data.py pacing
BASE_SLEEP = 0.08                 # == agent/data.py pacing
TF_MIN = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "4h": 240, "1d": 1440}
TF_TARGET = {tf: int(5 * 365.25 * 1440 // m) for tf, m in TF_MIN.items()}
REUSE_RATIO = 0.85                # == data.py:596 full_enough
DISK_FLOOR_MB = 1500              # abort below this much free space
START = "2021-09-17"              # == local 5-year window start


def reuse_target(tf):
    return int(TF_TARGET[tf] * REUSE_RATIO)


def count_rows(path):
    if not os.path.isfile(path):
        return -1
    with open(path, "r", encoding="utf-8") as f:
        return max(0, sum(1 for _ in f) - 1)


def should_skip(path, tf):
    """已在 cache-reuse 档 ⇒ 跳过（幂等）。"""
    n = count_rows(path)
    if n < 0:
        return False, 0
    return n >= reuse_target(tf), n


def free_mb(path):
    st = os.statvfs(os.path.dirname(os.path.abspath(path)) or ".")
    return st.f_bavail * st.f_frsize / (1024.0 * 1024.0)


def get_klines(sym, tf, start_ms, sleep_s, stats):
    """单页请求，带 429/418 退避。418 = IP 封禁 ⇒ 立即中止。"""
    url = "%s/fapi/v1/klines?symbol=%s&interval=%s&startTime=%d&limit=%d" % (
        BASE, urllib.parse.quote_plus(sym), tf, start_ms, PAGE)
    delay = 2.0
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 418:
                raise RuntimeError("HTTP 418 (IP ban) —— 立即中止，勿再试") from e
            if e.code == 429:
                stats["rate_limited"] += 1
                time.sleep(delay)
                delay *= 2
                continue
            raise
        except (urllib.error.URLError, ValueError, TimeoutError):
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("klines 连续失败 %s@%s" % (sym, tf))


def fmt_ts(ms, tf):
    d = datetime.fromtimestamp(int(ms) / 1000.0, tz=timezone.utc)
    return d.strftime("%Y-%m-%d") if tf == "1d" else d.strftime("%Y-%m-%dT%H:%M+00:00")


def backfill_symbol_tf(sym, tf, outdir, start_dt, sleep_s, stats, disk_floor_mb):
    """流式回填一个 (symbol, tf)。返回 dict 摘要。**不把行情留在内存。**"""
    path = os.path.join(outdir, tf, sym + ".csv")
    skip, have = should_skip(path, tf)
    if skip:
        return {"symbol": sym, "tf": tf, "action": "skip", "rows": have,
                "target": reuse_target(tf)}
    tmp = path + ".tmp"
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    if free_mb(tmp) < disk_floor_mb:
        raise RuntimeError("磁盘余量低于 %.0f MB，中止" % disk_floor_mb)

    target = TF_TARGET[tf]
    now_ms = int(time.time() * 1000)
    cur = int(start_dt.timestamp() * 1000)
    rows = 0
    nbytes = 0
    t0 = time.time()
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        f.write("ts,open,high,low,close,volume,taker_buy\n")
        while rows < target:
            kl = get_klines(sym, tf, cur, sleep_s, stats)
            if not kl:
                break
            for b in kl:                       # 逐页落盘，不攒
                if int(b[0]) + TF_MIN[tf] * 60000 > now_ms:
                    continue                    # 丢弃未收盘 bar（同 data.py P1-4）
                f.write("%s,%s,%s,%s,%s,%s,%s\n" % (
                    fmt_ts(b[0], tf), b[1], b[2], b[3], b[4], b[5], b[9]))
                rows += 1
            nbytes = f.tell()
            last_ms = int(kl[-1][0])
            if len(kl) < PAGE or last_ms >= now_ms - 60000:
                break
            cur = last_ms + 1
            if free_mb(tmp) < disk_floor_mb:
                f.flush()
                raise RuntimeError("磁盘余量低于 %.0f MB，中止（已写 %d 行于 %s.tmp）"
                                   % (disk_floor_mb, rows, tmp))
            time.sleep(sleep_s)
    if rows == 0:
        os.remove(tmp)
        return {"symbol": sym, "tf": tf, "action": "empty", "rows": 0, "target": reuse_target(tf)}
    os.replace(tmp, path)                      # 原子落位
    return {"symbol": sym, "tf": tf, "action": "write", "rows": rows,
            "target": reuse_target(tf), "bytes": nbytes,
            "seconds": round(time.time() - t0, 1)}


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_preheat_set(schedule_path):
    """预热集 = 排程里出现过的标的并集（施工总纲 §4.2⑦）。"""
    with open(schedule_path, encoding="utf-8") as f:
        sched = json.load(f)
    out = []
    for b in sched.get("buckets") or []:
        for s in b.get("symbols") or []:
            if s not in out:
                out.append(s)
    return out


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="U4 preheat backfill (independent)")
    ap.add_argument("--schedule", default=os.path.normpath(os.path.join(
        here, "..", "trading", "state", "universe_schedule.json")))
    ap.add_argument("--out-dir", default=os.path.normpath(os.path.join(
        here, "..", "trading", "data", "crypto_perp")))
    ap.add_argument("--tf", action="append", default=None,
                    help="repeatable; default 5m,15m,1h,4h")
    ap.add_argument("--sleep", type=float, default=BASE_SLEEP)
    ap.add_argument("--start", default=START)
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 个标的（0=全部，冒烟用）")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    tfs = args.tf or ["5m", "15m", "1h", "4h"]

    syms = load_preheat_set(args.schedule)
    if args.limit:
        syms = syms[: args.limit]
    start_dt = datetime.strptime(args.start, "%Y-%m-%d").replace(tzinfo=timezone.utc)

    print("=" * 92)
    print("U4 PREHEAT  preheat_set=%d  tfs=%s  reuse_bar=85%% of TF_TARGET_BARS" % (len(syms), tfs))
    print("  out     : %s" % args.out_dir)
    print("  schedule: %s" % args.schedule)
    print("  pacing  : sleep=%.2fs (== data.py) + 429/418 exponential backoff, 418 aborts" % args.sleep)
    print("  dry_run : %s" % args.dry_run)
    print("=" * 92)

    stats = {"rate_limited": 0}
    manifest, done, skipped, failed = [], 0, 0, []
    for i, sym in enumerate(syms, 1):
        for tf in tfs:
            if args.dry_run:
                path = os.path.join(args.out_dir, tf, sym + ".csv")
                skip, have = should_skip(path, tf)
                print("  %3d/%-3d %-16s %-4s %s (have=%s need>=%d)"
                      % (i, len(syms), sym, tf, "SKIP" if skip else "FETCH", have, reuse_target(tf)))
                continue
            try:
                r = backfill_symbol_tf(sym, tf, args.out_dir, start_dt, args.sleep, stats,
                                       DISK_FLOOR_MB)
            except RuntimeError as exc:
                failed.append("%s@%s: %s" % (sym, tf, exc))
                print("  %3d/%-3d %-16s %-4s FAILED %s" % (i, len(syms), sym, tf, exc))
                if "418" in str(exc):
                    print("!! IP 封禁，整体中止（已完成 %d，见 manifest）" % done)
                    break
                continue
            if r["action"] == "skip":
                skipped += 1
            elif r["action"] == "write":
                done += 1
            manifest.append(r)
            print("  %3d/%-3d %-16s %-4s %-5s rows=%-7d target>=%d%s"
                  % (i, len(syms), sym, tf, r["action"], r["rows"], r["target"],
                     (" %.1fs" % r["seconds"]) if r.get("seconds") else ""))
        if failed and any("418" in x for x in failed):
            break

    if not args.dry_run:
        mp = os.path.join(args.out_dir, "preheat_manifest.json")
        with open(mp, "w", encoding="utf-8") as f:
            json.dump({"generated_at": datetime.now(timezone.utc).isoformat(),
                       "schedule": os.path.abspath(args.schedule),
                       "start": args.start, "reuse_ratio": REUSE_RATIO,
                       "preheat_set": len(syms), "written": done, "skipped": skipped,
                       "failed": failed, "rate_limited": stats["rate_limited"],
                       "results": manifest}, f, ensure_ascii=False, indent=1)
        print("-" * 92)
        print("manifest: %s" % mp)

    print("-" * 92)
    print("written=%d  skipped(already at bar)=%d  failed=%d  429_backoffs=%d"
          % (done, skipped, len(failed), stats["rate_limited"]))
    if failed:
        print("failed -> " + "; ".join(failed[:8]))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
