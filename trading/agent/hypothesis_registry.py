"""Pure-stdlib Hypothesis Registry for closed-loop quant research.

Tracks external research briefs, worker hypotheses, and audit bottleneck
hypotheses from proposal -> implementation -> testing -> validation/falsification.
"""
import datetime as dt
import hashlib
import logging
import re
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union

import config
import state as state_mod

log = logging.getLogger("hypothesis_registry")

MAX_REGISTRY_ENTRIES = 200
VALID_STATUSES = (
    "proposed",
    "implementing",
    "testing",
    "validated",
    "falsified",
    "archived",
)
_STATUS_PRIORITY = {
    "validated": 0,
    "testing": 1,
    "implementing": 2,
    "proposed": 3,
    "falsified": 4,
    "archived": 5,
}
_BOTTLENECK_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "盈亏比塌陷": {
        "mechanism": "低盈亏比退场过早，需引入非对称宽止盈与状态过滤提升 Payoff",
        "exit_hint": "ATR 追踪止盈 + 放宽止盈目标至 >=2.5R，剔除震荡期微止损",
        "data_needed": ["closes", "highs", "lows", "funding", "utc_hour"],
        "target_tfs": ["15m", "1h", "4h"],
    },
    "OOS数学期望不足": {
        "mechanism": "样本外期望衰减，需以非 OHLCV 结构特征与跨周期状态门控过滤假信号",
        "exit_hint": "结合资金费率拥挤度或 BTC 领涨门控过滤低期望区段",
        "data_needed": ["funding", "btc_ret", "utc_hour"],
        "target_tfs": ["15m", "1h", "4h"],
    },
    "全样本数学期望不足": {
        "mechanism": "全样本净期望偏低，需强化信号稀疏度与高胜率/高赔率结构筛选",
        "exit_hint": "提升入场阈值与波动率状态门控，减少无效换手",
        "data_needed": ["closes", "volumes", "funding"],
        "target_tfs": ["15m", "1h", "4h"],
    },
    "条件内数学期望不足": {
        "mechanism": "特定市场状态条件内期望未达门槛，需按趋势/波动率分态重塑入场",
        "exit_hint": "仅在趋势或波动率扩张态触发入场并收紧失效平仓",
        "data_needed": ["closes", "highs", "lows", "btc_ret"],
        "target_tfs": ["15m", "1h", "4h"],
    },
    "成本压力OOS转负": {
        "mechanism": "高换手信号被手续费与滑点侵蚀，需提高信号阈值并转向 1h/4h 中低频结构",
        "exit_hint": "延长最小持仓周期至 1h/4h 级别，降低调仓频率",
        "data_needed": ["closes", "volumes", "funding"],
        "target_tfs": ["1h", "4h"],
    },
    "移动止损负偏态陷阱": {
        "mechanism": "过紧追踪止损截断趋势尾部利润，需改用结构化宽止损与非对称止盈",
        "exit_hint": "放宽追踪止损缓冲并采用分批止盈",
        "data_needed": ["closes", "highs", "lows"],
        "target_tfs": ["15m", "1h", "4h"],
    },
}


def _registry_path(path: Optional[Union[str, Path]] = None) -> Path:
    if path is not None:
        return Path(path)
    return Path(config.D_EVOLUTION) / "hypothesis_registry.json"


def _research_briefs_path(path: Optional[Union[str, Path]] = None) -> Path:
    if path is not None:
        return Path(path)
    return Path(config.D_KNOWLEDGE) / "research_briefs.json"


def _worker_hypotheses_path(path: Optional[Union[str, Path]] = None) -> Path:
    if path is not None:
        return Path(path)
    return Path(config.D_EVOLUTION) / "worker_hypotheses.json"


def _audit_path(path: Optional[Union[str, Path]] = None) -> Path:
    if path is not None:
        return Path(path)
    return Path(config.D_EVOLUTION) / "audit.json"


_ACTIVE_DEDUPE_STATUSES = ("proposed", "testing")


def factor_set_of(entry: Any) -> frozenset:
    """D-151: normalized factor-name set (stem, lowercased) used for dedupe."""
    if not isinstance(entry, dict):
        return frozenset()
    out = set()
    for f in entry.get("factors") or []:
        s = str(f or "").strip().split("@", 1)[0]
        if s:
            out.add(Path(s).stem.lower())
    return frozenset(out)


_HYP_DIRECTED_RE = re.compile(r"\[HYP-DIRECTED\]\s*(hyp_[0-9A-Za-z]+)")


