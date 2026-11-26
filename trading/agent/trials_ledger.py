"""试验台账 (Trials Ledger)：让 DSR 门禁的 N 与 var_trials 由**测量**得出，而非硬编码。

为什么必须存在
--------------
Bailey & Lopez de Prado (2014) 的 Deflated Sharpe Ratio 定义

    SR0 = E[max SR] = sqrt(V[{SR_n}]) * [ (1-g)*Phi^-1(1-1/N) + g*Phi^-1(1-1/(N e)) ]

论文原文对两个输入的界定（Appendix A.1 / Eq.2 正文）：

  * ``V[{SR_n}]`` —— "the variance **across the trials' estimated SR**"，
    即"被比较过的那些试验的 SR 估计"的方差；Model 里 {SR_n} ~ Normal(E[{SR_n}], V[{SR_n}])，
    全试验共用一个 V。它不是一个可以拍脑袋给的常数。
  * ``N`` —— "the number of **independent** trials"。Bailey/Borwein/LdP/Zhu (2016)
    PBO 论文 §5.2 明确指出隐藏试验会触发 "file drawer problem"，
    **系统性低估过拟合**（每个 logit 都落在被污染的相对秩上）。
    因此漏记被丢弃的候选不是"中性的信息缺口"，而是已知的乐观偏差。

本模块把每一次"已算出绩效指标、因而参与过横截面比较"的候选回测落盘，并从中测量 N 与 V。

聚合与裁剪（不丢聚合量）
------------------------
* 台账 ``evolution/trials_ledger.jsonl``：追加写 JSONL，每行一次试验观测。
* ``N`` / ``mean`` / ``M2`` 由 **Welford 在线算法**维护，落盘
  ``evolution/trials_ledger_stats.json``。因此台账本体可以按"最旧先出"裁剪，
  **N 与原始方差 V 永不丢失**（这正是 Welford 的意义：只留三个标量）。
* winsorize(p1, p99) 需要分位数，只能由"保留样本"估计，保留样本上界 RETAIN_RECORDS。
  裁剪会把丢弃行数记入 ``n_pruned``，聚合结果里显式回报 ``n_retained``，
  避免把"保留样本估计"误当成"全历史精确值"。
* 丢弃原因单独落 ``evolution/trials_discards.jsonl``，**不改写**已落盘的试验记录
  （试验观测不可变；标注只追加）。

与 DSR 的单位一致性（已核对 backtest_lib.py deflated_sharpe_ratio:699-711）
------------------------------------------------------
``sharpe`` 由**日收益** d_rets 年化：``mu/(sd+1e-12)*sqrt(ann_days)``，crypto ann_days=365.25。
``deflated_sharpe_ratio`` 内部以 ``sr_period = observed_sharpe/sqrt(ann_factor)`` 反年化，
``t_samples`` 传入的是**天数**（evolve 用 years*365.25），skew/kurt 同源于该日收益序列。
=> 三个量同频，且 ``var_trials`` 必须是**年化夏普的方差**。本模块据此口径测量。

D-006：纯标准库（json / math / os / logging / pathlib）。无第三方依赖。
"""
import json
import logging
import math
import os
from pathlib import Path

log = logging.getLogger("trials_ledger")

LEDGER_FILENAME = "trials_ledger.jsonl"
STATS_FILENAME = "trials_ledger_stats.json"
DISCARDS_FILENAME = "trials_discards.jsonl"

# 默认口径；可被 config 模块中的 DSR_* 常量覆盖（见 _cfg）。
_DEF_N_FLOOR = 2500
_DEF_VAR_FLOOR = 0.5
_DEF_VAR_FALLBACK = 1.0
_DEF_MIN_SAMPLE = 200
_DEF_MAX_RECORDS = 60000
_DEF_RETAIN_RECORDS = 20000
# 下方两常量是**经济可实现性护栏**（对抗审查 2026-09-12 补）。
# 背景：var_trials 的横截面定义是对的，但非同质样本（1m 与 1h 并存）可把
# 估计量放大两个数量级，使 E[maxSR] 变成 42.7 这类"数学上成立、经济上荒谬"
# 的值 —— 门禁会从 fail-open 翻转为 fail-closed 空操作（永不可能通过）。
# 故设上限：超过即 fail-loud 炸掉，绝不静默让门禁失去意义。
_DEF_VAR_CEIL = 25.0      # var_trials 上限（E[maxSR] 随 sqrt 增长）
_DEF_SR0_CEIL = 12.0      # E[maxSR] 上限（年化夏普；12 已是极激进）

EULER_GAMMA = 0.5772156649015329


# --------------------------------------------------------------- 配置与路径
def _cfg(name, default):
    """读取 config 覆盖项；config 不可用时静默退回模块默认（保持可独立测试）。"""
    try:
        import config
        return getattr(config, name, default)
    except Exception:  # noqa: BLE001  config 只提供覆盖值，缺失不是错误
        return default


def ledger_dir():
    """台账目录。测试可用环境变量 DSR_LEDGER_DIR 重定向到临时目录。"""
    env = os.environ.get("DSR_LEDGER_DIR")
    if env:
        return Path(env)
    try:
        import config
        return Path(config.D_EVOLUTION)
    except Exception:  # noqa: BLE001
        return Path(__file__).resolve().parent.parent / "evolution"


def ledger_path():
    return ledger_dir() / LEDGER_FILENAME


def stats_path():
    return ledger_dir() / STATS_FILENAME


