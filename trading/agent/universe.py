"""标的宇宙（universe）唯一真源。纯标准库实现，无第三方依赖。

建立 2026-09-18，依据用户目标轮次指令：把交易对从硬编码单标的放开到
Binance USDT-M 成交量前 10。施工分期与真锁清单见 `docs/施工总纲_2026-09-18.md`。

本模块只回答两件事：
  ① **现在允许搜索/持有哪些标的**（`active_symbols` / `legal_symbols`）；
  ② **如何把一个"结构 spec"展开成带标的的 spec**（`retarget` / `expand`）。
它不抓数据、不回测、不写任何状态。

---------------------------------------------------------------- 两种模式
`config.UNIVERSE_MODE`：

| 值 | 含义 | 当前值 |
|---|---|---|
| `FIXED` | 固定名单 `config.UNIVERSE_FIXED` | `["BTCUSDT"]`（**与放开前行为完全一致**） |
| `PIT` | point-in-time 点时宇宙，读 `state/universe_schedule.json` | 未启用 |

---------------------------------------------------------------- 为什么是 PIT
**不能**用"今日成交量前 10 名单"去回测过去 5 年：选样用到了锁定段（OOS）**末端**的信息
（今天哪些币火，部分正是因为它们在这段历史里涨得好），属前视/选择偏差 ——
恰是 `audit_lookahead` 仪器要查的那一类，且会让 `backtest_lib.py:35` 的
「锁定段从未进入 search 视野」不变量**静默失效**。

PIT：每个再平衡日只用 **<= 该日** 的数据排名。用户要求的"成交量前 10"在 PIT 下
**原义成立**（每个再平衡日的前 10），只是不拿单日快照冻结 5 年。

----------------------------------------------- 前视不变量（机器可检）
schedule 的**每个桶**必须携带 `as_of`（排名所用数据的截止日），且满足
    **`as_of <= t0`**（t0 = 该桶生效日）
违反即 `UniverseError`。这条不变量由 `validate_schedule()` 强制，
并由 `tests/test_universe.py` 用正/反双控锁定（能拒绝构造出的前视 schedule）。

-------------------------------------------------------------- 失败即响亮
PIT 模式下 schedule 缺失/损坏/违反不变量/时间落在覆盖范围之外，一律 `UniverseError`；
**绝不静默退回单标的**。理由是本仓反复出现的"静默腐烂"病：静默退化会把搜索空间
悄悄塌缩回 1 个标的，而外表完全正常 —— 那正是本次要修的缺陷类型本身。
"""
import json
import os
from datetime import datetime, timedelta, timezone

import config
import relax_ladder as _relax

MODE_FIXED = "FIXED"
MODE_PIT = "PIT"

_DEFAULT_FIXED = ["BTCUSDT"]

# 周期时长，仅用于排程的强前视检查（见 validate_schedule）。纯数据换算，无 I/O。
_TF_DELTA = {
    "1m": timedelta(minutes=1), "5m": timedelta(minutes=5),
    "15m": timedelta(minutes=15), "1h": timedelta(hours=1),
    "4h": timedelta(hours=4), "1d": timedelta(days=1),
}


class UniverseError(Exception):
    """宇宙配置错误。响亮失败，绝不静默退化。"""


# ---------------------------------------------------------------- 时间戳

def parse_ts(value):
    """把 ISO 时间戳（允许尾 Z / 无时区 / datetime）解析为 aware UTC datetime。"""
    if isinstance(value, datetime):
        d = value
    else:
        t = str(value or "").strip()
        if not t:
            raise UniverseError("时间戳为空")
        if t.endswith("Z"):
            t = t[:-1] + "+00:00"
        try:
            d = datetime.fromisoformat(t)
        except ValueError as exc:
            raise UniverseError("时间戳无法解析: %r" % (value,)) from exc
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def now_utc():
    return datetime.now(timezone.utc)


def _norm(sym):
    return str(sym or "").strip().upper()


# ---------------------------------------------------------------- 配置读取

def mode():
    return str(getattr(config, "UNIVERSE_MODE", MODE_FIXED) or MODE_FIXED).strip().upper()


