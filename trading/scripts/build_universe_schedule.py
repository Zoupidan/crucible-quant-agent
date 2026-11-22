#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""U3 -- point-in-time universe schedule generator (pure stdlib, no prod imports).

Produces the file `state/universe_schedule.json` that `agent/universe.py` reads
in PIT mode (施工总纲 §5 U3 / §6 #8).

Contract with agent/universe.py
-------------------------------
Top level: {"generated_at", "source", "tf", "lookback_days", "n_target",
            "pool_size", "buckets": [...]}
Bucket:    {"t0", "t1", "as_of", "max_bar_ts", "symbols", "qualified", "rank"}

`symbols` = 入选的 top-N；`qualified` = **全部合格**标的（2026-09-18 M2 新增，
`max_bar_ts` 的取值口径就是它 —— (c) 层重算必须对齐到这个集合，不能只用 `symbols`）。

* `t0`/`t1` tile the timeline (t1 of bucket i == t0 of bucket i+1) so
  `universe.bucket_at()` never falls outside coverage until the schedule is
  deliberately allowed to expire.
* `max_bar_ts` = the open-time of the **last bar actually used** for that
  bucket's ranking.  This is the (a) layer of the anti-lookahead contract:
  `universe.validate_schedule` (b) checks `max_bar_ts + tf <= t0`, and a
  separate test (c) recomputes it from the raw CSVs.
* `as_of` = `max_bar_ts + tf` (the close instant of the last bar used), i.e.
  the honest data cutoff -- **not** a self-declared `t0`.  Declaring
  `as_of = t0` is exactly the loophole the probe's negative control #2
  demonstrates (`--demo-lookahead-soft`).

PIT invariant enforced here (fail-loud, no silent degradation)
--------------------------------------------------------------
Every bar used for a bucket's ranking must satisfy
    bar_ts + tf_duration <= t0        (bar already closed at t0)
and every *eligibility* input must be knowable at t0.  Violations raise.

Discipline: stdlib only; does NOT import production code (the *consumer* of
this file, agent/universe.py, is exercised by tests, not by this tool).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timedelta, timezone

TF_DELTA = {
    "1m": timedelta(minutes=1), "5m": timedelta(minutes=5),
    "15m": timedelta(minutes=15), "1h": timedelta(hours=1),
    "4h": timedelta(hours=4), "1d": timedelta(days=1),
}


class ScheduleError(Exception):
    """生成失败：响亮报错，绝不产出一份含前视或空洞的排程。"""


# ------------------------------------------------------------------ IO

def parse_ts(text):
    s = str(text or "").strip()
    if not s:
        raise ScheduleError("空时间戳")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    d = datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def discover(data_root, tf):
    d = os.path.join(data_root, tf)
    if not os.path.isdir(d):
        raise ScheduleError("数据目录不存在: %s" % d)
    out = []
    for name in sorted(os.listdir(d)):
        if name.lower().endswith(".csv"):
            out.append((name[:-4], os.path.join(d, name)))
    if not out:
        raise ScheduleError("%s 下没有 CSV" % d)
    return out


def load_daily(symbol, path):
    """流式读一个 CSV，聚合成 日 -> (成交额, 该日最大 bar.ts)。

    不把整份行情留在内存（见施工总纲 §4.2⑧ 第 3 条：data.py 的全量攒内存
    在 3.7 GB 机器上不可接受，本工具与回填工具同守此规）。
    """
    day_turnover = defaultdict(float)
    day_max_ts = {}
    first_ts = last_ts = None
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        need = {"ts", "close", "volume"}
        missing = need - set(reader.fieldnames or [])
        if missing:
            raise ScheduleError("%s 缺列 %s" % (path, sorted(missing)))
        has_qv = "quote_volume" in (reader.fieldnames or [])
        for row in reader:
            try:
                ts = parse_ts(row["ts"])
                vol = float(row["volume"])
                close = float(row["close"])
            except (TypeError, ValueError):
                continue
            turnover = None
            if has_qv:
                raw_qv = row.get("quote_volume")
                if raw_qv is not None and str(raw_qv).strip() != "":
                    try:
                        qv = float(raw_qv)
                        if qv > 0:
                            turnover = qv
                    except (TypeError, ValueError):
                        pass
            if turnover is None:
                turnover = vol * close
            day_turnover[ts.date()] += turnover
            prev = day_max_ts.get(ts.date())
            if prev is None or ts > prev:
                day_max_ts[ts.date()] = ts
            if first_ts is None or ts < first_ts:
                first_ts = ts
            if last_ts is None or ts > last_ts:
                last_ts = ts
    if first_ts is None:
        raise ScheduleError("%s 无有效行" % path)
    return {"symbol": symbol, "turnover": day_turnover, "max_ts": day_max_ts,
            "first_ts": first_ts, "last_ts": last_ts}


# ------------------------------------------------------------------ 核心

def month_starts(until, count):
    y, m = until.year, until.month
    out = []
    for _ in range(count):
        out.append(datetime(y, m, 1, tzinfo=timezone.utc))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return sorted(out)


def next_month(t):
    y, m = t.year, t.month
    m += 1
    if m == 13:
        y, m = y + 1, 1
    return datetime(y, m, 1, tzinfo=timezone.utc)


def build_bucket(syms, t0, lookback_d, min_coverage, tf, n_target):
    """对单个再平衡日 t0 排名。返回 (bucket, excluded)。

    所有输入在 t0 时刻可知；所有用到的 bar 均已收盘（强判据）。
    """
    delta = TF_DELTA[tf]
    d_lo = (t0 - timedelta(days=lookback_d)).date()
    d_hi = t0.date()
    window_start = datetime(d_lo.year, d_lo.month, d_lo.day, tzinfo=timezone.utc)
    expected = (d_hi - d_lo).days
    need = int(expected * min_coverage + 0.9999)

    ranked, excluded, max_used = [], [], None
    for sd in syms:
        tot = cov = 0
        mts = None
        for d, v in sd["turnover"].items():
            if d_lo <= d < d_hi:
                tot += v
                cov += 1
                ts = sd["max_ts"].get(d)
                if ts is not None and (mts is None or ts > mts):
                    mts = ts
        reason = None
        if cov == 0:
            reason = "窗口内无数据"
        elif tot <= 0:
            reason = "窗口内零成交额(不可交易)"
        elif sd["first_ts"] > window_start:
            reason = "窗口内新上市(无完整回看史)"
        elif cov < need:
            reason = "覆盖不足(数据提前终止=退市/停更)"
        if reason:
            excluded.append((sd["symbol"], reason, cov))
            continue
        ranked.append((sd["symbol"], tot))
        if mts is not None and (max_used is None or mts > max_used):
            max_used = mts

    if not ranked:
        raise ScheduleError("t0=%s 无任何合格标的，无法产出桶" % t0.isoformat())
    ranked.sort(key=lambda x: (-x[1], x[0]))

    # ★强判据：排名用到的最后一根 bar 必须已在 t0 收盘
    if max_used is None or max_used + delta > t0:
        raise ScheduleError(
            "t0=%s 前视违规: 排名用到的最后一根 bar %s +%s 未在 t0 前收盘"
            % (t0.isoformat(), max_used, tf))

    # ★2026-09-18 M2：`max_used` 的口径 = **全部合格标的**（`ranked`），
    #   不是入选的 top-N。qualified 落盘，供 (c) 层（tests/test_universe_schedule.py）
    #   用同一口径独立重算 —— 否则重算只能扫 `symbols`（入选集），
    #   与这里的量不是同一个，会假绿或假红。
    qualified = [s for s, _ in ranked]
    chosen = ranked[:n_target]
    max_bar_close = max_used + delta
    bucket = {
        "t0": t0.isoformat(),
        "t1": next_month(t0).isoformat(),
        "as_of": max_bar_close.isoformat(),
        "max_bar_ts": max_used.isoformat(),
        "symbols": [s for s, _ in chosen],
        "qualified": qualified,
        "rank": [{"symbol": s, "turnover": round(v, 2)} for s, v in ranked[:n_target]],
    }
    return bucket, excluded


def build(data_root, tf, lookback_d, n_target, months, min_coverage, source):
    pairs = discover(data_root, tf)
    syms = [load_daily(s, p) for s, p in pairs]
    global_last = max(s["last_ts"] for s in syms)

    t_list = month_starts(global_last, months)
    t_list = [t for t in t_list if t > min(s["first_ts"] for s in syms)
              + timedelta(days=lookback_d)]
    if not t_list:
        raise ScheduleError("数据跨度不足以构造再平衡日")

    # ★D-121（2026-10-01）：原实现把 t_list 封在 global_last **所在月**。而末桶 t1 =
    # next_month(t0) ⇒ 覆盖范围恒止于「数据末月的下一个月 1 日 00:00Z」。于是每个自然月
    # 都有一段**结构性空洞**：从该月 1 日 00:00Z 起、到「当月第一根收盘日线落库」为止，
    # bucket_at(now) 必抛 UniverseError。2026-10-01 生产实测：数据停在 09-18，末桶 t1 =
    # 2026-10-01T00:00Z，00:00Z 一到引擎即物理停产（1956 条覆盖范围错误 / 30 分钟 66 次重发）。
    #
    # 为什么这个桶**合法可构造**（不是把 t1 往后编）：回看窗 [t0-lookback, t0) 只需要 t0
    # **之前**的数据，而 t0 当月的日线此刻已收盘入库；`build_bucket` 自己的强前视判据
    # （max_used + TF <= t0）与 `selfcheck` 会把不合格的桶挡下来 —— 判据没放宽一寸。
    # 为什么**必须**多产一个月、不能只刷数据：单刷数据的话 global_last 停在当月末，
    # t_list 仍止于当月，末桶 t1 仍是本月 1 日 00:00Z ⇒ **当天照样过不了墙**。
    extra_t0 = next_month(global_last.replace(day=1, hour=0, minute=0, second=0,
                                             microsecond=0))
    if extra_t0 <= t_list[-1]:
        extra_t0 = None
    elif extra_t0 <= (min(s["first_ts"] for s in syms) + timedelta(days=lookback_d)):
        extra_t0 = None

    buckets, all_excluded, coverage_gap = [], {}, {}
    for t0 in t_list:
        b, exc = build_bucket(syms, t0, lookback_d, min_coverage, tf, n_target)
        buckets.append(b)
        if exc:
            all_excluded[t0.strftime("%Y-%m")] = exc

    if extra_t0 is not None:
        # 构造不出来要**留痕**（coverage_gap），不许悄悄少一个月 —— 那正是本次事故的形态。
        try:
            b, exc = build_bucket(syms, extra_t0, lookback_d, min_coverage, tf, n_target)
        except ScheduleError as exc:
            coverage_gap[extra_t0.strftime("%Y-%m")] = str(exc)
        else:
            buckets.append(b)
            t_list.append(extra_t0)
            if exc:
                all_excluded[extra_t0.strftime("%Y-%m")] = exc

    # 相邻桶 t0/t1 必须无缝衔接（t1[i] == t0[i+1]），否则 bucket_at 有空洞
    for i in range(1, len(buckets)):
        if parse_ts(buckets[i - 1]["t1"]) != parse_ts(buckets[i]["t0"]):
            raise ScheduleError("桶 %d 与 %d 衔接断裂" % (i - 1, i))

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "tf": tf,
        "lookback_days": lookback_d,
        "n_target": n_target,
        "pool_size": len(syms),
        "rebalances": len(buckets),
        "coverage": [t_list[0].strftime("%Y-%m"), t_list[-1].strftime("%Y-%m")],
        "excluded_summary": {k: len(v) for k, v in all_excluded.items()},
        # D-121：追加的那个再平衡日若构造不出来，原因**落进产物**（不许静默少一个月）。
        "coverage_gap": coverage_gap,
        "buckets": buckets,
    }


