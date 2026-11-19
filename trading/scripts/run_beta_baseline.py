#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scripts/run_beta_baseline.py — 10 标的 × (1h, 4h) 的 Beta 基线对照表。

跑 `agent/beta_baseline.py`（长期持有 + 波动率目标 + 趋势过滤，**不含任何 alpha**），
与同起点、同窗口、同计价的买入持有逐标的对照，并按验收判据判定。

用法（WSL / 任何有 python3 的机器）：
    cd /home/ubuntu/trading && python3 scripts/run_beta_baseline.py
    python3 scripts/run_beta_baseline.py --strict          # 判据不过则 exit 1
    python3 scripts/run_beta_baseline.py --json out.json   # 另存机器可读结果

参数默认值与 `agent/beta_baseline.DEFAULTS` 一致（vol_target=0.25 / trend_ma=200 /
vol_win=1 周 / max_leverage=1.0 / fee_bps=1.6 / trend_floor=0）。可覆盖，但**默认值不寻优**。

验收判据（用户给定）：
  A. 平均 Sharpe ≥ 买入持有的 0.9 倍
  B. 平均 MaxDD（绝对值）≤ 买入持有的 0.75 倍
  C. 10 个标的里 ≥7 个**同时**满足 A、B
（三条都按 tf 分别判，再给合并判定。）
"""
import argparse
import csv
import hashlib
import json
import math
import os
import sys
import unicodedata
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import analysis_inputs as ai  # noqa: E402  R3：产物溯源四字段（唯一实现）
import beta_baseline as bb  # noqa: E402

SCRIPT_PATH = os.path.abspath(__file__)

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT", "NEARUSDT",
           "ZECUSDT", "BNBUSDT", "LINKUSDT", "UNIUSDT", "XRPUSDT"]

SHARPE_MULT = 0.9      # 判据 A
MDD_MULT = 0.75        # 判据 B
MIN_PASS = 7           # 判据 C（每 tf 10 个标的里）


# ---------------------------------------------------------------------------
# 输出对齐（CJK 占两列宽，才能让「策略」「超额」这些表头不歪）
# ---------------------------------------------------------------------------
def _dw(s):
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in str(s))


def _pad(s, width, right=False):
    s = str(s)
    gap = max(0, width - _dw(s))
    return (" " * gap + s) if right else (s + " " * gap)


def _row(cells, widths, rights):
    return "  ".join(_pad(c, w, r) for c, w, r in zip(cells, widths, rights))


# ---------------------------------------------------------------------------
# 输入指纹（R3：`input_snapshot`）
# ---------------------------------------------------------------------------
def data_fingerprint(data_dir, tfs, symbols):
    """→ (descriptor, files)。**不读 backtests/**，本脚本的输入就是行情 CSV。

    为什么按**整份文件**算 sha1：`load_csv` 读的就是整份；prefetch 会持续追加，
    故「今天同一份基线」在明天算出来的是另一个指纹 —— 头部把它摆出来，
    「涨了」与「输入换了」才分得开。取不到就明确写 `MISSING`，不猜。
    """
    files = []
    for tf in tfs:
        for sym in symbols:
            path = os.path.join(data_dir, tf, "%s.csv" % sym)
            if not os.path.isfile(path):
                files.append({"tf": tf, "symbol": sym, "path": path, "missing": True})
                continue
            files.append({"tf": tf, "symbol": sym, "path": path, "missing": False,
                          "bytes": os.path.getsize(path),
                          "sha1": ai.sha1_file(path)})
    payload = "\n".join("%s@%s:%s:%s" % (f["symbol"], f["tf"], f.get("bytes", -1),
                                        f.get("sha1", "MISSING")) for f in files)
    digest = hashlib.sha1(payload.encode("utf-8")).hexdigest()
    return "%s @sha1:%s" % (data_dir, digest), files


# ---------------------------------------------------------------------------
# 数据
# ---------------------------------------------------------------------------
def _parse_ts(raw):
    raw = (raw or "").strip()
    try:
        return float(raw)
    except ValueError:
        pass
    try:
        return datetime.fromisoformat(raw).timestamp()
    except ValueError:
        return datetime.strptime(raw, "%Y-%m-%d %H:%M:%S").timestamp()


def load_csv(path):
    """→ (bars dict, 数据质量信息)。不做任何填充/去噪：宁可缺，不可造假。"""
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        cols = [c.strip() for c in (r.fieldnames or [])]
        need = {"ts", "open", "close"}
        if not need.issubset(set(cols)):
            raise ValueError("%s 列不全: %s" % (path, cols))
        ts, opens, closes = [], [], []
        bad = 0
        for row in r:
            try:
                o, c = float(row["open"]), float(row["close"])
            except (TypeError, ValueError):
                bad += 1
                continue
            if not (math.isfinite(o) and math.isfinite(c)) or o <= 0 or c <= 0:
                bad += 1
                continue
            opens.append(o)
            closes.append(c)
            ts.append(_parse_ts(row["ts"]))
    bars = {"open": opens, "close": closes, "ts": ts}
    span_days = (ts[-1] - ts[0]) / 86400.0 if len(ts) >= 2 else 0.0
    return bars, {"n": len(closes), "bad": bad, "span_days": span_days}


# ---------------------------------------------------------------------------
# 单格
# ---------------------------------------------------------------------------
def run_cell(bars, tf, args):
    strat = bb.run_beta_baseline(
        bars, tf=tf,
        vol_target=args.vol_target, trend_ma=args.trend_ma,
        vol_win=args.vol_win, max_leverage=args.max_leverage,
        fee_bps=args.fee_bps, rebalance_every=args.rebalance_every,
        trend_floor=args.trend_floor)
    bh = bb.buy_and_hold(bars, fee_bps=0.0, first_index=strat["start_index"], tf=tf)
    return strat, bh


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Beta 基线：10 标的 × (1h,4h) 对照表")
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data", "crypto_perp"))
    ap.add_argument("--symbols", nargs="*", default=SYMBOLS)
    ap.add_argument("--tfs", nargs="*", default=["1h", "4h"])
    ap.add_argument("--vol-target", type=float, default=bb.DEFAULTS["vol_target"])
    ap.add_argument("--trend-ma", type=int, default=bb.DEFAULTS["trend_ma"])
    ap.add_argument("--vol-win", type=int, default=None)
    ap.add_argument("--max-leverage", type=float, default=bb.DEFAULTS["max_leverage"])
    ap.add_argument("--fee-bps", type=float, default=bb.DEFAULTS["fee_bps"])
    ap.add_argument("--rebalance-every", type=int, default=None)
    ap.add_argument("--trend-floor", type=float, default=bb.DEFAULTS["trend_floor"])
    ap.add_argument("--json", default=None, help="另存机器可读结果到该路径")
    ap.add_argument("--strict", action="store_true", help="判据不过则 exit 1")
    args = ap.parse_args(argv)

    # R3：产物溯源四字段（generated_at / source_head / input_snapshot / script）
    input_desc, input_files = data_fingerprint(args.data_dir, args.tfs, args.symbols)
    prov = ai.provenance(SCRIPT_PATH, snapshot=None)
    prov["input_snapshot"] = input_desc

    print("=" * 108)
    print("Beta 基线（长期持有 + 波动率目标 + 趋势过滤，无 alpha）  "
          "vol_target=%.2f  trend_ma=%d  vol_win=%s  max_lev=%.2f  fee=%.2fbps  trend_floor=%.2f"
          % (args.vol_target, args.trend_ma,
             "1周" if args.vol_win is None else args.vol_win,
             args.max_leverage, args.fee_bps, args.trend_floor))
    print("数据目录: %s" % args.data_dir)
    for line in ai.header_lines(prov, note="本脚本不读 backtests/；输入 = 行情 CSV 整份 sha1"):
        print(line)
    print("=" * 108)

    widths = [10, 4, 10, 10, 10, 10, 10, 10, 10, 8]
    rights = [False, False, True, True, True, True, True, True, True, False]
    head = ["symbol", "tf", "策略Sharpe", "BH Sharpe", "策略MaxDD", "BH MaxDD",
            "策略CAGR", "BH CAGR", "超额(Sharpe)", "双满足"]
    print(_row(head, widths, rights))
    print("-" * 108)

    rows, detail = [], []
    for tf in args.tfs:
        for sym in args.symbols:
            path = os.path.join(args.data_dir, tf, "%s.csv" % sym)
            if not os.path.exists(path):
                print(_row([sym, tf, "MISSING", "", "", "", "", "", "", "✗"],
                           widths, rights))
                rows.append({"symbol": sym, "tf": tf, "missing": True})
                continue
            bars, q = load_csv(path)
            strat, bh = run_cell(bars, tf, args)
            s_sr, b_sr = strat["sharpe"], bh["sharpe"]
            s_dd, b_dd = abs(strat["max_dd"]), abs(bh["max_dd"])
            ok_a = (b_sr > 0 and s_sr >= SHARPE_MULT * b_sr)
            ok_b = (b_dd > 0 and s_dd <= MDD_MULT * b_dd)
            ok = bool(ok_a and ok_b)
            rows.append({
                "symbol": sym, "tf": tf, "missing": False,
                "strat_sharpe": s_sr, "bh_sharpe": b_sr,
                "strat_maxdd": strat["max_dd"], "bh_maxdd": bh["max_dd"],
                "strat_cagr": strat["cagr"], "bh_cagr": bh["cagr"],
                "excess_sharpe": s_sr - b_sr, "pass_a": ok_a, "pass_b": ok_b,
                "pass": ok,
                "n": q["n"], "bad": q["bad"], "span_days": q["span_days"],
                "start_index": strat["start_index"],
                "exposure": strat["exposure"], "vol": strat["vol"],
                "n_rebalance": strat["n_rebalance"],
                "turnover": strat["turnover"],
                "vol_win_used": strat["vol_win_used"],
                "rebalance_every_used": strat["rebalance_every_used"],
            })
            detail.append((sym, tf, strat, bh))
            print(_row([
                sym, tf,
                "%.3f" % s_sr, "%.3f" % b_sr,
                "%.2f%%" % (100.0 * strat["max_dd"]), "%.2f%%" % (100.0 * bh["max_dd"]),
                "%.2f%%" % (100.0 * strat["cagr"]), "%.2f%%" % (100.0 * bh["cagr"]),
                "%+.3f" % (s_sr - b_sr),
                "✓" if ok else ("A✗" if not ok_a else "B✗"),
            ], widths, rights))

    print("-" * 108)
    print("写实栏（策略侧）：exposure=时间加权持仓均值 / vol=年化逐bar波动 / n_reb=实际调仓次数"
          " / turnover=Σ|Δpos|")
    w2 = [10, 4, 10, 10, 10, 8, 10]
    r2 = [False, False, True, True, True, True, True]
    print(_row(["symbol", "tf", "exposure", "vol", "n_reb", "bars", "vol_win"], w2, r2))
    for r in rows:
        if r.get("missing"):
            continue
        print(_row([r["symbol"], r["tf"],
                    "%.3f" % r["exposure"], "%.2f%%" % (100.0 * r["vol"]),
                    str(r["n_rebalance"]), str(r["n"]), str(r["vol_win_used"])],
                   w2, r2))

    # ------------------------------------------------------------------
    # 判据
    # ------------------------------------------------------------------
    print()
    print("=" * 108)
    print("验收判据（A: 平均 Sharpe ≥ %.1f×BH ｜ B: 平均|MaxDD| ≤ %.2f×BH ｜ "
          "C: 每 tf 内 ≥%d/10 同时满足）" % (SHARPE_MULT, MDD_MULT, MIN_PASS))
    print("=" * 108)

    verdicts = {}
    for grp in [("pooled", rows)] + [(tf, [r for r in rows if r["tf"] == tf])
                                     for tf in args.tfs]:
        name, rs = grp
        good = [r for r in rs if not r.get("missing")]
        if not good:
            print("[%s] 无有效行" % name)
            verdicts[name] = {"n": 0, "pass": False}
            continue
        mean_s = sum(r["strat_sharpe"] for r in good) / len(good)
        mean_b = sum(r["bh_sharpe"] for r in good) / len(good)
        mean_sdd = sum(abs(r["strat_maxdd"]) for r in good) / len(good)
        mean_bdd = sum(abs(r["bh_maxdd"]) for r in good) / len(good)
        sr_ratio = mean_s / mean_b if mean_b > 0 else float("nan")
        dd_ratio = mean_sdd / mean_bdd if mean_bdd > 0 else float("nan")
        n_pass = sum(1 for r in good if r["pass"])
        ok_a = mean_s >= SHARPE_MULT * mean_b
        ok_b = mean_sdd <= MDD_MULT * mean_bdd
        ok_c = n_pass >= MIN_PASS and len(good) == len(rs)
        print("[%s] n=%d 平均Sharpe 策略=%.3f BH=%.3f 比值=%.3f → A %s"
              % (name, len(good), mean_s, mean_b, sr_ratio, "PASS" if ok_a else "FAIL"))
        if not ok_a and mean_b > 0:
            print("      缺口: 需 ≥%.3f，实得 %.3f，差 %.3f"
                  % (SHARPE_MULT * mean_b, mean_s, SHARPE_MULT * mean_b - mean_s))
        print("      平均|MaxDD| 策略=%.2f%% BH=%.2f%% 比值=%.2f → B %s"
              % (100 * mean_sdd, 100 * mean_bdd, dd_ratio,
                 "PASS" if ok_b else "FAIL"))
        if not ok_b and mean_bdd > 0:
            print("      缺口: 需 ≤%.2f%%，实得 %.2f%%，多 %.2f pp"
                  % (100 * MDD_MULT * mean_bdd, 100 * mean_sdd,
                     100 * (mean_sdd - MDD_MULT * mean_bdd)))
        print("      同时满足: %d/%d → C %s%s"
              % (n_pass, len(rs), "PASS" if ok_c else "FAIL",
                 "" if len(good) == len(rs) else "（有缺失文件）"))
        verdicts[name] = {"n": len(good), "mean_sharpe": mean_s,
                          "mean_bh_sharpe": mean_b, "sharpe_ratio": sr_ratio,
                          "mean_maxdd": mean_sdd, "mean_bh_maxdd": mean_bdd,
                          "maxdd_ratio": dd_ratio, "n_pass": n_pass,
                          "pass_a": ok_a, "pass_b": ok_b, "pass_c": ok_c,
                          "pass": bool(ok_a and ok_b and ok_c)}

    all_ok = all(v.get("pass") for v in verdicts.values())
    print("-" * 108)
    print("总判定: %s" % ("PASS（三条判据在各分组全部满足）" if all_ok
                        else "FAIL（见上面每组的缺口）"))
    print("说明：净值曲线已扣费（每次调仓按 |Δpos|×%.1fbps×权益）；期末不平仓，"
          "少算一次退出成本 ≤%.1fbps。" % (args.fee_bps, args.fee_bps))
    print("      无前视由 tests/test_beta_baseline.py 钉死（未来暴涨 bar / 前缀不变性 / "
          "蒙特卡洛截断断言）。")

    if args.json:
        meta = dict(prov)
        meta["input_snapshot_files"] = input_files
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"meta": meta, **{k: prov[k] for k in
                                        ("generated_at", "source_head",
                                         "input_snapshot", "script")},
                       "params": {k: getattr(args, k) for k in
                                  ("vol_target", "trend_ma", "vol_win", "max_leverage",
                                   "fee_bps", "rebalance_every", "trend_floor")},
                       "rows": rows, "verdicts": verdicts}, f,
                      ensure_ascii=False, indent=2)
        print("已写出: %s" % args.json)

    if args.strict and not all_ok:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
