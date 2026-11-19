#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""PIT（point-in-time）标的宇宙可行性探针 —— 纯标准库，零第三方依赖。

用途
----
回答一个可证伪的问题：**这份数据能不能支撑"每个再平衡日只用 <= t 的数据按
滚动 30 日成交额排名取前 N"？** 并把"前视"这件事变成可执行的断言，而不是口号。

它只读 CSV，不抓网络、不写任何文件、不 import 生产代码。

用法
----
    py -3.11 scripts/_pit_universe_probe.py --tf 1h
    py -3.11 scripts/_pit_universe_probe.py --tf 1h --top 5 --months 24
    py -3.11 scripts/_pit_universe_probe.py --demo-lookahead        # 反例 1：整窗前移一个月
    py -3.11 scripts/_pit_universe_probe.py --demo-lookahead-soft   # 反例 2：off-by-one 日 + as_of=t0

数据根默认取 <本脚本>/../trading/data/crypto_perp，可用 --data-root 覆盖。

-------------------------------------------------------------------- 成交额口径
生产 CSV 的列是 `ts,open,high,low,close,volume,taker_buy`（实测，见 data.py:602
的 `_CACHE_FIELDS`，以及 data.py:195 只取 b[1..5] 与 b[9]）。
**没有 quote_asset_volume（成交额）列** —— 抓取时 b[7] 已被丢弃。因此成交额只能
用 基础币成交量 × 价格 还原。本脚本默认 `volume × close`，可用 --price-mode 切
到 `volume × (h+l+c)/3`（更接近 bar 内 VWAP，但同样不是真值）。

-------------------------------------------------------------------- PIT 不变量
对每个再平衡日 t0，断言：
    **所有参与排名的 bar 都必须已经收盘**，即  max(bar.ts) + bar_duration <= t0
这是比"as_of <= t0"更强、也是唯一正确的口径：一根 ts=t0 的 1h bar 要到 t0+1h 才
收盘，拿它排名就是前视；而 universe.py:158 的 `as_of <= t0` 对这种情形**检查不出**
（生成器只要把 as_of 写成 t0 就能通过）。两个反例开关就是为了证明这一点。

-------------------------------------------------------------------- 资格规则
光"没有前视"不等于"排名诚实"。若某标的在 30 日窗口内只有 3 天数据（刚上市，
或已退市/停更），把它的 3 天成交额与别人的 30 天比，就是在制造偏差。因此对每个
t0 只在**合格标的**间排名：

    合格 <=> 窗口内有数据 且 首根 bar <= 窗口起点 且 覆盖天数 >= min_coverage * 窗口天数

首根 > 窗口起点 = 窗口内新上市（无完整回看史）；覆盖不足 = 数据提前终止（退市/
停更）。两者都在 t0 时刻**可知**，所以这条规则本身不含前视。被剔除的标的会逐月
打印，不静默丢弃。

退出码：0 = 正常；1 = PIT 不变量被违反（含预期内的反例）；2 = 输入不可用；3 = 反例未触发（探针失效）。
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

TF_DELTA = {
    "1m": timedelta(minutes=1),
    "5m": timedelta(minutes=5),
    "15m": timedelta(minutes=15),
    "1h": timedelta(hours=1),
    "4h": timedelta(hours=4),
    "1d": timedelta(days=1),
}


# ------------------------------------------------------------------ 基础

def parse_ts(text):
    """解析 CSV 时间戳为 aware UTC。支持 `2021-09-17T05:15+00:00` 与 `2021-09-17`。"""
    s = str(text).strip()
    if not s:
        raise ValueError("空时间戳")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    d = datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def month_starts(until, count):
    """返回 `until` 所在月及之前的 count 个"每月 1 日 00:00 UTC"，升序。"""
    y, m = until.year, until.month
    out = []
    for _ in range(count):
        out.append(datetime(y, m, 1, tzinfo=timezone.utc))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return sorted(out)


def fmt_usdt(x):
    """成交额人类可读：B/M/K。"""
    if x >= 1e9:
        return "%.2fB" % (x / 1e9)
    if x >= 1e6:
        return "%.1fM" % (x / 1e6)
    if x >= 1e3:
        return "%.1fK" % (x / 1e3)
    return "%.0f" % x


# ------------------------------------------------------------------ 载入

class SymbolData:
    def __init__(self, symbol, path):
        self.symbol = symbol
        self.path = path
        self.day_turnover = defaultdict(float)   # date -> 成交额合计
        self.day_max_ts = {}                     # date -> 该日最大的 bar.ts
        self.bars = 0
        self.first_ts = None
        self.last_ts = None
        self.zero_vol_bars = 0
        self.first_zero_ts = None      # 首个 volume==0 的 bar（退市后占位 bar 的起点）
        self.last_nonzero_ts = None    # 最后一根 volume>0 的 bar（真实交易终点）

    @property
    def days(self):
        return len(self.day_turnover)


