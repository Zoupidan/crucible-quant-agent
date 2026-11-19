"""evolve 在位升级子系统（D-1 纯机械拆分，2026-09-13）。

内容：D-007 在位版本细化变体生成与升级提案。
本文件由 evolve.py 逐字搬移生成，函数体零改动；公开符号由 facade `evolve.py` 重导出。
"""

# ==== 原 evolve.py 头部逐字复制（导入与常量，保证模块自洽）====
"""进化节点 = 种群管理器：保存/丢弃 + 终审验证 + 漂移退役 + 选择。

收敛闭环的最后一段：把所有本轮回测纳入种群（保存），对照通过的再走终审
（OOS/置换/锁定），通过者晋升 validated；衰减者退役；种群按适应度排名并裁剪。
"""
import ast
import os
import shutil

import config
from config import (CODE_VERSION, D_BACKTESTS, D_EVOLUTION, D_KNOWLEDGE_ENTRIES,
                    D_STRATEGIES,
                    FUNNEL, HIGH_FREQ_TPY, INPLACE_EVERY, INPLACE_MAX_VARIANTS,
                    INPLACE_SL_GRID, INPLACE_TP_GRID, INPLACE_TRAIL_GRID,
                    KEEP_BACKTEST_CYCLES, KEEP_LESSONS, KEEP_STRATEGY_CYCLES,
                    RISK_RULE, VALIDATE_RULE)
import deliver
import factors
import logging
import llm
import notify
import params
import population
import template_breaker
import ceo_controls
from state import now_iso, read_json, slugify, today_str, write_json_atomic

log = logging.getLogger("evolve")

POP_CAP = 200
ALLOWED_TFS = ("5m", "15m", "1h", "4h")   # D-001 禁区：≥1d 一律不允许
GATE_REJECT_COOLDOWN = FUNNEL.get("gate_reject_cooldown", 8)
GATE_REJECT_PENALTY = FUNNEL.get("gate_reject_penalty", 1.5)

# ==== 跨子系统依赖（拆分引入的唯一新连接，纯 import，无逻辑改动）====
from evolve_gate import _load_rows
from evolve_pop import _audit, _upsert_candidate




