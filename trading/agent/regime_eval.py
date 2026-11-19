"""条件内评估（regime-conditional evaluation）—— DoD「条件内评估 v1」§2 实现。

要解决的问题（DoD §0）：条件策略（`params.state_gate` 方向门）在**对应的行情切片**里
是赚钱的，而现行门禁按**全样本**算 E / Payoff / TPY，条件外的亏损把它拖成负期望 ⇒
被判死。本模块给出「条件内 / 条件外」两套指标，供门禁下一阶段（独立立项，需
`guard.grant`）参考。**本模块不改任何门禁、不改生成层、不改既有模块语义。**

归属判据（DoD §2 要求写进 docstring 并测，测试见
`tests/test_regime_eval.py::test_must_pass_attribution_uses_entry_bar`）：

    一笔交易的行情归属 = **入场那根 bar 的行情标签**（`trades_detail[i]["entry_bar"]`），
    与 `state_gate` 的生效语义一致；**不是持仓期间任意时刻，也不是出场时刻**。

为什么必须以入场 bar 为准：`state_gate` 在 `factor_combo._post_synthesis` 里作用于
**信号 bar**，而 `_simulate` 在下一根 bar 开盘成交并把它记为 `entry_bar`；此后
`_persist_direction`（D-026「严禁盘中浮动重算自掐仓位」）会让仓位跨越多次行情切换，
止损后也会在**任意** bar 重入 ⇒ 同一笔交易的出场 bar 常常落在别的行情里。按出场 bar
归属会把「在条件内开的仓」错记成「条件外的亏损」，方向恰好相反。

分类器：**复用既有实现**，不自创口径。
`classify()` 直接调用 `backtest_lib.state_labels`（ER>=0.35 + 波动率分位>=0.70，严格无前视，
预热期 `None`）—— 它就是 `backtest_lib` 里的那个"行情状态识别器"，也是 `done.json` 里
`state_edge` 这张分状态期望表的**唯一来源**。DoD §0 的前提「实测条件内 pf 1.03~1.28」正是用
这个口径量出来的，故本模块默认与**前提同源**、与既有数据可比。

    ⚠️ DoD §2 与任务书写的是 `backtest_lib.classify_market_states`，**该符号名不存在**；
    `backtest_lib` 里同职责的函数实名是 `state_labels`（同一份实现，不是"换了实现"）。

    ⚠️ 仓库里还有**第二个**状态分类器：`factor_combo.classify_market_states`（ER>=0.42，
    窗口同为 48/96）。它才是 `state_gate` **实际生效时**用的那一个
    （`factor_combo._post_synthesis` → `apply_regime_gating`）。两套口径差 2~3 倍
    （同一快照：ER0.35 口径 31 条 `specificity_ok` / ER0.42 口径 13 条），故
    `scripts/run_regime_baseline.py` **并列**给出两张表（表 A = 本模块默认口径，
    表 B = 与 `state_gate` 同源口径），且 :func:`compute_with_labels` 允许显式换标签复算
    —— **绝不静默替换口径**。选哪一张接门禁，是 Lead 的裁定项（见 D4 §6）。

指标口径：`inner_E` / `inner_tpy` / `inner_pf` / `inner_wr` **不再另写公式**，一律委托
`backtest_lib._trade_stats`（`expected_payoff_r` / `profit_factor` / `win_rate` 的
唯一实现）与 `trades_per_year` 的同一分母约定；**窗口也同一约定**：`_win_metrics` 用
`lo <= exit_bar < hi` 过滤交易（`backtest_lib.py:_win_metrics`），故本模块的
inner/outer 分组前先施加同一 `warm` 窗口过滤，否则「条件内 E」与「全样本 E」不可比。

    已知口径后果（不掩饰）：`_trade_stats` 在**零亏损**时把 PF 记为 `0.0`
    （`backtest_lib.py:_trade_stats` 的反作弊口径：「无亏损样本=下行风险未被市场证伪，
    禁止 avg_win*100 人造后门刷期望值」），且 payoff 记 0.0 ⇒ 全赢样本 E=0.0。
    因此「条件内全赢」的候选**按既有口径不可能** `specificity_ok=True`
    （DoD §4B must-pass 的字面 fixture 与此口径冲突，见 `tests/test_regime_eval.py`
    的说明与 D4 报告 §6）。
"""

from __future__ import annotations

import logging

log = logging.getLogger("regime_eval")

#: 允许评估的条件（DoD §2 固定，不得增删）。
#: `vol_squeeze` 刻意不在其中：`worker_pipeline.py:235` 明令禁用该门
#: （「c1045 证实假突破严重亏损」），故对本模块而言它是「无有效门控」⇒ `no_gate`。
REGIMES = ("trend_up", "trend_down", "vol_expand")

#: 判据只能有一份实现：截断常量与统计口径都**直接 import**，不复制字面量、不重写公式。
from backtest_lib import LOCKED_FRACTION, _trade_stats  # noqa: E402

from backtest_lib import state_labels as _classify_market_states  # noqa: E402


def search_rows(rows):
    """把行情行裁剪到 `run_backtest(mode="search")` 实际看到的那一段。

    入场 `entry_bar` / 出场 `exit_bar` 都是**裁剪后**行数组的下标，且搜索段是尾部
    截断（锁定的末段不可见）⇒ 头下标不变、长度变。:func:`compute` 的窗口过滤
    （`warm <= exit_bar < n`）依赖 `n`，故调用方必须传入**同一段**行数组。

    `LOCKED_FRACTION` 直接 import 自 `backtest_lib`（不复制字面量）；算式与
    `run_backtest` 内联的那一行逐字相同 —— 由
    `tests/test_regime_eval.py::test_search_rows_matches_backtest_locked_fraction` 钉住。
    """
    n = len(rows)
    return rows[:int(n * (1 - LOCKED_FRACTION))]