def discards_path():
    return ledger_dir() / DISCARDS_FILENAME


# --------------------------------------------------------------- Welford
def _welford(state, x):
    """Welford 在线均值/二阶矩：n, mean, m2。数值稳定，且裁剪台账时不丢聚合量。"""
    n = int(state.get("n", 0) or 0) + 1
    mean = float(state.get("mean", 0.0) or 0.0)
    m2 = float(state.get("m2", 0.0) or 0.0)
    delta = x - mean
    mean += delta / n
    m2 += delta * (x - mean)
    state["n"] = n
    state["mean"] = mean
    state["m2"] = m2
    lo, hi = state.get("min"), state.get("max")
    state["min"] = x if lo is None else (x if x < lo else lo)
    state["max"] = x if hi is None else (x if x > hi else hi)
    return state


def _load_stats():
    p = stats_path()
    st = None
    try:
        with open(p, encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = None
    if not isinstance(st, dict):
        st = {}
    st.setdefault("version", 1)
    st.setdefault("n", 0)
    st.setdefault("mean", 0.0)
    st.setdefault("m2", 0.0)
    st.setdefault("min", None)
    st.setdefault("max", None)
    st.setdefault("n_pruned", 0)
    st.setdefault("duplicate_count", 0)
    if not isinstance(st.get("sample"), list):
        st["sample"] = []
    return st


def _save_stats(st):
    d = ledger_dir()
    d.mkdir(parents=True, exist_ok=True)
    tmp = stats_path().with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, stats_path())


# --------------------------------------------------------------- 记录
def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v) if math.isfinite(float(v)) else None


def is_trial(r):
    """该结果是否是"绩效指标已被算出"的一次有效试验观测。

    失败条目（携带 error）没有产出任何可比较的 SR，**不**计入 N——它们从未进入
    E[max] 的候选集。凡携带有限 sharpe 的一律计入（含后续被 pre-gate 丢弃者）。
    """
    if not isinstance(r, dict):
        return False
    if r.get("error"):
        return False
    s = r.get("sharpe")
    if isinstance(s, bool) or not isinstance(s, (int, float)):
        return False
    try:
        return math.isfinite(float(s))
    except (TypeError, ValueError):
        return False


def key_of(r):
    """与 population.key_of 同口径的可读试验键（仅作审计标识，不参与统计）。

    2026-09-21 口径修复（D-053 附属）：population.key_of =
    ``{template}@{symbol}@{tf}:{params}``（population.py:452），本函数此前漏掉
    ``:{params}`` 段，docstring 声称"同口径"为假。后果：(cycle, key, stage, source)
    幂等去重会把**同模板同标的同周期、但参数完全不同**的试验误判为重复登记丢弃
    （sma_cross 参数扫描场景下整批只剩 1 条），台账 N 与 var_trials 样本多样性被
    低估，DSR 门禁输入失真。补回 params 段后，参数不同的试验不再互相遮蔽；
    params 缺失时以 "?" 占位（与 tf 缺失的处理一致，保证键稳定可比）。
    """
    if not isinstance(r, dict):
        return None
    tpl = r.get("template")
    sym = r.get("symbol")
    tf = r.get("tf")
    if tpl is None or sym is None:
        return None
    pms = r.get("params")
    return "%s@%s@%s:%s" % (tpl, sym, tf if tf is not None else "?",
                            pms if pms is not None else "?")


def _cost_fields(trades, years):
    """D-097：换手率与年化成本拖累（**纯派生，不产生新指标、不改任何判据**）。

    年成本占比 = 往返次数/年 × 单边费率 × 2。

    为什么必须把它记下来
    ------------------
    D-097 对生产台账 49,886 条试验的全量普查证明：**候选池的 Sharpe 分布
    本质上是一条交易成本曲线，不是一条技能分布。** 实测：

        5m  2,458 次往返/年 × 3.2bps = **78.65%/年**的资金成本
        15m 1,553 次/年             = 49.68%/年
        1h  455 次/年               = 14.56%/年
        4h  326 次/年               = 10.43%/年

    且 Sharpe 与成交笔数**强负相关**（**按绝对笔数分箱**）：<300 笔 均值 +0.22；
    800–2,000 笔 −1.25；2,000–6,000 笔 −3.73；>6,000 笔 −17.81
    （该桶**最大值也是负的**）。成本归零上界把 5m 的均值从 −2.96 抬到 **+0.96**。

    ⚠️ **口径更正（勿再把它当"单调"引用）**：以上是**笔数**轴。**成本 ∝ 换手
    （笔数/年），不是 ∝ 笔数**——`years` 逐条不同（中位数 1.62）。按换手轴
    复现时（`stats.cost_curve_digest` 在生产台账尾部 2 万行上的出厂读数），
    十分位里有**一次相邻反转**（第 6→7 档）。正确表述是**强负相关 + 高换手端
    全部为负**，不是单调。

    在此之前，**系统里没有任何一个字段能让人看出这件事**——台账只记 post-cost 的 Sharpe，于是"搜索引擎在赚钱"和"搜索引擎在按 78%/年的速度烧钱"在报表上长得一模一样。
    ⚠️ **口径更正（2026-09-30 追补；本 docstring 原末句写反了，故留原句备查）**：铁律 10 指定的**单一真源是 `agent/stats.py` 的 `cost_curve_digest()`（`stats.py:560`）**，它 `stats.py:608-615` **由 trades/years 重算**换手、**从不读本模块写的 `turnover_yr`/`cost_drag` 两列** ⇒ **本模块不是真源**，只是**尽力而为的派生列写入端**。
    那两列实测覆盖率仅 **0.42%（213/50,765 行）⇒ 近死**，**不得用于任何分析**（照用会得到 n=213 而非 19,639 的错误结论，代价是整条成本曲线被砍掉 99.6%）。换手分析的活口径只有 `trades/years`。
    """
    t, y = _num(trades), _num(years)
    if not t or not y or y <= 0:
        return None, None
    turnover = t / y
    try:
        fee = float(_cfg("FEE_BPS", 0.0) or 0.0)
    except (TypeError, ValueError):
        fee = 0.0
    return round(turnover, 3), round(turnover * fee * 2.0 / 1e4, 6)