def extract_directed_hyp_id(obj: Any) -> str:
    """D-151: pull `hyp_xxx` from a `[HYP-DIRECTED] hyp_xxx: ...` tag (str or spec dict)."""
    if isinstance(obj, dict):
        if obj.get("hyp_id"):
            return str(obj["hyp_id"]).strip()
        spec = obj.get("spec") if isinstance(obj.get("spec"), dict) else {}
        texts = [obj.get("rationale"), spec.get("rationale"), obj.get("lineage"), obj.get("key")]
    else:
        texts = [obj]
    for t in texts:
        m = _HYP_DIRECTED_RE.search(str(t or ""))
        if m:
            return m.group(1)
    return ""


def _pending_path(path: Optional[Union[str, Path]] = None) -> Path:
    return _registry_path(path).parent / "hyp_directed_pending.json"


def register_directed_spec(
    hyp_id: str,
    cycle: int = 0,
    spec_key: str = "",
    path: Optional[Union[str, Path]] = None,
) -> None:
    """D-151: remember a directed spec issued this cycle; settled by sync_cycle.

    Any directed spec that never reaches a final verdict (eliminated in challenge /
    optimize / worker_pipeline / control / slot competition) is booked as a failed trial.
    """
    hid = str(hyp_id or "").strip()
    if not hid:
        return
    p = _pending_path(path)
    raw = state_mod.read_json(p, [])
    items = raw if isinstance(raw, list) else []
    cyc = _safe_int(cycle, 0)
    if any(isinstance(x, dict) and x.get("hyp_id") == hid and _safe_int(x.get("cycle")) == cyc for x in items):
        return  # same hyp, same cycle → one trial
    items.append({"hyp_id": hid, "cycle": cyc, "spec_key": str(spec_key or "")[:300]})
    p.parent.mkdir(parents=True, exist_ok=True)
    state_mod.write_json_atomic(p, items[-200:])


def _settle_directed_pending(
    final_ids: Set[str],
    cycle: int,
    path: Optional[Union[str, Path]] = None,
) -> int:
    """Book pending directed specs with no final verdict as prestage failures (by id only)."""
    p = _pending_path(path)
    raw = state_mod.read_json(p, [])
    items = [x for x in (raw if isinstance(raw, list) else []) if isinstance(x, dict)]
    if not items:
        return 0
    booked = 0
    done: Set[str] = set()
    for x in items:
        hid = str(x.get("hyp_id") or "").strip()
        if not hid or hid in final_ids or hid in done:
            continue
        done.add(hid)
        try:
            res = record_trial_outcome(
                hid,
                passed=False,
                reason=f"prestage:未进入终审(challenge/optimize/worker_pipeline/control淘汰)@c{_safe_int(x.get('cycle'))}",
                cycle=cycle,
                path=path,
                match_factors=False,
            )
            booked += len(res)
        except Exception as e:  # noqa: BLE001
            log.warning("D-151 prestage accounting failed for %s (non-fatal): %s", hid, e)
    state_mod.write_json_atomic(p, [])
    return booked


def _norm_text(val: Any) -> str:
    return re.sub(r"\s+", " ", str(val or "").strip().lower())


def _make_id(topic: str, fallback: str = "") -> str:
    key = _norm_text(topic) or _norm_text(fallback) or "hypothesis"
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:10]
    return f"hyp_{digest}"


def _clean_str_list(vals: Any, limit: int = 16, max_len: int = 80) -> List[str]:
    if isinstance(vals, str):
        raw_items = [vals]
    elif isinstance(vals, (list, tuple, set)):
        raw_items = list(vals)
    else:
        return []
    out: List[str] = []
    seen: Set[str] = set()
    for item in raw_items:
        s = str(item or "").strip()[:max_len]
        if s and s not in seen:
            seen.add(s)
            out.append(s)
        if len(out) >= limit:
            break
    return out


