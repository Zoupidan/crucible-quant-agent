"""学习节点：向 LLM 收集量化因子资产卡片 (FactorCard) 与因子组合模式 → 知识库条目。

因子中台特性：
1. 学习方向：聚焦纯函数因子公式、时序算子 (ts_rank/ts_corr/ts_std)、订单流微观结构与状态门控。
2. 数据契约：每个条目携带标准 factor_meta 元数据规范 (公式/因子类型/数据依赖/适用状态/失效条件)。
3. 标的池契约：适配 Binance USDT-M 混合永续池（Crypto + TradFi 股票/ETF/大宗商品按 30 日成交额动态排序）5m/15m/1h/4h 周期。
"""
import datetime as dt
import json
import os
import re
import time
import logging
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from config import D_EVOLUTION, D_KNOWLEDGE, D_KNOWLEDGE_ENTRIES, D_SIGNALS_CUSTOM, D_STRATEGIES
import config
import llm
from state import now_iso, read_json, slugify, write_json_atomic

IMPLEMENT_QUEUE = D_EVOLUTION / "implement_queue.json"
#: 因子池目录（进货的"仓库"）与采购单
SIGNALS_DIR = Path(D_SIGNALS_CUSTOM)
PROCUREMENT_FILE = D_EVOLUTION / "procurement.json"
RESEARCH_BRIEFS_FILE = D_KNOWLEDGE / "research_briefs.json"
WORKER_HYPOTHESES_FILE = D_EVOLUTION / "worker_hypotheses.json"
_IMPORT_D_KNOWLEDGE = D_KNOWLEDGE
_IMPORT_D_EVOLUTION = D_EVOLUTION
_IMPORT_RESEARCH_BRIEFS_FILE = RESEARCH_BRIEFS_FILE
_IMPORT_WORKER_HYPOTHESES_FILE = WORKER_HYPOTHESES_FILE
RESEARCH_COOLDOWN_S = 6 * 3600
RESEARCH_BRIEFS_MAX = 12
DEFAULT_SURFACE_TFS = ("1h", "4h", "15m")
BUILTIN_STRUCTURAL_FACTORS = (
    "funding_crowding",
    "funding_momentum",
    "session_open_drift",
    "btc_lead_lag",
)
#: D-154：跨资产因子（对 BTCUSDT 自身恒为 0）须在非 BTC 标的上评估选择面
CROSS_ASSET_STRUCTURAL = frozenset(("btc_lead_lag",))
CROSS_ASSET_EVAL_SYMBOL = os.environ.get("CROSS_ASSET_EVAL_SYMBOL", "ETHUSDT")
log = logging.getLogger("learn")


def _research_briefs_path() -> Path:
    if RESEARCH_BRIEFS_FILE != _IMPORT_RESEARCH_BRIEFS_FILE:
        return Path(RESEARCH_BRIEFS_FILE)
    if D_KNOWLEDGE != _IMPORT_D_KNOWLEDGE:
        return Path(D_KNOWLEDGE) / "research_briefs.json"
    return Path(RESEARCH_BRIEFS_FILE)


def _worker_hypotheses_path() -> Path:
    if WORKER_HYPOTHESES_FILE != _IMPORT_WORKER_HYPOTHESES_FILE:
        return Path(WORKER_HYPOTHESES_FILE)
    if D_EVOLUTION != _IMPORT_D_EVOLUTION:
        return Path(D_EVOLUTION) / "worker_hypotheses.json"
    return Path(WORKER_HYPOTHESES_FILE)


