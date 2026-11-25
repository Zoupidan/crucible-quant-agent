"""知识库整理节点：增量索引 + 高信号蒸馏，编译 library.md 与 factor_library.md 供策略节点引用。"""
import json
import logging
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

from config import D_EVOLUTION, D_KNOWLEDGE, D_KNOWLEDGE_ENTRIES, D_SIGNALS_CUSTOM
from state import read_json, write_json_atomic

# 因子中台真实评价数据源（factor_eval.json，由 factor_eval.py 原子落盘）。
# Worker G 审计修复：factor_library.md 的"因子实证评价看板"只准从本数据源
# 计算生成；数据缺失时如实标注"（本轮无实证数据）"，严禁回退到手写示例常量。
FACTOR_EVAL_PATH = D_EVOLUTION / "factor_eval.json"
_IMPORT_D_KNOWLEDGE = D_KNOWLEDGE
_IMPORT_D_KNOWLEDGE_ENTRIES = D_KNOWLEDGE_ENTRIES
_IMPORT_D_EVOLUTION = D_EVOLUTION
_IMPORT_FACTOR_EVAL_PATH = FACTOR_EVAL_PATH
log = logging.getLogger("knowledge")

_HIGH_SIGNAL_MAX_CARDS = 60
_FACTOR_LIB_MAX_CARDS = 60
_FACTOR_LIB_MAX_PLUGINS = 60


def _factor_eval_path() -> Path:
    if FACTOR_EVAL_PATH != _IMPORT_FACTOR_EVAL_PATH:
        return Path(FACTOR_EVAL_PATH)
    if D_EVOLUTION != _IMPORT_D_EVOLUTION:
        return Path(D_EVOLUTION) / "factor_eval.json"
    return Path(FACTOR_EVAL_PATH)


def _entries_index_path() -> Path:
    entries_dir = Path(D_KNOWLEDGE_ENTRIES)
    know_dir = Path(D_KNOWLEDGE)
    if (entries_dir.parent == know_dir
            or know_dir != _IMPORT_D_KNOWLEDGE
            or entries_dir == _IMPORT_D_KNOWLEDGE_ENTRIES):
        return know_dir / "_entries_index.json"
    return entries_dir.parent / "_entries_index.json"


def _research_briefs_path() -> Path:
    return Path(D_KNOWLEDGE) / "research_briefs.json"


