#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""滚动诊断报告：D-056 寿命窗口口径的落地消费者（2026-09-22）。

**只读**：输入 ``backtests/cNNN/done.json``（worker 逐候选 results，含
``trades_detail``），对每个候选做滚动窗口诊断，markdown 输出到 stdout
（或 ``--out FILE``）。不读 state、不写任何状态文件，双端可直接跑。

数据流（全部复用真源，不自写口径——AGENTS §4 家法）：

  1. 逐笔 ``entry_bar`` + ``tf`` → 窗内**相对**年份（tf 解析 bars/年，365 天
     口径，与 ``config.window_rows(5m)=105120=365*288`` 同源；done.json 无
     绝对时间戳，但滚动窗只需相对间隔，bar 序号差即真实时间差）。
  2. 按月分桶 → 滚动 ``DIAG_WINDOW_MONTHS``（12）月窗、``STEP_MONTHS``（1）
     月步进（lifespan_window 真源常量）。
  3. 窗内计算：笔数 n、单笔口径 ``SR_a`` 及 **SE 下界**（Lo/§2.6 真源）、
     PF=GP/GL、Wilson WR 下界；``n`` 不足按 T3 分级标 **invalid**（样本
     空洞不计持续破线）。
  4. ``evaluate_cliff`` 分级（绑 SE + 持续期 + 共振 + 可逆），外加
     D8 漂移（窗内前后半 Wilson 不相交）、D6 CUSUM（z(SR) 序列）。
  5. 期望样本量对照 ``expectancy_n_min(E)``：该候选当前 E 需多少笔才可判。

