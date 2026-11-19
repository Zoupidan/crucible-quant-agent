"""CEO 自主控制面与治理引擎 (CEO Governance Engine)。

用途：
1. 标的严格限定：focus_symbols 强制限定 ["BTCUSDT"]（单标的硬约束）。
2. 因子池健康治理：暂停/退役低质量或高相关 (|rho| > 0.85) 因子。
3. 因子优先级与预算分配：管理有效因子池与组合探索方向。
4. 风控旋钮与命令队列下发。
5. 节点错误的升级链：统一在 main.py::handle_cycle_error（基于持久化 state 计数），
   原内存态 CEOInterceptor 已于 2026-09-13 移除（A-3，见文件内注释）。

文件: evolution/ceo_controls.json / evolution/ceo_orders.json
"""
import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from config import D_EVOLUTION
except Exception:
    D_EVOLUTION = Path(__file__).resolve().parent.parent / "evolution"

def _controls_file() -> Path:
    if "CONTROLS_FILE" in globals() and CONTROLS_FILE is not None:
        return Path(CONTROLS_FILE)
    try:
        import config as _cfg
        if hasattr(_cfg, "D_EVOLUTION") and _cfg.D_EVOLUTION is not None:
            return Path(_cfg.D_EVOLUTION) / "ceo_controls.json"
    except Exception:
        pass
    return D_EVOLUTION / "ceo_controls.json"


CONTROLS_FILE = _controls_file()


def _orders_file() -> Path:
    if "ORDERS_FILE" in globals() and ORDERS_FILE is not None:
        return Path(ORDERS_FILE)
    try:
        import config as _cfg
        if hasattr(_cfg, "D_EVOLUTION") and _cfg.D_EVOLUTION is not None:
            return Path(_cfg.D_EVOLUTION) / "ceo_orders.json"
    except Exception:
        pass
    return D_EVOLUTION / "ceo_orders.json"


ORDERS_FILE = _orders_file()


log = logging.getLogger("ceo_controls")

DEFAULT_CONTROLS: Dict[str, Any] = {
    "focus_symbols": ["BTCUSDT"],
    "paused": [],
    "factor_paused": [],
    # D-009 极端指标硬门的唯一豁免通道（c1122 事故后新增，2026-09-11）：
    # |Sharpe|>3 或 PF>3 的候选默认被终审机械否决；只有把该候选的 key 原样写入
    # 本清单才允许继续晋升——豁免必须留痕、可追责。留空 = 一律硬拦。
    "red_flag_override": [],
    "factor_priority": [
        "alpha101_006_v1",
        "alpha101_012_v1",
        "cvd_absorption_reversal_v1",
        "liquidation_spike_rejection_v1",
        "vol_expansion_momentum_v1",
    ],
    "factor_budget": {
        "max_factors_per_combo": 4,
        "max_active_factors": 25,
        "correlation_threshold": 0.85,
    },
    "exploration_notes": [
        "聚焦 BTCUSDT 单标的 15m/1h 敏捷日内周期",
        "优先推进 factor_combo 因子合成策略（加权得分、投票共识与状态门控）",
        "对高相关因子对 (|rho| > 0.85) 执行去重与健康度治理，低IC/高换手因子暂停",
    ],
    "risk_rule": {
        "max_trade_loss": 0.04,
        "consec_stop_breaker": 10,  # D-026: 10次连续止损熔断
        "mdd_retire": 0.45,
    },
    "updated_by": "audit",
    "updated_at": "2026-08-31",
}


# -------------------------------------------------------------
# CEO 基础控制面加载与存储 (强制 BTCUSDT 单标的)
# -------------------------------------------------------------

