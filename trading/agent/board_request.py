# -*- coding: utf-8 -*-
"""CEO → 董事会申请通道（底线不可自改，只能申请）。

董事会指令
----------
「非对称盈亏比 + 高换手 + 周内持仓，这是底线，要改让 CEO 自己发通知给我
  向董事会申请并给出理由」
「董事会通知渠道之前有，就是走 telegram 的，别给解开次数限制」

设计原则
--------
1. **文件是持久通道，Telegram 只是通知**。
   既有 Telegram 分级限流（T2：每日 3 次 + 同主题 6h 冷却）**一律不解除**。
   限流把通知挡掉时，**申请仍在队列里**，不会丢。
2. **pending 不改任何东西**。只有 `approved` 才允许放宽阶梯/底线。
3. **一套通道，不新建第二套**：通知复用 `notify.board(tag=…)`（Tier 2），
   不自己发 HTTP、不绕过限流。
4. **全部留痕**：申请、批准、驳回、过期都进 CEO 命令队列存储（见下）。

存储：复用 `ceo_controls` 的订单存储（2026-11-02 合并，消除第二份 JSON）
----------------------------------------------------------------------
旧实现自己维护 `state/board_requests.json`，而 `ceo_controls` 早有
`append_order / load_orders / save_orders / pending_orders` + `evolution/ceo_orders.json`
——同一种「待办 + 留痕」被写了两遍（AGENTS.md §1.3 点名的重复之一）。现改为：

- **申请 = `append_order(task="board_request", params={...})`**，参数里带
  `item / from_value / to_value / reason / expected_effect / risk / reversible /
  expires_at / cycle`，**生命周期状态的正本写在 `params["status"]`**
  （`pending / approved / rejected / expired`）。
- ⚠️ **顶层 `status` 刻意取 `board_*` 这一「非执行」命名空间**，不用 `pending`：
  `ceo_controls.pending_orders()` 只认 `pending` 与「可重放的 failed」，
  而 `nodes/self_improve.py::_mark_orders` 会把队列里**所有** pending 订单
  **一律**标成 done / failed（`:980-986`，输入是 `:1111` 的 `pending_orders()`）。
  若把董事会审批留在执行队列的 status 机上，自愈层每跑一轮就等于
  「批量批准 / 驳回底线变更」—— 那比重复存储严重得多。所以：
  **存储复用，审批状态机不复用**（`mark_order_done/failed` 在本模块刻意不调用，
  调了也是空操作，见 `approve()` 注释）。
- **迁移期**：旧的 `state/board_requests.json` 若存在，**只读并合并**（按 id 去重），
  **不删**。读操作在内存里合并（零写入），第一次写操作把合并结果落进新存储。

fail-closed 语义（不许变）
--------------------------
`is_approved` 读不到存储 ⇒ `False`。注意 `ceo_controls.load_orders()` 把
「文件不存在 / 坏 / 权限错」统一返回 `[]`（`except (OSError, ValueError): pass`），
返回值**分不出「没有」与「读不到」**，故本模块在「空但文件确实存在」这种歧义态下
自己再核一次可解析性；判别失败一律按读不到处理。
"""
from __future__ import annotations

import contextlib
import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

log = logging.getLogger("board_request")

#: 可申请变更的条目。新增条目时同步更新 `_ITEM_LABEL`。
#: ⚠️ D-129：阶梯由 8 级重定义为 0..6 七级后，动 DSR 的是**第 5 级**；
#: 旧条目 `LADDER_7` **保留**（历史申请记录里可能已有它，删掉会让旧记录变孤儿），
#: 新增 `LADDER_5` 作为现行条目。两者语义相同、互不批量授权。
ITEMS = ("F1", "F2", "F3", "LADDER_2", "LADDER_4", "LADDER_5", "LADDER_7")