def record_results(results, cycle=None, stage="backtest", source="", universe_symbols=None):
    """把一批回测结果中**所有已算出绩效指标**的候选追加进台账。

    这是"文件抽屉问题"的机械修补：被 pre-gate 丢弃的候选同样在此落盘，
    因为它们确实被观测并参与了横截面比较。

    返回摘要 dict；绝不抛异常打断调用方主链路（调用方仍应自行兜底）。
    """
    rows = []
    for r in results or []:
        if not is_trial(r):
            continue
        turnover_yr, cost_drag = _cost_fields(r.get("trades"), r.get("years"))
        rows.append({
            "cycle": int(cycle) if isinstance(cycle, (int, float)) else None,
            "stage": stage,
            "key": key_of(r),
            "template": r.get("template"),
            "symbol": r.get("symbol"),
            "tf": r.get("tf"),
            "sharpe": float(r.get("sharpe")), "excess_sharpe": _num(r.get("excess_sharpe")), "bh_sharpe": _num(r.get("bh_sharpe")),  # 2026-09-30 补记：同窗口(full)买入持有对照。与已存的 sharpe 同窗口可配对；此前 backtest_lib:2088-2090 每条都算却整列丢弃，导致「跑赢拿住不动」只能靠一次性手算探针回答。与 sharpe 同行是**为守恒行数**（下游 4 条锚点按行位定位），非排版偏好
            "trades": _num(r.get("trades")),
            "years": _num(r.get("years")),
            "ppy": _num(r.get("ppy")),
            "turnover_yr": turnover_yr, "payoff_realized": _num(r.get("payoff_ratio")), "hold_days": (_num(r.get("avg_hold_days")) if _num(r.get("avg_hold_days")) is not None else (round(365.25 * float(r["years"]) / float(r["trades"]), 1) if _num(r.get("years")) and _num(r.get("trades")) and float(r["trades"]) > 0 else None)),
            "cost_drag": cost_drag,
            "discarded": None,
            "discard_reason": None,
            "source": source or None, "universe_symbols": (None if universe_symbols is None else sorted(str(s) for s in universe_symbols)), "hyp_id": (str(r.get("hyp_id") or "").strip() or next((m.group(1) for m in (__import__("re").search(r"\[HYP-DIRECTED\]\s*(hyp_[0-9A-Za-z]+)", str(t or "")) for t in (r.get("rationale"), (r.get("spec") or {}).get("rationale") if isinstance(r.get("spec"), dict) else None, r.get("lineage"))) if m), None)), "rationale": (str(r.get("rationale") or ((r.get("spec") or {}).get("rationale") if isinstance(r.get("spec"), dict) else "") or "")[:200] or None),  # D-154：定向假设追溯（同行守恒行数）
        })

    d = ledger_dir()
    d.mkdir(parents=True, exist_ok=True)

    # 2026-09-13 审计 P2 修复（R1 记账时序）：backtest 节点断点续跑/重试会对
    # 同一批 done.json 重复登记，N 虚增且 Welford 统计被拉偏。按
    # (cycle, key, stage, source) 幂等去重——已入账的试验不再重复记账。
    if rows:
        _seen = set()
        try:
            with open(ledger_path(), encoding="utf-8") as _f:
                for _ln in _f:
                    try:
                        _r = json.loads(_ln)
                        _seen.add((_r.get("cycle"), _r.get("key"),
                                   _r.get("stage"), _r.get("source")))
                    except Exception:  # noqa: BLE001
                        continue
        except OSError:
            pass
        _n_before = len(rows)
        _uniq = []
        for _r in rows:
            _k = (_r["cycle"], _r["key"], _r["stage"], _r["source"])
            if _k in _seen:
                continue
            _seen.add(_k)
            _uniq.append(_r)
        rows = _uniq
        n_dup = _n_before - len(rows)
    else:
        n_dup = 0

    if rows:
        with open(ledger_path(), "a", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(_stamp_ts(row, _now()), ensure_ascii=False) + "\n")

        st = _load_stats(); _rollup_update_safe(rows)  # D-124: 永续日聚合（旁路，失败不阻断主链路）
        for row in rows:
            _welford(st, row["sharpe"])
            st["sample"].append(row["sharpe"])
        retain = int(_cfg("DSR_LEDGER_RETAIN_RECORDS", _DEF_RETAIN_RECORDS))
        if len(st["sample"]) > retain:
            st["sample"] = st["sample"][-retain:]
        dropped = _prune(st)
        if n_dup:
            st["duplicate_count"] = int(st.get("duplicate_count", 0) or 0) + n_dup
        st["updated_at"] = _now()
        _save_stats(st); import dsr_effective; dsr_effective.clusters_update_safe(rows)  # D-147：持久化唯一结构簇（有效 N）
    else:
        dropped = 0
        if n_dup:
            st = _load_stats()
            st["duplicate_count"] = int(st.get("duplicate_count", 0) or 0) + n_dup
            st["updated_at"] = _now()
            _save_stats(st)

    agg = aggregate()
    return {"recorded": len(rows), "n_total": agg["n"], "pruned": dropped,
            "sample": agg["n_retained"]}


