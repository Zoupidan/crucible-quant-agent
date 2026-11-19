"""知识库整理节点：把散落条目重组为结构化 library.md，供策略节点引用。"""
import json
from collections import defaultdict
from pathlib import Path

from config import D_EVOLUTION, D_KNOWLEDGE, D_KNOWLEDGE_ENTRIES, D_SIGNALS_CUSTOM
from state import read_json

# 因子中台真实评价数据源（factor_eval.json，由 factor_eval.py 原子落盘）。
# Worker G 审计修复：factor_library.md 的"因子实证评价看板"只准从本数据源
# 计算生成；数据缺失时如实标注"（本轮无实证数据）"，严禁回退到手写示例常量。
FACTOR_EVAL_PATH = D_EVOLUTION / "factor_eval.json"


def _parse_factor_eval(data):
    """解析 factor_eval.json 内容 → (factors_list, meta)；不可用时返回 (None, None)。

    兼容三种历史形态：{"active_factors": [...]}（现行 factor_eval.py 报告）、
    {"factors": [...]}、裸列表 [...]。条目缺 factor/name 的异形数据剔除。"""
    if isinstance(data, dict):
        flist = data.get("active_factors")
        if flist is None:
            flist = data.get("factors")
        meta = {k: data[k] for k in ("symbol", "timestamp") if data.get(k) is not None}
    elif isinstance(data, list):
        flist, meta = data, {}
    else:
        return None, None
    if not isinstance(flist, list):
        return None, None
    flist = [e for e in flist if isinstance(e, dict) and (e.get("factor") or e.get("name"))]
    if not flist:
        return None, None
    return flist, meta