def fixed_list():
    raw = getattr(config, "UNIVERSE_FIXED", _DEFAULT_FIXED) or []
    out = []
    for s in raw:
        n = _norm(s)
        if n and n not in out:
            out.append(n)
    return out


def n_target():
    """期望的标的数（`universe` 的"想要几个"）。

    D-129（P0-2 第 1 级）：改读 `relax_ladder.effective("universe_n")` —— level=0
    逐值等于 `config.UNIVERSE_N`；第 1 级想要 20，但**条件不足时 effective 会
    返回基线 10**（`relax_ladder.degraded`），故此处不需要第二套降级逻辑。

    ⚠️ **本函数的消费方不是 `select_for_cycle`**（`select_for_cycle` 走
    `active_symbols()` 的 PIT 桶，桶内标的数由排程固化 —— 这正是 P0-2 指出的
    "绑错消费函数"）。唯一活消费方是 `universe_regen._regenerate(--n n_target())`
    ⇒ 本级要真正生效，须等下一次排程重生成（月粒度，`main.py` 每轮
    `ensure_coverage()` 自检）。**这就是第 1 级是"条件级"的物理原因。**
    """
    try:
        return max(1, int(_relax.effective("universe_n")))
    except (TypeError, ValueError):
        return 10


def desired_n_target():
    """阶梯当前目标标的数（忽略 degraded 回退，供排程重生成器打破 lv1 死锁）。"""
    try:
        st = _relax.load_state()
        level = int(st.get("level") or 0)
        if st.get("corrupt") or level <= 0:
            return max(1, int(_relax._baseline("universe_n")))
        return max(1, int(_relax._level_value(level, "universe_n")))
    except Exception as exc:  # noqa: BLE001
        import logging
        logging.getLogger("universe").warning(
            "[UNIVERSE-DESIRED-N-FALLBACK] 读取阶梯目标失败(%s: %s)，回退 n_target()",
            type(exc).__name__, exc)
        return n_target()


def schedule_path():
    p = getattr(config, "UNIVERSE_SCHEDULE", None)
    if p:
        return str(p)
    return str(config.D_STATE / "universe_schedule.json")


# ---------------------------------------------------------------- schedule

_CACHE = {"key": None, "data": None}


def reload():
    """清空 schedule 缓存。测试与 schedule 重生成后调用。"""
    _CACHE["key"] = None
    _CACHE["data"] = None