_ITEM_LABEL = {
    "F1": "非对称盈亏比（底线）",
    "F2": "高换手（底线）",
    "F3": "周内持仓（底线）",
    # D-132c（2026-11-03）：放宽类阶梯（2/4 级）必须董事会批准，不得自动降门禁。
    "LADDER_2": "放宽阶梯第 2 级：inner_n 地板 30 → 20（放宽）",
    "LADDER_4": "放宽阶梯第 4 级：E 门 0.20R → 0.15R（放宽）",
    "LADDER_5": "放宽阶梯第 5 级：DSR 门槛改为入场前历史 p99 固定分位",
    "LADDER_7": "放宽阶梯第 7 级（旧编号，D-129 后等价于第 5 级）：DSR 门槛放宽",
}

#: 申请超时（秒）。超时未批 ⇒ 自动过期，CEO 不得无限重试。
DEFAULT_TTL = 72 * 3600

#: 同一 item 最多允许重试（过期后）次数，防"申请风暴"。
MAX_RETRIES = 3

#: 在 CEO 命令队列里标识本模块的记录（`task` 字段）。
TASK_NAME = "board_request"

_ST_PENDING = "pending"
_ST_APPROVED = "approved"
_ST_REJECTED = "rejected"
_ST_EXPIRED = "expired"
#: D-150：批准被撤回。旧的 approved_at/approved_by 保留以便留痕。
_ST_REVOKED = "revoked"

#: 审批态 → 队列顶层 status。刻意不与执行队列共用（见模块头注释）。
_TOP_STATUS = {
    _ST_PENDING: "board_pending",
    _ST_APPROVED: "board_approved",
    _ST_REJECTED: "board_rejected",
    _ST_EXPIRED: "board_expired",
    _ST_REVOKED: "board_revoked",
}
_STATUS_OF_TOP = dict((v, k) for k, v in _TOP_STATUS.items())

#: 同一毫秒内多次提交时用于定位「刚写进去的那一条」（append_order 的 id 只到毫秒）。
_SEQ = [0]


# -------------------------------------------------------------
# 依赖（两种导入上下文都支持：生产 agent/ 在 sys.path 上；测试走包导入）
# -------------------------------------------------------------
def _ceo_controls():
    """取 `ceo_controls` 模块对象。

    包上下文优先（`agent.board_request` → `agent.ceo_controls`），否则退回
    生产形态（`import ceo_controls`）。两种上下文各只用一个模块实例，
    避免「同一次判定读了两个不同模块的两份状态」。
    """
    try:
        from . import ceo_controls as _cc
        return _cc
    except (ImportError, ValueError, SystemError):
        import ceo_controls as _cc
        return _cc


# -------------------------------------------------------------
# 路径
# -------------------------------------------------------------
def _state_dir() -> str:
    return os.environ.get("DSH_STATE_DIR") or os.path.expanduser("~/trading/state")


def requests_path() -> str:
    """**旧**存储路径（迁移期只读；本模块不再写它）。"""
    return os.path.join(_state_dir(), "board_requests.json")


_SANDBOX_WARNED = False


def _orders_path() -> Path:
    """订单存储路径：**默认就是 `ceo_controls` 的那一份**（单一真源）。

    只有测试/沙箱（显式 `DSH_BOARD_ORDERS_FILE`，或既有的 `DSH_STATE_DIR` 隔离）
    才会改向；生产一个都不设 ⇒ 与 `ceo_controls.ORDERS_FILE` 逐字节同一文件。
    """
    global _SANDBOX_WARNED
    override = (os.environ.get("DSH_BOARD_ORDERS_FILE") or "").strip()
    if override:
        return Path(override)
    sandbox = (os.environ.get("DSH_STATE_DIR") or "").strip()
    if sandbox:
        if not _SANDBOX_WARNED:
            _SANDBOX_WARNED = True
            log.warning("board_request 使用沙箱存储 %s/ceo_orders.json"
                        "（DSH_STATE_DIR 已设；生产不设此变量）", sandbox)
        return Path(sandbox) / "ceo_orders.json"
    return Path(_ceo_controls().ORDERS_FILE)


