"""D-149 簇级证据合并（pooled cluster evidence）。纯标准库。

问题：D-147 后 DSR 的 N 按结构簇计（下限 2500，SR0≈5.6）。同一 structure_key 在 ~20 个
标的上各自单独过终审 ⇒ 证据被拆散，单标的 3 年日频 SR<3 基本不可能过 DSR。

本模块提供**新增的、更严格前提下的**评估路径，不放宽任何阈值：
  1. 成员固定：成员集 = 该结构实际回测过的**全部**标的（由调用方从台账给出 tested_symbols），
     提交的成员集与之不等 ⇒ 拒绝（防事后挑表现好的标的 = 选择偏差）。
  2. 合并：各成员 OOS 日收益按时间戳取交集对齐后等权平均 ⇒ 簇级组合收益序列。
  3. DSR：对簇级序列算年化 Sharpe，调用 backtest_lib.deflated_sharpe_ratio，
     N / V 原样沿用 D-147 口径（N 仍按簇数），p 阈值不变。
  4. 置换：对**所有成员施加同一个**分块循环置换（只打乱收益的时间顺序、持仓/信号不动），
     再合并、算 Sharpe；同一置换保留标的间横截面相关（β），否则相关市场下 null 分布偏窄、假阳性膨胀。
  5. 晋升：簇级 DSR 与置换都过，**并且**每个成员的单标的底线逐一照常满足
     （OOS E、Payoff≥1.50、TPY≥52、持仓≤7d、9 bps 压力成本、锁定集隔离——由调用方给出逐成员布尔判定，
     本模块只做"全部为 True"的 AND，缺任何一项 ⇒ fail-closed 拒绝）。

本模块不读锁定集：成员收益必须是搜索段 OOS 收益（调用方标注 window="oos"），任何成员标注其他窗口即拒绝。
"""
import math
import random

MEMBER_FLOOR_KEYS = ("oos_expectancy", "payoff", "tpy", "hold_days", "stress_cost_9bps", "locked_isolation")
MIN_OVERLAP_FRAC = 0.80
MIN_MEMBERS = 2


