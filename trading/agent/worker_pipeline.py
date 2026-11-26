"""4-Worker 敏捷量化中台流水线（UPGRADE v5.0 §2.4.1：2 次创意 LLM + 确定性精算/红队引擎）。

纯 Python 3.11 标准库实现，零第三方依赖 (Rule D-006)。
第一性原理：用轻量高并发的云端 LLM Token，换取本地云主机昂贵且稀缺的 CPU 物理回测算力。
在进入 600 秒的物理回测前，由 4 个专业分工的岗位完成“特征挖掘 -> 组合架构 -> 赔率精算 -> 前置证伪”，
提前就地拦截 80%+ 的注定违宪残次品（微小止盈、单因子裸奔、频次不足）。

v5.0 岗位 ROI 提纯：Step 1/2（挖因子、搭组合）是**创意**工作，保留真实 LLM 调用；
Step 3/4（赔率精算、静态合规）本质是**算术与规则**，LLM 在此既慢、产出又会被
`_mechanic_harden` 按同一套不变量全量覆写（负 ROI）⇒ 改为确定性引擎，零 LLM 往返。
`PIPELINE_TELEMETRY` 四键契约不变（陷阱 #9），后两键如实记录确定性耗时与拦截计数。
"""

import json
import logging
import math
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import config
import factor_combo
import llm
import params

log = logging.getLogger("worker_pipeline")

# ---- Worker 输出预算（2026-09-11 c1122 后修复：此前 2500 太小）------
# 事故根因（实测）：`deepseek/deepseek-v4-flash` 在 CommandCode 上是**带内联思维链**的模型。
# 给真实（含蒸馏规则）prompt 时它会先输出 8600+ 字符英文推理，max_tokens=2500 全部被推理吃光，
# 在吐出任何 JSON 之前就被截断 → extract_json 抛 "no valid JSON in model output"。
# 实测：2500 → 8669 字符纯推理、无 JSON；6000 → 996 字符、JSON 正常；12000 → 正常。
# 后果极严重：4 个 Worker 步骤长期 100% 失败并静默回落到 CORE_FACTOR_POOL 等硬编码默认值，
# 所谓"多 Agent 前置质检"实为空转——生成层根本没在思考（c1122 事故的生成侧根因之一）。
WORKER_MAX_TOKENS = 6000

# 流水线遥测：记录每步是否真的由 LLM 产出，还是回落硬编码默认值。
# 必须外显给 CEO 层与审计层——静默降级等于让"多 Agent 分工"变成摆设。
PIPELINE_TELEMETRY: Dict[str, Any] = {}

# D-046③：当前轮次（供 `_telemetry` 落盘时标注 cycle）。
# `_telemetry(step, status)` 的调用点拿不到 state，故由 `run()` 在本轮开始时写入；
# 用单元素 list 作可变容器（模块级可变全局）。
_TELEMETRY_CYCLE: List[int] = [0]

# 经典高质量正交因子备用库（兜底使用）
CORE_FACTOR_POOL = [
    {"name": "squeeze_breakout_trigger_v1", "family": "volatility", "idea": "布林带收敛至卡特纳通道内发生波动率挤压相变突破"},
    {"name": "delta_thrust_breakout_v1", "family": "orderflow", "idea": "主动买卖能流脉冲，买方Taker进攻推升"},
    {"name": "institutional_absorption_v1", "family": "orderflow", "idea": "大单限价挂单吸收对手盘流动性后反转"},
    {"name": "vol_expansion_momentum_v1", "family": "volatility", "idea": "波动率剧烈扩张阶段顺势动量加成"},
    {"name": "cvd_absorption_reversal_v1", "family": "orderflow", "idea": "累积成交量增量背离，量价吸收衰竭反转"},
    {"name": "alpha101_012_v1", "family": "momentum", "idea": "成交量与收益率符号差分动量"},
    {"name": "atr_pinbar_reject_v1", "family": "reversal", "idea": "关键支撑阻力位长影线拒决"},
]

# D-155a：Worker 步骤 → config.ROLE_REASONING_EFFORT 角色键（挖掘/组合层=medium，见 config）。
#   未列入的步骤走通用 "worker"（low）。
_WORKER_ROLE_KEY: Dict[str, str] = {
    "AlphaMiner": "alpha_miner",
    "ComboArchitect": "combo_architect",
}


def _call_worker(prompt: str, model: str, timeout: int, step_name: str) -> Optional[Dict[str, Any]]:
    """统一的轻量 Worker LLM 调用封装，带超时与容错。

    2026-09-11 修复：原先首路径直接把原始 prompt 发给模型，未附加 JSON 输出约束，
    导致 ComboArchitect / RedVerifier 频繁以 "no valid JSON in model output" 失败，
    再退回 chat_json 兜底（该路径附加了"只输出一个 JSON"指令才成功）。结果每个循环
    白烧一次 ~13s 调用，且 Worker 层实际产出长期由硬编码降级默认值兜底，
    "4-Worker 前置质检"名存实亡。
    现首路径即附加与 chat_json 相同的 JSON 输出约束，失败再无约束重试一次。
    注意：llm.py 属 DECISIONS.md 红线禁改文件，故修复落在此处。

    v5.0：本封装只剩 Step 1/2（AlphaMiner / ComboArchitect）两个调用点。
    """
    strict_prompt = prompt + ("\n\n【输出纪律】直接输出最终 JSON，"
                              "不要输出任何推理过程、分析或解释文字。")
    temp = 0.45 if step_name == "AlphaMiner" else 0.2
    last_raw, last_err = "", ""
    for attempt in (1, 2):
        try:
            raw = llm._chat_ark(
                [{"role": "user", "content": strict_prompt}],
                max_tokens=WORKER_MAX_TOKENS,
                temperature=temp,
                model=model,
                timeout=timeout,
                # D-155a：按角色键取档（AlphaMiner/ComboArchitect=medium，挖掘/组合层）；
                #   未登记/非法值由 config.role_effort 回落，再兜底 low（保持旧行为）。
                reasoning_effort=(config.role_effort(_WORKER_ROLE_KEY.get(step_name, "worker"))
                                  or "low"),
                # D-065：显式标注角色。本调用**不经 llm.chat()**，role 不会被 chat()
                # 的分支自动填上；`_chat_ark` 的 role 默认为 None（不表态，避免静默误分类）。
                # 不标的话 4 个 Worker 会在 `ARK_OK` 里被记成 role=supervisor —— 而
                # `role=` 正是 D-065 新建的按角色可观测面，**污染它就无法用它验证
                # D-065 的效果**（本次即因此被误导过一次）。
                role="worker",
            )
            last_raw = raw or ""
            data = llm.extract_json(raw)
            if isinstance(data, dict):
                _telemetry(step_name, "llm_ok", attempt=attempt)
                return data
            last_err = "输出非 JSON 对象"
        except Exception as e:  # noqa: BLE001
            last_err = f"{type(e).__name__}: {e}"
            last_raw = locals().get("raw", "") or last_raw
        # 截断是最高频失败因（思维链吃掉预算）：显式识别并记录，不再只说"no valid JSON"
        log.warning("Worker [%s] 第%d次未产出可解析 JSON（raw_len=%d, err=%s）",
                    step_name, attempt, len(last_raw), last_err)
    _telemetry(step_name, "llm_failed",
               raw_len=len(last_raw), err=last_err,
               raw_head=last_raw[:300], raw_tail=last_raw[-200:])
    # 尝试通用降级通道
    try:
        data = llm.chat_json(
            [{"role": "user", "content": prompt}],
            max_tokens=WORKER_MAX_TOKENS,
            temperature=temp,
            tier="worker",
        )
        if isinstance(data, dict):
            _telemetry(step_name, "llm_ok_via_fallback")
            return data
    except Exception as e2:  # noqa: BLE001
        log.warning("Worker step [%s] fallback failed: %s", step_name, e2)
    _telemetry(step_name, "degraded_to_hardcoded")
    return None


