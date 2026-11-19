"""状态持久化 + State Summary 防爆 Context 机制。

规则（需求 4.2.B）：
- 禁止跨天累加对话历史进 LLM context
- 每个节点完成后用轻量模型压缩为 ≤120 字摘要
- 只携带最近 N 条摘要（且总字符受限）进入下一个节点
- 原始大输出落盘为文件，摘要里只引用路径
"""
import datetime as dt
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import time
import unicodedata

from config import (CODE_VERSION, D_STATE, SUMMARY_KEEP_N, SUMMARY_TOTAL_CHARS)

STATE_FILE = D_STATE / "state.json"
_IMPORT_D_STATE = D_STATE
_IMPORT_STATE_FILE = STATE_FILE
log = logging.getLogger("state")


def _state_dir() -> Path:
    """动态解析当前 state 目录（兼容单测 patch state.D_STATE / state.STATE_FILE / config.D_STATE）。"""
    if D_STATE != _IMPORT_D_STATE:
        return Path(D_STATE)
    if STATE_FILE != _IMPORT_STATE_FILE:
        return Path(STATE_FILE).parent
    import config
    return Path(getattr(config, "D_STATE", D_STATE))

def now_iso():
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")

def today_str():
    return dt.date.today().isoformat()

def slugify(text, maxlen=40):
    text = unicodedata.normalize("NFKD", str(text))
    text = re.sub(r"[^\w\u4e00-\u9fff]+", "-", text).strip("-")
    return text[:maxlen] or "item"

def write_json_atomic(path, obj):
    """原子落盘（2026-09-13 审计加固）：tmp 唯一化 + fsync + os.replace。

    fsync 防断电时 ext4 延迟分配留下 0 字节文件（对 state.json 而言等于
    全部研究账本无痕清零）；tmp 带 pid 防多进程共享同名 tmp 的竞态。"""
    path = os.fspath(path)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)

def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default                       # 文件不存在是常态，不记日志
    except json.JSONDecodeError as e:
        # 2026-09-13 审计：state.json 等**存在但损坏** = 账本无痕清零（最高危链路），
        # 保留回退语义但必须 ERROR 留痕
        try:
            import logging
            logging.getLogger("state").error(
                "JSON 损坏回退 default: %s (%s: %s)", path, type(e).__name__, e)
        except Exception:  # noqa: BLE001
            pass
        return default
    except OSError as e:
        try:
            import logging
            logging.getLogger("state").debug("read_json OSError: %s (%s)", path, e)
        except Exception:  # noqa: BLE001
            pass
        return default

def default_state():
    return {
        "node": "learn",
        "cycle": 1,
        "generation": 1,          # 进化代数
        "summaries": [],          # 滚动节点摘要（防爆 Context 的核心）
        "errors": {},             # node -> 连续失败次数
        "started_at": now_iso(),
        "profitable": [],         # 盈利策略里程碑记录
        "last_notify_date": None, # 心跳去重
        "last_startup_notify": None,
        "last_audit_date": None,  # D-004 supervisor 每日批量审计去重
        "knowledge_count": 0,
        "best_sharpe": None,
        "tested_count": 0,       # 多重检验记账：累计进入验证的假设数
        "locked_tested": {},     # 锁定集终判记录（每个假设只许测一次）
        "rejected_at_gate": {},  # 终审门拒绝账本: key -> 最近被拒cycle（验证槽位冷却用）
        "versioning": {},        # D-007 在位版本账本: key -> {version, last_refine_gen}
        "locked_tested_regions": {},  # 锁定集区域台账: niche -> [params...]（防同参/近邻重测）
        "retired": [],           # 漂移退役的假设
    }

def load():
    s = read_json(STATE_FILE, default_state())
    # read_json 原样返回既存文件 ⇒ 老 state.json 的 code_version 只能在此补（default 不生效）
    if isinstance(s, dict):   # 非 dict 保持原返回语义（population.py 的 `load() or {}`）
        s["code_version"] = CODE_VERSION
    return s

def save(state):
    D_STATE.mkdir(parents=True, exist_ok=True)
    # 回退守卫（事故教训制度化）：cycle 只许前进。
    # 显式重置必须设 TRADING_ALLOW_REGRESS=1（main.py --reset 已内置），
    # 否则任何库代码试图用更小 cycle 覆盖现状 → 直接抛错拒写。
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, encoding="utf-8") as _f:
                _cur = json.load(_f)
            _old_c = int((_cur or {}).get("cycle") or 0)
            _new_c = int((state or {}).get("cycle") or 0)
            if _new_c < _old_c and os.environ.get("TRADING_ALLOW_REGRESS") != "1":
                log.error("state 回归拒绝: cycle %d -> %d", _old_c, _new_c)
                raise RuntimeError(
                    f"state 回归被拒绝: cycle {_old_c} -> {_new_c}"
                    "（如确需重置请设 TRADING_ALLOW_REGRESS=1）")
        except RuntimeError:
            raise
        except Exception:  # noqa: BLE001 —— 现有文件损坏时不阻塞正常保存
            pass
    # 唯一写者在此盖章 ⇒ 盘上 code_version 永远等于写它的代码；置于回归守卫之后，拒写不改 state
    state["code_version"] = CODE_VERSION
    write_json_atomic(STATE_FILE, state)

# ---------- State Summary ----------