def load_symbol(symbol, path, price_mode):
    sd = SymbolData(symbol, path)
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        needed = {"ts", "close", "volume"}
        missing = needed - set(fields)
        if missing:
            raise ValueError("%s 缺列 %s（实际列 %s）" % (path, sorted(missing), fields))
        for row in reader:
            try:
                ts = parse_ts(row["ts"])
                vol = float(row["volume"])
                close = float(row["close"])
            except (TypeError, ValueError):
                continue
            if price_mode == "typical":
                try:
                    price = (float(row["high"]) + float(row["low"]) + close) / 3.0
                except (TypeError, ValueError):
                    price = close
            else:
                price = close
            if vol <= 0:
                sd.zero_vol_bars += 1
                if sd.first_zero_ts is None:
                    sd.first_zero_ts = ts
            elif sd.last_nonzero_ts is None or ts > sd.last_nonzero_ts:
                sd.last_nonzero_ts = ts
            d = ts.date()
            sd.day_turnover[d] += vol * price
            prev = sd.day_max_ts.get(d)
            if prev is None or ts > prev:
                sd.day_max_ts[d] = ts
            sd.bars += 1
            if sd.first_ts is None or ts < sd.first_ts:
                sd.first_ts = ts
            if sd.last_ts is None or ts > sd.last_ts:
                sd.last_ts = ts
    return sd, fields


def discover(data_root, tf):
    d = os.path.join(data_root, tf)
    if not os.path.isdir(d):
        raise SystemExit("数据目录不存在: %s" % d)
    out = []
    for name in sorted(os.listdir(d)):
        if name.lower().endswith(".csv"):
            out.append((name[:-4], os.path.join(d, name)))
    return out


# ------------------------------------------------------------------ 窗口

def window_stats(sd, d_lo, d_hi):
    """半开日区间 [d_lo, d_hi) 内：(成交额合计, 所用 bar 的最大 ts, 有数据天数)。"""
    total = 0.0
    max_ts = None
    cov = 0
    for d, v in sd.day_turnover.items():
        if d_lo <= d < d_hi:
            total += v
            cov += 1
            ts = sd.day_max_ts.get(d)
            if ts is not None and (max_ts is None or ts > max_ts):
                max_ts = ts
    return total, max_ts, cov


def ineligibility(sd, window_start, cov, need, tot):
    """返回 None（合格）或剔除原因字符串。全部判据在 t0 时刻可知，无前视。"""
    if cov == 0:
        return "窗口内无数据"
    if tot <= 0:
        return "窗口内零成交额(不可交易)"
    if sd.first_ts > window_start:
        return "窗口内新上市(无完整回看史)"
    if cov < need:
        return "覆盖不足(数据提前终止=退市/停更)"
    return None


SHORT = {
    "窗口内无数据": "无数据",
    "窗口内零成交额(不可交易)": "零成交",
    "窗口内新上市(无完整回看史)": "新上市",
    "覆盖不足(数据提前终止=退市/停更)": "停更",
}


# ------------------------------------------------------------------ 主流程

