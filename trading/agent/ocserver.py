"""opencode serve 反代层：把 CLI 的对话窗口以 HTTP API 形式提供给 LLM 调用。

实测（2026-08-16）：POST /api/session → POST prompt → 轮询 message，
单轮 ~2s（CLI 冷启动 ~20s 的 1/10），且同一 session 可多轮连续对话。

API 备忘（v1.18.18 实测，与官方 OpenAPI 文档略有出入）：
- POST /api/session  body {"model":{"providerID":"opencode","id":"<裸模型名>"}}
  → {"data":{"id":"ses_..."}}
- POST /api/session/{sid}/prompt  body {"prompt":{"text":"..."}}
  → 立即返回 admission（异步生成）
- GET  /api/session/{sid}/message → {"data":[新→旧: assistant(finish,content) / user(text)]}
  assistant: content=[{type:"text",text}], finish: None→生成中, "stop"→完成
- DELETE /api/session/{sid}
"""
import json
import logging
import time
import urllib.error
import urllib.request

from config import OC_MODEL_POOL

OC_SERVER = "http://127.0.0.1:4096/api"
OC_SERVER_ROOT = "http://127.0.0.1:4096"  # 注意：DELETE 路由挂载在前缀 /session/{id}（无 /api）
POLL_INTERVAL_S = 1.5
DEFAULT_TIMEOUT_S = 150

_stats = {"calls": 0, "ok": 0, "fail": 0, "sessions": 0}
log = logging.getLogger("ocserver")

class OCServerError(Exception):
    pass

def _req(method, path, body=None, timeout=15):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"{OC_SERVER}{path}", data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

def healthy():
    try:
        _req("GET", "/session", timeout=5)
        return True
    except Exception:  # noqa: BLE001
        return False

def create_session(model):
    _t0 = time.time()
    r = _req("POST", "/session", {"model": {"providerID": "opencode", "id": model}})
    log.debug("session_create model=%s %.2fs", model, time.time() - _t0)
    sid = (r.get("data") or r).get("id")
    if not sid:
        raise OCServerError(f"create_session: {json.dumps(r)[:200]}")
    _stats["sessions"] += 1
    return sid

def delete_session(sid):
    try:
        _raw_delete(sid)  # 实测真删除路由是 /session/{id}（无 /api 前缀）
    except Exception:  # noqa: BLE001
        pass

def _raw_delete(sid):
    """DELETE /session/{sid}（无 /api 前缀，返回 'true'）。"""
    req = urllib.request.Request(f"{OC_SERVER_ROOT}/session/{sid}", method="DELETE")
    with urllib.request.urlopen(req, timeout=10) as r:
        r.read()

def purge_sessions(max_age_hours=24):
    """清理超过 max_age_hours 的会话记录（防 opencode.db 无限增长）。"""
    try:
        r = _req("GET", "/session", timeout=15)
        ss = r.get("data") if isinstance(r, dict) else r
        if not isinstance(ss, list):
            return 0
    except Exception:  # noqa: BLE001
        return 0
    import time as _t
    cut = _t.time() * 1000 - max_age_hours * 3600_000
    n = 0
    for s in ss:
        upd = (s.get("time") or {}).get("updated", 0)
        if upd and upd < cut:
            try:
                _raw_delete(s["id"])
                n += 1
            except Exception:  # noqa: BLE001
                pass
    return n

def send_prompt(sid, text):
    _req("POST", f"/session/{sid}/prompt", {"prompt": {"text": text}}, timeout=20)

def _assistant_texts(msg):
    return "".join(p.get("text", "") for p in msg.get("content", [])
                   if p.get("type") == "text").strip()

