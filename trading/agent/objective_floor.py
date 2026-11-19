# -*- coding: utf-8 -*-
"""三条底线（董事会指令，不可放宽）：非对称盈亏比 / 高换手 / 周内持仓。

权威来源：`docs/design/设计修订01_三条底线与董事会通道.md`
    「非对称盈亏比 + 高换手 + 周内持仓，这是底线」
    —— 任何放宽（包括 CEO 层阶梯）都不得触及；要改必须走 CEO→董事会申请通道。

设计要点
--------
1. **UNKNOWN ≠ PASS**：度量不到就报 UNKNOWN，绝不允许默认通过。
   本项目的教训：`real_match=None` 被当成"没问题"、`inner_n=-` 被当成"样本够"。
2. **只读**：本模块不改任何状态，只给判定。写申请/批准是 `board_request` 的事。
3. **单一真源**：阈值只在本文件定义一次；消费方不许自写数字。
4. **实测优先**：F1 用 `payoff_ratio`（引擎实测的 平均盈利/平均亏损），
   **不是**设计值 tp/sl —— 后者中位 5.33 而实测可能只有 1.2，两者不可互相替代。

阈值依据（写定于 2026-11-02，实测 33,366 条试次的分布；v5.0 §2.3.1 / R3 2026-11-18 修订）
    F1 payoff ≥ 1.50   —— 与 config.VALIDATE_RULE["payoff_ratio_floor"] 同值（v4.0 为 2.0）
    F2 turnover ≥ 52   —— R3 修订（原 250）：至少每周 1 笔往返交易基线（~52 笔/年），
                          与 config.min_trades_per_year=52 及 F3 周内持仓自然对齐
    F3 持仓 ≤ 7 天      —— 现状中位 0.7 天，"周内"取 7 个日历日（v5.0 未动）
"""

from __future__ import annotations

import logging

log = logging.getLogger("objective_floor")

#: 阈值不复制第二份：能读 config 的一律读 config（D-071：判据只能有一份实现）。
from config import VALIDATE_RULE as _VR

#: F1 的底线值 = config 的终审门禁 4b 赔率地板（**不另立数字**）。
_F1_BASE = float(_VR["payoff_ratio_floor"])

#: F2：每周至少 1 笔往返交易最低基线（~52 笔/年，与 F3≤7 天对齐），不分 a/b 变体统一执行。
_F2_BOARD = 52.0

#: 防御：加严值不得低于 config 的基础值，否则"更严"的语义会被 config 调整悄悄反转。
assert _F2_BOARD >= float(_VR["min_trades_per_year"]), (
    "F2 董事会加严值 %.1f 低于 config.min_trades_per_year %.1f —— 语义已反转，须人工复核"
    % (_F2_BOARD, float(_VR["min_trades_per_year"])))

#: 三条底线的唯一真源。改动此表 = 改动董事会指令，必须走申请通道。
FLOORS = {
    "F1": {
        "label": "非对称盈亏比",
        "field": "payoff_ratio",
        "kind": "min",
        "value": _F1_BASE,          # ← 读 config.VALIDATE_RULE，不复制字面量
        "why": "平均盈利/平均亏损 ≥ %.2f（实测值，非设计 tp/sl）" % _F1_BASE,
    },
    "F2": {
        "label": "高换手",
        "field": "turnover_yr",
        "kind": "min",
        "value": _F2_BOARD,         # ← 每周至少 1 笔往返交易基线（52 笔/年）
        "why": "年化交易频次/换手 ≥ %.0f（每周至少 1 笔往返交易基线）" % _F2_BOARD,
    },
    "F3": {
        "label": "周内持仓",
        "field": "hold_days",
        "kind": "max",
        "value": 7.0,
        "why": "平均持仓 ≤ 7 个日历日（现状中位 0.7 天）",
    },
}

PASS = "PASS"
FAIL = "FAIL"
UNKNOWN = "UNKNOWN"


def _num(v):
    """宽容取数：None/''/非数字 → None。"""
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f != f:  # NaN
        return None
    return f


def hold_days(result):
    """平均持仓天数。优先取字段，否则由 years/trades 推算。

    与项目既有口径一致：`backtest_lib` 的 `years = (n - warm) / ppy`，
    故 `years*365.25/trades` 即"平均每笔占用天数"。
    """
    for k in ("hold_days", "avg_hold_days", "hold_days_avg"):
        v = _num(result.get(k))
        if v is not None:
            return v
    years = _num(result.get("years"))
    trades = _num(result.get("trades"))
    if years is None or trades is None or trades <= 0 or years <= 0:
        return None
    return round(365.25 * years / trades, 1)


def _get(result, field):
    if field == "hold_days":
        return hold_days(result)
    return _num(result.get(field))


def check(result):
    """逐条判定三条底线。

    返回::

        {"F1": {"status": PASS|FAIL|UNKNOWN, "have":…, "need":…, "reason": str},
         "F2": {...}, "F3": {...},
         "all_pass": bool,         # 三条全 PASS 才为 True（UNKNOWN 不算）
         "any_fail": bool,
         "unknown": [..]}
    """
    out = {}
    for key, spec in FLOORS.items():
        have = _get(result, spec["field"])
        if have is None:
            out[key] = {"status": UNKNOWN, "have": None, "need": spec["value"],
                        "reason": "字段 %r 不可用（度量不到，不视为通过）" % spec["field"],
                        "label": spec["label"]}
            continue
        ok = (have >= spec["value"]) if spec["kind"] == "min" else (have <= spec["value"])
        out[key] = {
            "status": PASS if ok else FAIL,
            "have": have,
            "need": spec["value"],
            "kind": spec["kind"],
            "label": spec["label"],
            "reason": "%s %s %.4g（底线 %.4g）"
                      % (spec["label"], "满足" if ok else "不满足", have, spec["value"]),
        }
    out["all_pass"] = all(out[k]["status"] == PASS for k in FLOORS)
    out["any_fail"] = any(out[k]["status"] == FAIL for k in FLOORS)
    out["unknown"] = [k for k in FLOORS if out[k]["status"] == UNKNOWN]
    return out


def digest(result):
    """一行摘要，供台账/日报使用。"""
    r = check(result)
    parts = []
    for k in FLOORS:
        d = r[k]
        tag = {PASS: "✓", FAIL: "✗", UNKNOWN: "?"}[d["status"]]
        parts.append("%s%s" % (k, tag))
    return "底线[%s]all_pass=%s" % (" ".join(parts), r["all_pass"])


def floor_values():
    """当前底线的生效值（供放宽阶梯断言"未触及底线"）。"""
    return {k: (v["field"], v["kind"], v["value"]) for k, v in FLOORS.items()}