def _safe_int(val: Any, default: int = 0) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _safe_float(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    if f != f:  # NaN guard
        return None
    return f


def _normalize_entry(raw: Dict[str, Any], default_cycle: int = 0) -> Dict[str, Any]:
    topic = str(raw.get("topic") or "").strip()[:160]
    hypothesis = str(raw.get("hypothesis") or raw.get("idea") or "").strip()[:320]
    mechanism = str(raw.get("mechanism") or "").strip()[:260]
    if not topic and hypothesis:
        topic = hypothesis[:120]
    if not hypothesis and topic:
        hypothesis = topic
    hyp_id = str(raw.get("id") or "").strip()
    if not hyp_id:
        hyp_id = _make_id(topic, hypothesis or mechanism)
    status = str(raw.get("status") or "proposed").strip().lower()
    if status not in VALID_STATUSES:
        status = "proposed"
    created_cycle = _safe_int(raw.get("created_cycle"), default_cycle)
    updated_cycle = _safe_int(raw.get("updated_cycle"), created_cycle)
    signal_file = str(raw.get("signal_file") or "").strip()
    factors = _clean_str_list(raw.get("factors") or [], limit=16, max_len=80)
    if signal_file:
        stem = Path(signal_file).stem
        if stem and stem not in factors:
            factors.append(stem)
    return {
        "id": hyp_id,
        "topic": topic,
        "hypothesis": hypothesis,
        "source": str(raw.get("source") or "unknown").strip()[:60],
        "mechanism": mechanism,
        "factors": factors,
        "data_needed": _clean_str_list(raw.get("data_needed") or [], limit=12, max_len=40),
        "target_tfs": _clean_str_list(raw.get("target_tfs") or ["15m", "1h", "4h"], limit=6, max_len=12),
        "exit_hint": str(raw.get("exit_hint") or "").strip()[:200],
        "paper_refs": _clean_str_list(raw.get("paper_refs") or [], limit=10, max_len=60),
        "status": status,
        "created_cycle": created_cycle,
        "updated_cycle": updated_cycle,
        "trials": max(0, _safe_int(raw.get("trials"), 0)),
        "failures": max(0, _safe_int(raw.get("failures"), 0)),
        "successes": max(0, _safe_int(raw.get("successes"), 0)),
        "best_oos_e": _safe_float(raw.get("best_oos_e")),
        "falsified_reason": str(raw.get("falsified_reason") or "").strip()[:200],
        "signal_file": signal_file,
    }


def _cap_entries(items: List[Dict[str, Any]], cap: int = MAX_REGISTRY_ENTRIES) -> List[Dict[str, Any]]:
    if len(items) <= cap:
        return items
    indexed = list(enumerate(items))
    indexed.sort(
        key=lambda pair: (
            _STATUS_PRIORITY.get(pair[1].get("status", "archived"), 9),
            -_safe_int(pair[1].get("updated_cycle"), 0),
            -_safe_int(pair[1].get("created_cycle"), 0),
            -pair[0],
        )
    )
    keep_idx = {idx for idx, _ in indexed[:cap]}
    return [item for idx, item in enumerate(items) if idx in keep_idx]


def load_registry(path: Optional[Union[str, Path]] = None) -> List[Dict[str, Any]]:
    """Load and normalize the hypothesis registry list."""
    p = _registry_path(path)
    raw = state_mod.read_json(p, [])
    if isinstance(raw, dict):
        raw = raw.get("hypotheses") or raw.get("items") or []
    if not isinstance(raw, list):
        return []
    out: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        norm = _normalize_entry(item)
        if not norm["topic"] and not norm["hypothesis"]:
            continue
        if norm["id"] in seen_ids:
            continue
        seen_ids.add(norm["id"])
        out.append(norm)
    return out


def save_registry(
    items: Sequence[Dict[str, Any]],
    path: Optional[Union[str, Path]] = None,
) -> List[Dict[str, Any]]:
    """Normalize, deduplicate, cap to 200 entries, and atomically persist registry."""
    p = _registry_path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    by_id: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []
    for item in items or ():
        if not isinstance(item, dict):
            continue
        norm = _normalize_entry(item)
        if not norm["topic"] and not norm["hypothesis"]:
            continue
        hid = norm["id"]
        if hid not in by_id:
            order.append(hid)
        by_id[hid] = norm
    deduped = [by_id[hid] for hid in order]
    capped = _cap_entries(deduped, cap=MAX_REGISTRY_ENTRIES)
    state_mod.write_json_atomic(p, capped)
    return capped


def _parse_ts(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    if isinstance(val, (int, float)):
        return float(val)
    try:
        s = str(val).strip().replace("Z", "+00:00")
        parsed = dt.datetime.fromisoformat(s)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.timestamp()
    except (TypeError, ValueError):
        return None


def needs_research_refresh(
    max_age_s: float = 43200,
    research_briefs_path: Optional[Union[str, Path]] = None,
) -> bool:
    """Return True if research_briefs.json is missing, empty, or stale (> max_age_s)."""
    bp = _research_briefs_path(research_briefs_path)
    if not bp.exists():
        return True
    raw = state_mod.read_json(bp, [])
    if isinstance(raw, dict):
        raw = raw.get("briefs") or []
    if not isinstance(raw, list) or not raw:
        return True
    newest_ts: Optional[float] = None
    for item in raw:
        if not isinstance(item, dict):
            continue
        ts = _parse_ts(item.get("at") or item.get("ts") or item.get("timestamp"))
        if ts is not None and (newest_ts is None or ts > newest_ts):
            newest_ts = ts
    if newest_ts is None:
        return True
    return (time.time() - newest_ts) > float(max_age_s)


def _detect_audit_bottlenecks(
    audit_recs: Any,
    existing: Sequence[Dict[str, Any]],
    cycle: int,
) -> List[Dict[str, Any]]:
    if not isinstance(audit_recs, list) or not audit_recs:
        return []
    counts: Dict[str, int] = {}
    recent = [r for r in audit_recs[-100:] if isinstance(r, dict)]
    for rec in recent:
        act = str(rec.get("action") or "").strip().lower()
        if "reject" not in act:
            continue
        why = str(rec.get("why") or rec.get("reason") or "").strip()
        if not why:
            continue
        matched_known = False
        for pat in _BOTTLENECK_TEMPLATES:
            if pat in why:
                counts[pat] = counts.get(pat, 0) + 1
                matched_known = True
        if not matched_known:
            prefix = re.split(r"[(:：]", why, maxsplit=1)[0].strip()[:40]
            if prefix:
                counts[prefix] = counts.get(prefix, 0) + 1

    active_texts = [
        " ".join(
            [
                str(e.get("topic") or ""),
                str(e.get("hypothesis") or ""),
                str(e.get("mechanism") or ""),
            ]
        ).lower()
        for e in existing
        if e.get("status") in ("proposed", "implementing", "testing")
    ]

    out: List[Dict[str, Any]] = []
    for pat, cnt in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if cnt < 3:
            continue
        pat_low = pat.lower()
        if any(pat_low in txt for txt in active_texts):
            continue
        tpl = _BOTTLENECK_TEMPLATES.get(pat, {})
        topic = f"瓶颈突破:{pat}"
        mech = str(tpl.get("mechanism") or f"连续{cnt}次因[{pat}]被终审拒绝，需调整结构或引入门控突破")
        out.append(
            _normalize_entry(
                {
                    "topic": topic,
                    "hypothesis": f"针对近期高频终审瓶颈[{pat}]({cnt}次): {mech}",
                    "source": "audit_bottleneck",
                    "mechanism": mech,
                    "factors": [],
                    "data_needed": tpl.get("data_needed") or ["closes", "funding"],
                    "target_tfs": tpl.get("target_tfs") or ["15m", "1h", "4h"],
                    "exit_hint": tpl.get("exit_hint") or "优化止盈止损结构或增加状态门控",
                    "paper_refs": [],
                    "status": "proposed",
                    "created_cycle": cycle,
                    "updated_cycle": cycle,
                },
                default_cycle=cycle,
            )
        )
    return out


def ingest_from_sources(
    cycle: int = 0,
    research_briefs_path: Optional[Union[str, Path]] = None,
    worker_hypotheses_path: Optional[Union[str, Path]] = None,
    audit_path: Optional[Union[str, Path]] = None,
    path: Optional[Union[str, Path]] = None,
) -> Dict[str, int]:
    """Ingest and deduplicate hypotheses from research_briefs, worker_hypotheses, and audit."""
    reg = load_registry(path=path)
    seen_ids: Set[str] = {e["id"] for e in reg}
    seen_topics: Set[str] = {_norm_text(e.get("topic")) for e in reg if _norm_text(e.get("topic"))}
    # D-151: active (proposed/testing) factor-set dedupe
    seen_fsets: Set[frozenset] = {
        fs for fs in (factor_set_of(e) for e in reg if e.get("status") in _ACTIVE_DEDUPE_STATUSES) if fs
    }
    cyc = _safe_int(cycle, 0)
    added = 0

    def _try_add(candidate: Dict[str, Any]) -> None:
        nonlocal added
        norm = _normalize_entry(candidate, default_cycle=cyc)
        if not norm["topic"] and not norm["hypothesis"]:
            return
        nt = _norm_text(norm["topic"])
        if norm["id"] in seen_ids or (nt and nt in seen_topics):
            return
        fs = factor_set_of(norm)
        if fs and fs in seen_fsets:
            return
        seen_ids.add(norm["id"])
        if nt:
            seen_topics.add(nt)
        if fs:
            seen_fsets.add(fs)
        reg.append(norm)
        added += 1

    # 1) research_briefs.json
    bp = _research_briefs_path(research_briefs_path)
    raw_briefs = state_mod.read_json(bp, [])
    if isinstance(raw_briefs, dict):
        raw_briefs = raw_briefs.get("briefs") or []
    if isinstance(raw_briefs, list):
        for b in raw_briefs:
            if not isinstance(b, dict):
                continue
            topic = str(b.get("topic") or "").strip()
            hyp = str(b.get("hypothesis") or b.get("idea") or "").strip()
            if not topic and not hyp:
                continue
            src = str(b.get("source") or "research").strip()
            if "research" not in src.lower() and "chat_search" not in src.lower():
                src = f"research:{src}"
            _try_add(
                {
                    "topic": topic or hyp[:120],
                    "hypothesis": hyp or topic,
                    "source": src,
                    "mechanism": str(b.get("mechanism") or hyp or "").strip(),
                    "factors": b.get("factors") or [],
                    "data_needed": b.get("data_needed") or [],
                    "target_tfs": b.get("target_tfs") or ["15m", "1h", "4h"],
                    "exit_hint": b.get("exit_hint") or "",
                    "paper_refs": b.get("paper_refs") or [],
                    "status": "proposed",
                    "created_cycle": _safe_int(b.get("cycle"), cyc),
                    "updated_cycle": cyc,
                }
            )

    # 2) worker_hypotheses.json
    wp = _worker_hypotheses_path(worker_hypotheses_path)
    raw_wh = state_mod.read_json(wp, [])
    if isinstance(raw_wh, dict):
        raw_wh = raw_wh.get("hypotheses") or []
    if isinstance(raw_wh, list):
        for wh in raw_wh:
            if isinstance(wh, str):
                txt = wh.strip()
                if not txt:
                    continue
                _try_add(
                    {
                        "topic": txt[:120],
                        "hypothesis": txt,
                        "source": "worker",
                        "mechanism": txt,
                        "status": "proposed",
                        "created_cycle": cyc,
                        "updated_cycle": cyc,
                    }
                )
                continue
            if not isinstance(wh, dict):
                continue
            name = str(wh.get("topic") or wh.get("name") or "").strip()
            mech = str(wh.get("mechanism") or wh.get("idea") or "").strip()
            hyp = str(wh.get("hypothesis") or mech or name).strip()
            if not name and not hyp:
                continue
            data_needed = wh.get("data_needed")
            if not data_needed and wh.get("data_source"):
                data_needed = [str(wh["data_source"]).strip()]
            target_tfs = wh.get("target_tfs")
            if not target_tfs and (wh.get("target_tf") or wh.get("tf")):
                target_tfs = [str(wh.get("target_tf") or wh.get("tf")).strip()]
            wh_cyc = _safe_int(wh.get("cycle"), cyc)
            _try_add(
                {
                    "topic": name or hyp[:120],
                    "hypothesis": hyp,
                    "source": str(wh.get("source") or "worker").strip(),
                    "mechanism": mech or hyp,
                    "factors": wh.get("factors") or ([] if not wh.get("factor") else [wh.get("factor")]),
                    "data_needed": data_needed or [],
                    "target_tfs": target_tfs or ["15m", "1h", "4h"],
                    "exit_hint": wh.get("exit_hint") or "",
                    "paper_refs": wh.get("paper_refs") or [],
                    "status": "proposed",
                    "created_cycle": wh_cyc,
                    "updated_cycle": cyc,
                }
            )

    # 3) audit.json recurring bottlenecks
    ap = _audit_path(audit_path)
    raw_audit = state_mod.read_json(ap, [])
    for bn in _detect_audit_bottlenecks(raw_audit, reg, cyc):
        _try_add(bn)

    if added > 0:
        reg = save_registry(reg, path=path)
    return {"added": added, "total": len(reg)}


def next_proposed(limit: int = 3, path: Optional[Union[str, Path]] = None) -> List[Dict[str, Any]]:
    """Return top proposed hypotheses, prioritizing external research/worker with refs or data."""
    reg = load_registry(path=path)
    proposed = [e for e in reg if e.get("status") == "proposed"]

    def _score(e: Dict[str, Any]) -> Tuple[int, int, int, int, int]:
        src = str(e.get("source") or "").lower()
        is_ext = 1 if any(k in src for k in ("research", "worker", "chat_search", "arxiv")) else 0
        has_refs = 1 if e.get("paper_refs") else 0
        has_data = 1 if e.get("data_needed") else 0
        return (
            1 if (is_ext and (has_refs or has_data)) else 0,
            is_ext,
            has_refs + has_data,
            _safe_int(e.get("updated_cycle"), 0),
            _safe_int(e.get("created_cycle"), 0),
        )

    proposed.sort(key=_score, reverse=True)
    return proposed[: max(0, int(limit))]


def mark_implementing(
    hyp_id: str,
    cycle: int = 0,
    path: Optional[Union[str, Path]] = None,
) -> Optional[Dict[str, Any]]:
    """Mark a hypothesis as currently being implemented."""
    reg = load_registry(path=path)
    target = None
    for entry in reg:
        if entry.get("id") == hyp_id:
            entry["status"] = "implementing"
            entry["updated_cycle"] = _safe_int(cycle, 0)
            target = entry
            break
    if target is not None:
        save_registry(reg, path=path)
    return target


def mark_testing(
    hyp_id: str,
    signal_file: str = "",
    cycle: int = 0,
    path: Optional[Union[str, Path]] = None,
    factors: Optional[Iterable[str]] = None,
) -> Optional[Dict[str, Any]]:
    """Mark a hypothesis as testing and bind its compiled signal_file/factor stem.

    `factors`（P2-4/P2-5）：strategy 定向 spec 直接用内置/结构因子时，回填因子名，
    使 sync_cycle 能按因子名把 trials 结果匹配回本假设（否则 factors 永为 []）。
    """
    reg = load_registry(path=path)
    target = None
    sig = str(signal_file or "").strip()
    stem = Path(sig).stem if sig else ""
    extra = _clean_str_list(list(factors or []), limit=16, max_len=80)
    for entry in reg:
        if entry.get("id") == hyp_id:
            entry["status"] = "testing"
            entry["updated_cycle"] = _safe_int(cycle, 0)
            entry.setdefault("factors", [])
            if sig:
                entry["signal_file"] = sig
            if stem and stem not in entry["factors"]:
                entry["factors"].append(stem)
            for f in extra:
                if f not in entry["factors"]:
                    entry["factors"].append(f)
            target = entry
            break
    if target is not None:
        save_registry(reg, path=path)
    return target


def _factor_stem(name: Any) -> str:
    raw = str(name or "").strip().split("@", 1)[0]
    if not raw:
        return ""
    return Path(raw).stem.lower()


def record_trial_outcome(
    hyp_id_or_factors: Union[str, Iterable[str]],
    passed: bool,
    oos_e: Optional[float] = None,
    reason: str = "",
    cycle: int = 0,
    falsify_after: int = 3,
    path: Optional[Union[str, Path]] = None,
    match_factors: bool = True,
) -> List[Dict[str, Any]]:
    """Record a backtest/gate trial outcome against matching hypotheses.

    D-151: `match_factors=False` → id-only matching (prestage accounting, avoids collisions).

    Matches by explicit hypothesis id or overlapping factor names / signal_file stem.
    Promotes to 'validated' on pass; falsifies after `falsify_after` consecutive
    failures when `successes == 0`.
    """
    if isinstance(hyp_id_or_factors, str):
        tokens = [hyp_id_or_factors.strip()] if hyp_id_or_factors.strip() else []
    elif isinstance(hyp_id_or_factors, Iterable):
        tokens = [str(x).strip() for x in hyp_id_or_factors if str(x).strip()]
    else:
        tokens = []
    if not tokens:
        return []

    id_set = set(tokens)
    factor_set = {_factor_stem(t) for t in tokens if _factor_stem(t)}
    reg = load_registry(path=path)
    matched: List[Dict[str, Any]] = []
    cyc = _safe_int(cycle, 0)
    oos_val = _safe_float(oos_e)
    thr = max(1, int(falsify_after or 3))

    for entry in reg:
        if entry.get("status") == "archived":
            continue
        entry_factors = {_factor_stem(f) for f in (entry.get("factors") or []) if _factor_stem(f)}
        sig_stem = _factor_stem(entry.get("signal_file"))
        if sig_stem:
            entry_factors.add(sig_stem)
        is_match = (entry.get("id") in id_set) or (match_factors and bool(factor_set & entry_factors))
        if not is_match:
            continue

        entry["trials"] = _safe_int(entry.get("trials"), 0) + 1
        entry["updated_cycle"] = cyc
        if oos_val is not None:
            prev_best = _safe_float(entry.get("best_oos_e"))
            if prev_best is None or oos_val > prev_best:
                entry["best_oos_e"] = round(oos_val, 6)

        if passed:
            entry["successes"] = _safe_int(entry.get("successes"), 0) + 1
            entry["status"] = "validated"
        else:
            entry["failures"] = _safe_int(entry.get("failures"), 0) + 1
            if entry["failures"] >= thr and _safe_int(entry.get("successes"), 0) == 0:
                entry["status"] = "falsified"
                entry["falsified_reason"] = str(reason or "failed_trials").strip()[:200]
        matched.append(entry)

    if matched:
        save_registry(reg, path=path)
    return matched


def falsified_factors_and_mechanisms(path: Optional[Union[str, Path]] = None) -> Dict[str, Any]:
    """Return known falsified factor names, mechanisms, and topics to avoid repeating failures."""
    reg = load_registry(path=path)
    factors: Set[str] = set()
    mechanisms: Set[str] = set()
    topics: List[str] = []
    seen_topics: Set[str] = set()
    for entry in reg:
        if entry.get("status") != "falsified":
            continue
        for f in entry.get("factors") or []:
            fs = str(f).strip()
            if fs:
                factors.add(fs)
        sig = str(entry.get("signal_file") or "").strip()
        if sig:
            factors.add(Path(sig).stem)
        mech = str(entry.get("mechanism") or "").strip()
        if mech:
            mechanisms.add(mech)
        top = str(entry.get("topic") or "").strip()
        if top and top not in seen_topics:
            seen_topics.add(top)
            topics.append(top)
    return {"factors": factors, "mechanisms": mechanisms, "topics": topics}


def _extract_factors_from_obj(obj: Any) -> List[str]:
    if not isinstance(obj, dict):
        return []
    out: List[str] = []
    seen: Set[str] = set()

    def _add(val: Any) -> None:
        s = str(val or "").strip().split("@", 1)[0]
        if s and s not in seen:
            seen.add(s)
            out.append(s)

    for f in obj.get("factors") or []:
        _add(f.get("name") if isinstance(f, dict) else f)
    spec = obj.get("spec") if isinstance(obj.get("spec"), dict) else obj
    params = spec.get("params") if isinstance(spec.get("params"), dict) else {}
    for f in params.get("factors") or spec.get("factors") or []:
        _add(f.get("name") if isinstance(f, dict) else f)
    if spec.get("signal_file"):
        _add(Path(str(spec["signal_file"])).stem)
    return out


def _extract_oos_e(obj: Any) -> Optional[float]:
    if not isinstance(obj, dict):
        return None
    if obj.get("oos_e") is not None:
        return _safe_float(obj.get("oos_e"))
    m = obj.get("metrics") if isinstance(obj.get("metrics"), dict) else obj
    for key in (
        "oos_net_expected_payoff",
        "oos_expected_payoff_r",
        "net_expected_payoff",
        "oos_sharpe",
    ):
        if m.get(key) is not None:
            val = _safe_float(m.get(key))
            if val is not None:
                return val
    return None


def sync_cycle(
    state: Optional[Dict[str, Any]],
    pop: Optional[Sequence[Dict[str, Any]]],
    newly_validated: Optional[Sequence[Any]] = None,
    rejected: Optional[Sequence[Any]] = None,
    path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Synchronize current-cycle validation/rejection outcomes and ingest new sources."""
    cyc = _safe_int((state or {}).get("cycle"), 0)
    pop_by_key = {
        str(e.get("key") or ""): e
        for e in (pop or ())
        if isinstance(e, dict) and e.get("key")
    }
    validated_recorded = 0
    rejected_recorded = 0
    _final_touched_ids: Set[str] = set()  # D-151: hyps with a final verdict this cycle

    for item in newly_validated or ():
        if isinstance(item, dict):
            targets: List[str] = []
            if item.get("hyp_id"):
                targets.append(str(item["hyp_id"]))
            targets.extend(_extract_factors_from_obj(item))
            if targets:
                res = record_trial_outcome(
                    targets,
                    passed=True,
                    oos_e=_extract_oos_e(item),
                    reason=str(item.get("supervisor_reason") or "validated"),
                    cycle=cyc,
                    path=path,
                )
                validated_recorded += len(res)
                _final_touched_ids.update(str(e.get("id")) for e in res)
        elif isinstance(item, str) and item.strip():
            entry = pop_by_key.get(item.strip())
            targets = _extract_factors_from_obj(entry) if entry else [item.strip()]
            res = record_trial_outcome(
                targets,
                passed=True,
                oos_e=_extract_oos_e(entry),
                reason="validated",
                cycle=cyc,
                path=path,
            )
            validated_recorded += len(res)
            _final_touched_ids.update(str(e.get("id")) for e in res)

    for item in rejected or ():
        if isinstance(item, dict):
            targets = []
            if item.get("hyp_id"):
                targets.append(str(item["hyp_id"]))
            targets.extend(_extract_factors_from_obj(item))
            if targets:
                res = record_trial_outcome(
                    targets,
                    passed=False,
                    oos_e=_extract_oos_e(item),
                    reason=str(item.get("reason") or item.get("why") or "rejected"),
                    cycle=cyc,
                    path=path,
                )
                rejected_recorded += len(res)
                _final_touched_ids.update(str(e.get("id")) for e in res)
        elif isinstance(item, str) and item.strip():
            raw_s = item.strip()
            if "(" in raw_s and raw_s.endswith(")"):
                key_part, why_part = raw_s.split("(", 1)
                key_part = key_part.strip()
                why_part = why_part[:-1].strip()
            else:
                key_part, why_part = raw_s, raw_s
            entry = pop_by_key.get(key_part)
            if entry:
                targets = _extract_factors_from_obj(entry)
                oos_e = _extract_oos_e(entry)
            else:
                targets = [tok for tok in re.split(r"[@+,\s]+", key_part) if tok]
                oos_e = None
            if targets:
                res = record_trial_outcome(
                    targets,
                    passed=False,
                    oos_e=oos_e,
                    reason=why_part,
                    cycle=cyc,
                    path=path,
                )
                rejected_recorded += len(res)
                _final_touched_ids.update(str(e.get("id")) for e in res)

    # D-151: directed specs that never reached the final gate → prestage failure (id-only).
    # Hyps already touched by final verdicts this cycle are excluded (no double count).
    prestage_recorded = 0
    try:
        final_ids: Set[str] = set(_final_touched_ids)
        for item in list(newly_validated or ()) + list(rejected or ()):
            hid = extract_directed_hyp_id(item)
            if hid:
                final_ids.add(hid)
        prestage_recorded = _settle_directed_pending(final_ids, cyc, path=path)
    except Exception as e:  # noqa: BLE001
        log.warning("D-151 prestage settle failed (non-fatal): %s", e)

    ingested = ingest_from_sources(cycle=cyc, path=path)
    return {
        "validated_recorded": validated_recorded,
        "rejected_recorded": rejected_recorded,
        "prestage_recorded": prestage_recorded,
        "ingested": ingested,
    }


def registry_summary(path: Optional[Union[str, Path]] = None) -> Dict[str, Any]:
    """Return a concise JSON-serializable summary for CEO/daily report."""
    reg = load_registry(path=path)
    by_status: Dict[str, int] = {}
    for entry in reg:
        st = str(entry.get("status") or "proposed")
        by_status[st] = by_status.get(st, 0) + 1

    top_prop = [
        {
            "id": e["id"],
            "topic": e["topic"],
            "source": e["source"],
            "factors": list(e.get("factors") or []),
            "target_tfs": list(e.get("target_tfs") or []),
        }
        for e in next_proposed(limit=5, path=path)
    ]

    val_items = [e for e in reg if e.get("status") == "validated"]
    val_items.sort(key=lambda e: (-_safe_int(e.get("updated_cycle"), 0), -_safe_int(e.get("created_cycle"), 0)))
    recent_validated = [
        {
            "id": e["id"],
            "topic": e["topic"],
            "best_oos_e": e.get("best_oos_e"),
            "updated_cycle": e.get("updated_cycle"),
            "signal_file": e.get("signal_file") or "",
        }
        for e in val_items[:5]
    ]

    return {
        "total": len(reg),
        "by_status": by_status,
        "top_proposed": top_prop,
        "falsified_count": by_status.get("falsified", 0),
        "recent_validated": recent_validated,
    }