def validate_schedule(raw, origin="<memory>"):
    """校验 schedule 结构 + 前视不变量。返回规范化后的 schedule（含内部 `_t0`/`_t1`）。

    校验项（任一项失败即 UniverseError，一次报全部违规）：
      1. 顶层是 dict 且 `buckets` 是非空 list；
      2. 每桶有 t0 / t1 / symbols（非空 list）/ as_of；
      3. t1 > t0；桶按 t0 升序且**互不重叠**（t0[i] >= t1[i-1]）；
      4. **前视不变量：as_of <= t0**；
      5. symbols 已规范化，桶内无重复；
      6. **强前视不变量（2026-09-18 U3，对侧回信 #1 ③ 裁定的 (b) 层）**：
         排程顶层带 `tf` 时，每桶的 `max_bar_ts`（排名**实际用到的**最后一根 bar）
         必须满足 `max_bar_ts + tf <= t0`。
         为什么需要：`as_of` 是**生成器自声明的字段**，检查 4 挡得住"日期写错"，
         挡不住"声明 as_of=t0 却读了 t0 之后的 bar"（pit_universe_probe.py 反例 2 实证）。
         本检查只用排程自带的纯数据，**不读行情**——分层不破坏；真正的独立验证在 (c) 层
         （tests/test_universe_schedule.py 从 CSV 重算 max_bar_ts 比对）。
    """
    bad = []
    if not isinstance(raw, dict):
        raise UniverseError("schedule 顶层必须是 dict（%s 读到 %s）" % (origin, type(raw).__name__))
    buckets = raw.get("buckets")
    if not isinstance(buckets, list) or not buckets:
        raise UniverseError("schedule.buckets 必须是非空 list（%s）" % origin)

    # ---- (b) 层：强前视检查的周期时长（来自排程自带的 tf 字段）
    tf_name = str(raw.get("tf") or "").strip()
    tf_delta = None
    if tf_name:
        tf_delta = _TF_DELTA.get(tf_name)
        if tf_delta is None:
            bad.append("未知周期 %r（应为 %s 之一）" % (tf_name, sorted(_TF_DELTA)))

    out = []
    for i, b in enumerate(buckets):
        tag = "%s 第 %d 桶" % (origin, i)
        if not isinstance(b, dict):
            bad.append("%s 不是 dict" % tag)
            continue
        try:
            t0 = parse_ts(b.get("t0"))
            t1 = parse_ts(b.get("t1"))
            as_of = parse_ts(b.get("as_of"))
        except UniverseError as exc:
            bad.append("%s 时间字段错误: %s" % (tag, exc))
            continue
        if t1 <= t0:
            bad.append("%s 时间区间非法: t1(%s) <= t0(%s)" % (tag, t1.isoformat(), t0.isoformat()))
        # ★前视不变量（弱判据，廉价第一道闸 —— 保留）
        if as_of > t0:
            bad.append(
                "%s 前视违规: as_of(%s) > t0(%s) —— 排名用到了该桶生效之后的数据"
                % (tag, as_of.isoformat(), t0.isoformat())
            )
        # ★强前视不变量（(b) 层）：max_bar_ts 是排名实际用到的最后一根 bar
        # ⚠ 2026-09-18 M1：tf 存在时 max_bar_ts **必填**。原写法
        #   `if tf_delta is not None and b.get("max_bar_ts")`
        #   在字段缺失/null 时**静默跳过整条强检查**（实测：max_bar_ts=null ⇒ PASS），
        #   强前视闸门形同虚设。故缺失/空值一律记为违规，绝不放行。
        if tf_delta is not None:
            raw_mbt = b.get("max_bar_ts")
            if raw_mbt is None or not str(raw_mbt).strip():
                bad.append(
                    "%s 强前视检查缺字段: 排程带 tf=%s 时 max_bar_ts 必填"
                    "（缺失/空即拒绝，不能静默跳过强检查）" % (tag, tf_name)
                )
            else:
                try:
                    mbt = parse_ts(raw_mbt)
                except UniverseError as exc:
                    bad.append("%s max_bar_ts 错误: %s" % (tag, exc))
                else:
                    if mbt + tf_delta > t0:
                        bad.append(
                            "%s 强前视违规: max_bar_ts(%s)+%s > t0(%s) —— 排名用到了未收盘的 bar"
                            % (tag, mbt.isoformat(), tf_name, t0.isoformat())
                        )
        syms = []
        for s in (b.get("symbols") or []):
            n = _norm(s)
            if n and n not in syms:
                syms.append(n)
        if not syms:
            bad.append("%s symbols 为空" % tag)
        out.append({"t0": t0.isoformat(), "t1": t1.isoformat(), "as_of": as_of.isoformat(),
                    "max_bar_ts": b.get("max_bar_ts"),
                    "symbols": syms, "rank": b.get("rank") or [], "_t0": t0, "_t1": t1})

    # 重叠检查（2026-09-18 M1 可选项：原在 `if not bad:` 内 ⇒ 一旦桶内已有别的违规，
    # 重叠就被掩盖，一次只报一类错。移到外面，一次报全部。out 只含解析成功的桶。）
    out.sort(key=lambda x: x["_t0"])
    for i in range(1, len(out)):
        if out[i]["_t0"] < out[i - 1]["_t1"]:
            bad.append(
                "桶 %d 与桶 %d 重叠: t0(%s) < 前桶 t1(%s)"
                % (i, i - 1, out[i]["_t0"].isoformat(), out[i - 1]["_t1"].isoformat())
            )
    if bad:
        raise UniverseError("schedule 校验失败（%s）:\n  - %s" % (origin, "\n  - ".join(bad)))

    norm = dict(raw)
    norm["buckets"] = out
    return norm


def load_schedule(force=False):
    """读取并校验 schedule。缺失/损坏 → UniverseError（不静默退化）。"""
    path = schedule_path()
    try:
        st = os.stat(path)
        key = (path, st.st_mtime_ns, st.st_size)
    except OSError as exc:
        raise UniverseError(
            "PIT 模式需要宇宙排程文件，但读不到: %s (%s)。"
            "生成方式见 scripts/ 的宇宙生成器；拒绝静默退回单标的。" % (path, exc)
        ) from exc

    if not force and _CACHE["key"] == key and _CACHE["data"] is not None:
        return _CACHE["data"]

    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError) as exc:
        raise UniverseError("schedule 读取/解析失败: %s (%s)" % (path, exc)) from exc

    data = validate_schedule(raw, origin=path)
    _CACHE["key"] = key
    _CACHE["data"] = data
    return data