def run(args):
    data_root = os.path.abspath(args.data_root)
    tf = args.tf
    delta = TF_DELTA[tf]

    pairs = discover(data_root, tf)
    if not pairs:
        raise SystemExit("数据目录 %s/%s 下没有 CSV" % (data_root, tf))

    print("=" * 78)
    print("PIT 宇宙探针 | tf=%s | 成交额口径=volume*%s | 回看=%d日 | 取前 %d | 月数=%d"
          % (tf, args.price_mode, args.lookback_d, args.top, args.months))
    print("=" * 78)
    print("数据根: %s" % data_root)
    print("标的数: %d  ->  %s" % (len(pairs), ", ".join(s for s, _ in pairs)))

    if args.demo_lookahead:
        mode_desc = "反例1【硬前视】整窗前移 %d 日并如实写 as_of" % args.lookback_d
    elif args.demo_lookahead_soft:
        mode_desc = "反例2【软前视】窗口前移 1 日（含 t0 当日数据），as_of 仍写 t0"
    else:
        mode_desc = "正常模式：窗口 = [t0-%d日, t0)，只用 t0 之前的数据" % args.lookback_d
    print("模式: %s" % mode_desc)
    print()

    syms = []
    fields = None
    for name, path in pairs:
        sd, fields = load_symbol(name, path, args.price_mode)
        syms.append(sd)
    print("CSV 列: %s" % (",".join(fields) if fields else "?"))
    print("含 quote_asset_volume 列: %s" % ("是" if "quote_asset_volume" in (fields or []) else "否"))
    print()

    # ---- [1] 覆盖
    print("-" * 78)
    print("[1] 各标的覆盖（首/末 bar 即上市与停更证据）")
    print("-" * 78)
    print("%-12s %8s %7s %-16s %-16s %8s %-16s" % (
        "symbol", "bars", "days", "first_bar", "last_bar", "zeroVol", "last_nonzero_bar"))
    for sd in syms:
        print("%-12s %8d %7d %-16s %-16s %8d %-16s" % (
            sd.symbol, sd.bars, sd.days,
            sd.first_ts.strftime("%Y-%m-%d %H:%M") if sd.first_ts else "-",
            sd.last_ts.strftime("%Y-%m-%d %H:%M") if sd.last_ts else "-",
            sd.zero_vol_bars,
            sd.last_nonzero_ts.strftime("%Y-%m-%d %H:%M") if sd.last_nonzero_ts else "-"))
    degen = [sd for sd in syms if sd.bars and sd.zero_vol_bars / float(sd.bars) > 0.05]
    if degen:
        print("!! 退市占位 bar（volume==0）：" + "; ".join(
            "%s 零量 %.0f%%（首根零量 %s，末根非零 %s）" % (
                sd.symbol, 100.0 * sd.zero_vol_bars / sd.bars,
                sd.first_zero_ts.strftime("%Y-%m-%d") if sd.first_zero_ts else "-",
                sd.last_nonzero_ts.strftime("%Y-%m-%d") if sd.last_nonzero_ts else "-")
            for sd in degen))
        print("   后果：'窗口内有数据' != '可交易'。只按覆盖天数判资格，会把已退市标的当成活标的排名。")
    global_last = max(sd.last_ts for sd in syms)
    global_first = min(sd.first_ts for sd in syms)
    print("全局: first=%s  last=%s"
          % (global_first.strftime("%Y-%m-%d"), global_last.strftime("%Y-%m-%d")))
    stale = [sd.symbol for sd in syms if (global_last - sd.last_ts) > timedelta(days=2)]
    if stale:
        print("!! 数据新鲜度不一致：%s 的末根 bar 落后全局末日 >2 天（镜像冻结/未续拉）。" % ",".join(stale))
        print("   后果：这些标的在末期窗口里覆盖不足，会被资格规则剔除 —— 排名随数据维护状态漂移。")
    if len(syms) <= args.top:
        print()
        print("!! 退化告警: 标的池 %d 个 <= 取前 %d 名 -> '前 %d' == '全部'，排名无区分意义。"
              % (len(syms), args.top, args.top))
        print("   此时表里的次序只是『成交额序』，不构成选样；候选池问题见报告 §3。")
    print()

    t_list = month_starts(global_last, args.months)
    t_list = [t for t in t_list if t > global_first + timedelta(days=args.lookback_d)]
    if not t_list:
        raise SystemExit("数据跨度不足，无法构造 %d 个再平衡日" % args.months)

    # ---- 逐月排名
    rows = []
    violations = []
    elig_months = defaultdict(int)
    for t0 in t_list:
        d_lo = (t0 - timedelta(days=args.lookback_d)).date()
        d_hi = t0.date()
        as_of_declared = t0

        if args.demo_lookahead:
            d_lo = t0.date()
            d_hi = (t0 + timedelta(days=args.lookback_d)).date()
            as_of_declared = datetime(d_hi.year, d_hi.month, d_hi.day, tzinfo=timezone.utc)
        elif args.demo_lookahead_soft:
            d_lo = (t0 - timedelta(days=args.lookback_d) + timedelta(days=1)).date()
            d_hi = (t0 + timedelta(days=1)).date()

        expected = (d_hi - d_lo).days
        need = int(expected * args.min_coverage + 0.9999)
        window_start = datetime(d_lo.year, d_lo.month, d_lo.day, tzinfo=timezone.utc)
        declared_start = datetime(d_lo.year, d_lo.month, d_lo.day, tzinfo=timezone.utc)

        ranked = []
        excluded = []
        max_used = None
        for sd in syms:
            tot, mts, cov = window_stats(sd, d_lo, d_hi)
            if mts is not None and (max_used is None or mts > max_used):
                max_used = mts
            reason = ineligibility(sd, declared_start, cov, need, tot)
            if reason:
                excluded.append((sd.symbol, reason, cov))
            else:
                ranked.append((sd.symbol, tot))
                elig_months[sd.symbol] += 1
        ranked.sort(key=lambda x: (-x[1], x[0]))

        strict_ok = True
        detail = ""
        if max_used is not None:
            bar_end = max_used + delta
            strict_ok = bar_end <= t0
            detail = "max_bar_ts=%s +%s = %s" % (
                max_used.strftime("%Y-%m-%dT%H:%M"), tf, bar_end.strftime("%Y-%m-%dT%H:%M"))
        loose_ok = as_of_declared <= t0

        rows.append({"t0": t0, "ranked": ranked, "excluded": excluded,
                     "strict_ok": strict_ok, "loose_ok": loose_ok,
                     "max_used": max_used, "detail": detail,
                     "d_lo": d_lo, "d_hi": d_hi, "expected": expected})
        if not strict_ok:
            violations.append((t0, detail))

    # ---- [2] 排名表
    print("-" * 78)
    print("[2] 月度 PIT 排名表（每个 t0 只用该 t0 之前、且已收盘的数据）")
    print("-" * 78)
    print("%-8s | %-6s | " % ("month", "合格") +
          " | ".join("rank%-8d" % (i + 1) for i in range(args.top)))
    for r in rows:
        cells = []
        for i in range(args.top):
            if i < len(r["ranked"]):
                sym, tot = r["ranked"][i]
                cells.append("%-9s%8s" % (sym, fmt_usdt(tot)))
            else:
                cells.append("%-17s" % "-")
        print("%-8s | %2d/%-3d | " % (r["t0"].strftime("%Y-%m"), len(r["ranked"]), len(syms)) +
              " | ".join(cells))
    print()

    # ---- [3] 资格与剔除
    print("-" * 78)
    print("[3] 资格判定（剔除原因；全部在 t0 时刻可知，无前视）")
    print("-" * 78)
    for r in rows:
        if not r["excluded"]:
            print("  %-8s 全部合格" % r["t0"].strftime("%Y-%m"))
            continue
        parts = []
        for sym, reason, cov in r["excluded"]:
            parts.append("%s(%s,cov=%d/%d)" % (sym, SHORT.get(reason, reason), cov, r["expected"]))
        print("  %-8s 剔除 %d/%d: %s"
              % (r["t0"].strftime("%Y-%m"), len(r["excluded"]), len(r["excluded"]) + len(r["ranked"]),
                 " ".join(parts)))
    print()

    # ---- [4] PIT 审计
    print("-" * 78)
    print("[4] PIT 前视审计（严格判据: max(bar.ts)+%s <= t0，即 bar 必须已收盘）" % tf)
    print("-" * 78)
    for r in rows:
        flag = "OK  " if r["strict_ok"] else "FAIL"
        loose = "as_of<=t0 通过" if r["loose_ok"] else "as_of<=t0 也不通过"
        print("  %s  t0=%s  窗口=[%s,%s)  %s   | %s"
              % (flag, r["t0"].strftime("%Y-%m-%d"), r["d_lo"], r["d_hi"],
                 r["detail"] or "(窗口内无数据)", loose))
    print()
    if violations:
        print("!! PIT 不变量违反 %d / %d 个月。" % (len(violations), len(rows)))
        print("   首个违反: t0=%s  %s"
              % (violations[0][0].strftime("%Y-%m-%d"), violations[0][1]))
    else:
        print("PIT 不变量: 全部 %d 个月通过（严格判据）。" % len(rows))
    print()

    want_fail = bool(args.demo_lookahead or args.demo_lookahead_soft)
    caught = bool(violations)
    if want_fail:
        if caught:
            print("[自证] 反例模式 -> 断言如期失败（检查是活的，不是摆设）。")
            if args.demo_lookahead_soft and any(r["loose_ok"] for r in rows):
                print("[自证] 同一个月：宽松判据 as_of<=t0 **通过**，严格判据 **失败**")
                print("       => universe.py:158 的 `as_of <= t0` 检查不出这类前视。")
        else:
            print("[自证] 反例模式却没有触发断言 -> 探针失效，不可信！")
        return 1 if caught else 3
    if caught:
        print("[自证] 正常模式却违反不变量 -> 数据或逻辑有问题，需排查。")
        return 1
    print("[自证] 正常模式 -> 断言全部通过（正控）。")
    print()

    # ---- [5] 稳定性
    print("-" * 78)
    print("[5] 排名稳定性（相邻月前 %d 名交集，仅计合格标的）" % args.top)
    print("-" * 78)
    fixed = []
    for i in range(1, len(rows)):
        # 分母用两个月的**实际可比名额**，否则标的池 < top 时比例会虚低
        k = min(args.top, len(rows[i - 1]["ranked"]), len(rows[i]["ranked"]))
        if k == 0:
            print("  %s -> %s  无可比名额（两个月均无合格标的）"
                  % (rows[i - 1]["t0"].strftime("%Y-%m"), rows[i]["t0"].strftime("%Y-%m")))
            continue
        prev = set(s for s, t in rows[i - 1]["ranked"][:k])
        cur = set(s for s, t in rows[i]["ranked"][:k])
        inter = prev & cur
        ratio = len(inter) / float(k)
        fixed.append(ratio)
        print("  %s -> %s  交集 %d/%d (%.0f%%)  新进: %s  掉出: %s"
              % (rows[i - 1]["t0"].strftime("%Y-%m"),
                 rows[i]["t0"].strftime("%Y-%m"),
                 len(inter), k, 100.0 * ratio,
                 ",".join(sorted(cur - prev)) or "-",
                 ",".join(sorted(prev - cur)) or "-"))
    if fixed:
        print()
        print("  平均不动点比例 = %.3f   最低 = %.3f   最高 = %.3f   (0=全换, 1=完全不变)"
              % (sum(fixed) / len(fixed), min(fixed), max(fixed)))
    print()

    # ---- [6] 汇总
    print("-" * 78)
    print("[6] 标的汇总")
    print("-" * 78)
    appear = defaultdict(int)
    last_appear = {}
    for r in rows:
        for sym, tot in r["ranked"][:args.top]:
            appear[sym] += 1
            last_appear[sym] = r["t0"]
    print("%-12s %10s %10s %12s %14s  %s"
          % ("symbol", "合格月数", "入选次数", "数据末日", "末次入选", "备注"))
    for sd in sorted(syms, key=lambda s: -appear.get(s.symbol, 0)):
        note = ""
        lag = (global_last - sd.last_ts).days if sd.last_ts else None
        if lag is not None and lag > 2:
            note = "数据落后全局 %d 天" % lag
        if sd.bars and sd.zero_vol_bars / float(sd.bars) > 0.05:
            note += " 退市占位bar %.0f%%" % (100.0 * sd.zero_vol_bars / sd.bars)
        la = last_appear.get(sd.symbol)
        print("%-12s %10d %10d %12s %14s  %s" % (
            sd.symbol, elig_months.get(sd.symbol, 0), appear.get(sd.symbol, 0),
            sd.last_ts.strftime("%Y-%m-%d") if sd.last_ts else "-",
            la.strftime("%Y-%m") if la else "-", note))
    print()

    print("-" * 78)
    print("[7] 结论")
    print("-" * 78)
    n = len(syms)
    print("  · 标的池 %d 个，取前 %d：%s"
          % (n, args.top, "退化（前 N = 全部），排名无区分意义" if n <= args.top else "有区分意义"))
    print("  · 成交额口径：volume × %s（CSV 无 quote_asset_volume）" % args.price_mode)
    print("  · PIT 严格判据：%s" % ("通过" if not violations else "违反 %d 个月" % len(violations)))
    return 0


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    default_root = os.path.normpath(os.path.join(here, "..", "trading", "data", "crypto_perp"))
    ap = argparse.ArgumentParser(
        description="PIT 标的宇宙可行性探针（纯标准库，只读 CSV）")
    ap.add_argument("--data-root", default=default_root,
                    help="含 <tf>/*.csv 的目录（默认 <repo>/trading/data/crypto_perp）")
    ap.add_argument("--tf", default="1h", choices=sorted(TF_DELTA), help="周期（默认 1h）")
    ap.add_argument("--price-mode", default="close", choices=["close", "typical"],
                    help="成交额还原价格（默认 close）")
    ap.add_argument("--lookback-d", type=int, default=30, help="滚动回看天数（默认 30）")
    ap.add_argument("--top", type=int, default=5, help="取前 N 名（默认 5）")
    ap.add_argument("--months", type=int, default=24, help="再平衡月数（默认 24）")
    ap.add_argument("--min-coverage", type=float, default=0.9,
                    help="合格所需窗口覆盖率（默认 0.9）")
    ap.add_argument("--demo-lookahead", action="store_true",
                    help="反例1：整窗前移 lookback 天（硬前视），证明断言会失败")
    ap.add_argument("--demo-lookahead-soft", action="store_true",
                    help="反例2：off-by-one 日 + as_of 仍写 t0，证明宽松判据漏检")
    args = ap.parse_args(argv)
    if not os.path.isdir(args.data_root):
        print("数据根不存在: %s" % args.data_root, file=sys.stderr)
        return 2
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
