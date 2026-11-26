"""进化节点 = 种群管理器：保存/丢弃 + 终审验证 + 漂移退役 + 选择。

收敛闭环的最后一段：把所有本轮回测纳入种群（保存），对照通过的再走终审
（OOS/置换/锁定），通过者晋升 validated；衰减者退役；种群按适应度排名并裁剪。
"""
import ast
import os
import shutil

# ======================================================================
# D-1 纯机械拆分（2026-09-13，D-046 级授权，逐项留痕于 DECISIONS.md）
# ----------------------------------------------------------------------
# 原 2117 行单体按职责拆为四个子系统模块（函数体逐字搬移，零逻辑改动）：
#   evolve_gate    终审门 26 道 + 门禁辅助 + 红旗/源码审计
#   evolve_pop     种群维护（漏斗收紧/裁剪/退役/指标刷新/入库）
#   evolve_review  supervisor 三 CEO 评审与裁决分类
#   evolve_inplace D-007 在位升级
# 本文件保留：run() 节点入口 + 常量 + 全量公开符号重导出
#（tests/graph/main 以 evolve._final_gate 等形式引用的契约不变）。
# ======================================================================
import ast
import os
import shutil

import config
from config import (CODE_VERSION, D_BACKTESTS, D_EVOLUTION, D_KNOWLEDGE_ENTRIES,
                    D_STRATEGIES,
                    FUNNEL, HIGH_FREQ_TPY, INPLACE_EVERY, INPLACE_MAX_VARIANTS,
                    INPLACE_SL_GRID, INPLACE_TP_GRID, INPLACE_TRAIL_GRID,
                    KEEP_ANALYSIS_CYCLES, KEEP_BACKTEST_CYCLES, KEEP_LESSONS, KEEP_STRATEGY_CYCLES,
                    RISK_RULE, VALIDATE_RULE)
import deliver
import factors
import logging
import llm
import notify
import params
import relax_ladder as _relax
import population
import template_breaker
import ceo_controls
from state import now_iso, read_json, slugify, today_str, write_json_atomic

log = logging.getLogger("evolve")

POP_CAP = 200
ALLOWED_TFS = ("5m", "15m", "1h", "4h")   # D-001 禁区：≥1d 一律不允许
GATE_REJECT_COOLDOWN = FUNNEL.get("gate_reject_cooldown", 8)
GATE_REJECT_PENALTY = FUNNEL.get("gate_reject_penalty", 1.5)

from evolve_gate import (  # noqa: F401  —— facade 重导出，契约保持
    _check_locked_region_duplicate,
    _gate_key,
    _structure_family,
    _spec_has_frozen,
    _p_threshold,
    _load_rows,
    _final_gate,
    _red_flag_override_keys,
    _red_flag_gate,
    _factor_code_audit,
    _factor_source_digest,
    is_locked_skip,
)
from evolve_pop import (  # noqa: F401  —— facade 重导出，契约保持
    _reject_penalty,
    _keep_ratio,
    _cand_floor,
    _prune_population,
    _audit,
    _record_opinion,
    _review_demotion,
    _prune_dirs,
    _drift_retire,
    _refresh_comparison_metrics,
    _refresh_exit_evidence,
    _refresh_is_metrics,
    _upsert_candidate,
    _JUDGEABLE_IS,
)
from evolve_review import (  # noqa: F401  —— facade 重导出，契约保持
    _supervisor_review,
    _parse_verdict,
    _classify_verdict,
    _ceo_purge_execute,
    _ceo_wants_purge,
    _log_ceo_warning,
)
from evolve_inplace import (  # noqa: F401  —— facade 重导出，契约保持
    _refine_variants,
    _inplace_versioning,
)


def niche_fresh_first(cands, niche_records, limit=5):
    """D-085：生态位记账的**格公平**选序。

    历史缺陷：`cands[:5]` 是**按位置**切片，叠加下游 `break`（每轮只记 1 条），
    等价于「谁排在前面谁独占名额」。实测种群头部有偏 ⇒ `niche_highest_fitness`
    193 条全是 BTCUSDT，非 BTC 标的从未进入记忆。

    本函数把「记忆里已有的 (symbol, tf) 格」挑出来，**优先返回尚未被记账的格**；
    若没有新格（记忆已覆盖全部格），回退原顺序 —— 行为与旧版一致，不引入回归面。

    只改**记账顺序**，不改记账条件、阈值与 `break` 语义。
    """
    seen = set()
    for k in (niche_records or {}):
        parts = str(k).split("@")
        if len(parts) >= 3:
            seen.add((parts[-2], parts[-1]))

    def _cell(e):
        sp = (e or {}).get("spec") or {}
        return (sp.get("symbol"), sp.get("tf"))

    cands = list(cands or [])
    fresh = [e for e in cands if _cell(e) not in seen]
    return (fresh or cands)[:limit]

