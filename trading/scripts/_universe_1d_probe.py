#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""prod data/universe_1d 只读清点（闸门10 前置，验收方 #40 三 派发，2026-09-18）。

只读：不写任何文件、不触网。输出全部实测值。
在 prod 上运行方式（工作区）：
  ssh ... 'cd /home/ubuntu/trading && python3 -' < scripts/_universe_1d_probe.py
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "agent"))
import config  # noqa: E402

# 与 universe_regen.py:103 同一解析式：Path(config.D_DATA)/"universe_1d"
root = os.path.join(config.D_DATA, "universe_1d")
print("解析路径（universe_regen 口径）: %s" % os.path.abspath(root))
print("存在: %s  isdir: %s" % (os.path.exists(root), os.path.isdir(root)))

if not os.path.isdir(root):
    # 兼容检查：也许排成 <root>/<tf>/<sym>.csv
    alt = os.path.join(config.D_DATA, "universe_1d", "1d")
    print("备选 layouts 检查: %s exists=%s" % (alt, os.path.exists(alt)))
    sys.exit(0)

files = sorted(glob.glob(os.path.join(root, "*.csv")))
sub = sorted(glob.glob(os.path.join(root, "*", "*.csv")))
print("顶层 *.csv 数 = %d ；子目录形式 *.csv 数 = %d" % (len(files), len(sub)))
target = files or sub
if sub and not files:
    print("layout = <root>/<tf>/<sym>.csv，tf 目录: %s" %
          sorted(set(os.path.dirname(f) for f in sub)))


def last_ts(path):
    """取末行 ts 列（容错 ms/s/ISO）。"""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 4096))
            tail = f.read().decode("utf-8", "replace").strip().splitlines()
        if not tail:
            return None, size
        last = tail[-1]
        ts = last.split(",")[0].strip().strip('"')
        return ts, size
    except OSError as e:
        return "ERR:%s" % e, 0


def norm_date(ts):
    if not ts or ts.startswith("ERR"):
        return ts
    try:
        v = float(ts)
        if v > 1e12:  # ms
            import datetime
            return datetime.datetime.utcfromtimestamp(v / 1000.0).date().isoformat()
        if v > 1e8:   # s
            import datetime
            return datetime.datetime.utcfromtimestamp(v).date().isoformat()
    except ValueError:
        pass
    return ts[:10]


total_bytes = 0
syms = {}
print()
print("%-16s %10s %12s  %s" % ("symbol", "bytes", "rows~", "latest_bar_date"))
for p in target:
    name = os.path.basename(p)[:-4]
    ts, size = last_ts(p)
    # 行数：粗计（1d 文件小，直接数换行）
    try:
        with open(p, "rb") as f:
            rows = max(0, f.read().count(b"\n") - 1)
    except OSError:
        rows = -1
    total_bytes += size
    syms[name] = norm_date(ts)
    print("%-16s %10d %12d  %s" % (name, size, rows, syms[name]))

print()
print("标的数 = %d ；总字节 = %d (%.1f MB)" % (len(syms), total_bytes, total_bytes / 1e6))
dates = sorted(set(d for d in syms.values() if d and not d.startswith("ERR")))
print("最新 bar 日期: min=%s max=%s" % (dates[0] if dates else "-", dates[-1] if dates else "-"))

# 与排程 union 对照（prod state/universe_schedule.json 只读）
sched_p = os.path.join(os.getcwd(), "state", "universe_schedule.json")
if os.path.exists(sched_p):
    with open(sched_p, encoding="utf-8") as f:
        sched = json.load(f)
    bs = sched.get("buckets", [])
    us = set()
    uq = set()
    for b in bs:
        us |= set(b.get("symbols", []))
        uq |= set(b.get("qualified", []))
    print("排程 buckets=%d  union(symbols)=%d  union(qualified)=%d"
          % (len(bs), len(us), len(uq)))
    have = set(syms)
    print("缓存集 == union(symbols)? %s" % (have == us,))
    print("缓存有而 symbols 无: %s" % sorted(have - us))
    print("symbols 有而缓存缺: %s" % sorted(us - have))
    # 48 集合里最新 bar 是否够新（重生成需要近 30d 数据）
    stale = {s: d for s, d in syms.items() if d and d < "2026-09-15"}
    print("cache 日期 < 2026-09-15 的标的: %s" % (sorted(stale.items()) or "无"))
else:
    print("prod %s 不存在（跳过 union 对照）" % sched_p)