def block_perm_indices(n, block, rnd):
    """与 backtest_lib._block_shuffle 同构：对下标序列做分块洗牌 + 循环偏移。"""
    idx = list(range(n))
    nb = max(1, n // block)
    blocks = [idx[i * block:(i + 1) * block] for i in range(nb)]
    if nb * block < n:  # 尾块并入，保证输出是 0..n-1 的完整置换
        blocks.append(idx[nb * block:])
    rnd.shuffle(blocks)
    flat = [v for b in blocks for v in b]
    off = rnd.randrange(max(1, len(flat)))
    return flat[off:] + flat[:off]


def sharpe(xs, ann=365.25):
    n = len(xs)
    if n < 3:
        return 0.0
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    if v <= 0:
        return 0.0
    return m / math.sqrt(v) * math.sqrt(ann)


def align(members):
    """members: {sym: {"ts": [...], "pos": [...], "ret": [...]}}，pos[t] 为 t 期持仓（已滞后），
    ret[t] 为 t 期标的收益（成本已在 cost[t] 中，可缺省）。返回交集时间戳上的对齐矩阵。"""
    common = None
    for m in members.values():
        s = set(m["ts"])
        common = s if common is None else (common & s)
    ts = sorted(common or ())
    out = {}
    for sym, m in members.items():
        pos_of = dict(zip(m["ts"], m["pos"]))
        ret_of = dict(zip(m["ts"], m["ret"]))
        cost_of = dict(zip(m["ts"], m.get("cost") or [0.0] * len(m["ts"])))
        out[sym] = ([pos_of[t] for t in ts], [ret_of[t] for t in ts], [cost_of[t] for t in ts])
    return ts, out


def pooled_series(aligned, order=None):
    syms = sorted(aligned)
    n = len(next(iter(aligned.values()))[0]) if aligned else 0
    k = len(syms)
    out = [0.0] * n
    for s in syms:
        p, r, c = aligned[s]
        for t in range(n):
            j = t if order is None else order[t]
            out[t] += p[t] * r[j] - c[t]
    return [x / k for x in out]


def to_daily(xs, bars_per_day=1):
    """bar 级净收益按固定步长求和成日收益（与 backtest_lib._win_metrics 的日频年化口径一致）。"""
    b = max(1, int(bars_per_day))
    if b == 1:
        return list(xs)
    return [sum(xs[i:i + b]) for i in range(0, len(xs) - b + 1, b)]


def pooled_permutation_pvalue(aligned, observed, k=200, block=20, seed=7, bars_per_day=1):
    """同一置换作用于全部成员的收益序列（持仓/信号原位不动），p = P(Sharpe_perm >= 观测)。"""
    n = len(next(iter(aligned.values()))[0])
    rnd = random.Random(seed)
    hit = 0
    for _ in range(k):
        order = block_perm_indices(n, block, rnd)
        if sharpe(to_daily(pooled_series(aligned, order), bars_per_day)) >= observed:
            hit += 1
    return hit / k


def evaluate_cluster(structure_key, members, tested_symbols, member_floors, n_trials, var_trials,
                     p_perm_threshold, dsr_p_threshold=0.05, perm_k=200, perm_block=20, seed=7,
                     bars_per_day=1):
    """簇级终审。返回 dict(verdict="pass"/"reject", reason=..., 证据字段...)。全部失败路径 fail-closed。"""
    import backtest_lib

    def rej(why, **kw):
        return {"verdict": "reject", "reason": why, "structure_key": structure_key, **kw}

    tested = set(tested_symbols or ())
    got = set(members or ())
    if len(tested) < MIN_MEMBERS:
        return rej("成员不足(<%d)" % MIN_MEMBERS)
    if got != tested:
        return rej("成员集≠该结构实际回测过的全部标的(缺%s 多%s)：禁止事后挑选"
                   % (sorted(tested - got), sorted(got - tested)))
    for sym, m in members.items():
        if m.get("window") != "oos":
            return rej("成员%s收益窗口=%r≠oos(锁定集隔离)" % (sym, m.get("window")))
    for sym in sorted(tested):
        f = (member_floors or {}).get(sym) or {}
        bad = [k for k in MEMBER_FLOOR_KEYS if f.get(k) is not True]
        if bad:
            return rej("成员%s单标的底线未过/不可度量:%s" % (sym, ",".join(bad)))
    ts, al = align(members)
    min_len = min(len(m["ts"]) for m in members.values())
    if not ts or len(ts) < MIN_OVERLAP_FRAC * min_len:
        return rej("时间对齐交集过短(%d/%d)" % (len(ts), min_len))
    pooled = to_daily(pooled_series(al), bars_per_day)
    sr = sharpe(pooled)
    dsr = backtest_lib.deflated_sharpe_ratio(observed_sharpe=sr, n_trials=int(n_trials),
                                             returns=pooled, var_trials=float(var_trials))
    ev = {"pooled_sharpe": round(sr, 4), "n_members": len(tested), "n_days": len(ts),
          "dsr_pvalue": dsr["dsr_pvalue"], "expected_max_sr": dsr["expected_max_sr"]}
    if not dsr["dsr_pvalue"] <= dsr_p_threshold:
        return rej("簇级DSR未过(p=%.3f SR=%.2f SR0=%.2f)" % (dsr["dsr_pvalue"], sr, dsr["expected_max_sr"]), **ev)
    p = pooled_permutation_pvalue(al, sr, k=perm_k, block=perm_block, seed=seed,
                                  bars_per_day=bars_per_day)
    ev["perm_p"] = round(p, 4)
    if p > p_perm_threshold:
        return rej("簇级置换p=%.3f>%s" % (p, p_perm_threshold), **ev)
    return {"verdict": "pass", "reason": "簇级证据通过且全部成员底线满足", "structure_key": structure_key, **ev}