def _parse_factor_eval(data):
    """解析 factor_eval.json 内容 → (factors_list, meta)；不可用时返回 (None, None)。

    兼容三种历史形态：{"active_factors": [...]}（现行 factor_eval.py 报告）、
    {"factors": [...]}、裸列表 [...]。条目缺 factor/name 的异形数据剔除。"""
    if isinstance(data, dict):
        flist = data.get("active_factors")
        if flist is None:
            flist = data.get("factors")
        meta = {k: data[k] for k in ("symbol", "timestamp", "active_factor_count")
                if data.get(k) is not None}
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
        p = _factor_eval_path()
        if not p.exists():
            return None, None
        return _parse_factor_eval(json.loads(p.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return None, None


def _safe_int(val, default=0):
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _compact_entry_meta(data, fname):
    """抽取条目精简元数据，剔除长代码正文，保证 _entries_index.json 轻量快速。"""
    if not isinstance(data, dict):
        return None
    raw_params = data.get("params")
    if isinstance(raw_params, list):
        params = [
            {
                k: p.get(k)
                for k in ("name", "default", "low", "high", "is_int")
                if k in p
            }
            for p in raw_params[:6]
            if isinstance(p, dict) and p.get("name")
        ]
    else:
        params = []
    raw_markets = data.get("markets")
    markets = [str(m) for m in raw_markets[:4] if m] if isinstance(raw_markets, list) else []

    fm_raw = data.get("factor_meta")
    fm = {}
    if isinstance(fm_raw, dict):
        fm = {
            "asset_type": fm_raw.get("asset_type"),
            "factor_type": fm_raw.get("factor_type"),
            "formula": str(fm_raw.get("formula") or "")[:160],
            "signal_ref": fm_raw.get("signal_ref"),
            "status": fm_raw.get("status"),
            "suitable_timeframes": (
                list(fm_raw.get("suitable_timeframes")[:4])
                if isinstance(fm_raw.get("suitable_timeframes"), list) else ["15m", "1h", "4h"]
            ),
            "data_dependency": (
                list(fm_raw.get("data_dependency")[:8])
                if isinstance(fm_raw.get("data_dependency"), list) else []
            ),
        }
        if fm_raw.get("market_state") is not None:
            fm["market_state"] = str(fm_raw.get("market_state"))[:120]

    ms = data.get("market_state", "")
    if isinstance(ms, list):
        ms_str = ", ".join(str(x) for x in ms[:4])
    else:
        ms_str = str(ms or "")

    meta = {
        "name": str(data.get("name") or fname[:-5]),
        "family": str(data.get("family") or "未分类"),
        "idea": str(data.get("idea") or "")[:320],
        "market_state": ms_str[:120],
        "invalidation": str(data.get("invalidation") or "")[:120],
        "markets": markets,
        "params": params,
        "cycle": _safe_int(data.get("cycle"), 0),
        "source": str(data.get("source") or ""),
        "at": str(data.get("at") or ""),
        "factor_meta": fm,
    }
    if fname.startswith("struct-") and isinstance(data.get("evidence"), dict):
        ev = data["evidence"]
        meta["evidence"] = {
            "tag": ev.get("tag"),
            "tag_meaning": str(ev.get("tag_meaning") or "")[:120],
            "tf": ev.get("tf"),
            "factors": list(ev.get("factors") or [])[:6],
        }
    return meta


def _load_entries_incremental():
    """基于 (mtime_ns, size) 的增量索引加载 entries/*.json，避免全量重复解析。"""
    entries_dir = Path(D_KNOWLEDGE_ENTRIES)
    stats = {"total": 0, "parsed": 0, "cached": 0, "pruned": 0}
    if not entries_dir.exists():
        return [], stats

    disk_files = []
    try:
        with os.scandir(entries_dir) as it:
            for de in it:
                if de.name.endswith(".json") and de.is_file():
                    try:
                        st = de.stat()
                        disk_files.append((de.name, de.path, int(st.st_mtime_ns), int(st.st_size)))
                    except OSError:
                        continue
    except OSError as e:
        log.warning("扫描知识条目目录失败: %s", e)
        return [], stats

    disk_files.sort(key=lambda x: x[0])
    idx_path = _entries_index_path()
    raw_idx = read_json(idx_path, {})
    dir_key = str(entries_dir.resolve())
    prev_map = {}
    if isinstance(raw_idx, dict) and raw_idx.get("entries_dir") == dir_key:
        if isinstance(raw_idx.get("entries"), dict):
            prev_map = raw_idx["entries"]

    new_map = {}
    entries = []
    dirty = not idx_path.exists() or not isinstance(raw_idx, dict) or raw_idx.get("entries_dir") != dir_key
    for fname, fpath, mtime_ns, size in disk_files:
        rec = prev_map.get(fname)
        if (isinstance(rec, dict)
                and rec.get("mtime_ns") == mtime_ns
                and rec.get("size") == size
                and isinstance(rec.get("meta"), dict)):
            meta = rec["meta"]
            stats["cached"] += 1
        else:
            parsed = read_json(fpath)
            meta = _compact_entry_meta(parsed, fname)
            stats["parsed"] += 1
            dirty = True
        if meta:
            new_map[fname] = {"mtime_ns": mtime_ns, "size": size, "meta": meta}
            entries.append(meta)

    pruned = len(set(prev_map) - set(new_map))
    stats["pruned"] = pruned
    stats["total"] = len(entries)
    if pruned > 0:
        dirty = True

    if dirty:
        try:
            idx_path.parent.mkdir(parents=True, exist_ok=True)
            write_json_atomic(idx_path, {
                "version": 1,
                "entries_dir": dir_key,
                "entries": new_map,
            })
        except OSError as e:
            log.warning("写入增量条目索引失败（不影响主流程）: %s", e)

    return entries, stats


def load_entries(limit=None):
    entries, _stats = _load_entries_incremental()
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


def _infer_surface_family(item):
    if isinstance(item, dict):
        fam = str(item.get("family") or "").strip()
        if fam:
            return fam.lower()
        fid = str(item.get("factor") or item.get("name") or "").strip()
    else:
        fid = str(item or "").strip()
    base = fid.split("@", 1)[0].strip().lower()
    norm = re.sub(r"_v\d+.*$", "", base)
    return norm.split("_", 1)[0].strip() or base or "unknown"


def _is_high_signal_entry(e):
    fm = e.get("factor_meta") if isinstance(e.get("factor_meta"), dict) else {}
    return (
        e.get("source") == "research"
        or fm.get("status") in ("active", "validated")
        or bool(fm.get("signal_ref"))
    )


def _select_distilled_cards(entries, max_cards=_HIGH_SIGNAL_MAX_CARDS):
    """去重后挑选高信号与最新条目，防止把数千张重复 OHLCV 卡整库倾倒进 prompt。"""
    non_struct = [e for e in entries if not e.get("evidence") and e.get("family") != "组合结构失效"]
    selected = []
    seen = set()

    # 1. 高信号基准卡片优先（research / active / validated / signal_ref）
    for e in sorted(non_struct, key=lambda x: (-_safe_int(x.get("cycle"), 0), str(x.get("name") or ""))):
        if not _is_high_signal_entry(e):
            continue
        key = str(e.get("name") or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        selected.append(e)
        if len(selected) >= max_cards // 2:
            break

    # 2. 补充近期最新条目（按 cycle 降序）
    for e in sorted(non_struct, key=lambda x: (-_safe_int(x.get("cycle"), 0), str(x.get("name") or ""))):
        if len(selected) >= max_cards:
            break
        key = str(e.get("name") or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        selected.append(e)
    return selected


def _load_research_briefs():
    raw = read_json(_research_briefs_path(), [])
    if isinstance(raw, dict):
        raw = raw.get("briefs") or []
    if not isinstance(raw, list):
        return []
    return [b for b in raw if isinstance(b, dict) and b.get("topic")]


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
    seen_plugins = {
        e.get("factor_meta", {}).get("signal_ref")
        for e in factor_cards
        if e.get("factor_meta", {}).get("signal_ref")
    }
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
    lines.append("## 1. 因子资产全景表 (Factor Summary Matrix - Distilled)")
    lines.append("")
    lines.append("| 因子标识 (Factor ID) | 家族 (Family) | 类型 (Type) | 表达式概要 (Formula Summary) | 适用周期 (TFs) | 适用市场状态 (Market State) | 状态 (Status) |")
    lines.append("|---|---|---|---|---|---|---|")

    distilled_cards = _select_distilled_cards(factor_cards, max_cards=_FACTOR_LIB_MAX_CARDS)
    _fe_factors, _fe_meta = None, {}
    if factor_eval is None:
        _fe_factors, _fe_meta = load_factor_eval()
    elif isinstance(factor_eval, (dict, list)):
        _fe_factors, _fe_meta = _parse_factor_eval(factor_eval)

    active_names = []
    if _fe_factors:
        for item in _fe_factors:
            base = str(item.get("factor") or item.get("name") or "").split("@")[0]
            if base and base not in active_names:
                active_names.append(base)
    reg_items = []
    reg_dict = registry or {}
    for key in active_names:
        if key in reg_dict:
            reg_items.append((key, reg_dict[key]))
    for key, pinfo in sorted(reg_dict.items()):
        if len(reg_items) >= _FACTOR_LIB_MAX_PLUGINS:
            break
        if key not in active_names:
            reg_items.append((key, pinfo))

    for key, pinfo in reg_items[:_FACTOR_LIB_MAX_PLUGINS]:
        fam = str(pinfo.get("family") or ("WorldQuant 101 改编族" if key.startswith("alpha101_") else "微观结构/订单流量能族"))
        ftype = "离散/连续"
        f_summary = (pinfo.get("rationale", "")[:35] or f"Plugin {key}").replace("|", "/")
        tfs = "15m, 1h, 4h"
        ms = str(pinfo.get("market_state", "vol_expand, trend_reversal")).replace("|", "/")
        stat = "active"
        lines.append(f"| `{key}` | {fam} | {ftype} | {f_summary} | {tfs} | {ms} | {stat} |")

    for e in distilled_cards:
        fm = e.get("factor_meta", {})
        fid = fm.get("signal_ref") or e.get("name", "")
        fam = e.get("family", "未分类")
        ftype = fm.get("factor_type", "discrete")
        f_summary = (fm.get("formula", "") or e.get("idea", ""))[:40].replace("|", "/")
        tfs = ", ".join(fm.get("suitable_timeframes", ["15m", "1h", "4h"]))
        ms = str(e.get("market_state", fm.get("market_state", "全市场状态"))).replace("|", "/")
        stat = fm.get("status", "active")
        lines.append(f"| `{fid}` | {fam} | {ftype} | {f_summary} | {tfs} | {ms} | {stat} |")

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 2. 因子家族与卡片详情 (High-Signal & Active Cards)")
    lines.append("")

    by_family = defaultdict(list)
    for key, pinfo in reg_items[:_FACTOR_LIB_MAX_PLUGINS]:
        fam = str(pinfo.get("family") or ("WorldQuant 101 改编因子族 (Formulaic Alpha 101)" if key.startswith("alpha101_") else "订单流与微观结构量能族 (Order Flow & Microstructure)"))
        by_family[fam].append({
            "name": key,
            "formula": pinfo.get("rationale", f"Plugin {key}"),
            "data_dep": ["open", "high", "low", "close", "volume", "taker_buy"] if pinfo.get("sig_args", 5) >= 7 else ["open", "high", "low", "close", "volume"],
            "params": pinfo.get("params", []),
            "market_state": pinfo.get("market_state", "未标注"),
            "invalidation": pinfo.get("invalidation", "未标注"),
            "plugin": f"trading/agent/signals_custom/{pinfo.get('file', key + '.py')}"
        })

    for e in distilled_cards:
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


def _render_selection_surface_summary(fe_factors, fe_meta):
    lines = ["## 1. 活跃因子选择面摘要 (Active Selection Surface)", ""]
    if not fe_factors:
        lines.append("（本轮无实证选择面数据 —— factor_eval.json 缺失或为空）")
        lines.append("")
        return lines

    tf_counts = Counter()
    fam_counts = Counter()
    for item in fe_factors:
        fid = str(item.get("factor") or item.get("name") or "")
        tf = str(item.get("best_tf") or item.get("tf") or (fid.split("@")[1] if "@" in fid else "?"))
        tf_counts[tf] += 1
        fam_counts[_infer_surface_family(item)] += 1

    tf_desc = ", ".join(f"{k}:{v}" for k, v in sorted(tf_counts.items()))
    fam_desc = ", ".join(f"{k}:{v}" for k, v in fam_counts.most_common(12))
    count_val = (fe_meta or {}).get("active_factor_count", len(fe_factors))
    lines.append(f"- **active_factor_count**: {count_val} | **周期分布 (best_tf)**: {tf_desc}")
    lines.append(f"- **家族分布**: {fam_desc}")
    if (fe_meta or {}).get("timestamp"):
        lines.append(f"- **更新时间**: {fe_meta['timestamp']}")
    lines.append("")
    lines.append("| 活跃因子 | best_tf | 家族 | IC |")
    lines.append("|---|---|---|---|")
    for item in fe_factors[:20]:
        fid = str(item.get("factor") or item.get("name") or "?")
        tf = str(item.get("best_tf") or item.get("tf") or (fid.split("@")[1] if "@" in fid else "—"))
        fam = _infer_surface_family(item)
        lines.append(f"| `{fid}` | {tf} | {fam} | {_fmt_num(item.get('ic'))} |")
    lines.append("")
    return lines


def _render_research_briefs_section(briefs):
    lines = ["## 2. 外部量化研究简报 (External Research Briefs)", ""]
    if not briefs:
        lines.append("（暂无外部研究简报）")
        lines.append("")
        return lines
    for b in briefs[-12:]:
        tfs = ", ".join(str(x) for x in (b.get("target_tfs") or []))
        deps = ", ".join(str(x) for x in (b.get("data_needed") or []))
        hint = b.get("exit_hint") or ""
        lines.append(
            f"- **{b.get('topic')}** ({b.get('source', 'search')} | {b.get('at', '')}): "
            f"{b.get('hypothesis', '')}"
            + (f" | 数据: [{deps}]" if deps else "")
            + (f" | 周期: [{tfs}]" if tfs else "")
            + (f" | 出场提示: {hint}" if hint else "")
        )
    lines.append("")
    return lines


def run(state, ctx):
    # ── 组合结构合规扫描（2026-09-12 新增；D-143b 指纹缓存避免同 population 重复扫）────
    struct_note = ""
    try:
        import combo_structure
        pop_path = Path(D_EVOLUTION) / "population.json"
        scan_state_path = Path(D_KNOWLEDGE) / "_combo_scan_state.json"
        pop_stat = None
        pop_key = None
        cache_hit = False
        if pop_path.exists():
            pop_stat = pop_path.stat()
            pop_key = str(pop_path.resolve())
            cached_scan = read_json(scan_state_path, {})
            if (isinstance(cached_scan, dict)
                    and cached_scan.get("pop_path") == pop_key
                    and cached_scan.get("mtime_ns") == int(pop_stat.st_mtime_ns)
                    and cached_scan.get("size") == int(pop_stat.st_size)):
                cache_hit = True

        if cache_hit:
            struct_note = "结构合规扫描命中缓存(population未变)"
        else:
            _findings = combo_structure.scan_population()
            if _findings:
                _wrote = combo_structure.upsert_knowledge(_findings, state.get("cycle", 0))
                struct_note = combo_structure.digest(_findings)
                if _wrote:
                    struct_note += "；已 upsert 知识条目 %d 条" % len(_wrote)
            if pop_stat is not None and pop_key is not None:
                scan_state_path.parent.mkdir(parents=True, exist_ok=True)
                write_json_atomic(scan_state_path, {
                    "pop_path": pop_key,
                    "mtime_ns": int(pop_stat.st_mtime_ns),
                    "size": int(pop_stat.st_size),
                })
    except Exception as _e:  # noqa: BLE001 —— 扫描失败不得影响知识库渲染
        struct_note = "结构合规扫描失败（已忽略）：%s" % type(_e).__name__

    entries, idx_stats = _load_entries_incremental()
    by_family = defaultdict(list)
    struct_entries = []
    for e in entries:
        if e.get("evidence") or e.get("family") == "组合结构失效":
            struct_entries.append(e)
        else:
            by_family[e.get("family", "未分类")].append(e)

    fe_factors, fe_meta = load_factor_eval()
    briefs = _load_research_briefs()
    distilled = _select_distilled_cards(entries, max_cards=_HIGH_SIGNAL_MAX_CARDS)

    lines = [
        "# 交易策略知识库",
        "",
        (f"> 更新: cycle {state['cycle']} | 条目 {len(entries)} | 家族 {len(by_family)} "
         f"| 增量解析 {idx_stats['parsed']} (缓存命中 {idx_stats['cached']})"),
        "",
    ]
    lines.extend(_render_selection_surface_summary(fe_factors, fe_meta))
    lines.extend(_render_research_briefs_section(briefs))

    lines.append("## 3. 家族与模板统计 (Family & Template Summary)")
    lines.append("")
    if by_family:
        lines.append("| 家族 | 条目数 | 最新周期 | 代表条目 |")
        lines.append("|---|---|---|---|")
        for fam in sorted(by_family):
            items = by_family[fam]
            max_cyc = max((_safe_int(x.get("cycle"), 0) for x in items), default=0)
            rep_names = ", ".join(str(x.get("name") or "")[:30] for x in items[-2:])
            lines.append(f"| {fam.replace('|', '/')} | {len(items)} | c{max_cyc} | {rep_names.replace('|', '/')} |")
    else:
        lines.append("（暂无条目）")
    lines.append("")

    if struct_entries:
        lines.append("## 4. 组合结构失效警示 (Structural Warnings)")
        lines.append("")
        for s in struct_entries[-10:]:
            ev = s.get("evidence") or {}
            fs = "+".join(str(x) for x in (ev.get("factors") or []))
            lines.append(f"- **{s.get('name', 'struct')}**: {fs} @{ev.get('tf', '?')} | {ev.get('tag', '?')} ({ev.get('tag_meaning', '')})")
        lines.append("")

    lines.append("## 5. 高信号与近期精选卡片 (High-Signal & Recent Cards)")
    lines.append("")
    dist_by_family = defaultdict(list)
    for e in distilled:
        dist_by_family[e.get("family", "未分类")].append(e)
    for family in sorted(dist_by_family):
        lines.append(f"### {family}")
        for e in dist_by_family[family]:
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

    path = Path(D_KNOWLEDGE) / "library.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")

    # Render factor_library.md
    registry = read_json(Path(D_SIGNALS_CUSTOM) / "registry.json", {})
    factor_md = render_factor_library(entries, registry, state.get("cycle", 0))
    path_factor = Path(D_KNOWLEDGE) / "factor_library.md"
    path_factor.write_text(factor_md, encoding="utf-8")

    state["knowledge_count"] = len(entries)
    return {
        "node": "knowledge", "next": "strategy",
        "digest": (f"知识库整理完成: {len(entries)}条/{len(by_family)}家族"
                   f"(增量解析{idx_stats['parsed']}/缓存{idx_stats['cached']}) → {path.name}"
                   + (f" | {struct_note}" if struct_note else "")),
        "index_stats": idx_stats,
    }
