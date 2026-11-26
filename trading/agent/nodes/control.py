"""对照节点：参数孤岛稳健性检验（证伪"刀锋式过拟合"）。

对优化后的每个候选，用**真 ±15% 有界数值扰动**生成 6 个邻点并回测，
计算稳健性 = 保持 ≥50% 适应度的邻点占比。稳健性 <0.5 → 判 overfit。
这是"对照"的核心：真信号对参数微扰稳健，过拟合点一碰就崩。

════════════════════════════════════════════════════════════════════════
D-071（2026-09-28，生产实测 72 次真实回测后修正）：邻点生成器曾是错的
════════════════════════════════════════════════════════════════════════
原实现 `muts = params.mutate(tpl, c["params"], n=6)` 用的是**探索算子**，
而 `mutate` 的行为与本文件 docstring 声称的"±15%"**不符**：

  ① `_mutate_scalar` 按参数域全幅 `span` 变异，不是按当前值；
     20% 概率的莱维长跳可达 `span*0.35*3` = **整个参数域的 105%**。
  ② `factor_combo` 分支**无条件注入 `direction_mode`，默认 "dual"**
     ⇒ 单向/未指定候选的**每一个**邻点都被切成双向交易。这是策略性质变更。
  ③ 空 `params: {}` 的因子被物化出显式默认参数（`{} → {"lb":35,...}`）。

实测后果（同一批 6 个真实候选，各 6 邻点，逐字节同源对照）：

    保留率中位数（邻点 fitness / base fitness）
      真 ±15%      高IS **1.0248**   低IS **0.9828**   ≥50% 占比 67~100%
      原 mutate    高IS  0.1181      低IS  0.0767      ≥50% 占比 **0%**

    ⇒ 候选**并不刀锋**。历史 243 条 controlled 记录里 238 条判 overfit（98%），
      是**扰动过猛造成的伪影**，不是策略性质判定。

    天然反证：某条原 mutate 邻点的**数值参数变化中位 0%**（几乎没动数值），
      保留率仍只有 0.0011 —— 掉 1000 倍**只因多了 `direction_mode` 一个键**。

改用 `params.perturb_numeric`（只按当前值相对幅度扰动数值叶子，
不新增/删除键、不改结构与模式）后，本节点的判据与其 docstring 一致。
**判据阈值（0.5 / CONTROL_FITNESS_FLOOR）一律未动** —— 修的是测量，不是门槛。

T7（2026-09-12）零值稳健：base_f 过小时相对阈值无意义（噪声主导），
判"insufficient"（证据不足）而非 "overfit"——"适应度标度过小"与"刀锋式
过拟合"是两码事，混同会使对照节点淘汰所有低标度候选，与信号稳健性无关。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import D_BACKTESTS
from state import read_json, write_json_atomic
import params
import population
import factor_combo
from worker import execute
import logging
import directed_elim as _tl

log = logging.getLogger("control")

MULTIFACTOR_TEMPLATES = factor_combo.MULTIFACTOR_TEMPLATES

# T7（2026-09-12）：相对稳健性检验的最低适应度标度。低于此值，"邻点保持
# ≥50% base_f"的判据在噪声主导区，无从区分"刀锋塌陷"与"本就是低标度"。
# 取 0.01（≈ 理论 fitness 上限 ~1.4 的 0.7%）：低于此的候选本就无出线资格。
CONTROL_FITNESS_FLOOR = 0.01


def _classify(base_f, fits):
    """纯函数（T7 抽出，便于单元测试）：给定 base 适应度与邻点适应度列表，
    返回 (robust, verdict, why)。

    verdict 三态：
      "insufficient"  base_f 低于标度下限 → 无法做相对稳健性检验（非 overfit）
      "pass"          邻点 ≥50% 保持 ≥50% base_f
      "overfit"       其余（刀锋式过拟合）
    """
    if base_f < CONTROL_FITNESS_FLOOR:
        return (0.0, "insufficient",
                f"适应度标度过小(base_f={base_f:.6f}<{CONTROL_FITNESS_FLOOR}),"
                f"无法做相对稳健性检验")
    if not fits:
        return 0.0, "overfit", "无有效邻点"
    robust = sum(1 for f in fits if f >= 0.5 * base_f) / len(fits)
    verdict = "pass" if robust >= 0.5 else "overfit"
    return robust, verdict, f"邻点{fits}"


def run(state, ctx):
    cyc = state["cycle"]
    opt = read_json(D_BACKTESTS / f"c{cyc:03d}-opt" / "optimized.json", [])
    if not opt:
        return {"node": "control", "next": "evolve",
                "digest": "无优化候选可对照", "controlled": []}

    # D-003 防御性硬边界：非多因子族残留（旧 optimized.json 历史数据）
    # 不进入对照回测，防止单因子变体经参数孤岛对照通道复活。
    # D-091：判据从族名相等放宽到族集合；**对照协议（±15% 扰动 / Sharpe 衰减阈值）
    # 一字未动** ⇒ 新族受的是同一套对照。
    for c in opt:
        if c.get("template") not in MULTIFACTOR_TEMPLATES:
            _tl.record_directed_elim(cyc, c, "control", "gate=non_multifactor", logger=log)
    opt = [c for c in opt if c.get("template") in MULTIFACTOR_TEMPLATES]
    if not opt:
        return {"node": "control", "next": "evolve",
                "digest": "无非多因子族残留可对照(已按D-003过滤),跳过", "controlled": []}

    outdir = D_BACKTESTS / f"c{cyc:03d}-ctrl"
    outdir.mkdir(parents=True, exist_ok=True)
    # D-130d（2026-11-03）：原来对每个候选**各起一次** `execute()`（最多 8 个 python 子进程，
    # 每个都要重新加载一遍 CSV 行情）。实测一圈 control 可达 60.4s，其中相当部分是这 8 次
    # 进程启动 + 重复加载。现改为**一次批量 execute**（最多 48 条），再按 idx 切片回各候选。
    # 语义不变：每候选仍是"自身 6 个 ±15% 邻点"的对照；异常时的 verdict 也按候选逐个还原。
    plan = []          # 逐候选的执行计划（保序，含 insufficient 占位）
    all_specs = []     # 合并后的全部回测 spec
    # D-155a：opt[:8] 截断之外的定向候选记账（截断判据未动）
    for c in opt[8:]:
        _tl.record_directed_elim(cyc, c, "control", "gate=top8_truncate fitness=%s" % c.get("fitness"),
                                 logger=log)
    for c in opt[:8]:
        tpl, sym, tf = c["template"], c["symbol"], c.get("tf", "1d")
        muts = params.perturb_numeric(tpl, c["params"], n=6, rel=0.15)
        if not muts:
            # 无数值叶子可扰（结构固定型 spec）⇒ 无法做相对稳健性检验。
            # 判"证据不足"而非"过拟合"：无数据 ≠ 有罪（T7 同一原则）。
            plan.append({"kind": "insufficient", "c": c})
            continue
        specs = [{"template": tpl, "symbol": sym, "tf": tf, "params": m,
                  "rationale": "参数孤岛对照"} for m in muts]
        start = len(all_specs)
        all_specs.extend(specs)
        plan.append({"kind": "batch", "c": c, "start": start, "n": len(specs)})

    res, err = None, None
    if all_specs:
        try:
            res = execute(all_specs, outdir)
        except Exception as e:  # noqa: BLE001
            err = e

    controlled = []
    by_idx = {r.get("idx"): r for r in (res or []) if isinstance(r, dict)}
    for p in plan:
        c = p["c"]
        if p["kind"] == "insufficient":
            controlled.append({**c, "robustness": 0.0, "verdict": "insufficient",
                               "why": "无数值参数可扰动(结构固定型spec),无法做相对稳健性检验"})
            continue
        if err is not None:
            controlled.append({**c, "robustness": 0.0, "verdict": "overfit",
                               "why": f"对照异常:{type(err).__name__}"})
            continue
        chunk = [by_idx[i] for i in range(p["start"], p["start"] + p["n"]) if i in by_idx]
        fits = [population.fitness(r) for r in chunk if "error" not in r and "profit_factor" in r]
        base_f = c.get("fitness", 0) or 0.0
        robust, verdict, why = _classify(base_f, fits)
        controlled.append({**c, "robustness": round(robust, 2), "verdict": verdict,
                           "why": why})
    write_json_atomic(outdir / "controlled.json", controlled)
    # D-155a：对照判定非 pass 的定向候选记账（verdict 由上方原判据产生，此处只读）
    for x in controlled:
        if x.get("verdict") != "pass":
            _tl.record_directed_elim(
                cyc, x, "control",
                "gate=%s robustness=%s fitness=%s" % (x.get("verdict"), x.get("robustness"), x.get("fitness")),
                logger=log)
    n_pass = sum(1 for x in controlled if x["verdict"] == "pass")
    n_insuf = sum(1 for x in controlled if x["verdict"] == "insufficient")
    n_over = len(controlled) - n_pass - n_insuf
    return {"node": "control", "next": "evolve",
            "digest": (f"对照{len(controlled)}个,稳健通过{n_pass}个,刀锋过拟合{n_over}个,"
                       f"证据不足{n_insuf}个"),
            "controlled": controlled}
