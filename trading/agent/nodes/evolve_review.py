"""evolve 裁决子系统（D-1 纯机械拆分，2026-09-13）。

内容：supervisor 三 CEO 闭门评审、裁决三态分类、CEO 清空执行与告警。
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
from evolve_gate import _factor_code_audit, _red_flag_gate, _factor_source_digest
from evolve_pop import _audit




def _ceo_purge_execute(spec, reason, actor="ceo"):
    """执行 CEO 的清空/隔离指令（交付前最后一道关的处置权）。

    权限边界（刻意收窄爆炸半径，避免一次 LLM 误判毁掉全部资产）：
      1. **候选本体**：命中 PURGE 即从种群摘出（可回滚，条目留在治理账本）；
      2. **机械确诊的因子**：只隔离 `signal_sandbox` 确定性扫描出前视的因子——
         这部分不依赖 LLM 判断，属于铁证；
      3. 不做全库清空、不删文件内容（只移动进隔离区）。
    引擎无法验证的"疑似"一律**不**清空，只记入治理账本等待人工复核。
    """
    out = {"candidate_purged": [], "factors_quarantined": [], "errors": []}
    try:
        import governance
    except Exception as e:  # noqa: BLE001
        out["errors"].append(f"governance 不可用: {e}")
        return out
    # ① 摘出候选本体
    try:
        key = population.key_of(spec) if spec else ""
        if key:
            res = governance.purge_strategies([key], f"CEO 终审清空判定：{reason}", actor)
            out["candidate_purged"] = [k.get("key") for k in res.get("kicked", [])]
    except Exception as e:  # noqa: BLE001
        out["errors"].append(f"purge_strategies 失败: {e}")
    # ② 隔离机械确诊前视的因子（确定性证据，不经 LLM）
    try:
        params = (spec or {}).get("params") or {}
        names = [str((f or {}).get("name") or "").split("@")[0]
                 for f in (params.get("factors") or [])]
        names = [n for n in names if n]
        if names:
            hits = governance.scan_lookahead_factors()
            confirmed = [n for n in names if n in hits]
            if confirmed:
                q = governance.quarantine_factors(
                    confirmed, f"CEO 终审清空判定：{reason}", actor)
                out["factors_quarantined"] = [m["name"] for m in q.get("moved", [])]
    except Exception as e:  # noqa: BLE001
        out["errors"].append(f"quarantine_factors 失败: {e}")
    return out


def _ceo_wants_purge(text):
    """从 CEO 裁决文本中识别清空/隔离指令。"""
    s = str(text or "").upper()
    return ("PURGE" in s) or ("清空" in s) or ("隔离该因子" in s)


def _log_ceo_warning(kind, spec, details):
    """把 CEO 机械否决写入 lessons.json，让否决理由回流下一轮生成 prompt。"""
    try:
        key = population.key_of(spec) if spec else "?"
    except Exception:  # noqa: BLE001
        key = "?"
    try:
        rec = read_json(D_EVOLUTION / "lessons.json", []) or []
        rec.append({"text": f"[CEO机械否决/{kind}] {key[:120]} :: {'；'.join(str(d) for d in details)[:220]}",
                    "at": now_iso()})
        write_json_atomic(D_EVOLUTION / "lessons.json", rec[-KEEP_LESSONS:])
    except Exception:  # noqa: BLE001
        pass


def _supervisor_review(spec, metrics, state=None, pop=None):
    """终审验收官（D-004 意图验收 + 董事会宪法否决权，2026-09-06 法证审计重写）。

    pop：调用方（evolve.run）持有的内存种群列表引用。2026-09-13 审计 P1-10 修复：
    CEO PURGE 原先只写 population.json，而 evolve.run 末尾的 population.save(pop)
    会用内存 pop 把被清空候选**确定性回写复活**——传入 pop 后，摘出动作同步作用于
    内存种群，处置与留痕一致。

    候选已通过全部机械安全轨（D-003 模板白名单/D-001 频次地板/OOS保持/置换/时间外推/
    成本敏感性/锁定集/参数孤岛），这些是"数据真实可信"底线。supervisor 在此之上持有
    董事会宪法（DECISIONS.md D-001/D-003/D-028/D-026）授权的**一票否决权**：
      - D-001/D-028 大数定律：年化频次不足 52 笔（VALIDATE_RULE["min_trades_per_year"]）的小样本伪夏普、低频死尸策略，
        无论账面夏普/胜率多漂亮，必须否决（旧版封口令曾使验收层对 7 笔/年僵尸失声，
        funding_rate_extreme_fade_v1 泄漏实证）；
      - D-003 多因子中台：单因子裸奔、伪多因子组合（因子无协同/无状态门控）必须否决；
      - D-026 非对称出场：微小止盈刷胜率、收益严重负偏态、净期望与胜率/赔率不自洽必须否决；
      - 数据完整性：前视/泄漏嫌疑、指标物理不可能仍是否决事由。
    反误杀结构保留：REJECT 必须引用违宪条款 + 具体数字；**非宪法问题**（风格取舍、
    相对排名、条件优势判断）拿不准 → ACCEPT——错误拒绝会永久烧掉锁定集测试（D-003 误杀）。
    机械安全轨结果仍须完整呈现给验收官，不得隐藏。
    """
    # ---- CEO 机械否决权（先于任何 LLM，确定性、不可被推理绕过）----
    # ① 因子源码级前视硬门：命中即否决，不进 LLM、不消耗锁定集预算
    _viol, _unreadable, _unknown = _factor_code_audit(spec)
    if _viol:
        _log_ceo_warning("factor_lookahead", spec, _viol)
        return False, (
            "【CEO 机械否决·前视硬门】候选因子源码含未来函数索引，已物理拒绝："
            + "；".join(_viol[:3])
            + "。引擎撮合为 sig[i]→open[i+1]，读取 i+k 数据等于开盘前已知未来价格，"
              "回测胜率/盈亏比不可信（c1122 事故条款）。"
        )
    # ①b 注册表有条目但源码不可读 = 不可信（防"隔离因子却留注册条目"或"删文件绕过扫描"）。
    #     注意只针对**注册表已知**的因子；未注册的占位名不在此否决（见 _factor_code_audit）。
    if _unreadable:
        _log_ceo_warning("factor_source_unavailable", spec, _unreadable)
        return False, (
            "【CEO 机械否决·源码不可得】以下已注册因子源码无法读取，按不可信处理："
            + "、".join(_unreadable[:4])
            + "。因子注册不是终审，源码可审计是放行的先决条件（c1122 事故条款）。"
        )
    # ② 极端指标硬门：红旗不再只是"建议"，必须 CEO 显式豁免才可放行
    _rf = _red_flag_gate(spec, metrics)
    if _rf:
        _log_ceo_warning("extreme_metric", spec, [_rf])
        return False, _rf

    try:
        import time
        import llm
        prompt = (
            "你是量化交易系统的终审验收官（Supervisor），对出线候选执行董事会宪法级意图验收"
            "（D-004），并持有《董事会决策宪章》(DECISIONS.md) 授权的一票否决权。\n\n"
            "该候选已通过全部机械安全轨（D-003 模板白名单、D-001 年化频次地板、OOS保持、\n"
            "置换检验、时间外推、成本敏感性、锁定集终测、参数孤岛对照），以下为机械层证据：\n\n"
            "【宪法一票否决清单——命中任何一条，必须 REJECT】：\n"
            f"1. D-001/D-028 大数定律与敏捷换手底线（年化 >= {int(float(VALIDATE_RULE.get('min_trades_per_year', 52)))} 笔，每周≥1笔）：\n"
            f"   - 若年化交易频次仅数笔至数十笔（如 < {int(float(VALIDATE_RULE.get('min_trades_per_year', 52)))} 笔/年），或全周期样本极少，\n"
            "     属于小样本伪夏普/低频死尸——无论夏普、胜率、盈亏比账面多漂亮，坚决 REJECT；\n"
            "   - 机械频次门依赖候选自带指标，若指标缺失或自相矛盾导致频次无法证实，同样 REJECT。\n"
            "2. D-003 多因子中台架构：单因子仅具弱预测性，严禁独立出线。\n"
            "   - 非因子组合架构、伪多因子（因子间无协同/无状态门控/纯参数微调换皮）必须 REJECT。\n"
            "3. D-026/D-001 非对称赔率与出场确定性：微小止盈（0.5%~1%）刷胜率、收益严重\n"
            "   负偏态、单笔灾难亏损风险、期望与胜率/赔率不自洽，必须 REJECT。\n"
            "4. 数据完整性红旗：前视/未来函数、成交计价异常、免手续费/零滑点依赖、\n"
            "   指标物理不可能或自相矛盾，必须 REJECT。\n"
            "   **源码级审查义务（c1122 事故新增）**：下方已附候选因子的真实源码，\n"
            "   你必须逐行核对是否存在读取 i+k（k>0）或写入 out[i+k] 的未来函数；\n"
            "   只看指标数字判断'有无前视嫌疑'已被证明是假阴性（c1007 案例），\n"
            "   源码里有未来索引 = 必须 REJECT，不因指标漂亮而放宽。\n\n"
            "【裁决纪律】：\n"
            "- 裁决 REJECT 时，必须引用具体宪法条款（D-001/D-003/D-026/D-028）+ 具体数字证据；\n"
            "- 机械安全轨证据如实呈现但不是否决依据本身——否决必须落在上述宪法事由上；\n"
            "- 非宪法问题（风格取舍、相对竞争位次、条件优势定性判断）拿不准 → ACCEPT：\n"
            "  错误拒绝会永久烧掉锁定集测试、误杀机械全过的候选，代价远大于漏网。\n"
            "  **注意**：上述「拿不准就 ACCEPT」只适用于非宪法问题。数据完整性（含前视）\n"
            "  属于宪法级事由，拿不准 → REJECT。\n\n"
            "【你的处置权（处置即生效，不只是建议）】：\n"
            "- 若你判定该候选数据存疑、或源码存在无法用机械门覆盖的可疑写法，\n"
            "  在裁决中额外写一行 `PURGE: <理由>`，系统将立即把该候选从种群摘出，\n"
            "  并隔离经确定性扫描确诊含前视的因子（全部处置写入治理账本，可回滚）。\n"
            "- 你有权要求更多证据：若证据不足以判断，直接 REJECT 并写明缺什么，\n"
            "  不要在没有源码证据的情况下给出 ACCEPT。\n\n"
            f"策略Spec: {spec}\n"
            f"指标: 年化频次={metrics.get('trades_per_year_1y', metrics.get('trades_per_year'))}单/年 "
            f"总交易={metrics.get('trades')}笔 盈亏比={metrics.get('profit_factor')} "
            f"胜率={(metrics.get('win_rate') or 0):.0%} 夏普={metrics.get('sharpe')} "
            f"OOS_Sharpe={metrics.get('oos_sharpe')} 回撤={(metrics.get('max_drawdown') or 0):.0%} "
            f"置换p={metrics.get('perm_p')} 时间外推盈利段占比={metrics.get('wf_pos_ratio')}\n\n"
            f"【候选因子真实源码（逐行审计义务）】:\n{_factor_source_digest(spec)}\n\n"
            "输出格式：**第一行必须是唯一裁决词 ACCEPT 或 REJECT**（仅此一词），\n"
            "后面任意多行可以写推理；若推理较长，请在**最后一行**再次给出裁决词。\n"
            "REJECT 必须引用违宪条款与具体数字；非宪法问题拿不准 → ACCEPT。"
        )
        # 检查是否满足闭门会议条件（防滥用四重硬门禁：结构停滞>=5 且 冷却>=6周期 且 未超每日2次 且 主席预审准入）
        #
        # D-064：原实现 `stag_count = max(全台账 count)`，**把已墓碑/超窗口的历史族群
        # 也算进去**。实测后果：一条 count=108 的墓碑家族让 `stag_count` 恒为 108，
        # 闭门会议门禁被一行死数据永久满足（门禁形同虚设）；同时 427 条、跨度 2000 轮的
        # 原始台账被整包塞进 council 的 LLM 上下文。
        # 现改为：门禁只认**近窗口活跃**停滞（委托 stats，与告警面/日报面同源），
        # 并把全量台账裁剪成"活跃摘要 + 墓碑背景"再入上下文。
        st_reject = (state.get("structure_reject") if state else {}) or {}
        stag_count = 0
        _active = []
        try:
            import stats as _stats
            _active = _stats.active_stagnation(state, limit=8)
        except Exception:  # noqa: BLE001
            _active = []
        for _fam, _n in _active:
            if int(_n) > stag_count:
                stag_count = int(_n)
        if not _active:
            # 降级路径：stats 不可用时**不发门禁信号**（宁可不开会，不可拿死数据开会）
            log.info("D-064 停滞门禁：stats 不可用或近窗口无活跃停滞，"
                     "闭门会议不因停滞自动触发（历史累计不计入门禁）")
        _stagnation_ctx = {
            "active_24h": [{"family": f, "rejected_times": n} for f, n in _active],
            "active_max": stag_count,
            "tombstoned_history_count": int(sum(
                1 for _v in st_reject.values()
                if isinstance(_v, dict) and _v.get("archived") is True)),
            "ledger_total_families": len(st_reject),
            "_口径": ("active_24h=近24轮仍在被拒（真实当前病灶，门禁依据）；"
                      "tombstoned/ledger=历史累计，已封存，**不参与门禁**，仅供参考"),
        }

        cyc_curr = state.get("cycle", 0) if state else 0
        last_council_cyc = state.get("last_council_cycle", 0) if state else 0
        cooldown_ok = (cyc_curr - last_council_cyc) >= getattr(config, "COUNCIL_COOLDOWN_CYCLES", 6)
        c_budget_key = f"council_count_{time.strftime('%Y%m%d')}"
        daily_count = state.get(c_budget_key, 0) if state else 0
        budget_ok = daily_count < getattr(config, "COUNCIL_DAILY_BUDGET", 2)

        use_council = (
            getattr(config, "COUNCIL_ENABLED", True)
            and (stag_count >= getattr(config, "COUNCIL_STAGNATION_THRESHOLD", 5))
            and cooldown_ok
            and budget_ok
        )

        if use_council:
            # 由 Lead CEO 预审自主评估，绝不机械强开
            import council
            council_res = council.chat_council(
                topic=f"候选终审意图验收与结构停滞破局(当前最高停滞代数={stag_count})",
                context_data={
                    "cycle": cyc_curr,
                    "spec": spec,
                    "metrics": metrics,
                    "stagnation_count": stag_count,
                    "structure_stagnation": _stagnation_ctx,
                },
                force_council=False,
                max_tokens=1500
            )
            if council_res.get("council_convened"):
                if state is not None:
                    state["last_council_cycle"] = cyc_curr
                    state[c_budget_key] = daily_count + 1
                v_str = str(council_res.get("verdict", "")).upper()
                summary = council_res.get("summary", "")
                # 若闭门委员会下达了强制命令，落库 ceo_orders.json
                final_ruling = council_res.get("final_ruling") or {}
                orders = final_ruling.get("ceo_orders")
                if orders and isinstance(orders, list):
                    try:
                        from nodes.audit import _save_ceo_orders
                        _save_ceo_orders({"cycle": state.get("cycle") if state else 0}, [{"task": str(o), "priority": "high"} for o in orders])
                    except Exception:
                        pass
                # 闭门会议裁决：明确否决 → False；明确放行 → True；
                # 其余（无有效裁决词）→ None（惰性，不构成批准）。
                if "REJECT" in v_str or "拒绝" in v_str or "否决" in v_str:
                    _log_ceo_warning("council_reject", spec, [summary[:200]])
                    return False, f"[三CEO闭门会议:{v_str}] {summary}"[:1200]
                if "ACCEPT" in v_str or "接受" in v_str or "PIVOT" in v_str:
                    return True, f"[三CEO闭门会议:{v_str}] {summary}"[:1200]
                return None, f"[三CEO闭门会议无有效裁决:{v_str}] {summary}"[:1200]

        out = llm.chat([{"role": "user", "content": prompt}], max_tokens=1200,
                       tier="supervisor", reasoning="brief")
        verdict, reason, evidence = _classify_verdict(out)
        if verdict is False:
            # 明确否决
            if _ceo_wants_purge(out):
                purge = _ceo_purge_execute(spec, reason or "CEO 裁决含 PURGE", "ceo")
                # 2026-09-13 审计 P1-10：同步从内存种群摘出，防止 evolve.run 末尾
                # population.save(pop) 把被清空候选确定性回写复活
                if pop is not None:
                    purged = set(purge.get("candidate_purged") or [])
                    purged.add(population.key_of(spec) if spec else "")
                    pop[:] = [e for e in pop if e.get("key") not in purged]
                reason = (reason or "") + f"｜已执行清空: {purge}"
            return False, (reason or (out or "").strip())[:1200]
        if verdict is True:
            # 放行裁决：证据是**期望**但不是路障。
            # 权衡记录（2026-09-11）：治理研究主张"空证据裁决 = 畸形 = fail-closed"，
            # 但那条建议的前提是"LLM 判定器是权威"。本系统里**代码级安全权威是确定性层**
            # （前视静态扫描 + 源码可得性硬门 + 极端指标硬门，全部先于此处执行），
            # LLM 只是第二把钥匙。若因缺少 `EVIDENCE:` 标记就把 ACCEPT 降级为无裁决，
            # 一次格式疏漏会让全系统晋升停摆（正是研究里同时警示的 fail-closed
            # 可用性失败模式），而它并不能换来任何代码级安全增益。
            # 因此：无证据 ACCEPT 予以接受，但**必须留痕**（可观测、可事后按模型收紧），
            # 而不是静默通过。
            if not evidence:
                _log_ceo_warning("verdict_without_evidence", spec, [(out or "")[:200]])
            return True, (out or "").strip()[:1200]
        # NO_VERDICT：裁决词缺失/被截断/基础设施不可用 → 惰性，不批准也不否决
        return None, (reason or (out or "").strip())[:1200]
    except Exception as e:  # noqa: BLE001 —— 异常不再等于通过（原为 fail-open）
        # c1122 事故：此处原为 `return True, "(supervisor不可用,按机械验证通过)"`（fail-open），
        # 让未经任何验收的候选静默晋升。现返回 None（无裁决）：既不批准，也不因
        # 基础设施抖动误杀候选——由调用方决定"滞留不晋升"。
        _log_ceo_warning("supervisor_exception", spec, [f"{type(e).__name__}: {e}"])
        return None, f"(终审不可用 {type(e).__name__}: {e})"


def _parse_verdict(out):
    """兼容契约：返回**裸布尔**（tests/test_red_team_full_code_adversarial.py 依赖此契约）。

    True  = 明确 ACCEPT（首行裁决词，或全文最后出现的裁决词）
    False = 明确 REJECT，**或无法判定**（fail-closed：没有有效裁决词一律不视为通过）

    「最后出现的裁决词优先」保持不变：长推理常以结论收尾，且必须服从
    "先 ACCEPT ... 最终结论 REJECT" 这类对抗样本。
    三态判定（区分"否决"与"无裁决"）请用 _classify_verdict。
    """
    verdict, _reason, _evidence = _classify_verdict(out)
    return verdict is True


def _classify_verdict(out):
    """三态裁决分类（内部用）：返回 (verdict, reason, evidence)。

      - verdict is False  → 明确 REJECT
      - verdict is True   → 明确 ACCEPT
      - verdict is None   → NO_VERDICT（裁决词缺失/被截断/不可判定）——惰性，不构成批准

    设计依据（2026-09-11 治理研究）：
      1. **三态而非二态**：把"检查器说了不"与"检查器没回答"区分开。原实现把后者
         编码成批准，使每次 API 抖动都等价于"闸门消失"——连续自演化下逃逸近乎必然。
      2. **无证据的放行视为不合格**：放行裁决须附行级证据（引用具体代码行/数字），
         空证据 = 畸形输出（由调用方落 None）。
    """
    import re
    s = (out or "").strip()
    if not s:
        return None, "(裁决为空)", []
    # 明确拒绝的历史 fail-open 痕迹：这些串是"系统自己在说话"，不是裁决。
    # 若把它们当裁决解析，就等于让 bug 的产物反向充当批准证据（本回归测试实测抓到过：
    # "(supervisor不可用,按机械验证通过)" 里的"通过"曾被误判为 ACCEPT）。
    _LEGACY_SILENT = ("supervisor不可用", "验收官不可用", "按机械验证通过", "默认放行")
    if any(k in s for k in _LEGACY_SILENT):
        return None, f"(识别为历史静默放行痕迹，非有效裁决；前60字={s[:60]!r})", []
    # 正向裁决词只保留无歧义的 ACCEPT/接受。
    # 刻意不收 "通过"/"放行"：它们在本仓库的历史文本里大量出现在**描述性/被动**语境
    # （"按机械验证通过"、"默认放行"），作为正向信号会制造假批准。
    neg = ("REJECT", "拒绝", "否决", "驳回")
    pos = ("ACCEPT", "接受")
    first = s.splitlines()[0].strip().upper()
    marks = re.findall(r"(REJECT|ACCEPT|拒绝|接受|放行|否决|驳回|通过)", s.upper())
    if not marks:
        return None, f"(裁决词缺失，无有效裁决；前40字={s[:40]!r})", []
    # 首行为规范裁决词优先；否则取全文最后出现的裁决词（长推理通常以结论收尾）
    if first.startswith("REJECT"):
        verdict = False
    elif first.startswith("ACCEPT"):
        verdict = True
    else:
        last = marks[-1]
        if last in neg:
            verdict = False
        elif last in pos:
            verdict = True
        else:
            # 末裁决词是 "通过"/"放行" 这类歧义词 → 不可判定，落 NO_VERDICT
            verdict = None

    # 行级证据提取：要求引用具体行号/代码片段/数字，用于判定裁决是否"落地"
    evidence = []
    for m in re.finditer(r"(?:^|\n)\s*(?:EVIDENCE|证据)\s*[:：]\s*(.+)", s):
        evidence.append(m.group(1).strip()[:300])
    if not evidence:
        # 兼容：正文中出现的 `xxx[i+1]` 式子或行号引用也计为证据痕迹
        for m in re.finditer(r"(`[^`]{3,60}`|\bline\s*\d+\b|第\s*\d+\s*行)", s):
            evidence.append(m.group(1))
        evidence = evidence[:5]

    if verdict is False:
        return False, s[:1200], evidence
    if verdict is True:
        return True, s[:1200], evidence
    return None, f"(裁决词存在但不可判定；前60字={s[:60]!r})", evidence