def load_controls() -> Dict[str, Any]:
    """加载 CEO 控制面配置，严格保障 focus_symbols 为 ['BTCUSDT']。"""
    c_file = _controls_file()
    try:
        if c_file.exists():
            with open(c_file, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                # 强制单标的约束
                data["focus_symbols"] = ["BTCUSDT"]
                data.setdefault("paused", [])
                data.setdefault("factor_paused", [])
                data.setdefault("factor_priority", DEFAULT_CONTROLS["factor_priority"])
                data.setdefault("factor_budget", DEFAULT_CONTROLS["factor_budget"])
                data.setdefault("exploration_notes", DEFAULT_CONTROLS["exploration_notes"])
                data.setdefault("risk_rule", DEFAULT_CONTROLS["risk_rule"])
                return data
    except (OSError, ValueError):
        pass
    return dict(DEFAULT_CONTROLS)


def load_ceo_controls() -> Dict[str, Any]:
    """load_controls 的标准兼容别名。"""
    return load_controls()


def save_controls(data: Dict[str, Any]) -> None:
    """供审计/CEO 或管理脚本写入，严格强制 focus_symbols 为 ['BTCUSDT']。"""
    c_file = _controls_file()
    c_file.parent.mkdir(parents=True, exist_ok=True)
    to_save = dict(data)
    to_save["focus_symbols"] = ["BTCUSDT"]
    tmp = str(c_file) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(to_save, f, ensure_ascii=False, indent=2)
    os.replace(tmp, c_file)


def save_ceo_controls(data: Dict[str, Any]) -> None:
    """save_controls 的标准兼容别名。"""
    save_controls(data)


def focus_symbols() -> List[str]:
    """返回当前专注交易标的，严格锁定为 ['BTCUSDT']。"""
    return ["BTCUSDT"]


def is_symbol_allowed(symbol: str) -> bool:
    """检查交易标的是否在授权名单内（严格单标的 BTCUSDT）。"""
    if not symbol:
        return False
    return symbol.strip().upper() in [s.upper() for s in focus_symbols()]


def is_paused(name: str) -> bool:
    """CEO 暂停名单检查（模板或因子）：精确匹配或前缀匹配。"""
    if not name:
        return False
    # 2026-09-15 修2：系统级熔断键（GATED_CONTROLS）不参与模板/因子名匹配。
    # 原因：is_paused 用"名字相等或名字以暂停项开头"做前缀匹配，若熔断键落入
    # 此处，任何恰好以 "freeze_" 开头命名的模板/因子都会被误杀，且熔断语义
    # 会被池构建逻辑稀释。熔断只走 is_frozen()，模板/因子只走本函数。
    if name in GATED_CONTROLS or any(
            name == g or name.startswith(g) for g in GATED_CONTROLS):
        return False
    controls = load_controls()
    # 检查模板暂停列表与因子暂停列表
    all_paused = list(controls.get("paused") or []) + list(controls.get("factor_paused") or [])
    for p in all_paused:
        p_str = str(p).strip()
        if not p_str:
            continue
        if p_str in GATED_CONTROLS:
            continue
        if name == p_str or name.startswith(p_str):
            return True
    return False


# ----------------------------------------------------------------------------
# 2026-09-15 修2：系统级熔断（gated controls）。
# ----------------------------------------------------------------------------
# 背景（c1703 实测）：audit 的 LLM 把 "self_evolution_write"、
# "new_strategy_promotion_until_instruments_revalidated"、
# "factor_combo@BTCUSDT@5m 极端红旗候选上架" 写进 ceo_controls.json 的 paused，
# 但生产代码里这三个措辞**零个执行点** —— 熔断令已生效、被冻结者照写不误。
# 本次修复：熔断措辞收敛为两个有真实闸门的键，执行点如下 ——
#   freeze_self_evolution_write → self_improve.run() 入口（只观测不写文件）
#   freeze_promotion            → evolve.run() ② 终审晋升（滞留不晋升，仍记账可观测）
# 旧措辞（self_evolution_write / new_strategy_promotion_until_instruments_revalidated /
# 极端红旗候选上架）在 gated_controls() 被**丢弃并记 exploration_notes**：
# 它们从未被执行过，丢弃它们不改变任何行为，只消除"以为有熔断"的幻觉。
# 红旗候选的上架冻结走既有红旗硬门（evolve_review ② 极端指标硬门），不另设键。
GATED_CONTROLS = frozenset({
    "freeze_self_evolution_write",
    "freeze_promotion",
})

_LEGACY_GATED_ALIASES = {
    "self_evolution_write": "freeze_self_evolution_write",
    "new_strategy_promotion_until_instruments_revalidated": "freeze_promotion",
}


def gated_controls(paused_list) -> List[str]:
    """把 paused 里的自由文本收敛为可执行的熔断键（未知键丢弃）。"""
    out = []
    for p in (paused_list or []):
        s = str(p).strip()
        if not s:
            continue
        if s in GATED_CONTROLS:
            if s not in out:
                out.append(s)
            continue
        if s in _LEGACY_GATED_ALIASES:
            mapped = _LEGACY_GATED_ALIASES[s]
            if mapped not in out:
                out.append(mapped)
    return out


def is_frozen(key: str) -> bool:
    """系统级熔断检查：只认 GATED_CONTROLS 里的键。"""
    if key not in GATED_CONTROLS:
        return False
    controls = load_controls()
    for p in list(controls.get("paused") or []):
        s = str(p).strip()
        if s == key or _LEGACY_GATED_ALIASES.get(s) == key:
            return True
    return False


def is_factor_paused(factor_name: str) -> bool:
    """检查特定因子是否被 CEO 治理暂停。"""
    return is_paused(factor_name)


def pause_factor(factor_name: str, reason: str = "") -> bool:
    """CEO 因子治理：暂停低质或冗余因子。"""
    if not factor_name:
        return False
    ctrl = load_controls()
    fp = list(ctrl.get("factor_paused") or [])
    if factor_name not in fp:
        fp.append(factor_name)
        ctrl["factor_paused"] = fp
        notes = list(ctrl.get("exploration_notes") or [])
        if reason:
            notes.append(f"暂停因子 {factor_name}: {reason[:100]}")
            ctrl["exploration_notes"] = notes[-10:]
        save_controls(ctrl)
        return True
    return False


def retire_factor(factor_name: str, reason: str = "") -> bool:
    """CEO 因子治理：退役失效因子。"""
    if not factor_name:
        return False
    ctrl = load_controls()
    ret = list(ctrl.get("retire") or [])
    if factor_name not in ret:
        ret.append(factor_name)
        ctrl["retire"] = ret
        fp = list(ctrl.get("factor_paused") or [])
        if factor_name not in fp:
            fp.append(factor_name)
            ctrl["factor_paused"] = fp
        notes = list(ctrl.get("exploration_notes") or [])
        if reason:
            notes.append(f"退役因子 {factor_name}: {reason[:100]}")
            ctrl["exploration_notes"] = notes[-10:]
        save_controls(ctrl)
        return True
    return False


def check_factor_action(factor_name: str) -> str:
    """查询因子治理状态：'paused' 或 'allowed'。"""
    return "paused" if is_factor_paused(factor_name) else "allowed"


def record_factor_action(factor_name: str, action: str, reason: str = "") -> bool:
    """记录并执行因子治理动作。"""
    act = (action or "").lower().strip()
    if act in ("pause", "paused"):
        return pause_factor(factor_name, reason=reason)
    if act in ("retire", "retired"):
        return retire_factor(factor_name, reason=reason)
    return False


def record_symbol_action(symbol: str, action: str, reason: str = "") -> bool:
    """记录交易标的治理动作（严格守护单标的 BTCUSDT）。"""
    if not is_symbol_allowed(symbol):
        log.warning("Symbol %s is not allowed (strict single-symbol BTCUSDT)", symbol)
        return False
    if reason:
        ctrl = load_controls()
        notes = list(ctrl.get("exploration_notes") or [])
        notes.append(f"标的动作 [{symbol}] {action}: {reason[:100]}")
        ctrl["exploration_notes"] = notes[-10:]
        save_controls(ctrl)
    return True


def record_symbol_failure(symbol: str, error: str = "") -> None:
    """记录标的执行故障。"""
    log.warning("Symbol failure recorded for %s: %s", symbol, error[:100])


def paused_digest() -> str:
    """返回暂停模板与因子的摘要（空返回 ""，供 strategy 条件渲染——2026-09-13 P0-4）。"""
    controls = load_controls()
    paused = list(controls.get("paused") or []) + list(controls.get("factor_paused") or [])
    return ", ".join(str(x) for x in set(paused)) if paused else ""


def factor_paused_digest() -> str:
    """返回暂停因子的摘要。"""
    controls = load_controls()
    paused = list(controls.get("factor_paused") or [])
    return ", ".join(str(x) for x in paused) if paused else ""


def notes_digest() -> str:
    """返回探索指令摘要（空返回 ""）。"""
    controls = load_controls()
    notes = controls.get("exploration_notes") or []
    if not notes:
        return ""
    return "\n".join(f"- {str(x)[:200]}" for x in notes[-5:])


def risk_rule() -> Dict[str, Any]:
    """返回 CEO 风控覆盖项（并入调用方 RISK_RULE 使用）。"""
    controls = load_controls()
    return controls.get("risk_rule") or DEFAULT_CONTROLS["risk_rule"]


def get_factor_priority() -> List[str]:
    """获取优先探索/组合的因子列表。"""
    controls = load_controls()
    return list(controls.get("factor_priority") or DEFAULT_CONTROLS["factor_priority"])


def get_factor_budget() -> Dict[str, Any]:
    """获取因子池预算与相关性阈值配置。"""
    controls = load_controls()
    return dict(controls.get("factor_budget") or DEFAULT_CONTROLS["factor_budget"])


# -------------------------------------------------------------
# CEO → 执行总监 命令队列
# -------------------------------------------------------------

def load_orders() -> List[Dict[str, Any]]:
    o_file = _orders_file()
    try:
        if o_file.exists():
            with open(o_file, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
    except (OSError, ValueError):
        pass
    return []


def save_orders(orders: List[Dict[str, Any]]) -> None:
    o_file = _orders_file()
    o_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(o_file) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(orders, f, ensure_ascii=False, indent=2)
    os.replace(tmp, o_file)


def pending_orders() -> List[Dict[str, Any]]:
    """待执行命令 = pending + 失败次数<2 的 failed（有界重放一次）。

    2026-09-13 修复：旧实现 failed 即终态，一次执行器故障（如 LLM 输出非 JSON）
    就把整批命令永久打死（实测 12/35 条 failed 无一重试）。重放有界：attempts≥2
    不再返回，防止无效命令无限占用执行带宽。历史 failed 记录无 attempts 字段，
    按已尝试 1 次计（补一次机会）。"""
    out = []
    for r in load_orders():
        st = r.get("status")
        if st == "pending":
            out.append(r)
        elif st == "failed" and int(r.get("attempts") or 1) < 2:
            out.append(r)
    return out


def append_order(task: str, params: Optional[Dict[str, Any]] = None, priority: int = 1) -> str:
    """下发新 CEO 命令至队列。"""
    orders = load_orders()
    order_id = f"order_{int(time.time() * 1000)}"
    orders.append({
        "id": order_id,
        "task": task,
        "status": "pending",
        "priority": priority,
        "params": params or {},
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    })
    save_orders(orders)
    return order_id


def mark_order_done(order_id: str, cycle: Optional[int] = None, note: str = "") -> None:
    orders = load_orders()
    changed = False
    for r in orders:
        if r.get("id") != order_id:
            continue
        # 2026-09-13 审计 P0-2 修复：与 mark_order_failed 对称——重放中的
        # failed(attempts<2) 记录执行成功时也必须能关闭，否则无限重放
        st = r.get("status")
        if st == "pending" or (st == "failed" and int(r.get("attempts") or 1) < 2):
            r["status"] = "done"
            r["resolved_cycle"] = cycle
            r["note"] = note[:300]
            changed = True
    if changed:
        save_orders(orders)


def mark_order_failed(order_id: str, cycle: Optional[int] = None, note: str = "") -> None:
    orders = load_orders()
    changed = False
    for r in orders:
        if r.get("id") != order_id:
            continue
        st = r.get("status")
        requeued = (st == "failed" and int(r.get("attempts") or 1) < 2)
        if st == "pending" or requeued:
            # attempts 记录真实执行尝试次数（2026-09-13）：failed+attempts<2 的记录
            # 会被 pending_orders() 重放一次，再次失败即永久 failed（attempts>=2）
            r["attempts"] = int(r.get("attempts") or 0) + 1
            r["status"] = "failed"
            r["resolved_cycle"] = cycle
            r["note"] = note[:300]
            changed = True
    if changed:
        save_orders(orders)


def record_order_filled(order_id: str, cycle: Optional[int] = None, note: str = "") -> None:
    """mark_order_done 的别名。"""
    mark_order_done(order_id, cycle, note)


def orders_digest() -> str:
    orders = pending_orders()
    if not orders:
        return "（暂无CEO命令）"
    return "\n".join(f"- [{r.get('id')}] {r.get('task')}" for r in orders[-5:])


# -------------------------------------------------------------
# A-3 修复（2026-09-13）：移除已死的 CEOInterceptor
# -------------------------------------------------------------
# 原 CEOInterceptor（双门禁升级 N>=3）及其全局包装函数在整个 trading/agent 内
# 无任何生产调用者，且其计数器为内存态——main.py 出错即 sys.exit(1) 交 systemd
# 重启，内存计数随进程清零，客观上永远到不了 N>=3。
# 真正生效的升级链在 main.py::handle_cycle_error：基于持久化的 state[errors][node]
# 与 audit_hotfixes.json 状态决定 原地重试 / 交 self_improve / 升级董事会。
# 为避免双重真相与声称存在却不生效的假治理，此处删除死代码，统一到 main.py 一条链。
# 若未来需要更细的多签名自愈矩阵，请基于持久化状态重建，勿再引入内存态并行实现。


def notify_ceo(message: str, orders: Optional[List[Dict[str, Any]]] = None) -> None:
    """向 CEO 治理层通报系统治理事项并登记审计订单。"""
    log.info("【向CEO治理层通报】: %s", message)
    if orders:
        current_orders = load_orders()
        for o in orders:
            if not any(x.get("id") == o.get("id") for x in current_orders):
                current_orders.append(o)
        save_orders(current_orders)