def bucket_at(at=None, sched=None):
    """取 `at`（默认现在）所在的桶。落在覆盖范围外 → UniverseError。"""
    s = sched if sched is not None else load_schedule()
    t = parse_ts(at) if at is not None else now_utc()
    buckets = s["buckets"]
    chosen = None
    for b in buckets:
        if b["_t0"] <= t:
            chosen = b
        else:
            break
    if chosen is None:
        raise UniverseError(
            "时刻 %s 早于首个宇宙桶 (%s)，无可用的点宇宙"
            % (t.isoformat(), buckets[0]["_t0"].isoformat())
        )
    if t >= chosen["_t1"]:
        raise UniverseError(
            "时刻 %s 超出宇宙排程覆盖范围（末桶到 %s）—— 排程已过期，必须重新生成；"
            "拒绝沿用过期宇宙静默运行" % (t.isoformat(), chosen["_t1"].isoformat())
        )
    return chosen


# ---------------------------------------------------------------- 对外接口

def active_symbols(at=None):
    """`at` 时刻允许**搜索**的标的（点时桶）。`at=None` = 现在。

    FIXED 模式下与时间无关，返回 `config.UNIVERSE_FIXED`。
    """
    if mode() == MODE_PIT:
        return list(bucket_at(at)["symbols"])
    return fixed_list()


def legal_symbols():
    """**允许存在**的标的并集（与时间无关）。用于准入/清理判据。

    与 `active_symbols` 的区别很重要：
      · 准入/清理问的是"这个标的是否在宇宙内过" → `legal_symbols()`（并集）；
      · 搜索问的是"此刻该搜哪些" → `active_symbols(at)`（点时桶）。
    混用会让历史桶里的标的在清理时被误杀。
    """
    if mode() == MODE_PIT:
        out = []
        for b in load_schedule()["buckets"]:
            for s in b["symbols"]:
                if s not in out:
                    out.append(s)
        return out
    return fixed_list()


def primary_symbol(at=None):
    """默认标的。用于大量 `spec.get("symbol", <默认>)` 的向后兼容点。

    宇宙为空时**抛错**，不用 BTCUSDT 兜底 —— 兜底会把"配置坏了"伪装成"正常单标的"。
    """
    syms = active_symbols(at)
    if not syms:
        raise UniverseError("宇宙为空：拒绝用 BTCUSDT 兜底（那会把配置错误伪装成正常运行）")
    return syms[0]


def retarget(spec, symbol):
    """返回 `spec` 的浅拷贝并把 `symbol` 换成给定值。**不修改入参**。"""
    if not isinstance(spec, dict):
        raise UniverseError("spec 必须是 dict，实际是 %s" % type(spec).__name__)
    out = dict(spec)
    out["symbol"] = _norm(symbol)
    return out


def expand(spec, at=None, symbols=None):
    """把一个"结构 spec"展开成带标的的 spec 列表。

    这是放开交易对的核心动作：生成面（LLM / 模板）**只提结构**，标的维度由本函数赋值
    ⇒ `agent/llm.py` 里"严格限定单标的 BTCUSDT"的提示词退化为"生成结构时的示例上下文"，
    不构成阻断，**绝对红线 llm.py 零改动**（见施工总纲 §3.3）。

    返回列表的第一个元素是 `primary_symbol()` 的展开结果，便于调用点用 `[0]` 取默认，
    与放开前行为一致。
    """
    syms = list(symbols) if symbols is not None else active_symbols(at)
    if not syms:
        raise UniverseError("expand(): 宇宙为空，拒绝产出 0 条候选")
    return [retarget(spec, s) for s in syms]


