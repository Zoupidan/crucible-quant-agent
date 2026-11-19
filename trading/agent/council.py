"""三 CEO 闭门对抗评议委员会（Council）核心模块。

纯 Python 3.11 标准库实现，零第三方依赖 (Rule D-006)。
由主席 CEO (deepseek-v4-pro)、战略挑战官 (kimi-k3)、风控合规官 (glm-5.3) 组成，
专门用于结构停滞代数 >= 5 时打破死锁、跨家族调兵破局与红线合规防守。

UPGRADE v5.0 §2.4.2：四席 prompt 头部统一注入终审门 Top-5 真实死因（`_gate_death_header`，
口径委托 stats）；来源读不到时显式披露而非渲染成"没有拒绝"，且不阻断会议。
"""

import json
import logging
import os
from typing import Any, Dict

import config
import llm

log = logging.getLogger("council")


# ---------------------------------------------------------------------------
# B-5 修复（2026-09-13）：对抗席必须**异源**。
# 旧问题：三 CEO 席位在 commandcode 画像下全为 deepseek/deepseek-v4.1-flash，
# 即"闭门对抗"实为同一模型自问自答，对抗性名存实亡。
# 现：主席/合规取同供应商 v4.1-flash / v4-flash（已相异），挑战官进一步升级为
# **跨供应商**的 DeepSeek 官方 deepseek-reasoner（独立端点 + 独立密钥），
# 确保"破局/证伪"席与被审席在权重与供应商上均不同源。
# 实证（2026-09-13 服务器实测）：api.deepseek.com 的 deepseek-chat / deepseek-reasoner 均可达。
# ---------------------------------------------------------------------------
_SECONDARY = None  # 惰性解析缓存：None=未解析，False=无第二供应商，否则 (url,key,model)


def _secondary_seat():
    """跨供应商第二席（挑战官）——惰性解析，主链已同源时自动失活。

    2026-09-21 统一：地址 / 模型 / 凭证变量名一律取自 `config.LLM_COUNCIL_SECONDARY`，
    此处**不得**再内联 url 或模型名。原实现直接硬编码 `api.deepseek.com`，构成
    config 之外的第二个真源（`grep -rn "https?://" agent/*.py` 可复现）。
    """
    global _SECONDARY
    if _SECONDARY is None:
        _SECONDARY = False
        try:
            cfg = getattr(config, "LLM_COUNCIL_SECONDARY", None) or {}
            skip = cfg.get("skip_when_provider")
            if cfg and (not skip or getattr(config, "ACTIVE_PROVIDER", "") != skip):
                key = os.environ.get(cfg.get("key_env", ""), "")
                if key:
                    _SECONDARY = (cfg.get("url", ""), key, cfg.get("model", ""))
        except Exception:  # noqa: BLE001
            _SECONDARY = False
    return _SECONDARY or None


def _resolve_cycle(context_data) -> int:
    """解析本次闭门会议所属的**真实轮次**（D-046④，董事会 2026-09-12 授权）。

    实测问题：`evolution/council_memos_raw.json` 里 20/20 条 memo 的 cycle 全为 0 ——
    因为调用方传入的 `context_data` 多数不含 "cycle" 键，旧实现在此静默落 0，
    导致 20 次闭门会议的治理裁决**无法按轮次审计、无法与种群/门禁事件对齐**。

    优先级：`context_data["cycle"]` → 运行态 `state.json::cycle` → 0。
    取不到真值也不能让会议记录失败（返回 0 并留痕由调用方负责）。
    """
    cyc = 0
    if isinstance(context_data, dict):
        try:
            cyc = int(context_data.get("cycle") or 0)
        except (TypeError, ValueError):
            cyc = 0
    if not cyc:
        try:
            import state as _state_mod
            cyc = int((_state_mod.load() or {}).get("cycle") or 0)
        except Exception:  # noqa: BLE001 —— 取不到轮次不能让会议记录失败
            cyc = 0
    return cyc