def record_discard(cycle, key, reason, stage="final_gate"):
    """追加一条丢弃标注（**不改写**既有试验记录）。best-effort，绝不抛异常。"""
    try:
        d = ledger_dir()
        d.mkdir(parents=True, exist_ok=True)
        with open(discards_path(), "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "cycle": int(cycle) if isinstance(cycle, (int, float)) else None,
                "key": key, "stage": stage, "reason": str(reason)[:500], "ts": _now(),
            }, ensure_ascii=False) + "\n")
        return True
    except Exception as e:  # noqa: BLE001  标注失败不得影响门禁判定
        log.warning("trials_ledger.record_discard 失败(已忽略): %s: %s",
                    type(e).__name__, e)
        return False


def _now():
    import datetime
    return datetime.datetime.now().isoformat(timespec="seconds")


def _prune(st):
    """台账超过 MAX_RECORDS 行时按最旧先出裁剪；聚合量 (n, mean, m2) 保持不动。"""
    p = ledger_path()
    maxr = int(_cfg("DSR_LEDGER_MAX_RECORDS", _DEF_MAX_RECORDS))
    retain = int(_cfg("DSR_LEDGER_RETAIN_RECORDS", _DEF_RETAIN_RECORDS))
    try:
        with open(p, encoding="utf-8") as f:
            lines = f.readlines()
    except OSError:
        return 0
    if len(lines) <= maxr:
        return 0
    keep = lines[-retain:]
    tmp = p.with_suffix(".jsonl.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.writelines(keep)
    os.replace(tmp, p)
    dropped = len(lines) - len(keep)
    st["n_pruned"] = int(st.get("n_pruned", 0) or 0) + dropped
    if len(st["sample"]) > retain:
        st["sample"] = st["sample"][-retain:]
    log.warning("[DSR] 试验台账裁剪：丢弃最旧 %d 行（N/mean/M2 已由 Welford 保全，"
                "winsor 分位改由最近 %d 条保留样本估计）", dropped, retain)
    return dropped


# --------------------------------------------------------------- 聚合
def _quantile(sorted_xs, q):
    """线性插值分位数（sorted_xs 已升序）。"""
    n = len(sorted_xs)
    if n == 0:
        return None
    if n == 1:
        return sorted_xs[0]
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = min(n - 1, lo + 1)
    frac = pos - lo
    return sorted_xs[lo] * (1.0 - frac) + sorted_xs[hi] * frac


def aggregate():
    """返回台账聚合量。

    ``n`` / ``mean`` / ``var_raw`` 为**全历史精确值**（Welford，不受裁剪影响）；
    ``var_winsor`` 为**保留样本**上的 winsor(1,99) 方差（n_retained 一并回报）。
    """
    st = _load_stats()
    n = int(st.get("n", 0) or 0)
    mean = float(st.get("mean", 0.0) or 0.0)
    m2 = float(st.get("m2", 0.0) or 0.0)
    var_raw = (m2 / (n - 1)) if n > 1 else 0.0

    sample = []
    for x in (st.get("sample") or []):
        v = _num(x)
        if v is not None:
            sample.append(v)

    out = {
        "n": n,
        "mean": mean,
        "var_raw": var_raw,
        "sd_raw": math.sqrt(var_raw) if var_raw > 0 else 0.0,
        "n_retained": len(sample),
        "n_pruned": int(st.get("n_pruned", 0) or 0),
        "duplicate_count": int(st.get("duplicate_count", 0) or 0),
        "min": st.get("min"),
        "max": st.get("max"),
        "winsor_lo": None,
        "winsor_hi": None,
        "var_winsor": None,
        "sd_winsor": None,
    }
    if len(sample) >= 2:
        s = sorted(sample)
        lo = _quantile(s, 0.01)
        hi = _quantile(s, 0.99)
        w = [min(max(x, lo), hi) for x in sample]
        wm = sum(w) / len(w)
        vw = sum((x - wm) ** 2 for x in w) / (len(w) - 1)
        out["winsor_lo"] = lo
        out["winsor_hi"] = hi
        out["var_winsor"] = vw
        out["sd_winsor"] = math.sqrt(vw) if vw > 0 else 0.0

    # ---- 稳健估计（对抗审查 2026-09-12）：主路径用这个，winsor 降为诊断 ----
    # 必须用**非退化**观测（trades>0）估计离散度：
    #   trades==0 ⇒ sharpe=0.0 是"未成交"的结构性零，不是一次噪声抽样，
    #   计入会向均值收缩、扭曲离散度。
    nz = [v for v in sample if v != 0.0]
    out["n_nonzero"] = len(nz)
    out["var_robust"] = None
    out["sd_robust"] = None
    out["robust_method"] = None
    if len(nz) >= 2:
        med = _quantile(sorted(nz), 0.5)
        mad = _quantile(sorted(abs(x - med) for x in nz), 0.5)
        if mad > 0:
            sd_r = 1.4826 * mad          # 正态一致性因子
            out["robust_method"] = "mad*1.4826"
        else:
            m = sum(nz) / len(nz)
            sd_r = math.sqrt(sum((x - m) ** 2 for x in nz) / (len(nz) - 1))
            out["robust_method"] = "sample_var(mad_degenerate)"
        out["var_robust"] = sd_r * sd_r
        out["sd_robust"] = sd_r
    return out


# --------------------------------------------------------------- DSR 输入推导
def expected_max_sr(n_trials, var_trials):
    """E[max SR] = sqrt(V) * [(1-g)Phi^-1(1-1/N) + g Phi^-1(1-1/(N e))]。仅用于审计日志。"""
    if n_trials <= 1 or var_trials <= 0:
        return 0.0
    from statistics import NormalDist
    nd = NormalDist()
    p1 = max(1e-12, min(1.0 - 1e-12, 1.0 - 1.0 / n_trials))
    p2 = max(1e-12, min(1.0 - 1e-12, 1.0 - 1.0 / (n_trials * math.e)))
    return math.sqrt(var_trials) * ((1.0 - EULER_GAMMA) * nd.inv_cdf(p1)
                                    + EULER_GAMMA * nd.inv_cdf(p2))


def derive_dsr_inputs(state=None):
    """推导 DSR 的 (n_trials, var_trials)，并返回完整审计诊断。

    [旧口径，D-147 后仅作 *_legacy 对照] n_trials = max(台账累计 N, tested_count, DSR_N_FLOOR)；
    [D-147 现行] n_trials = max(唯一结构簇数, DSR_N_FLOOR)，var_trials = 分层去均值 MAD（见文件末 D-147 节）；
                   DSR_N_FLOOR 是**机械下限**，专门根治"state.json 丢失 → N=1 → 门禁
                   静默变成空操作"这一 fail-open（代码注释早已承诺 N>=2500，此前未执法）。
    var_trials = max(台账**保留窗口非退化样本的 MAD 稳健方差**（mad*1.4826）, DSR_VAR_TRIALS_FLOOR)
                —— 测量为主路径；样本不足才回退到文档化的保守默认，并**大声告警**。
                   下限 = 修复前的硬编码 0.5，保证本次修复**严格不弱于**修复前
                   （绝不因数据贫乏而把门禁放松）。
    """
    agg = aggregate()
    n_ledger = int(agg["n"])
    n_tested = 0
    if isinstance(state, dict):
        try:
            n_tested = int(state.get("tested_count", 0) or 0)
        except (TypeError, ValueError):
            n_tested = 0

    n_floor = int(_cfg("DSR_N_FLOOR", _DEF_N_FLOOR))
    var_floor = float(_cfg("DSR_VAR_TRIALS_FLOOR", _DEF_VAR_FLOOR))
    var_fallback = float(_cfg("DSR_VAR_TRIALS_FALLBACK", _DEF_VAR_FALLBACK))
    min_sample = int(_cfg("DSR_LEDGER_MIN_SAMPLE", _DEF_MIN_SAMPLE))

    n_trials = max(n_ledger, n_tested, n_floor)

    # 主路径：稳健估计（剔退化 + MAD）。winsor 仅作**诊断量**不再驱动门禁 —
    # 理由见模块 docstring「为什么必须存在」：定义是横截面方差，但估计量必须抗单点病态。
    n_nonzero = int(agg.get("n_nonzero", 0) or 0)
    vr = agg.get("var_robust")
    if n_nonzero >= min_sample and vr is not None and math.isfinite(vr) and vr > 0:
        var_measured = float(vr)
        var_source = "ledger_robust_mad"
    else:
        var_measured = var_fallback
        var_source = "fallback_insufficient_sample"
        if n_nonzero < min_sample:
            _why = ("非退化样本不足 n_nonzero=%d < min_sample=%d"
                    "（台账总样本 %d，退化 %d 条已剔除）"
                    % (n_nonzero, min_sample, agg["n_retained"],
                       agg["n_retained"] - n_nonzero))
        else:
            _why = ("稳健方差退化 var_robust=%r ≤ 0（样本近乎常数，"
                    "采用 0 会让 E[maxSR]=0 使门禁形同虚设）" % (vr,))
        log.warning(
            "[DSR] ⚠ 无法测量 var_trials（%s；台账累计N=%d）。"
            "回退到文档化保守默认 var_trials=%.4f（= backtest_lib 自身默认 sd=1.0，"
            "比已退役的硬编码 0.5 更保守）。这是**降级路径**，请检查 %s 是否缺失/被裁剪/损坏。",
            _why, n_ledger, var_fallback, ledger_path())

    var_trials = max(var_measured, var_floor)
    var_floored = var_trials > var_measured

    diag = {
        "n_trials": n_trials,
        "n_from_ledger": n_ledger,
        "n_from_tested_count": n_tested,
        "n_floor": n_floor,
        "var_trials": var_trials,
        "var_measured": var_measured,
        "var_source": var_source,
        "var_floor": var_floor,
        "var_floored_to_floor": bool(var_floored),
        "var_raw_full_history": agg["var_raw"],
        "sd_raw_full_history": agg["sd_raw"],
        "var_winsor_diag": agg.get("var_winsor"),
        "sd_winsor_diag": agg.get("sd_winsor"),
        "winsor_lo": agg["winsor_lo"],
        "winsor_hi": agg["winsor_hi"],
        "n_retained": agg["n_retained"],
        "n_nonzero": agg.get("n_nonzero"),
        "robust_method": agg.get("robust_method"),
        "n_pruned": agg["n_pruned"],
        "ledger_min": agg["min"],
        "ledger_max": agg["max"],
        "expected_max_sr": expected_max_sr(n_trials, var_trials),
        "var_iid_prior_1_over_years": None,
    }

    # ---- 硬护栏：任何"静默退化"都必须在这里炸掉，而不是把门禁变成空操作 ----
    import dsr_effective; n_trials, var_trials = dsr_effective.apply(diag, agg, n_tested); assert_dsr_inputs_ok(diag)  # D-147：有效 N + 分层 V（旧口径留 *_legacy）

    log.info(
        "[DSR] 输入审计 n_trials=%d (ledger=%d, tested_count=%d, floor=%d) | "
        "var_trials=%.4f (measured=%.6f src=%s, floor=%.4f, floored=%s) | "
        "var_raw_full=%.4f sd_raw=%.4f | winsor_lo=%.3f winsor_hi=%.3f "
        "| ledger_n=%d retained=%d pruned=%d range=[%.3f,%.3f] | E[maxSR]=%.4f",
        n_trials, n_ledger, n_tested, n_floor,
        var_trials, var_measured, var_source, var_floor, var_floored,
        agg["var_raw"], agg["sd_raw"],
        (agg["winsor_lo"] if agg["winsor_lo"] is not None else float("nan")),
        (agg["winsor_hi"] if agg["winsor_hi"] is not None else float("nan")),
        n_ledger, agg["n_retained"], agg["n_pruned"],
        (agg["min"] if agg["min"] is not None else float("nan")),
        (agg["max"] if agg["max"] is not None else float("nan")),
        diag["expected_max_sr"],
    )
    return n_trials, var_trials, diag


def assert_dsr_inputs_ok(diag):
    """断言式护栏：拒绝任何会让 DSR 门禁静默失效的输入。"""
    n = diag.get("n_trials")
    v = diag.get("var_trials")
    if not isinstance(n, int) or n < int(_cfg("DSR_N_FLOOR", _DEF_N_FLOOR)):
        raise AssertionError(
            "DSR 输入护栏失败：n_trials=%r 低于下限 %d —— 门禁会退化为空操作。"
            "试验台账与 state.tested_count 均不可用？" % (n, int(_cfg("DSR_N_FLOOR", _DEF_N_FLOOR)))
        )
    if v is None or not isinstance(v, float) and not isinstance(v, int):
        raise AssertionError("DSR 输入护栏失败：var_trials=%r 非数值" % (v,))
    if not math.isfinite(float(v)) or float(v) <= 0.0:
        raise AssertionError("DSR 输入护栏失败：var_trials=%r 非正有限值" % (v,))
    if float(v) < float(_cfg("DSR_VAR_TRIALS_FLOOR", _DEF_VAR_FLOOR)) - 1e-12:
        raise AssertionError(
            "DSR 输入护栏失败：var_trials=%.6f 低于下限 %.4f（禁止放松门禁）"
            % (float(v), float(_cfg("DSR_VAR_TRIALS_FLOOR", _DEF_VAR_FLOOR)))
        )
    # ---- 上限护栏（对抗审查 2026-09-12 补）----------------------------------
    # 为什么需要：横截面方差的**定义**是对的（见模块 docstring「为什么必须存在」），
    # 但当试验非同质（1m 与 1h 并存、样本跨度 0.11~3.25 年）时，估计量会被
    # 单点病态样本放大两个数量级，使 E[maxSR] 达到 42.7 这类"数学成立、
    # 经济荒谬"的值。此时门禁从"永不触发"翻转为"永不可能通过"——
    # 与本次修复要根治的 fail-open 是同一枚硬币的反面（fail-closed 空操作）。
    # 护栏语义：**宁可炸掉，也不让门禁静默失去意义**。
    var_ceil = float(_cfg("DSR_VAR_TRIALS_CEIL", _DEF_VAR_CEIL))
    if float(v) > var_ceil + 1e-12:
        raise AssertionError(
            "DSR 输入护栏失败：var_trials=%.6f 超过上限 %.4f —— 该量级会令 "
            "E[maxSR] 远超任何经济可实现的年化夏普，门禁将退化为'永不可能通过'。"
            "请检查台账是否混入了非同质/病态样本（退化记录、极端离群、"
            "样本跨度过短的周期），或显式调高 DSR_VAR_TRIALS_CEIL。"
            % (float(v), var_ceil)
        )
    sr0 = diag.get("expected_max_sr")
    sr0_ceil = float(_cfg("DSR_SR0_CEIL", _DEF_SR0_CEIL))
    if sr0 is not None and math.isfinite(float(sr0)) and float(sr0) > sr0_ceil + 1e-9:
        raise AssertionError(
            "DSR 输入护栏失败：E[maxSR]=%.4f 超过上限 %.4f（年化夏普）—— "
            "该基准不可实现，门禁无意义。n_trials=%r, var_trials=%.6f。"
            % (float(sr0), sr0_ceil, n, float(v))
        )
    return True


def reset():
    """清空台账（仅测试使用）。"""
    for p in (ledger_path(), stats_path(), discards_path(), rollup_path(), ledger_dir() / "trials_clusters.json",
              ledger_path().with_suffix(".jsonl.tmp"),
              stats_path().with_suffix(".json.tmp")):
        try:
            os.remove(p)
        except OSError:
            pass


# =============================================================================
# D-124（2026-10-17）：台账时间列 + **永续日聚合表**（`evolution/trials_daily.json`）
#
# 为什么必须存在 —— 用户 2026-10-17 问「近 30 天产出有没有正收益」，而这个问题
# 当时是**结构性不可答**，不是"没记"：
#   · 现查生产台账只剩 cycle 10768~12271 = **2.23 天 / 37,504 行**；
#   · `_prune()` 的口径 MAX_RECORDS=60000 / RETAIN=20000 ⇒ 上限 **1.2~3.6 天**
#     （实测 ~17k 行/天）；
#   · 台账**整张表没有时间列**（只有 cycle 与 source="c<cycle>"）⇒ 连"这行是哪天的"
#     都要靠 `funnel_ledger` 的 cycle→时间映射外推；
#   · 活下来的只有 Welford 的 n/mean/m2 —— **有矩，没有"哪一天"**。
# ⇒ 30 天窗口里 76% 的日子在台账里一行明细都没有。本节的日聚合在**行还活着的时候**
#   把 (日期 × template × tf) 的计数/极值/和累进一张**永续**表，因此它是
#   "近 N 天"唯一还能回答的来源（消费端：`stats.trials_daily_digest`）。
#
# ⚠️ **本节刻意全部写在文件末尾，而不是插进上面的正文里** —— 这是本仓的行位锚点
# 约束，不是排版偏好：`tests/test_passive_baseline_digest.py:117` 是守恒守卫，
# 而 `docs/claims_ledger.md` 有 20+ 条锚点按**行号**定位本文件
# （33/64/66/67/182/201/205/265/267/273/298/319/450/459/465/471/483/490/509/
#  515/548/561/620/621）。任何**在正文中间插入**一行都会让它们全部漂移
# ⇒ `scripts/check_claims.py` 当场报违规（D-119：漂移=证据失效）。
# ⇒ 本模块只允许两种改动：① 在**未被锚定的行**上做单行内容替换；
#   ② 在文件**末尾追加**。本节的三处接线就是这么做的（`:311` 落盘时盖 ts、
#   `:313` 旁路调用日聚合、`:632` 把聚合表纳入 `reset()`）。
# ⚠️ 同一约束下，**顶部的模块 docstring 无法更新**（它在锚点行之上，改它会漂移）
# ⇒ 本节自带完整说明；顶部长 docstring 未提 D-124 是**这个约束的产物，不是遗漏**。
# =============================================================================
DAILY_FILENAME = "trials_daily.json"
#: 日聚合保留天数：台账本体 1.2~3.6 天就被裁掉，聚合表刻意留更久
#: （每天一条，体积与台账无关）——否则"近 30 天"永远无解。
_DEF_ROLLUP_DAYS = 400
_BUCKET_FIELDS = ("n", "n_sharpe_pos", "sum_sharpe", "max_sharpe", "min_sharpe",
                  "n_with_baseline", "n_excess_pos", "sum_excess", "max_excess",
                  "n_trades_pos")


def rollup_path():
    """永续日聚合表路径（D-124）。**消费端只许读它，不许自己扫台账重算**（铁律 10）。"""
    return ledger_dir() / DAILY_FILENAME


def _stamp_ts(row, ts):
    """给行盖上本地 ISO 时间戳（原地改，返回同一对象）。

    为什么在**落盘那一刻**盖、而不是在构造 row 的字典字面量里加一行：
    构造处位于本文件中段，那里插一行会让 20+ 条行位锚点漂移（见本节头部说明）。
    """
    try:
        row["ts"] = ts
    except Exception:  # noqa: BLE001 —— 行若不是 dict，交回调用方由 json.dumps 报错
        pass
    return row


def _empty_bucket():
    b = {k: 0 for k in _BUCKET_FIELDS}
    b["sum_sharpe"] = 0.0
    b["sum_excess"] = 0.0
    b["max_sharpe"] = None
    b["min_sharpe"] = None
    b["max_excess"] = None
    return b


def _acc_bucket(b, row):
    """把一条试次累进一个桶。**只做加法/极值，不做任何判据**（判据归 `stats.py`）。"""
    s = _num(row.get("sharpe"))
    if s is None:
        return b
    b["n"] = int(b.get("n", 0) or 0) + 1
    if s > 0:
        b["n_sharpe_pos"] = int(b.get("n_sharpe_pos", 0) or 0) + 1
    b["sum_sharpe"] = float(b.get("sum_sharpe", 0.0) or 0.0) + s
    hi = b.get("max_sharpe")
    b["max_sharpe"] = s if hi is None else max(float(hi), s)
    lo = b.get("min_sharpe")
    b["min_sharpe"] = s if lo is None else min(float(lo), s)
    t = _num(row.get("trades"))
    if t is not None and t > 0:
        b["n_trades_pos"] = int(b.get("n_trades_pos", 0) or 0) + 1
    ex = _num(row.get("excess_sharpe"))
    if ex is not None:
        b["n_with_baseline"] = int(b.get("n_with_baseline", 0) or 0) + 1
        if ex > 0:
            b["n_excess_pos"] = int(b.get("n_excess_pos", 0) or 0) + 1
        b["sum_excess"] = float(b.get("sum_excess", 0.0) or 0.0) + ex
        he = b.get("max_excess")
        b["max_excess"] = ex if he is None else max(float(he), ex)
    return b


def _rollup_bucket_key(row):
    return "%s|%s" % (row.get("template") or "?", row.get("tf") or "?")


def _load_rollup():
    """读聚合表。**三态**：不存在（常态）/ 损坏 / 读不到（权限、IO），由 `_load_error` 区分。

    为什么不能"一律当空"：D-117 的同一课——`[]`/`{}` 读不出成「没有」。
    """
    err = None
    st = None
    try:
        with open(rollup_path(), encoding="utf-8") as f:
            st = json.load(f)
    except FileNotFoundError:
        st, err = None, None          # 不存在 = 常态，不是错误
    except ValueError as e:
        st, err = None, "文件在但 **JSON 解析失败（已损坏）**: %s" % e
    except OSError as e:
        st, err = None, "文件存在但**读不到**（%s: %s）" % (type(e).__name__, e)
    if not isinstance(st, dict):
        st = {}
    st.setdefault("version", 1)
    if not isinstance(st.get("days"), dict):
        st["days"] = {}
    if err:
        st["_load_error"] = err
    return st


def _save_rollup(st):
    d = ledger_dir()
    d.mkdir(parents=True, exist_ok=True)
    tmp = rollup_path().with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, rollup_path())