def _read_procurement() -> Dict[str, Any]:
    try:
        proc = read_json(PROCUREMENT_FILE, {})
        return proc if isinstance(proc, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _ceo_procurement_forbids_forging(proc: Optional[Dict[str, Any]] = None) -> bool:
    """Return True when CEO procurement exists from ceo_review and forbids forging."""
    p = _read_procurement() if proc is None else (proc if isinstance(proc, dict) else {})
    if p.get("source") != "ceo_review":
        return False
    need = bool(p.get("need"))
    status = str(p.get("status") or "").strip().lower()
    try:
        want = int(p.get("want") or 0)
    except (TypeError, ValueError):
        want = 0
    return (not need) or (status in ("idle", "unanswered")) or (want <= 0)

FACTOR_TOPICS = [
    "WorldQuant 101 与 Crypto/TradFi 混合永续量价因子表达式构建 (ts_rank, ts_corr, ts_std, ts_mean)",
    "订单流微观结构因子：CVD 动量与背离、主动买卖量不平衡、冰山单吸收",
    "跨市场状态自适应因子：Crypto 24/7 波动率挤压与趋势爆发、TradFi 开盘跳空与日内动量持续性",
    "多因子加权合成与正交化：连续因子标准化与滚动 z-score 加权组合模式",
    "离散因子投票共识：多指标法定人数 (quorum) 过滤与假突破规避",
    "非线性状态门控机制：基于波动率/动量状态的开仓条件门控",
    "因子信息系数 (IC / Rank IC) 衰减与换手率优化策略",
    "非对称高盈亏比因子的出场机制设计：动态跟踪止损与宽止盈空间协同",
]

FALLBACK_FACTOR_CONCEPTS = [
    {
        "name": "Alpha101_RankResidual_v1",
        "family": "价量动量",
        "idea": "基于价格收益率排名的残差动量因子，捕捉趋势启动初期的非对称拉升",
        "formula": "ts_rank(close - ts_delay(close, 5), 10) / (ts_std(close, 10) + 1e-6)",
        "signal_ref": "alpha101_006_v1",
        "market_state": "trend_up, vol_expand",
        "invalidation": "窄幅横盘震荡或均值回归主导阶段",
        "factor_type": "continuous",
        "direction_prior": 1,
        "data_dependency": ["closes", "highs", "lows", "volumes"],
        "suitable_timeframes": ["5m", "15m", "1h"],
        "params": [{"name": "lookback", "default": 10, "low": 5, "high": 30}],
        "markets": ["crypto"],
    },
    {
        "name": "CVD_Absorption_Reversal_v1",
        "family": "订单流微观结构",
        "idea": "价格创新低但主动买入量激增（被动吸收卖单），捕捉恐慌底部的反转拐点",
        "formula": "ts_delta(cvd_norm, 5) * (low == ts_min(low, 20))",
        "signal_ref": "cvd_absorption_reversal_v1",
        "market_state": "trend_down, vol_expand",
        "invalidation": "单边强趋势持续放量杀跌",
        "factor_type": "hybrid",
        "direction_prior": 1,
        "data_dependency": ["closes", "highs", "lows", "volumes", "taker_delta", "cvd_norm"],
        "suitable_timeframes": ["5m", "15m"],
        "params": [{"name": "lookback", "default": 20, "low": 10, "high": 60}],
        "markets": ["crypto"],
    },
    {
        "name": "Vol_Squeeze_Breakout_Factor_v1",
        "family": "波动率状态",
        "idea": "布林带压缩后带宽由极窄转扩张，配合价格突破方向入场",
        "formula": "(close - ts_mean(close, 20)) / (ts_std(close, 20) + 1e-6) * (ts_std(close, 20) / ts_mean(close, 20) < 0.015)",
        "signal_ref": "squeeze_breakout_trigger_v1",
        "market_state": "vol_squeeze",
        "invalidation": "持续高波动拉锯",
        "factor_type": "continuous",
        "direction_prior": 1,
        "data_dependency": ["closes", "highs", "lows", "volumes"],
        "suitable_timeframes": ["15m", "1h"],
        "params": [{"name": "window", "default": 20, "low": 10, "high": 50}],
        "markets": ["crypto"],
    },
]


def _existing_names() -> List[str]:
    names = []
    if D_KNOWLEDGE_ENTRIES.exists():
        for p in D_KNOWLEDGE_ENTRIES.glob("*.json"):
            try:
                names.append(json.loads(p.read_text(encoding="utf-8")).get("name", ""))
            except (OSError, json.JSONDecodeError):
                pass
    return [n.lower() for n in names if n]


def _similar(name: str, existing: List[str]) -> bool:
    toks = set(name.lower().split())
    for ex in existing:
        ex_toks = set(ex.split())
        inter = toks & ex_toks
        if toks and ex_toks and len(inter) / max(1, min(len(toks), len(ex_toks))) >= 0.6:
            return True
    return False


def _bigrams(text: str) -> set:
    """中文/英文通用的字符二元组集合（中文没有空格，按词切分会失效）。"""
    s = re.sub(r"\s+", "", str(text or "").lower())
    return {s[i:i + 2] for i in range(len(s) - 1)}


def _topic_similar(topic: str, recent: List[str], threshold: float = 0.5) -> bool:
    """选题是否与近期已研究主题高度重合（二元组 Jaccard）。

    D-130f（2026-11-03 实测）：`learn` 原先只按**因子名**去重，选题本身没有任何近期去重
    ⇒ 同一主题族被反复挖掘（4 小时内 5 次、主题几乎相同、合计 754s），产物又因名字相似
    被丢弃。这里只判断"要不要再挖一次"，不改任何生成质量参数。
    """
    a = _bigrams(topic)
    if not a:
        return False
    for r in recent:
        b = _bigrams(r)
        if b and len(a & b) / max(1, len(a | b)) >= threshold:
            return True
    return False


def _recent_topics(limit: int = 10) -> List[str]:
    """知识库里最近用过的研究主题（按 cycle 升序、去重后取尾部）。"""
    items = []
    if D_KNOWLEDGE_ENTRIES.exists():
        for p in D_KNOWLEDGE_ENTRIES.glob("*.json"):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                t = str(d.get("topic") or "").strip()
                if t:
                    items.append((int(d.get("cycle") or 0), t))
            except (OSError, json.JSONDecodeError, ValueError):
                continue
    items.sort()
    out: List[str] = []
    for _c, t in items:
        if t not in out:
            out.append(t)
    return out[-limit:]


# ---------------------------------------------------------------- 进货（业务线）
# 设计（2026-11-07 验收方裁定）：「因子生产属于业务（进货），归 CEO 管」，
# 不再走 self_improve 的改码日闸（D-060 是研发闸门，不是业务闸门）。
# 链路：pool_inventory（库存/缺口）→ procurement_decision（是否进货，CEO 体检可见）
#       → learn 按采购单挖卡 → try_register_factor（校验后入池）。

def _defaults(params) -> Dict[str, Any]:
    out = {}
    for p in params or []:
        if isinstance(p, dict) and p.get("name"):
            out[str(p["name"])] = p.get("default")
    return out


def try_register_factor(entry: Dict[str, Any]):
    """把卡片里的可执行代码**校验后**入池（写文件 + 登记 registry.json）。

    三道闸全部复用 `signal_sandbox` 的既有实现（不另写一套）：
    ① `compile_signal`：受限命名空间编译 + AST 检查；
    ② `runtime_guard_check`：前视读取护栏（多段前缀试跑）；
    ③ `validate_output`：长度恰为 bar 数、值只能是 -1/0/1。
    任一不过 ⇒ 不入池，返回原因（可追溯）。
    """
    import signal_sandbox as sb
    name = str(entry.get("name") or "").strip()
    code = entry.get("code")
    if not name or not isinstance(code, str) or not code.strip():
        return False, "无 code"
    try:
        fn = sb.compile_signal(code)
    except Exception as e:  # noqa: BLE001
        return False, "编译失败 %s" % str(e)[:100]
    n = 1200
    closes, highs, lows, volumes, delta, cvd = sb._synthetic(n)
    p = _defaults(entry.get("params"))
    ok, why = sb.runtime_guard_check(code, closes, highs, lows, volumes, delta, cvd, params=p)
    if not ok:
        return False, "前视护栏 %s" % str(why)[:100]
    try:
        out = fn(closes, highs, lows, volumes, delta, cvd, dict(p))
    except Exception as e:  # noqa: BLE001
        return False, "运行失败 %s" % str(e)[:100]
    ok, why = sb.validate_output(out, n)
    if not ok:
        return False, "输出契约 %s" % str(why)[:100]
    path = SIGNALS_DIR / (name + ".py")
    try:
        path.write_text(code if code.endswith("\n") else code + "\n", encoding="utf-8")
        reg = sb.load_registry()
        _arity = int(getattr(getattr(fn, "__code__", None), "co_argcount", 7) or 7)
        reg[name] = {
            "file": name + ".py", "params": entry.get("params") or [],
            "sig_args": 8 if _arity >= 8 else 7, "market_state": entry.get("market_state", ""),
            "family": str(entry.get("family") or ""),
            "invalidation": entry.get("invalidation", ""),
            "rationale": str(entry.get("idea") or "")[:200],
            "at": now_iso(), "cycle": int(entry.get("cycle") or 0),
            "gate": "learn_forge",
        }
        sb._save_registry(reg)
    except Exception as e:  # noqa: BLE001
        return False, "落盘失败 %s" % str(e)[:100]
    return True, ""


def pool_inventory(cycles: int = 10) -> Dict[str, Any]:
    """因子池库存（CEO 体检可见）：总量/近30天新增/近期复用率/队列积压/采购单。"""
    import signal_sandbox as sb
    reg = sb.load_registry()
    total = len(reg)
    now = time.time()
    new30 = 0
    for e in reg.values():
        f = SIGNALS_DIR / str((e or {}).get("file") or "")
        try:
            if f.exists() and now - f.stat().st_mtime < 30 * 86400:
                new30 += 1
        except OSError:
            continue
    used, n_specs = set(), 0
    try:
        files = sorted(D_STRATEGIES.glob("c*.json"))[-cycles:]
    except OSError:
        files = []
    for p in files:
        try:
            specs = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(specs, list):
            continue
        n_specs += len(specs)
        for s in specs:
            for f in (((s or {}).get("params") or {}).get("factors") or []):
                if isinstance(f, dict) and f.get("name"):
                    used.add(str(f["name"]))
    q = read_json(IMPLEMENT_QUEUE, [])
    pending = sum(1 for x in q if isinstance(x, dict) and x.get("status") == "pending") if isinstance(q, list) else 0
    return {
        "pool_total": total, "new_30d": new30,
        "recent_specs": n_specs, "distinct_factors_used": len(used),
        "usage_ratio": round(len(used) / max(1, total), 3),
        "queue_pending": pending,
        "procurement": read_json(PROCUREMENT_FILE, {}),
    }


def procurement_proposal(inv: Dict[str, Any]) -> Dict[str, Any]:
    """**只出"该不该进货"的账面依据，不做决定**——决定权在 CEO（2026-11-07 验收方裁定）。

    返回 proposal 供 ceo_review 的 prompt 使用；真正写 `procurement.json`
    的是 `ceo_review._apply_ceo_procurement()`（CEO 的判定，source=ceo_review）。
    D-140（CR-2026-11-24-02）：`queue_pending > 0` 只触发容量/积压告警（`capacity_alert`），
    不得再把 `need_hint` / `suggest_want` 设为 True/3（积压时更应先消化队列而非继续进货）。
    """
    reasons = []
    if int(inv.get("new_30d") or 0) == 0:
        reasons.append("近30天因子池无新增")
    if float(inv.get("usage_ratio") or 0) > 0.8:
        reasons.append("因子复用率%.0f%%（>80%%）" % (100 * float(inv.get("usage_ratio") or 0)))
    queue_pending = int(inv.get("queue_pending") or 0)
    capacity_alert = queue_pending > 0
    capacity_reasons = (
        ["实现队列积压%d张（消化积压优先，不触发新因子采购）" % queue_pending]
        if capacity_alert else []
    )
    return {
        "need_hint": bool(reasons),
        "reasons": reasons,
        "suggest_want": 3 if reasons else 0,
        "capacity_alert": capacity_alert,
        "queue_pending": queue_pending,
        "capacity_reasons": capacity_reasons,
    }


def apply_ceo_procurement(result: Dict[str, Any], cycle: int) -> Dict[str, Any]:
    """把 CEO 的 `procurement` 判定落成采购单；缺字段 ⇒ 不进货并留痕。"""
    raw = (result or {}).get("procurement")
    rec = {"at": now_iso(), "cycle": int(cycle), "source": "ceo_review"}
    if not isinstance(raw, dict):
        rec.update({"status": "unanswered", "need": False, "want": 0,
                    "reason": "CEO 未给出 procurement 判定（输出缺字段/被截断）"})
        write_json_atomic(PROCUREMENT_FILE, rec)
        log.warning("CEO 未给出采购判定，本轮不进货（留痕 unanswered）")
        return rec
    need = bool(raw.get("need"))
    try:
        want = int(raw.get("want") or 0)
    except (TypeError, ValueError):
        want = 0
    want = max(0, min(10, want)) if need else 0
    fams = [str(x)[:40] for x in (raw.get("families") or []) if str(x).strip()][:5]
    rec.update({"status": "pending" if (need and want > 0) else "idle",
                "need": need, "want": want, "families": fams,
                "reason": str(raw.get("reason") or "")[:300]})
    write_json_atomic(PROCUREMENT_FILE, rec)
    if rec["status"] == "pending":
        log.warning("CEO 决定进货：%d 张（families=%s，理由：%s）",
                    want, fams, rec["reason"][:60])
    else:
        log.info("CEO 判定本轮不进货：%s", rec["reason"][:80])
    return rec


def refresh_selection_surface(names, tf: str = "15m",
                              symbol: str = "BTCUSDT",
                              tfs: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """把新入池因子送进 **factor_eval 选择面**（`evolution/factor_eval.json`）。

    支持多周期评估（默认 `("1h", "4h", "15m")`，当只有单一周期有行情时自动退回 `[tf]`），
    严格通过 `factor_eval.evaluate_registry_factors` 在搜索切分 `[0..0.85N]` 上评估，
    按因子挑选 `|IC|` 最高的周期 `best_tf`，并强制按指标族上限 `ACTIVE_MAX_PER_FAMILY`
    截断到 `ACTIVE_MAX_FACTORS`（48）。
    """
    names = [str(n) for n in (names or []) if n]
    if not names:
        return {"evaluated": 0, "added": 0}
    try:
        import factor_eval as fe
        import data
    except Exception as e:  # noqa: BLE001
        log.warning("选择面刷新不可用: %s", e)
        return {"evaluated": 0, "added": 0, "error": str(e)[:80]}

    if tfs is not None:
        tf_candidates = list(dict.fromkeys([str(x).strip() for x in tfs if str(x).strip()]))
        if not tf_candidates:
            tf_candidates = [tf]
    else:
        tf_candidates = list(DEFAULT_SURFACE_TFS)
        if tf and tf not in tf_candidates:
            tf_candidates.append(tf)

    bars_by_tf: Dict[str, List[Dict[str, Any]]] = {}
    had_bar_error = False
    for cand_tf in tf_candidates:
        try:
            rows, _note = data.get_bars(symbol, cand_tf, window=config.window_rows(cand_tf))
            if rows:
                bars_by_tf[cand_tf] = rows
        except Exception as e:  # noqa: BLE001
            had_bar_error = True
            log.warning("选择面刷新取数失败(%s %s): %s", symbol, cand_tf, e)
    if not bars_by_tf:
        return {"evaluated": 0, "added": 0, "error": "bars" if had_bar_error else "no_bars"}

    best_by_base: Dict[str, tuple] = {}
    eval_total = 0
    for cand_tf, rows in bars_by_tf.items():
        try:
            # D-154：symbol 必须透传（此前恒用默认 BTCUSDT ⇒ 跨资产因子 IC≡0）
            evals = fe.evaluate_registry_factors(rows, tf=cand_tf, factors=names, symbol=symbol)
        except TypeError:
            evals = fe.evaluate_registry_factors(rows, tf=cand_tf, factors=names)
        except Exception as e:  # noqa: BLE001
            log.warning("选择面评估失败(%s): %s", cand_tf, e)
            continue
        for e in (evals or []):
            if not isinstance(e, dict):
                continue
            fid = str(e.get("factor") or "")
            base = fid.rsplit("@", 1)[0]
            if not base:
                continue
            e_tf = str(e.get("tf") or cand_tf)
            rank_key = (
                1 if e.get("ok") else 0,
                abs(float(e.get("ic") or 0.0)),
                1 if e_tf == tf else 0,
            )
            prev = best_by_base.get(base)
            if prev is None or rank_key > prev[0]:
                enriched = dict(e)
                enriched["tf"] = e_tf
                enriched["best_tf"] = e_tf
                best_by_base[base] = (rank_key, enriched)
        eval_total += len(evals or [])

    best_evals = [pair[1] for pair in best_by_base.values()]
    ic_thr = float(getattr(fe, "ACTIVE_IC_THRESHOLD", 0.005))
    ok = [e for e in best_evals if e.get("ok") and abs(float(e.get("ic") or 0.0)) >= ic_thr]
    # 未过 IC 门限（含评估失败）的才算"弱"；过线但被 max_active/族上限挤掉的**不算**，
    # 否则它们会被永久记进 skipped_weak、再也不重评。
    _ok_bases = {str(e.get("factor") or "").rsplit("@", 1)[0] for e in ok}
    weak = [
        str(e.get("factor") or "")
        for e in best_evals
        if str(e.get("factor") or "").rsplit("@", 1)[0] not in _ok_bases
    ]

    reg: Dict[str, Any] = {}
    try:
        import signal_sandbox as sb
        loaded = sb.load_registry()
        if isinstance(loaded, dict):
            reg = loaded
    except Exception:  # noqa: BLE001
        reg = {}

    def _fam_of(item: Any) -> str:
        if hasattr(fe, "infer_factor_family"):
            return fe.infer_factor_family(item, registry=reg)
        fid_s = str(item.get("factor") or item.get("name") or "") if isinstance(item, dict) else str(item or "")
        base_s = fid_s.split("@", 1)[0].lower()
        return re.sub(r"_v\d+.*$", "", base_s).split("_", 1)[0] or "unknown"

    path = D_EVOLUTION / "factor_eval.json"
    try:
        report = read_json(path, {})
        if not isinstance(report, dict):
            report = {}
        raw_active = [x for x in (report.get("active_factors") or []) if isinstance(x, dict)]
        by_base: Dict[str, Dict[str, Any]] = {}
        prev_fids = set()
        for item in raw_active:
            fid = str(item.get("factor") or item.get("name") or "")
            base = fid.rsplit("@", 1)[0]
            if not base:
                continue
            prev_fids.add(fid)
            entry_copy = dict(item)
            if not entry_copy.get("family"):
                entry_copy["family"] = _fam_of(entry_copy)
            prev = by_base.get(base)
            if prev is None or abs(float(entry_copy.get("ic") or 0.0)) > abs(float(prev.get("ic") or 0.0)):
                by_base[base] = entry_copy

        for e in ok:
            fid = str(e.get("factor") or "")
            base = fid.rsplit("@", 1)[0]
            if not base:
                continue
            cand_entry = {
                k: e.get(k)
                for k in (
                    "factor", "tf", "best_tf", "ic", "ir", "ic_chunks",
                    "turnover", "win_rate", "spread", "active_rate", "n_bars",
                )
            }
            cand_entry["name"] = fid
            cand_entry["family"] = e.get("family") or _fam_of(cand_entry)
            prev = by_base.get(base)
            if prev is None or abs(float(cand_entry.get("ic") or 0.0)) > abs(float(prev.get("ic") or 0.0)):
                by_base[base] = cand_entry

        max_active = int(getattr(fe, "ACTIVE_MAX_FACTORS", 48))
        max_per_fam = int(getattr(fe, "ACTIVE_MAX_PER_FAMILY", 6))
        candidates = list(by_base.values())
        if hasattr(fe, "cap_active_factors_diverse"):
            active = fe.cap_active_factors_diverse(
                candidates,
                max_total=max_active,
                max_per_family=max_per_fam,
                family_fn=_fam_of,
            )
        else:
            candidates.sort(key=lambda x: -abs(float(x.get("ic") or 0.0)))
            active = candidates[:max_active]

        _final_fids = {str(x.get("factor") or "") for x in active}
        added = sum(
            1 for e in ok
            if str(e.get("factor") or "") in _final_fids
            and str(e.get("factor") or "") not in prev_fids
        )
        report.update({
            "active_factors": active,
            "active_factor_count": len(active),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "refreshed_by": "learn.forge",
        })
        write_json_atomic(path, report)
        log.info("选择面刷新: 评估%d 新增%d 活跃%d (tfs=%s)", len(best_evals), added, len(active), list(bars_by_tf))
        return {
            "evaluated": len(best_evals) if best_evals else eval_total,
            "added": added,
            "active": len(active),
            "weak": weak,
            "tfs": list(bars_by_tf),
        }
    except Exception as e:  # noqa: BLE001
        log.warning("选择面写回失败: %s", e)
        return {"evaluated": len(best_evals), "added": 0, "error": str(e)[:80]}


#: 被评估过但未达 IC 门限的因子（避免每轮重复评估；只保留最近 500 个）
_SKIP_KEY = "skipped_weak"


def _available_structural_factors() -> List[str]:
    """Return built-in non-OHLCV structural factors currently loadable by factor_combo."""
    avail: List[str] = []
    try:
        import factor_combo as fc
        loader = getattr(fc, "_load_factor_function", None)
        known = set(fc.known_factor_names()) if hasattr(fc, "known_factor_names") else set()
        for name in BUILTIN_STRUCTURAL_FACTORS:
            if name in known or (callable(loader) and loader(name) is not None):
                avail.append(name)
    except Exception as e:  # noqa: BLE001
        log.warning("检查内置结构因子失败: %s", e)
    return avail


def digest_selection_surface(limit: int = 8,
                             tfs: Optional[Sequence[str]] = None,
                             include_structural: bool = False) -> Dict[str, Any]:
    """消化库存：把注册表里**还没进选择面**的因子分批评估，IC 达标的并入 active。

    CEO 体检的结论是"库存积压、复用率低 ⇒ 消化不足"—— 所以即使不进货，也要持续把存量因子
    送进选择面。每轮 learn 评估 `limit` 个；未达标的进 `skipped_weak` 不再重复。
    当 `include_structural=True` 时同时尝试评估可用的内置非 OHLCV 结构因子。
    """
    try:
        import signal_sandbox as sb
    except Exception as e:  # noqa: BLE001
        return {"candidates": 0, "added": 0, "error": str(e)[:60]}
    reg = sb.load_registry()
    path = D_EVOLUTION / "factor_eval.json"
    report = read_json(path, {})
    if not isinstance(report, dict):
        report = {}
    active = {str((x or {}).get("factor", "")).split("@")[0]
              for x in (report.get("active_factors") or []) if isinstance(x, dict)}
    skipped = {str(x) for x in (report.get(_SKIP_KEY) or [])}
    todo = [n for n in sorted(reg) if n not in active and n not in skipped][:max(1, int(limit))]

    structural_todo: List[str] = []
    if include_structural:
        todo_set = set(todo)
        for sname in _available_structural_factors():
            if sname not in active and sname not in todo_set:
                structural_todo.append(sname)

    if not todo and not structural_todo:
        return {"candidates": 0, "added": 0, "skipped": 0}

    total_added = 0
    new_skip: List[str] = []
    if todo:
        res = refresh_selection_surface(todo, tf="15m", tfs=tfs)
        total_added += int(res.get("added") or 0)
        report = read_json(path, {}) or {}
        # 只把**未过 IC 门限**的记进 skipped；过线但被 cap 挤掉的每轮仍会重评（它们很可能是候补）。
        _weak = {str(x).split("@")[0] for x in (res.get("weak") or [])}
        new_skip = [n for n in todo if n in _weak]
        if new_skip:
            report[_SKIP_KEY] = sorted(skipped | set(new_skip))[-500:]
            write_json_atomic(path, report)

    struct_added = 0
    if structural_todo:
        try:
            # D-154：btc_lead_lag 对 BTCUSDT 恒返回 0（factor_combo.btc_lead_lag：
            # `if sym == "BTCUSDT": return [0.0]*n`），而选择面默认在 BTCUSDT 上评估
            # ⇒ IC≡0 ⇒ 每轮必报「暂未入池」。这不是数据缺口，是评估标的错配：
            # 跨资产因子必须在非 BTC 标的上评估（BTC 自身行情作为领先序列）。
            _xs = [n for n in structural_todo if n in CROSS_ASSET_STRUCTURAL]
            _own = [n for n in structural_todo if n not in CROSS_ASSET_STRUCTURAL]
            s_res = refresh_selection_surface(_own, tf="15m", tfs=tfs) if _own else {"added": 0}
            if _xs:
                x_res = refresh_selection_surface(_xs, tf="15m", tfs=tfs, symbol=CROSS_ASSET_EVAL_SYMBOL)
                s_res = {"added": int(s_res.get("added") or 0) + int(x_res.get("added") or 0),
                         "error": s_res.get("error") or x_res.get("error"),
                         "weak": list(s_res.get("weak") or []) + list(x_res.get("weak") or [])}
            struct_added = int(s_res.get("added") or 0)
            total_added += struct_added
            if s_res.get("error"):
                log.warning("结构因子选择面刷新受阻(%s): %s", structural_todo, s_res.get("error"))
            elif s_res.get("weak"):
                log.warning(
                    "内置结构因子暂未入池（可能缺少 funding/跨资产回填数据或IC未达标，不记入永久跳过表）: %s",
                    s_res.get("weak"),
                )
        except Exception as e:  # noqa: BLE001
            log.warning("内置结构因子评估异常（已降级不阻塞 learn）: %s: %s", type(e).__name__, e)

    log.info(
        "库存消化: 评估%d(+结构%d) 新增%d 弱者%d",
        len(todo), len(structural_todo), total_added, len(new_skip),
    )
    return {
        "candidates": len(todo) + len(structural_todo),
        "added": total_added,
        "skipped": len(new_skip),
        "structural_added": struct_added,
    }


def _parse_ts(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    if isinstance(val, (int, float)):
        return float(val)
    try:
        s = str(val).strip().replace("Z", "+00:00")
        d = dt.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.timestamp()
    except (TypeError, ValueError):
        return None


def _load_research_briefs() -> List[Dict[str, Any]]:
    raw = read_json(_research_briefs_path(), [])
    if isinstance(raw, dict):
        raw = raw.get("briefs") or []
    if not isinstance(raw, list):
        return []
    return [x for x in raw if isinstance(x, dict) and x.get("topic")]


def _drain_worker_hypotheses() -> List[str]:
    wh_path = _worker_hypotheses_path()
    raw = read_json(wh_path, None)
    if not raw:
        return []
    items = raw.get("hypotheses") if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        return []
    out: List[str] = []
    seen = set()
    for item in items:
        if isinstance(item, dict):
            txt = str(item.get("hypothesis") or item.get("topic") or item.get("idea") or "").strip()
        else:
            txt = str(item or "").strip()
        if txt and txt.lower() not in seen:
            seen.add(txt.lower())
            out.append(txt[:200])
    try:
        write_json_atomic(wh_path, [])
    except OSError as e:
        log.warning("清理 worker_hypotheses.json 失败: %s", e)
    return out[:8]


_ARXIV_ATOM_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}


def fetch_arxiv_quant_papers(
    categories: Sequence[str] = ("q-fin.TR", "q-fin.PM", "q-fin.ST"),
    max_results: int = 5,
    timeout: int = 15,
) -> List[Dict[str, str]]:
    """Fetch recent quantitative finance papers from arXiv Atom API (pure stdlib).

    Fail-visible: logs a warning and returns [] on any network/parse error.
    """
    try:
        cats = [str(c).strip() for c in (categories or ()) if str(c).strip()]
        if not cats:
            cats = ["q-fin.TR", "q-fin.PM", "q-fin.ST"]
        search_query = " OR ".join(f"cat:{c}" for c in cats)
        query = urllib.parse.urlencode(
            {
                "search_query": search_query,
                "sortBy": "submittedDate",
                "sortOrder": "descending",
                "max_results": max(1, int(max_results)),
            },
            quote_via=lambda s, safe, encoding, errors: urllib.parse.quote_plus(
                s, safe=":", encoding=encoding, errors=errors
            ),
        )
        url = f"https://export.arxiv.org/api/query?{query}"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_xml = resp.read()
        root = ET.fromstring(raw_xml)
        entries = root.findall("atom:entry", _ARXIV_ATOM_NS)
        if not entries:
            entries = root.findall("entry")
        papers: List[Dict[str, str]] = []
        for entry in entries:
            raw_id = (
                entry.findtext("atom:id", default="", namespaces=_ARXIV_ATOM_NS)
                or entry.findtext("id", default="")
            ).strip()
            if "/abs/" in raw_id:
                arxiv_id = raw_id.split("/abs/", 1)[-1].strip()
            else:
                arxiv_id = raw_id.rstrip("/").split("/")[-1].strip()
            raw_title = (
                entry.findtext("atom:title", default="", namespaces=_ARXIV_ATOM_NS)
                or entry.findtext("title", default="")
            )
            title = re.sub(r"\s+", " ", raw_title).strip()
            raw_summary = (
                entry.findtext("atom:summary", default="", namespaces=_ARXIV_ATOM_NS)
                or entry.findtext("summary", default="")
            )
            summary = re.sub(r"\s+", " ", raw_summary).strip()[:320]
            published = (
                entry.findtext("atom:published", default="", namespaces=_ARXIV_ATOM_NS)
                or entry.findtext("published", default="")
            ).strip()
            prim_el = entry.find("arxiv:primary_category", _ARXIV_ATOM_NS)
            cat_el = entry.find("atom:category", _ARXIV_ATOM_NS)
            if cat_el is None:
                cat_el = entry.find("category")
            category = ""
            if prim_el is not None:
                category = str(prim_el.attrib.get("term") or "").strip()
            if not category and cat_el is not None:
                category = str(cat_el.attrib.get("term") or "").strip()
            if not title and not arxiv_id:
                continue
            papers.append({
                "arxiv_id": arxiv_id,
                "title": title,
                "summary": summary,
                "published": published,
                "category": category,
            })
        return papers
    except Exception as e:  # noqa: BLE001
        log.warning("arXiv 拉取失败: %s", e)
        return []


def _fetch_live_market_snapshot() -> Dict[str, Any]:
    """Safely fetch live BTCUSDT perpetual market snapshot via llm.fetch_live_market_metrics."""
    try:
        data = llm.fetch_live_market_metrics("BTCUSDT")
        return data if isinstance(data, dict) else {}
    except Exception as e:  # noqa: BLE001
        log.warning("实时永续行情快照获取失败: %s", e)
        return {}


def refresh_research_briefs(state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Rate-limited (6h) external non-OHLCV quant research via llm.chat_search.

    Fail-visible: never writes fabricated briefs on error; returns explicit status.
    """
    existing = _load_research_briefs()
    now_ts = time.time()
    newest_ts: Optional[float] = None
    for b in existing:
        ts = _parse_ts(b.get("at") or b.get("ts"))
        if ts is not None and (newest_ts is None or ts > newest_ts):
            newest_ts = ts
    if newest_ts is not None and 0 <= (now_ts - newest_ts) < RESEARCH_COOLDOWN_S:
        return {
            "status": "skipped_cooldown",
            "added": 0,
            "total": len(existing),
            "age_s": int(now_ts - newest_ts),
        }

    papers = fetch_arxiv_quant_papers()
    mkt = _fetch_live_market_snapshot()
    arxiv_block = ""
    if papers:
        arxiv_lines = []
        for p in papers[:5]:
            pid = str(p.get("arxiv_id") or "").strip()
            pub = str(p.get("published") or "").strip()[:10]
            title = str(p.get("title") or "").strip()
            summ = str(p.get("summary") or "").strip()
            arxiv_lines.append(f"- [{pid}] ({pub}) {title}: {summ}")
        arxiv_block = "\n\n[arXiv 最新量化文献]\n" + "\n".join(arxiv_lines)

    mkt_block = ""
    if isinstance(mkt, dict) and any(
        mkt.get(k) is not None for k in ("price", "price_change_24h", "funding_rate")
    ):
        mkt_parts = []
        if mkt.get("price") is not None:
            mkt_parts.append(f"BTC价格={mkt['price']}")
        if mkt.get("price_change_24h") is not None:
            mkt_parts.append(f"24h涨跌={mkt['price_change_24h']}%")
        if mkt.get("funding_rate") is not None:
            mkt_parts.append(f"资金费率={mkt['funding_rate']}")
        if mkt_parts:
            mkt_block = "\n\n[实时永续微结构]\n- " + ", ".join(mkt_parts)

    worker_hyps = _drain_worker_hypotheses()
    wh_block = ""
    if worker_hyps:
        wh_block = (
            "\n\n【Worker 近期实盘/回测新假设（请一并评估与提炼）】\n"
            + "\n".join(f"- {h}" for h in worker_hyps[:6])
        )
    recent_topics = [str(b.get("topic") or "") for b in existing[-6:]]
    avoid_block = ""
    if recent_topics:
        avoid_block = "\n避免与已有简报重复：\n" + "\n".join(f"- {t}" for t in recent_topics)

    factor_block = ""
    try:  # D-154c：给出主池可用因子清单（新入池/冷门在前，冷却标禁用）
        import hypothesis_registry as _hr_fb
        factor_block = "\n\n" + _hr_fb.prompt_factor_block(limit=40)
    except Exception as e:  # noqa: BLE001
        log.warning("D-154c 因子清单注入失败（假设 factors 交由入库兜底）: %s", e)
    prompt = (
        "你是加密与跨资产永续合约量化研究检索专家（专注 Binance USDT-M 混合永续池：Crypto + TradFi 股票/ETF/大宗商品，15m/1h/4h）。\n"
        "请聚焦**非传统纯 OHLCV 指标之外**的真实永续合约 Alpha 来源，给出 2~3 条紧凑、结构化、可直接验证的研究简报：\n"
        "1. 资金费率套利/拥挤度反转与费率动量（funding carry / crowding regimes / funding_momentum）\n"
        "2. TradFi 美股/欧亚开盘跳空与日内时段漂移（session open-gap & intraday drift / session_open_drift）\n"
        "3. 跨资产 BTC 领涨滞后传导（cross-asset BTC lead-lag / btc_lead_lag）\n"
        "4. 波动率期限结构与清算瀑布微结构（volatility term-structure & liquidation cascades）\n"
        + arxiv_block
        + mkt_block
        + wh_block
        + avoid_block
        + factor_block
        + "\n\n严格直接输出完整闭合 JSON 对象（禁止截断、每条 hypothesis <=120字；factors 只能取自上方可用因子清单）：\n"
        '{"briefs":[{"topic":"研究主题","hypothesis":"核心可检验假设与微观机制",'
        '"factors":["清单中的因子名1","因子名2"],'
        '"data_needed":["funding","utc_hour","btc_ret"],"target_tfs":["15m","1h","4h"],'
        '"exit_hint":"建议出场几何/持仓周期提示"}]}'
    )
    try:
        # D-066 / AGENTS §3.4：search_model (deepseek-v4.1-flash) 含内联推理，需 >=3000 预算防截断
        raw = llm.chat_search([{"role": "user", "content": prompt}], max_tokens=3000, temperature=0.2)
        parsed = raw if isinstance(raw, dict) else llm.extract_json(raw)
        items = parsed.get("briefs") if isinstance(parsed, dict) else parsed
        if isinstance(parsed, dict) and not items:
            items = parsed.get("hypotheses") or parsed.get("topics") or []
        if not isinstance(items, list):
            raise ValueError("briefs payload is not a list")
    except Exception as e:  # noqa: BLE001
        log.warning("外部研究简报检索失败（不伪造假简报）: %s: %s", type(e).__name__, e)
        return {
            "status": "search_failed",
            "added": 0,
            "total": len(existing),
            "error": f"{type(e).__name__}: {str(e)[:120]}",
        }

    src_tag = "worker_hypothesis+chat_search" if worker_hyps else "chat_search"
    paper_refs = [p["arxiv_id"] for p in papers[:5] if p.get("arxiv_id")]
    ext_status = "arxiv_ok" if papers else "arxiv_empty_fallback"
    have_topics = {str(b.get("topic") or "").strip().lower() for b in existing}
    new_briefs: List[Dict[str, Any]] = []
    ts_str = now_iso()
    for item in items:
        if not isinstance(item, dict):
            continue
        topic = str(item.get("topic") or "").strip()[:120]
        hyp = str(item.get("hypothesis") or item.get("idea") or "").strip()[:300]
        if not topic or not hyp:
            continue
        if topic.lower() in have_topics:
            continue
        have_topics.add(topic.lower())
        data_needed = [str(x).strip()[:40] for x in (item.get("data_needed") or []) if str(x).strip()][:8]
        target_tfs = [str(x).strip()[:10] for x in (item.get("target_tfs") or ["15m", "1h", "4h"]) if str(x).strip()][:4]
        exit_hint = str(item.get("exit_hint") or "").strip()[:160]
        factors = [str(x).strip()[:80] for x in (item.get("factors") or []) if str(x).strip()][:3]
        new_briefs.append({
            "topic": topic,
            "hypothesis": hyp,
            "factors": factors,
            "data_needed": data_needed,
            "target_tfs": target_tfs or ["15m", "1h", "4h"],
            "exit_hint": exit_hint,
            "at": ts_str,
            "source": src_tag,
            "paper_refs": paper_refs,
            "external_fetch_status": ext_status,
        })

    if not new_briefs:
        log.warning("外部研究简报未解析出有效新条目（保持现有 %d 条，不伪造）", len(existing))
        return {
            "status": "search_failed",
            "added": 0,
            "total": len(existing),
            "error": "no_valid_briefs",
        }

    merged = (existing + new_briefs)[-RESEARCH_BRIEFS_MAX:]
    bpath = _research_briefs_path()
    bpath.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(bpath, merged)
    log.info("外部研究简报更新: 新增 %d 条, 留存 %d 条 (source=%s)", len(new_briefs), len(merged), src_tag)
    reg_added: Optional[int] = None
    try:
        import hypothesis_registry as _hr
        reg_res = _hr.ingest_from_sources(
            cycle=int((state or {}).get("cycle") or 0),
            research_briefs_path=bpath,
            worker_hypotheses_path=_worker_hypotheses_path(),
            audit_path=(Path(D_EVOLUTION) / "audit.json") if D_EVOLUTION != _IMPORT_D_EVOLUTION else None,
        )
        reg_added = int(reg_res.get("added") or 0)
    except Exception as e:  # noqa: BLE001
        log.warning("假设注册表入库失败: %s: %s", type(e).__name__, e)
    res: Dict[str, Any] = {
        "status": "ok",
        "added": len(new_briefs),
        "total": len(merged),
        "drained_worker_hypotheses": len(worker_hyps),
    }
    if reg_added is not None:
        res["registry_added"] = reg_added
    return res


def _pick_topic(state: Dict[str, Any]) -> str:
    """由审计意见、因子池缺口与近期教训动态确定下一个研究主题。

    D-130f：带**近期主题去重**——返回 "" 表示"本轮没有新方向可挖"，调用方应跳过，
    而不是把同一主题再挖一遍（实测同一主题族 4 小时内被挖 5 次、合计 754s）。
    D-143：若 CEO 采购单明确 `need=False`（或 idle/unanswered/want<=0），立即返回 ""。
    """
    fallback = FACTOR_TOPICS[(state.get("cycle", 1) - 1) % len(FACTOR_TOPICS)]
    recent = _recent_topics()
    # 采购单优先（业务线，**CEO 的判定**）：CEO 明确 need=False 时严禁继续挖卡。
    _proc = _read_procurement()
    if _ceo_procurement_forbids_forging(_proc):
        log.info("CEO 采购单禁止进货(status=%s, need=%s, want=%s)，_pick_topic 返回空",
                 _proc.get("status"), _proc.get("need"), _proc.get("want"))
        return ""
    if (_proc.get("source") == "ceo_review"
            and _proc.get("status") == "pending" and _proc.get("need")):
        _want = int(_proc.get("want") or 0)
        _fams = "、".join(str(x) for x in (_proc.get("families") or []))[:60]
        _topic = ("CEO 采购单：补齐因子池缺口 %d 张%s；每个因子必须给出可直接执行的 signal 代码"
                  % (_want, ("，目标家族：" + _fams) if _fams else ""))
        if not _topic_similar(_topic, recent):
            log.info("learn 按 CEO 采购单挖掘: %s", _topic[:70])
            return _topic[:80]
    # D-131：analyze 给出的 next_topic 是真消费（不是 prompt 装饰）——
    # 只要它不与近期主题重复就直接采用，省掉一次选题 LLM 往返。
    try:
        import analyze as _an
        _acts = _an.load_active_actions(state.get("cycle", 1))
        _nt = (_acts.get("next_topic") or {}).get("topic")
        if _nt and not _topic_similar(_nt, recent):
            log.info("learn 采用 analyze(next_topic): %s", str(_nt)[:60])
            return str(_nt)[:80]
    except Exception as e:  # noqa: BLE001 —— 动作读不到不影响选题
        log.warning("analyze 动作读取失败(%s)，跳过 next_topic 消费", e)
    avoid = ""
    if recent:
        avoid = ("\n\n**不要与以下近期已研究过的主题重复**（语义相同或高度相近都不行）：\n"
                 + "\n".join(f"- {t}" for t in recent[-6:]))
    ctx_parts = []
    try:
        audit = read_json(D_EVOLUTION / "daily_audit.json", [])
        if isinstance(audit, list) and audit:
            last = audit[-1]
            for k in ("observations", "recommendations"):
                ctx_parts += [str(x)[:120] for x in (last.get(k) or [])[:3]]
    except Exception:
        pass
    try:
        lessons = read_json(D_EVOLUTION / "lessons.json", [])
        ctx_parts += [f"教训: {l.get('text', '')[:100]}" for l in lessons[-4:]]
    except Exception:
        pass

    if not ctx_parts:
        return "" if _topic_similar(fallback, recent) else fallback

    prompt = (
        f"你是量化因子中台研究主管。当前因子知识库已有 {len(_existing_names())} 条资产条目。\n"
        "近期审计意见与进化教训如下：\n"
        + "\n".join(f"- {p}" for p in ctx_parts[:8])
        + avoid
        + "\n\n请针对 Binance USDT-M 混合永续池（Crypto 24/7 订单流与波动率 + TradFi 股票/ETF/大宗商品开盘跳空与日内持续性），选出**下一个最值得挖掘与构建**的量化因子或组合研究主题。\n"
        '只输出 JSON: {"topic":"主题短语","why":"一句话依据"}'
    )
    try:
        # 预算说明（2026-09-11 c1122 复盘修复）：worker 档 `deepseek/deepseek-v4-flash`
        # 是带内联思维链的推理模型。原 max_tokens=200 必然被推理吃光、在吐出 JSON 前
        # 被截断 → 本函数**每次都异常**并静默回落到固定 fallback 主题，
        # "因子中台研究主管"这层选题智能实际从未生效（与 4-Worker 同源缺陷）。
        # 实测该模型需 ≥3000 才能稳定产出 JSON。
        out = llm.chat_json([{"role": "user", "content": prompt}], max_tokens=3000, light=True)
        if isinstance(out, dict) and out.get("topic"):
            topic = str(out["topic"])[:80]
            if not _topic_similar(topic, recent):
                return topic
            # 一次重试：明确告知与近期重复，要求换方向
            retry = prompt + ("\n\n上一版选题与近期主题重复，已被否决。"
                              "必须给出一个与上面所有主题都不同的新方向。")
            out2 = llm.chat_json([{"role": "user", "content": retry}], max_tokens=3000, light=True)
            if isinstance(out2, dict) and out2.get("topic"):
                topic2 = str(out2["topic"])[:80]
                if not _topic_similar(topic2, recent):
                    return topic2
            return ""
    except Exception:
        pass
    return fallback


def normalize_entry_params(raw: Any) -> tuple:
    """把 LLM 返回的 `params` 收敛成 AGENTS 铁律 7 要求的 `[{name,default,low,high},...]`。

    D-098：LLM 偶尔把 `params` 写成**单个对象**而不是数组（同轮实测 4/4 条全中）。
    铁律 7 已写明「异形数据击穿渲染」，但**写入侧此前零校验**（`c.get("params", [])` 原样落盘），
    而唯一的消费方 `factor_combo` 的那一处 `for p_info in entry["params"]` 迭代 dict 时
    拿到的是**字符串键**，`p_info.get("name")` 抛 `AttributeError` 又被 `except Exception: pass` 吞掉
    ⇒ 参数默认值被**静默**丢弃。故在**唯一的写入口**收敛，**不留**第二种写法。

    返回 `(params, repaired_count, dropped_count)`：
      - dict          → 包成 `[dict]`（`repaired`）
      - list          → 丢掉非 dict 元素（`dropped`）
      - dict 的 list  → 丢掉值不是 dict/list 的元素
      - 其余/None     → `[]`
    `[]` 是**合法值**（铁律 7 允许省略），不算修复。
    """
    if isinstance(raw, dict):
        return [raw], 1, 0
    if isinstance(raw, list):
        out = [x for x in raw if isinstance(x, dict)]
        if out and len(out) == len(raw):
            return out, 0, 0
        if out:
            return out, 0, len(raw) - len(out)
        return [], 0, len(raw)
    return [], 0, 0


def enqueue_cards(entries, cycle, limit=3, cap=40):
    """把本轮新增的因子卡片放进 `self_improve` 的实现队列（D-130h）。

    背景（2026-11-03 实测）：知识库 2,267 张卡片里，只有 12 个名字最终被实现成因子
    （`agent/signals_custom` 854 个中的 0.5%），而 spec 里引用这些名字的次数是 **0**。
    卡片写完没人消费 ⇒ `learn` 等于装饰（单次 150s）。这里把"要实现的卡"显式交给
    `self_improve`（它有写码工具环与禁区守卫），实现成功后由它回写 `status=implemented`。
    """
    if not entries:
        return 0
    q = read_json(IMPLEMENT_QUEUE, [])
    if not isinstance(q, list):
        q = []
    have = {str(x.get("name")) for x in q if isinstance(x, dict)}
    n_added = 0
    added = []
    for e in list(entries)[:limit]:
        name = str(e.get("name") or "").strip()
        if not name or name in have:
            continue
        q.append({
            "name": name,
            "formula": e.get("formula", ""),
            "family": e.get("family", ""),
            "params": e.get("params") or [],
            "market_state": e.get("market_state", ""),
            "invalidation": e.get("invalidation", ""),
            "source_cycle": cycle,
            "status": "pending",
        })
        have.add(name)
        n_added += 1
        added.append(e)
    if added:
        try:
            import tickets_adapters as _ta
            if _ta.shadow_enabled():
                for _e in added:
                    _nm = str(_e.get("name") or "").strip()
                    if _nm:
                        _ta.shadow_factor(_nm, cycle, formula=_e.get("formula"),
                                          family=_e.get("family"), params=_e.get("params") or [],
                                          market_state=_e.get("market_state"),
                                          invalidation=_e.get("invalidation"), source_cycle=cycle)
        except Exception:  # noqa: BLE001 —— 影子双写失败不影响主流程
            pass
    pending = [x for x in q if not (isinstance(x, dict) and x.get("status") == "implemented")]
    done = [x for x in q if isinstance(x, dict) and x.get("status") == "implemented"][-5:]
    write_json_atomic(IMPLEMENT_QUEUE, pending[-cap:] + done)
    return n_added


def run(state: Dict[str, Any], ctx: str) -> Dict[str, Any]:
    proc = _read_procurement()
    if _ceo_procurement_forbids_forging(proc):
        # D-143 Rehab Maintenance Mode: CEO need=False 时严禁调 8k token 锻造 LLM，
        # 改为跨 1h/4h/15m 消化存量选择面 + 限频刷新外部研究简报。
        digested = digest_selection_surface(
            limit=24, tfs=DEFAULT_SURFACE_TFS, include_structural=True
        )
        briefs_res = refresh_research_briefs(state)
        return {
            "node": "learn",
            "next": "knowledge",
            "digest": (
                f"维护模式(CEO采购单={proc.get('status') or 'idle'}): "
                f"消化存量因子{digested.get('candidates', 0)}个"
                f"(选择面新增{digested.get('added', 0)}/弱者{digested.get('skipped', 0)})，"
                f"研究简报={briefs_res.get('status')}({briefs_res.get('added', 0)}条)"
            ),
            "added": [],
            "into_pool": [],
            "forge_failed": [],
            "queued": 0,
            "source": "maintenance",
            "digested": digested,
            "research_briefs": briefs_res,
            "params_repaired": 0,
            "params_dropped": 0,
        }

    topic = _pick_topic(state)
    if not topic:
        # D-130f：没有新方向就不挖——重复挖掘既烧生成预算又只产出被名字去重丢掉的卡片。
        return {
            "node": "learn",
            "next": "knowledge",
            "digest": "跳过：近期已研究过同主题（不重复挖掘，未消耗生成预算）",
            "added": [],
            "source": "skipped",
            "params_repaired": 0,
            "params_dropped": 0,
        }

    briefs_block = ""
    _briefs = _load_research_briefs()
    if _briefs:
        briefs_block = (
            "\n\n【最新外部研究简报与结构性假设（优先据此设计非同质化因子）】\n"
            + "\n".join(
                f"- {b.get('topic')}: {b.get('hypothesis')} "
                f"(数据={b.get('data_needed')}, 周期={b.get('target_tfs')})"
                for b in _briefs[-4:]
            )
        )

    prompt = (
        f"你是量化因子中台研究员。当前研究主题：{topic}。\n"
        "方法论立场：构建适配 **Binance USDT-M 混合永续池（Crypto + TradFi 股票/ETF/大宗商品，15m/1h/4h）** 的高质量量化因子卡片 (FactorCard)，兼顾 24/7 加密订单流/资金费率拥挤/跨资产传导与 TradFi 开盘跳空/日内持续性特征。\n"
        "严格禁止复刻/微调换皮 `OFI_CVD`、`ATRTrend`、`Squeeze` 等既有 OHLCV 克隆模板；必须追求与既有动量/挤压/CVD 家族低相关的新结构维度。\n"
        "每个因子必须具备清晰的数学/逻辑公式、明确的市场状态依赖 (market_state)、失效条件 (invalidation) 与先验方向。"
        f"{briefs_block}\n\n"
        "给出 3~4 个具体可实现为纯函数的因子卡片资产，每个条目包含：\n"
        "- name: 简短名称 (英文/拼音标识，如 FundingCarry_ZScore_v1)\n"
        "- family: 因子家族 (如 资金费率拥挤 / 跨资产传导 / 时段跳空 / 波动率期限结构 / 订单流微观结构)\n"
        "- formula: 数学或算子表达式 (如 ts_rank(close - ts_delay(close, 5), 10) / ts_std(close, 10))\n"
        "- idea: 原理与经济学生效逻辑\n"
        "- market_state: 适用市场状态 (trend_up, trend_down, vol_expand, vol_squeeze 中的一个或多个)\n"
        "- invalidation: 失效条件与对抗场景\n"
        "- factor_type: continuous | discrete | hybrid\n"
        "- direction_prior: 1 (正向) | -1 (反向) | 0 (双向)\n"
        "- data_dependency: 所需字段列表 (如 [\"closes\", \"highs\", \"lows\", \"volumes\", \"taker_delta\", \"cvd_norm\", \"funding\", \"utc_hour\", \"btc_ret\"])\n"
        "- suitable_timeframes: 适用周期列表 ([\"15m\", \"1h\", \"4h\"])\n"
        "- params: 参数列表，**必须是 JSON 数组**，元素为对象 "
        "[{\"name\":\"L\",\"default\":32,\"low\":8,\"high\":96,\"is_int\":true}]；"
        "无参数写 []（不要写成单个对象）\n"
        "- code: **可直接执行的完整 Python 代码**（字符串，换行用 \\n），只含一个函数：\n"
        "  `def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p,aux=None):`\n"
        "  · `aux=None` 为可选第 8 参数（需兼容 7 参调用）：若传入 `aux`（dict），可安全读取 "
        "`aux.get(\"funding\")`、`aux.get(\"utc_hour\")`、`aux.get(\"btc_ret\")`（缺失或 None 时安全降级）；\n"
        "  · 纯函数：禁止 import、IO、网络、随机、时间；只能读 p 里的参数；\n"
        "  · **禁止未来数据**：循环到 i 时只能访问 <=i 的元素（不能用 i+1 或整体统计）；\n"
        "  · 返回与 len(closes) 等长的 list，元素只能是 -1 / 0 / 1；\n"
        "  · 所有参数都要从 p 读取，缺省值见 params 字段。\n"
        "- markets: [\"crypto\"]\n\n"
        "输出 JSON: {\"concepts\": [...]}"
    )

    concepts: Optional[List[Dict[str, Any]]] = None
    source = "llm"

    try:
        # 2026-11-07：卡片现在要带**可执行代码**（≈60~100 行/张），2200 装不下；
        # supervisor 档（180s 超时）比 worker 档（90s）更能容下 8k 输出。
        res = llm.chat_json([{"role": "user", "content": prompt}],
                            max_tokens=8000, tier="supervisor")
        if isinstance(res, dict):
            concepts = res.get("concepts") or res.get("factors") or res.get("strategies") or []
        concepts = [c for c in (concepts or []) if isinstance(c, dict) and c.get("name")]
        if not 1 <= len(concepts) <= 8:
            raise ValueError(f"bad count {len(concepts)}")
    except Exception:
        concepts, source = FALLBACK_FACTOR_CONCEPTS, "fallback"

    existing = _existing_names()
    added, skipped = [], 0
    new_entries = []
    into_pool, forge_failed = [], []
    params_repaired, params_dropped = 0, 0

    for c in concepts:
        c_name = str(c.get("name", "未命名")).strip()
        if _similar(c_name, existing):
            skipped += 1
            continue

        params, n_rep, n_drop = normalize_entry_params(c.get("params", []))
        params_repaired += n_rep
        params_dropped += n_drop

        # 封装标准 FactorCard 元数据契约
        factor_meta = {
            "asset_type": "factor_card",
            "factor_type": c.get("factor_type", "continuous"),
            "formula": str(c.get("formula") or c.get("idea", "")),
            "signal_ref": c.get("signal_ref"),
            "data_dependency": c.get("data_dependency", ["closes", "highs", "lows", "volumes"]),
            "suitable_timeframes": c.get("suitable_timeframes", ["15m", "1h", "4h"]),
            "status": "candidate",
            "direction_prior": int(c.get("direction_prior", 1)),
            "eval_profile": {
                "ic_mean": None,
                "rank_ic": None,
                "turnover": None,
                "quantile_spread": None,
            },
        }

        entry = {
            "name": c_name,
            "family": c.get("family", "未分类"),
            "idea": c.get("idea", ""),
            "market_state": c.get("market_state", "未标注"),
            "invalidation": c.get("invalidation", "未标注"),
            "factor_meta": factor_meta,
            "params": params,
            "code": str(c.get("code") or ""),
            "markets": ["crypto"],
            "topic": topic,
            "cycle": state.get("cycle", 1),
            "source": source,
            "at": now_iso(),
        }

        path = D_KNOWLEDGE_ENTRIES / f"c{state.get('cycle', 1):03d}-{slugify(entry['name'])}.json"
        write_json_atomic(path, entry)
        existing.append(c_name.lower())
        added.append(c_name)
        new_entries.append(entry)
        # 进货入池（业务线）：有可执行代码就过沙箱三道闸，过了直接进因子池。
        if entry.get("code"):
            _ok, _why = try_register_factor(entry)
            if _ok:
                into_pool.append(c_name)
            else:
                forge_failed.append("%s(%s)" % (c_name, str(_why)[:40]))

    # D-130h：把本轮新增卡片交给 self_improve 去实现（否则卡片写完没人消费）。
    queued = enqueue_cards(new_entries, state.get("cycle", 1))
    # 进货闭环：新因子必须进选择面，且始终同时消化存量因子（不饿死库存消化）。
    _sel = {"added": 0}
    if into_pool:
        _sel = refresh_selection_surface(into_pool, tf="15m", tfs=DEFAULT_SURFACE_TFS)
    _dig = digest_selection_surface(limit=8, tfs=DEFAULT_SURFACE_TFS, include_structural=True)
    _total_sel_added = int(_sel.get("added", 0) or 0) + int(_dig.get("added", 0) or 0)
    state["knowledge_count"] = len(existing)
    # D-098 铁律 10：params 被修正/丢弃**必须出现在 digest 里**，不许静默改数据。
    params_note = ""
    if params_repaired or params_dropped:
        params_note = (f"，params规整 {params_repaired} 处"
                       f"{'（对象→数组）' if params_repaired else ''}"
                       f"{'、丢弃非对象元素 ' + str(params_dropped) + ' 个' if params_dropped else ''}")
    return {
        "node": "learn",
        "next": "knowledge",
        "digest": (f"主题[{topic}] 沉淀{len(added)}个因子资产卡片({source})，跳过{skipped}个，"
                   f"进货入池{len(into_pool)}张/失败{len(forge_failed)}张，"
                   f"选择面新增{_total_sel_added}个，"
                   f"入实现队列{queued}张，因子知识库累计{state['knowledge_count']}条"
                   f"{params_note}: {', '.join((into_pool or added)[:5])}"),
        "added": added,
        "into_pool": into_pool,
        "forge_failed": forge_failed,
        "queued": queued,
        "source": source,
        "digested": _dig,
        "params_repaired": params_repaired,
        "params_dropped": params_dropped,
    }
