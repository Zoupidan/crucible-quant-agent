"""分析节点：汇总本轮回测指标与因子评价表现 → LLM 提取成败特征与因子状态依赖（结构化 JSON）。"""
import json
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Tuple

import config
from config import D_EVOLUTION, D_STATE, KEEP_LESSONS
import llm
import notify
from state import now_iso, read_json, write_json_atomic
import logging


log = logging.getLogger("analyze")
_IMPORT_D_EVOLUTION = D_EVOLUTION
_ANALYZE_EPOCH_CACHE: Dict[Tuple[int, str], List[str]] = {}


def _evolution_dir() -> Path:
    if D_EVOLUTION != _IMPORT_D_EVOLUTION:
        return Path(D_EVOLUTION)
    return Path(getattr(config, "D_EVOLUTION", D_EVOLUTION))

# ── D-131：analyze 的**机器消费**动作 ─────────────────────────────────────
# 白名单 + 边界校验。模型给的自由文本一律不作数，只有这里通过的才算"动作"。
ACTIONS_FILE = D_EVOLUTION / "analysis_actions.json"
_ALLOWED_ACTION_KINDS = ("quarantine_family", "quarantine_factor",
                         "weight_adjust", "next_topic")
# D-132b：同时生效的隔离目标上限（防分析岗跨轮累积把整个搜索面砍掉）
MAX_ACTIVE_QUARANTINES = 30


def _validate_actions(raw: Any, cap: int = 3) -> List[Dict[str, Any]]:
    """把 LLM 的 actions 收敛成可执行白名单（非法项丢弃，不抛错）。

    边界：weight_adjust 的 |delta| ≤ 0.1 且非 0（与 analyze prompt 的
    "±0.1 权重邻域" 同一口径）；cycles 钳到 10~200；其余字段做长度截断。
    """
    out: List[Dict[str, Any]] = []
    if not isinstance(raw, list):
        return out
    for a in raw:
        if len(out) >= cap:
            break
        if not isinstance(a, dict):
            continue
        kind = str(a.get("kind") or "").strip()
        if kind not in _ALLOWED_ACTION_KINDS:
            continue
        if kind == "weight_adjust":
            factor = str(a.get("factor") or "").strip()
            try:
                delta = float(a.get("delta"))
            except (TypeError, ValueError):
                continue
            if not factor or delta == 0 or abs(delta) > 0.1:
                continue
            out.append({"kind": kind, "factor": factor[:80], "delta": round(delta, 3)})
        elif kind == "next_topic":
            topic = str(a.get("topic") or "").strip()
            if topic:
                out.append({"kind": kind, "topic": topic[:80]})
        else:
            target = str(a.get("target") or "").strip()
            if not target:
                continue
            try:
                cycles = int(a.get("cycles") or 50)
            except (TypeError, ValueError):
                cycles = 50
            out.append({"kind": kind, "target": target[:80],
                        "cycles": max(10, min(200, cycles))})
    return out


def _write_actions(cycle: int, actions: List[Dict[str, Any]], source: str) -> None:
    """把本轮动作并入 `evolution/analysis_actions.json`（保留最近 20 轮）。

    D-132b：**去重 + 封顶**。两小时实测：analyze 每轮产出 13~16 条隔离动作，
    跨轮累积（50 轮有效）导致 strategy 每轮丢弃 60~100 个 spec（总生成 ~120），
    等于让分析岗把搜索面砍掉一半；而它看到的"失败"多数是变体无标签造成的假失败。
    ⇒ 已在生效期内的目标不重复提议；活动隔离总数 ≤ 30。
    """
    hist = read_json(ACTIONS_FILE, [])
    if not isinstance(hist, list):
        hist = []
    active = set()
    for rec in hist:
        if not isinstance(rec, dict):
            continue
        try:
            rc = int(rec.get("cycle") or 0)
        except (TypeError, ValueError):
            continue
        if int(cycle) - rc > 200:
            continue
        for a in rec.get("actions") or []:
            if isinstance(a, dict) and a.get("kind") in ("quarantine_family", "quarantine_factor"):
                active.add(str(a.get("target")))
    kept: List[Dict[str, Any]] = []
    for a in actions:
        if a.get("kind") in ("quarantine_family", "quarantine_factor"):
            target = str(a.get("target"))
            if target in active:
                continue
            if len(active) >= MAX_ACTIVE_QUARANTINES:
                log.info("隔离活动数封顶(%d)，丢弃新提议 %s (cycle=%s)",
                         MAX_ACTIVE_QUARANTINES, target, cycle)
                continue
            active.add(target)
        kept.append(a)
    hist.append({"cycle": cycle, "source": source, "actions": kept})
    write_json_atomic(ACTIONS_FILE, hist[-20:])