def _round_sums(day):
    """落盘前收一下浮点累加量，避免 JSON 里出现 0.30000000000000004 这类尾巴。"""
    for b in [day] + list((day.get("by") or {}).values()):
        b["sum_sharpe"] = round(float(b.get("sum_sharpe", 0.0) or 0.0), 6)
        b["sum_excess"] = round(float(b.get("sum_excess", 0.0) or 0.0), 6)
    return day


def _update_rollup(rows):
    """把本批行累进永续日聚合表。返回 `(touched_days, dropped_days)`。

    ⚠️ 调用方必须兜异常（见 `_rollup_update_safe`）：聚合是**旁路**，写不动它
    不得阻断台账主链路；但也不许静默——静默失败会让「近 N 天」无声变空。
    """
    st = _load_rollup()
    _err = st.pop("_load_error", None)
    if _err:
        # 不静默：损坏会让"近 N 天"的历史**从此消失**（重建后只剩新写入的量）。
        log.warning("[DSR] 日聚合表读取异常，本次将重建该文件"
                    "（此前累积的日聚合已丢失）: %s", _err)
    days = st["days"]
    touched = set()
    for row in rows:
        ts = str(row.get("ts") or "")
        day = ts[:10]
        if len(day) != 10 or day[4] != "-" or day[7] != "-":
            continue          # ts 缺失/异形：跳过，绝不猜测日期（宁可少记，不可记错）
        touched.add(day)
        d = days.get(day)
        if not isinstance(d, dict):
            d = _empty_bucket()
            d["by"] = {}
            days[day] = d
        if not isinstance(d.get("by"), dict):
            d["by"] = {}
        _acc_bucket(d, row)
        _acc_bucket(d["by"].setdefault(_rollup_bucket_key(row), _empty_bucket()), row)

    dropped = 0
    keep = int(_cfg("DSR_LEDGER_ROLLUP_DAYS", _DEF_ROLLUP_DAYS))
    if keep > 0 and len(days) > keep:
        for k in sorted(days)[:-keep]:
            days.pop(k, None)
            dropped += 1
    for k in sorted(touched):
        if k in days:
            _round_sums(days[k])
    st["version"] = 1
    st["updated_at"] = _now()
    _save_rollup(st)
    return len(touched), dropped


