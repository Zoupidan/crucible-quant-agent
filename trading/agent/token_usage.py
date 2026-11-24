"""全局 token 消耗统计：累计口径 + 每日简报结算口径，跨进程重启持久化。

【两套口径并存，互不干扰】

- **累计（lifetime）**：从服务启用起累积，**永不清零**，用于审计追溯。
- **本期（period）**：以每日简报时点（`DAY_ANCHOR_HOUR`，默认 08:00）为界自动结算。

`summary()` 返回的 `calls` / `input` / `output` / `by_model` / `total_tokens`
**默认是本期的口径**——这样日报（`daily_report.py`，禁区文件）无需改动一个字符，
即可得到真实的"过去一个报告周期"消耗，而不是自 2026-08-22 起的历史累计。

历史包袱：本模块原先只有累计口径，导致日报的"Token 算力账本"把 23 天累计值
贴上了"24小时"的标签（2026-09-14 实测发现）。累计值保留在 `lifetime` 键下。

【结算机制：纯惰性滚动，无 cron / 无 timer】

- `add()` 每次落账前检查周期键；一旦跨过简报时点，就把"此刻的累计值"记为**新基线**。
- 本期值 = 当前累计 − 基线。
- **累计计数器从不被清零**，所谓"重置"只是移动基线，历史始终可审计。
- 若简报在当日首次 `add()` 之前发出，`summary()` **不滚动**基线，
  从而让简报拿到刚结束那个周期的完整数据。

【D-064 修复：闭合周期归档（原先"上一周期"在滚动瞬间被销毁）】

真实事故（2026-09-27 实测）：`daily_report.check_and_run_daily_report` 的触发条件是
`now_hour >= 8`，实测在 **08:04:31** 发出；而周期基线由当日**首个 `add()`** 建立，
实测在 **08:00:29**。日报发出时新周期已经开了 4 分钟，于是：
  ① `summary()` 返回的是**新周期头 4 分钟**的账（实测 16~19 次调用 / 42k~56k token）；
  ② 刚结束那个周期的账在 `_roll()` 覆盖 `period.base` 的瞬间**永久销毁**，无法追补。
原注释"若简报在当日首个 add() 之前发出"这一守卫，在真实时序下**从未成立**。

修法：`_roll()` 在移动基线**之前**把刚结束周期的完整结算值归档进 `history`
（滚动前 `add()` 尚未落本次增量，故归档值精确闭合）。新增
`summary(period="last_closed")` 供日报/审计读取"上一个完整周期"，
`summary()` 默认 `"current"` 保持既有消费方（main --status / webui）行为不变。

【已知局限】

- 跨周期首个 `add()` 的时刻即基线时刻，与 08:00 的偏差 = 该周期内首个 LLM 调用的延迟。
  系统每轮循环都有调用，实测偏差在分钟级。
- `history` 保留最近 `HISTORY_MAX` 个周期，超出丢弃（累计计数器仍不受影响）。
- 本模块的读写是"读-改-写"，`_lock` 只保证**进程内**线程安全；
  多进程（main/worker/webui）并发 `add()` 理论上会丢增量。此为既有缺陷，本次未扩大。

线程安全 + 原子写盘。文件：state/token_usage.json
"""
import threading
import time

from config import D_STATE
from state import read_json, write_json_atomic

FILE = D_STATE / "token_usage.json"
_lock = threading.Lock()

# 每日简报时点（小时，本地时间）。
# 必须与 daily_report.check_and_run_daily_report 的 `now_hour >= 8` 阈值保持一致。
DAY_ANCHOR_HOUR = 8

# D-064：闭合周期归档深度（保留最近 N 个已结束周期的结算值）。
# 14 = 两周，足以覆盖日报回看与审计追溯；超出丢弃不影响 lifetime 累计。
HISTORY_MAX = 14

# 参与累计/差分的标量计数器
_COUNTERS = ("calls", "unknown_calls", "input", "output", "reasoning",
             "cache_read", "cache_write")

# 模型名归一化（CR-20260924-2）：同一底层模型可能以带 provider 前缀的注册名
# 分裂成多条 by_model 记录（如 "xiaomi/mimo-v2.6-flash" 与 "mimo-v2.6-flash"）。
# 统一规则：取 "/" 后的短名并小写，再查显式别名表（留作治理层扩展点，空表时
# 仅前缀归一化即已覆盖当前已知的分裂案例）。
_MODEL_ALIASES = {}