def load_active_actions(cycle: int) -> Dict[str, List[Dict[str, Any]]]:
    """供消费端（strategy / learn）读取：返回仍未过期的隔离项与最新 next_topic。"""
    hist = read_json(ACTIONS_FILE, [])
    if not isinstance(hist, list):
        return {"quarantine": [], "next_topic": None}
    quarantined: List[Dict[str, Any]] = []
    adjusts: List[Dict[str, Any]] = []
    next_topic = None
    for rec in hist:
        if not isinstance(rec, dict):
            continue
        src_cycle = int(rec.get("cycle") or 0)
        if int(cycle) - src_cycle > 200:
            continue
        for a in rec.get("actions") or []:
            if not isinstance(a, dict):
                continue
            if a.get("kind") in ("quarantine_family", "quarantine_factor"):
                if int(cycle) < src_cycle + int(a.get("cycles") or 50):
                    quarantined.append(dict(a, since=src_cycle))
            elif a.get("kind") == "weight_adjust":
                if int(cycle) - src_cycle <= 5:   # 权重调整只对最近 5 轮有效
                    adjusts.append(dict(a, since=src_cycle))
            elif a.get("kind") == "next_topic" and src_cycle <= int(cycle):
                if next_topic is None or src_cycle >= next_topic.get("cycle", -1):
                    next_topic = {"topic": a.get("topic"), "cycle": src_cycle}
    # D-132b：消费端封顶——历史里可能已累积 50+ 个目标（去重上线前写入的），
    # 不封顶的话 strategy 会继续被砍掉 2/3 的 spec。取最近生效的 30 个。
    quarantined = quarantined[-MAX_ACTIVE_QUARANTINES:]
    return {"quarantine": quarantined, "weight_adjusts": adjusts, "next_topic": next_topic}