def _rollup_update_safe(rows):
    """旁路封装：**绝不抛异常打断 `record_results`**，但失败必须**可见**。

    两个方向都要（D-113/D-116 的教训：方向逐条判读，不能照抄）：
      · 台账是 DSR 门禁的输入 ⇒ 旁路不得拖垮主链路；
      · 「近 N 天」是消费方会当事实用的输出 ⇒ 失败不得静默。
    """
    try:
        return _update_rollup(rows)
    except Exception as e:  # noqa: BLE001
        log.warning("[DSR] 日聚合(%s)写入失败（台账本身不受影响；影响面="
                    "「近 N 天」读数会缺本批 %d 条）: %s: %s",
                    DAILY_FILENAME, len(rows or []), type(e).__name__, e)
        return None


def rollup_snapshot(days=None):
    """只读快照：`{'available','days','updated_at','path','reason'}`。

    **消费端一律用它，不要自己 `open()`**：路径、以及"没有"与"读不到"的区分
    只能有一份实现（D-117 的同一课）。

    `available=False` 的三种含义由 `reason` 分开说：
      · 文件不存在（首次写入前 / 从未启用）—— **常态**，不是错误；
      · 文件在但无 `days` 桶（被清理）——异常；
      · 解析失败 / 读不到 —— 另一种异常（损坏与权限不可混为一谈）。
    """
    p = rollup_path()
    try:
        st = _load_rollup()
    except Exception as e:  # noqa: BLE001
        return {"available": False, "days": {}, "path": str(p),
                "reason": "读取抛异常：%s: %s" % (type(e).__name__, e)}
    if st.get("_load_error"):
        return {"available": False, "days": {}, "path": str(p),
                "reason": str(st["_load_error"])}
    if not st.get("days"):
        why = ("文件不存在（首次写入前属常态）" if not p.exists()
               else "文件在但 days 桶为空（被清理）")
        return {"available": False, "days": {}, "path": str(p), "reason": why}
    out = st["days"]
    if days:
        out = {k: out[k] for k in sorted(out)[-int(days):]}
    return {"available": True, "days": out, "path": str(p),
            "updated_at": st.get("updated_at")}