def n_cycle_budget():
    """每轮最多搜几个标的。0（默认）= 全量，即放开前行为。

    D-129（P0-2 第 3 级）：唯一真源从 `config.UNIVERSE_CYCLE_BUDGET` 改为
    `relax_ladder.effective("universe_cycle_budget")` —— level=0 时**逐值等于**
    config（同一函数在 `relax_ladder._baseline()` 里读 config，不复制字面量；
    且每次现读，`mock.patch.object(config, ...)` 仍然生效）。
    第 3 级的语义就是"每轮多搜标的"，故放宽必须落在**这个函数**上：
    `select_for_cycle` 只按它切子集。
    """
    try:
        return max(0, int(_relax.effective("universe_cycle_budget")))
    except (TypeError, ValueError):
        return 0


def select_for_cycle(cycle, at=None, budget=None):
    """按轮次把宇宙切成**常量大小**的子集（成本护栏）。

    为什么必须有这个护栏（生产实测 2026-09-18）：
      单标的单轮墙钟 = **531~606 s**（cycle 1908/1909/1910）；
      `config.UPTIME_LIMIT_MIN = 110`，`main.py:241` 在存活超 110 min 时**主动回收进程**。
      ⇒ 线性放到 10 标的约 **90~100 min/轮**，逼近进程存活上限，轮次会在中途被打断。

    所以放开交易对**不能**做成"每轮铺满 10 个标的"，而应做成
    **每个轮次只搜一个轮转子集，靠多轮累积出横截面** —— 这恰好也符合 R8 实测的
    功效需求（A 项最低档需 20 次/年尾部事件，需 5~8 个标的**累积**，而非单轮并发）。

    轮转是**无状态确定性**的：`start = (cycle * budget) % n`。
      · 同一 `(cycle, at)` 给定同一子集（可复现、可回放）；
      · ⚠ **`at=None` 时内部取 `now_utc()`，而排程桶是月粒度**
        （`state/universe_schedule.json` 实测 59 桶）⇒ **同一个 cycle 在不同月份
        可能给不同子集**。要跨时回放必须显式传 `at`（D-055 门控即靠侧车固化，
        不再依赖此处的时间不确定性，见 `nodes/strategy._write_auth_sidecar`）；
      · 连续 `ceil(n/budget)` 轮必然覆盖全部标的；
      · 长期每个标的被选中次数之差 ≤ 1（均衡）。

    返回的第一项是**本轮首选**标的。
    ⚠ 与 `primary_symbol()` **不是一回事**，不可互换：
      · `primary_symbol()` = `active_symbols()[0]`，**稳定不随轮次变** —— 用于
        `spec.get("symbol", X)` 这类兜底点，兜底必须是确定值；
      · `select_for_cycle(c)[0]` = **本轮**首选，随轮次轮转。
    """
    syms = active_symbols(at)
    if not syms:
        raise UniverseError("select_for_cycle(): 宇宙为空")
    n = len(syms)
    b = n_cycle_budget() if budget is None else int(budget)
    # ⚠ 0 = 全量（默认，放开前行为）。此处**必须**先判 0 —— 直接 max(1, min(b, n))
    # 会把 0 夹成 1，在 N=10 时静默只搜 1 个标的。该缺陷由
    # tests/test_universe.py::test_20 当场抓出（FIXED 下 n=1 恰好掩盖）。
    if b <= 0:
        b = n
    b = max(1, min(b, n))
    c = int(cycle)
    start = (c * b) % n
    picked = [syms[(start + i) % n] for i in range(b)]
    # D-157：按可得历史年数分档（SEARCH_HISTORY_WEIGHT_MODE 默认 off ⇒ 原样返回）。
    try:
        import history_weight as _hw
    except Exception:  # noqa: BLE001  模块缺失 fail-open
        return picked
    return _hw.filter_for_cycle(c, picked)


def describe(at=None):
    """审计用快照：当前模式、标的、来源。写日志/报告时用，不参与判定。"""
    m = mode()
    if m == MODE_PIT:
        s = load_schedule()
        syms = active_symbols(at)
        return {"mode": m, "n": len(syms), "symbols": syms,
                "buckets": len(s["buckets"]), "schedule": schedule_path(),
                "generated_at": s.get("generated_at"), "source": s.get("source"),
                "n_target": n_target()}
    syms = fixed_list()
    return {"mode": m, "n": len(syms), "symbols": syms, "schedule": None, "n_target": n_target()}