def _state_edge_summary(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """把本轮所有回测携带的 state_edge 聚合成观测表。"""
    agg: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        if "error" in r:
            continue
        se = r.get("state_edge") or {}
        for st, v in se.items():
            if not isinstance(v, dict) or not v.get("trades"):
                continue
            d = agg.setdefault(st, {"trades": 0, "wins": 0, "pf_sum": 0.0, "avg_sum": 0.0, "occ": 0})
            n = int(v.get("trades", 0))
            d["trades"] += n
            d["wins"] += int(round((v.get("win_rate") or 0) * n))
            d["pf_sum"] += float(v.get("profit_factor") or 0)
            d["avg_sum"] += float(v.get("avg_trade") or 0)
            d["occ"] += 1
    out = {}
    for st, d in agg.items():
        out[st] = {
            "trades": d["trades"],
            "win_rate": d["wins"] / max(1, d["trades"]),
            "profit_factor": round(d["pf_sum"] / max(1, d["occ"]), 3),
            "avg_trade": round(d["avg_sum"] / max(1, d["occ"]), 5),
        }
    return out


def _state_edge_lines(state_edge: Dict[str, Any]) -> List[str]:
    if not state_edge:
        return []
    lines = []
    for st, v in sorted(state_edge.items(), key=lambda kv: -kv[1]["trades"]):
        lines.append(f"[state_edge {st}] n={v['trades']} 胜率{v['win_rate']:.0%} "
                     f"PF累计={v['profit_factor']} avg累计={v['avg_trade']}")
    return lines


def _factor_eval_summary(top: int = 10) -> List[str]:
    """读取因子中台最新评价结果（IC / Rank IC / 状态依赖 IC / 换手）。"""
    lines = []
    eval_file = _evolution_dir() / "factor_eval.json"
    if eval_file.exists():
        try:
            eval_data = json.loads(eval_file.read_text(encoding="utf-8"))
            if isinstance(eval_data, list):
                for ev in eval_data[:top]:
                    fname = ev.get("factor", "?")
                    ic = float(ev.get("ic", 0.0) or 0.0)
                    rank_ic = float(ev.get("rank_ic", 0.0) or 0.0)
                    turnover = float(ev.get("turnover", 0.0) or 0.0)
                    state_ic = ev.get("state_ic", {})
                    state_ic_str = (json.dumps(state_ic, ensure_ascii=False, sort_keys=True)
                                    if isinstance(state_ic, dict) else str(state_ic))
                    lines.append(f"[因子评价] {fname}: IC={ic:.3f}, Rank_IC={rank_ic:.3f}, 换手={turnover:.2f}, State_IC={state_ic_str}")
            elif isinstance(eval_data, dict):
                factors_list = eval_data.get("factors") or []
                for ev in factors_list[:top]:
                    fname = ev.get("factor", "?")
                    ic = float(ev.get("ic", 0.0) or 0.0)
                    rank_ic = float(ev.get("rank_ic", 0.0) or 0.0)
                    turnover = float(ev.get("turnover", 0.0) or 0.0)
                    state_ic = ev.get("state_ic", {})
                    state_ic_str = (json.dumps(state_ic, ensure_ascii=False, sort_keys=True)
                                    if isinstance(state_ic, dict) else str(state_ic))
                    lines.append(f"[因子评价] {fname}: IC={ic:.3f}, Rank_IC={rank_ic:.3f}, 换手={turnover:.2f}, State_IC={state_ic_str}")
        except Exception as e:  # noqa: BLE001 —— 因子评价读取失败时降级为空并显式留痕
            log.debug("factor_eval_summary read failed (%s): %s", eval_file, e)
    return lines


def _epoch_eval_lines(cyc: int, st: Dict[str, Any]) -> List[str]:
    """按 epoch = cycle // 10 冻结因子评价快照，消除每轮前缀抖动。"""
    epoch = int(cyc or 1) // 10
    key = (epoch, str(_evolution_dir()))
    if key not in _ANALYZE_EPOCH_CACHE:
        if len(_ANALYZE_EPOCH_CACHE) >= 8:
            _ANALYZE_EPOCH_CACHE.pop(next(iter(_ANALYZE_EPOCH_CACHE)))
        _ANALYZE_EPOCH_CACHE[key] = list(st.get("eval_lines") or _factor_eval_summary())
    return _ANALYZE_EPOCH_CACHE[key]


def _compute_feature_separation(trades_detail: List[Dict[str, Any]]) -> Dict[str, Any]:
    """计算胜负交易在 MFE / MAE / 入场 CVD 上的分离度 (Separation Delta).

    Δ_X = mean(Winners) - mean(Losers)
    - Δ_MFE > 0: 盈利交易在出场前最大潜在盈利显著高于亏损交易
    - Δ_MAE: 盈利交易与亏损交易在最大逆向波动的差异
    - Δ_CVD: 盈利交易与亏损交易在入场时订单流累积量的差异
    """
    if not trades_detail:
        return {
            "delta_mfe": 0.0, "delta_mae": 0.0, "delta_cvd": 0.0,
            "win_mfe": 0.0, "loss_mfe": 0.0,
            "win_mae": 0.0, "loss_mae": 0.0,
            "win_cvd": 0.0, "loss_cvd": 0.0,
            "n_win": 0, "n_loss": 0, "n_total": 0,
        }

    winners = [t for t in trades_detail if float(t.get("pnl", 0.0) or 0.0) > 0]
    losers = [t for t in trades_detail if float(t.get("pnl", 0.0) or 0.0) <= 0]

    def _mean(arr: List[Dict[str, Any]], key: str) -> float:
        if not arr:
            return 0.0
        vals = [float(x.get(key, 0.0) or 0.0) for x in arr]
        return sum(vals) / len(vals)

    w_mfe = _mean(winners, "mfe")
    l_mfe = _mean(losers, "mfe")
    w_mae = _mean(winners, "mae")
    l_mae = _mean(losers, "mae")
    w_cvd = _mean(winners, "entry_cvd")
    l_cvd = _mean(losers, "entry_cvd")

    d_mfe = (w_mfe - l_mfe) if (winners and losers) else 0.0
    d_mae = (w_mae - l_mae) if (winners and losers) else 0.0
    d_cvd = (w_cvd - l_cvd) if (winners and losers) else 0.0

    return {
        "delta_mfe": round(d_mfe, 6),
        "delta_mae": round(d_mae, 6),
        "delta_cvd": round(d_cvd, 6),
        "win_mfe": round(w_mfe, 6),
        "loss_mfe": round(l_mfe, 6),
        "win_mae": round(w_mae, 6),
        "loss_mae": round(l_mae, 6),
        "win_cvd": round(w_cvd, 6),
        "loss_cvd": round(l_cvd, 6),
        "n_win": len(winners),
        "n_loss": len(losers),
        "n_total": len(trades_detail),
    }


def _append_diagnostic_lesson(cycle: int, sep: Dict[str, Any], best_info: Dict[str, Any]) -> None:
    """原子追加结构化成败分离诊断教训至 lessons.json (滚动 60 条上限)"""
    cap = getattr(config, "KEEP_LESSONS", 60) if 'config' in globals() else KEEP_LESSONS
    tpl = best_info.get("template", "factor_combo") if isinstance(best_info, dict) else "factor_combo"
    sym = best_info.get("symbol", "BTCUSDT") if isinstance(best_info, dict) else "BTCUSDT"
    wr = best_info.get("win_rate", 0) if isinstance(best_info, dict) else 0
    pf = best_info.get("profit_factor", 0) if isinstance(best_info, dict) else 0
    oos_s = best_info.get("oos_sharpe") if isinstance(best_info, dict) else None

    lesson_text = (
        f"【成败分离诊断 c{cycle:03d}@{sym}】"
        f"样本={sep['n_total']}笔(胜{sep['n_win']}/负{sep['n_loss']}) "
        f"ΔMFE={sep['delta_mfe']:+.4f}(胜{sep['win_mfe']:.4f}/负{sep['loss_mfe']:.4f}) "
        f"ΔMAE={sep['delta_mae']:+.4f}(胜{sep['win_mae']:.4f}/负{sep['loss_mae']:.4f}) "
        f"ΔCVD={sep['delta_cvd']:+.4f}(胜{sep['win_cvd']:.4f}/负{sep['loss_cvd']:.4f})"
    )

    n_total = sep.get("n_total", 0)
    n_win = sep.get("n_win", 0)
    n_loss = sep.get("n_loss", 0)
    d_mfe = sep.get("delta_mfe", 0.0)
    d_mae = sep.get("delta_mae", 0.0)
    win_rate = n_win / max(1, n_total)

    # 校准后的自适应建议（基于实际数据范围: ΔMFE 0.002~0.005, ΔMAE -0.003~-0.001）
    advices = []

    # 1. 胜率失衡诊断：负样本过多说明入场信号假阳性率高
    if win_rate < 0.45 and n_total >= 100:
        advices.append(f"胜率{win_rate:.0%}偏低(负样本{n_loss}笔)，需收紧score_threshold或增加因子共振数量")

    # 2. ΔMAE>0 说明亏损交易的逆向波动反而小于盈利交易——入场时机有问题
    if d_mae > 0.0005:
        advices.append(f"ΔMAE={d_mae:+.4f}>0，亏损交易逆向磨损更小，说明止损触发过于敏感或入场后缺乏缓冲空间")

    # 3. ΔMFE偏低（<0.002）说明盈利交易的潜在利润空间未被充分捕获
    if d_mfe < 0.002 and d_mfe >= 0:
        advices.append(f"ΔMFE={d_mfe:+.4f}偏低，盈利交易利润空间未充分展开，宜放宽TP或启用追踪止损")

    # 4. ΔMFE高但胜率低：高赔率低胜率策略特征，需区分大样本正常表现 vs 小样本过拟合风险
    if d_mfe > 0.004 and win_rate < 0.50:
        if n_total >= 500:
            advices.append(f"ΔMFE={d_mfe:+.4f}较高但胜率仅{win_rate:.0%}，属于低胜率高盈亏比策略特征（样本充足n={n_total}），建议优化止损/止盈参数以提升盈亏比")
        else:
            advices.append(f"ΔMFE={d_mfe:+.4f}较高但胜率仅{win_rate:.0%}，样本不足(n={n_total})，建议检查是否单点过拟合")

    # 5. 盈亏比与胜率不自洽：高胜率低PF或低胜率低PF
    if isinstance(pf, (int, float)) and pf > 0:
        if win_rate > 0.70 and pf < 2.0:
            advices.append(f"胜率{win_rate:.0%}但PF仅{pf:.1f}，高胜率低赔率陷阱，需放宽TP让利润奔跑")
        elif win_rate < 0.45 and pf < 1.5:
            advices.append(f"胜率{win_rate:.0%}且PF仅{pf:.1f}，双低组合，入场信号质量不足需重构因子权重")

    # 6. 核心因子对诊断：基于最近c904-c915连续观察的cvd_momentum+taker_exhaustion组合
    if not advices:
        # 默认精准建议（替代旧的通用模板）
        if d_mfe > 0.003:
            advices.append(f"ΔMFE={d_mfe:+.4f}尚可，保持当前taker_exhaustion权重(0.65-0.72)，微调cvd_momentum权重(-+0.05)")
        elif d_mfe > 0.001:
            advices.append(f"ΔMFE={d_mfe:+.4f}偏低，建议将taker_exhaustion权重从当前水平上调0.05-0.10以强化入场时机")

    if not advices:
        advices.append("当前分离度正常，建议维持权重邻域微调(+-0.05)与状态门控(vol_expand)择优")

    lesson_text += " 建议: " + "; ".join(advices[:2])

    entry = {
        "text": lesson_text,
        "cycle": cycle,
        "separation": sep,
        "best_template": tpl,
        "timestamp": now_iso(),
    }

    target_paths = [D_EVOLUTION / "lessons.json"]
    if D_STATE != D_EVOLUTION:
        target_paths.append(D_STATE / "lessons.json")

    for target_path in target_paths:
        try:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            lessons = read_json(target_path, [])
            if not isinstance(lessons, list):
                lessons = []
            lessons.append(entry)
            write_json_atomic(target_path, lessons[-cap:])
        except Exception:
            pass


def _is_likely_overfitted(r: Dict[str, Any]) -> bool:
    """检测明显过拟合的策略指标（胜率/PF异常高但样本量不足）。

    真实市场中，胜率>95%或PF>100几乎不可能（除高频做市外）。
    用于 _stats 选择 best 时过滤虚假策略，防止 fallback 分析报告不实指标。
    """
    wr = float(r.get("win_rate", 0.0) or 0.0)
    pf = float(r.get("profit_factor", 0.0) or 0.0)
    trades = int(r.get("trades", 0) or 0)
    # 胜率>98%一律标记（真实交易不可能）
    if wr > 0.98:
        return True
    # 高胜率+小样本
    if wr > 0.95 and trades < 200:
        return True
    # 极端PF+小样本
    if pf > 100 and trades < 100:
        return True
    return False


def _stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    ok = [r for r in rows if "error" not in r]
    if not ok:
        return {}
    by_template: Dict[str, List[Dict[str, Any]]] = {}
    for r in ok:
        by_template.setdefault(r.get("template", "factor_combo"), []).append(r)
    dynamic_lines: List[str] = []
    se_summary = _state_edge_summary(ok)
    for t, rs in sorted(by_template.items()):
        dynamic_lines.append(f"{t}: n={len(rs)} " +
                             "; ".join(f"{x.get('symbol', 'BTCUSDT')}@{x.get('tf', '15m')}{x.get('params')}→"
                                        f"胜率{x.get('win_rate', 0):.0%} 盈亏比{x.get('profit_factor', 0)}"
                                        f" 回撤{x.get('max_drawdown', 0):.0%} OOS_S{x.get('oos_sharpe')}"
                                        f" 基准S{x.get('bh_sharpe')} 超额S{x.get('excess_sharpe')}"
                                        f" 单笔最差{x.get('worst_trade')}"
                                        for x in rs))
    dynamic_lines.extend(_state_edge_lines(se_summary))
    eval_lines = _factor_eval_summary()

    all_trades: List[Dict[str, Any]] = []
    for r in ok:
        td = r.get("trades_detail")
        if isinstance(td, list):
            all_trades.extend(td)
    sep = _compute_feature_separation(all_trades)
    if all_trades:
        dynamic_lines.append(f"[成败特征分离] 样本={len(all_trades)}笔(胜{sep['n_win']}/负{sep['n_loss']}): "
                             f"ΔMFE={sep['delta_mfe']:+.4f}, ΔMAE={sep['delta_mae']:+.4f}, ΔCVD={sep['delta_cvd']:+.4f}")

    lines = list(dynamic_lines)
    if eval_lines:
        lines = dynamic_lines[:len(dynamic_lines) - (1 if all_trades else 0)] + eval_lines + (dynamic_lines[-1:] if all_trades else [])

    # 选择 best 时过滤过拟合策略（优先选稳健策略，避免报告虚假指标）
    non_overfitted = [r for r in ok if not _is_likely_overfitted(r)]
    if non_overfitted:
        best = max(non_overfitted, key=lambda r: (r.get("profit_factor", 0), r.get("win_rate", 0)))
    else:
        best = max(ok, key=lambda r: (r.get("profit_factor", 0), r.get("win_rate", 0)))
    worst = min(ok, key=lambda r: (r.get("profit_factor", 9), r.get("win_rate", 0)))
    return {"lines": lines, "dynamic_lines": dynamic_lines, "eval_lines": eval_lines,
            "best": best, "worst": worst, "n": len(ok),
            "state_edge": se_summary, "separation": sep}


def run(state: Dict[str, Any], ctx: str) -> Dict[str, Any]:
    cyc = state.get("cycle", 1)
    res = ctx_last_results(state)
    st = _stats(res)
    
    # 提取本轮所有交易明细计算特征分离度
    all_trades: List[Dict[str, Any]] = []
    for r in res:
        if "error" not in r:
            td = r.get("trades_detail")
            if isinstance(td, list):
                all_trades.extend(td)
    sep = _compute_feature_separation(all_trades)

    # 原子追加结构化成败分离诊断教训至 lessons.json
    _append_diagnostic_lesson(cyc, sep, st.get("best", {}))

    epoch = int(cyc or 1) // 10
    eval_lines = _epoch_eval_lines(cyc, st)
    epoch_block = (
        f"\n\n【Epoch {epoch} 因子评价快照】\n" + "\n".join(eval_lines)
        if eval_lines else ""
    )
    dyn_lines = st.get("dynamic_lines") if "dynamic_lines" in st else st.get("lines", [])

    prompt = (
        "你是量化回测与因子中台分析师。核心任务：分析 **BTCUSDT 单标的** 下因子评价表现与 factor_combo 组合策略成败特征。\n"
        "【特别审查维度（因子中台与状态依赖）】：\n"
        "1. **因子信息系数与状态依赖（State IC & Factor Efficacy）**：核实各个因子在特定市场状态 (trend_up, trend_down, vol_expand, vol_squeeze) 下的真实 edge；\n"
        "2. **因子组合协同与权重效应（Factor Synergy & Weights）**：审查 factor_combo 策略中因子加权与门限配置是否合理，是否存在多因子共振去噪效果；\n"
        "3. **状态门控有效性（State Gate Filtering）**：评估 state_gate (如 vol_squeeze 突破门控) 是否有效压低了假突破磨损并提升了盈亏比 (Payoff Ratio)；\n"
        "4. **严惩牛市Beta伪装与过拟合**：超额 Sharpe <= 0 或在震荡市失血 (Range_PF < 1.0) 的策略一律定性为 beta 伪装；\n"
        "5. **单标的硬约束**：严格限定于 BTCUSDT 永续合约口径。\n\n"
        '输出 JSON: {\"regime_notes\":[\"当前数据窗口的市场状态与特征证据\"],'
        '\"state_observations\":[\"因子与组合策略在不同市场状态下的表现归因，指出哪些具备非对称进攻性，哪些是beta伪装\"],'
        '\"overfit_risks\":[\"哪些组合疑似数据窥探或单段行情过度拟合，为什么\"],'
        '\"entry_optimization\":[\"对表现优秀的 factor_combo 给出具体因子权重优化 (+-0.1) 与门限/出场调优建议\"],'
        '"recommendations":["下一步因子挖掘与 factor_combo 组合实验方向"],'
        '"actions":[{"kind":"quarantine_family|quarantine_factor|weight_adjust|next_topic", ...}]}\n'
        # ── D-131：actions 是**机器消费**字段（不是给人看的文字）──────────
        # 实测（2026-11-03）：analyze 的 5 个文本数组只被塞进 prompt，没有任何机制
        # 证明它改变了生成或门禁 ⇒ 属于"发文字、拿文字"。这里让模型额外给出
        # 白名单动作，由 analyze 校验后落盘，strategy/learn 机械消费。
        "【actions 规则（机器消费；违反则整条作废）】\n"
        "- 最多 3 条；kind 只能是 quarantine_family / quarantine_factor / weight_adjust / next_topic；\n"
        "- quarantine_family|quarantine_factor: {\"kind\":...,\"target\":\"<家族或因子名>\",\"cycles\":50}（cycles 取 10~200）；\n"
        "- weight_adjust: {\"kind\":...,\"factor\":\"<因子名>\",\"delta\":±0.1 以内且非 0}；\n"
        "- next_topic: {\"kind\":...,\"topic\":\"<下一轮研究主题，≤80 字>\"}；\n"
        "- 没有可靠依据就给空数组 []，**不要编造**。\n"
        # ── D-066 对因修法：给输出规模设**硬上限**，而不是加预算 ────────────
        # 生产实测（2026-09-27，真实 analyze 任务、brief 档、5000 预算）：
        #   正文 3589 字符（≈900 token）而 `}` 数 = 0（对象**未闭合**）
        #   ⇒ reasoning 吃掉约 4100 token（82% 预算），正文在字符串中间被硬截断
        #   ⇒ JSON 必然解析失败 ⇒ 节点降级。**且这是在 brief 档（已限 low）
        #   测到的** —— 即 reasoning_effort="low" 只影响延迟，连"保护正文预算"
        #   都做不到。此前模型自发产出 4~7 条/键（合计 25~31 条、1000~1400 token）。
        # 因此**降低输出需求**才是对因：显式限死条数与字数，让正文稳落在预算内。
        "【输出纪律（硬性，违反将导致答案被截断而作废）】\n"
        "- 上述 5 个分析数组**每个最多 3 条**，每条**不超过 60 字**；actions 最多 3 条；\n"
        "- 只输出那一个 JSON 对象，键名不得增删改，值必须是字符串数组（actions 除外）；\n"
        "- 不要输出推理过程、不要 markdown 代码围栏、不要任何 JSON 以外的文字。"
        + epoch_block
        + f"\n\n历史摘要:\n{ctx}\n\n本轮回测与状态明细:\n" + "\n".join(dyn_lines)
    )
    analysis: Dict[str, Any] = {}
    source = "llm"
    fail_reason = ""
    try:
        # D-130e 撤回（2026-11-03）：曾把这里从 supervisor 降成 worker 档以省 20~30s，
        # **已回滚**。理由：本节点产出的是"哪些是 beta 伪装、哪里在过拟合、下一步往哪挖"，
        # 直接进入 lessons 并影响后续搜索方向——它不是展示层，是搜索回路的一部分。
        # **质量是目标函数，延迟是约束**：不得以降推理档/砍输出换速度，这等于把判断降级成摆设。
        # 要提速只能在"不改变推理充分性"的前提下做：并行独立调用、去重复调用、减输入冗余。
        analysis = llm.chat_json([{"role": "user", "content": prompt}], max_tokens=1500,
                                 tier="supervisor", reasoning="brief")
        if not isinstance(analysis, dict):
            # D-066：显式拦住非 dict 并**带上类型**。否则错误只会是
            # 「'list' object has no attribute 'get'」，看不出是哪一步坏的。
            raise TypeError("chat_json 返回 %s 而非 dict" % type(analysis).__name__)
        for key in ("regime_notes", "state_observations", "overfit_risks",
                    "entry_optimization", "recommendations"):
            if not isinstance(analysis.get(key), list):
                raise ValueError("missing/invalid key: %s (got %s)"
                                 % (key, type(analysis.get(key)).__name__))
        # D-131：actions 不是分析文本，是**机器消费**字段；非法项在这里丢弃，
        # 绝不允许它把整轮分析打成降级（文本结论仍然有效）。
        analysis["actions"] = _validate_actions(analysis.get("actions"))
    except Exception as _e:
        # ── D-066：降级必须留痕。照 2026-09-13 audit.py「R4 静默降级」
        # 的既有标准三件套：① 显式标注来源 ② 产物写明缺失 ③ 记日志给原因。
        # 原实现 `except Exception:` 三件全无 ⇒ 生产实测 6 次复现里 3 次因
        # 「extract_json 返回 list 碎片」而降级，而日志里**零原因**，
        # 只能靠翻落盘产物反推，排查成本极高。
        source = "fallback"
        fail_reason = "%s: %s" % (type(_e).__name__, _e)
        log.warning("analyze LLM 失败(降级为固定模板): %s", fail_reason)
        analysis = {
            "regime_notes": ["(LLM 不可用)"],
            "state_observations": [f"最佳: {st.get('best', {}).get('template', 'factor_combo')}@{st.get('best', {}).get('symbol', 'BTCUSDT')} "
                                   f"胜率{st.get('best', {}).get('win_rate', 0):.0%} 盈亏比{st.get('best', {}).get('profit_factor', 0)}"],
            "overfit_risks": ["样本内成绩含多重比较与参数拟合风险"],
            "entry_optimization": ["推进 factor_combo 权重邻域微调 (+-0.1) 与状态门控择优"],
            "recommendations": ["聚焦 BTCUSDT 15m/1h 周期，加大多因子合成与波动率挤压门控实验"],
            "actions": [],  # D-131：降级轮不产生动作，不得凭空隔离/调整
        }
    # D-066：_meta 带失败原因。**不留痕的降级等于数据说谎而无痕迹**
    # （宪法 §37.1 诚实观测条款）。source 单看只有 llm/fallback，
    # 无法回答「是传输失败、预算截断、还是 schema 不符」。
    analysis["_meta"] = {"cycle": cyc, "source": source, "n": st.get("n", 0),
                       "fail_reason": fail_reason or None}
    analysis["_state_edge_summary"] = st.get("state_edge", {})
    analysis["feature_separation"] = sep
    path = D_EVOLUTION / f"c{cyc:03d}-analysis.json"
    write_json_atomic(path, analysis)
    # D-131：把校验后的动作落盘，供 strategy（隔离/权重）与 learn（下一主题）消费。
    actions = analysis.get("actions") or []
    if actions:
        _write_actions(cyc, actions, source)

    return {
        "node": "analyze",
        "next": "challenge",
        "digest": f"因子与回测分析完成({source}) → {path.name}; "
                  f"成败分离(ΔMFE={sep['delta_mfe']:+.4f}, ΔMAE={sep['delta_mae']:+.4f}, ΔCVD={sep['delta_cvd']:+.4f}); "
                  f"状态观察{len(analysis.get('state_observations', []))}条, "
                  f"因子组合优化建议{len(analysis.get('entry_optimization', []))}条, "
                  f"机器动作{len(actions)}条",
        "separation": sep,
    }


def ctx_last_results(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    from config import D_BACKTESTS
    from state import read_json
    done = read_json(D_BACKTESTS / f"c{state.get('cycle', 1):03d}" / "done.json", {})
    return done.get("results", [])