def run(state, ctx):
    cyc = state["cycle"]
    pop = population.recompute_fitness(population.load(), current_cycle=cyc)  # 逐轮再评估：统一当前价值函数口径
    # 掉回检测基线：本轮开始时的已验证集合。任何 validated 状态丢失（被候选覆盖/
    # 重审被拒/漏斗裁剪/退役）都必须对监管可见——晋升有通知，掉回同样要有（2026-08-23 监管指令）。
    validated_before = {e["key"] for e in pop if e.get("status") == "validated"}
    demote_why = {}  # key -> 掉回原因（在各个覆盖/拒绝点位就地记录）
    review_lessons = []  # 审批层意见 → 执行层进化经验（⑥ 注入 lessons.json，strategy prompt 直接消费）
    n_exit_refresh = _refresh_exit_evidence(pop)           # D-007：补齐缺失的 OOS 出场证据
    n_metric_refresh = _refresh_comparison_metrics(pop)    # D-001：补齐缺失的买入持有对照指标
    # IS 窗证据回填（2026-09-12）：必须在任何 fitness 计算**之前**执行。
    # fitness 已改为只读 is_ 字段；历史条目无 is_ 证据 → 不回填就会被排成 0.0 并列。
    # 与 population.py 的窗口切换属于**同一次原子变更**，不可拆分部署。
    n_is_refresh = _refresh_is_metrics(pop)
    if n_exit_refresh or n_metric_refresh or n_is_refresh:
        pop = population.recompute_fitness(pop, current_cycle=cyc)            # 补测后重算适应度（惩罚生效）

    # ① 所有本轮回测结果纳入种群（保存，不丢弃）
    results = read_json(D_BACKTESTS / f"c{cyc:03d}" / "done.json", {}).get("results", [])
    for r in results:
        if "error" in r or "profit_factor" not in r:
            continue
        if r.get("tf", "1d") not in ALLOWED_TFS:
            continue  # D-001 禁区：≥1d 周期一律不纳入种群
        # 【D-084 标的透传】symbol 随回测结果进入种群，不再覆写成 BTCUSDT。
        #   旧行是 FIXED 模式遗留：生产自 2026-09-19 翻 PIT（D-082 实测 systemd
        #   UNIVERSE_MODE=PIT，UNIVERSE_N=10）后，生成侧按成交额轮换 10 个标的，
        #   但这里把每条结果的标的抹平成 BTCUSDT ⇒ 种群里 18736/18736 全是
        #   factor_combo@BTCUSDT，非 BTC 上找到的东西在进门那一刻就没了。
        spec = {"template": r["template"], "symbol": r.get("symbol", "BTCUSDT"),
                "tf": r.get("tf", "15m"), "params": r["params"]}
        entry = population.entry(spec, r, status="candidate", cycle=cyc)
        if entry["key"] in validated_before:
            demote_why.setdefault(entry["key"], "本批重测同参数,候选结果覆盖在位validated")
        pop = _upsert_candidate(pop, entry)

    # ② 对照通过的候选走终审，通过者晋升 validated（有限验证槽位：相对排名生存，D-003）
    controlled = read_json(D_BACKTESTS / f"c{cyc:03d}-ctrl" / "controlled.json", [])
    newly_validated, rejected = [], []
    # 无有效裁决而滞留的候选（CEO 层未给出有效裁决）：既不放行也不记否决，
    # 与 rejected 分开统计，使"CEO 层实际缺席"在日报/审计里可观测（c1122 事故条款）。
    held = []
    fmap = factors.load()
    # D-005 证据注入：从分析结果中提取高绩效家族初始证据（防止因子分数全部衰减至零）
    _analysis_early = read_json(D_EVOLUTION / f"c{cyc:03d}-analysis.json", {})
    factors.bootstrap_evidence(fmap, _analysis_early, cyc)
    # T7（2026-09-12）：对照节点三态裁决——"overfit"（刀锋式过拟合）与
    # "insufficient"（适应度标度过小，无法做相对稳健性检验）是两码事，分开标注。
    rejected += [f"{c['template']}@{c.get('symbol', 'BTCUSDT')}(刀锋过拟合)"
                 for c in controlled if c.get("verdict") == "overfit"]
    rejected += [f"{c['template']}@{c.get('symbol', 'BTCUSDT')}(对照证据不足:适应度标度过小)"
                 for c in controlled if c.get("verdict") == "insufficient"]
    passed_ctrl = sorted([c for c in controlled if c.get("verdict") == "pass"],
                         key=lambda c: population.fitness(c), reverse=True)
    # D-003 相对竞争：验证槽位优先给"新假设"，近期在终审门被拒过的同一假设软降级
    # （避免 sma_cross fast2/slow102 之类败局反复重审、反复占用有限验证槽位 / 反复测锁定集）。
    #
    # D-045（董事会 2026-09-12 批复）：槽位竞争同样必须受**结构可信度先验**影响 ——
    # 否则"低先验"只作用于终审、却仍让候选靠适应度抢到槽位＝先验形同虚设。
    # 折减口径：只折减**正**适应度，即 `f - (1-cred)*max(f,0)`，保证
    #   · 正适应度按 cred 线性折减（单因子/实质单因子 0.35；真双因子 1.0 不折减）；
    #   · **负适应度不受影响** —— 绝不能用"低先验"给差候选相对加分。
    _cred_cache = {}

    def _cred_of(_c):
        try:
            import combo_structure as _cs
            _sp = {"template": _c.get("template"), "symbol": _c.get("symbol", "BTCUSDT"),
                   "tf": _c.get("tf", "15m"), "params": _c.get("params") or {}}
            _k = population.key_of(_sp)
            if _k in _cred_cache:
                return _cred_cache[_k]
            # 【D-084 标的透传】结构可信度必须按候选**自己的标的**取行——
            #   旧行 `_load_rows("BTCUSDT", ...)` 在 PIT 下拿的是另一种币的 bars，
            #   算出的 credibility 是对 BTC 的裁决，却折减到 XRP 候选的槽位竞争上。
            _rows_c, _ = _load_rows(_sp["symbol"], _sp["tf"])
            _r = _cs.structural_credibility({"key": _k, "spec": _sp}, _rows_c)
            _v = float((_r or {}).get("credibility", 1.0)) if _r else 1.0
        except Exception:  # noqa: BLE001 —— 核验不可得则不折减（不惩罚）
            _k, _v = None, 1.0
        if _k:
            _cred_cache[_k] = _v
        return _v

    def _rank_key(_c):
        _f = population.fitness(_c) - _reject_penalty(state, _gate_key(_c))
        return _f - (1.0 - _cred_of(_c)) * max(_f, 0.0)

    passed_ctrl.sort(key=_rank_key, reverse=True)
    for c in passed_ctrl[FUNNEL["validate_slots"]:]:
        spec = {"template": c["template"], "symbol": c.get("symbol", "BTCUSDT"),
                "tf": c.get("tf", "15m"), "params": c["params"]}
        _k = population.key_of(spec)
        if _k in validated_before:
            demote_why.setdefault(_k, "重入验证槽位竞争(未获终审资格),候选覆盖在位validated")
        pop = _upsert_candidate(pop, population.entry(
            spec, c, status="candidate", cycle=cyc, lineage=c.get("lineage_key")))
    for c in passed_ctrl[:FUNNEL["validate_slots"]]:
        spec = {"template": c["template"], "symbol": c.get("symbol", "BTCUSDT"),
                "tf": c.get("tf", "15m"), "params": c["params"]}
        key = population.key_of(spec)
        # 在位者跳过（对抗审计 L0-5/A2）：key 已是 validated 的候选重送终审
        # = 白烧置换/锁定集预算并制造掉回事故（c361/c372 实锤）。
        # 漂移复检由 _drift_retire 每轮用真实回测做，不走这里。
        # 不计拒绝/不计检验数（非假设失败），仅软降级其槽位优先级防其反复占位。
        if any(e["key"] == key and e.get("status") == "validated" for e in pop):
            state.setdefault("rejected_at_gate", {})[key] = cyc
            continue
        fam = f"{c['template']}@{spec['tf']}"
        # 2026-09-13 审计 R1 修复：tested_count 移到 _final_gate 返回之后递增——
        # 旧实现节点级重试（_final_gate 内部 fail-loud 异常炸到节点层）会重复计数，
        # 推高 DSR 的 N 与 p_threshold 收紧速度，污染多重检验会计
        info, why = _final_gate(state, c)
        # D-155c B3：锁定集已测过 ⇒ 跳过（非拒绝）。不计 tested_count、不进 rejected /
        # structure_reject、不做因子扣分（evolve_gate._locked_skip 已计 locked_skip_count）。
        if not info and is_locked_skip(why):
            continue
        state["tested_count"] = state.get("tested_count", 0) + 1
        key = population.key_of(spec)
        if not info:
            rejected.append(f"{key}({why})")
            _audit({"action": "reject", "cycle": cyc, "key": key, "why": why,
                    "code_version": CODE_VERSION})
            factors.apply_evidence(fmap, fam, -12, 55, cyc, f"终审拒绝:{why[:40]}")
            # 结构族拒绝计数（D-003 组合探索反馈）：同模板/同组合结构反复被拒 → 提示换结构
            s_fam = _structure_family(spec)
            st = state.setdefault("structure_reject", {})
            _old = st.get(s_fam, {})
            if not isinstance(_old, dict):
                _old = {"count": int(_old or 0), "last_why": "", "last_cyc": None}
            _old["count"] = int(_old.get("count", 0)) + 1
            _old["last_why"] = str(why)[:300]
            _old["last_cyc"] = cyc
            st[s_fam] = _old
            entry = population.entry(spec, c, status="candidate", cycle=cyc)
            if key in validated_before:
                demote_why.setdefault(key, f"重审被拒: {why}")
            pop = _upsert_candidate(pop, entry)
            continue
        # 机械检验结果回填候选（终审验收官/population 必须看到真实置换p与时间外推，
        # 否则 supervisor 会把"置换p=None"误判为证据缺失而误杀真实候选）
        c["perm_p"] = info.get("perm_p")
        c["wf_pos_ratio"] = info.get("wf_pos_ratio")
        # 终审验收官（supervisor 档）：三态语义。
        #   verdict is False → CEO 明确否决（进冷却账本、留痕回流）
        #   verdict is True  → CEO 明确放行（须附行级证据）
        #   verdict is None  → 无有效裁决（API 抖动/输出截断）→ **滞留不晋升**，
        #                      既不误杀也不放行。c1122 事故正是把此态错当成放行。
        verdict, reason = _supervisor_review(spec, c, state=state, pop=pop)
        if verdict is False:
            rejected.append(f"{key}(验收官拒绝:{reason})")
            state.setdefault("rejected_at_gate", {})[key] = cyc  # 验收官拒绝同样进冷却账本
            _audit({"action": "reject", "cycle": cyc, "key": key,
                    "why": f"supervisor:{reason}", "code_version": CODE_VERSION})
            factors.apply_evidence(fmap, fam, -12, 55, cyc, f"supervisor拒绝:{reason[:40]}")
            # 审批层意见留痕+回流（监管指令 2026-08-23）：验收官的完整拒绝理由是
            # 执行层最珍贵的进化条件——不能只留 40 字符存根在因子账本里。
            _record_opinion({"cycle": cyc, "kind": "supervisor_reject", "key": key,
                             "family": fam, "verdict": reason})
            review_lessons.append(f"c{cyc} 验收官拒绝[{fam}]: {reason[:200]}")
            continue
        if verdict is None:
            # 无有效裁决：不入 validated，但也不算否决（不计结构族拒绝、不加惩罚），
            # 仅如实留痕，使"CEO 层实际缺席"对审计层与日报可见。
            _record_opinion({"cycle": cyc, "kind": "supervisor_no_verdict", "key": key,
                             "family": fam, "verdict": reason})
            held.append(f"{key}(无有效裁决:{str(reason)[:80]})")
            continue
            entry = population.entry(spec, c, status="candidate", cycle=cyc)
            if key in validated_before:
                demote_why.setdefault(key, f"重审被拒: 验收官拒绝({reason})")
            pop = _upsert_candidate(pop, entry)
            continue
        # 2026-09-15 修2：系统级熔断闸。freeze_promotion 生效时 supervisor 放行
        # 也不晋升 validated —— 候选以 candidate 身份记账留痕（仍走 _upsert_candidate，
        # 不烧锁定集测试、不加家族证据分），使冻结在种群与审计里均可观测。
        # 这是"滞留不晋升"（沿用 verdict is None 的三态语义），不是误杀。
        if ceo_controls.is_frozen("freeze_promotion"):
            entry = population.entry(spec, c, status="candidate", cycle=cyc)
            pop = _upsert_candidate(pop, entry)
            _record_opinion({"cycle": cyc, "kind": "promotion_frozen", "key": key,
                             "family": fam, "verdict": reason})
            _audit({"action": "promotion_frozen", "cycle": cyc, "key": key,
                    "supervisor": reason, "why": "freeze_promotion 熔断生效，滞留不晋升",
                    "code_version": CODE_VERSION})
            continue
        # supervisor 验收通过 → 才正式记账锁定集"只测一次"（D-003 数据真实可信底线）。
        # 由 _final_gate 延迟到此处写入：误拒不再永久烧掉锁定集测试，候选仍可再竞争。
        state.setdefault("locked_tested", {})[key] = info["locked"]
        # D-005：终审通过=强样本外证据（OOS/置换/锁定三关），给家族因子加分
        factors.apply_evidence(fmap, fam, 20, 75, cyc,
                               f"终审通过(锁定S={info['locked']['locked_sharpe']})")
        entry = population.entry(spec, c, status="validated", cycle=cyc,
                                 lineage=c.get("lineage_key"))
        entry["supervisor_reason"] = reason
        if "perm_p" in c:
            entry["metrics"]["perm_p"] = c["perm_p"]
        if "wf_pos_ratio" in c:
            entry["metrics"]["wf_pos_ratio"] = c["wf_pos_ratio"]
        if "locked" in info and isinstance(info["locked"], dict):
            entry["metrics"]["locked_sharpe"] = info["locked"].get("locked_sharpe")
            entry["metrics"]["locked_return"] = info["locked"].get("locked_return")
        entry["fitness"] = round(entry["fitness"] + population.VALIDATED_BONUS, 3)  # 通过终审加分
        pop = population.upsert(pop, entry)
        newly_validated.append(entry)
        # D-145 P3-3：持久化终审通过策略的 OOS 逐笔收益（evolution/oos_returns/，限长），
        # 供组合引擎相关性过滤。候选缺 trades_detail 时回落到本轮 done.json 同 key 结果。
        try:
            import portfolio_engine as _pe
            _src = c if c.get("trades_detail") else next(
                (r for r in results if isinstance(r, dict) and "error" not in r
                 and population.key_of({"template": r.get("template"),
                                        "symbol": r.get("symbol", "BTCUSDT"),
                                        "tf": r.get("tf", "15m"),
                                        "params": r.get("params")}) == key), c)
            _pe.save_oos_returns(key, _src, cycle=cyc)
        except Exception as _e:  # noqa: BLE001
            log.warning("portfolio_engine.save_oos_returns failed (non-fatal): %s", _e)
        _record_opinion({"cycle": cyc, "kind": "validate", "key": key, "family": fam,
                         "verdict": f"验收官放行: {reason}"})
        _audit({"action": "validate", "cycle": cyc, "key": key,
                "spec": spec, "metrics": entry["metrics"],
                "supervisor": reason, "why": "pass",
                "code_version": CODE_VERSION})
    factors.reconcile(fmap, cyc)   # D-005 逐轮再评估：无新证据的因子按比例下调(虚高收敛)
    factors.save(fmap)

    # ③ 漂移退役（O-002 竞争淘汰：退役必须记账，supervisor 审计可见，不留哑账）
    retired = _drift_retire(state, pop)
    if retired:
        state["retired"] = list(dict.fromkeys(
            state.get("retired", []) + [r["key"] for r in retired]))
        for r in retired:
            _audit({"action": "retire", "cycle": cyc, "key": r["key"],
                    "why": r["why"], "code_version": CODE_VERSION})

    # ③½ D-007 在位版本迭代（v1->v2->v3）：每 20 世代触发 validated 再细化评审
    upgraded = _inplace_versioning(state, pop)

    # ④ 养蛊+收紧漏斗（D-003）：相对排名 + 随世代收紧 + 禁区周期剔除
    pop = _prune_population(pop, state)
    population.save(pop)
    state["population_size"] = len(pop)
    state["validated_count"] = len(population.validated(pop))

    # ④½ 掉回检测（监管可见性，2026-08-23 指令）：本轮开始时 validated、现在不再是
    # validated 的策略必须告警、审计，并由验收官产出定性复盘意见（第一性原理：掉回是
    # 信息密度最高的进化证据，verdict 只有一比特，意见才是执行层与知识库的进化条件）。
    # 掉回三路径全覆盖：a) 同 key 被候选覆盖（重测/重审被拒）b) 漂移/日落退役 c) 漏斗裁剪。
    # D-046② 后：在位再细化**不再改写在位者**，只新增 candidate（新 key）。在位者的 key 维持
    # validated 不变，故下方 status 判定已天然排除它；upgraded_old_keys 保留作双保险。
    # （原注释"D-007 在位升级会换 key、旧→新状态仍 validated"描述的是已被 D-046② 废弃的旧行为。）
    # 通知按 key 每日一次节流：防"晋升↔掉回"震荡在同一天轰炸 Telegram。
    upgraded_old_keys = {u["key"] for u in upgraded}
    pop_by_key = {e["key"]: e for e in pop}
    demoted = []
    reviewed = 0
    for k in sorted(validated_before - upgraded_old_keys):
        e2 = pop_by_key.get(k)
        if e2 is not None and e2.get("status") == "validated":
            continue
        if any(r["key"] == k for r in retired):
            why_full = next(r["why"] for r in retired if r["key"] == k)
            why = f"退役移出: {why_full}"
        elif e2 is None:
            why = "被漏斗/生态位容量裁剪移出种群"
        else:
            why = f"掉回candidate: {demote_why.get(k, '重测/重审被拒后覆盖')}"
        demoted.append((k, why))
        if state.get("demote_notified", {}).get(k) == today_str():
            continue  # 同 key 当日已通知过（防震荡轰炸），但 demoted 计数仍进 digest
        opinion = None
        if reviewed < 1 and e2 is not None:  # 每轮最多 1 次 LLM 复盘，防拖慢主循环
            reviewed += 1
            opinion = _review_demotion(e2.get("spec") or {}, e2.get("metrics") or {}, why, cyc)
        op_text = ""
        if opinion:
            op_text = (f"\n定性: {opinion.get('nature')} — {opinion.get('diagnosis','')}"
                       f"\n教训: {opinion.get('lesson','')}")
        # 2026-09-13 对齐 D-049②：已验证策略掉回属"资金风险事件"，必须非静默推送
        # （此前误加 silent=True，与 DECISIONS §26 明文保留类矛盾）
        notify.send(f"📉 HK交易Agent 已验证策略掉回\n"
                    f"cycle {cyc} | {k[:100]}\n原因: {why[:200]}{op_text}")
        state.setdefault("demote_notified", {})[k] = today_str()
        _audit({"action": "demote", "cycle": cyc, "key": k, "why": why,
                "opinion": opinion, "code_version": CODE_VERSION})
        _record_opinion({"cycle": cyc, "kind": "demote", "key": k,
                         "family": _structure_family(e2.get("spec") or {})
                         if e2 is not None else "?",
                         "verdict": why, "opinion": opinion})
        # 意见回流①执行层：lesson 进 lessons.json（strategy prompt 的"进化经验"段直接消费）
        if opinion and opinion.get("lesson"):
            review_lessons.append(
                f"c{cyc} 掉回复盘[{opinion.get('nature','?')}] "
                f"{_structure_family(e2.get('spec') or {}) if e2 is not None else k[:40]}: "
                f"{opinion['lesson'][:200]}")
        # 意见回流②知识库：可泛化认识按 learn 条目同款 schema 落库（library.md 自动收录）
        kent = (opinion or {}).get("knowledge")
        if isinstance(kent, dict) and kent.get("name") and kent.get("idea"):
            try:
                entry_kb = {"name": kent["name"], "family": kent.get("family", "未分类"),
                            "idea": kent["idea"],
                            "market_state": kent.get("market_state", "未标注"),
                            "invalidation": kent.get("invalidation", "未标注"),
                            "params": [], "markets": ["crypto"],
                            "topic": "掉回复盘", "cycle": cyc,
                            "source": "demotion_review", "at": now_iso()}
                write_json_atomic(D_KNOWLEDGE_ENTRIES /
                                  f"c{cyc:03d}-掉回复盘-{slugify(kent['name'])}.json", entry_kb)
            except Exception:  # noqa: BLE001 —— 知识落库失败不影响主流程
                pass

    # ⑤ D-008 出线策略交付：所有已验证(晋升)策略补产出 BNK 策略包（非筛选/非进化机制）
    delivered, deliver_fail = deliver.backfill(pop)

    # ⑥ 经验教训
    lessons = read_json(D_EVOLUTION / "lessons.json", [])
    analysis = read_json(D_EVOLUTION / f"c{cyc:03d}-analysis.json", {})
    # ── D-066：先读 analyze 的来源标记，再决定哪些内容配当"经验" ──────────
    # analyze 的降级路径会写入一段**与真实结论无关的固定模板**
    # （`regime_notes[0]="(LLM 不可用)"`、`entry_optimization=["推进
    # factor_combo 权重邻域微调 (+-0.1) 与状态门控择优"]`）。
    # 实测该模板**连续 12 轮（c2816..c2827）写入同一句**，占 KEEP_LESSONS(60)
    # 的 20% 槽位，随后被 strategy.py(2 处) / self_improve.py[-8:] /
    # ceo_review.py[-8:] / template_breaker.py(2 处) 读回喂给 LLM
    # ⇒ 自我强化的无信息量闭环（系统把自己的硬编码模板当成"学到的东西"）。
    #
    # ⚠️ 刻意**只挡 entry_optimization**：state_observations 在降级路径下
    # 也是**数据算出来的**（`最佳: factor_combo@X 胜率.. 盈亏比..`），
    # 有真实信息量，一并挡掉会误伤证据。
    _a_meta = analysis.get("_meta") or {}
    _a_src = _a_meta.get("source", "unknown")
    ins = []
    for f in analysis.get("state_observations", [])[:2]:
        ins.append(f"c{cyc} 状态: {f}")
    if _a_src == "llm":
        for f in analysis.get("entry_optimization", [])[:2]:
            ins.append(f"c{cyc} 入场优化: {f}")
    else:
        # 不写占位教训（占槽位且无信息量），改为**记日志**留痕。
        # 原因已在 analyze 落盘的 _meta.fail_reason 里，这里只做交叉可观测。
        log.warning(
            "evolve: 跳过写入 c%s 入场优化经验（analyze 来源=%s，非 LLM 产出；"
            "其内容为固定模板，计入 lessons 只会挤占真实教训槽位）原因=%s",
            cyc, _a_src, str(_a_meta.get("fail_reason") or "-")[:120])
    if rejected:
        ins.append(f"c{cyc} 丢弃: {len(rejected)}个({'; '.join(rejected[:2])[:140]})")
    if held:
        # CEO 层未给出有效裁决 → 滞留不晋升。必须外显：静默滞留与静默放行同样危险，
        # 前者让系统"看起来在跑"却在空转，后者直接放进未审核产物（c1122 事故条款）。
        ins.append(f"c{cyc} 终审无有效裁决(滞留不晋升): {len(held)}个({'; '.join(held[:2])[:140]})")
    ins.extend(review_lessons)  # 审批层意见（掉回复盘/验收官拒绝）→ 执行层进化经验
    lessons.extend({"text": t} for t in ins)
    write_json_atomic(D_EVOLUTION / "lessons.json", lessons[-KEEP_LESSONS:])

    # ⑦ 2-Tier 广播中枢（Day 3 Module 4 规范：严格区分交付库正式入库与孵化池探索，披露 6 字段全景）
    niche_records = state.setdefault("niche_highest_fitness", {})

    # Tier 2: 【🏆 交付库·策略正式入库】（严格限定本轮终审认证出线策略）
    for e in newly_validated:
        nk = params.niche_key_of(e["spec"])
        f_curr = e.get("fitness", 0.0)
        m = e.get("metrics", {})
        # 诚实透传（Worker G 审计修复，2026-09-06）：验收官裁决缺失时传 None，
        # 由 notify.broadcast_production 如实标注"验收官裁决缺失——本轮未完成验收"；
        # 严禁伪造"[放行] 验收官放行"式文案（宁可广播缺席，不可伪造在场）。
        sup_verdict = e.get("supervisor_reason") or None
        notify.broadcast_production(
            strategy_target=e,
            metrics=m,
            supervisor_verdict=sup_verdict,
            cycle=cyc,
            directive="D-028 跨市场/全门禁认证出线 (Formal Promotion to Validated Pool)",
        )
        niche_records[nk] = f_curr

    # Tier 1: 【🧪 孵化池·新物种探索】（候选探索突破，生态位显著进化或首次突破）
    if not newly_validated:
        cands = [e for e in pop if e.get("status") != "validated"]
        # D-085：按**位置**取 `cands[:5]` 会在种群头部有偏时把唯一名额反复喂给同一标的。
        #   实测：种群 10 条 = BTCUSDT×8 + ETHUSDT×2（100% 5m），前 5 位全是 BTCUSDT，
        #   且 5 条全部满足下方过滤 ⇒ 叠加 `:475` 的 `break`（每轮只记 1 条），
        #   `niche_highest_fitness` 193 条**全部是 BTCUSDT**，非 BTC 生态位从未进过记忆。
        #   修法：**优先挑「该 (symbol, tf) 格尚未出现在记忆里」的候选**，无此类才回退原序。
        #   ⚠️ 实证边界：proposals 已覆盖多标的，但**留存种群**仍是 BTC/ETH ⇒
        #   本修法只保证「已留存的格」被公平记账，不能凭空造出非 BTC 种群。
        #   种群多样性另由 σ 偏置排名（未做，见 D-079/D-084 报告）负责。
        for c_entry in niche_fresh_first(cands, niche_records, 5):
            nk = params.niche_key_of(c_entry["spec"])
            f_curr = c_entry.get("fitness", 0.0)
            f_past = niche_records.get(nk, 0.0)
            m = c_entry.get("metrics", {})
            n_trades = int(m.get("trades", 0) or 0)
            # 强化过滤：必须有真实交易样本(N >= 10)且基本适应度有效(f_curr > 0.05)，杜绝0笔死尸策略触发新物种探索
            if n_trades < 10 or f_curr < 0.05:
                continue
            is_first = (nk not in niche_records)
            is_breakthrough = (f_curr >= f_past * 1.15 and f_curr > 0.1)
            if is_first or is_breakthrough:
                note_str = "首次突破新生态位" if is_first else f"生态位显著进化(+15%): Fitness {f_past:.2f} -> {f_curr:.2f}"
                notify.broadcast_incubation(
                    strategy_target=c_entry,
                    metrics=m,
                    supervisor_verdict="[孵化观测] 候选探索阶段，保持多样性繁育",
                    cycle=cyc,
                    note=note_str,
                )
                niche_records[nk] = f_curr
                break  # 避免单轮多条探索轰炸


    if state["last_notify_date"] != today_str():
        notify.heartbeat(f"cycle {cyc} | G{state['generation']} | 种群{state['population_size']} "
                         f"已验证{state['validated_count']} 累计检验{state.get('tested_count',0)}")
        state["last_notify_date"] = today_str()

    # ⑧ 更新各生态位休眠代数（D-009 濒危保护温室）
    dormancy = state.setdefault("niche_dormancy", {})
    active_niches = {params.niche_key_of(e["spec"]) for e in pop}
    for t in config.TEMPLATES:
        if t == "rotation":
            continue
        for sym in config.CRYPTO:
            for tf in ALLOWED_TFS:
                k = f"{t}@{sym}@{tf}"
                if k in active_niches:
                    dormancy[k] = 0
                else:
                    dormancy[k] = dormancy.get(k, 0) + 1

    # ⑨ 清理 + 下一跳
    _prune_dirs(D_BACKTESTS, KEEP_BACKTEST_CYCLES)
    _prune_dirs(D_STRATEGIES, KEEP_STRATEGY_CYCLES)
    # 2026-09-13 管理员指令补漏：文件型产物此前从未被清理（_prune_dirs 只删目录）
    # ⚠️ 2026-09-13 事故修复：此处曾写 `suffix=".json"`，而 evolve_pop._prune_files 的
    #    形参是 `pattern`（精确正则）。调用点与定义不匹配，异常抛在 run() 函数体顶层，
    #    导致 evolve 每轮必崩、cycle 永久停摆（护栏 tests/test_cross_module_call_binding.py）。
    #    模式须与 tests/test_cleanup_pruning.py 锁定的口径一致，防误删 council_*.json。
    from evolve_pop import _prune_files
    _prune_files(D_STRATEGIES, KEEP_STRATEGY_CYCLES, pattern=r"c\d+\.json")
    _prune_files(D_EVOLUTION, KEEP_ANALYSIS_CYCLES, pattern=r"c\d+-analysis\.json")
    from config import SELF_IMPROVE_EVERY
    if state["cycle"] % 10 == 0 or state.get("knowledge_count", 0) < 40:
        next_node = "learn"  # 每 10 轮定期吸收新交易概念扩展知识库
    elif state["cycle"] % SELF_IMPROVE_EVERY == 0:
        next_node = "self_improve"  # 每 5 轮自进化重构代码 (cycle 165, 175, 185...)
    elif state.get("last_audit_date") != today_str():
        next_node = "audit"  # D-004 supervisor 低频批量审计（每日一次）
    else:
        next_node = "strategy"
        try:
            import hypothesis_registry as _hr
            if _hr.needs_research_refresh():
                next_node = "learn"
                log.info("evolve: research refresh needed -> routing next_node='learn' (cycle=%s)", cyc)
        except Exception as _e:  # noqa: BLE001
            log.warning("hypothesis_registry.needs_research_refresh check failed (non-fatal): %s", _e)
    state["generation"] += 1
    state["cycle"] += 1
    state["errors"] = {}

    # 结构族停滞反馈（组合探索，D-003）：最近窗口内同结构反复被终审拒 → 明确提示换结构
    # 隔离已熔断模板（如 rsi_reversion）与滚动 24 周期以前的历史墓碑，保留底层全量账本
    #
    # D-064：本段原有**第二份判据副本**（except 分支里自建 banned/窗口/`_n >= 3` 过滤），
    # 与 notify.filter_active_stagnation 各写各的。notify 一改它就不改——这正是
    # "同一问题修好几次"的成因之一。现统一委托 `stats.active_stagnation`，
    # 异常时降级为**不发提示**（宁可少提示，绝不发一条可能失真的提示）。
    stuck_note = ""
    try:
        from notify import format_stagnation_banner
        stuck_note = format_stagnation_banner(
            state.get("structure_reject", {}),
            current_cycle=state.get("cycle", 0),
            rolling_window=24,
            limit=3,
        )
    except Exception as _fb_err:  # noqa: BLE001
        try:
            import stats as _stats
            _stuck = _stats.active_stagnation(state, limit=3)
            if _stuck:
                stuck_note = ("; 结构停滞⚠️"
                              + "、".join("%s×%d" % (f, n) for f, n in _stuck)
                              + "(同结构反复被拒,下轮换结构/组合,勿再调同一模板参数)")
        except Exception:
            log.debug("停滞提示降级为空（banner=%s / stats 均不可用）", _fb_err)


    # 结果归档（c1122 后建立）：把本轮结果写成自描述快照。
    # **不是交付通道**——不推送、不同步、不生成外部引擎入口，只落盘。
    # 需求由 archive.required_inputs() 从 registry.sig_args 机械推导，不含 LLM 判断。
    # 全程 try/except：归档失败绝不能影响主循环（宁可少一份快照，不可停摆）。
    _arch = ""
    try:
        import archive
        _r = archive.write_snapshot(pop, state)
        if _r.get("ok"):
            _c = _r.get("counts") or {}
            _arch = (f",归档{_c.get('total', 0)}条(已验证{_c.get('validated', 0)}"
                     f"/不可交付{_c.get('undeliverable', 0)})")
    except Exception as _e:  # noqa: BLE001
        log.warning("archive snapshot failed (non-fatal): %s", _e)

    # D-145 P2/P3: 同步假设注册表 + 合成已验证组合正交报告（独立 try/except，绝不阻断 evolve）
    try:
        import hypothesis_registry as _hr
        _hr.sync_cycle(state, pop, newly_validated, rejected)
    except Exception as _e:  # noqa: BLE001
        log.warning("hypothesis_registry.sync_cycle failed (non-fatal): %s", _e)

    try:
        import portfolio_engine as _pe
        _pe.evaluate_from_pop(pop, state)
    except Exception as _e:  # noqa: BLE001
        log.warning("portfolio_engine.evaluate_validated_portfolio failed (non-fatal): %s", _e)

    return {"node": "evolve", "next": next_node,
            "digest": (f"种群{len(pop)}/已验证{state['validated_count']}/退役{len(retired)}; "
                       f"本晋升{len(newly_validated)}个,掉回{len(demoted)}个,丢弃{len(rejected)}"
                       + (f",终审无裁决滞留{len(held)}个" if held else "") + "; "
                       f"在位版本升级{len(upgraded)}个(D-007); "
                       f"补测出场证据{n_exit_refresh}个,补对照指标{n_metric_refresh}个; "
                       f"漏斗保留{_keep_ratio(state):.0%}; "
                       f"出线打包{len(delivered)}个,失败{len(deliver_fail)}"
                       f"{_arch}"
                       f"{stuck_note}")}