def _refine_variants(spec, max_variants=None):
    """D-007 在位再细化变体生成：放开止盈空间 + 收紧止损 + 引入移动止损 + 信号/因子邻域。

    对单模板与多因子假设族（factor_combo / factor_rank / factor_consensus）已验证策略生成高维邻域变体：
      1) 原样配置——对照基准
      2) 出场网格：tp/sl/trail 放宽止盈/收紧止损/引入移动止损
      3) 因子权重微调与门限调优
    预算由 INPLACE_MAX_VARIANTS 封顶，避免每 20 世代的重细化打爆回测。"""
    if max_variants is None:
        max_variants = INPLACE_MAX_VARIANTS
    tpl = spec["template"]
    import factor_combo as _fc
    if tpl in _fc.MULTIFACTOR_TEMPLATES:
        import copy as _copy
        base = spec.get("params", {})
        variants = [_copy.deepcopy(base)]
        factors_list = base.get("factors") or []
        for idx in range(len(factors_list)):
            for d in (-0.05, 0.05):
                p = _copy.deepcopy(base)
                fl = p.get("factors", [])
                fl[idx]["weight"] = max(0.05, float(fl[idx].get("weight", 0.5)) + d)
                tot = sum(float(f.get("weight", 0.0)) for f in fl)
                if tot > 1e-6:
                    for f in fl:
                        f["weight"] = round(float(f["weight"]) / tot, 4)
                variants.append(p)
        cur_th = float(base.get("score_threshold", 0.5))
        for d_th in (-0.05, 0.05):
            p = _copy.deepcopy(base)
            p["score_threshold"] = max(0.1, min(1.5, round(cur_th + d_th, 3)))
            variants.append(p)
        for tp in INPLACE_TP_GRID:
            for sl in INPLACE_SL_GRID:
                for tr in INPLACE_TRAIL_GRID:
                    p = _copy.deepcopy(base)
                    p["tp"], p["sl"], p["trail"] = tp, sl, tr
                    variants.append(p)
        seen, uniq = set(), []
        for p in variants:
            k = params.jsonable_key(p)
            if k not in seen:
                seen.add(k)
                uniq.append(p)
        return uniq[:max_variants]

    if tpl not in params.BOUNDS or tpl in ("rotation", "combo"):
        return []
    base = params.normalize(tpl, spec["params"])
    base_tp = float(base.get("tp") or 0.0)

    variants = []
    # 1) 原样（对照基准）
    variants.append(dict(base))
    # 2) 出场网格：放宽止盈 + 收紧止损 + 引入移动止损
    for tp in INPLACE_TP_GRID:
        for sl in INPLACE_SL_GRID:
            for tr in INPLACE_TRAIL_GRID:
                p = dict(base)
                p["tp"] = tp
                p["sl"] = sl
                p["trail"] = tr
                # 原策略已有更宽止盈时不收窄（尊重"放开止盈空间"方向）
                if base_tp > tp:
                    p["tp"] = base_tp
                variants.append(params.normalize(tpl, p))
    # 3) 信号邻域 × 少量出场档（预算内）
    sig_neigh = params.neighborhood(tpl, base, step_frac=6)
    for i, p in enumerate(sig_neigh[:6]):
        cp = dict(p)
        # 出场档循环套用（含原出场/宽止盈/移动止损）
        if i % 3 == 0 and base_tp > 0:
            cp["tp"] = base_tp
        elif i % 3 == 1:
            cp["tp"] = INPLACE_TP_GRID[len(INPLACE_TP_GRID) // 2]
            cp["sl"] = INPLACE_SL_GRID[len(INPLACE_SL_GRID) // 2]
            cp["trail"] = INPLACE_TRAIL_GRID[0]
        elif i % 3 == 2:
            cp["trail"] = INPLACE_TRAIL_GRID[0]
        variants.append(params.normalize(tpl, cp))

    # 去重（保持原样优先）
    seen, uniq = set(), []
    for p in variants:
        k = params.jsonable_key(p)
        if k not in seen:
            seen.add(k)
            uniq.append(p)
    return uniq[:max_variants]


def _inplace_versioning(state, pop):
    """D-007 在位版本迭代：每 INPLACE_EVERY(20) 世代，对种群中所有 validated 策略
    发起一轮在位再细化评审（放开止盈/引入trail/收紧止损 + 信号邻域），
    在含最新行情的滚动 OOS 中找更优解（ΔFitness>0 且 Range_PF 不显著劣化；v5.0 §2.3.2
    起回撤不再是在位升级的私有否决项，防爆仓统一由 evolve_gate Gate 0 兜底）。

    **2026-09-12 D-046② 行为变更（董事会授权）**：更优解不再"原地升级版本号并同步
    交付包"，而是**以 `candidate` 身份进入正常验证管线**，由后续轮次的终审链决定
    是否晋升；在位者保持 `validated` 不变。理由见函数内 D-046② 注释块
    （旧行为可完整绕过 `_final_gate` 30 道门 + 锁定集一次性规则 + 去重 + supervisor）。
    无更优解则记录已检查。

    纯竞争机制（D-003）：不设固定门槛，只做相对择优；证据纪律 O-003（样本外）。
    """
    gen = state.get("generation", 1)
    if gen % INPLACE_EVERY != 0:
        return []
    versioning = state.setdefault("versioning", {})
    upgraded = []
    # 已存在 key 集合（防升级 key 冲突）
    existing_keys = {e["key"] for e in pop}
    for e in pop:
        if e.get("status") != "validated":
            continue
        spec = e.get("spec") or {}
        key = e["key"]
        rec = versioning.get(key) or {"version": int(e.get("version") or 1),
                                      "last_refine_gen": 0}
        if gen - rec.get("last_refine_gen", 0) < INPLACE_EVERY:
            continue
        variants = _refine_variants(spec)
        if not variants:
            versioning[key] = {"version": rec["version"], "last_refine_gen": gen}
            continue
        tpl = spec["template"]
        specs = [{"template": tpl, "symbol": spec["symbol"], "tf": spec.get("tf", "4h"),
                  "params": p,
                  "rationale": f"在位再细化v{rec['version']}+1@{spec.get('symbol')}@{spec.get('tf')}"}
                 for p in variants]
        try:
            import sys as _sys
            import os as _os
            _agent_dir = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
            for _p in (_agent_dir, _os.path.join(_agent_dir, "nodes")):
                if _p not in _sys.path:
                    _sys.path.insert(0, _p)
            from worker import execute
            outdir = D_BACKTESTS / f"c{state['cycle']:03d}-vref"
            res = execute(specs, outdir)
        except Exception:  # noqa: BLE001 —— 单策略再细化失败不阻塞
            versioning[key] = {"version": rec["version"], "last_refine_gen": gen}
            continue

        base_f = e.get("fitness", 0.0)
        old_metrics = e.get("metrics") or {}
        old_range_pf = float(old_metrics.get("range_pf") or 0.0)
        best = None
        for r in res:
            if "error" in r or "profit_factor" not in r:
                continue
            f = population.fitness(r)
            if f <= base_f:
                continue
            rpf_new = float(r.get("range_pf") or 0.0)
            # D-007 判据（v5.0 §2.3.2，陷阱#10）：ΔFitness>0 且震荡市 Range_PF 不显著劣化。
            # 回撤**不再作在位升级的私有否决项**——旧 else 分支 abs(mdd_new)<=old_mdd_abs
            # 把"锯齿型凸性净值"整族挡死，与 population._dd_keep 停用同源；防爆仓由
            # evolve_gate Gate 0（RISK_RULE.mdd_retire）统一兜底，此处不另立第二套判据。
            # 无 Range_PF 证据时不再退回回撤比较，直接视为不劣化（方向已由 ΔFitness>0 把住）。
            if old_range_pf > 0 and rpf_new > 0:
                better = rpf_new >= old_range_pf * 0.9
            else:
                better = True
            if better:
                if best is None or f > best["fitness"]:
                    best = {"fitness": f, "r": r}
        if best is None:
            versioning[key] = {"version": rec["version"], "last_refine_gen": gen}
            continue

        new_params = best["r"]["params"]
        new_spec = {"template": tpl, "symbol": spec["symbol"], "tf": spec.get("tf", "4h"),
                    "params": new_params}
        new_key = population.key_of(new_spec)
        if new_key in existing_keys and new_key != key:
            versioning[key] = {"version": rec["version"], "last_refine_gen": gen}
            continue
        # ── D-046②（董事会 2026-09-12 授权）：在位升级不再"就地改写 validated 并直接出包" ──
        # 旧实现把升级变体**直接写成 validated**（就地覆写 `spec/key/metrics/fitness`
        # 并加 `VALIDATED_BONUS`），随后立即 `deliver.package(e)` —— 全程**不经过**
        # `_final_gate` 的 30 道门、锁定集"只测一次"、近邻去重与 supervisor 验收，
        # 是一条能完整绕过终审链的旁路（地基审计 F-B）。它此前"哑火"仅因
        # `deliver.package()` 不支持 factor_combo，属**两处缺陷互相掩盖**。
        #
        # 现改为：**升级变体只能以 `candidate` 身份进入正常验证管线**，由后续轮次的
        # control/optimize/终审链自行决定是否晋升。**在位者完全不变**——其锁定集记账
        # （D-003 数据可信底线，只许测一次）、审计轨迹与交付包一律不被改写。
        #
        # ⚠️ 2026-09-13 审计如实标注（D-046② 现状）：升级候选进入种群后**没有机械
        # 通路直达终审**——终审唯一入口是当轮 controlled.json（verdict=="pass"），
        # pending_candidate 只能充当 strategy 变异亲本或被裁剪。即 D-007 的
        # "更优版本晋升"目前是**亲本供给**语义而非自动复验语义；若要闭环，
        # 需 D-046 级授权在 optimize/challenge 注入段显式纳入 pending_candidate。
        #
        # 第一性原理：升级是"**提出新假设**"，不是"改写既成事实"。在位策略的全部价值
        # 恰恰在于它是**已经用锁定集验证过**的那一个；用簿记副作用把它换成未验证的
        # 变体，等于凭空制造 OOS 证据。版本号也不在此处预设 —— 新版本号应由正常晋升
        # 路径自然产生，否则等于伪造版本谱系。
        _cand = population.entry(new_spec, best["r"], status="candidate",
                                 cycle=state["cycle"], lineage=e.get("lineage_key"))
        _cand["rationale"] = (
            f"D-007 在位再细化候选（源自 {key} v{rec.get('version', 1)}）"
            f"ΔF={_cand['fitness'] - base_f:+.3f}，待终审链验收")
        _cand["inplace_of"] = key
        _upsert_candidate(pop, _cand)
        versioning[key] = {"version": rec["version"], "last_refine_gen": gen,
                           "pending_candidate": new_key}
        existing_keys.add(new_key)
        _audit({"action": "inplace_propose", "cycle": state["cycle"], "key": key,
                "to_key": new_key, "from_version": rec["version"],
                "fitness": round(base_f, 3), "fitness_candidate": _cand["fitness"],
                "why": (f"D-046② 在位再细化改为候选提案（ΔF="
                        f"{_cand['fitness'] - base_f:+.3f}），待终审链验收；在位者保持 validated 不变"),
                "code_version": CODE_VERSION})
        upgraded.append({"key": key, "to_key": new_key, "version": rec["version"],
                         "fitness": _cand["fitness"], "status": "candidate"})
    return upgraded