@contextlib.contextmanager
def _store() -> Iterator[Any]:
    """把 `ceo_controls` 的存储**指向**本模块解析出的路径，退出时复原。

    `ceo_controls._orders_file()` 优先读模块全局 `ORDERS_FILE`，这是它自己的
    覆盖钩子（不是私有函数调用）。沙箱下必须临时改向，否则测试的读/写会落到
    真实的 `evolution/ceo_orders.json` 上（那是生产运行态文件）。
    """
    cc = _ceo_controls()
    path = _orders_path()
    prev = getattr(cc, "ORDERS_FILE", None)
    try:
        cc.ORDERS_FILE = path
        yield cc
    finally:
        cc.ORDERS_FILE = prev


# -------------------------------------------------------------
# 读（区分「没有」与「读不到」）
# -------------------------------------------------------------
def _read_orders() -> Tuple[List[Dict[str, Any]], Optional[str]]:
    """→ (订单记录, 失败原因|None)。失败原因非空 ⇒ 调用方按 fail-closed 处理。"""
    cc = _ceo_controls()
    path = _orders_path()
    try:
        records = cc.load_orders()
    except Exception as e:  # noqa: BLE001 —— 读不到要能被上层区分，不许静默当空
        return [], "ceo_controls.load_orders() 抛错（%s: %s）" % (type(e).__name__, e)
    if not isinstance(records, list):
        return [], "订单存储不是列表（%s）" % type(records).__name__
    if records:
        return records, None
    if not path.exists():
        return [], None          # 文件不存在 = 真的没有订单（常态，不是故障）
    # 空结果 + 文件存在 = 歧义态：ceo_controls 把「坏文件」也返回 []，这里自己核一次。
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return [], "订单存储不可解析（%s: %s）" % (type(e).__name__, e)
    if not isinstance(data, list):
        return [], "订单存储顶层不是列表（%s）" % type(data).__name__
    return [], None


def _legacy_records() -> Tuple[List[Dict[str, Any]], Optional[str]]:
    """读旧 `state/board_requests.json`（**只读，从不删除**）→ (迁移形态记录, 失败原因)。"""
    path = requests_path()
    if not os.path.exists(path):
        return [], None
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except Exception as e:  # noqa: BLE001
        return [], "旧申请文件不可解析（%s: %s）" % (type(e).__name__, e)
    reqs = d.get("requests") if isinstance(d, dict) else None
    if not isinstance(reqs, list):
        return [], "旧申请文件结构异常（顶层不是 {requests:[...]}）"
    out: List[Dict[str, Any]] = []
    for r in reqs:
        if not isinstance(r, dict) or not r.get("id"):
            continue
        st = str(r.get("status") or _ST_PENDING)
        if st not in _TOP_STATUS:
            st = _ST_PENDING
        params = dict((k, v) for k, v in r.items() if k not in ("id", "status"))
        params["status"] = st
        params["legacy"] = True
        params["legacy_source"] = path
        out.append({
            "id": r["id"],
            "task": TASK_NAME,
            "status": _TOP_STATUS[st],
            "priority": 1,
            "params": params,
            "created_at": r.get("at") or "",
            "source": TASK_NAME,
        })
    return out, None


def _all() -> Tuple[List[Dict[str, Any]], Optional[str]]:
    """订单存储 ∪ 旧文件（按 id 去重；旧文件读不到也算读不到 ⇒ fail-closed）。"""
    with _store():
        records, err = _read_orders()
        if err:
            return records, err
        legacy, lerr = _legacy_records()
        if lerr:
            return records, lerr
        known = set(r.get("id") for r in records)
        return records + [r for r in legacy if r.get("id") not in known], None


# -------------------------------------------------------------
# 形状（对外仍是旧的扁平记录，调用方 ceo_review / 测试不受影响）
# -------------------------------------------------------------
_EXTRA_KEYS = ("approved_at", "approved_by", "rejected_at", "rejected_by",
               "reject_note", "expired_at", "notified", "notify_note",
               "legacy", "legacy_source", "revoked_at", "revoked_by", "note")