def canonical_model(name):
    if not name:
        return name
    short = str(name).split("/")[-1].strip().lower()
    return _MODEL_ALIASES.get(short, short)


def _period_key(ts=None):
    """本期键：以 DAY_ANCHOR_HOUR 为日界；该时点之前仍算前一天。"""
    t = time.localtime((time.time() if ts is None else ts) - DAY_ANCHOR_HOUR * 3600)
    return time.strftime("%Y-%m-%d", t)


def _period_start_ts(key):
    """本期名义起点 epoch（key 当日 DAY_ANCHOR_HOUR:00 本地时间）。"""
    st = time.strptime("%s %02d:00:00" % (key, DAY_ANCHOR_HOUR), "%Y-%m-%d %H:%M:%S")
    return int(time.mktime(st))


def _default():
    return {"since": None, "calls": 0, "unknown_calls": 0,
            "input": 0, "output": 0, "reasoning": 0,
            "cache_read": 0, "cache_write": 0,
            "by_model": {}, "period": None}


def load():
    d = read_json(FILE, _default())
    d.setdefault("by_model", {})
    d.setdefault("period", None)
    return d


def _snapshot(d):
    """当前累计计数器的快照，用作基线。"""
    snap = {k: int(d.get(k, 0) or 0) for k in _COUNTERS}
    snap["by_model"] = {}
    for m, v in (d.get("by_model") or {}).items():
        if isinstance(v, dict):
            snap["by_model"][m] = {
                "calls": int(v.get("calls", 0) or 0),
                "input": int(v.get("input", 0) or 0),
                "output": int(v.get("output", 0) or 0),
                "cache_read": int(v.get("cache_read", 0) or 0),
            }
    return snap


def _roll(d, pk, ts=None):
    """跨过简报时点 → 把"此刻的累计值"设为新基线。返回 True 表示发生了滚动。

    必须在写入本次增量**之前**调用，这样基线取到的是"本次调用前"的累计值，
    即上一周期结束时的真实水位。

    D-064：**在覆盖基线之前**先把刚结束周期的结算值归档进 `history`。
    原实现直接覆盖 `d["period"]`，导致上一周期的账在滚动瞬间永久销毁——
    而日报实测在 08:04:31 发出（晚于 08:00:29 的基线建立），拿到的从来不是
    "刚结束那个周期"，于是 Token 账本退化成"新周期头几分钟"。
    """
    per = d.get("period") or {}
    if per.get("key") == pk and per.get("base"):
        return False
    # ---- D-064：归档刚结束的周期（必须在覆盖 period 之前算）----
    if per.get("base") and per.get("key"):
        try:
            closed = _period_delta(d, per)
            closed["key"] = per.get("key")
            closed["start"] = time.strftime(
                "%Y-%m-%d %H:%M:%S", time.localtime(_period_start_ts(str(per.get("key")))))
            closed["end"] = time.strftime(
                "%Y-%m-%d %H:%M:%S", time.localtime(_period_start_ts(pk)))
            closed["closed_at"] = time.strftime(
                "%Y-%m-%d %H:%M:%S",
                time.localtime(int(ts if ts is not None else time.time())))
            _append_history(d, closed)
        except Exception:  # noqa: BLE001 —— 归档失败绝不能阻断记账
            pass
    d["period"] = {"key": pk,
                   "base_ts": int(ts if ts is not None else time.time()),
                   "base": _snapshot(d)}
    return True


def _period_delta(d, per):
    """按给定 period 基线计算该周期的结算值（标量 + by_model）。"""
    base = per.get("base") or {}
    out = {k: int(d.get(k, 0) or 0) - int(base.get(k, 0) or 0) for k in _COUNTERS}
    bm = {}
    base_bm = base.get("by_model") or {}
    for m, v in (d.get("by_model") or {}).items():
        if not isinstance(v, dict):
            continue
        b = base_bm.get(m) or {}
        e = bm.setdefault(canonical_model(m), {"calls": 0, "input": 0, "output": 0, "cache_read": 0})
        e["calls"] += int(v.get("calls", 0) or 0) - int(b.get("calls", 0) or 0)
        e["input"] += int(v.get("input", 0) or 0) - int(b.get("input", 0) or 0)
        e["output"] += int(v.get("output", 0) or 0) - int(b.get("output", 0) or 0)
        e["cache_read"] += int(v.get("cache_read", 0) or 0) - int(b.get("cache_read", 0) or 0)
    for v in bm.values():
        v["cache_read"] = max(0, v["cache_read"])
    out["by_model"] = {m: v for m, v in bm.items() if v["calls"] > 0}
    out["total_tokens"] = out["input"] + out["output"] + out["reasoning"]
    return out