def load_factor_eval():
    """读取因子中台最新真实评价数据。缺失/损坏/为空 → (None, None)，绝不伪造。"""
    try:
        p = Path(FACTOR_EVAL_PATH)
        if not p.exists():
            return None, None
        return _parse_factor_eval(json.loads(p.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return None, None

def load_entries(limit=None):
    entries = []
    if D_KNOWLEDGE_ENTRIES.exists():
        for p in sorted(D_KNOWLEDGE_ENTRIES.glob("*.json")):
            e = read_json(p)
            if e:
                entries.append(e)
    if limit is not None:
        return entries[-limit:]
    return entries

def lessons_digest():
    lessons = read_json(D_EVOLUTION / "lessons.json", [])
    if not lessons:
        return "（暂无进化经验）"
    lines = []
    for l in lessons[-10:]:
        txt = l.get('text') or l.get('lesson')
        if txt:
            lines.append(f"- {txt}")
    return "\n".join(lines) if lines else "（暂无进化经验）"

def _fmt_num(v, nd=4):
    """数值列如实格式化：缺失/不可解析一律显示"—"（缺数据不伪造 0）。"""
    try:
        return f"{float(v):+.{nd}f}"
    except (TypeError, ValueError):
        return "—"


def _render_empirical_section(factors, meta):
    """渲染"因子实证评价看板"——只输出 factor_eval.json 里真实存在的指标字段。

    - 列集合按数据实际拥有的字段动态生成（Q5-Q1/换手率/状态 IC 仅在真实存在时出现）；
    - 单行缺某字段显示"—"，绝不填 0 或示例值；
    - factors 为空/None → 如实标注"（本轮无实证数据）"，不输出任何数值。"""
    lines = ["## 3. 因子实证评价看板 (Empirical Evaluation Profile)", ""]
    if not factors:
        lines.append(
            "（本轮无实证数据）—— factor_eval.json 缺失、为空或不可解析，"
            "本轮不提供任何 IC / 分层收益 / 换手数值；策略节点严禁引用虚构实证。"
        )
        return lines

    src_bits = ["数据源: factor_eval.json"]
    if meta.get("symbol"):
        src_bits.append(f"symbol={meta['symbol']}")
    if meta.get("timestamp"):
        src_bits.append(f"timestamp={meta['timestamp']}")
    src_bits.append(f"因子数: {len(factors)}")
    lines.append(f"> {' | '.join(src_bits)}")
    lines.append("")

    def _q_spread(e):
        qr = e.get("quantile_returns")
        if isinstance(qr, dict) and qr.get("spread") is not None:
            return _fmt_num(qr.get("spread"), 6)
        return "—"

    def _state_ic(e):
        sic = e.get("state_ic")
        if isinstance(sic, dict) and sic:
            parts = []
            for st, d in sorted(sic.items()):
                ic_v = d.get("ic") if isinstance(d, dict) else d
                parts.append(f"{st}:{_fmt_num(ic_v, 3)}")
            return " / ".join(parts)
        return "—"

    has_q = any(
        isinstance(e.get("quantile_returns"), dict) and e["quantile_returns"].get("spread") is not None
        for e in factors
    )
    has_to = any(e.get("turnover") is not None for e in factors)
    has_sic = any(isinstance(e.get("state_ic"), dict) and e.get("state_ic") for e in factors)
    has_ir = any(e.get("annualized_ir") is not None for e in factors)
    has_ev = any(e.get("evidence_count") is not None for e in factors)
    has_nb = any(e.get("n_bars") is not None for e in factors)

    cols = ["因子标识", "周期", "样本内 IC", "Rank IC"]
    if has_q:
        cols.append("Q5-Q1")
    if has_to:
        cols.append("换手率")
    if has_ir:
        cols.append("年化 IR")
    if has_ev:
        cols.append("证据样本")
    if has_nb:
        cols.append("N bars")
    if has_sic:
        cols.append("状态 IC")
    cols.append("状态")

    lines.append("| " + " | ".join(cols) + " |")
    lines.append("|" + "---|" * len(cols))
    for e in factors:
        fid = str(e.get("factor") or e.get("name") or "?")
        tf = e.get("tf") or (fid.split("@")[1] if "@" in fid else "—")
        row = [f"`{fid}`", str(tf), _fmt_num(e.get("ic")), _fmt_num(e.get("rank_ic"))]
        if has_q:
            row.append(_q_spread(e))
        if has_to:
            row.append(_fmt_num(e.get("turnover"), 3))
        if has_ir:
            row.append(_fmt_num(e.get("annualized_ir"), 2))
        if has_ev:
            ev_v = e.get("evidence_count")
            row.append("—" if ev_v is None else str(ev_v))
        if has_nb:
            nb_v = e.get("n_bars")
            row.append("—" if nb_v is None else str(nb_v))
        if has_sic:
            row.append(_state_ic(e))
        row.append(str(e.get("status", "—")))
        lines.append("| " + " | ".join(row) + " |")
    return lines


def render_factor_library(entries, registry=None, cycle=0, factor_eval=None):
    lines = [
        "# BTCUSDT 量化因子资产库 (Factor Asset Library)",
        "",
    ]
    
    factor_cards = []
    semantics = []
    for e in entries:
        fm = e.get("factor_meta", {})
        if fm.get("asset_type") == "factor_card":
            factor_cards.append(e)
        elif fm.get("asset_type") == "knowledge_semantics":
            semantics.append(e)
        else:
            if e.get("params"):
                factor_cards.append(e)
            else:
                semantics.append(e)
                
    plugin_cards = []
    seen_plugins = {e.get("factor_meta", {}).get("signal_ref") for e in factor_cards if e.get("factor_meta", {}).get("signal_ref")}
    for key, pinfo in (registry or {}).items():
        if key not in seen_plugins:
            plugin_cards.append((key, pinfo))
            
    total_factors = len(factor_cards) + len(plugin_cards)
    candidates = sum(1 for e in factor_cards if e.get("factor_meta", {}).get("status") == "candidate")
    active = sum(1 for e in factor_cards if e.get("factor_meta", {}).get("status", "active") == "active") + len(plugin_cards)
    validated = sum(1 for e in factor_cards if e.get("factor_meta", {}).get("status") == "validated")
    
    lines.append(f"> 更新周期: cycle {cycle} | 总因子数: {total_factors} | 候选: {candidates} | 活跃: {active} | 已验证: {validated} | 专注标的: BTCUSDT")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 1. 因子资产全景表 (Factor Summary Matrix)")
    lines.append("")
    lines.append("| 因子标识 (Factor ID) | 家族 (Family) | 类型 (Type) | 表达式概要 (Formula Summary) | 适用周期 (TFs) | 适用市场状态 (Market State) | 状态 (Status) |")
    lines.append("|---|---|---|---|---|---|---|")
    
    for key, pinfo in sorted((registry or {}).items()):
        fam = "WorldQuant 101 改编族" if key.startswith("alpha101_") else "微观结构/订单流量能族"
        ftype = "离散/连续"
        f_summary = (pinfo.get("rationale", "")[:35] or f"Plugin {key}").replace("|", "/")
        tfs = "5m, 15m, 1h, 4h"
        ms = str(pinfo.get("market_state", "vol_expand, trend_reversal")).replace("|", "/")
        stat = "active"
        lines.append(f"| `{key}` | {fam} | {ftype} | {f_summary} | {tfs} | {ms} | {stat} |")
        
    for e in factor_cards:
        fm = e.get("factor_meta", {})
        fid = fm.get("signal_ref") or e.get("name", "")
        fam = e.get("family", "未分类")
        ftype = fm.get("factor_type", "discrete")
        f_summary = (fm.get("formula", "") or e.get("idea", ""))[:40].replace("|", "/")
        tfs = ", ".join(fm.get("suitable_timeframes", ["5m", "15m", "1h", "4h"]))
        ms = str(e.get("market_state", fm.get("market_state", "全市场状态"))).replace("|", "/")
        stat = fm.get("status", "active")
        lines.append(f"| `{fid}` | {fam} | {ftype} | {f_summary} | {tfs} | {ms} | {stat} |")
        
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 2. 因子家族与卡片详情 (Detailed Factor Cards by Family)")
    lines.append("")
    
    by_family = defaultdict(list)
    for key, pinfo in sorted((registry or {}).items()):
        fam = "WorldQuant 101 改编因子族 (Formulaic Alpha 101)" if key.startswith("alpha101_") else "订单流与微观结构量能族 (Order Flow & Microstructure)"
        by_family[fam].append({
            "name": key,
            "formula": pinfo.get("rationale", f"Plugin {key}"),
            "data_dep": ["open", "high", "low", "close", "volume", "taker_buy"] if pinfo.get("sig_args", 5) >= 7 else ["open", "high", "low", "close", "volume"],
            "params": pinfo.get("params", []),
            "market_state": pinfo.get("market_state", "未标注"),
            "invalidation": pinfo.get("invalidation", "未标注"),
            "plugin": f"trading/agent/signals_custom/{pinfo.get('file', key + '.py')}"
        })
        
    for e in factor_cards:
        fam = e.get("family", "其他量化因子族")
        fm = e.get("factor_meta", {})
        sig_ref = fm.get("signal_ref")
        plugin_path = f"trading/agent/signals_custom/{sig_ref}.py" if sig_ref and registry and sig_ref in registry else "内置/待注册"
        by_family[fam].append({
            "name": e.get("name", ""),
            "formula": fm.get("formula") or e.get("idea", ""),
            "data_dep": fm.get("data_dependency", ["open", "high", "low", "close", "volume"]),
            "params": e.get("params", []),
            "market_state": e.get("market_state", "未标注"),
            "invalidation": e.get("invalidation", "未标注"),
            "plugin": plugin_path
        })
        
    for fam_idx, (fam, cards) in enumerate(sorted(by_family.items()), 1):
        lines.append(f"### 2.{fam_idx} {fam}")
        for c in cards:
            lines.append(f"#### 【FactorCard】`{c['name']}`")
            lines.append(f"- **公式/逻辑**: {c['formula']}")
            lines.append(f"- **数据依赖**: `{c['data_dep']}`")
            
            raw_p = c.get("params", [])
            plist = raw_p if isinstance(raw_p, list) else []
            p_strs = []
            for p in plist:
                if isinstance(p, dict) and "name" in p:
                    p_strs.append(f"  - `{p.get('name')}`: default={p.get('default')}, low={p.get('low')}, high={p.get('high')} ({'int' if p.get('is_int') else 'float'})")
            if p_strs:
                lines.append("- **参数范围**:")
                lines.extend(p_strs)
            else:
                lines.append("- **参数范围**: `无外部参数 / 规则型常量`")
                
            lines.append(f"- **适用状态**: `{c['market_state']}`")
            lines.append(f"- **失效条件**: `{c['invalidation']}`")
            lines.append(f"- **注册插件**: `{c['plugin']}`")
            lines.append("")
            
    lines.append("---")
    lines.append("")
    # Worker G 审计修复：原 18 行手写 sample_profiles（IC/Q5-Q1/换手全为常量）
    # 是喂给策略 LLM 的提示层假证据，已整体移除；现只从 factor_eval.json
    # 真实计算，数据不可用时如实标注"（本轮无实证数据）"。
    _fe_factors, _fe_meta = None, {}
    if factor_eval is None:
        _fe_factors, _fe_meta = load_factor_eval()
    elif isinstance(factor_eval, dict):
        _fe_factors, _fe_meta = _parse_factor_eval(factor_eval)
    elif isinstance(factor_eval, list):
        _fe_factors, _fe_meta = _parse_factor_eval(factor_eval)
    lines.extend(_render_empirical_section(_fe_factors, _fe_meta))
        
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 4. 知识语义与先验经验索引 (Knowledge Semantics Cross-Reference)")
    lines.append("")
    
    lines.append("### 4.1 订单流微观结构经验与硬性先验")
    lines.append("- **CVD 归一化极值约束 (D-015 先验)**: BTCUSDT 5m CVD 归一化 p99≈0.0596，阈值禁设 >0.10（避免导致 0 交易）。")
    lines.append("- **主动买卖能流共振**: 长上/下影线清算发生后，需结合 `cvd_norm` 确认被动吸收或主动脉冲方向。")
    lines.append("")
    
    lines.append("### 4.2 市场状态与机制分类定义")
    lines.append("- `trend_up` / `trend_down`: EMA(20) 斜率显著且 ADX > 25，价格处于布林带中轨上方/下方。")
    lines.append("- `vol_squeeze` / `vol_expand`: 布林带宽度处于 100 根历史分位数 < 20% (挤压) 或 > 80% (扩张)。")
    lines.append("- `choppy_range` / `range_boundary`: ADX < 20 且价格在历史 N 根极值通道内震荡。")
    lines.append("")
    
    lines.append("### 4.3 既有定性知识条目与规则映射")
    for s in semantics[:20]:
        ms = s.get("market_state", "")
        inv = s.get("invalidation", "")
        lines.append(f"- **{s.get('name')}** ({s.get('family')}): {s.get('idea', '')}"
                     + (f" | 适用: {ms}" if ms else "")
                     + (f" | 失效: {inv}" if inv else ""))
                     
    lines.append("")
    lines.append("### 4.4 进化经验教训沉淀")
    lines.append(lessons_digest())
    lines.append("")
    
    return "\n".join(lines)

def run(state, ctx):
    # ── 组合结构合规扫描（2026-09-12 新增；模块 agent/combo_structure.py）────────
    # 把"名义多因子、实际单因子 / 共激活全反向 / 完全冗余"这一族**结构性发现**
    # 沉淀为**持久知识条目**。董事会第 6 轮点明的缺口：旧的组合归因只进
    # evolution/lessons.json（KEEP_LESSONS=60 滚动窗口）⇒ 会随时间被挤掉、蒸发；
    # 而结构性问题恰恰是"过拟合温床 + 对 D-003 单因子禁令的形式规避"，
    # 必须长期留在知识库里、并进入后续策略生成的 prompt。
    # 纯机械（只算因子序列的激活/共激活统计，不调用 LLM）；失败绝不阻塞知识节点。
    struct_note = ""
    try:
        import combo_structure
        _findings = combo_structure.scan_population()
        if _findings:
            _wrote = combo_structure.upsert_knowledge(_findings, state.get("cycle", 0))
            struct_note = combo_structure.digest(_findings)
            if _wrote:
                struct_note += "；已 upsert 知识条目 %d 条" % len(_wrote)
    except Exception as _e:  # noqa: BLE001 —— 扫描失败不得影响知识库渲染
        struct_note = "结构合规扫描失败（已忽略）：%s" % type(_e).__name__

    entries = load_entries()
    by_family = defaultdict(list)
    for e in entries:
        by_family[e.get("family", "未分类")].append(e)
    lines = ["# 交易策略知识库", "", f"> 更新: cycle {state['cycle']} | 条目 {len(entries)} | 家族 {len(by_family)}", ""]
    for family in sorted(by_family):
        lines.append(f"## {family}")
        for e in by_family[family]:
            # 防御：params 元素约定为 {name,default,low,high}；字符串注记/字典/None 等异形数据
            # 只跳过不炸节点（c451 crashloop 根因：str.get 爆炸致 24s/次连续重启；
            # 2026-08-28 再修：params 为 dict 时切片会抛 unhashable type: slice）
            _raw_params = e.get("params", [])
            _param_list = _raw_params if isinstance(_raw_params, list) else []
            params = ", ".join(
                f"{p.get('name')}={p.get('default')}({p.get('low')}~{p.get('high')})"
                for p in _param_list[:6] if isinstance(p, dict))
            markets = "/".join(e.get("markets", []))
            ms = e.get("market_state", "")
            inv = e.get("invalidation", "")
            lines.append(f"- **{e['name']}** [{markets}] {e.get('idea', '')}"
                         + (f" | 适用状态: {ms}" if ms else "")
                         + (f" | 失效条件: {inv}" if inv else "")
                         + (f" | 参数: {params}" if params else ""))
        lines.append("")
    path = D_KNOWLEDGE / "library.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    
    # Render factor_library.md
    registry = read_json(D_SIGNALS_CUSTOM / "registry.json", {})
    factor_md = render_factor_library(entries, registry, state.get("cycle", 0))
    path_factor = D_KNOWLEDGE / "factor_library.md"
    path_factor.write_text(factor_md, encoding="utf-8")
    
    state["knowledge_count"] = len(entries)
    return {
        "node": "knowledge", "next": "strategy",
        "digest": (f"知识库整理完成: {len(entries)}条/{len(by_family)}家族 → {path.name}"
                   + (f" | {struct_note}" if struct_note else "")),
    }