# ------------------------------------------------------------------ 自检

def selfcheck(schedule, tf):
    """产出后、落盘前的最后闸门。独立于 agent/universe.py（那由测试层负责）。"""
    delta = TF_DELTA[tf]
    bad = []
    buckets = schedule.get("buckets") or []
    if not buckets:
        raise ScheduleError("schedule 无桶")
    for i, b in enumerate(buckets):
        t0, t1 = parse_ts(b["t0"]), parse_ts(b["t1"])
        as_of, mbt = parse_ts(b["as_of"]), parse_ts(b["max_bar_ts"])
        if t1 <= t0:
            bad.append("桶%d t1<=t0" % i)
        if as_of > t0:
            bad.append("桶%d as_of>t0（软前视）" % i)
        if mbt + delta > t0:
            bad.append("桶%d max_bar_ts+%s > t0（硬前视）" % (i, tf))
        if not b["symbols"]:
            bad.append("桶%d symbols 空" % i)
        if len(set(b["symbols"])) != len(b["symbols"]):
            bad.append("桶%d symbols 重复" % i)
        # M2：合格集是入选集的超集，且 max_bar_ts 由合格集定
        q = b.get("qualified")
        if not q:
            bad.append("桶%d 缺 qualified（(c) 层无法按同口径重算）" % i)
        elif not set(b["symbols"]) <= set(q):
            bad.append("桶%d 入选集不是合格集的子集" % i)
    for i in range(1, len(buckets)):
        if parse_ts(buckets[i]["t0"]) < parse_ts(buckets[i - 1]["t1"]):
            bad.append("桶%d 与 %d 重叠" % (i - 1, i))
    if bad:
        raise ScheduleError("自检失败:\n  - " + "\n  - ".join(bad))
    return True