def _gate_death_header(context_data) -> str:
    """总裁办数据锚定（UPGRADE v5.0 §2.4.2）：终审门 Top-5 死因 → 四份 prompt 头部。

    为什么：董事会过去只拿到 `context_data`（生产调用方 evolve_review 刻意不传原始
    台账，D-064），于是"候选究竟为什么被终审否决"在辩论现场**不可见**，裁决只能靠
    LLM 想象拒因。现把真实死因摆到主席/破局官/合规官/仲裁四份 prompt 的最前面。

    口径全部委托 stats（铁律 #10：观测判据只能有一份实现，消费端只许调用）：
      · `stats.final_gate_rejections` —— 近 ROLLING_WINDOW 轮**活跃**终审拒因（排除墓碑）
      · `stats.active_stagnation`     —— 近窗口活跃结构停滞（同一台账的另一口径）
    本函数只做**渲染 + 按 why 原文聚合 Top-5**，不自建过滤/分桶判据
    （`stats._bucket_reason` 属 control 对照口径，语义不同，刻意不复用）。

    D-117：「窗口内没有拒因」与「拒因读不到」必须分开说。任一来源不可读 ⇒ 头部显式写
    `门禁死因统计不可读：<原因>`，但**绝不 fail-closed**：董事会照开，只是数据锚缺失。
    """
    problems: list = []
    try:
        st: Dict[str, Any] = {}
        state_ok = False
        try:
            import state as _state_mod
            loaded = _state_mod.load()
            if isinstance(loaded, dict):
                st, state_ok = loaded, True
            else:
                problems.append(f"state.load() 返回 {type(loaded).__name__}（非 dict）")
        except Exception as e:  # noqa: BLE001
            problems.append(f"运行态不可读（source=state.load）：{type(e).__name__}: {e}")

        # 调用方显式带来的台账优先（当前生产调用方不带，故走上面的运行态）
        ctx_sr = context_data.get("structure_reject") if isinstance(context_data, dict) else None
        if isinstance(ctx_sr, dict):
            st = dict(st)
            st["structure_reject"] = ctx_sr
            if context_data.get("cycle"):
                st["cycle"] = context_data["cycle"]
        if not state_ok and not isinstance(ctx_sr, dict):
            problems.append("structure_reject 台账无来源（context_data 未带、运行态读不到）")

        _stats = None
        try:
            import stats as _stats_mod
            _stats = _stats_mod
        except Exception as e:  # noqa: BLE001
            problems.append(f"stats 不可导入（观测口径单一真源缺失）：{type(e).__name__}: {e}")

        gate, active = None, None
        if _stats is not None:
            try:
                # limit 放宽只为聚合出 Top-5；活跃/墓碑/窗口过滤仍由 stats 判定
                gate = _stats.final_gate_rejections(st, limit=40)
            except Exception as e:  # noqa: BLE001
                problems.append(f"stats.final_gate_rejections 失败：{type(e).__name__}: {e}")
            try:
                active = _stats.active_stagnation(st, limit=5)
            except Exception as e:  # noqa: BLE001
                problems.append(f"stats.active_stagnation 失败：{type(e).__name__}: {e}")

        # 按 why **原文**聚合（不做语义分桶 ⇒ 不产生第二份判据）
        agg: Dict[str, Any] = {}
        for r in gate or []:
            why = str((r or {}).get("why") or "").strip()
            if not why:
                continue
            a = agg.setdefault(why, {"n": 0, "fams": 0, "ago": None, "fam": ""})
            a["n"] += int(r.get("count_alltime") or 0)
            a["fams"] += 1
            ago = r.get("cycles_ago")
            if isinstance(ago, int) and (a["ago"] is None or ago < a["ago"]):
                a["ago"] = ago
            if not a["fam"]:
                a["fam"] = str(r.get("family") or "")
        top = sorted(agg.items(), key=lambda kv: -kv[1]["n"])[:5]

        window = int(getattr(_stats, "ROLLING_WINDOW", 24) or 24)
        ledger_n = len(st.get("structure_reject") or {})
        cyc = int(st.get("cycle") or 0)
        rag = st.get("rejected_at_gate")
        hits = None
        if isinstance(rag, dict) and cyc:
            try:
                hits = sum(1 for v in rag.values() if int(v or 0) == cyc)
            except (TypeError, ValueError):
                hits = None

        lines = [f"【门禁死因锚定｜终审 evolve_gate｜近 {window} 轮活跃口径｜判据委托 stats】"]
        if problems:
            lines.append("门禁死因统计不可读：" + "；".join(problems))
        if top:
            lines.append(f"Top-{len(top)} 死因（按累计拒绝次数排序，拒因为台账原文）：")
            for i, (why, a) in enumerate(top, 1):
                ago = "本轮" if a["ago"] == 0 else (f"{a['ago']} 轮前" if a["ago"] is not None else "轮次未知")
                lines.append(f"{i}. 「{why}」｜累计拒绝 {a['n']} 次｜涉及 {a['fams']} 个结构族"
                             f"｜最近 {ago}｜例：{a['fam']}")
        elif gate is not None:
            lines.append(f"近 {window} 轮无活跃终审拒因（台账共 {ledger_n} 族；已封存/超窗/"
                         "无有效 last_cyc 的条目被 stats 活跃口径排除）。"
                         "这是「窗口内没有」，**不是**「历史上没被拒过」，也不是「读不到」。")
        if active:
            lines.append("活跃结构停滞（stats.active_stagnation）："
                         + "、".join(f"{f}×{n}" for f, n in active))
        elif active is not None:
            lines.append(f"近 {window} 轮无活跃结构停滞（stats 口径，非历史累计）。")
        if hits is not None:
            lines.append(f"本轮终审拦截 {hits} 条（state.rejected_at_gate 中 cycle=={cyc}；"
                         "该台账只记候选指纹与轮次，不含拒因原文）。")
        elif isinstance(rag, dict):
            lines.append("本轮终审拦截条数不可算（cycle 未知或 rejected_at_gate 值非轮次）。")
        else:
            lines.append("本轮终审拦截条数读不到（state.rejected_at_gate 缺失）。")
        lines.append("裁决纪律：ACCEPT/PIVOT 必须直接回应上述死因；不得推荐与 Top-5 死因同族"
                     "或撞同一判据的结构，除非给出针对该死因的新证据。")
        hdr = "\n".join(lines) + "\n\n"
        if problems:
            log.warning("COUNCIL_GATE_ANCHOR_DEGRADED top=%d problems=%s", len(top), problems)
        else:
            log.info("COUNCIL_GATE_ANCHOR top=%d ledger_families=%d chars=%d",
                     len(top), ledger_n, len(hdr))
        return hdr
    except Exception as e:  # noqa: BLE001 —— 数据锚缺失不得杀掉董事会（不 fail-closed）
        log.warning("COUNCIL_GATE_ANCHOR_FAIL: %s: %s", type(e).__name__, e)
        return f"【门禁死因统计不可读：{type(e).__name__}: {e}】\n\n"


