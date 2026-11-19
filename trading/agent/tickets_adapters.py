# -*- coding: utf-8 -*-
"""D134 T7：五通道 → 工单账本 适配器（影子双写）。

把既有五条队列（`implement_queue` / `audit_hotfixes` / `procurement` /
`user_tasks` / `ceo_orders`）映射到 `ticket_store` 的五种 kind（02 §5.1）。

## 影子期四条硬约束（02 §5.2）

1. **只读源文件**：本模块**从不删除、不改写**任何源队列（`shadow_*` 只读 + submit）。
2. **双写失败只 `log.warning`**：任何 `submit` 异常都被吞掉并告警，绝不影响主流程。
3. **`user_tasks.json` 影子期不删除**：其"读完即删"语义只在 `TICKETS_ENABLED=on` 时由消费端保留。
4. **启动先导入存量 pending**：`import_pending()`，否则一致性脚本第一分钟就 mismatch。

## 影子期验收（09 P1-1）

源队列 `pending[-40:]` 会截断 ⇒ **不比"条数"**，比**本轮新增 key 集合**：
`mismatch()` = 源侧 pending 的 dedupe_key 集合 − 工单侧非终态 key 集合。

为什么新增而非扩展（AGENTS §1.3）：五条通道各自在自己的节点里读写队列，
生命周期/幂等是横切能力；适配器的唯一职责是"把源项翻译成工单项"，与
`ticket_store` 一起构成单一真相，避免在五个节点里各写一份映射。
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path

import config
import ticket_store as T

log = logging.getLogger("tickets_adapters")


def mode() -> str:
    """TICKETS_ENABLED ∈ {"0","shadow","on"}。默认 "0"（不启用）。"""
    return os.environ.get("TICKETS_ENABLED", "0")


def shadow_enabled() -> bool:
    return mode() in ("shadow", "on")


def on_enabled() -> bool:
    return mode() == "on"


def _evo() -> Path:
    return Path(os.environ.get("TICKETS_ADAPTER_EVOLUTION", str(config.D_EVOLUTION)))


def _strat() -> Path:
    return Path(os.environ.get("TICKETS_ADAPTER_STRATEGIES", str(config.D_STRATEGIES)))


def _read(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001 —— 源不可读 ⇒ 当空（影子不放宽主流程）
        return default


def _sha16(s) -> str:
    return hashlib.sha1(str(s).encode("utf-8")).hexdigest()[:16]


# ---------- dedupe_key 构造（与 02 §5.1 对齐，稳定、可复算） ----------

def k_factor(name) -> str:
    return "factor:%s" % name


def k_hotfix(hid) -> str:
    return "hotfix:%s" % hid


def k_procurement(cycle) -> str:
    return "procurement:%s" % cycle


def k_user(text) -> str:
    return "user:%s" % _sha16(text)


def k_ceo(order_id) -> str:
    return "ceo:%s" % order_id


def _pending_items():
    """只读地枚举五通道 pending 项 → [(kind, subject, payload, source, source_id, key)]。"""
    out = []

    # 1) implement_queue.json —— 卡片列表，按 name 去重
    for x in _read(_evo() / "implement_queue.json", []) or []:
        if not isinstance(x, dict):
            continue
        name = str(x.get("name") or "").strip()
        if not name:
            continue
        payload = {"name": name, "cycle": x.get("cycle")}
        out.append(("factor", name, payload, "learn", name, k_factor(name)))

    # 2) audit_hotfixes.json —— status == pending，按 id 去重
    for r in _read(_evo() / "audit_hotfixes.json", []) or []:
        if not isinstance(r, dict) or r.get("status") != "pending":
            continue
        hid = str(r.get("id") or "").strip()
        if not hid:
            continue
        out.append(("hotfix", str(r.get("task") or hid), dict(r), "audit", hid, k_hotfix(hid)))

    # 3) procurement.json —— **单条记录**（need=true 时建一张）
    proc = _read(_evo() / "procurement.json", {}) or {}
    if isinstance(proc, dict) and proc.get("need"):
        cyc = proc.get("cycle")
        out.append(("procurement", str(proc.get("reason") or "procurement"), dict(proc),
                    "ceo_review", str(cyc), k_procurement(cyc)))

    # 4) strategies/user_tasks.json —— 用户任务，按任务文本 hash 去重（影子期不删）
    ut = _read(_strat() / "user_tasks.json", []) or []
    if isinstance(ut, dict):  # 兼容 {"tasks":[...]} 形态
        ut = ut.get("tasks") or []
    for tk in ut:
        text = tk.get("task") if isinstance(tk, dict) else str(tk)
        text = str(text or "").strip()
        if not text:
            continue
        out.append(("user_task", text[:60], {"task": text}, "user", _sha16(text), k_user(text)))

    # 5) evolution/ceo_orders.json —— 仅 pending（可重放 failed 由消费端处理）
    for o in _read(_evo() / "ceo_orders.json", []) or []:
        if not isinstance(o, dict) or o.get("status") != "pending":
            continue
        oid = str(o.get("id") or "").strip()
        if not oid:
            continue
        out.append(("ceo_order", str(o.get("subject") or oid), dict(o),
                    "ceo_controls", oid, k_ceo(oid)))

    return out


def import_pending() -> dict:
    """影子启动：把五通道存量 pending 导入工单账本（幂等；重复项 duplicate 不计数）。"""
    counts = {}
    for kind, subject, payload, source, sid, key in _pending_items():
        try:
            r = T.submit(kind, subject, payload, source=source, source_id=sid, dedupe_key=key)
            if not r.get("duplicate"):
                counts[kind] = counts.get(kind, 0) + 1
        except Exception as e:  # noqa: BLE001 —— 影子不得影响主流程
            log.warning("tickets_adapters.import %s 失败: %s", kind, e)
            counts["errors"] = counts.get("errors", 0) + 1
    return counts


def source_keys() -> set:
    """源侧 pending 的 dedupe_key 集合（只读）。"""
    return {item[5] for item in _pending_items()}


def ticket_keys(kinds=None) -> set:
    """工单侧**非终态**的 dedupe_key 集合。"""
    ks = set()
    for tk in T.tickets():
        if kinds and tk.get("kind") not in kinds:
            continue
        if tk.get("status") in T.TERMINAL:
            continue
        ks.add(tk.get("dedupe_key", ""))
    return ks


def mismatch() -> list:
    """比对本轮新增 key 集合（**不比总数**，源有 pending[-40:] 截断）。返回缺失 key 列表。"""
    return sorted(source_keys() - ticket_keys())


# ---------- 影子双写（单条；失败只告警，绝不抛给主流程） ----------

def _shadow(kind, subject, payload, source, sid, key):
    try:
        return T.submit(kind, subject, payload, source=source, source_id=sid, dedupe_key=key)
    except Exception as e:  # noqa: BLE001
        log.warning("tickets_adapters.shadow %s 失败（忽略）: %s", kind, e)
        return None


def shadow_factor(name, cycle=0, **extra):
    payload = {"name": str(name), "cycle": cycle}
    payload.update(extra)
    return _shadow("factor", str(name), payload, "learn", str(name), k_factor(name))


def shadow_hotfix(rec):
    rec = rec if isinstance(rec, dict) else {}
    hid = str(rec.get("id") or rec.get("hotfix_id") or "").strip()
    if not hid:
        return None
    return _shadow("hotfix", str(rec.get("task") or hid), dict(rec), "audit", hid, k_hotfix(hid))


def shadow_procurement(rec, cycle=None):
    rec = rec if isinstance(rec, dict) else {}
    cyc = cycle if cycle is not None else rec.get("cycle")
    return _shadow("procurement", str(rec.get("reason") or "procurement"), dict(rec),
                   "ceo_review", str(cyc), k_procurement(cyc))


def shadow_user_task(text):
    text = str(text or "").strip()
    if not text:
        return None
    return _shadow("user_task", text[:60], {"task": text}, "user", _sha16(text), k_user(text))


def shadow_ceo_order(order):
    order = order if isinstance(order, dict) else {}
    oid = str(order.get("id") or "").strip()
    if not oid:
        return None
    return _shadow("ceo_order", str(order.get("subject") or oid), dict(order),
                   "ceo_controls", oid, k_ceo(oid))


# ---------- 消费切换（on 模式；02 §5.3） ----------

def consume_factor(limit: int = 3, worker: str = "self_improve") -> list:
    """on 模式：从工单账本 claim factor 单并 start，返回卡片形状列表（含 _ticket_id）。"""
    out = []
    for tk in T.claim(kinds=("factor",), limit=limit, worker=worker):
        try:
            T.start(tk["id"], worker=worker)
        except T.TicketError:
            pass
        p = tk.get("payload") or {}
        out.append({"name": p.get("name") or tk.get("subject"),
                    "formula": p.get("formula", ""), "family": p.get("family", ""),
                    "params": p.get("params") or [], "_ticket_id": tk["id"]})
    return out


def report_factor_done(ticket_id, cycle: int = 0):
    try:
        return T.report(ticket_id, "done", result={"cycle": cycle})
    except T.TicketError:
        return None


def running_factor_tickets() -> list:
    return [tk for tk in T.tickets(kind="factor")
            if tk.get("status") in ("claimed", "running")]