_STRUCTURED_SHORT_NODES = frozenset({
    "backtest", "control", "evolve", "self_improve",
    "optimize", "challenge", "strategy", "knowledge",
})
_CAS_CACHE_MAX = 500
_CAS_CACHE_TTL_S = 6 * 3600


def _cas_cache_path() -> Path:
    return _state_dir() / "llm_cas_cache.json"


def _cas_load_entries(cache_path: Path, now_ts: float) -> list:
    data = read_json(cache_path, None)
    if not isinstance(data, dict):
        return []
    raw_entries = data.get("entries")
    if not isinstance(raw_entries, list):
        return []
    valid = []
    for item in raw_entries:
        if not isinstance(item, dict):
            continue
        k = item.get("key")
        v = item.get("val")
        try:
            ts = float(item.get("ts") or 0.0)
        except (TypeError, ValueError):
            continue
        if isinstance(k, str) and k and isinstance(v, str) and v and (now_ts - ts) <= _CAS_CACHE_TTL_S:
            valid.append({"key": k, "val": v, "ts": ts})
    return valid[-_CAS_CACHE_MAX:]


def summarize_node(node_name, raw_digest, llm):
    """把节点原始输出压缩成 ≤120 字摘要。LLM 失败时本地截断兜底，绝不阻塞主循环。

    Layer 0/1 优化：
    - 结构化短 digest（<=150 字且属于结构化节点）直接短路透传，不调用 LLM 且不写缓存；
    - 其余长摘要（analyze/learn/audit 等）走纯标准库 CAS 缓存（state/llm_cas_cache.json，
      500 条 LRU + 6h TTL），仅在 LLM 成功且非本地兜底时落盘，命中零写盘。
    """
    raw_text = "" if raw_digest is None else str(raw_digest).strip()
    if node_name in _STRUCTURED_SHORT_NODES and len(raw_text) <= 150:
        return raw_text

    cache_key = hashlib.sha256(
        f"summarize|v1|{node_name}|{raw_text[:4000]}".encode("utf-8")
    ).hexdigest()
    cache_path = _cas_cache_path()
    now_ts = time.time()
    try:
        entries = _cas_load_entries(cache_path, now_ts)
        for item in reversed(entries):
            if item["key"] == cache_key:
                return item["val"]
    except Exception as e:  # noqa: BLE001 —— CAS 读取异常必须显式记日志并回落正常 LLM 压缩
        log.warning("summarize_node CAS cache read failed (%s): %s", cache_path, e)

    prompt = (
        "你是长期运行交易研究系统的状态压缩器。把下面节点输出压缩成不超过120字的中文要点摘要，"
        "保留关键数字与文件路径，直接输出摘要正文：\n\n"
        f"节点: {node_name}\n输出: {raw_text[:4000]}"
    )
    try:
        # 预算说明（2026-09-11 c1122 复盘修复）：当前 worker 档模型
        # `deepseek/deepseek-v4-flash` 是**带内联思维链**的推理模型，会先输出大段推理。
        # 原 max_tokens=500 会被推理全部吃光、在产出摘要正文前即被截断，导致本函数
        # **每次都失败**并静默回落到本地截断兜底——"状态压缩"这层实际上从未由 LLM 履职。
        # 实测：该模型需 ≥3000 预算才能产出正文（llm.py 的自动提额只覆盖 v4.1/pro/
        # reason 等关键字，flash 档不在其中；llm.py 属 D-006 红线文件，故在调用点修正）。
        out = llm.chat([{"role": "user", "content": prompt}],
                       max_tokens=3000, temperature=0.1, light=True)[:300]
    except Exception as e:  # noqa: BLE001 —— 压缩失败必须本地兜底且不入 CAS 缓存
        log.debug("summarize_node llm.chat failed (%s): %s", node_name, e)
        return ("[本地压缩] " + str(raw_digest))[:300]

    out_str = str(out or "")
    if not out_str.strip():
        return ("[本地压缩] " + str(raw_digest))[:300]
    if not out_str.lstrip().startswith("[本地压缩]"):
        try:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            entries = [e for e in _cas_load_entries(cache_path, now_ts) if e["key"] != cache_key]
            entries.append({"key": cache_key, "val": out_str, "ts": now_ts})
            write_json_atomic(cache_path, {"version": 1, "entries": entries[-_CAS_CACHE_MAX:]})
        except Exception as e:  # noqa: BLE001 —— CAS 写盘失败不影响返回值
            log.warning("summarize_node CAS cache write failed (%s): %s", cache_path, e)
    return out_str

def append_summary(state, node_name, cycle, text):
    state["summaries"].append({"node": node_name, "cycle": cycle, "at": now_iso(), "text": text})
    state["summaries"] = state["summaries"][-SUMMARY_KEEP_N:]
    # 总字符超限时从最旧开始丢弃
    while state["summaries"]:
        total = sum(len(s["text"]) for s in state["summaries"])
        if total <= SUMMARY_TOTAL_CHARS:
            break
        state["summaries"].pop(0)

def context(state):
    """拼接历史摘要——这是进入任何 LLM prompt 的全部历史（防爆核心）。"""
    lines = [f"[{s['cycle']}|{s['node']}] {s['text']}" for s in state["summaries"]]
    return "\n".join(lines) if lines else "（首轮运行，暂无历史摘要）"