def _view(rec: Dict[str, Any]) -> Dict[str, Any]:
    """订单记录 → 旧 API 的扁平申请记录。"""
    p = dict(rec.get("params") or {})
    st = p.get("status") or _STATUS_OF_TOP.get(str(rec.get("status")), str(rec.get("status")))
    out: Dict[str, Any] = {
        "id": rec.get("id"),
        "task": rec.get("task"),
        "at": p.get("at") or rec.get("created_at"),
        "ts": p.get("ts"),
        "cycle": p.get("cycle"),
        "item": p.get("item"),
        "item_label": p.get("item_label") or _ITEM_LABEL.get(str(p.get("item")), p.get("item")),
        "from_value": p.get("from_value"),
        "to_value": p.get("to_value"),
        "reason": p.get("reason"),
        "expected_effect": p.get("expected_effect", ""),
        "risk": p.get("risk", ""),
        "reversible": p.get("reversible", True),
        "status": st,
        "expires_at": p.get("expires_at"),
    }
    for k in _EXTRA_KEYS:
        if k in p:
            out[k] = p[k]
    return out


def _now_str(ts: Optional[float] = None) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts if ts else time.time()))


def _mine(rec: Dict[str, Any]) -> bool:
    return rec.get("task") == TASK_NAME


def _find(records: List[Dict[str, Any]], req_id: str) -> Optional[Dict[str, Any]]:
    for r in records:
        if r.get("id") == req_id and _mine(r):
            return r
    return None


# -------------------------------------------------------------
# 通知（复用既有 Tier 2，不新开通道）
# -------------------------------------------------------------
def _notify(text: str) -> bool:
    """走既有 Tier 2 董事会纪要通道（**受每日 3 次 + 6h 冷却限制，不解除**）。

    通知失败/被限流**不影响申请本身**——申请已在队列里。
    """
    try:
        # 延迟导入，且**两种上下文都支持**：
        #   生产 —— agent/ 在 sys.path 上，模块名就是 `notify`
        #   测试 —— 以 `agent.board_request` 包导入，需走 `agent.notify`
        # ⚠️ 包上下文**必须**取包内那一个：`tests/test_board_request.py` 用
        # `from agent import notify` 给 `board` 打桩，而 `agent.notify` 与顶层
        # `notify` 是**两个不同模块对象**（实测 `top is ag` = False）。旧实现一律
        # 取顶层 ⇒ 桩打不中，测试的「通知失败」用例实际走的是真实外发。
        try:
            from . import notify as _n
        except (ImportError, ValueError, SystemError):
            import notify as _n
        return bool(_n.board(text, tag="board_request", high=False))
    except Exception as e:  # noqa: BLE001
        log.warning("董事会通知未发出（申请已入队，不受影响）: %r", e)
        return False


# -------------------------------------------------------------
# 写（全部落进 ceo_controls 的订单存储）
# -------------------------------------------------------------
def _patch_params(req_id: str, patch: Dict[str, Any]) -> bool:
    """把 `patch` 合进某条申请的 params 并落盘（生命周期状态的正本在这里）。"""
    with _store() as cc:
        records, err = _all()
        if err:
            log.warning("董事会申请落盘被跳过：存储读不到（%s）", err)
            return False
        rec = _find(records, req_id)
        if rec is None:
            return False
        params = rec.setdefault("params", {})
        params.update(patch)
        if params.get("status") in _TOP_STATUS:
            rec["status"] = _TOP_STATUS[params["status"]]
        cc.save_orders(records)
        return True