def eval_window(n_bars, ppy):
    """评估窗口起点 `warm` —— 与 `backtest_lib.run_backtest` 同一算式。

    `warm = min(n // 3, max(210, int(ppy)))`（`backtest_lib.py` 中 `n = len(eq)` 之后
    那一行）。单独抽成函数是为了让测试能钉死「同一算式」，而不是两处手抄。
    """
    n = int(n_bars)
    p = int(float(ppy or 0))
    return min(n // 3, max(210, p))


def classify(closes, highs, lows):
    """逐 bar 行情分类，返回与 `closes` 等长的标签列表。

    返回元素 ∈ `{trend_up, trend_down, vol_expand, vol_squeeze, None}`；`None` 是既有
    实现的**预热期**语义（数据不足时如实留空，**不伪造成 vol_squeeze**）。

    实现：**直接委托** `backtest_lib.state_labels`（复用既有实现，不自创分类器 ——
    `tests/test_regime_eval.py::test_classify_delegates_to_existing_impl` 用同一输入的
    逐位相等来钉死）。换成 `factor_combo.classify_market_states` 的对照见
    `scripts/run_regime_baseline.py` 表 B（那是"与 `state_gate` 同源"的另一种读法）。

    `highs` / `lows` 不参与计算（既有分类器只吃 `closes`）。保留这两个参数是为了与
    DoD §2 的签名一致；调用方必须**照实**传入真实序列，不得以 `closes` 顶替
    （D-015 诚实数据纪律：宁可诚实失败，不可造假）。
    """
    if len(closes) != len(highs) or len(closes) != len(lows):
        raise ValueError(
            "classify: closes/highs/lows 长度不一致(%d/%d/%d)——拒绝错位喂入"
            % (len(closes), len(highs), len(lows)))
    labels = _classify_market_states(closes)
    if len(labels) != len(closes):
        # 既有实现保证等长；这里只做不变式断言（不等长=上游被改坏，宁可不沉默）
        raise ValueError("classify: 既有实现返回长度 %d != %d" % (len(labels), len(closes)))
    return list(labels)


def _blank(gate):
    """`compute()` 的全键模板：**任何 status 下所有键都存在**（DoD §2）。"""
    return {
        "status": "no_gate",
        "gate": gate,
        "inner_n": 0,
        "outer_n": 0,
        "inner_pf": None,
        "outer_pf": None,
        "inner_E": None,
        "inner_tpy": None,
        "inner_tpy_window": None,  # 另一种时间归一（全窗）——只为让两种读法都可复核
        "inner_wr": None,
        "specificity_ok": False,
        # ── 以下为诊断键（不在 DoD 必需清单里，但缺了就无法复核口径）──
        "inner_bars": 0,           # 评估窗内 gate 成立的 bar 数（inner_tpy 的时间分母）
        "n_bars": 0,               # 本次传入的 closes 长度（= 回测 search 段长度）
        "warm": 0,                 # 评估窗起点
        "trades_window": 0,        # 落在评估窗内的交易数（分母口径与 _win_metrics 一致）
        "trades_reported": 0,      # result["trades"]（回测自己报的全样本交易数）
        "inner_zero_loss": False,  # inner 零亏损 ⇒ 既有口径 PF=0.0（反作弊），非「不赚钱」
        "outer_zero_loss": False,
        "note": "",
    }


def _as_trade(t):
    """`trades_detail` 元素 → `_trade_stats` 认识的 5 元组（entry, exit, pnl, kind, dir）。"""
    return (int(t.get("entry_bar", -1)), int(t.get("exit_bar", -1)),
            float(t.get("pnl") or 0.0), t.get("exit_kind") or "signal",
            int(t.get("direction") or 1))


def compute(result, closes, highs, lows, gate):
    """对单个候选算条件内/外指标（DoD §2 契约）。

    参数
    ----
    result : dict
        单条回测结果（`backtests/c*/done.json` 的 `results[i]`）。必须含
        `params.state_gate`、`trades_detail`、`ppy`、`trades`。
    closes, highs, lows : Sequence[float]
        **回测 search 段**的行情序列（用 :func:`search_rows` 裁剪；三者等长）。
    gate : str
        期望的条件，必须 ∈ :data:`REGIMES`。

    返回
    ----
    dict，键见 :func:`_blank`（**所有键在任何 status 下都存在**）：

      `status` ∈ `ok / no_gate / insufficient`；

      * `no_gate`     —— `gate` 不在 REGIMES，或 result 无 `state_gate` / 与 `gate` 不符；
      * `insufficient`—— 分类器给不出标签（序列过短/全 None）、缺 `ppy`、评估窗内无交易；
      * 以及「result 自身指标与本窗口不一致」（净值归零导致 `full={}`）——此时全样本
        口径不存在，不得拿复算冒充它。

    `specificity_ok` 判定（DoD §3，唯一口径，不增不减）::

        inner_n >= inner_n_floor and inner_pf is not None and inner_pf > 1.0
        and (outer_pf is None or inner_pf > outer_pf)

    ⚠️ `inner_n_floor` 是**运行时生效地板**（`effective_inner_n_floor()`，
    真源 `relax_ladder.effective("inner_n_floor")`；level 0 时 = 30）。
    `outer_pf is None` 当且仅当条件外没有任何交易（`outer_n == 0`）。
    """
    # ── 1. 门控前置条件（DoD §2：无 state_gate 或不匹配 ⇒ no_gate）──────────
    out = _blank(gate)
    note = _gate_problem(result, gate)
    if note is not None:
        out["note"] = note
        return out

    # ── 2. 行情序列与标签（复用既有分类器）───────────────────────────────
    n = len(closes)
    out["n_bars"] = n
    if n < 5 or len(highs) != n or len(lows) != n:
        out["status"] = "insufficient"
        out["note"] = "行情序列过短或长度不一致(n=%d/%d/%d)" % (n, len(highs), len(lows))
        return out
    labels = classify(closes, highs, lows)
    return compute_with_labels(result, labels, gate)


def compute_with_labels(result, labels, gate):
    """同 :func:`compute`，但**标签由调用方给出**（用于口径敏感性对照）。

    存在的唯一理由：`scripts/run_regime_baseline.py` 要做「换分类器」的对照
    （`backtest_lib.state_labels` vs `factor_combo.classify_market_states`），
    而 §3 的判定规则与窗口/归属口径**只能有一份实现** —— 若脚本自己再写一遍分组，
    两张表之间的差异就分不清是分类器造成的还是复制走样造成的（D-071 的教训）。
    生产打标（`nodes/backtest.py`）走 :func:`compute`，不走这里。
    """
    out = _blank(gate)
    note = _gate_problem(result, gate)
    if note is not None:
        out["note"] = note
        return out
    n = len(labels)
    out["n_bars"] = n
    if n < 5:
        out["status"] = "insufficient"
        out["note"] = "标签序列过短(n=%d)" % n
        return out
    if all(lab is None for lab in labels):
        out["status"] = "insufficient"
        out["note"] = "分类器未给出任何标签（既有实现的预热判据未满足）"
        return out
    return _evaluate(out, result, labels, gate)


def _gate_problem(result, gate):
    """返回「不能评估」的原因字符串；可评估返回 None（DoD §2 的 no_gate 判定）。"""
    if gate not in REGIMES:
        return "gate 不在 REGIMES(%s)" % (REGIMES,)
    if not isinstance(result, dict):
        return "result 不是 dict"
    params = result.get("params") or {}
    rg = params.get("state_gate") if isinstance(params, dict) else None
    if rg is None or str(rg) != str(gate):
        return "result 无 state_gate 或与 gate 不匹配(result=%r)" % (rg,)
    return None


def _evaluate(out, result, labels, gate):
    """分组 + 统计 + 判定（§3 规则与窗口口径的**唯一**实现）。"""
    n = len(labels)
    ppy = float(result.get("ppy") or 0.0)
    if ppy <= 0.0:
        out["status"] = "insufficient"
        out["note"] = "result 缺 ppy（无法换算年化）"
        return out
    warm = eval_window(n, ppy)
    out["warm"] = warm
    if n - warm <= 0:
        out["status"] = "insufficient"
        out["note"] = "评估窗为空(n=%d<=warm=%d)" % (n, warm)
        return out

    # ── 3. 交易集：先施加与 _win_metrics 相同的窗口过滤（lo <= exit_bar < hi）──
    detail = result.get("trades_detail") or []
    if not isinstance(detail, list) or not detail:
        n_tr = int(result.get("trades") or 0)
        out["status"] = "insufficient"
        out["note"] = ("候选零成交（result.trades=0，无明细可归属）" if n_tr == 0
                       else "result 有 %d 笔成交但 trades_detail 为空——明细未落盘" % n_tr)
        return out
    tw = [_as_trade(t) for t in detail if isinstance(t, dict)]
    tw = [t for t in tw if warm <= t[1] < n]
    out["trades_window"] = len(tw)
    out["trades_reported"] = int(result.get("trades") or 0)
    # 净值归零的候选：`_win_metrics` 返回 None ⇒ `full={}` ⇒ result 的 trades/E/PF 全 0，
    # 而 trades_detail 仍有记录。此时「全样本口径」不存在，不得拿本模块的复算冒充它。
    if out["trades_reported"] == 0 and tw:
        out["status"] = "insufficient"
        out["note"] = ("回测全样本指标未定义（result.trades=0 但窗口内有 %d 笔："
                       "净值路径触及 0 ⇒ _win_metrics 返回 None），无法与全样本口径并列"
                       % len(tw))
        return out
    if not tw:
        out["status"] = "insufficient"
        out["note"] = "评估窗内无交易（warm=%d, n=%d）" % (warm, n)
        return out

    # ── 4. 按【入场 bar 的标签】分组（DoD §2 归属判据）─────────────────────
    inner, outer = [], []
    for t in tw:
        eb = t[0]
        if not (0 <= eb < n):
            continue  # 下标越界：不归属，不猜
        lab = labels[eb]
        if lab == gate:
            inner.append(t)
        elif lab is not None:
            outer.append(t)   # 条件外 = 除 gate 外的全部已知行情（含 vol_squeeze）
        # lab is None（预热期）⇒ 既不属内也不属外

    si = _trade_stats(inner)
    so = _trade_stats(outer)
    out["inner_n"] = len(inner)
    out["outer_n"] = len(outer)
    out["inner_bars"] = sum(1 for i in range(warm, n) if labels[i] == gate)
    if inner:
        out["inner_pf"] = si["profit_factor"]
        out["inner_E"] = si["expected_payoff_r"]
        out["inner_wr"] = si["win_rate"]
        out["inner_zero_loss"] = not any(t[2] < 0 for t in inner)
    if outer:
        out["outer_pf"] = so["profit_factor"]
        out["outer_zero_loss"] = not any(t[2] < 0 for t in outer)
    # inner_tpy：与 `trades_per_year = trades / years` **同一算式**，分母换成
    # 「条件成立的时间跨度」= inner_bars / ppy。不是另起一套公式。
    if out["inner_bars"] > 0:
        out["inner_tpy"] = round(out["inner_n"] / (out["inner_bars"] / ppy), 1)
    else:
        out["inner_tpy"] = 0.0
    # 另一种读法：分母仍用**全窗**时间跨度（= trades_per_year 的原分母）。
    # 两种读法用途不同，故都给出、都可复核，报告里并列，不择其一偷偷替换：
    #   · inner_tpy（条件内时间归一）= "在这个行情里，交易频率有多高"；
    #   · inner_tpy_window（全窗归一）= "上到全年日历里，实际一年会下多少单"。
    span = n - warm
    if span > 0:
        out["inner_tpy_window"] = round(out["inner_n"] / (span / ppy), 1)

    # ── 5. specificity 判定（DoD §3 唯一口径）────────────────────────────
    # D-129：样本地板读**运行时生效地板**（level 0 == 30 == 改前值）。
    # 为什么这处也要改：侧车里的 `specificity_ok` 与入口/终审门禁用的是**同一把尺子**；
    # 若门禁按生效地板（如放宽到 20）采信 `inner_E`、而侧车仍按 30 判
    # `specificity_ok=False`，同一批产物会自相矛盾（D-071 同型：同一概念两个真源）。
    out["status"] = "ok"
    out["specificity_ok"] = bool(
        out["inner_n"] >= effective_inner_n_floor()
        and out["inner_pf"] is not None
        and out["inner_pf"] > 1.0
        and (out["outer_pf"] is None or out["inner_pf"] > out["outer_pf"])
    )
    if out["inner_zero_loss"] and out["inner_n"]:
        out["note"] = ("inner 零亏损 ⇒ 既有 _trade_stats 口径 PF=0.0（反作弊），"
                       "故 specificity_ok 必为 False；这不是「没赚钱」，是既有口径如此")
    return out


def digest(results):
    """把一批已打标的 result 归约成一句可读摘要（供节点日志，纯展示、不作判据）。"""
    tagged = [r.get("regime_eval") for r in (results or [])
              if isinstance(r, dict) and isinstance(r.get("regime_eval"), dict)]
    ok = [t for t in tagged if t.get("status") == "ok"]
    spec = [t for t in ok if t.get("specificity_ok")]
    return ("[regime_eval] 打标 %d 条 / 可评估 %d 条 / specificity_ok %d 条"
            % (len(tagged), len(ok), len(spec)))


# ==============================================================================
# v2 追加段（2026-10-31 裁定书《条件内评估 v2》）—— **纯追加**，不改上面任何一行
#
# D7（裁定 1）：主口径 = `factor_combo.classify_market_states`（ER>=0.42，窗口 48/96）。
#   理由：`state_gate` 在运行时**真正生效**的是它
#   （`factor_combo._post_synthesis` → `apply_regime_gating`）；评价必须与策略实际
#   遵守的规则同源。`backtest_lib.state_labels`（ER>=0.35）**降级为诊断口径，不作判据**
#   —— :func:`classify` 一字未改，仍是它的唯一入口（v1 契约 + `done.json:state_edge`
#   同源），v1 的 23 项测试因此逐条保持绿。
#
# D8（裁定 4）：`inner_tpy_norm = inner_n / (在条件内停留的年数)`。
#   "在条件内停留的年数" = 评估窗内 gate 成立的 bar 数 / ppy = `inner_bars / ppy`
#   （窗口口径与 `_win_metrics` 同一约定 `warm <= exit_bar < n`）。这正是
#   :func:`_evaluate` 里 `inner_tpy` 的算式 ⇒ **两者恒等**。v2 不另写第二套公式
#   （D-071：判据只能有一份实现），只把这个数量**显式命名**为 `inner_tpy_norm`
#   并落进侧车/报告，避免"门禁到底该读哪个字段"被再读成两个口径。
#   全窗归一的 `inner_tpy_window` 保留为**观测值**，不再作为否决依据。
# ==============================================================================

#: D7 主口径标识（落进侧车顶层 `classifier` 与每条标签的 `classifier` 字段）。
PRIMARY_CLASSIFIER = "factor_combo"

#: 诊断口径标识（`backtest_lib.state_labels`）—— **诊断口径，不作判据**。
DIAGNOSTIC_CLASSIFIER = "state_labels"

#: 与门禁现行 TPY 线同值（`evolve_gate` 的 `min_trades_per_year`）。**仅作对照展示**：
#: 本模块不改任何门禁阈值，这个常量只用来回答"归一后是否 >=120"。
TPY_NORM_GATE = 120.0

#: 侧车 `items[i]` 的必需字段（裁定 3 原文，逐字照抄；顺序即落盘顺序）。
SIDECAR_ITEM_FIELDS = ("key", "gate", "inner_n", "outer_n", "inner_pf", "outer_pf",
                       "inner_E", "inner_tpy", "inner_tpy_norm", "specificity_ok")

_KEY_FALLBACK_WARNED = [False]


def classify_factor_combo(closes, highs, lows):
    """D7 主口径逐 bar 分类：**直接委托** `factor_combo.classify_market_states`。

    返回元素 ∈ `{trend_up, trend_down, vol_expand, vol_squeeze, None}`，与 `closes`
    等长（`None` = 预热期，如实留空，不伪造成 `vol_squeeze`）。

    与 :func:`classify` 的唯一区别是**分类器**（ER 0.42 vs 0.35）——窗口、归属、
    判定规则全部共用 :func:`compute_with_labels`，所以两张表的差异只可能来自分类器。
    这就是 D7 要"同一个尺子"的原因：`state_gate` 生效时用的是这一个。

    `highs` / `lows` 不参与计算（既有分类器只吃 `closes`），保留参数是为了与
    :func:`classify` 同签名、并**强制调用方照实**传入真实序列（长度不一致即诚实失败，
    不补零不截断）。
    """
    n = len(closes)
    if n != len(highs) or n != len(lows):
        raise ValueError(
            "classify_factor_combo: closes/highs/lows 长度不一致(%d/%d/%d)——拒绝错位喂入"
            % (n, len(highs), len(lows)))
    import factor_combo  # 延迟导入：只有主口径路径才需要它（纯标准库，无副作用）
    labels = factor_combo.classify_market_states(closes)
    if len(labels) != n:
        raise ValueError("classify_factor_combo: 既有实现返回长度 %d != %d" % (len(labels), n))
    return list(labels)


def _finalize_primary(out):
    """给一条主口径标签补 v2 字段：`classifier`（D7）与 `inner_tpy_norm`（D8）。"""
    out["classifier"] = PRIMARY_CLASSIFIER
    # D8：inner_tpy 的算式就是"条件内年化"（inner_n / (inner_bars/ppy)）⇒ 直接取它，
    # 不重算。重算会变成第二份实现，两处一旦漂移就分不清哪个是判据。
    out["inner_tpy_norm"] = out.get("inner_tpy")
    out["tpy_norm_ge_gate"] = bool(
        out["inner_tpy_norm"] is not None and out["inner_tpy_norm"] >= TPY_NORM_GATE)
    return out


def primary_blank(gate, note, status="insufficient"):
    """主口径的"不可评估"标签（全键存在 + `inner_tpy_norm=None` + 原因可见）。"""
    out = _blank(gate)
    out["status"] = status
    out["note"] = note
    return _finalize_primary(out)


def compute_primary_with_labels(result, labels, gate):
    """D7 主口径评估（标签由调用方给出）。

    存在的理由与 :func:`compute_with_labels` 相同：同一数据集上多条候选共用一次
    `classify`（5m 满窗 8.9 万 bar，逐候选重算分类器是纯浪费），但**判定/窗口/归属
    仍只有 :func:`_evaluate` 一份实现**。
    """
    return _finalize_primary(compute_with_labels(result, labels, gate))


def compute_primary(result, closes, highs, lows, gate):
    """D7+D8 主口径评估：B 分类器 + `inner_tpy_norm` 显式落键。

    返回键 = v1 的 `_blank()` 全键 + `classifier` / `inner_tpy_norm` /
    `tpy_norm_ge_gate`。任何 status 下这些键都存在（下游不必判 None 键是否存在）。
    """
    n = len(closes)
    if n < 5 or len(highs) != n or len(lows) != n:
        return primary_blank(
            gate, "行情序列过短或长度不一致(n=%d/%d/%d)" % (n, len(highs), len(lows)))
    return compute_primary_with_labels(result, classify_factor_combo(closes, highs, lows), gate)


def candidate_key(result, fallback=None):
    """一条候选的稳定可读键（侧车 `items[i].key`，用于逐条复核与两口径取交集）。

    口径与试验台账**同一份实现**（`trials_ledger.key_of` =
    `{template}@{symbol}@{tf}:{params}`，D-053），不在这里重抄：
    台账模块不可用时退回 `{template}@{symbol}@{tf}#<idx>` 并**告警一次**
    （键仍可定位，绝不返回 None 让字段静默消失）。`<idx>` 是结果在本批 `results`
    里的下标，保证同批内唯一（同一 tpl/sym/tf/params 可能被重复评估）。
    """
    base = None
    try:
        import trials_ledger
        base = trials_ledger.key_of(result)
    except Exception as e:  # noqa: BLE001 —— 取键失败只降级键格式，不影响打标
        if not _KEY_FALLBACK_WARNED[0]:
            _KEY_FALLBACK_WARNED[0] = True
            log.warning("candidate_key: trials_ledger.key_of 不可用(%s: %s)，"
                        "本批改用本地拼键（只影响可读性，不影响任何指标）",
                        type(e).__name__, e)
        base = None
    if not base:
        r = result if isinstance(result, dict) else {}
        base = "%s@%s@%s" % (r.get("template", "?"), r.get("symbol", "?"), r.get("tf", "?"))
    return "%s#%s" % (base, "-" if fallback is None else fallback)


def sidecar_item(result, tag, fallback=None):
    """把一条标签规约成侧车 `items[]` 元素（裁定 3 的 10 字段 + status/note 诊断）。

    10 个必需字段一律**照抄标签原值**（不做二次计算、不做单位换算），所以
    "侧车内容与内存标签一致"是逐字段可验证的等式，而不是另算一遍的近似。
    """
    tag = tag if isinstance(tag, dict) else {}
    item = {}
    for f in SIDECAR_ITEM_FIELDS:
        item[f] = candidate_key(result, fallback) if f == "key" else tag.get(f)
    item["status"] = tag.get("status")
    item["note"] = tag.get("note") or ""
    return item


def sidecar_payload(cycle, items):
    """裁定 3 的侧车对象：`{"cycle": N, "classifier": "factor_combo", "items": [...]}`。"""
    return {"cycle": int(cycle), "classifier": PRIMARY_CLASSIFIER, "items": list(items)}


# ==============================================================================
# D10（入口门禁接线，2026-10-31）：共享侧车读取器 + 入口 E 判据**唯一实现**
#
# 背景（DoD D10 §0）：条件内评估的侧车在写、终审门（D9）已接，但**入口三重门禁**
# （`challenge.py` 的 `_is_dual_gated` / `optimize.py` 的三重门禁前置）仍用全样本 E
# ⇒ 条件策略候选死在更早的一步，根本流不到终审门。D10 把"样本内 E"这条判据接进
# 入口门禁，让候选能真的流下去。
#
# 与终审门（`agent/nodes/evolve_gate.py`，**禁区、只读参考**）口径**完全一致**：
#   · 同一侧车路径 `backtests/c<cycle>/regime_eval.json`（目录名格式 `c%03d`）
#   · 同一侧车格式 `{"cycle": N, "classifier": "factor_combo", "items": [...]}`
#   · 同一 `classifier` 取值（裁定 1：主口径 = `state_gate` 运行时真正生效的那一个）
#   · 同一 `inner_n` 地板（`inner_E` 在 2~30 笔上就是抽样噪声）。
#     ⚠️ D-129 起两侧读的都是**运行时生效地板**（`relax_ladder.effective("inner_n_floor")`；
#     level 0 时 == 30）。改前这里与终审门各写一个 30 ⇒ 阶梯推进后两侧会分叉。
#   · 同一 fail-open 契约（缺侧车/损坏/cycle 不符/classifier 不符/标签缺失/
#     status 非 ok/inner_n 不足 ⇒ 一律走旧口径 + warning，**不得**读成"不合格"）
#   · 同一原因码字面（便于两侧日志逐条对账）
#
# **不动的判据**（DoD D10 §2 明令）：TPY 不动（仍读全窗 `result.trades_per_year`）、
# Payoff 不动（仍读全样本实绩赔率 ≥ 2.0）。本模块只提供"条件内 E 怎么取、怎么比、
# 怎么记日志"，**不引入任何新阈值**：`120 / 0.20 / 2.0` 在 level 0 一字未动；
# E 阈值与 `inner_n` 地板改读 `relax_ladder.effective()`（level 0 分别等于
# `config.VALIDATE_RULE["min_expectancy_r"]` 与 `MIN_INNER_N`，**逐值不变**）。
# ==============================================================================
import json  # noqa: E402 —— D10 追加段（标准库，无副作用）
import os  # noqa: E402

#: 侧车文件名（与 writer `agent/nodes/backtest.py:REGIME_SIDECAR_NAME` 逐字相同）
SIDECAR_NAME = "regime_eval.json"

#: `inner_n` 地板在 **level 0（基线）** 的取值（与终审门 `evolve_gate.REGIME_MIN_INNER_N`
#: 逐字相同 = 30）。
#: 理由：`inner_E = W*Payoff-(1-W)` 的抽样方差随 n 走，2~30 笔上的 `inner_E` 是噪声；
#: 拿它替代全样本 E 等于取消这道门。**低于地板 = 本候选不参与条件内判定**
#: （降级回旧口径，**不是**判死）——判死与否仍由旧口径（及 TPY/Payoff）决定。
#:
#: ⚠️ **D-129（2026-11-03）起本常量的角色变了**：它只是"level 0 基线"，
#: **判定处一律读 :func:`effective_inner_n_floor`**（真源 = `relax_ladder.effective()`）。
#: 保留常量是为了让「level 0 等于 config / 等于终审门」这件事仍可被文档与测试引用
#: （`tests/test_regime_entry_gate.py::test_inner_n_floor_matches_final_gate`）。
MIN_INNER_N = 30

#: fail-open 告警去重状态（按 cycle 重置；同一 cycle 同一 (node, reason) 只告警一次）
_ENTRY_WARN = {"cycle": object(), "done": set()}


# ---------------------------------------------------------------- 生效阈值（D-129）
#
# 背景（HANDOFF_20261103 §10 P0-2 Level 2 / Level 4）：放宽阶梯把 `inner_n_floor`
# 与 `min_expectancy_r` 的**生效值**改掉了，但入口门禁仍读 level 0 的常量 ⇒
# `20<=inner_n<30` 与 `0.15<=E<0.20` 的候选在 `challenge`/`optimize` 阶段就被淘汰，
# 根本流不到终审门（Level 2/4 等于没上膛）。
#
# ⇒ 本模块的**判定处**一律读下面两个函数；它们是 `relax_ladder.effective()` 的
# **唯一**入口（`challenge._e_gate()` / `optimize._e_gate()` 也委托到这里，不另写一份）。

def effective_inner_n_floor():
    """`inner_n` 地板的**运行时生效值**（int）。level=0 ⇒ 逐值等于 `MIN_INNER_N`。

    读不到 `relax_ladder` 时**回落基线**（= 改前行为）并 `log.warning` 留痕。
    这里不 fail-closed：`inner_n` 地板不是否决门，它只决定"用条件内 E 还是回旧口径"，
    ⇒ 一次状态文件故障应当退回**改前行为**，而不是把全部候选拒掉（D-112：
    噪声/停产比沉默更糟；方向与「降级必须可见」一致：留痕，不收紧）。
    """
    base = int(MIN_INNER_N)
    try:
        import relax_ladder as _relax
        v = int(_relax.effective("inner_n_floor"))
    except Exception as e:  # noqa: BLE001 —— 依赖不可读不得改变门禁方向
        log.warning("[RELAX] inner_n 地板不可读（%s: %r）⇒ 回落 level 0 基线 %d",
                    type(e).__name__, e, base)
        return base
    if v < 1:
        # 地板 <1 等于取消这道门（0 笔也能参与条件内判定）⇒ 不认，回落基线并留痕
        log.warning("[RELAX] inner_n 地板生效值非法（%r）⇒ 回落 level 0 基线 %d", v, base)
        return base
    return v


def effective_min_expectancy_r():
    """E 门阈值的**运行时生效值**（float）。level=0 ⇒ 等于 `VALIDATE_RULE` 原值。

    与 `effective_inner_n_floor` 同一条理由：读不到就回落基线并留痕，
    **不 fail-closed**（这里只决定 `inner_E` 与谁比，不决定"能不能判"）。
    """
    from config import VALIDATE_RULE
    base = float(VALIDATE_RULE["min_expectancy_r"])
    try:
        import relax_ladder as _relax
        return float(_relax.effective("min_expectancy_r"))
    except Exception as e:  # noqa: BLE001
        log.warning("[RELAX] min_expectancy_r 不可读（%s: %r）⇒ 回落 level 0 基线 %.4f",
                    type(e).__name__, e, base)
        return base


def _strict_number(value):
    """严格取数：bool / 非数值 / NaN / ±inf 一律视为**不可用**（返回 None）。

    与终审门 `evolve_gate._regime_number` 同口径：不可用必须 fail-open，
    **不能当成 0.0 去判 FAIL**（宪法判据：读不到 ≠ 不合格）。
    """
    if isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if v != v or v in (float("inf"), float("-inf")):
        return None
    return v


def _fmt_number(value):
    """数值格式化（不可用 ⇒ `-`，与终审门 `_regime_fmt` 同风格）。"""
    v = _strict_number(value)
    return "-" if v is None else "%.4f" % v


def sidecar_path(cycle):
    """本轮侧车路径（目录名格式与 writer 逐字相同：`c%03d`）。

    抄错目录名格式 = 永远读不到侧车 ⇒ 静默退回旧口径 ⇒ 整个 D10 白做。
    """
    from config import D_BACKTESTS
    return os.path.join(os.fspath(D_BACKTESTS), "c%03d" % int(cycle), SIDECAR_NAME)


def merge_sidecar_items(cycle, items):
    """D-132：把变体批的侧车条目并入本轮主侧车（按 base key 去重，幂等）。

    背景（2026-11-03 两小时实测）：主侧车只含 `backtest` 节点的主批候选；
    `challenge` / `optimize` 的变体在各自 outdir 回测，但入口门只读主侧车
    ⇒ 变体**永远** `label_missing`（窗口内 150 次）→ fail-open 回旧口径 →
    按 `E<0.20` 拒掉 ⇒ 变体阶段结构性零幸存者、`validated` 恒为 0。
    本函数只做"把已算出的标签并进同一份侧车"，不改任何门禁判据。
    """
    if not items:
        return 0
    try:
        cyc_n = int(cycle)
    except (TypeError, ValueError):
        return 0
    payload, _reason = load_labels_detail(cyc_n)
    base_items = list((payload or {}).get("items") or [])
    have = {str(it.get("key", "")).rsplit("#", 1)[0]
            for it in base_items if isinstance(it, dict)}
    added = 0
    for it in items:
        if not isinstance(it, dict):
            continue
        k = str(it.get("key", "")).rsplit("#", 1)[0]
        if not k or k in have:
            continue
        base_items.append(it)
        have.add(k)
        added += 1
    if not added:
        return 0
    from state import write_json_atomic
    write_json_atomic(sidecar_path(cyc_n), sidecar_payload(cyc_n, base_items))
    return added


def load_labels_detail(cycle):
    """读本轮侧车，返回 `(labels|None, reason)`。

    fail-open 契约（与终审门 `_regime_sidecar_items` **逐条同源**，校验顺序也一致：
    cycle → classifier → items）：
      · 文件不存在        ⇒ (None, "sidecar_missing")
      · 文件损坏/读不出  ⇒ (None, "sidecar_corrupt")
      · 顶层不是对象      ⇒ (None, "sidecar_bad_shape")
      · 缺 `cycle` 键     ⇒ (None, "cycle_missing")
      · `cycle` 非整数     ⇒ (None, "cycle_invalid")
      · `cycle` 与本轮不符 ⇒ (None, "cycle_mismatch")   ← 读到别的轮次的标签
      · 缺 `classifier` 键 ⇒ (None, "classifier_missing")
      · `classifier` 不符  ⇒ (None, "classifier_mismatch")
      · `items` 不是 list  ⇒ (None, "sidecar_bad_shape")

    用 `json.load` 而不是 `state.read_json`：后者对「不存在 / 损坏 / 权限错」同回
    默认值，**分不出「没有」与「读不到」**（D-117 已在本项目踩过），而 fail-open
    告警必须带**真实**原因。
    """
    try:
        cyc_n = int(cycle)
    except (TypeError, ValueError):
        return None, "cycle_invalid"
    path = sidecar_path(cyc_n)
    if not os.path.exists(path):
        return None, "sidecar_missing"
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
        payload = json.loads(raw.decode("utf-8"))
    except Exception:  # noqa: BLE001 —— 旁路产物损坏不得改变门禁行为
        return None, "sidecar_corrupt"
    if not isinstance(payload, dict):
        return None, "sidecar_bad_shape"
    # ---- `cycle` 必须存在、可解析、且等于本轮 ----
    payload_cyc = payload.get("cycle")
    if payload_cyc is None:
        return None, "cycle_missing"
    try:
        payload_cyc_n = int(payload_cyc)
    except (TypeError, ValueError):
        return None, "cycle_invalid"
    if payload_cyc_n != cyc_n:
        return None, "cycle_mismatch"
    # ---- `classifier` 必须存在且等于主口径 ----
    classifier = payload.get("classifier")
    if classifier is None:
        return None, "classifier_missing"
    if str(classifier) != PRIMARY_CLASSIFIER:
        return None, "classifier_mismatch"
    items = payload.get("items")
    if not isinstance(items, list):
        return None, "sidecar_bad_shape"
    return payload, ""


def load_labels(cycle: int) -> "dict | None":
    """读本轮侧车 `backtests/c<cycle>/regime_eval.json`，返回 labels 或 None。

    **None = 读不到**（缺失 / 损坏 / cycle 不符 / classifier 不符 / items 非 list）
    ⇒ 调用方必须 fail-open 走旧口径，**不得**当成"没有条件内标签所以不合格"。
    需要具体原因码时用 :func:`load_labels_detail`。

    返回的 dict 就是侧车顶层对象：`{"cycle": N, "classifier": ..., "items": [...]}`。
    """
    labels, _reason = load_labels_detail(cycle)
    return labels


def _item_for(labels, key):
    """按 base key 取侧车条目，返回 `(item|None, reason)`。

    匹配规则与终审门 `_regime_items_for_key` **逐字相同**：
    侧车 `key` = `<base>#<idx>`（idx 是候选在 writer 那批 results 里的下标），
    门禁侧拿不到 idx，故按 base 匹配；base 段本身
    （`{template}@{symbol}@{tf}:{params}`）与 `population.key_of` /
    `trials_ledger.key_of` **同一实现**（D-053），不是这里另拼的键。
    params 段理论上可能含 '#'，故只剥**最后一个** '#' 之后的片段。

    原因码：`label_missing`（无此候选）/ `label_ambiguous`（同 base 多条且被
    消费字段不一致）/ `status_missing` / `label_status=<s>` / `inner_n_too_small` /
    `field_missing`。
    """
    if not isinstance(labels, dict):
        return None, "sidecar_unavailable"
    items = labels.get("items")
    if not isinstance(items, list):
        return None, "sidecar_bad_shape"
    hit = []
    for it in items:
        if not isinstance(it, dict):
            continue
        ik = it.get("key")
        if not isinstance(ik, str):
            continue
        if ik == key or ik.rsplit("#", 1)[0] == key:
            hit.append(it)
    if not hit:
        return None, "label_missing"
    if len(hit) > 1:
        sigs = set((it.get("inner_E"), it.get("status")) for it in hit)
        if len(sigs) > 1:
            return None, "label_ambiguous"
    item = hit[0]
    status = item.get("status")
    # 条目 `status` 必须存在（缺省放行 = "最小格式吃下"，M4 已修的坑）
    if status is None:
        return None, "status_missing"
    if str(status) != "ok":
        return None, "label_status=%s" % status
    # `inner_n` 地板：低于**运行时生效地板** ⇒ 本候选不参与条件内判定（降级，不是判死）。
    # D-129：读 `effective_inner_n_floor()`（level 0 == `MIN_INNER_N`），不得再用常量。
    inner_n = _strict_number(item.get("inner_n"))
    if inner_n is None or inner_n < effective_inner_n_floor():
        return None, "inner_n_too_small"
    inner_e = _strict_number(item.get("inner_E"))
    if inner_e is None:
        return None, "field_missing"
    return item, ""


def inner_e_for(labels, key: str) -> "tuple[float | None, str]":
    """从侧车 labels 里取某候选的条件内 E，返回 `(inner_E|None, 原因)`。

    原因码（与终审门逐字同源，便于两侧日志对账）：
      "sidecar_unavailable"  labels 为空 / 结构不对
      "sidecar_bad_shape"    items 不是 list
      "label_missing"        侧车无该候选
      "label_ambiguous"      同 base key 多条且被消费字段不一致
      "status_missing"       条目缺 status 键
      "label_status=<s>"     条目 status 非 ok
      "inner_n_too_small"    `inner_n < 运行时生效地板`（DoD D10 §2 明列；level 0 == 30）
      "field_missing"        `inner_E` 不可用
    成功时原因 = "条件内E可用"。

    **地板语义**：`inner_n < 生效地板` ⇒ `(None, "inner_n_too_small")`，**不是** 0.0、
    **不是** 判死 —— 调用方必须 fail-open 走旧口径。
    """
    item, reason = _item_for(labels, key)
    if item is None:
        return None, reason
    return _strict_number(item.get("inner_E")), "条件内E可用"


def base_key(result):
    """侧车条目的 **base 段**（与 writer 的 `candidate_key` 同一实现路径）。

    `candidate_key` 返回 `<base>#<idx>`；这里剥掉 writer 自己加的 `#<idx>` 后缀
    （idx 为 None 时是 `"#-"`），得到 base。**不另拼键**——拼键即漂移。
    """
    k = candidate_key(result, None)
    if k.endswith("#-"):
        k = k[:-2]
    return k


def _state_gate_of(r):
    """候选的方向门（`params.state_gate`），仅供日志定位。"""
    try:
        return ((r or {}).get("params") or {}).get("state_gate")
    except Exception:  # noqa: BLE001
        return None


def _warn_once(cycle, node, reason, key, extra=""):
    """fail-open 告警去重：同一 cycle 同一 (node, reason) 只打一条（D-112：噪声比沉默更糟）。"""
    if _ENTRY_WARN["cycle"] != cycle:
        _ENTRY_WARN["cycle"] = cycle
        _ENTRY_WARN["done"] = set()
    ck = (node, reason)
    if ck in _ENTRY_WARN["done"]:
        return False
    _ENTRY_WARN["done"].add(ck)
    log.warning("[REGIME-GATE-ENTRY] fail-open reason=%s cycle=%s node=%s key=%s "
                "action=legacy_旧口径 %s", reason, cycle, node, key or "?", extra)
    return True


def entry_e_gate(r, cycle, legacy_e, node="entry"):
    """入口三重门禁的 **E 判据唯一实现**（`challenge.py` 与 `optimize.py` 共用）。

    返回 `(pass_e: bool, info: dict)`：
      pass_e —— E 这一项是否过线（**最终判据**，调用方据此放行 / 拒绝）
      info   —— 诊断字段（mode / verdict / inner_E / inner_n / reason / key / gate /
                 legacy_E / E_used）

    判据（**只有这一份实现**，两个节点都调它；DoD §3A「不得各写一份」）：
      1. 有可用条件内标签且 `inner_n >= 运行时生效地板`（`effective_inner_n_floor()`）
         ⇒ 用 `inner_E` 与 `E` 门比；
      2. 否则（无侧车 / 损坏 / cycle 不符 / classifier 不符 / 无标签 / status 非 ok /
         `inner_n` 不足）⇒ **fail-open**：改用调用方传入的**旧口径 E 值** `legacy_e`
         与 `E` 门比（`challenge` 传 `_expected_payoff(r)`，`optimize` 传
         `_net_expected_payoff(r)`——这两个旧实现本就各自独立且**不许改**）；
      3. 任何情况下都**不改 TPY / Payoff 判据**，也**不引入任何新阈值**。

    ⚠️ **D-129**：两处阈值都读**运行时生效值**，不读常量 ——
    `E` 门 = :func:`effective_min_expectancy_r`（真源 `relax_ladder.effective("min_expectancy_r")`，
    level 0 == `config.VALIDATE_RULE["min_expectancy_r"]`）；
    样本地板 = :func:`effective_inner_n_floor`（level 0 == `MIN_INNER_N`）。
    改前两处分别是 `VALIDATE_RULE` 直读与硬编码 `MIN_INNER_N`：放宽阶梯推进后
    上游仍按 level 0 判 ⇒ `0.15<=E<0.20` / `20<=inner_n<30` 的候选死在半路
    （HANDOFF_20261103 §10 P0-2 Level 2/4）。

    `cycle is None` ⇒ **完全不碰侧车、不打任何日志**，行为与改前**逐项相同**
    （单测/离线调用走这条路）。

    为什么不 fail-closed：侧车是**旁路产物**（writer 侧任何异常只 warning、不阻断
    主链路），其缺失只说明"没有条件内证据"，不说明"条件内不合格"。fail-closed 会让
    一次侧车写失败把**全部**候选拒掉 ⇒ 研究吞吐归零。方向：显式化，而非收紧。
    """
    e_gate = effective_min_expectancy_r()

    key = base_key(r)
    info = {"cycle": cycle, "node": node, "key": key, "gate": _state_gate_of(r),
            "mode": "legacy", "verdict": "LEGACY", "inner_E": None, "inner_n": None,
            "reason": "", "legacy_E": legacy_e, "E_used": legacy_e,
            "e_gate": e_gate,
            "inner_n_floor": effective_inner_n_floor(),
            "pass_e": bool(legacy_e >= e_gate)}

    if cycle is None:
        info["reason"] = "no_cycle"
        return info["pass_e"], info

    labels, reason = load_labels_detail(cycle)
    if labels is None:
        info["reason"] = reason
        _warn_once(cycle, node, reason, key)
        return info["pass_e"], info

    inner_e, why = inner_e_for(labels, key)
    if inner_e is None:
        info["reason"] = why
        _warn_once(cycle, node, why, key)
        return info["pass_e"], info

    item, _r = _item_for(labels, key)
    info["mode"] = "regime"
    info["inner_E"] = inner_e
    info["inner_n"] = (item or {}).get("inner_n")
    info["E_used"] = inner_e
    info["pass_e"] = bool(inner_e >= e_gate)
    info["verdict"] = "PASS" if info["pass_e"] else "FAIL"
    info["reason"] = ("条件内E过线" if info["pass_e"]
                      else "inner_E=%.3f<%.2f" % (inner_e, e_gate))
    return info["pass_e"], info


def format_entry_line(info, gate_pass=None):
    """统一格式的 `[REGIME-GATE-ENTRY]` 判定行（两个节点共用同一格式，杜绝漂移）。

    字段：`cycle`（DoD §3C 要求带轮次）/ `key` / `inner_n` / `inner_E` /
    `判定`（PASS / FAIL / LEGACY——legacy 显式写 LEGACY，**不写 PASS**）/
    `原因` / `门禁`（整体入口三重门禁 TPY∧E∧Payoff 的结果）/ `E_used`
    （实际参与判定的 E 值：regime 模式 = `inner_E`，legacy 模式 = 旧口径 E）/
    `E门`（**实际生效的 E 阈值**，D-129：由 `effective_min_expectancy_r()` 提供，
    level 0 == 0.20，放宽阶梯推进后随生效值变——文案与判据同源，不得写死字面量）。
    """
    inner_n = info.get("inner_n")
    line = ("[REGIME-GATE-ENTRY] cycle=%s key=%s inner_n=%s inner_E=%s 判定=%s 原因=%s"
            % (info.get("cycle"), info.get("key") or "?",
               "-" if inner_n is None else inner_n,
               _fmt_number(info.get("inner_E")),
               info.get("verdict"), info.get("reason") or "-"))
    if gate_pass is not None:
        line += " 门禁=%s" % ("PASS" if gate_pass else "FAIL")
    line += " E_used=%s" % _fmt_number(info.get("E_used"))
    e_gate = info.get("e_gate")
    if e_gate is not None:
        line += " E门=%s" % _fmt_number(e_gate)
    return line


def log_entry(info, gate_pass=None, logger=None):
    """打印 `[REGIME-GATE-ENTRY]` 判定行。FAIL 用 warning，其余用 info。"""
    lg = logger if logger is not None else log
    line = format_entry_line(info, gate_pass=gate_pass)
    if info.get("verdict") == "FAIL":
        lg.warning(line)
    else:
        lg.info(line)
    return line
