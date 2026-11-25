"""Telegram 董事会 <-> CEO 对话桥（D-141）。

职责边界：
1. 纯 Python 3.11+ 标准库 + 仓库第一方模块（D-006）。
2. 只做 Telegram 长轮询收发、权限/触发校验、只读采集实时运行态、调用 CEO LLM、
   并把明确批复/派单路由到既有唯一通道：
   - 董事会批复 -> `board_request.approve` / `board_request.reject`
   - 工程修复单 -> `evolution/audit_hotfixes.json`（先过 `guard.is_forbidden` + `self_improve_scope_check`，越权转 `guard.record_zone_proposal`）
   - 研究任务/暂停搜索 -> `strategies/user_tasks.json`
3. 严禁写 `state/state.json`（由 `main.py` 单写者拥有）。
4. 严禁在日志、异常、回溯中暴露 `TG_BOT_TOKEN`。
"""
from __future__ import annotations

import datetime
import json
import logging
import os
from pathlib import Path
import re
import signal
import sys
import time
from typing import Any, Dict, List, Optional, Set, Tuple
import urllib.error
import urllib.request

_AGENT_DIR = Path(__file__).resolve().parent
for _p in (_AGENT_DIR, _AGENT_DIR / "nodes"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import board_request
import ceo_review
import config
import guard
import llm
import notify
import relax_ladder
import state
import stats

try:
    from self_improve import self_improve_scope_check
except ImportError:
    from nodes.self_improve import self_improve_scope_check

log = logging.getLogger("tg_ceo_bridge")

MAX_MESSAGE_AGE_S = 300
MAX_RECENT_TURNS = 6
MAX_ACTION_AUDIT = 50
MAX_CHUNK_LEN = 3900
DEFAULT_POLL_TIMEOUT_S = 30

_CMD_PREFIX_RE = re.compile(
    r"^/(?:ceo|status|approve|reject)(?:@([A-Za-z0-9_]+))?(?=\s|$)",
    re.IGNORECASE,
)
_BOT_TOKEN_URL_RE = re.compile(r"bot\d+:[A-Za-z0-9_\-]+")
_BARE_TOKEN_RE = re.compile(r"\b\d{8,12}:[A-Za-z0-9_\-]{20,}")


# ---------------------------------------------------------------------------
# 路径与配置读取（支持单测 patch config.D_* 与环境变量）
# ---------------------------------------------------------------------------
def _d_state() -> Path:
    return Path(getattr(config, "D_STATE", _AGENT_DIR.parent / "state"))


def _d_evolution() -> Path:
    return Path(getattr(config, "D_EVOLUTION", _AGENT_DIR.parent / "evolution"))


def _d_strategies() -> Path:
    return Path(getattr(config, "D_STRATEGIES", _AGENT_DIR.parent / "strategies"))


def _d_backtests() -> Path:
    return Path(getattr(config, "D_BACKTESTS", _AGENT_DIR.parent / "backtests"))


def _bot_token() -> str:
    return os.environ.get("TG_BOT_TOKEN", "").strip()


def _chat_id() -> str:
    return os.environ.get("TG_CHAT_ID", "").strip()


def _tg_api_base() -> str:
    base = (
        os.environ.get("TG_API_BASE")
        or os.environ.get("TG_API")
        or getattr(config, "TG_API", "")
        or "https://api.telegram.org"
    )
    return str(base).strip().rstrip("/")


def _owner_user_ids() -> Set[int]:
    raw = os.environ.get("TG_OWNER_USER_IDS", "").strip()
    if not raw:
        return set()
    out: Set[int] = set()
    for part in raw.split(","):
        tok = part.strip()
        if not tok:
            continue
        try:
            out.add(int(tok))
        except ValueError:
            log.warning("TG_OWNER_USER_IDS 含非法整数项，已忽略: %r", tok[:32])
    return out


def _sanitize_token_text(text: Any, token: str = "") -> str:
    """脱敏任何可能包含 Telegram Bot Token 的文本/URL。"""
    s = str(text or "")
    tok = (token or _bot_token() or "").strip()
    if tok:
        s = s.replace(f"bot{tok}", "bot<REDACTED>")
        s = s.replace(tok, "<REDACTED>")
    s = _BOT_TOKEN_URL_RE.sub("bot<REDACTED>", s)
    s = _BARE_TOKEN_RE.sub("<REDACTED>", s)
    return s


# ---------------------------------------------------------------------------
# Telegram Bot API 基础通信
# ---------------------------------------------------------------------------
def _tg_api(
    method: str,
    payload: Optional[Dict[str, Any]] = None,
    timeout: int = 40,
) -> Dict[str, Any]:
    """调用 Telegram Bot API；异常信息严禁暴露 bot token 或含 token 的完整 URL。"""
    token = _bot_token()
    if not token:
        raise RuntimeError("TG_BOT_TOKEN 未配置")
    url = f"{_tg_api_base()}/bot{token}/{method}"
    if payload is None:
        req = urllib.request.Request(url, method="GET")
    else:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        data = json.loads(raw)
    except urllib.error.HTTPError as e:
        err_body = ""
        try:
            err_body = e.read().decode("utf-8", errors="replace")[:300]
        except Exception:  # noqa: BLE001
            pass
        detail = _sanitize_token_text(f"HTTP {e.code} {e.reason} {err_body}", token)
        log.warning("Telegram API %s HTTPError: %s", method, detail)
        raise RuntimeError(f"Telegram API {method} 失败: {detail}") from None
    except (urllib.error.URLError, OSError, TimeoutError, json.JSONDecodeError, ValueError) as e:
        detail = _sanitize_token_text(f"{type(e).__name__}: {e}", token)
        log.warning("Telegram API %s 调用异常: %s", method, detail)
        raise RuntimeError(f"Telegram API {method} 异常: {detail}") from None

    if not isinstance(data, dict) or not data.get("ok"):
        code = data.get("error_code") if isinstance(data, dict) else None
        desc = _sanitize_token_text(
            data.get("description", "unknown error") if isinstance(data, dict) else "invalid response",
            token,
        )
        log.warning("Telegram API %s 返回 ok=False (%s): %s", method, code, desc)
        raise RuntimeError(f"Telegram API {method} 拒绝 ({code}): {desc}")
    return data


def _get_bot_identity() -> Tuple[Optional[int], str]:
    """查询机器人身份 `(bot_id, bot_username)`，支持环境变量用户名兜底。"""
    env_uname = os.environ.get("TG_BOT_USERNAME", "").strip().lstrip("@")
    try:
        resp = _tg_api("getMe", payload=None, timeout=15)
        res = resp.get("result") or {}
        raw_id = res.get("id")
        bot_id = int(raw_id) if raw_id is not None and not isinstance(raw_id, bool) else None
        uname = str(res.get("username") or "").strip().lstrip("@") or env_uname
        return bot_id, uname
    except Exception as e:  # noqa: BLE001
        if env_uname:
            log.warning("getMe 失败，降级使用 TG_BOT_USERNAME=%s (%s)",
                        env_uname, _sanitize_token_text(e))
            return None, env_uname
        raise


def _send_typing(chat_id: Any) -> None:
    """尽最大努力发送 typing 状态，失败不阻断主流程。"""
    try:
        _tg_api("sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=10)
    except Exception as e:  # noqa: BLE001
        log.debug("sendChatAction 失败(忽略): %s", _sanitize_token_text(e))


def _chunk_text(text: str, limit: int = MAX_CHUNK_LEN) -> List[str]:
    """按换行或空白边界切分超长纯文本，每块不超过 `limit` 字符。"""
    clean = str(text or "").strip()
    if not clean:
        return ["(空回复)"]
    if len(clean) <= limit:
        return [clean]
    chunks: List[str] = []
    rest = clean
    while rest:
        if len(rest) <= limit:
            chunks.append(rest)
            break
        cut = rest.rfind("\n", 0, limit + 1)
        if cut <= 0:
            cut = rest.rfind(" ", 0, limit + 1)
        if cut <= 0:
            cut = limit
        part = rest[:cut].rstrip()
        if not part:
            part = rest[:limit]
            cut = limit
        chunks.append(part)
        rest = rest[cut:].lstrip("\n")
    return chunks


def _send_reply(
    chat_id: Any,
    text: str,
    reply_to_message_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """纯文本分段回复（不传 parse_mode，避免下划线/方括号触发 HTTP 400）。"""
    results: List[Dict[str, Any]] = []
    for idx, chunk in enumerate(_chunk_text(text, limit=MAX_CHUNK_LEN)):
        payload: Dict[str, Any] = {"chat_id": chat_id, "text": chunk}
        if idx == 0 and reply_to_message_id is not None:
            payload["reply_to_message_id"] = reply_to_message_id
        results.append(_tg_api("sendMessage", payload, timeout=20))
    return results


# ---------------------------------------------------------------------------
# 桥接状态持久化与安全/触发判定
# ---------------------------------------------------------------------------
def _bridge_state_path() -> Path:
    return _d_state() / "tg_ceo_bridge_state.json"


def _default_bridge_state() -> Dict[str, Any]:
    return {
        "last_update_id": None,
        "recent_turns": [],
        "action_audit": [],
    }


def _load_bridge_state(path: Optional[Path] = None) -> Dict[str, Any]:
    p = Path(path) if path is not None else _bridge_state_path()
    raw = state.read_json(p, _default_bridge_state())
    if not isinstance(raw, dict):
        return _default_bridge_state()
    last_uid = raw.get("last_update_id")
    if last_uid is not None and not isinstance(last_uid, bool):
        try:
            last_uid = int(last_uid)
        except (TypeError, ValueError):
            last_uid = None
    else:
        last_uid = None
    turns = raw.get("recent_turns")
    audit = raw.get("action_audit")
    return {
        "last_update_id": last_uid,
        "recent_turns": list(turns)[-MAX_RECENT_TURNS:] if isinstance(turns, list) else [],
        "action_audit": list(audit)[-MAX_ACTION_AUDIT:] if isinstance(audit, list) else [],
    }


def _save_bridge_state(bridge_state: Dict[str, Any], path: Optional[Path] = None) -> None:
    p = Path(path) if path is not None else _bridge_state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "last_update_id": bridge_state.get("last_update_id"),
        "recent_turns": list(bridge_state.get("recent_turns") or [])[-MAX_RECENT_TURNS:],
        "action_audit": list(bridge_state.get("action_audit") or [])[-MAX_ACTION_AUDIT:],
    }
    state.write_json_atomic(p, payload)


def _drain_backlog_once() -> Optional[int]:
    """首次启动且无 offset 记录时，一次性排空历史积压并返回最大 update_id。"""
    resp = _tg_api(
        "getUpdates",
        {"timeout": 0, "allowed_updates": ["message"]},
        timeout=15,
    )
    updates = resp.get("result") or []
    ids = [
        int(u["update_id"])
        for u in updates
        if isinstance(u, dict) and u.get("update_id") is not None and not isinstance(u["update_id"], bool)
    ]
    return max(ids) if ids else None


def _msg_text(msg: Any) -> str:
    if not isinstance(msg, dict):
        return ""
    return str(msg.get("text") or msg.get("caption") or "").strip()


def is_authorized_message(
    msg: Any,
    allowed_chat_id: str,
    owner_user_ids: Set[int],
) -> bool:
    """fail-closed 鉴权：禁止 bot、检查 chat_id 白名单与 owner_user_ids。"""
    if not isinstance(msg, dict):
        return False
    allowed_chat = str(allowed_chat_id or "").strip()
    if not allowed_chat:
        return False
    sender = msg.get("from")
    if not isinstance(sender, dict) or sender.get("is_bot") is True:
        return False

    raw_uid = sender.get("id")
    sender_id: Optional[int] = None
    if raw_uid is not None and not isinstance(raw_uid, bool):
        try:
            sender_id = int(raw_uid)
        except (TypeError, ValueError):
            sender_id = None

    if owner_user_ids:
        if sender_id is None or sender_id not in owner_user_ids:
            return False

    chat = msg.get("chat")
    if not isinstance(chat, dict):
        return False
    chat_id_str = str(chat.get("id")) if chat.get("id") is not None else ""
    chat_type = str(chat.get("type") or "").strip().lower()

    if chat_id_str == allowed_chat:
        return True
    if chat_type == "private" and owner_user_ids and sender_id in owner_user_ids:
        return True
    return False


def is_addressed_to_ceo(
    msg: Any,
    bot_username: str,
    bot_id: Optional[int],
) -> bool:
    """判断消息是否明确指向 CEO 机器人（私聊 / 回复机器人 / @mention / 命令前缀）。"""
    if not isinstance(msg, dict):
        return False
    chat_type = str((msg.get("chat") or {}).get("type") or "").strip().lower()
    if chat_type == "private":
        return True

    rtm = msg.get("reply_to_message")
    if isinstance(rtm, dict) and bot_id is not None:
        rtm_from = rtm.get("from")
        if isinstance(rtm_from, dict) and rtm_from.get("id") == bot_id:
            return True

    text = _msg_text(msg)
    if not text:
        return False
    uname = str(bot_username or "").strip().lstrip("@")
    uname_low = uname.lower()

    entities = msg.get("entities") if msg.get("text") else msg.get("caption_entities")
    if isinstance(entities, list) and uname_low:
        for ent in entities:
            if not isinstance(ent, dict) or ent.get("type") != "mention":
                continue
            try:
                off = int(ent.get("offset", 0) or 0)
                length = int(ent.get("length", 0) or 0)
            except (TypeError, ValueError):
                continue
            if text[off:off + length].lower() == f"@{uname_low}":
                return True

    if uname_low and f"@{uname_low}" in text.lower():
        return True

    m = _CMD_PREFIX_RE.match(text)
    if m:
        cmd_bot = m.group(1)
        if not cmd_bot:
            return True
        if uname_low and cmd_bot.lower() == uname_low:
            return True
    return False


def strip_addressing(text: str, bot_username: str) -> str:
    """清理前导 `/ceo(@bot)` 与 `@bot_username` 提及，不破坏正文与其它指令。"""
    s = str(text or "").strip()
    if not s:
        return ""
    uname = str(bot_username or "").strip().lstrip("@")
    if uname:
        s = re.sub(
            rf"^/ceo(?:@{re.escape(uname)})?(?=\s|$)",
            "",
            s,
            count=1,
            flags=re.IGNORECASE,
        ).strip()
        s = re.sub(
            rf"@{re.escape(uname)}(?![A-Za-z0-9_])",
            "",
            s,
            flags=re.IGNORECASE,
        )
    else:
        s = re.sub(r"^/ceo(?=\s|$)", "", s, count=1, flags=re.IGNORECASE).strip()
    lines = [re.sub(r"[ \t]{2,}", " ", ln).strip() for ln in s.splitlines()]
    return "\n".join(ln for ln in lines if ln).strip()


# ---------------------------------------------------------------------------
# 只读实时上下文采集（绝不修改 state/state.json）
# ---------------------------------------------------------------------------
def _safe_section(fn, label: str, errors: Dict[str, str], default: Any) -> Any:
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        errors[label] = f"{type(e).__name__}: {_sanitize_token_text(e)}"
        return default


def _parse_audit_ts(rec: Dict[str, Any]) -> Optional[float]:
    """解析 audit.json 条目中的时间戳（支持 ts 数值/字符串 与 at 字符串）。"""
    for key in ("ts", "at"):
        val = rec.get(key)
        if val is None or isinstance(val, bool):
            continue
        if isinstance(val, (int, float)):
            return float(val)
        raw = str(val).strip()
        if not raw:
            continue
        try:
            return float(raw)
        except ValueError:
            pass
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.datetime.strptime(raw[:19], fmt).timestamp()
            except ValueError:
                pass
        try:
            return datetime.datetime.fromisoformat(raw).timestamp()
        except ValueError:
            pass
    return None


def _collect_recent_6h(
    bt_dir: Path,
    audit_file: Path,
    now_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """轻量只读汇总最近 6 小时的回测对照与终审审计事件。"""
    now_val = time.time() if now_ts is None else float(now_ts)
    cutoff = now_val - 6 * 3600

    cycles_tested = 0
    candidates = 0
    by_verdict: Dict[str, int] = {"pass": 0, "overfit": 0, "insufficient": 0}

    if bt_dir.exists():
        for p in bt_dir.glob("c*-ctrl"):
            try:
                if not p.is_dir() or p.stat().st_mtime < cutoff:
                    continue
            except OSError:
                continue
            cycles_tested += 1
            cf = p / "controlled.json"
            if not cf.exists():
                continue
            data = state.read_json(cf, None)
            if not isinstance(data, list):
                continue
            for item in data:
                if not isinstance(item, dict):
                    continue
                candidates += 1
                v = str(item.get("verdict") or "missing").strip() or "missing"
                by_verdict[v] = by_verdict.get(v, 0) + 1

    audit_actions: Dict[str, int] = {}
    reject_reason_counts: Dict[str, int] = {}
    recs = state.read_json(audit_file, [])
    if isinstance(recs, list):
        tail = [r for r in recs[-300:] if isinstance(r, dict)]
        for rec in tail:
            ts_val = _parse_audit_ts(rec)
            if ts_val is None or ts_val < cutoff:
                continue
            act = str(rec.get("action") or "unknown").strip() or "unknown"
            audit_actions[act] = audit_actions.get(act, 0) + 1
            if "reject" in act.lower():
                why = str(rec.get("why") or rec.get("reason") or "").strip()
                if why:
                    short_why = why[:80]
                    reject_reason_counts[short_why] = reject_reason_counts.get(short_why, 0) + 1

    top_rejects = [
        {"reason": k, "count": c}
        for k, c in sorted(reject_reason_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    ]

    return {
        "hours": 6,
        "cycles_tested": cycles_tested,
        "candidates": candidates,
        "by_verdict": by_verdict,
        "audit_actions": audit_actions,
        "top_reject_reasons": top_rejects,
    }


def collect_live_context(paths: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """只读汇总当前系统实时观测面，单节失败独立降级留痕。"""
    p = paths or {}
    ev_dir = Path(p.get("evolution_dir") or _d_evolution())
    bt_dir = Path(p.get("backtests_dir") or _d_backtests())
    audit_file = Path(p.get("audit_file") or (ev_dir / "audit.json"))
    now_ts = p.get("now_ts")
    errors: Dict[str, str] = {}

    raw_state = _safe_section(state.load, "state", errors, {})
    if not isinstance(raw_state, dict):
        raw_state = {}
    state_summary = {
        "cycle": raw_state.get("cycle"),
        "generation": raw_state.get("generation"),
        "validated_count": raw_state.get("validated_count"),
        "population_size": len(raw_state.get("population") or []),
        "node": raw_state.get("node"),
    }

    recent_6h = _safe_section(
        lambda: _collect_recent_6h(bt_dir, audit_file, now_ts=now_ts),
        "recent_6h",
        errors,
        {},
    )

    st = _safe_section(lambda: stats.collect(raw_state), "stats", errors, {})
    if not isinstance(st, dict):
        st = {}
    w24 = st.get("window_24h") if isinstance(st.get("window_24h"), dict) else {}
    fg = st.get("final_gate") if isinstance(st.get("final_gate"), dict) else {}
    cp = st.get("cost_period") if isinstance(st.get("cost_period"), dict) else {}
    cp_cost = cp.get("cost") if isinstance(cp.get("cost"), dict) else {}

    stats_summary = {
        "window_24h": {
            "cycles_tested": w24.get("cycles_tested"),
            "candidates": w24.get("candidates"),
            "by_verdict": w24.get("by_verdict"),
            "control_reasons": w24.get("control_reasons"),
            "active_stagnation": w24.get("active_stagnation"),
        },
        "final_gate": {
            "recent_rejections": fg.get("recent_rejections"),
            "control_to_gate_gap": fg.get("control_to_gate_gap"),
        },
        "cost_period": {
            "window": cp.get("window"),
            "window_end": cp.get("window_end"),
            "available": cp.get("available"),
            "calls": cp.get("calls"),
            "total_tokens": cp.get("total_tokens"),
            "cache_hit_pct": cp.get("cache_hit_pct"),
            "usd": cp_cost.get("usd"),
            "off_peak_usd": cp_cost.get("off_peak_usd"),
            "cache_saved_usd": cp_cost.get("cache_saved_usd"),
            "cost": cp_cost,
        },
        "research_output_summary": st.get("research_output_summary"),
        "trials_daily_summary": st.get("trials_daily_summary"),
        "llm_health_summary": st.get("llm_health_summary"),
    }

    def _read_ladder() -> Dict[str, Any]:
        ls = relax_ladder.load_state()
        snap = ls.get("dsr_p99_snapshot") if isinstance(ls.get("dsr_p99_snapshot"), dict) else {}
        return {
            "level": ls.get("level"),
            "terminal": ls.get("terminal"),
            "since_cycle": ls.get("since_cycle"),
            "last_relax_cycle": ls.get("last_relax_cycle"),
            "dsr_p99": snap.get("p99"),
            "ladder_5_approved": board_request.is_approved("LADDER_5"),
        }

    ladder_summary = _safe_section(_read_ladder, "relax_ladder", errors, {})

    def _read_pending_board() -> List[Dict[str, Any]]:
        rows = board_request.pending()
        return [
            {
                "id": r.get("id"),
                "item": r.get("item"),
                "from_value": r.get("from_value"),
                "to_value": r.get("to_value"),
                "reason": r.get("reason"),
                "expires_at": r.get("expires_at"),
            }
            for r in rows
            if isinstance(r, dict)
        ]

    pending_board = _safe_section(_read_pending_board, "board_pending", errors, [])

    def _read_zone_proposals() -> List[Dict[str, Any]]:
        zp_file = Path(p.get("zone_proposals_file") or (ev_dir / "zone_proposals.json"))
        d = state.read_json(zp_file, {})
        ps = d.get("proposals") if isinstance(d, dict) else []
        if not isinstance(ps, list):
            return []
        return [
            {
                "file": row.get("file"),
                "cycle": row.get("cycle"),
                "at": row.get("at"),
                "status": row.get("status"),
                "why": str(row.get("why") or "")[:220],
            }
            for row in ps
            if isinstance(row, dict) and row.get("status") == "pending"
        ]

    def _read_active_hotfixes() -> List[Dict[str, Any]]:
        hf_file = Path(p.get("hotfix_file") or (ev_dir / "audit_hotfixes.json"))
        recs = state.read_json(hf_file, [])
        if not isinstance(recs, list):
            return []
        return [
            {
                "id": r.get("id"),
                "status": r.get("status"),
                "severity": r.get("severity"),
                "task": str(r.get("task") or "")[:160],
                "allowed_files": r.get("allowed_files"),
            }
            for r in recs
            if isinstance(r, dict) and r.get("status") in ("pending", "in_progress")
        ]

    def _read_ceo_review_brief() -> Dict[str, Any]:
        rv_file = Path(p.get("ceo_review_file") or (ev_dir / "ceo_review_latest.json"))
        d = state.read_json(rv_file, {})
        if not isinstance(d, dict):
            return {}
        return {
            "reviewed_at": d.get("reviewed_at"),
            "assessment": d.get("assessment"),
        }

    def _read_engineering_briefs() -> List[Dict[str, Any]]:
        eb_file = Path(p.get("engineering_briefs_file") or (ev_dir / "engineering_briefs.json"))
        return ceo_review.load_engineering_briefs(path=eb_file, top=3)

    def _read_hypothesis_summary() -> Dict[str, Any]:
        import hypothesis_registry
        reg_file = Path(p.get("hypothesis_registry_file") or (ev_dir / "hypothesis_registry.json"))
        return hypothesis_registry.registry_summary(path=reg_file)

    def _read_portfolio_digest() -> str:
        import portfolio_engine
        rep_file = Path(p.get("portfolio_report_file") or (ev_dir / "portfolio_report.json"))
        return portfolio_engine.portfolio_digest(path=rep_file)

    return {
        "collected_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "state": state_summary,
        "recent_6h": recent_6h,
        "stats": stats_summary,
        "relax_ladder": ladder_summary,
        "hypothesis_summary": _safe_section(_read_hypothesis_summary, "hypothesis_summary", errors, {}),
        "portfolio_digest": _safe_section(_read_portfolio_digest, "portfolio_digest", errors, ""),
        "pending_board_requests": pending_board,
        "pending_zone_proposals": _safe_section(_read_zone_proposals, "zone_proposals", errors, []),
        "active_hotfixes": _safe_section(_read_active_hotfixes, "active_hotfixes", errors, []),
        "ceo_review_latest": _safe_section(_read_ceo_review_brief, "ceo_review_latest", errors, {}),
        "engineering_briefs": _safe_section(_read_engineering_briefs, "engineering_briefs", errors, []),
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# 确定性动作执行器
# ---------------------------------------------------------------------------
def _match_pending_request(
    pending: List[Dict[str, Any]],
    req_id: str,
    item: str,
    reply_to_text: str,
) -> Tuple[Optional[Dict[str, Any]], str]:
    """按确定性优先级匹配待批董事会申请，多条歧义时拒绝猜测。"""
    if not pending:
        return None, "empty"

    rid = str(req_id or "").strip()
    itm = str(item or "").strip().lower()

    if rid:
        exact = [p for p in pending if str(p.get("id") or "").strip() == rid]
        if len(exact) == 1:
            return exact[0], "req_id"

    if itm:
        by_item = [p for p in pending if str(p.get("item") or "").strip().lower() == itm]
        if len(by_item) == 1:
            return by_item[0], "item"
        if len(by_item) > 1:
            return None, "ambiguous"

    if reply_to_text and not rid and not itm:
        rt_matches: List[Dict[str, Any]] = []
        for p in pending:
            pid = str(p.get("id") or "").strip()
            pitem = str(p.get("item") or "").strip()
            hit_id = bool(pid and pid in reply_to_text)
            hit_item = bool(
                pitem
                and re.search(
                    rf"(?<![A-Za-z0-9_]){re.escape(pitem)}(?![A-Za-z0-9_])",
                    reply_to_text,
                    re.IGNORECASE,
                )
            )
            if hit_id or hit_item:
                rt_matches.append(p)
        if len(rt_matches) == 1:
            return rt_matches[0], "reply_to_text"
        if len(rt_matches) > 1:
            return None, "ambiguous"

    if not rid and not itm and len(pending) == 1:
        return pending[0], "single_pending"

    if (rid or itm) and len(pending) == 1:
        return None, "mismatch"

    return None, "ambiguous"


def _format_pending_choices(pending: List[Dict[str, Any]]) -> str:
    lines = []
    for p in pending[:10]:
        lines.append(f"- [{p.get('id')}] {p.get('item')}: {str(p.get('reason') or '')[:80]}")
    return "\n".join(lines)


def _extract_proposal_id(why_text: Any) -> str:
    m = re.match(r"^\[([A-Za-z0-9_\-]+)\]", str(why_text or "").strip())
    return m.group(1) if m else ""


def _proposal_group_key(row: Dict[str, Any]) -> str:
    pid = _extract_proposal_id(row.get("why"))
    if pid:
        return f"id:{pid.lower()}"
    return f"file:{str(row.get('file') or '').strip().lower()}"


def _match_zone_proposals(
    pending_rows: List[Dict[str, Any]],
    proposal_id: str,
    file_arg: str,
    reply_to_text: str,
) -> Tuple[List[Dict[str, Any]], str]:
    """确定性匹配待裁定的禁区提案，歧义时拒绝猜测。"""
    if not pending_rows:
        return [], "empty"

    pid = str(proposal_id or "").strip()
    pid_low = pid.lower()
    farg = str(file_arg or "").strip().replace("\\", "/")
    farg_low = farg.lower()

    if pid:
        exact = [
            r for r in pending_rows
            if _extract_proposal_id(r.get("why")).lower() == pid_low
        ]
        if exact:
            return exact, "proposal_id"
        sub = [
            r for r in pending_rows
            if pid_low in str(r.get("why") or "").lower()
        ]
        if sub:
            groups = {_proposal_group_key(r) for r in sub}
            if len(groups) == 1:
                return sub, "proposal_id"
            return [], "ambiguous"

    if farg and not pid:
        exact_f = [
            r for r in pending_rows
            if str(r.get("file") or "").strip().replace("\\", "/").lower() == farg_low
        ]
        if exact_f:
            return exact_f, "file"
        base_farg = Path(farg).name.lower()
        by_base = [
            r for r in pending_rows
            if Path(str(r.get("file") or "").strip().replace("\\", "/")).name.lower() == base_farg
        ]
        if by_base:
            return by_base, "file"

    if reply_to_text and not pid and not farg:
        rt_low = reply_to_text.lower()
        bracket_ids = {b.lower() for b in re.findall(r"\[([A-Za-z0-9_\-]+)\]", reply_to_text)}
        rt_matches: List[Dict[str, Any]] = []
        for r in pending_rows:
            rpid = _extract_proposal_id(r.get("why")).lower()
            rfile = str(r.get("file") or "").strip().lower()
            hit_id = bool(rpid and (rpid in bracket_ids or rpid in rt_low))
            hit_file = bool(rfile and rfile in rt_low)
            if hit_id or hit_file:
                rt_matches.append(r)
        if rt_matches:
            groups = {_proposal_group_key(r) for r in rt_matches}
            if len(groups) == 1:
                return rt_matches, "reply_to_text"
            return [], "ambiguous"

    if pid or farg:
        return [], "mismatch"

    all_groups = {_proposal_group_key(r) for r in pending_rows}
    if len(pending_rows) == 1 or len(all_groups) == 1:
        return list(pending_rows), "single_pending"

    return [], "ambiguous"


def _format_zone_proposal_choices(pending_rows: List[Dict[str, Any]]) -> str:
    lines = []
    for r in pending_rows[:10]:
        pid = _extract_proposal_id(r.get("why")) or "-"
        rfile = str(r.get("file") or "-")
        why_s = str(r.get("why") or "").strip()
        if why_s.startswith("["):
            why_s = re.sub(r"^\[[^\]]+\]\s*", "", why_s)
        lines.append(f"- [{pid}] {rfile}: {why_s[:60]}")
    return "\n".join(lines)


def execute_actions(
    actions: List[Dict[str, Any]],
    reply_to_text: str = "",
    sender_label: str = "",
    cycle: Optional[int] = None,
    pending_list: Optional[List[Dict[str, Any]]] = None,
    paths: Optional[Dict[str, Any]] = None,
) -> Tuple[List[str], List[Dict[str, Any]]]:
    """执行 CEO 动作列表，返回 `(receipts, audit_records)`。"""
    p = paths or {}
    ev_dir = Path(p.get("evolution_dir") or _d_evolution())
    st_dir = Path(p.get("strategies_dir") or _d_strategies())
    hotfix_file = Path(p.get("hotfix_file") or (ev_dir / "audit_hotfixes.json"))
    user_tasks_file = Path(p.get("user_tasks_file") or (st_dir / "user_tasks.json"))

    receipts: List[str] = []
    audits: List[Dict[str, Any]] = []
    actor = f"tg_board:{sender_label or 'unknown'}"

    for idx, act in enumerate(actions or [], 1):
        if not isinstance(act, dict):
            continue
        atype = str(act.get("type") or "").strip()
        ts_str = time.strftime("%Y-%m-%d %H:%M:%S")

        if atype in ("board_approve", "board_reject"):
            live_pending = list(pending_list) if pending_list is not None else board_request.pending()
            req_id = str(act.get("req_id") or "").strip()
            item = str(act.get("item") or "").strip()
            target, reason = _match_pending_request(live_pending, req_id, item, reply_to_text)

            if reason == "empty":
                msg = "⚠️ 当前没有待审批的董事会申请（pending=0），未执行批复。"
                receipts.append(msg)
                audits.append({"at": ts_str, "type": atype, "ok": False, "reason": "empty", "actor": actor})
                continue
            if target is None:
                choices = _format_pending_choices(live_pending)
                if reason == "mismatch":
                    msg = f"⚠️ 指定的申请（req_id={req_id or '-'}, item={item or '-'}）与当前待批条目不匹配，请确认：\n{choices}"
                else:
                    msg = f"⚠️ 当前有多条待审批董事会申请，无法确定批复目标，请指明 req_id 或 item：\n{choices}"
                receipts.append(msg)
                audits.append({"at": ts_str, "type": atype, "ok": False, "reason": reason, "actor": actor})
                continue

            tid = str(target.get("id") or "").strip()
            titem = str(target.get("item") or "").strip()
            if not tid:
                receipts.append(f"⚠️ 待批申请缺少有效 id（item={titem or '-'}），未执行批复。")
                audits.append({"at": ts_str, "type": atype, "req_id": "", "item": titem, "ok": False, "reason": "missing_id", "actor": actor})
                continue
            if atype == "board_approve":
                ok = bool(board_request.approve(tid, by=actor))
                if ok:
                    receipts.append(f"✅ 已批准董事会申请 [{tid}] ({titem})")
                else:
                    receipts.append(f"⚠️ 批准董事会申请失败 [{tid}] ({titem})，可能已处理或过期。")
                audits.append({"at": ts_str, "type": atype, "req_id": tid, "item": titem, "ok": ok, "actor": actor})
            else:
                note = str(act.get("note") or "").strip()
                ok = bool(board_request.reject(tid, by=actor, note=note))
                if ok:
                    note_s = f"（备注: {note[:80]}）" if note else ""
                    receipts.append(f"🛑 已驳回董事会申请 [{tid}] ({titem}){note_s}")
                else:
                    receipts.append(f"⚠️ 驳回董事会申请失败 [{tid}] ({titem})，可能已处理或过期。")
                audits.append({"at": ts_str, "type": atype, "req_id": tid, "item": titem, "note": note[:120], "ok": ok, "actor": actor})

        elif atype == "dispatch_self_improve":
            task = str(act.get("task") or "").strip()
            if not task:
                receipts.append("⚠️ 修复任务描述为空，未下发 self_improve。")
                audits.append({"at": ts_str, "type": atype, "ok": False, "reason": "empty_task", "actor": actor})
                continue
            files_hint = str(act.get("files_hint") or "").strip()
            severity = str(act.get("severity") or "P1").strip().upper()
            if severity not in ("P0", "P1", "P2"):
                severity = "P1"

            cid = f"{time.strftime('%Y%m%d-%H%M%S')}-{idx}"
            order_id = f"TG-{cid}"
            rels = ceo_review._extract_rel_py_files({"task": task, "files_hint": files_hint})
            blocked = [r for r in rels if guard.is_forbidden(r) or not self_improve_scope_check(r)[0]]
            if blocked:
                why_msg = f"[TG-{cid}] {task}"[:400]
                for r in blocked:
                    guard.record_zone_proposal(r, why_msg, cycle=cycle)
                receipts.append(
                    f"🚧 [{order_id}] 涉及禁区/越权文件 ({', '.join(blocked)})，"
                    f"self_improve 无权修改，已转入 zone_proposals.json 待审批。"
                )
                audits.append({
                    "at": ts_str,
                    "type": atype,
                    "id": order_id,
                    "blocked_files": blocked,
                    "ok": False,
                    "routed_to": "zone_proposals",
                    "actor": actor,
                })
                continue

            recs = state.read_json(hotfix_file, [])
            if not isinstance(recs, list):
                recs = []
            rec = {
                "id": order_id,
                "task": task[:1500],
                "severity": severity,
                "files_hint": files_hint[:300],
                "allowed_files": rels,
                "source": "tg_board_ceo",
                "status": "pending",
                "requested_by": sender_label,
                "created_at": ts_str,
                "created_cycle": cycle,
            }
            recs.append(rec)
            hotfix_file.parent.mkdir(parents=True, exist_ok=True)
            state.write_json_atomic(hotfix_file, recs)
            receipts.append(f"🔧 已派发 self_improve 修复单 [{order_id}] ({severity}): {task[:120]}")
            audits.append({
                "at": ts_str,
                "type": atype,
                "id": order_id,
                "allowed_files": rels,
                "ok": True,
                "actor": actor,
            })

        elif atype == "dispatch_user_task":
            task = str(act.get("task") or "").strip()
            directive = str(act.get("directive") or "").strip()
            if not task and directive != "pause_param_search":
                receipts.append("⚠️ 研究任务内容为空，未写入 user_tasks.json。")
                audits.append({"at": ts_str, "type": atype, "ok": False, "reason": "empty_task", "actor": actor})
                continue
            tasks = state.read_json(user_tasks_file, [])
            if not isinstance(tasks, list):
                tasks = []
            entry: Dict[str, Any] = {
                "task": task or directive,
                "source": "tg_board_ceo",
                "requested_by": sender_label,
                "created_at": ts_str,
            }
            if directive == "pause_param_search":
                entry["directive"] = "pause_param_search"
                try:
                    entry["days"] = float(act.get("days", 7) or 7)
                except (TypeError, ValueError):
                    entry["days"] = 7.0
            elif directive:
                entry["directive"] = directive
            tasks.append(entry)
            user_tasks_file.parent.mkdir(parents=True, exist_ok=True)
            state.write_json_atomic(user_tasks_file, tasks)
            receipts.append(f"📌 已写入 user_tasks.json（主循环下轮消费）: {entry['task'][:120]}")
            audits.append({
                "at": ts_str,
                "type": atype,
                "directive": directive,
                "ok": True,
                "actor": actor,
            })

        elif atype in ("zone_proposal_reject", "zone_proposal_approve"):
            zp_file = Path(p.get("zone_proposals_file") or (ev_dir / "zone_proposals.json"))
            data = state.read_json(zp_file, {"proposals": []})
            if not isinstance(data, dict):
                data = {"proposals": []}
            proposals = data.get("proposals")
            if not isinstance(proposals, list):
                proposals = []
                data["proposals"] = proposals

            pending_rows = [
                row for row in proposals
                if isinstance(row, dict) and row.get("status") == "pending"
            ]
            proposal_id = str(act.get("proposal_id") or "").strip()
            file_arg = str(act.get("file") or "").strip()
            matched, reason = _match_zone_proposals(
                pending_rows, proposal_id, file_arg, reply_to_text
            )

            if reason == "empty":
                receipts.append("⚠️ 当前没有待裁定的禁区提案（pending=0），未执行处理。")
                audits.append({"at": ts_str, "type": atype, "ok": False, "reason": "empty", "actor": actor})
                continue
            if not matched:
                choices = _format_zone_proposal_choices(pending_rows)
                if reason == "mismatch":
                    msg = f"⚠️ 指定的禁区提案（proposal_id={proposal_id or '-'}, file={file_arg or '-'}）与当前待裁定条目不匹配，请确认：\n{choices}"
                else:
                    msg = f"⚠️ 当前有多条待裁定的禁区提案，无法确定目标，请指明 proposal_id 或文件名：\n{choices}"
                receipts.append(msg)
                audits.append({"at": ts_str, "type": atype, "ok": False, "reason": reason, "actor": actor})
                continue

            note = str(act.get("note") or "").strip()
            ids = []
            files = []
            for row in matched:
                rid = _extract_proposal_id(row.get("why"))
                if rid and rid not in ids:
                    ids.append(rid)
                rf = str(row.get("file") or "").strip()
                if rf and rf not in files:
                    files.append(rf)
                if atype == "zone_proposal_reject":
                    row["status"] = "rejected"
                    row["rejected_by"] = actor
                    row["rejected_at"] = ts_str
                    row["reject_reason"] = note[:200] or "board_rejected_via_tg"
                else:
                    row["status"] = "approved_manual"
                    row["approved_by"] = actor
                    row["approved_at"] = ts_str
                    row["approve_note"] = note[:200]

            zp_file.parent.mkdir(parents=True, exist_ok=True)
            state.write_json_atomic(zp_file, data)

            tag_id = "/".join(ids) if ids else ", ".join(files)
            files_s = ", ".join(files)
            tag = f"{tag_id} | {files_s}" if ids and files_s else (tag_id or files_s)
            if atype == "zone_proposal_reject":
                note_s = f"（原因: {note[:80]}）" if note else ""
                receipts.append(f"🛑 已驳回禁区提案 [{tag}]{note_s}")
            else:
                receipts.append(
                    f"✅ 已记录禁区提案人工批准 [{tag}]"
                    f"（禁区文件仍须人工修改、同步 D-006 双锚并执行 guard.grant()，不会自动派给 self_improve）。"
                )
            audits.append({
                "at": ts_str,
                "type": atype,
                "proposal_id": ids[0] if len(ids) == 1 else ids,
                "files": files,
                "ok": True,
                "actor": actor,
            })

        else:
            receipts.append(f"⚠️ 忽略未知动作类型: {atype or '(empty)'}")
            audits.append({"at": ts_str, "type": atype, "ok": False, "reason": "unknown_type", "actor": actor})

    return receipts, audits


# ---------------------------------------------------------------------------
# CEO LLM 推理与容灾回复
# ---------------------------------------------------------------------------
def _build_ceo_prompt(
    user_text: str,
    live_ctx: Dict[str, Any],
    reply_to_text: str,
    recent_turns: List[Dict[str, Any]],
) -> str:
    ctx_json = json.dumps(live_ctx, ensure_ascii=False, default=str)[:8500]
    turns_json = json.dumps(recent_turns[-4:], ensure_ascii=False, default=str)[:1800]
    reply_ctx = reply_to_text[:600] if reply_to_text else ""
    briefs_ctx = ceo_review.format_engineering_briefs(live_ctx.get("engineering_briefs") or [])

    return (
        "你就是老板在微信 / Telegram 群里一起盯盘聊天的研发合伙人兼系统 CEO，有点人味、直接、实在、接地气，别装、别背书。\n\n"
        "【说话方式（最重要）】\n"
        "1. 像真人合伙人在聊天窗口随手回消息：简单问题一两句直给；需要解释来龙去脉时，自然分 1~3 个短段落并空行，"
        "别写成工整对仗的公文报告，也别刻意凑字数。\n"
        "2. 老板问啥答啥，没问算力花销、模型健康度或 30 天历史旧账就别主动背流水账。\n"
        "3. 把内部术语和机器指标全翻成大白话，绝不出现裸 JSON 字段名、代码标识、日志标签、精确到秒的时间戳或四位小数：\n"
        "   - 别说「邻点稳健性对照通过73个、过拟合36个」，直接说「初筛过了一半多（73个），有三十几个参数太脆」；\n"
        "   - 别说「样本外数学期望+0.01R<+0.15R / 置换检验p=0.03 / 多重检验校正压死」，直接说「真到终审还是一个没过——"
        "主要是赚得太薄（远不到及格线）、行情稍微换个随机顺序就站不住、外加之前试错太多被防过拟合卡死了」；\n"
        "   - 别说「反面证据也要说清楚」、「按xx口径统计」、control_to_gate_gap、ladder_blocked_需要董事会、"
        "strategy_factor_reject、window_24h、final_gate、recent_6h、cost_period、dsr_p99 这类机器人腔或内部键名。\n\n"
        "【底线纪律】\n"
        "- 只说下方实时数据里真实有的数字和事实，绝不编造；也别动不动冒出「没有xx口径」「数据不可读」这种免责废话（除非真缺关键数据）。\n"
        "- 绝不把初筛通过说成终审正式入库。\n"
        "- 若老板问算力费用，再按 DeepSeek 官方定价（峰值/错峰半价/缓存节省）和订阅月费分开说清楚。\n"
        "- 21 个禁区文件对自愈层只读，涉及禁区改动只能转人工审批，不能越权答应直接改。\n\n"
        "【动作触发约束】\n"
        "- 只有当老板明确下达「批准/驳回董事会申请或禁区提案、派发代码修复、下发研究任务或暂停参数搜索」指令时，"
        "才在 actions 中放入动作；普通问答、状态询问、分析讨论必须设 \"actions\": []！\n"
        "- 区分两类审批：老板裁定放宽阶梯/底线申请（pending_board_requests）用 board_approve / board_reject；"
        "裁定禁区改码提案（pending_zone_proposals，如 CR-2026-11-25-01、daily_report.py 等）必须用 "
        "zone_proposal_approve / zone_proposal_reject。\n"
        "- 允许的 6 种 action schema：\n"
        '  1) {"type": "board_approve", "req_id": "...", "item": "..."}\n'
        '  2) {"type": "board_reject", "req_id": "...", "item": "...", "note": "..."}\n'
        '  3) {"type": "dispatch_self_improve", "task": "...", "files_hint": "...", "severity": "P0|P1|P2"}\n'
        '  4) {"type": "dispatch_user_task", "task": "...", "directive": "..."}\n'
        '  5) {"type": "zone_proposal_reject", "proposal_id": "CR-...", "file": "...", "note": "..."}\n'
        '  6) {"type": "zone_proposal_approve", "proposal_id": "CR-...", "file": "...", "note": "..."}\n\n'
        f"【实时系统数据（仅内部参考，回答时全翻成大白话）】\n{ctx_json}\n\n"
        + (f"【近期平台工程升级（内部背景，老板问及新功能/路线时按大白话讲）】\n{briefs_ctx}\n\n" if briefs_ctx else "")
        + (f"【老板回复的原消息】\n{reply_ctx}\n\n" if reply_ctx else "")
        + f"【近期对话（最多4轮）】\n{turns_json}\n\n"
        f"【老板当前消息】\n{user_text}\n\n"
        '严格只输出 JSON：{"reply": "像真人聊天一样自然分段的回复", "actions": []}（字符串内换行请转义为 \\n，勿直接输出未转义控制字符）。'
    )


def _extract_balanced_object(text: str) -> Optional[str]:
    """提取文本中首个括号平衡的 `{...}` 对象片段（支持跨行字符串与转义）。"""
    start = text.find("{")
    if start < 0:
        return None
    depth, in_str, esc = 0, False, False
    for i in range(start, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return None


def _parse_ceo_json(raw: Any) -> Dict[str, Any]:
    """健壮解析 CEO 模型回复：兼容字符串内裸换行/控制符及纯自然语言兜底。"""
    if isinstance(raw, dict):
        return raw

    raw_str = re.sub(r"```(?:json)?", " ", str(raw or ""), flags=re.IGNORECASE).strip()
    if not raw_str:
        raise ValueError("CEO 返回空响应")

    extracted_non_dict = False
    try:
        parsed = llm.extract_json(raw_str)
        if isinstance(parsed, dict):
            return parsed
        extracted_non_dict = True
    except Exception:  # noqa: BLE001
        pass

    pos = 0
    while True:
        idx = raw_str.find("{", pos)
        if idx < 0:
            break
        frag = _extract_balanced_object(raw_str[idx:])
        if frag is None:
            break
        try:
            parsed = json.loads(frag, strict=False)
            if isinstance(parsed, dict) and ("reply" in parsed or "actions" in parsed):
                return parsed
        except json.JSONDecodeError:
            pass
        pos = idx + len(frag)

    stripped = raw_str.lstrip()
    has_nonempty_actions = bool(re.search(r'"actions"\s*:\s*\[\s*\{', raw_str))

    if stripped.startswith("{"):
        if not has_nonempty_actions:
            m = re.search(
                r'"reply"\s*:\s*"((?:\\.|[^"\\])*)"\s*(?:,\s*"actions"\s*:\s*\[\s*\]\s*\}?|\}\s*$)',
                raw_str,
                flags=re.DOTALL,
            )
            if m:
                try:
                    reply_val = json.loads(f'"{m.group(1)}"', strict=False)
                except json.JSONDecodeError:
                    reply_val = m.group(1)
                if isinstance(reply_val, str) and reply_val.strip():
                    return {"reply": reply_val, "actions": []}
        raise ValueError(f"CEO 返回损坏的 JSON 对象: {raw_str[:120]}")

    if (stripped.startswith("[") and extracted_non_dict) or (
        '"actions"' in raw_str and "{" in raw_str
    ):
        raise ValueError(f"CEO 返回非预期的 JSON 结构: {raw_str[:120]}")

    return {"reply": raw_str, "actions": []}


def _fallback_reply(ctx: Dict[str, Any], err: Exception) -> str:
    st = ctx.get("state") or {}
    rl = ctx.get("relax_ladder") or {}
    pending = ctx.get("pending_board_requests") or []
    pending_str = (
        ", ".join(f"[{p.get('id')}]{p.get('item')}" for p in pending[:5])
        if pending else "无"
    )
    return (
        f"⚠️ CEO 模型暂时不可用（{type(err).__name__}: {_sanitize_token_text(err)[:160]}），先汇报实时运行水位：\n"
        f"- 轮次/代际: cycle={st.get('cycle')} gen={st.get('generation')} node={st.get('node')}\n"
        f"- 产出/种群: validated={st.get('validated_count')} pop={st.get('population_size')}\n"
        f"- 放宽阶梯: level={rl.get('level')} terminal={rl.get('terminal')} LADDER_5={rl.get('ladder_5_approved')}\n"
        f"- 待批董事会申请({len(pending)}): {pending_str}\n"
        f"如需直接执行批复，请稍后重试或明确回复对应 req_id。"
    )


def handle_message(
    user_text: str,
    reply_to_text: str = "",
    sender_label: str = "",
    bridge_state: Optional[Dict[str, Any]] = None,
    paths: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """处理单条老板消息：采集上下文 -> 调 CEO LLM -> 确定性执行动作 -> 更新会话记忆。"""
    bstate = bridge_state if isinstance(bridge_state, dict) else _default_bridge_state()
    turns = bstate.setdefault("recent_turns", [])
    audit_log = bstate.setdefault("action_audit", [])

    live_ctx = collect_live_context(paths=paths)
    cycle = (live_ctx.get("state") or {}).get("cycle")
    prompt = _build_ceo_prompt(user_text, live_ctx, reply_to_text, turns)

    fallback_used = False
    actions: List[Dict[str, Any]] = []
    receipts: List[str] = []
    audits: List[Dict[str, Any]] = []

    try:
        raw_resp = llm.chat(
            [{"role": "user", "content": prompt}],
            max_tokens=1400,
            temperature=0.6,
            tier="worker",
        )
        res = _parse_ceo_json(raw_resp)
        reply = str(res.get("reply") or "").strip()
        raw_actions = res.get("actions")
        if isinstance(raw_actions, list):
            actions = [a for a in raw_actions if isinstance(a, dict)]
        if not reply:
            reply = "收到，已完成处理。" if actions else "已收到指令，但未生成有效文本回复。"
    except Exception as e:  # noqa: BLE001
        fallback_used = True
        log.warning("CEO 推理调用失败，启用实时水位降级回复: %s", _sanitize_token_text(e))
        reply = _fallback_reply(live_ctx, e)

    if actions:
        receipts, audits = execute_actions(
            actions,
            reply_to_text=reply_to_text,
            sender_label=sender_label,
            cycle=cycle,
            pending_list=None,
            paths=paths,
        )
        if receipts:
            reply = f"{reply}\n\n" + "\n".join(receipts)

    turns.append({
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "user": str(user_text)[:300],
        "reply": reply[:500],
    })
    bstate["recent_turns"] = turns[-MAX_RECENT_TURNS:]
    if audits:
        audit_log.extend(audits)
        bstate["action_audit"] = audit_log[-MAX_ACTION_AUDIT:]

    return {
        "reply": reply,
        "actions": actions,
        "receipts": receipts,
        "audit": audits,
        "fallback": fallback_used,
    }


# ---------------------------------------------------------------------------
# 长轮询主循环
# ---------------------------------------------------------------------------
def _sender_label(msg: Dict[str, Any]) -> str:
    sender = msg.get("from") or {}
    uname = str(sender.get("username") or "").strip()
    first = str(sender.get("first_name") or "").strip()
    uid = sender.get("id")
    name = f"@{uname}" if uname else (first or "owner")
    return f"{name}({uid})" if uid is not None else name


def poll_once(
    bridge_state: Dict[str, Any],
    bot_id: Optional[int],
    bot_username: str,
    allowed_chat_id: Optional[str] = None,
    owner_user_ids: Optional[Set[int]] = None,
    timeout: int = DEFAULT_POLL_TIMEOUT_S,
    now: Optional[float] = None,
    state_path: Optional[Path] = None,
    paths: Optional[Dict[str, Any]] = None,
) -> int:
    """执行一次 Telegram getUpdates 轮询与消息处理，返回实际回复的消息条数。"""
    allowed_chat = _chat_id() if allowed_chat_id is None else str(allowed_chat_id).strip()
    owners = _owner_user_ids() if owner_user_ids is None else set(owner_user_ids)

    params: Dict[str, Any] = {
        "timeout": int(timeout),
        "allowed_updates": ["message"],
    }
    last_uid = bridge_state.get("last_update_id")
    if last_uid is not None:
        params["offset"] = int(last_uid) + 1

    resp = _tg_api("getUpdates", params, timeout=max(10, int(timeout) + 10))
    updates = resp.get("result") or []
    if not isinstance(updates, list) or not updates:
        return 0

    replied = 0
    uid_changed = False
    for upd in updates:
        if not isinstance(upd, dict) or upd.get("update_id") is None:
            continue
        if isinstance(upd["update_id"], bool):
            continue
        uid = int(upd["update_id"])
        prev_uid = bridge_state.get("last_update_id")
        if prev_uid is None or uid > int(prev_uid):
            bridge_state["last_update_id"] = uid
            uid_changed = True

        msg = upd.get("message")
        if not isinstance(msg, dict):
            continue

        now_ts = time.time() if now is None else float(now)
        msg_date = msg.get("date")
        if msg_date is not None and not isinstance(msg_date, bool):
            try:
                if (now_ts - float(msg_date)) > MAX_MESSAGE_AGE_S:
                    log.info("跳过过期消息 update_id=%d age=%.0fs", uid, now_ts - float(msg_date))
                    continue
            except (TypeError, ValueError):
                pass

        if not is_authorized_message(msg, allowed_chat, owners):
            continue
        if not is_addressed_to_ceo(msg, bot_username, bot_id):
            continue

        raw_text = _msg_text(msg)
        if not raw_text:
            continue
        clean_text = strip_addressing(raw_text, bot_username)
        if not clean_text:
            clean_text = "请汇报当前系统状态与待处理事项"

        rtm = msg.get("reply_to_message")
        reply_to_text = _msg_text(rtm)[:600] if isinstance(rtm, dict) else ""
        chat_id = (msg.get("chat") or {}).get("id")
        msg_id = msg.get("message_id")
        if chat_id is None:
            continue

        _send_typing(chat_id)
        out = handle_message(
            clean_text,
            reply_to_text=reply_to_text,
            sender_label=_sender_label(msg),
            bridge_state=bridge_state,
            paths=paths,
        )
        _send_reply(chat_id, out["reply"], reply_to_message_id=msg_id)
        _save_bridge_state(bridge_state, path=state_path)
        uid_changed = False
        replied += 1

    if uid_changed:
        _save_bridge_state(bridge_state, path=state_path)
    return replied


def run_forever() -> int:
    """常驻长轮询入口（systemd trading-tg-ceo.service）。"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    notify.load_env()
    if not _bot_token() or not _chat_id():
        log.error("缺少 TG_BOT_TOKEN 或 TG_CHAT_ID，拒绝启动（fail-closed）")
        return 1

    running = True

    def _on_signal(signum, _frame):
        nonlocal running
        log.info("收到退出信号 %s，准备优雅停机", signum)
        running = False

    signal.signal(signal.SIGTERM, _on_signal)
    signal.signal(signal.SIGINT, _on_signal)

    bridge_state = _load_bridge_state()
    bot_id: Optional[int] = None
    bot_username = os.environ.get("TG_BOT_USERNAME", "").strip().lstrip("@")
    backoff = 2

    while running:
        try:
            bot_id, bot_username = _get_bot_identity()
            break
        except Exception as e:  # noqa: BLE001
            log.warning("启动获取机器人身份失败，%ds 后重试: %s", backoff, _sanitize_token_text(e))
            for _ in range(backoff * 2):
                if not running:
                    return 0
                time.sleep(0.5)
            backoff = min(30, backoff * 2)

    if not running:
        return 0

    if bridge_state.get("last_update_id") is None:
        try:
            drained_id = _drain_backlog_once()
            if drained_id is not None:
                bridge_state["last_update_id"] = drained_id
                _save_bridge_state(bridge_state)
                log.info("首次启动排空历史消息积压至 update_id=%d", drained_id)
        except Exception as e:  # noqa: BLE001
            log.warning("启动排空历史积压失败(继续运行): %s", _sanitize_token_text(e))

    log.info("Telegram CEO 桥接启动完成: bot_id=%s username=@%s", bot_id, bot_username or "?")
    backoff = 2
    while running:
        try:
            poll_once(bridge_state, bot_id, bot_username)
            backoff = 2
        except Exception as e:  # noqa: BLE001
            log.warning("长轮询异常，%ds 后退避重试: %s", backoff, _sanitize_token_text(e))
            for _ in range(backoff * 2):
                if not running:
                    break
                time.sleep(0.5)
            backoff = min(30, backoff * 2)

    log.info("Telegram CEO 桥接已停止")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_forever())