退出码：0=完成（含"无可诊断候选"），2=输入路径不存在（fail loud）。
"""
import argparse
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_AGENT = os.path.normpath(os.path.join(_HERE, "..", "agent"))
if _AGENT not in sys.path:
    sys.path.insert(0, _AGENT)

import lifespan_window as lw  # noqa: E402  口径真源（D-056）


# ── tf → bars/年（365 天口径；5m=105120 与 config.window_rows 同值）──────────
_TF_MINUTES = {"m": 1, "h": 60, "d": 1440}


def bars_per_year(tf):
    """'4h' → 2190；'5m' → 105120。无法解析抛 ValueError（fail loud）。"""
    tf = str(tf).strip().lower()
    if len(tf) < 2 or tf[-1] not in _TF_MINUTES:
        raise ValueError("无法解析 tf=%r" % (tf,))
    try:
        unit = int(tf[:-1])
    except ValueError:
        raise ValueError("无法解析 tf=%r" % (tf,))
    if unit <= 0:
        raise ValueError("无法解析 tf=%r" % (tf,))
    minutes = unit * _TF_MINUTES[tf[-1]]
    return (365 * 1440) // minutes


def load_results(done_path):
    """done.json → [(label, result_dict)]。兼容 {"results":[...]} 与裸列表。"""
    with open(done_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        results = data.get("results") or []
    elif isinstance(data, list):
        results = data
    else:
        raise ValueError("done.json 结构无法识别：%s" % done_path)
    label = os.path.basename(os.path.dirname(done_path))
    return [(label, r) for r in results if isinstance(r, dict)]


def extract_trades(result):
    """result → [(month_idx, net_pnl)]；缺字段的笔跳过并计数。"""
    detail = result.get("trades_detail") or []
    tf = result.get("tf", "15m")
    bpy = bars_per_year(tf)
    out, skipped = [], 0
    for t in detail:
        if not isinstance(t, dict):
            skipped += 1
            continue
        bar = t.get("entry_bar")
        pnl = t.get("net_pnl")
        if pnl is None:
            pnl = t.get("pnl")
        if bar is None or pnl is None:
            skipped += 1
            continue
        t_years = float(bar) / bpy
        out.append((int(t_years * 12), float(pnl)))
    return out, skipped


def profit_factor(pnls):
    """GP/GL；零亏损窗返回 None（样本不足歧义，标 invalid 更诚实——
    全量口径里 backtest_lib 用 0.0 惩罚，滚动小样本下含义不同，不混用）。"""
    gp = sum(x for x in pnls if x > 0)
    gl = -sum(x for x in pnls if x < 0)
    if gl <= 0:
        return None
    return gp / gl


def window_metrics(pnls, window_months):
    """窗内指标包（T3 分级内嵌：n 不足 → 对应项 None）。"""
    n = len(pnls)
    m = {"n": n}
    if n < 1:
        return m
    # 窗内年化换手：12 月窗即 n 笔/年；一般窗 = n / (window_months/12)
    tpy_w = n / (window_months / 12.0)
    sr = lw.sharpe_trade_ann(pnls, tpy_w)
    se = lw.se_sharpe_trade(pnls, tpy_w)
    wr = sum(1 for x in pnls if x > 0) / float(n)
    m["tpy_w"] = tpy_w
    m["sr"] = sr
    m["sr_bound"] = (sr - lw.SE_Z * se) if (sr is not None and se is not None) else None
    m["pf"] = profit_factor(pnls)
    m["wr"] = wr
    m["wr_ci"] = lw.wilson_ci(sum(1 for x in pnls if x > 0), n)
    m["sharpe_valid"] = sr is not None and n >= lw.MIN_N_REPORT_WR
    m["pf_judge"] = m["pf"] is not None and n >= lw.MIN_N_JUDGE_PF
    m["pf_plan"] = m["pf"] is not None and n >= lw.MIN_N_PLAN_PF
    # 期望 E = WR·b − (1−WR)（b = 平均盈/平均亏）
    wins = [x for x in pnls if x > 0]
    losses = [-x for x in pnls if x < 0]
    if wins and losses:
        payoff = (sum(wins) / len(wins)) / (sum(losses) / len(losses))
        m["payoff"] = payoff
        m["expectancy"] = wr * payoff - (1.0 - wr)
    return m


def wr_drift(pnls):
    """D8 分布漂移：窗内前/后半 Wilson CI 不相交 ⇒ True（双向）。样本不足 ⇒ False。"""
    n = len(pnls)
    if n < 2 * lw.MIN_N_REPORT_WR:
        return False
    mid = n // 2
    a, b = pnls[:mid], pnls[mid:]
    lo_a, hi_a = lw.wilson_ci(sum(1 for x in a if x > 0), len(a))
    lo_b, hi_b = lw.wilson_ci(sum(1 for x in b if x > 0), len(b))
    return hi_a < lo_b or hi_b < lo_a


def diagnose_candidate(result):
    """单候选完整诊断 → dict（不含 label/cycle，由调用方拼）。"""
    if result.get("error"):
        return {"skip": "error: %s" % str(result["error"])[:80]}
    trades, skipped = extract_trades(result)
    if len(trades) < lw.MIN_N_REPORT_WR:
        return {"skip": "trades 不足（%d < %d）%s" % (
            len(trades), lw.MIN_N_REPORT_WR,
            "（跳过缺字段 %d 笔）" % skipped if skipped else "")}
    lo_m = min(m for m, _ in trades)
    hi_m = max(m for m, _ in trades)

    series = []  # (end_month, metrics)
    bounds, valid = [], []
    for end_m in range(lo_m, hi_m + 1, lw.STEP_MONTHS):
        start_m = end_m - lw.DIAG_WINDOW_MONTHS + 1
        pnls = [p for m, p in trades if start_m <= m <= end_m]
        if not pnls:
            continue
        mm = window_metrics(pnls, lw.DIAG_WINDOW_MONTHS)
        mm["end_month"] = end_m
        series.append(mm)
        b = mm.get("sr_bound")
        ok = bool(mm.get("sharpe_valid"))
        bounds.append(b if (ok and b is not None) else 0.0)
        valid.append(ok and b is not None)

    if not series:
        return {"skip": "无法构造滚动窗"}

    # D6 CUSUM：对有效 SR 点标准化后检测（点 <4 无法标准化 ⇒ 不判）
    srs = [m["sr"] for m in series if m.get("sharpe_valid") and m.get("sr") is not None]
    cusum_fired, cusum_idx = False, -1
    if len(srs) >= 4:
        mu = sum(srs) / len(srs)
        var = sum((x - mu) ** 2 for x in srs) / (len(srs) - 1)
        if var > 0:
            z = [(x - mu) / (var ** 0.5) for x in srs]
            cusum_idx, _alarms = lw.cusum_alarm(z)
            # "近期触发" = 最近 DIAG_WINDOW_MONTHS 个点内（12 月内）
            cusum_fired = cusum_idx >= 0 and cusum_idx >= max(0, len(srs) - lw.DIAG_WINDOW_MONTHS)

    drift_end = wr_drift([p for m, p in trades
                          if m > series[-1]["end_month"] - lw.DIAG_WINDOW_MONTHS])
    # 恢复失败 = 曾有 ≥k 的完整破线段（中间有过非破线间隔回过健康），
    # 且当前又处于 ≥k 的持续破线态 ⇒ 二次持续破线
    probe = lw.evaluate_cliff(bounds, valid=valid)
    recovery_failed = (probe["max_breach_run"] >= lw.CLIFF_K_CONSEC
                       and probe["run_at_end"] >= lw.CLIFF_K_CONSEC
                       and probe["breach_points"] > probe["run_at_end"])
    cliff = lw.evaluate_cliff(bounds, valid=valid, resonance=drift_end,
                               cusum_fired=cusum_fired,
                               recovery_failed=recovery_failed)

    last = series[-1]
    n_all = sum(1 for _ in trades)
    wins = sum(1 for _, p in trades if p > 0)
    wr_all = wins / float(n_all)
    e_point = None
    if last.get("expectancy") is not None:
        e_point = last["expectancy"]
    n_need = lw.expectancy_n_min(e_point) if e_point is not None else None

    judge_windows = sum(1 for m in series if m.get("pf_judge"))
    return {
        "skip": None,
        "n_trades": n_all,
        "n_skipped": skipped,
        "tf": result.get("tf"),
        "tpy_full": result.get("trades_per_year"),
        "wr_full": result.get("win_rate"),
        "pf_full": result.get("profit_factor"),
        "n_windows": len(series),
        "valid_windows": sum(1 for v in valid if v),
        "judge_windows": judge_windows,
        "short_series": len(bounds) < lw.CLIFF_K_CONSEC + 1,
        "cliff": cliff,
        "drift_end": drift_end,
        "cusum_fired": cusum_fired,
        "cusum_idx": cusum_idx,
        "last_window": last,
        "wr_all": wr_all,
        "expectancy": e_point,
        "n_need": n_need,
        "sample_ok": (n_need is not None and n_all >= n_need),
        "sr_tail": [round(m["sr"], 3) for m in series[-6:] if m.get("sr") is not None],
        "pf_tail": [round(m["pf"], 3) if m.get("pf") is not None else None
                    for m in series[-6:]],
    }


def render(label, r):
    if r.get("skip"):
        return "- `%s` — 跳过：%s" % (label, r["skip"])
    c = r["cliff"]
    lines = []
    lines.append("### %s — %d 笔（跳过缺字段 %d），tf=%s，全周期 TPY=%s" % (
        label, r["n_trades"], r["n_skipped"], r["tf"], r["tpy_full"]))
    lines.append("- 滚动 %d 月窗 × %d 步进：%d 窗（有效 %d / 判定级 PF 窗 %d）%s" % (
        lw.DIAG_WINDOW_MONTHS, lw.STEP_MONTHS, r["n_windows"],
        r["valid_windows"], r["judge_windows"],
        "；序列过短，L1 判据不可靠" if r["short_series"] else ""))
    lines.append("- 末 6 窗 SR: %s ｜ PF: %s" % (r["sr_tail"], r["pf_tail"]))
    lw_now = r["last_window"]
    lines.append("- 末窗 n=%d：WR=%.3f CI=[%.3f,%.3f] PF=%s E=%s" % (
        lw_now["n"], lw_now.get("wr", 0.0), *lw_now.get("wr_ci", (0.0, 1.0)),
        ("%.3f" % lw_now["pf"]) if lw_now.get("pf") is not None else "n/a",
        ("%.3f" % r["expectancy"]) if r["expectancy"] is not None else "n/a"))
    if r["n_need"] is not None:
        lines.append("- 期望判据样本：E=%.3f 需 N≥%d，实有 %d ⇒ %s" % (
            r["expectancy"], r["n_need"], r["n_trades"],
            "样本充分" if r["sample_ok"] else "**样本不足**"))
    elif r["expectancy"] is None:
        lines.append("- 期望判据样本：E 不可估（末窗缺盈或亏笔）⇒ 不判样本量")
    else:
        lines.append("- 期望判据样本：E=%.3f 低于表下限 0.096（%s）⇒ N>3000 不可判区，"
                     "样本量不改变结论" % (
                         r["expectancy"],
                         "负期望" if r["expectancy"] < 0 else "弱期望"))
    lines.append("- 断崖分级：level_now=**%d**，历史触发 L%s，最大连续破线 %d 窗；"
                 "漂移(D8)=%s；CUSUM(D6)=%s%s" % (
                     c["level_now"],
                     ",".join(str(x) for x in c["triggered"]) or "无",
                     c["max_breach_run"],
                     "是" if r["drift_end"] else "否",
                     ("近期触发@%d" % r["cusum_idx"]) if r["cusum_fired"] else "未触发",
                     "；可逆（恢复即降级）" if c["level_now"] == 0 and c["triggered"] else ""))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="滚动诊断报告（只读，D-056）")
    ap.add_argument("--dir", default=os.path.normpath(os.path.join(_HERE, "..", "backtests")),
                    help="backtests 目录（默认 <repo>/backtests）")
    ap.add_argument("--out", default=None, help="输出 markdown 文件（默认 stdout）")
    ap.add_argument("--top", type=int, default=0, help="只输出交易数最多的 N 个候选（0=全部）")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.dir):
        sys.stderr.write("输入目录不存在：%s\n" % args.dir)
        return 2

    done_files = []
    for name in sorted(os.listdir(args.dir)):
        p = os.path.join(args.dir, name, "done.json")
        if os.path.isfile(p):
            done_files.append(p)

    out = ["# 滚动诊断报告（D-056 寿命窗口口径）", "",
           "输入：%s ｜ done.json × %d ｜ 只读生成" % (args.dir, len(done_files)), ""]

    entries = []
    for p in done_files:
        try:
            for label, res in load_results(p):
                entries.append(("%s/%s@%s" % (label,
                                              res.get("template", "?"),
                                              res.get("symbol", "?")), res))
        except (ValueError, OSError) as e:
            out.append("- 读取失败 %s：%s" % (p, e))
    if args.top > 0:
        entries.sort(key=lambda kv: len(kv[1].get("trades_detail") or []),
                     reverse=True)
        entries = entries[:args.top]

    diagnosed = skipped = 0
    for label, res in entries:
        try:
            r = diagnose_candidate(res)
        except ValueError as e:
            r = {"skip": "解析失败: %s" % e}
        if r.get("skip"):
            skipped += 1
            out.append(render(label, r))
        else:
            diagnosed += 1
            out.append(render(label, r))
            out.append("")

    out.append("---")
    out.append("合计候选 %d：可诊断 %d，跳过 %d。口径真源 `agent/lifespan_window.py`"
               "（禁止在本脚本外自写同名公式）。" % (len(entries), diagnosed, skipped))
    text = "\n".join(out) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        sys.stderr.write("written: %s\n" % args.out)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