def _append_history(d, closed):
    """把闭合周期压入归档（同一 key 只保留最后一条，按 key 覆盖）。"""
    hist = d.get("history")
    if not isinstance(hist, list):
        hist = []
    key = closed.get("key")
    hist = [h for h in hist if isinstance(h, dict) and h.get("key") != key]
    hist.append(closed)
    hist.sort(key=lambda h: str(h.get("key") or ""))
    d["history"] = hist[-HISTORY_MAX:]


def closed_periods():
    """返回已归档的闭合周期列表（新→旧），供审计/日报引用。"""
    d = load()
    hist = d.get("history")
    if not isinstance(hist, list):
        return []
    return [h for h in hist if isinstance(h, dict)][::-1]


def new_period():
    """运维用：立即以当前累计值为基线，开一个干净的本期。

    用于"发送后重算"——例行情况下无需调用，`add()` 会自动在简报时点滚动。
    """
    with _lock:
        d = load()
        _roll(d, _period_key())
        write_json_atomic(FILE, d)
        return d["period"]


def add(calls=1, input_t=0, output_t=0, reasoning=0,
        cache_read=0, cache_write=0, model=None, known=True):
    with _lock:
        d = load()
        if not d.get("since"):
            d["since"] = time.strftime("%Y-%m-%d %H:%M:%S")
        _roll(d, _period_key())  # 基线必须先于增量落账
        d["calls"] += calls
        if not known:
            d["unknown_calls"] += calls
        d["input"] += input_t
        d["output"] += output_t
        d["reasoning"] += reasoning
        d["cache_read"] += cache_read
        d["cache_write"] += cache_write
        if model:
            model = canonical_model(model)  # 落账前归一化，新账不再分裂
            m = d["by_model"].setdefault(model, {"calls": 0, "input": 0, "output": 0, "cache_read": 0})
            m["calls"] += 1
            m["input"] += input_t
            m["output"] += output_t
            m["cache_read"] = int(m.get("cache_read", 0) or 0) + cache_read
        write_json_atomic(FILE, d)


def summary(period="current"):
    """返回消耗统计；累计值在 `lifetime` 键下。

    period="current"（默认，**保持既有消费方行为不变**）：
        顶层 `calls`/`input`/.../`by_model`/`total_tokens`/`since` 为**当前周期**口径。
        与旧版字段名完全一致，故 daily_report / main --status / webui 无需改动。

    period="last_closed"（D-064 新增）：
        返回**刚刚结束那个完整周期**的结算值（字段名与 current 完全一致，
        另加 `key`/`start`/`end`/`closed_at`）。日报应优先用这个口径，
        否则会拿到"新周期头几分钟"的失真数据（见模块 docstring 的事故说明）。

    无论哪种口径，`lifetime` 恒为全量累计，可交叉核对。
    """
    if period == "last_closed":
        return _summary_last_closed()
    d = load()
    pk = _period_key()
    per = d.get("period") or {}

    if not per.get("base"):
        # 首次启用（或旧账本迁移）：以此刻为基线。
        # 本期从此刻起算，故 `since` 会如实显示为此刻而非 08:00。
        _roll(d, pk)
        per = d["period"]
        write_json_atomic(FILE, d)
    # 注意：此处**不**因 pk 变化而滚动。若简报在当日首个 add() 之前发出，
    # 应继续用上一周期的基线，才能拿到完整的上一个报告周期。

    base = per["base"]
    out = {k: int(d.get(k, 0) or 0) - int(base.get(k, 0) or 0) for k in _COUNTERS}

    bm = {}
    base_bm = base.get("by_model") or {}
    for m, v in (d.get("by_model") or {}).items():
        if not isinstance(v, dict):
            continue
        b = base_bm.get(m) or {}
        # 按归一化 key 累加差分：历史已分裂的多个注册名在此合并为一条记录
        # （CR-20260924-2）。先累加再过滤，避免某别名差分为负时丢其 token 量。
        e = bm.setdefault(canonical_model(m), {"calls": 0, "input": 0, "output": 0, "cache_read": 0})
        e["calls"] += int(v.get("calls", 0) or 0) - int(b.get("calls", 0) or 0)
        e["input"] += int(v.get("input", 0) or 0) - int(b.get("input", 0) or 0)
        e["output"] += int(v.get("output", 0) or 0) - int(b.get("output", 0) or 0)
        e["cache_read"] += int(v.get("cache_read", 0) or 0) - int(b.get("cache_read", 0) or 0)
    for v in bm.values():
        v["cache_read"] = max(0, v["cache_read"])
    bm = {m: v for m, v in bm.items() if v["calls"] > 0}
    out["by_model"] = bm
    out["total_tokens"] = out["input"] + out["output"] + out["reasoning"]

    # `since` 用基线真实时刻（可能晚于 08:00），避免把未计入的时间也算进区间
    out["since"] = time.strftime("%Y-%m-%d %H:%M:%S",
                                 time.localtime(int(per.get("base_ts") or time.time())))
    out["period"] = per.get("key")
    out["period_start"] = time.strftime(
        "%Y-%m-%d %H:%M:%S", time.localtime(_period_start_ts(str(per.get("key")))))

    life = {k: int(d.get(k, 0) or 0) for k in _COUNTERS}
    life["total_tokens"] = life["input"] + life["output"] + life["reasoning"]
    life["since"] = d.get("since")
    life_bm = {}
    for m, v in (d.get("by_model") or {}).items():
        if not isinstance(v, dict):
            continue
        e = life_bm.setdefault(canonical_model(m),
                               {"calls": 0, "input": 0, "output": 0, "cache_read": 0})
        e["calls"] += int(v.get("calls", 0) or 0)
        e["input"] += int(v.get("input", 0) or 0)
        e["output"] += int(v.get("output", 0) or 0)
        e["cache_read"] += int(v.get("cache_read", 0) or 0)
    life["by_model"] = life_bm
    out["lifetime"] = life
    return out