def _write_schedule_atomic(sched, out: str) -> None:
    """原子写排程产物（#43·二，2026-09-19）：同目录 tempfile + os.replace（同盘原子）。

    旧实现 `open(out, "w") + json.dump` 非原子：写中途崩溃（最现实 = 磁盘写满）会留
    半截 JSON，PIT 下 `universe_regen.py:153` 响亮 fail ⇒ 引擎停在 09-28/10-01 硬期限上。
    原子写把失败模式降级为「旧产物完整可解析，或写失败但目标文件未被触碰」。
    ⛔ 禁止先截断再写；写失败时清理 .tmp 残留后原样上抛（不许吞）。
    """
    d = os.path.dirname(out) or "."
    fd, tmp_path = tempfile.mkstemp(dir=d, prefix=".universe_schedule.", suffix=".json.tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(sched, f, ensure_ascii=False, indent=1, sort_keys=True)
        os.replace(tmp_path, out)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="U3 PIT universe schedule generator")
    ap.add_argument("--data-root",
                    default=os.path.normpath(os.path.join(here, "..", "trading", "data", "universe_1d")))
    ap.add_argument("--tf", default="1d", choices=sorted(TF_DELTA))
    ap.add_argument("--lookback-d", type=int, default=30)
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--months", type=int, default=60)
    ap.add_argument("--min-coverage", type=float, default=0.9)
    ap.add_argument("--out", default=os.path.normpath(os.path.join(
        here, os.pardir, "trading", "state", "universe_schedule.json")),
        help="输出路径（默认 <repo>/trading/state/universe_schedule.json，"
             "与 agent/universe.schedule_path() / preheat_backfill 的默认一致）")
    ap.add_argument("--print-head", type=int, default=3)
    args = ap.parse_args(argv)

    sched = build(args.data_root, args.tf, args.lookback_d, args.n,
                  args.months, args.min_coverage,
                  source="scripts/build_universe_schedule.py pool=PERPETUAL+TRADIFI_PERPETUAL(min_age_days>=120)")
    selfcheck(sched, args.tf)

    out = args.out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    _write_schedule_atomic(sched, out)

    print("=" * 88)
    print("U3 schedule generated")
    print("  out        : %s" % out)
    print("  pool       : %d   rebalances: %d   coverage: %s ~ %s"
          % (sched["pool_size"], sched["rebalances"], *sched["coverage"]))
    print("  tf=%s  lookback=%dd  N=%d  min_coverage=%.2f"
          % (args.tf, args.lookback_d, args.n, args.min_coverage))
    print("  selfcheck  : PASS（as_of<=t0 且 max_bar_ts+%s<=t0，%d 桶全部通过）"
          % (args.tf, sched["rebalances"]))
    gap = sched.get("coverage_gap") or {}
    if gap:
        # D-121：追加的那个再平衡日没构造出来 = 末桶 t1 已越过「当月 1 日 00:00Z」之后的
        # 那段结构性空洞，引擎到墙就会停产。必须打在运维眼前，不能只躺在 JSON 里。
        print("  ⚠ 覆盖空洞  : %d 个追加再平衡日构造失败（引擎在该月末 t1 之后会停产）" % len(gap))
        for k, v in sorted(gap.items()):
            print("      %s → %s" % (k, v))
    else:
        print("  覆盖空洞  : 无（末桶 t1=%s，已越出当月 1 日 00:00Z 的结构性空洞）"
              % sched["buckets"][-1]["t1"])
    print("-" * 88)
    for b in sched["buckets"][: args.print_head]:
        print("  %s ~ %s  as_of=%s  max_bar=%s" % (b["t0"][:10], b["t1"][:10],
                                                   b["as_of"][:10], b["max_bar_ts"][:10]))
        print("      %s" % ", ".join(b["symbols"]))
    print("  ...（共 %d 桶）" % sched["rebalances"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