def _telemetry(step: str, status: str, **extra):
    """记录单步真实来源（llm_ok / llm_ok_via_fallback / llm_failed / degraded_to_hardcoded
    / deterministic_ok / deterministic_empty）。

    这是对"静默降级"的制度性修复：任何一步回落硬编码默认值都必须留痕，
    由 CEO 层决定该候选是否还值得进入物理回测（而不是假装多 Agent 已履职）。

    ── D-046③（董事会 2026-09-12 授权）────────────────────────────────────
    旧实现只对**非 llm_ok** 落日志（`if status != "llm_ok"`），且 `PIPELINE_TELEMETRY`
    是**纯内存**字典、每轮 `clear()`。实测后果：
      · 日志里数得到失败（llm_failed 19 / llm_ok_via_fallback 10 / degraded 9），
        **却一条成功都没有** ⇒ 真实成功率**无法计算**，
        "多 Agent 是否履职"既不能证明、也不能证伪；
      · 进程重启即全部丢失，无法做跨日/跨版本的履职趋势审计。

    现改为：**所有状态一律落日志**（成功 info、其余 warning），并**追加落盘**到
    `evolution/worker_telemetry.jsonl`（一行一事件，含 cycle/step/status/extra/ts）。
    任何落盘失败都不得影响主流程。内存字典语义保持不变
    （`evolve` 会读它写 `worker_provenance`）。

    ── UPGRADE v5.0 §2.4.1 ────────────────────────────────────────────────
    Step 3/4 改确定性引擎后新增两个来源：`deterministic_ok`（设计如此的正常产出，
    与 llm_ok 同级走 info，**不是降级**）与 `deterministic_empty`（引擎跑了但零产出，
    必须 warning）。四键名与既有四种 LLM 状态一字未改（陷阱 #9）。
    """
    PIPELINE_TELEMETRY[step] = {"status": status, **extra}
    # 1) 全状态落日志 —— 成功路径必须可见，否则成功率不可计算
    if status not in ("llm_ok", "deterministic_ok"):
        log.warning("Worker 遥测 [%s] = %s %s", step, status, extra or "")
    else:
        log.info("Worker 遥测 [%s] = %s %s", step, status, extra or "")
    # 2) 追加落盘（跨重启留存，供审计聚合）
    try:
        import json as _json
        import time as _time
        rec = {"cycle": _TELEMETRY_CYCLE[0], "step": step, "status": status,
               "ts": _time.strftime("%Y-%m-%dT%H:%M:%S")}
        rec.update(extra or {})
        with open(config.D_EVOLUTION / "worker_telemetry.jsonl", "a",
                  encoding="utf-8") as f:
            f.write(_json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001 —— 遥测落盘失败绝不阻塞主流程
        pass


SHARED_QUANT_PREFIX = (
    "【量化中台统一宪法与设计铁律（Binance USDT-M 混合永续池：Crypto + TradFi）】\n"
    "1. 标的池与周期：面向 Binance USDT-M 混合永续合约池（Crypto 主流币与 TradFi 美股/ETF/大宗商品"
    "永续按近 30 日 USDT 成交额动态排序轮换），周期推荐 '1h' / '4h' / '15m'（'5m' 仅在明确高频微结构需求时使用）；\n"
    "2. 非对称赔率与正交协同 (D-001 / D-026 / D-028 / D-091)：严禁单因子裸奔，优先构造具有明确"
    "经济学因果逻辑、低假阳性与跨家族正交性的多因子信号组合（template 支持 factor_consensus / factor_rank / factor_combo）；\n"
    "3. 重点特征方向：兼顾 Crypto 24/7 连续订单流与能流吸收（CVD / Taker Delta）、波动率挤压相变"
    "（Squeeze / Expansion）、非 OHLCV 结构特征（资金费率拥挤/动量、美股开盘时段漂移、BTC 领先滞后传导），"
    "以及 TradFi 盘前盘后开盘跳空缺口与日内动量持续性，避免传统自相关均线指标；\n"
    "4. 状态门控与门限纪律：state_gate 推荐 vol_expand（首选）、trend_up、trend_down 或 null；"
    "严禁使用 vol_squeeze（c1045 证实假突破严重亏损）；组合含 2~3 个不同家族正交因子，"
    "权重总和归一化为 1.0，门限 score_threshold 必须在 0.60 ~ 0.75 之间；\n"
    "5. 真实因子存在性铁律：严禁发明、改写、缩写或补后缀（如 xxx_v1_v1），"
    "所有因子名必须严格照抄下方真实因子库中的原文，否则整条提案在回测层必然加载失败；\n"
    "6. 输出铁律：严格输出单个合法 JSON 对象，不要输出 markdown 代码围栏、推理过程或任何 JSON 以外的文字。\n\n"
)


_STRUCTURAL_NON_OHLCV_CATALOG = (
    "funding_crowding",
    "funding_momentum",
    "session_open_drift",
    "btc_lead_lag",
    "pair_spread_zscore",
    "oi_price_divergence",
    "basis_mean_reversion",
)


def _build_shared_epoch_prefix(state: Dict[str, Any]) -> Tuple[str, List[str]]:
    """构造 Step 1 与 Step 2 共享的前两段静态+Epoch冻结前缀，并返回尾部 Δ_burned 列表。"""
    delta_burned: List[str] = []
    try:
        import nodes.strategy as _st
        _pool, delta_burned = _st.epoch_pool_and_delta(state, per_class=8)
    except Exception as e:  # noqa: BLE001 —— 策略模块读取异常时回退内置备用池并显式告警
        log.warning("Worker epoch_pool_and_delta fallback to CORE_FACTOR_POOL: %s", e)
        _pool = "- " + ", ".join(f["name"] for f in CORE_FACTOR_POOL[:20]) + "\n"
    structural_line = (
        f"- 内建非OHLCV结构因子({len(_STRUCTURAL_NON_OHLCV_CATALOG)}个可选，严格因果): "
        + ", ".join(_STRUCTURAL_NON_OHLCV_CATALOG)
        + "\n"
    )
    prefix = (
        SHARED_QUANT_PREFIX
        + "【可用真实因子库（Epoch 快照，只能从中选择，写清单外的名字会被硬门拒绝）】:\n"
        + f"{str(_pool).rstrip()}\n"
        + structural_line
        + "\n"
    )
    return prefix, list(delta_burned or [])


def _read_research_briefs_block(top: int = 4) -> str:
    """Read `D_KNOWLEDGE / research_briefs.json` (if present) for AlphaMiner."""
    try:
        bpath = Path(config.D_KNOWLEDGE) / "research_briefs.json"
        if not bpath.exists():
            return ""
        raw = json.loads(bpath.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        log.warning("AlphaMiner 读取 research_briefs.json 失败: %s", e)
        return ""
    if isinstance(raw, dict):
        items = raw.get("briefs") or raw.get("hypotheses") or raw.get("items") or []
    elif isinstance(raw, list):
        items = raw
    else:
        return ""
    lines: List[str] = []
    for item in items[:max(1, top)]:
        if isinstance(item, str):
            txt = item.strip()
            if txt:
                lines.append(f"- {txt[:180]}")
            continue
        if not isinstance(item, dict):
            continue
        topic = str(item.get("topic") or item.get("title") or "").strip()
        hyp = str(item.get("hypothesis") or item.get("summary") or item.get("mechanism") or "").strip()
        tfs = item.get("target_tfs") or ([item["tf"]] if item.get("tf") else [])
        data_need = item.get("data_needed") or []
        parts = []
        if topic:
            parts.append(topic[:80])
        if hyp and hyp != topic:
            parts.append(hyp[:140])
        if isinstance(data_need, list) and data_need:
            parts.append("数据=" + "+".join(str(x) for x in data_need[:3]))
        if isinstance(tfs, list) and tfs:
            parts.append("周期=" + "/".join(str(x) for x in tfs[:3]))
        if parts:
            lines.append("- " + " | ".join(parts))
    if not lines:
        return ""
    return "【外部非OHLCV研究简报（优先转化为可验证特征组合）】:\n" + "\n".join(lines) + "\n\n"


def _persist_worker_hypothesis(hyp: Any, cycle: int = 0) -> bool:
    """Persist deduplicated non-empty Worker `new_hypothesis` into `D_EVOLUTION/worker_hypotheses.json` (cap 30)."""
    if not isinstance(hyp, dict) or not hyp:
        return False
    name = str(hyp.get("name") or hyp.get("topic") or "").strip()[:80]
    mechanism = str(hyp.get("mechanism") or hyp.get("hypothesis") or hyp.get("idea") or "").strip()[:240]
    data_source = str(hyp.get("data_source") or "").strip()[:60]
    target_tf = str(hyp.get("target_tf") or hyp.get("tf") or "").strip()[:16]
    if not name and not mechanism:
        return False

    rec = {
        "name": name,
        "mechanism": mechanism,
        "data_source": data_source,
        "target_tf": target_tf,
        "hypothesis": f"{name}: {mechanism}".strip(": ") if (name and mechanism) else (name or mechanism),
        "cycle": int(cycle or 0),
        "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    wh_path = Path(config.D_EVOLUTION) / "worker_hypotheses.json"
    existing: List[Dict[str, Any]] = []
    try:
        if wh_path.exists():
            raw = json.loads(wh_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                raw = raw.get("hypotheses") or []
            if isinstance(raw, list):
                existing = [x for x in raw if isinstance(x, dict)]
    except Exception as e:  # noqa: BLE001
        log.warning("读取 worker_hypotheses.json 失败（将重建）: %s", e)
        existing = []

    def _dedupe_key(entry: Dict[str, Any]) -> Tuple[str, str]:
        en = str(entry.get("name") or entry.get("topic") or "").strip().lower()
        em = str(entry.get("mechanism") or entry.get("hypothesis") or "").strip().lower()
        return (en, em)

    new_key = _dedupe_key(rec)
    filtered = [x for x in existing if _dedupe_key(x) != new_key]
    filtered.append(rec)
    capped = filtered[-30:]

    try:
        wh_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = wh_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(capped, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp_path, wh_path)
        return True
    except OSError as e:
        log.warning("写入 worker_hypotheses.json 失败: %s", e)
        return False


def _step_mine_features(state: Dict[str, Any], distilled_rules: str) -> List[Dict[str, Any]]:
    """Worker 1: 因子特征挖掘师（Alpha Miner）。
    专注挖掘 CVD 能流、Taker 吸收、波动率挤压与非 OHLCV 结构特征。
    """
    model = getattr(config, "ARK_MODEL_MINER", "deepseek-v4-flash")
    timeout = getattr(config, "WORKER_STEP_TIMEOUT", 20)

    # T3（2026-09-12）：注入**真实注册因子清单**（Epoch 冻结前缀，Step 1/2 共享）。
    shared_prefix, delta_burned = _build_shared_epoch_prefix(state)
    rules_block = f"{distilled_rules.strip()}\n\n" if (distilled_rules and distilled_rules.strip()) else ""
    briefs_block = _read_research_briefs_block(top=4)
    delta_block = (
        f"⛔ 本 Epoch 新增烧透禁用因子（禁止提名）: {', '.join(delta_burned)}\n\n"
        if delta_burned else ""
    )
    falsified_block = ""
    try:
        import hypothesis_registry as _hr
        _f_info = _hr.falsified_factors_and_mechanisms() or {}
        _f_facs = sorted(str(x) for x in (_f_info.get("factors") or ()) if str(x).strip())[:10]
        _f_mechs = sorted(str(x) for x in (_f_info.get("mechanisms") or ()) if str(x).strip())[:5]
        _f_topics = [str(x) for x in (_f_info.get("topics") or ()) if str(x).strip()][:5]
        _f_parts = []
        if _f_facs:
            _f_parts.append("已证伪因子=" + ", ".join(_f_facs))
        if _f_mechs:
            _f_parts.append("已证伪机制=" + "; ".join(_f_mechs))
        elif _f_topics:
            _f_parts.append("已证伪主题=" + "; ".join(_f_topics))
        if _f_parts:
            falsified_block = (
                "⛔ 【已证伪方向避让（勿重复试错，节省 DSR 试次预算）】: "
                + " | ".join(_f_parts)
                + "\n\n"
            )
    except Exception as e:  # noqa: BLE001
        log.warning("AlphaMiner 读取已证伪方向失败(忽略): %s", e)

    _cat_str = ", ".join(_STRUCTURAL_NON_OHLCV_CATALOG)
    _cat_slash = " / ".join(_STRUCTURAL_NON_OHLCV_CATALOG)
    prompt = (
        shared_prefix
        + rules_block
        + briefs_block
        + delta_block
        + falsified_block
        + "你是量化团队的【因子特征挖掘师 (Alpha Miner)】。\n"
        + "你的职责：为 Binance USDT-M 混合永续池（Crypto + TradFi 股票/ETF/大宗商品按 30 日成交额动态排序），"
        + f"从上方**已注册的真实因子库**与**{len(_STRUCTURAL_NON_OHLCV_CATALOG)} 个内建非 OHLCV 结构因子**（{_cat_str}）中筛选 3~4 个"
        + "具有经济学因果逻辑、正交性高的微观结构、跨资产/资金费率与量价因子。\n\n"
        + "【设计要求】:\n"
        + f"1. 重点选取非 OHLCV 结构特征（{_cat_slash}）、"
        + "能流吸收（CVD/Taker Delta）与波动率相变（Squeeze），避免重复挑选同一批纯 OHLCV 因子；\n"
        + "2. 避免传统自相关均线指标，强调因果驱动；\n"
        + "3. **严禁发明 factors 数组中的新因子名**（如 xxx_v1_v1）——factors[*].name 必须真实可加载；"
        + "若你有未被现有因子覆盖的新机制灵感，请放进可选字段 new_hypothesis 供知识层评估；\n"
        + "4. 若清单中确有多个语义相近的候选，选择你最确信能加载成功的那个；\n"
        + "5. 只输出 JSON: {\n"
        + '  "factors": [\n'
        + '    {"name": "<清单中的真实因子名>", "family": "orderflow|volatility|momentum|reversal|funding|session|cross_asset", "idea": "两句话经济学因果逻辑", "suitable_state": "vol_expand|trend_up|trend_down|none"}\n'
        + "  ],\n"
        + '  "new_hypothesis": {"name": "可选新机制假设名(无则省略或留空)", "mechanism": "因果机制描述", "data_source": "funding|btc_ret|utc_hour|orderflow|ohlcv", "target_tf": "1h"}\n'
        + "}"
    )

    res = _call_worker(prompt, model, timeout, "AlphaMiner")
    if isinstance(res, dict) and res.get("new_hypothesis"):
        _persist_worker_hypothesis(res.get("new_hypothesis"), cycle=int(state.get("cycle") or 0))
    factors = (res.get("factors") if res else None) or []
    if not isinstance(factors, list) or len(factors) < 2:
        return CORE_FACTOR_POOL[:4]

    # T3 出口过滤：LLM 仍可能无视约束发明名字 —— 存在性硬门在此兜底。
    # 不做模糊匹配；只接受 factor_combo 判真的名字（并解析为注册表真名）。
    try:
        import factor_combo as _fc
        _clean = []
        _dropped = []
        for f in factors:
            if not isinstance(f, dict):
                continue
            _nm = str(f.get("name") or "").strip()
            _real = _fc.resolve_factor_name(_nm)
            if _real:
                f = dict(f)
                f["name"] = _real
                _clean.append(f)
            else:
                _dropped.append(_nm)
        if _dropped:
            log.warning("AlphaMiner 出口丢弃 %d 个不存在因子: %s",
                        len(_dropped), _dropped[:6])
        factors = _clean
    except Exception as e:  # noqa: BLE001
        log.warning("AlphaMiner 因子存在性过滤失败（保守放行原值）: %s", e)

    if len(factors) < 2:
        return CORE_FACTOR_POOL[:4]
    return factors


def _step_architect_combos(mined_factors: List[Dict[str, Any]], state: Dict[str, Any], distilled_rules: str) -> List[Dict[str, Any]]:
    """Worker 2: 多因子组合架构师（Combo Architect）。
    设计多模板（factor_consensus / factor_rank / factor_combo）、多周期（1h / 4h / 15m）
    与现代自适应出场（breakeven_r / ignore_signal_exit / max_hold_bars / ATR）。
    """
    model = getattr(config, "ARK_MODEL_ARCHITECT", "deepseek-v4-flash")
    timeout = getattr(config, "WORKER_STEP_TIMEOUT", 20)

    shared_prefix, delta_burned = _build_shared_epoch_prefix(state)
    rules_block = f"{distilled_rules.strip()}\n\n" if (distilled_rules and distilled_rules.strip()) else ""
    delta_block = (
        f"⛔ 本 Epoch 新增烧透禁用因子（禁止提名）: {', '.join(delta_burned)}\n\n"
        if delta_burned else ""
    )
    f_desc = "\n".join(f"- {f.get('name')}: {f.get('idea')} (适用: {f.get('suitable_state', '通用')})" for f in mined_factors)

    prompt = (
        shared_prefix
        + rules_block
        + delta_block
        + f"【本轮 AlphaMiner 筛出底层因子（必须从中组合）】:\n{f_desc}\n\n"
        + "你是量化团队的【多因子组合架构师 (Combo Architect)】。\n"
        + "你的职责：面向 Binance USDT-M 混合永续池（Crypto + TradFi 永续），"
        + "将上述底层因子组合成严谨的多因子状态门控策略（D-003 / D-091）。\n\n"
        + "【架构要求】:\n"
        + "1. template 可选 'factor_consensus'（推荐，跨因子一致性条件化）、'factor_rank'（秩合成）或 'factor_combo'（Z分数加权）；\n"
        + "2. 周期 tf 优先选择 '1h' 或 '4h'，也可选 '15m'（仅在明确高频微结构逻辑时才用 '5m'）；\n"
        + "3. 每个组合必须包含 2~3 个不同家族的正交因子，权重总和归一化为 1.0；\n"
        + "4. 状态门控 state_gate：推荐 vol_expand (首选), trend_up, trend_down, 或 null；严禁 vol_squeeze；\n"
        + "   可选事件门控 event_gate：可设为 'funding_extreme'、'session_open'、'pair_divergence'、'vol_breakout' 或 null/省略；\n"
        + "5. 门限 score_threshold 必须在 0.60 ~ 0.75 之间；可指定现代波段出场键："
        + "sl_atr (1.0~3.0)、tp_atr (3.0~9.0)、trail_atr (1.5~4.0)、breakeven_r (0.8~2.0)、ignore_signal_exit (0或1)、max_hold_bars (24~96)；\n"
        + "6. **因子名必须严格照抄上方【本轮 AlphaMiner 筛出底层因子】中的原文**，严禁改写或发明新名。\n\n"
        + "只输出 JSON: {\n"
        + '  "combos": [\n'
        + '    {\n'
        + '      "template": "factor_consensus",\n'
        + '      "symbol": "BTCUSDT",\n'
        + '      "tf": "1h",\n'
        + '      "state_gate": "vol_expand",\n'
        + '      "score_threshold": 0.65,\n'
        + '      "sl_atr": 2.0,\n'
        + '      "tp_atr": 6.0,\n'
        + '      "trail_atr": 2.5,\n'
        + '      "breakeven_r": 1.2,\n'
        + '      "ignore_signal_exit": 1,\n'
        + '      "max_hold_bars": 72,\n'
        + '      "factors": [\n'
        + '        {"name": "因子A", "weight": 0.40, "direction": 1},\n'
        + '        {"name": "因子B", "weight": 0.35, "direction": 1},\n'
        + '        {"name": "因子C", "weight": 0.25, "direction": 1}\n'
        + '      ],\n'
        + '      "rationale": "设计说明"\n'
        + '    }\n'
        + '  ]\n'
        + "}"
    )

    res = _call_worker(prompt, model, timeout, "ComboArchitect")
    combos = (res.get("combos") if res else None) or []
    if not isinstance(combos, list) or not combos:
        # 降级默认架构
        return [
            {
                "symbol": "BTCUSDT",
                "tf": "15m",
                "state_gate": "vol_expand",
                "score_threshold": 0.65,
                "factors": [
                    {"name": "squeeze_breakout_trigger_v1", "weight": 0.45, "direction": 1},
                    {"name": "delta_thrust_breakout_v1", "weight": 0.35, "direction": 1},
                    {"name": "alpha101_012_v1", "weight": 0.20, "direction": 1},
                ],
                "rationale": "波动率相变+主动买方能流共振",
            },
            {
                "symbol": "BTCUSDT",
                "tf": "5m",
                "state_gate": "vol_expand",
                "score_threshold": 0.70,
                "factors": [
                    {"name": "vol_expansion_momentum_v1", "weight": 0.50, "direction": 1},
                    {"name": "institutional_absorption_v1", "weight": 0.30, "direction": 1},
                    {"name": "atr_pinbar_reject_v1", "weight": 0.20, "direction": 1},
                ],
                "rationale": "波动率扩张突破+大单吸收反转确认",
            },
        ]
    return combos


def _step_actuary_payout(combos: List[Dict[str, Any]], state: Dict[str, Any],
                         distilled_rules: str = "") -> List[Dict[str, Any]]:
    """Worker 3: 非对称赔率精算师（Payoff Actuary）—— v5.0 起为**确定性引擎，零 LLM 往返**。

    为什么砍掉这一步的 LLM（§2.4.1）：本岗只做「按周期补默认 SL/TP/Trail」的算术，
    且其产出在 Step 4 会被 `_mechanic_harden` 按同一套不变量再夹一次 ⇒ LLM 往返是负 ROI
    （实测每轮白烧一次 ~13s 调用，失败时还静默回落硬编码）。ATR 自适应出场键的
    保留/注入统一落在 `_mechanic_harden`（单一加固点，避免两处口径打架）。

    `distilled_rules` 形参保留（调用方签名兼容），确定性引擎不消费自然语言规则。
    遥测键名 `"PayoffActuary"` 不变（陷阱 #9）：如实记录确定性耗时、补齐计数、llm_calls=0。
    """
    t0 = time.perf_counter()
    priced: List[Dict[str, Any]] = []
    filled = 0
    skipped = 0
    for c in combos or []:
        if not isinstance(c, dict):
            skipped += 1
            continue
        item = dict(c)
        tf = str(item.get("tf") or "15m").lower()
        # 5m/1m 与 15m/1h/4h 两套标准（D-001/D-026/D-028），与 _mechanic_harden 同口径
        defaults = ({"sl": 0.010, "tp": 0.030, "trail": 0.012} if tf in ("1m", "5m")
                    else {"sl": 0.018, "tp": 0.054, "trail": 0.018})
        for k, v in defaults.items():
            if not item.get(k):
                item[k] = v
                filled += 1
        priced.append(item)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    if priced:
        _telemetry("PayoffActuary", "deterministic_ok", engine="actuary_rules",
                   elapsed_ms=elapsed_ms, llm_calls=0, priced=len(priced),
                   defaults_filled=filled, skipped_non_dict=skipped)
    else:
        # 零产出必须外显（D-117：「没有」与「读不到」不可混为一谈），不得静默返回空片段
        _reason = "上游 combos 为空" if not combos else "上游条目全非 dict"
        _telemetry("PayoffActuary", "deterministic_empty", engine="actuary_rules",
                   elapsed_ms=elapsed_ms, llm_calls=0, priced=0,
                   defaults_filled=filled, skipped_non_dict=skipped, reason=_reason)
        log.warning("PayoffActuary 确定性精算零产出（输入=%d, 非dict=%d, 原因=%s）"
                    "——非 LLM 失败，本轮无候选可精算", len(combos or []), skipped, _reason)
    return priced


def _directed_elim(state: Dict[str, Any], item: Any, detail: str) -> bool:
    """D-155a：定向假设提案在 worker_pipeline 被否决时记账（stage=worker_pipeline）。只记录，不改否决。"""
    try:
        import directed_elim as _tl
        cyc = (state or {}).get("cycle", _TELEMETRY_CYCLE[0]) if isinstance(state, dict) else _TELEMETRY_CYCLE[0]
        return _tl.record_directed_elim(cyc, item, "worker_pipeline", detail, logger=log)
    except Exception as e:  # noqa: BLE001
        log.warning("worker_pipeline 定向淘汰记账失败(已忽略): %s", e)
        return False


def _step_red_verify(priced_combos: List[Dict[str, Any]], state: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Worker 4: 红军前置证伪员 —— v5.0 起为**确定性红队引擎，零 LLM 往返**（§2.4.1）。

    为什么砍掉这一步的 LLM：旧 6 条质检清单（标的/模板/权重和/tp-sl 比/trail 阈值/门限区间）
    **全是参数级算术**，且其产出随后被 `_mechanic_harden` 按同一套不变量整体重写 ⇒ LLM 往返
    既慢又是负 ROI；而真正只有代码能做的**源码级前视审查**旧 prompt 反而管不到（只传因子名
    不传代码，c1122 事故根因）。现由确定性引擎承担：
      ① `_factor_lookahead_check` 命中即丢弃整条提案（**真否决**，不是警告）；
      ② `_mechanic_harden` 结构加固 + ATR 自适应出场键保留/注入；
      ③ 加固若注入/替换了因子，对加固后的提案**复检**①（否则兜底因子可绕过前视门）。

    【D-084 口径保留】不按 symbol 过滤、不丢条目：下游 `nodes/strategy.py` 对本函数返回值
    跑 `_normalize(prop)`，symbol 被重置为种子后再 `_universe.expand()` 展开 ⇒ 在此按标的
    过滤只会造成**提案数量塌缩**（10 条已展开提案被砍到 1 条），与标的合规无关。旧 prompt
    里"标的必须落在本轮合法宇宙内"那条判据因此一并删除（它约束的字段下游根本不消费）；
    `_mechanic_harden` 仍写 symbol="BTCUSDT" 占位，由下游重置。

    遥测键名 `"RedVerifier"` 不变（陷阱 #9）：如实记录确定性耗时与前视/加固拦截计数。
    """
    t0 = time.perf_counter()
    final_clean: List[Dict[str, Any]] = []
    la_hits = 0
    harden_failed = 0
    skipped = 0
    diag: Dict[str, Any] = {}
    for item in priced_combos or []:
        if not isinstance(item, dict):
            skipped += 1
            continue
        _la = _factor_lookahead_check(item, diag=diag)
        if _la:
            log.warning("RedVerifier 前视硬拦截，丢弃提案: %s", "；".join(_la[:3]))
            la_hits += 1
            _directed_elim(state, item, "gate=lookahead " + "；".join(_la[:2]))
            continue
        prop = _mechanic_harden(item)
        if not prop:
            harden_failed += 1
            _directed_elim(state, item, "gate=harden_failed")
            continue
        if _factor_names(prop) != _factor_names(item):
            _la2 = _factor_lookahead_check(prop, diag=diag)
            if _la2:
                log.warning("RedVerifier 前视硬拦截（加固注入因子后复检），丢弃提案: %s",
                            "；".join(_la2[:3]))
                la_hits += 1
                _directed_elim(state, item, "gate=lookahead_recheck " + "；".join(_la2[:2]))
                continue
        final_clean.append(prop)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    # 前视扫描降级必须外显（D-117）：「扫过且干净」与「源码读不到」是两件事。
    # 未扫到的因子**不视为已证清白**，但也不据此杀提案（否决只由真实命中触发）。
    _unreadable = list(diag.get("unreadable") or [])
    _degraded = {k: v for k, v in diag.items() if k != "unreadable"}
    if _unreadable or _degraded:
        log.warning("RedVerifier 前视扫描降级（source=%s, 未扫到因子=%d）: %s"
                    "；未扫到的因子不视为已证清白",
                    _degraded or "factor_source", len(_unreadable), _unreadable[:5])

    _atr_n = sum(1 for p in final_clean if (p.get("params") or {}).get("sl_atr"))
    _base = dict(engine="lookahead_ast+mechanic_harden", elapsed_ms=elapsed_ms,
                 llm_calls=0, input=len(priced_combos or []),
                 intercepted_lookahead=la_hits, harden_failed=harden_failed,
                 skipped_non_dict=skipped, passed=len(final_clean),
                 atr_exits=_atr_n, lookahead_unreadable=len(_unreadable))
    if _degraded:
        _base["lookahead_degraded"] = _degraded
    if final_clean:
        _telemetry("RedVerifier", "deterministic_ok", **_base)
    else:
        _reason = ("上游 priced_combos 为空" if not priced_combos else
                   "全部被拦截（前视=%d, 加固失败=%d, 非dict=%d）" % (la_hits, harden_failed, skipped))
        _telemetry("RedVerifier", "deterministic_empty", reason=_reason, **_base)
        log.warning("RedVerifier 确定性红队零放行：%s", _reason)
    return final_clean


# ── 【D-084 历史存档，非现行代码】────────────────────────────────────────
# 下面这段注释原属 v5.0 之前 LLM 版 RedVerifier prompt 的第 1 条判据，该 prompt 已随
# 确定性改造整体删除。保留原文（含历史遗留乱码字符，未改写）是因为它论证的事实**仍然
# 生效**：symbol 会被下游 _normalize 重置、按 symbol 过滤会造成提案数量塌缩。新引擎据此
# 不按 symbol 过滤、不丢条目（口径已复述在上方 _step_red_verify docstring）。
        # 【D-084 口径对齐 2026-09-29】旧第 1 条是「标的必须且只能是 'BTCUSDT'」——
        #   那是 FIXED 时代的宇宙，生产自 2026-09-19 起跑 UNIVERSE_MODE=PIT
        #   （config.py:592 D-082 实测 systemd，UNIVERSE_N=10，标的按成交额轮换）。
        #   **我一度判定这里是"第三处标���塌缩点"并据此动手——该判定已被证伪，撤回**：
        #   `strategy.py:1852` 对本函数的返回值跑 `_normalize(prop)`，而 `_normalize:157`
        #   把 symbol 重置为种子、`:483` 再 `_universe.expand()` 展开 ⇒ 本指令写下的
        #   symbol 字段**会被下游丢弃**，不构成标���塌缩。
        #   **残留的真风险是另一件事，且未测量**：`:413` `candidates = verified if
        #   verified else priced_combos` 表示你的输出**整体顶替**清单；`:1853`
        #   `if s and s not in specs` 的去重发生在**展开之前** ⇒ 若你只吐 BTCUSDT
        #   条目，10 条已展开提案会被砍到 1 条，**提案数量塌缩**（与标的无��）。
        #   因此本条判据改为"不得越出本轮合法宇宙、不得丢条目"——这是**修掉一条
        #   与生产事实相反的假指令**，不宣称它已造成过产出损失（未测量）。


def _factor_names(prop) -> tuple:
    """取提案的因子名序列（判断加固是否注入/替换了因子 ⇒ 是否需要复检前视）。"""
    p_dict = (prop or {}).get("params") or prop or {}
    return tuple(str((f or {}).get("name") or "") for f in (p_dict.get("factors") or []))


def _factor_lookahead_check(prop, diag: Optional[Dict[str, Any]] = None):
    """Worker 层因子源码前视前置拦截（2026-09-11 c1122 事故后新增）。

    事故复盘：Worker 4 红军证伪员的 6 条质检清单**全部是参数级**（标的/模板/权重和/
    tp-sl 比/trail 阈值/门限区间），没有任何一条审查因子源码；4 个 Worker 的 prompt
    也只传因子**名字**不传代码。因此代码级前视（如 closes[i+1]）可以完整穿过整条
    4-Worker 流水线。此处给 Worker 层补上同一个确定性 AST 扫描器。
    返回违规描述列表（空 = 通过）。

    与 `_mechanic_harden` 的分工（刻意分离，勿合并）：本函数只判"源码是否前视"，
    factors 缺失/不足时**原样放行**交给 `_mechanic_harden` 兜底（既有契约不变）。

    v5.0：新增可选出参 `diag`，把"扫不到"如实登记（unreadable / scanner_error /
    registry_error）供调用方外显降级。**否决语义一字未改**：命中即返回违规列表。
    """
    def _note(key: str, val: Any):
        if diag is None:
            return
        if key == "unreadable":
            diag.setdefault("unreadable", []).append(val)
        else:
            diag[key] = val

    try:
        import ast as _ast
        import os as _os
        import signal_sandbox
    except Exception as e:  # noqa: BLE001
        _note("scanner_error", f"signal_sandbox 导入失败 {type(e).__name__}: {e}")
        log.warning("前视扫描器不可用（source=signal_sandbox import）: %s —— 本轮源码级前视未扫", e)
        return []
    p_dict = (prop or {}).get("params") or prop or {}
    factors = p_dict.get("factors") or []
    try:
        reg = signal_sandbox.load_registry()
    except Exception as e:  # noqa: BLE001
        _note("registry_error", f"load_registry 失败 {type(e).__name__}: {e}")
        log.warning("因子注册表不可读（source=signal_sandbox.load_registry）: %s —— 退回文件名定位", e)
        reg = {}
    bad = []
    for f in factors:
        name = str((f or {}).get("name") or "")
        if not name:
            continue
        base = name.split("@")[0]
        entry = reg.get(name) or reg.get(base) or {}
        path = None
        if entry.get("file"):
            path = _os.path.join(signal_sandbox.signals_dir(), entry["file"])
        if not path or not _os.path.exists(path):
            cand = _os.path.join(signal_sandbox.signals_dir(), base + ".py")
            if _os.path.exists(cand):
                path = cand
        if not path or not _os.path.exists(path):
            # D-152：内建非 OHLCV 结构因子不在 signals 目录，回退到 factor_combo 取源码
            #   （本函数 + 其直接调用的同模块辅助函数）。否决语义不变：命中即违规。
            if base in _STRUCTURAL_NON_OHLCV_CATALOG:
                trees = _builtin_factor_trees(base)
                if trees:
                    vs: List[str] = []
                    for _label, _t in trees:
                        try:
                            for _x in signal_sandbox.future_index_violations(_t):
                                vs.append(_x if _label == base else f"{_label}:{_x}")
                        except Exception as e:  # noqa: BLE001
                            _note("unreadable", f"{name}: 内建源码扫描失败 {type(e).__name__}")
                    if vs:
                        bad.append(f"{name}: {', '.join(vs[:3])}")
                    continue
            _note("unreadable", f"{name}: 源码不可定位")
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                tree = _ast.parse(fh.read())
        except Exception as e:  # noqa: BLE001
            _note("unreadable", f"{name}: 源码读取/AST 解析失败 {type(e).__name__}")
            continue
        v = signal_sandbox.future_index_violations(tree)
        if v:
            bad.append(f"{name}: {', '.join(v[:3])}")
    return bad


def _builtin_factor_trees(name: str, module: Any = None) -> List[Tuple[str, Any]]:
    """D-152：取内建结构因子 `name` 及其直接调用的同模块辅助函数的 AST。

    优先 inspect.getsource；失败时在模块源文件里用 AST 定位同名 FunctionDef。
    取不到返回 []（调用方照旧记 unreadable）。`module` 仅供测试注入，缺省 factor_combo。
    """
    import ast as _ast
    import inspect as _inspect
    import textwrap as _tw
    try:
        if module is None:
            import factor_combo as module  # type: ignore
    except Exception as e:  # noqa: BLE001
        log.warning("D-152 内建因子源码回退不可用（factor_combo import）: %s", e)
        return []
    mod_defs: Dict[str, Any] = {}
    try:
        with open(_inspect.getsourcefile(module) or "", encoding="utf-8") as fh:
            for _n in _ast.parse(fh.read()).body:
                if isinstance(_n, _ast.FunctionDef):
                    mod_defs[_n.name] = _n
    except Exception as e:  # noqa: BLE001
        log.warning("D-152 factor_combo 源文件 AST 解析失败: %s", e)

    def _tree_of(fname: str):
        fn = getattr(module, fname, None)
        if fn is not None:
            try:
                return _ast.parse(_tw.dedent(_inspect.getsource(fn)))
            except Exception:  # noqa: BLE001 —— 回退到 AST 定位
                pass
        node = mod_defs.get(fname)
        if node is not None:
            return _ast.Module(body=[node], type_ignores=[])
        return None

    main = _tree_of(name)
    if main is None:
        return []
    out: List[Tuple[str, Any]] = [(name, main)]
    known = set(mod_defs) | {k for k, v in vars(module).items() if callable(v)}
    helpers = sorted({
        c.func.id for c in _ast.walk(main)
        if isinstance(c, _ast.Call) and isinstance(c.func, _ast.Name)
        and c.func.id != name and c.func.id in known
        and (c.func.id in mod_defs or getattr(getattr(module, c.func.id, None), "__module__", None) == module.__name__)
    })
    for h in helpers:
        t = _tree_of(h)
        if t is not None:
            out.append((h, t))
    return out


# ATR 自适应出场 / 现代波段出场 / 入场确认键（v5.0 §2.4.1 + D-143）。这些是**纯执行层键**：
# 改它们不改信号（与 backtest_lib._EXEC_ONLY_KEYS 同一集合），故可安全地在机械加固点保留/注入。
_EXIT_OPTIONAL_KEYS = (
    "sl_atr", "tp_atr", "trail_atr", "trail_act",
    "breakeven_r", "ignore_signal_exit", "max_hold_bars",
    "confirm_pct", "confirm_max_wait",
)
_EXIT_ZERO_ALLOWED_KEYS = frozenset(("breakeven_r", "ignore_signal_exit", "max_hold_bars"))
_EXIT_INT_KEYS = frozenset(("confirm_max_wait", "ignore_signal_exit", "max_hold_bars"))
# 缺失时注入的默认非对称凸性出场：1.5R 止损 / 4.5R 止盈 = 3:1（规格书 §2.4.1 示例）。
# D-135 返工（终审怀疑 #2）：补 trail_atr=2.0——此前缺该键 ⇒ 撮合层 sl/tp 走 ATR 而
# trail 回落固定百分比（≈1.8%），形成畸形混血出场（VPS c15034/c15046 实证）。
_ATR_DEFAULTS = {"sl_atr": 1.5, "tp_atr": 4.5, "trail_atr": 2.0}


def _mechanic_harden(raw_prop: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """代码级机械硬修正：确保 100% 遵守 D-001/D-003/D-026/D-028/D-091/D-143 规范。

    v5.0 + D-143：保留多模板（factor_consensus / factor_rank / factor_combo）、多周期（1h/4h/15m/5m）
    与现代波段出场键（breakeven_r / ignore_signal_exit / max_hold_bars / *_atr），
    并通过 `params.normalize()` 做边界钳位与参数归一。
    """
    try:
        p_dict = raw_prop.get("params", raw_prop)
        if not isinstance(p_dict, dict):
            p_dict = {}
        raw_tpl = str(raw_prop.get("template") or p_dict.get("template") or "factor_combo").strip()
        template = raw_tpl if raw_tpl in factor_combo.MULTIFACTOR_TEMPLATES else "factor_combo"
        tf = str(raw_prop.get("tf") or p_dict.get("tf") or "15m").strip().lower()
        if tf not in ("1m", "5m", "15m", "1h", "4h"):
            tf = "15m"

        factors = p_dict.get("factors") or []
        if not isinstance(factors, list) or len(factors) < 2:
            factors = [
                {"name": "squeeze_breakout_trigger_v1", "weight": 0.5, "direction": 1},
                {"name": "delta_thrust_breakout_v1", "weight": 0.5, "direction": 1},
            ]
        else:
            factors = [dict(f) for f in factors if isinstance(f, dict)]
            if len(factors) < 2:
                factors = [
                    {"name": "squeeze_breakout_trigger_v1", "weight": 0.5, "direction": 1},
                    {"name": "delta_thrust_breakout_v1", "weight": 0.5, "direction": 1},
                ]

        # 归一化权重
        tot_w = sum(abs(float(f.get("weight", 0.0))) for f in factors)
        if tot_w <= 1e-6:
            for f in factors:
                f["weight"] = round(1.0 / len(factors), 4)
        else:
            for f in factors:
                f["weight"] = round(abs(float(f.get("weight", 0.0))) / tot_w, 4)

        # ── 固定百分比出场坐标系（D-026 非对称赔率 + D-028 移动止损地板）──
        sl = float(p_dict.get("sl") or (0.010 if tf in ("1m", "5m") else 0.018))
        tp = float(p_dict.get("tp") or (0.030 if tf in ("1m", "5m") else 0.054))
        trail = float(p_dict.get("trail") or sl)

        # 强制非对称赔率
        if tp < sl * 2.2:
            tp = round(sl * 2.5, 4)

        # 强制 D-028 移动止损地板 (>= 1.2% 且 >= sl)
        min_trail = max(0.012, sl)
        if trail < min_trail:
            trail = round(min_trail, 4)

        score_th = float(p_dict.get("score_threshold") or 0.65)
        score_th = max(0.55, min(0.80, round(score_th, 3)))

        raw_gate = p_dict.get("state_gate")
        if raw_gate in ("vol_squeeze", "squeeze"):
            state_gate = "vol_expand"  # c1045 实测 vol_squeeze 超额夏普 -9.494(回撤-96%)，强制转换为 vol_expand
        elif raw_gate in ("vol_expand", "trend_up", "trend_down"):
            state_gate = raw_gate
        elif raw_gate in (None, "", "none", "null"):
            state_gate = None
        else:
            state_gate = "vol_expand"

        # ── ATR 自适应出场 & 现代波段出场（上游已设值保留，缺失才注入 ATR 默认） ──
        exits: Dict[str, Any] = {}
        for k in _EXIT_OPTIONAL_KEYS:
            v = p_dict.get(k)
            if v is None or v == "":
                v = raw_prop.get(k)
            if v is None or v == "":
                continue
            try:
                fv = float(v)
            except (TypeError, ValueError):
                log.warning("Mechanic harden 丢弃非法出场键 %s=%r（其余键保留）", k, v)
                continue
            if not math.isfinite(fv):
                log.warning("Mechanic harden 丢弃非有限出场键 %s=%r（其余键保留）", k, v)
                continue
            if k in _EXIT_ZERO_ALLOWED_KEYS:
                if fv < 0:
                    log.warning("Mechanic harden 丢弃负值出场键 %s=%r（其余键保留）", k, v)
                    continue
            elif fv <= 0:
                log.warning("Mechanic harden 丢弃非正出场键 %s=%r（其余键保留）", k, v)
                continue
            if k == "confirm_max_wait" and fv < 1:
                log.warning("Mechanic harden 丢弃 %s=%r（须 >=1 根）", k, v)
                continue
            if k in _EXIT_INT_KEYS:
                exits[k] = int(round(fv))
            else:
                exits[k] = round(fv, 4)

        if any(exits.get(_k) for _k in _ATR_DEFAULTS):
            for _ak, _av in _ATR_DEFAULTS.items():
                if not exits.get(_ak):
                    exits[_ak] = _av
        else:
            exits.update(_ATR_DEFAULTS)

        _atr_on = any(exits.get(_k) for _k in ("sl_atr", "tp_atr", "trail_atr"))
        _fixed_exits = {} if _atr_on else {"sl": sl, "tp": tp, "trail": trail}
        raw_params: Dict[str, Any] = {
            "factors": factors,
            "method": str(p_dict.get("method") or "weighted_score"),
            "score_threshold": score_th,
            "state_gate": state_gate,
            **_fixed_exits,
            **exits,
        }
        if template == "factor_consensus" and p_dict.get("consensus_q") is not None:
            raw_params["consensus_q"] = p_dict.get("consensus_q")
        if p_dict.get("direction_mode"):
            raw_params["direction_mode"] = p_dict.get("direction_mode")
        _raw_eg = p_dict.get("event_gate")
        if _raw_eg is None or _raw_eg == "":
            _raw_eg = raw_prop.get("event_gate")
        if isinstance(_raw_eg, str):
            _raw_eg = _raw_eg.strip()
            if _raw_eg in getattr(params, "VALID_EVENT_GATES", ()):
                raw_params["event_gate"] = _raw_eg
        norm_params = params.normalize(template, raw_params)
        if not norm_params or not norm_params.get("factors"):
            return None
        return {
            "template": template,
            "symbol": "BTCUSDT",
            "tf": tf,
            "params": norm_params,
            "rationale": raw_prop.get("rationale") or "4-Worker 流水线质检放行",
        }
    except Exception as e:
        log.warning("Mechanic harden failed on prop: %s", e)
        return None


def run_worker_pipeline(state: Dict[str, Any], distilled_rules: str = "") -> List[Dict[str, Any]]:
    """4-Worker 敏捷研发中台主入口（v5.0：2 次创意 LLM + 2 个确定性引擎）。

    1. AlphaMiner: 挖掘异构底层特征（LLM）
    2. ComboArchitect: 组合 2~3 个正交因子与状态门控（LLM）
    3. PayoffActuary: 精算大赔率出场参数与移动止损（确定性，零 LLM）
    4. RedVerifier: 源码级前视否决 + 机械加固（确定性，零 LLM）
    """
    t_all = time.perf_counter()
    log.info("Starting 4-Worker Multi-Agent Pipeline (2 LLM + 2 deterministic)...")
    PIPELINE_TELEMETRY.clear()
    _TELEMETRY_CYCLE[0] = int(state.get("cycle") or 0)   # D-046③：遥测落盘标注轮次

    # Step 1: 特征挖掘
    mined = _step_mine_features(state, distilled_rules)
    log.info("Step 1 [AlphaMiner] completed, factors=%d", len(mined))

    # Step 2: 组合架构
    combos = _step_architect_combos(mined, state, distilled_rules)
    log.info("Step 2 [ComboArchitect] completed, combos=%d", len(combos))

    # Step 3: 赔率精算（确定性引擎，零 LLM）
    priced = _step_actuary_payout(combos, state, distilled_rules)
    log.info("Step 3 [PayoffActuary] completed, priced=%d", len(priced))

    # Step 4: 红军质检与防御（确定性引擎，零 LLM）
    verified = _step_red_verify(priced, state)
    log.info("Step 4 [RedVerifier] completed, verified_proposals=%d", len(verified))

    # 降级留痕：任何一步回落硬编码默认值，都必须写进候选 rationale 供 CEO 层判读。
    # 静默降级 = 让"多 Agent 分工"变成摆设，正是 c1122 事故生成侧的制度性缺陷。
    degraded = [s for s, m in PIPELINE_TELEMETRY.items()
                if m.get("status") == "degraded_to_hardcoded"]
    llm_ok = [s for s, m in PIPELINE_TELEMETRY.items() if m.get("status", "").startswith("llm_ok")]
    # v5.0：确定性步骤单列（既不算 LLM 成功、也不算降级），供审计区分"没调 LLM"与"调失败"
    deterministic = [s for s, m in PIPELINE_TELEMETRY.items()
                     if str(m.get("status", "")).startswith("deterministic")]
    if degraded:
        log.warning("4-Worker 流水线降级步骤=%s（其余=%s）——候选将由硬编码默认值兜底，"
                    "非真实 LLM 产出，已标记供 CEO 层审核", degraded, llm_ok)
        for prop in verified:
            if isinstance(prop, dict):
                prop["worker_provenance"] = {
                    "degraded_steps": degraded, "llm_ok_steps": llm_ok,
                    "deterministic_steps": deterministic,
                    "telemetry": {k: {kk: vv for kk, vv in v.items() if kk != "raw_head" and kk != "raw_tail"}
                                  for k, v in PIPELINE_TELEMETRY.items()},
                }
                prop["rationale"] = (str(prop.get("rationale") or "")
                                     + f"｜⚠️流水线降级步骤={degraded}（硬编码兜底，非LLM产出）")
    else:
        for prop in verified:
            if isinstance(prop, dict):
                prop["worker_provenance"] = {"degraded_steps": [], "llm_ok_steps": llm_ok,
                                             "deterministic_steps": deterministic}

    log.info("4-Worker 流水线完成：LLM=%s 确定性=%s 降级=%s 总耗时=%.1fms 放行=%d",
             llm_ok, deterministic, degraded,
             (time.perf_counter() - t_all) * 1000.0, len(verified))
    return verified