def _summary_last_closed():
    """最近一个**已结束**周期的结算值（字段名与 summary() 的 current 口径一致）。

    找不到归档时（如刚上线、或 08:00 之后尚无跨周期滚动）返回全 0 并带
    `available=False`，消费方据此降级，**绝不用 current 冒充 closed**。
    """
    d = load()
    hist = d.get("history")
    empty = {"calls": 0, "unknown_calls": 0, "input": 0, "output": 0,
             "reasoning": 0, "cache_read": 0, "cache_write": 0,
             "by_model": {}, "total_tokens": 0,
             "key": None, "since": None, "period": None,
             "period_start": None, "period_end": None, "closed_at": None,
             "available": False}
    if not isinstance(hist, list) or not hist:
        empty["lifetime"] = {k: int(d.get(k, 0) or 0) for k in _COUNTERS}
        empty["lifetime"]["total_tokens"] = (empty["lifetime"]["input"]
                                            + empty["lifetime"]["output"]
                                            + empty["lifetime"]["reasoning"])
        return empty
    last = [h for h in hist if isinstance(h, dict)][-1]
    out = {k: int(last.get(k, 0) or 0) for k in _COUNTERS}
    bm = {}
    for m, v in (last.get("by_model") or {}).items():
        if isinstance(v, dict):
            bm[m] = {"calls": int(v.get("calls", 0) or 0),
                     "input": int(v.get("input", 0) or 0),
                     "output": int(v.get("output", 0) or 0),
                     "cache_read": int(v.get("cache_read", 0) or 0)}
    out["by_model"] = bm
    out["total_tokens"] = int(last.get("total_tokens", 0) or 0) or (
        out["input"] + out["output"] + out["reasoning"])
    out["key"] = last.get("key")
    out["since"] = last.get("start")
    out["period"] = last.get("key")
    out["period_start"] = last.get("start")
    out["period_end"] = last.get("end")
    out["closed_at"] = last.get("closed_at")
    out["available"] = True
    life = {k: int(d.get(k, 0) or 0) for k in _COUNTERS}
    life["total_tokens"] = life["input"] + life["output"] + life["reasoning"]
    life["since"] = d.get("since")
    out["lifetime"] = life
    return out


if __name__ == "__main__":
    s = summary()
    print("本期(%s 起，名义 %s): %d 次调用 / %d tokens"
          % (s["since"], s["period_start"], s["calls"], s["total_tokens"]))
    for m, v in sorted(s["by_model"].items(), key=lambda x: -x[1]["calls"]):
        print("  %-34s %6d次 %10din / %10dout"
              % (m, v["calls"], v["input"], v["output"]))
    L = s["lifetime"]
    print("累计(自 %s): %d 次调用 / %d tokens"
          % (L["since"], L["calls"], L["total_tokens"]))