def wait_reply(sid, timeout=DEFAULT_TIMEOUT_S, seen_ids=None):
    """轮询直到出现新的已完成 assistant 消息，返回 (文本, tokens)。"""
    t0 = time.time()
    seen = set(seen_ids or ())
    while time.time() - t0 < timeout:
        try:
            r = _req("GET", f"/session/{sid}/message", timeout=15)
        except Exception:  # noqa: BLE001 —— 偶发超时继续轮询
            time.sleep(POLL_INTERVAL_S)
            continue
        msgs = r.get("data") if isinstance(r, dict) else r
        if not isinstance(msgs, list):
            time.sleep(POLL_INTERVAL_S)
            continue
        for m in msgs:  # 新→旧
            if m.get("type") != "assistant":
                continue
            if m["id"] in seen:
                continue
            finish = m.get("finish")
            if finish is None:
                continue  # 生成中
            text = _assistant_texts(m)
            if finish == "error":
                raise OCServerError(f"assistant finish=error: {text[:200]}")
            if text:
                return text, m.get("tokens", {})
            break  # 空 text 的完成消息，继续等下一条
        time.sleep(POLL_INTERVAL_S)
    raise OCServerError(f"wait_reply timeout>{timeout}s")

def existing_assistant_ids(sid):
    try:
        r = _req("GET", f"/session/{sid}/message", timeout=15)
        msgs = r.get("data") if isinstance(r, dict) else r
        return {m["id"] for m in msgs if isinstance(m, dict) and m.get("type") == "assistant"}
    except Exception:  # noqa: BLE001
        return set()

def chat(prompt, model=None, timeout=DEFAULT_TIMEOUT_S):
    """单轮：新建会话 → 提问 → 等回复 → 记 token → 删会话。"""
    _stats["calls"] += 1
    sid = None
    try:
        sid = create_session(model or OC_MODEL_POOL[0])
        send_prompt(sid, prompt)
        out, tokens = wait_reply(sid, timeout=timeout)
        _record_tokens(tokens, model or OC_MODEL_POOL[0])
        _stats["ok"] += 1
        return out
    except Exception as e:  # noqa: BLE001
        _stats["fail"] += 1
        raise OCServerError(f"server chat failed: {e}") from e
    finally:
        if sid:
            delete_session(sid)

def _record_tokens(tokens, model):
    try:
        import token_usage
        token_usage.add(
            input_t=tokens.get("input", 0), output_t=tokens.get("output", 0),
            reasoning=tokens.get("reasoning", 0),
            cache_read=(tokens.get("cache") or {}).get("read", 0),
            cache_write=(tokens.get("cache") or {}).get("write", 0),
            model=model)
    except Exception:  # noqa: BLE001 —— 统计失败不影响主流程
        pass

class Conversation:
    """多轮对话：同一 session 连续提问（上下文由服务端保持）。

    用法:
        conv = Conversation("deepseek-v4-flash-free")
        a1 = conv.ask("你好")
        a2 = conv.ask("接着说")
    """

    def __init__(self, model=None, timeout=DEFAULT_TIMEOUT_S):
        self.model = model or OC_MODEL_POOL[0]
        self.timeout = timeout
        self.sid = None
        self.turns = 0

    def _ensure(self):
        if not self.sid:
            self.sid = create_session(self.model)
            self._seen = existing_assistant_ids(self.sid)
        return self.sid

    def ask(self, text):
        _stats["calls"] += 1
        sid = self._ensure()
        try:
            send_prompt(sid, text)
            out, tokens = wait_reply(sid, timeout=self.timeout, seen_ids=self._seen)
            _record_tokens(tokens, self.model)
            r = _req("GET", f"/session/{sid}/message", timeout=15)
            msgs = r.get("data") if isinstance(r, dict) else r
            self._seen |= {m["id"] for m in msgs
                           if isinstance(m, dict) and m.get("type") == "assistant"}
            self.turns += 1
            _stats["ok"] += 1
            return out
        except Exception as e:  # noqa: BLE001 —— 会话可能已被回收，重建重试一次
            _stats["fail"] += 1
            self.sid = None
            raise OCServerError(f"conversation ask failed: {e}") from e

    def close(self):
        if self.sid:
            delete_session(self.sid)
            self.sid = None

def rotate_chat(prompt, timeout=DEFAULT_TIMEOUT_S, models=None):
    """单轮 + 模型轮换兜底（分工制度：可指定该次的模型池）。"""
    last = None
    for model in (models or OC_MODEL_POOL):
        try:
            return chat(prompt, model=model, timeout=timeout)
        except OCServerError as e:
            last = e
    raise OCServerError(f"all server models failed: {last}")

def stats():
    return dict(_stats)
