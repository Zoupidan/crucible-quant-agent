# -*- coding: utf-8 -*-
"""五通道统一工单账本（D134 T1/T2，设计见 docs/superagent/02_技术设计.md §4）。

事件溯源：``evolution/tickets.jsonl`` append-only，一行一事件；快照
``state/tickets.json`` 由事件回放派生、原子写。单写者由 ``state/tickets.lock``
（POSIX flock / Windows msvcrt 字节锁）保护：先 append 事件并 flush+fsync，
再 ``state.write_json_atomic`` 写快照 ⇒ 崩溃只会让快照略旧，``rebuild()`` 回放修正。

路径注入（D134 P1-5 / TC-34）：本模块**不默认指向运行态**。必须先 ``init(paths)``
或设 ``TICKETS_DIR``，否则任何读写抛 ``TicketError("invalid_status")``——
避免测试忘记注入时误写 ``state/`` / ``evolution/``（闸门 15）。生产由 ``main.py``
在 ``TICKETS_ENABLED != "0"`` 时显式 ``init`` 到 ``config.D_STATE/D_EVOLUTION``。

为什么新增而非扩展（AGENTS §1.3）：生命周期/幂等/恢复是横跨五通道的横切能力，
``state.py`` 只有读写原语、``archive.py`` 归档的是结果快照而非事件流、
``ceo_controls.py`` 是禁区内的业务队列；塞进任一通道都会让其余四处重复实现。
"""
from __future__ import annotations

import copy
import hashlib
import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone

from state import read_json, write_json_atomic

log = logging.getLogger("ticket_store")

KINDS = ("factor", "hotfix", "procurement", "user_task", "ceo_order")
STATUSES = ("open", "claimed", "running", "done", "blocked", "failed",
            "waiting_person", "dropped", "stopped")
TERMINAL = ("done", "dropped", "stopped")
_REPORT_STATUSES = ("done", "blocked", "failed", "waiting_person", "dropped")
_RESUME_NOTE = "host restarted; check side effects before repeating"
_WIN_LOCK_OFFSET = 4096

_paths_cache: dict | None = None
_snap: dict | None = None


class TicketError(Exception):
    """code ∈ {not_found, invalid_status, duplicate_terminal, locked, disk_full}。"""

    def __init__(self, code: str, message: str = ""):
        self.code = code
        self.message = message or code
        super().__init__("%s: %s" % (code, message) if message else code)


# ---------- 时钟缝（测试可注入） ----------

def _now() -> float:
    return time.time()


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).astimezone().isoformat(timespec="seconds")


# ---------- 路径注入 ----------

def init(paths: dict) -> None:
    """测试/生产注入：{"state_dir": ..., "evolution_dir": ...}。"""
    global _paths_cache, _snap
    if not isinstance(paths, dict) or "state_dir" not in paths or "evolution_dir" not in paths:
        raise TicketError("invalid_status", "init requires {'state_dir':..., 'evolution_dir':...}")
    sd = os.fspath(paths["state_dir"])
    ed = os.fspath(paths["evolution_dir"])
    os.makedirs(sd, exist_ok=True)
    os.makedirs(ed, exist_ok=True)
    _paths_cache = {"state_dir": sd, "evolution_dir": ed}
    _snap = None


def _resolve_paths() -> dict:
    global _paths_cache
    if _paths_cache is not None:
        return _paths_cache
    env = os.environ.get("TICKETS_DIR")
    if env:
        sd = os.path.join(env, "state")
        ed = os.path.join(env, "evolution")
        os.makedirs(sd, exist_ok=True)
        os.makedirs(ed, exist_ok=True)
        _paths_cache = {"state_dir": sd, "evolution_dir": ed}
        return _paths_cache
    raise TicketError("invalid_status", "ticket_store not configured: call init() or set TICKETS_DIR")


# ---------- 双端文件锁（复刻 tests/_suite_lock.py 的 fcntl/msvcrt 模式） ----------