def submit(
    item: str,
    from_value: Any,
    to_value: Any,
    reason: str,
    expected_effect: str = "",
    risk: str = "",
    reversible: bool = True,
    cycle: Optional[int] = None,
    ttl: int = DEFAULT_TTL,
) -> Dict[str, Any]:
    """提交一条变更申请。返回申请记录（status 恒为 pending）。

    **本函数不改变任何阈值**——只是登记 + 通知。
    """
    if item not in ITEMS:
        raise ValueError("不支持的申请条目: %r（允许: %s）" % (item, ", ".join(ITEMS)))
    if not (reason or "").strip():
        raise ValueError("申请必须给出理由（董事会要求）")

    # D-136-B（2026-11-13）：TTL 必须在**写入前**真正生效。旧实现里 `expire_stale`
    # 全仓**没有任何生产调用点**（只有测试）⇒ 超时的 pending 永远停在 pending，
    # 而下面的「同一 item 已有 pending ⇒ 不重复提交」于是变成**永久封锁**。
    # 实测：生产 `evolution/ceo_orders.json` 里 2026-11-07 的 LADDER_2 已过 72h
    # 仍是 pending。此处先结算；结算失败不得阻断本条申请（fail-open，理由同
    # `expire_stale` 自己的写侧语义：它只是把过期事实落盘，不批准任何东西）。
    try:
        expire_stale()
    except Exception as e:  # noqa: BLE001
        log.warning("submit 前 expire_stale 失败（%s: %s）；本条申请继续，过期记录本次不清算",
                    type(e).__name__, e)

    _SEQ[0] += 1
    uid = "%d-%d-%d" % (int(time.time() * 1000), os.getpid(), _SEQ[0])

    with _store() as cc:
        records, err = _all()
        if err:
            # 读不到就写 = 覆盖别人的订单。宁可失败也不销毁执行队列。
            raise RuntimeError("董事会申请存储读不到（%s）；拒绝写入以免覆盖既有订单" % err)

        # 同一 item 已有 pending ⇒ 不重复提交（防风暴）
        for r in records:
            if not _mine(r):
                continue
            v = _view(r)
            if v.get("item") == item and v.get("status") == _ST_PENDING:
                log.info("item=%s 已有 pending 申请 %s，不重复提交", item, v.get("id"))
                return v

        # 过期重试次数上限
        retries = 0
        for r in records:
            if not _mine(r):
                continue
            v = _view(r)
            if v.get("item") == item and v.get("status") == _ST_EXPIRED:
                retries += 1
        if retries >= MAX_RETRIES:
            raise RuntimeError("item=%s 已过期重试 %d 次，不得继续申请" % (item, retries))

        now = time.time()
        params = {
            "item": item,
            "item_label": _ITEM_LABEL.get(item, item),
            "from_value": from_value,
            "to_value": to_value,
            "reason": reason.strip(),
            "expected_effect": (expected_effect or "").strip(),
            "risk": (risk or "").strip(),
            "reversible": bool(reversible),
            "cycle": cycle,
            "at": _now_str(now),
            "ts": now,
            "status": _ST_PENDING,
            "expires_at": now + ttl,
            "_uid": uid,      # 同一毫秒多次提交时用它定位「刚写进去的那条」
        }
        oid = cc.append_order(TASK_NAME, params, priority=1)
        # 第二次写：把顶层 status 规范到 board_* 命名空间（见模块头：不得进执行队列），
        # 并顺带把旧文件按 id 合并落盘（迁移）。窗口 ~1ms；规范化失败则回滚新建记录。
        records, err = _all()
        rec = None
        if not err:
            rec = next((r for r in records
                        if dict(r.get("params") or {}).get("_uid") == uid), None)
        if err or rec is None:
            try:
                cc.save_orders([r for r in (cc.load_orders() or []) if r.get("id") != oid])
            except Exception:  # noqa: BLE001
                log.exception("董事会申请回滚失败（残留订单 %s）", oid)
            raise RuntimeError("董事会申请写入后读不回（id=%s，%s）；已回滚"
                               % (oid, err or "未找到本次记录"))
        # append_order 的 id 只到毫秒：同毫秒重复时给本次记录换个不冲突的 id
        if sum(1 for r in records if r.get("id") == oid) > 1:
            rec["id"] = "%s-%d" % (oid, _SEQ[0])
        rec["status"] = _TOP_STATUS[_ST_PENDING]
        rec["source"] = TASK_NAME
        cc.save_orders(records)

    rec_view = _view(rec)
    text = (
        "📋 【董事会申请】%s\n"
        "条目：%s\n"
        "变更：%s → %s\n"
        "理由：%s\n"
        "预期：%s\n"
        "风险：%s\n"
        "可逆：%s\n"
        "申请号：%s（未批准前**不生效**，%d 小时后过期）"
        % (rec_view["item_label"], rec_view["item"], from_value, to_value,
           rec_view["reason"], rec_view["expected_effect"] or "—",
           rec_view["risk"] or "—", "是" if rec_view["reversible"] else "否",
           rec_view["id"], ttl // 3600)
    )
    rec_view["notified"] = _notify(text)
    if not rec_view["notified"]:
        rec_view["notify_note"] = ("通知被限流或失败；申请已落盘（CEO 命令队列），"
                                   "将在下一次可用窗口随纪要发出")
        if not _patch_params(rec_view["id"], {"notified": False,
                                              "notify_note": rec_view["notify_note"]}):
            log.warning("notify_note 未能落盘（申请本身仍在队列里，id=%s）", rec_view["id"])
    return rec_view


def expire_stale(now: Optional[float] = None) -> int:
    """把超时未批的申请标记为 expired。返回过期条数。"""
    now = now or time.time()
    with _store() as cc:
        records, err = _all()
        if err:
            log.warning("expire_stale 跳过：存储读不到（%s）", err)
            return 0
        n = 0
        for r in records:
            if not _mine(r):
                continue
            p = r.setdefault("params", {})
            if p.get("status") != _ST_PENDING:
                continue
            if now <= float(p.get("expires_at") or 0):
                continue
            p["status"] = _ST_EXPIRED
            p["expired_at"] = _now_str(now)
            r["status"] = _TOP_STATUS[_ST_EXPIRED]
            n += 1
        if n:
            cc.save_orders(records)
        return n


def approve(req_id: str, by: str = "board") -> bool:
    """董事会批准。**只对那一条生效**，不做批量授权。

    ⚠️ 刻意**不**调用 `ceo_controls.mark_order_done()`：它只对顶层 `pending` /
    可重放的 `failed` 生效，而本模块的记录顶层是 `board_*` ⇒ 调了也是空操作；
    更重要的是**不能**让执行队列的 status 机持有审批结果（见模块头）。
    审批状态的正本在 `params["status"]`。
    """
    with _store() as cc:
        records, err = _all()
        if err:
            log.warning("approve 跳过：存储读不到（%s）", err)
            return False
        rec = _find(records, req_id)
        if rec is None:
            return False
        p = rec.setdefault("params", {})
        if p.get("status") != _ST_PENDING:
            return False
        p.update({"status": _ST_APPROVED, "approved_at": _now_str(), "approved_by": by})
        rec["status"] = _TOP_STATUS[_ST_APPROVED]
        cc.save_orders(records)
        return True


def reject(req_id: str, by: str = "board", note: str = "") -> bool:
    with _store() as cc:
        records, err = _all()
        if err:
            log.warning("reject 跳过：存储读不到（%s）", err)
            return False
        rec = _find(records, req_id)
        if rec is None:
            return False
        p = rec.setdefault("params", {})
        if p.get("status") != _ST_PENDING:
            return False
        p.update({"status": _ST_REJECTED, "rejected_at": _now_str(),
                  "rejected_by": by, "reject_note": note})
        rec["status"] = _TOP_STATUS[_ST_REJECTED]
        cc.save_orders(records)
        return True


def revoke(req_id_or_item: str, by: str = "operator", note: str = "") -> bool:
    """D-150：撤回批准。参数可为申请号，或条目名（撤回该条目**所有** approved 记录）。

    approved → revoked，写入 revoked_at / revoked_by / note；approved_at 等旧字段保留留痕。
    找不到 approved 记录 / 存储读不到 ⇒ False（不写盘）。原子写入沿用 save_orders。
    """
    with _store() as cc:
        records, err = _all()
        if err:
            log.warning("revoke 跳过：存储读不到（%s）", err)
            return False
        rec = _find(records, req_id_or_item)
        targets = [rec] if rec is not None else [
            r for r in records if _mine(r)
            and dict(r.get("params") or {}).get("item") == req_id_or_item]
        n = 0
        for r in targets:
            p = r.setdefault("params", {})
            if p.get("status") != _ST_APPROVED:
                continue
            p.update({"status": _ST_REVOKED, "revoked_at": _now_str(),
                      "revoked_by": by, "note": note})
            r["status"] = _TOP_STATUS[_ST_REVOKED]
            n += 1
        if not n:
            return False
        cc.save_orders(records)
        log.info("revoke %r：撤回 %d 条批准（by=%s）", req_id_or_item, n, by)
        return True


# -------------------------------------------------------------
# 查（fail-closed）
# -------------------------------------------------------------
def is_approved(item: str) -> bool:
    """该条目是否有**仍有效**的批准。

    批准的有效性：status 必须是 approved；被 `revoke()` 撤回后为 revoked ⇒ 不再有效（D-150）。
    **读不到存储 ⇒ 返回 False**（fail-closed：没证据就是没批准）。
    """
    records, err = _all()
    if err:
        log.warning("is_approved 读不到申请存储（%s）⇒ 按未批准处理", err)
        return False
    for r in records:
        if not _mine(r):
            continue
        v = _view(r)
        if v.get("item") == item and v.get("status") == _ST_APPROVED:
            return True
    return False


def pending() -> List[Dict[str, Any]]:
    """待批申请。**已过 TTL 但尚未被 expire_stale 落盘的记录不计入**（读侧语义）。

    为什么读侧也要判：`expire_stale` 只在 `submit` 前结算，而 `pending()` 的消费方
    （`relax_ladder` 去重、日报 `digest()`）可能在两次 submit 之间读它——把「已过期」
    报成「待批」会让队列看起来永远堵着（D-136-B 实测的同一缺陷）。
    本函数仍然**只读不写**：状态的落盘仍由 `expire_stale()` 负责。
    """
    records, err = _all()
    if err:
        log.warning("pending 读不到申请存储（%s）⇒ 返回空（不等于没有待批）", err)
        return []
    now = time.time()
    out: List[Dict[str, Any]] = []
    for v in (_view(r) for r in records if _mine(r)):
        if v.get("status") != _ST_PENDING:
            continue
        exp = v.get("expires_at")
        try:
            if exp is not None and now > float(exp):
                continue          # 已过 TTL：不得报成「待批」
        except (TypeError, ValueError):
            pass                  # 过期时间形状异常 ⇒ 按未过期处理，不静默丢弃
        out.append(v)
    return out


def _load() -> Dict[str, Any]:
    """**兼容视图**（旧调用方/测试读 `_load()["requests"]`）：不再是第二份存储。"""
    records, err = _all()
    views = [_view(r) for r in records if _mine(r)]
    d: Dict[str, Any] = {"requests": views}
    if err:
        d["_read_failed"] = True
        d["_read_error"] = err
    return d


def digest() -> Dict[str, Any]:
    """供日报使用的一句话摘要（不含刷屏明细）。"""
    records, err = _all()
    views = [_view(r) for r in records if _mine(r)]
    if err:
        return {"available": False, "n_total": len(views), "n_pending": 0,
                "pending_items": [],
                "note": "读不到申请存储（不等于没有申请）：%s" % err}
    pend = [v for v in views if v.get("status") == _ST_PENDING]
    revoked = [v for v in views if v.get("status") == _ST_REVOKED]
    return {
        "available": True,
        "n_total": len(views),
        "n_pending": len(pend),
        "n_revoked": len(revoked),
        "revoked_items": [v.get("item") for v in revoked],
        "pending_items": [v.get("item") for v in pend],
        "note": ("有 %d 条待批" % len(pend)) if pend else "无待批申请",
        "store": "ceo_controls/ceo_orders.json#board_request",
    }