def chat_council(topic: str, context_data: dict, force_council: bool = False, max_tokens: int = 3500) -> dict:
    """三 CEO 闭门对抗评议委员会（Council）。

    1. 主席 CEO (deepseek-v4-pro / deepseek-v4.1) 先评估是否需要开会。若无需开会且未强制，直接给出独立终审结论。
    2. 若需开会或强制（如结构停滞 >= 5 或边缘候选）：
       - 战略挑战官提供尖锐批驳与跨界破局路线；
       - 风控合规官从宪法硬线、过拟合、数据窥探角度做红队防守；
       - 主席 CEO 综合两方意见做最终仲裁，下达大白话决策备忘录与指令。
    3. 异常自愈：辅审模型不可用时不阻塞，主席独裁降级兜底。
    4. v5.0 §2.4.2：四份 prompt 头部统一注入 `_gate_death_header` 的真实终审死因锚
       （零额外 LLM 调用；读不到时显式披露，不 fail-closed）。
    """
    lead_model = getattr(config, "ARK_MODEL_SUPERVISOR", "deepseek-v4-pro")
    challenger_model = getattr(config, "ARK_MODEL_CHALLENGER", lead_model)
    compliance_model = getattr(config, "ARK_MODEL_COMPLIANCE", lead_model)
    # 数据锚只算一次，四席共用同一份事实（避免各席看到不同口径）
    death_header = _gate_death_header(context_data)

    # 步骤 1: 征询主席 CEO 是否召开闭门评议
    lead_pre_prompt = (
        death_header
        + "你是量化系统最高裁决席（Lead CEO）。\n"
        f"议题: {topic}\n"
        f"数据上下文:\n{json.dumps(context_data, ensure_ascii=False, indent=1)}\n\n"
        "请评估：当前决策是否属于疑难死锁（如多次同结构被拒）、边缘临界候选、或需多角度辩论的复杂决策？\n"
        "若不需要委员会，请直接给出裁决；若需要，请抛出争议焦点供闭门委员辩论。\n\n"
        "只输出一个 JSON: {\n"
        '  "need_council": true或false,\n'
        '  "reason": "简述理由",\n'
        '  "verdict": "ACCEPT|REJECT|PIVOT",\n'
        '  "debate_prompt": "如果开会，抛出的核心争议焦点",\n'
        '  "summary": "若不开会的直接结论或裁决理由"\n'
        "}"
    )

    lead_eval = {}
    try:
        raw_eval = llm._chat_ark([{"role": "user", "content": lead_pre_prompt}],
                                 max_tokens=max_tokens, temperature=0.2, model=lead_model,
                                 # D-065：显式角色，使 ARK_TIMEOUT_COUNCIL 由死常量变真源
                                 role="council")
        lead_eval = llm.extract_json(raw_eval)
    except Exception as e:
        log.warning("COUNCIL_LEAD_PRE_FAIL (%s): %s", lead_model, e)
        try:
            lead_eval = llm.chat_json([{"role": "user", "content": lead_pre_prompt}],
                                      max_tokens=max_tokens, tier="supervisor")
        except Exception as e2:
            log.warning("COUNCIL_LEAD_FALLBACK_FAIL: %s", e2)
            return {
                "council_convened": False,
                "verdict": "ACCEPT",
                "summary": "(CEO评估异常，安全兜底)",
                "error": str(e2)
            }

    need_council = force_council or bool(lead_eval.get("need_council"))
    if not need_council:
        return {
            "council_convened": False,
            "lead_model": lead_model,
            "verdict": lead_eval.get("verdict", "ACCEPT"),
            "reason": lead_eval.get("reason", "主席独立裁决，无需召开闭门委员会"),
            "summary": lead_eval.get("summary", ""),
            "lead_eval": lead_eval
        }

    # 步骤 2: 召开闭门委员会
    debate_focus = lead_eval.get("debate_prompt") or topic
    log.info("COUNCIL_CONVENED topic=%s focus=%s", topic, debate_focus[:60])

    # 2.1 破局挑战官 (Kimi) 发言
    challenger_prompt = (
        death_header
        + "你是量化闭门委员会的【战略破局挑战官】。\n"
        "你的职责是打破思维定势，反对在已停滞结构上微调参数，倡导跨家族正交突破与反脆弱性。\n"
        f"议题: {topic}\n"
        f"主席抛出的争议焦点: {debate_focus}\n"
        f"背景数据:\n{json.dumps(context_data, ensure_ascii=False, indent=1)}\n\n"
        "只输出一个 JSON: {\n"
        '  "critique": "尖锐指出当前方案/停滞结构的致命死穴",\n'
        '  "breakout_direction": "给出跳出局部的全新因子家族与组合思路",\n'
        '  "recommended_families": ["建议尝试的1-3个正交因子家族"]\n'
        "}"
    )
    challenger_out = {}
    challenger_used = challenger_model
    _sec = _secondary_seat()
    try:
        if _sec:  # B-5：优先走跨供应商的第二源，保证与主席不同源
            _url, _key, _m = _sec
            raw_c, _ = llm._post_to(
                _url, _key, _m,
                [{"role": "user", "content": challenger_prompt}],
                max_tokens, 0.3)
            challenger_used = f"{_m}(跨供应商)"
        else:
            raw_c = llm._chat_ark([{"role": "user", "content": challenger_prompt}],
                                  max_tokens=max_tokens, temperature=0.3,
                                  model=challenger_model, role="council")
        challenger_out = llm.extract_json(raw_c)
    except Exception as e:
        log.warning("COUNCIL_CHALLENGER_FAIL (%s): %s", challenger_used, e)
        challenger_out = {"critique": "破局官暂时缺席", "breakout_direction": "无", "recommended_families": []}

    # 2.2 风控合规官 (GLM) 发言
    compliance_prompt = (
        death_header
        + "你是量化闭门委员会的【宪法与风控合规官】。\n"
        "你的职责是严格坚守大数定律、D-001年化频次底线、防过拟合、防数据窥探、防小样本伪夏普陷阱。\n"
        f"议题: {topic}\n"
        f"争议焦点: {debate_focus}\n"
        f"破局官建议: {challenger_out.get('breakout_direction', '常规')}\n"
        f"背景数据:\n{json.dumps(context_data, ensure_ascii=False, indent=1)}\n\n"
        "只输出一个 JSON: {\n"
        '  "risk_flags": ["指出的潜在过拟合、数据窥探或样本量不足隐患"],\n'
        '  "redlines": ["必须坚守的硬门禁与拒绝条件"],\n'
        '  "verdict_recommendation": "ACCEPT|REJECT|PIVOT"\n'
        "}"
    )
    compliance_out = {}
    compliance_used = compliance_model
    _sec_c = _secondary_seat()
    try:
        if _sec_c:  # B-5 残余：合规官同样走跨供应商第二源，与主席/挑战官异源制衡
            _url_c, _key_c, _m_c = _sec_c
            _comp_m = (getattr(config, "LLM_COUNCIL_SECONDARY", None) or {}).get("compliance_model") or _m_c
            raw_comp, _ = llm._post_to(
                _url_c, _key_c, _comp_m,
                [{"role": "user", "content": compliance_prompt}],
                max_tokens, 0.2)
            compliance_used = _comp_m + "(跨供应商)"
        else:
            raw_comp = llm._chat_ark([{"role": "user", "content": compliance_prompt}],
                                     max_tokens=max_tokens, temperature=0.2,
                                     model=compliance_model, role="council")
        compliance_out = llm.extract_json(raw_comp)
    except Exception as e:
        log.warning("COUNCIL_COMPLIANCE_FAIL (%s): %s", compliance_used, e)
        compliance_out = {"risk_flags": [], "redlines": [], "verdict_recommendation": "ACCEPT"}

    # 2.3 主席 CEO 综合辩论做最终仲裁备忘录
    final_prompt = (
        death_header
        + "你是量化闭门委员会主席（Lead CEO）。\n"
        f"议题: {topic}\n"
        f"争议焦点: {debate_focus}\n\n"
        f"【破局挑战官发言 ({challenger_used})】\n{json.dumps(challenger_out, ensure_ascii=False, indent=1)}\n\n"
        f"【风控合规官发言 ({compliance_used})】\n{json.dumps(compliance_out, ensure_ascii=False, indent=1)}\n\n"
        "请权衡两方论据，做出最终闭门仲裁。\n"
        "要求：全部用通俗生动的大白话、条理清晰、命令明确，坚决杜绝在已证明无效的局部继续空转！\n\n"
        "只输出一个 JSON: {\n"
        '  "verdict": "ACCEPT|REJECT|PIVOT",\n'
        '  "consensus_summary": "通俗大白话总结三方博弈结论",\n'
        '  "ceo_orders": ["给下一轮策略/搜索总监的具体强制命令"],\n'
        '  "forbidden_structures": ["严禁下一轮继续微调的停滞结构或因子"],\n'
        '  "target_factors": ["钦定下一轮必须引入的新因子或正交方向"]\n'
        "}"
    )
    final_ruling = {}
    try:
        raw_f = llm._chat_ark([{"role": "user", "content": final_prompt}],
                              max_tokens=max_tokens, temperature=0.2, model=lead_model,
                              role="council")
        final_ruling = llm.extract_json(raw_f)
    except Exception as e:
        log.warning("COUNCIL_FINAL_FAIL (%s): %s", lead_model, e)
        final_ruling = {
            "verdict": lead_eval.get("verdict", "ACCEPT"),
            "consensus_summary": "主席采纳综合折中方案",
            "ceo_orders": [],
            "forbidden_structures": [],
            "target_factors": challenger_out.get("recommended_families", [])
        }

    res = {
        "council_convened": True,
        "lead_model": lead_model,
        "challenger_model": challenger_used,
        "compliance_model": compliance_used,
        "topic": topic,
        "debate_focus": debate_focus,
        "challenger_memo": challenger_out,
        "compliance_memo": compliance_out,
        "final_ruling": final_ruling,
        "verdict": final_ruling.get("verdict", "ACCEPT"),
        "summary": final_ruling.get("consensus_summary", "")
    }
    try:
        import council_distill
        # D-046④：memo 必须记录**真实 cycle**（旧实现静默落 0，实测 20/20 条全为 0）
        cyc = _resolve_cycle(context_data)
        res["cycle"] = cyc
        council_distill.record_council_meeting(res, cycle=cyc)
        # D-046④：闭门会议必须进日志。实测 journalctl 里 council 相关 **0 条**记录，
        # 即"开了 20 次会"这一事实在运维层完全不可见（只有落盘 memo 知道），
        # 与 F-C（worker 成功路径静默）同源。用 warning 级确保默认可见。
        log.warning("COUNCIL_CONVENED cycle=%s topic=%s verdict=%s lead=%s",
                    cyc, topic, res.get("verdict"), lead_model)
    except Exception as _e_dist:
        log.warning("COUNCIL_RECORD_FAIL: %s", _e_dist)
    return res