class _locked:
    """有界等待的互斥锁上下文（单写者）。拿不到 ⇒ TicketError("locked")。"""

    def __enter__(self):
        p = _resolve_paths()
        self.path = os.path.join(p["state_dir"], "tickets.lock")
        self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        deadline = time.monotonic() + 10.0
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(self.fd, _WIN_LOCK_OFFSET, os.SEEK_SET)
                    msvcrt.locking(self.fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except OSError:
                if time.monotonic() >= deadline:
                    os.close(self.fd)
                    raise TicketError("locked", "tickets.lock busy >10s")
                time.sleep(0.05)

    def __exit__(self, exc_type, exc, tb):
        try:
            if os.name == "nt":
                import msvcrt
                try:
                    os.lseek(self.fd, _WIN_LOCK_OFFSET, os.SEEK_SET)
                    msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
        finally:
            os.close(self.fd)
        return False


# ---------- 幂等键 ----------

def _canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _dedupe(kind: str, source: str, source_id: str, payload: dict) -> str:
    basis = source_id if source_id else _canonical(payload)
    return hashlib.sha1(("%s|%s|%s" % (kind, source, basis)).encode("utf-8")).hexdigest()[:16]


# ---------- 事件回放 ----------

def _empty_snapshot() -> dict:
    return {"seq": 0, "tickets": {}, "dedupe": {}}


def _apply_event(snap: dict, ev: dict) -> dict:
    t = ev.get("event")
    seq = ev.get("seq", 0)
    tid = ev.get("ticket")
    if isinstance(seq, int) and seq > snap["seq"]:
        snap["seq"] = seq
    tickets = snap["tickets"]
    if t == "created":
        tickets[tid] = {
            "id": tid, "kind": ev.get("kind", ""), "subject": ev.get("subject", ""),
            "status": "open", "source": ev.get("source", ""), "source_id": ev.get("source_id", ""),
            "dedupe_key": ev.get("dedupe_key", ""), "cycle": ev.get("cycle", 0),
            "attempts": 0, "created_at": ev.get("at"), "updated_at": ev.get("at"),
            "heartbeat_at": None, "claim_by": None, "recovery_note": None,
            "last_error": None, "result": None,
            "mandate": ev.get("mandate") or {"who": "system", "strength": "explicit", "scope": ev.get("kind", "")},
            "payload": ev.get("payload", {}), "max_attempts": ev.get("max_attempts", 3),
            "history": [seq],
        }
        snap["dedupe"][ev.get("dedupe_key", "")] = tid
        return snap
    tk = tickets.get(tid)
    if tk is None:
        return snap
    tk["updated_at"] = ev.get("at")
    tk["history"].append(seq)
    if t in ("claimed", "resumed"):
        tk["status"] = "claimed"
        tk["claim_by"] = ev.get("worker", "agent")
        tk["heartbeat_at"] = ev.get("at")
    elif t == "started":
        tk["status"] = "running"
        tk["heartbeat_at"] = ev.get("at")
    elif t == "heartbeat":
        tk["heartbeat_at"] = ev.get("at")
    elif t == "reported":
        st = ev.get("status")
        tk["status"] = st
        tk["result"] = ev.get("result")
        tk["last_error"] = ev.get("note") if st in ("blocked", "failed", "waiting_person") else None
        if st in TERMINAL or st in ("blocked", "failed", "waiting_person"):
            tk["claim_by"] = None
        if st in TERMINAL:
            tk["recovery_note"] = None
    elif t == "retried":
        if ev.get("locked"):
            tk["status"] = "failed"
            tk["last_error"] = "max_attempts exceeded"
        else:
            tk["status"] = "open"
            tk["attempts"] = ev.get("attempts", tk["attempts"] + 1)
            tk["recovery_note"] = None
            tk["claim_by"] = None
            tk["heartbeat_at"] = None
    elif t == "stopped":
        tk["status"] = "stopped"
        tk["claim_by"] = None
    elif t == "interrupted":
        tk["status"] = "open"
        tk["attempts"] = ev.get("attempts", tk["attempts"] + 1)
        tk["recovery_note"] = ev.get("recovery_note", _RESUME_NOTE)
        tk["claim_by"] = None
        tk["heartbeat_at"] = None
    return snap


def _archives_exist(p: dict) -> bool:
    ad = os.path.join(p["evolution_dir"], "archive")
    if not os.path.isdir(ad):
        return False
    return any(fn.startswith("tickets-") and fn.endswith(".jsonl") for fn in os.listdir(ad))


def _last_event_seq(jsonl: str) -> int:
    last = 0
    try:
        with open(jsonl, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                s = ev.get("seq", 0)
                if isinstance(s, int) and s > last:
                    last = s
    except OSError:
        return 0
    return last


def _first_seq(fp: str) -> int:
    try:
        with open(fp, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    return int(json.loads(line).get("seq", 0))
                except (json.JSONDecodeError, ValueError, TypeError):
                    continue
    except OSError:
        pass
    return 0


def _rebuild_from_events(p: dict) -> dict:
    files = []
    ad = os.path.join(p["evolution_dir"], "archive")
    if os.path.isdir(ad):
        for fn in os.listdir(ad):
            if fn.startswith("tickets-") and fn.endswith(".jsonl"):
                files.append(os.path.join(ad, fn))
    files.sort(key=lambda fp: (_first_seq(fp), os.path.basename(fp)))
    cur = os.path.join(p["evolution_dir"], "tickets.jsonl")
    if os.path.exists(cur):
        files.append(cur)
    snap = _empty_snapshot()
    for fp in files:
        try:
            with open(fp, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue  # 崩溃半行：该变更未提交，跳过
                    _apply_event(snap, ev)
        except OSError:
            continue
    return snap


def _load(force: bool = False) -> dict:
    global _snap
    if _snap is not None and not force:
        return _snap
    p = _resolve_paths()
    snap_path = os.path.join(p["state_dir"], "tickets.json")
    jsonl = os.path.join(p["evolution_dir"], "tickets.jsonl")
    snap = read_json(snap_path, None)
    last = _last_event_seq(jsonl)
    if (isinstance(snap, dict) and snap.get("seq") == last
            and (last > 0 or not _archives_exist(p))):
        _snap = snap
    else:
        _snap = _rebuild_from_events(p)
    return _snap


# ---------- 写入核心（调用方已持锁、已 _load） ----------

def _write_snapshot(snap: dict) -> None:
    p = _resolve_paths()
    os.makedirs(p["state_dir"], exist_ok=True)
    try:
        write_json_atomic(os.path.join(p["state_dir"], "tickets.json"), snap)
    except OSError as e:
        raise TicketError("disk_full", str(e))


def _maybe_archive(snap: dict) -> None:
    p = _resolve_paths()
    jsonl = os.path.join(p["evolution_dir"], "tickets.jsonl")
    try:
        max_events = int(os.environ.get("TICKET_MAX_EVENTS", "5000"))
    except ValueError:
        max_events = 5000
    try:
        with open(jsonl, encoding="utf-8") as f:
            n = sum(1 for _ in f)
    except OSError:
        return
    if n <= max_events:
        return
    ad = os.path.join(p["evolution_dir"], "archive")
    os.makedirs(ad, exist_ok=True)
    date = datetime.fromtimestamp(_now(), timezone.utc).strftime("%Y%m%d")
    dest = os.path.join(ad, "tickets-%s-%010d.jsonl" % (date, snap["seq"]))
    try:
        os.replace(jsonl, dest)
    except OSError as e:
        raise TicketError("disk_full", str(e))


def _mutate_core(snap: dict, event_type: str, tid: str, **fields) -> dict:
    seq = snap["seq"] + 1
    ev = {"seq": seq, "at": _iso(_now()), "event": event_type, "ticket": tid}
    ev.update(fields)
    p = _resolve_paths()
    jsonl = os.path.join(p["evolution_dir"], "tickets.jsonl")
    try:
        os.makedirs(p["evolution_dir"], exist_ok=True)
        with open(jsonl, "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
    except OSError as e:
        raise TicketError("disk_full", str(e))
    _apply_event(snap, ev)
    _write_snapshot(snap)
    _maybe_archive(snap)
    return ev


def _get(snap: dict, tid: str) -> dict:
    tk = snap["tickets"].get(tid)
    if tk is None:
        raise TicketError("not_found", str(tid))
    return tk


# ---------- 公开 API（签名逐字对齐 02 §4.4） ----------

def submit(kind: str, subject: str, payload: dict, *, source: str,
           source_id: str = "", dedupe_key: str = "", cycle: int = 0,
           mandate: dict | None = None) -> dict:
    if kind not in KINDS:
        raise TicketError("invalid_status", "unknown kind: %s" % kind)
    if not isinstance(payload, dict):
        raise TicketError("invalid_status", "payload must be dict")
    key = dedupe_key or _dedupe(kind, source, source_id, payload)
    with _locked():
        snap = _load(force=True)
        existing_id = snap["dedupe"].get(key)
        if existing_id and existing_id in snap["tickets"]:
            ex = snap["tickets"][existing_id]
            if ex["status"] not in TERMINAL:
                return {"duplicate": True, "ticket": copy.deepcopy(ex)}
        tid = "tk-" + uuid.uuid4().hex[:8]
        _mutate_core(snap, "created", tid, kind=kind, subject=subject, payload=payload,
                     source=source, source_id=source_id, dedupe_key=key, cycle=cycle,
                     mandate=mandate or {"who": "system", "strength": "explicit", "scope": kind},
                     max_attempts=3)
        return {"duplicate": False, "ticket": copy.deepcopy(snap["tickets"][tid])}


def claim(kinds: tuple[str, ...] = KINDS, limit: int = 1, *, worker: str = "agent",
          cycle: int = 0) -> list[dict]:
    out: list[dict] = []
    with _locked():
        snap = _load(force=True)
        opens = [tk for tk in snap["tickets"].values()
                 if tk["status"] == "open" and tk["kind"] in kinds]
        opens.sort(key=lambda t: t["history"][0] if t["history"] else 0)
        for tk in opens[:max(0, limit)]:
            etype = "resumed" if tk.get("recovery_note") else "claimed"
            _mutate_core(snap, etype, tk["id"], worker=worker, cycle=cycle)
            out.append(copy.deepcopy(snap["tickets"][tk["id"]]))
    return out


def start(ticket_id: str, *, worker: str = "agent") -> dict:
    with _locked():
        snap = _load(force=True)
        tk = _get(snap, ticket_id)
        if tk["status"] != "claimed":
            raise TicketError("invalid_status", "start requires claimed, got %s" % tk["status"])
        _mutate_core(snap, "started", ticket_id, worker=worker)
        return copy.deepcopy(snap["tickets"][ticket_id])


def heartbeat(ticket_id: str, note: str = "") -> None:
    with _locked():
        snap = _load(force=True)
        tk = _get(snap, ticket_id)
        if tk["status"] not in ("claimed", "running"):
            raise TicketError("invalid_status", "heartbeat requires claimed/running, got %s" % tk["status"])
        _mutate_core(snap, "heartbeat", ticket_id, note=note)


def report(ticket_id: str, status: str, *, note: str = "", result: dict | None = None) -> dict:
    if status not in _REPORT_STATUSES:
        raise TicketError("invalid_status", "bad report status: %s" % status)
    with _locked():
        snap = _load(force=True)
        tk = _get(snap, ticket_id)
        if tk["status"] != "running":
            raise TicketError("invalid_status", "report requires running, got %s" % tk["status"])
        _mutate_core(snap, "reported", ticket_id, status=status, note=note, result=result)
        return copy.deepcopy(snap["tickets"][ticket_id])


def retry(ticket_id: str, *, reason: str = "", by: str = "operator") -> dict:
    with _locked():
        snap = _load(force=True)
        tk = _get(snap, ticket_id)
        if tk["status"] in TERMINAL:
            raise TicketError("duplicate_terminal", "terminal ticket cannot retry; submit a new one")
        if tk["status"] not in ("blocked", "failed", "waiting_person"):
            raise TicketError("invalid_status", "retry requires blocked/failed/waiting_person, got %s" % tk["status"])
        if tk["attempts"] >= tk.get("max_attempts", 3):
            _mutate_core(snap, "retried", ticket_id, locked=True, reason=reason, by=by)
            raise TicketError("locked", "max_attempts exceeded; ticket failed-locked")
        _mutate_core(snap, "retried", ticket_id, attempts=tk["attempts"] + 1, reason=reason, by=by)
        return copy.deepcopy(snap["tickets"][ticket_id])


def stop(ticket_id: str, *, by: str, reason: str = "") -> dict:
    with _locked():
        snap = _load(force=True)
        tk = _get(snap, ticket_id)
        if tk["status"] in TERMINAL:
            raise TicketError("invalid_status", "already terminal: %s" % tk["status"])
        _mutate_core(snap, "stopped", ticket_id, by=by, reason=reason)
        return copy.deepcopy(snap["tickets"][ticket_id])


def tickets(*, kind: str | None = None, status: str | None = None,
            limit: int = 500) -> list[dict]:
    with _locked():
        snap = _load(force=True)
        out = [copy.deepcopy(tk) for tk in snap["tickets"].values()
               if (kind is None or tk["kind"] == kind)
               and (status is None or tk["status"] == status)]
        out.sort(key=lambda t: t["history"][0] if t["history"] else 0)
        return out[:max(0, limit)]


def resume_all() -> int:
    """启动时调用（单消费者前提）：claimed/running 回 open（达 max_attempts 封顶转 failed）。"""
    n = 0
    with _locked():
        snap = _load(force=True)
        for tid, tk in list(snap["tickets"].items()):
            if tk["status"] in ("claimed", "running"):
                _interrupt_or_fail(snap, tid, tk, _RESUME_NOTE, "resume_all")
                n += 1
    return n


def tick_stale() -> int:
    """运行期调用：仅清心跳超 TICKET_STALE_S 的 claimed/running 孤儿单。"""
    try:
        stale_s = float(os.environ.get("TICKET_STALE_S", "1800"))
    except ValueError:
        stale_s = 1800.0
    now = _now()
    n = 0
    with _locked():
        snap = _load(force=True)
        for tid, tk in list(snap["tickets"].items()):
            if tk["status"] not in ("claimed", "running"):
                continue
            hb = tk.get("heartbeat_at")
            if not hb:
                continue
            try:
                ts = datetime.fromisoformat(hb).timestamp()
            except (ValueError, TypeError):
                continue
            if now - ts > stale_s:
                _interrupt_or_fail(
                    snap, tid, tk,
                    "stale heartbeat; check side effects before repeating",
                    "stale heartbeat",
                )
                n += 1
    return n


def _interrupt_or_fail(snap: dict, tid: str, tk: dict, recovery_note: str, fail_prefix: str) -> None:
    """将中断/超时工单回退为 open，达到 max_attempts 上限时转为终态 failed。"""
    next_att = int(tk.get("attempts", 0)) + 1
    max_att = int(tk.get("max_attempts", 3))
    if next_att >= max_att:
        _mutate_core(snap, "interrupted", tid, attempts=next_att,
                     recovery_note=f"{fail_prefix}; max_attempts reached")
        _mutate_core(snap, "reported", tid, status="failed", result=None,
                     note=f"{fail_prefix} exceeded max_attempts ({next_att}/{max_att})")
    else:
        _mutate_core(snap, "interrupted", tid, attempts=next_att,
                     recovery_note=recovery_note)


def stats() -> dict:
    with _locked():
        snap = _load(force=True)
        by_kind: dict = {}
        by_status: dict = {}
        oldest = None
        now = _now()
        for tk in snap["tickets"].values():
            by_kind[tk["kind"]] = by_kind.get(tk["kind"], 0) + 1
            by_status[tk["status"]] = by_status.get(tk["status"], 0) + 1
            if tk["status"] == "open" and tk.get("created_at"):
                try:
                    age = now - datetime.fromisoformat(tk["created_at"]).timestamp()
                except (ValueError, TypeError):
                    continue
                if oldest is None or age > oldest:
                    oldest = age
        return {"by_kind": by_kind, "by_status": by_status,
                "oldest_open_s": oldest, "events": snap["seq"]}


def rebuild() -> dict:
    """从当前 jsonl + 全部归档全量回放，重写快照并返回。"""
    global _snap
    with _locked():
        p = _resolve_paths()
        snap = _rebuild_from_events(p)
        _write_snapshot(snap)
        _snap = snap
        return copy.deepcopy(snap)