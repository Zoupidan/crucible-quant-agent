# -*- coding: utf-8 -*-
"""CEO 层自适应放宽阶梯（relax ladder）：挖不到就自己放宽，再挖不到继续放宽。

背景（为什么需要它）
--------------------
6 条调参路径 + 3 个机制假设，**9 次检验全部失败**，`validated_count=0`。
系统此前只有「刹车」（`ceo_controls` 的 pause / retire 名单、风控规则覆盖），
**没有「油门」**（放宽阈值 / 扩大搜索面）。用户指令：
「挖不到就放开，再挖不到继续放开，这是 CEO 层的工作」。

为什么是**新文件**而不是扩展既有模块（AGENTS.md §1.3）
------------------------------------------------------
- `ceo_controls.py`：只有「暂停/退役名单 + 风控规则覆盖」，`append_order` 是命令队列，
  **不含阈值调整**；且它是 20 禁区之一，改它要走 `guard.grant()`。
- `board_request.py`：只做「申请/批准」登记，**不改任何阈值**（其 docstring 自陈
  "pending 不改任何东西"）。本模块只**读**它的 `is_approved("LADDER_5")`。
- `objective_floor.py`：只定义三条底线的**值**，是只读真源。本模块 import 它并在
  每一级断言三条底线未变（这是本模块最重要的不变量）。
- `trials_ledger.py`：只提供台账聚合（`aggregate()` 的 `winsor_hi` = 保留样本 p99），
  本模块**读它**取"入场前历史 p99"，不自己再算一遍分位数（D-071：判据一份实现）。
- 结论：全仓无「阈值放宽 + 状态机 + 回退」这一能力，**扩展任何一个既有模块都要动禁区文件**，
  故新建。既有能力一律复用，不自造第二套：底线值 ← `objective_floor`，
  审批 ← `board_request`，台账聚合 ← `trials_ledger.aggregate()`。

三条不可放宽的底线（董事会指令，最高优先级）
--------------------------------------------
「非对称盈亏比 + 高换手 + 周内持仓，这是底线，要改让 CEO 自己发通知给我
  向董事会申请并给出理由」

- F1 非对称盈亏比：`payoff_ratio >= 2.0`
- F2 高换手：`turnover_yr >= 300`
- F3 周内持仓：平均持仓 <= 7 天

**任何一级阶梯都不许碰这三条。** 真源是 `objective_floor.FLOORS`（本模块不复制数字），
`assert_floors_intact()` 在**每次** `effective()` / `advance()` 时逐条比对 import 时刻的
快照，任何漂移立刻 `FloorViolation`（fail-loud，不静默降级）。

阶梯（`LEVEL_DELTAS`，**0..6 共 7 级**，D-129 重定义）
------------------------------------------------------
| 级 | 类型 | 动作 |
|----|------|------|
| 0 | 基线 | 现状 `config.VALIDATE_RULE`，**行为逐项不变** |
| 1 | 扩搜索 | `universe_n` 10 → 20（**条件级**：排程桶/行情不足 ⇒ `degraded` 显式不可用，见下）|
| 2 | 放宽 | `inner_n_floor` 30 → 20 |
| 3 | 扩搜索 | `universe_cycle_budget` ×2（每轮多搜标的；`select_for_cycle` 消费）|
| 4 | 放宽 | `min_expectancy_r` 0.20 → 0.15 |
| 5 | 🔴 董事会 | DSR 门槛 → **入场前历史 p99 固定分位**（须 `board_request.is_approved("LADDER_5")`）|
| 6 | ⛔ 终态 | 报「当前搜索空间无解」，停止放宽 |

D-129 删掉的两级（**不是实现细节，是裁定**）
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
- 旧 6 级「压力费 9.0 → 6.0 bps/边」**已删除**：违反宪法铁律 4（O-004 成本安全轨是
  **唯一绝对底线**，不算筛选门槛）。`stress_fee_kwargs()` 现在**在任何 level 下**都返回
  `backtest_lib.cost_sensitivity` 的默认值 `{'fee_mult': 2.5, 'slip_bps': 5.0}`
  （= 1.6×2.5+5.0 = 9.0 bps/边），**不再有任何级别的放宽语义**。
- 旧 3 级「家族 3 → 5」与旧 5 级「加 15m」**已删除**：`n_families` / `template_families`
  两个 effective 键**没有实现**（`config.TEMPLATES` 是 3 个已禁用的旧单因子模板，
  真正的活族在 `factor_combo.MULTIFACTOR_TEMPLATES` 且 Level 0 就已全开）；
  `CRYPTO_TFS` 早已含 15m ⇒ 那一级恒为 noop。**删键不删能力**：`evolve.py:522`
  已恢复成 `for t in config.TEMPLATES:`（level 0 行为回到 D-128 之前）。

条件级（第 1 级）与 `degraded` —— 「不得静默当已生效」
-----------------------------------------------------
`universe_n=20` 能不能真生效，取决于**两个外部条件**：
  ① 排程桶（PIT `state/universe_schedule.json` 当前桶的 `symbols` 数，或 FIXED 名单）；
  ② 行情预热（`data/crypto_perp/{tf}/{symbol}.csv` 是否就位）。
`advance()` 推进到第 1 级前会做一次**只读探测**（`_probe_universe_capacity`）；
不足则：
  · `log.warning` 明确点名缺哪个条件（不是一句"降级了"）；
  · 状态文件写 `degraded["1"] = {reason, detail, cycle, at}`；
  · `effective("universe_n")` **仍返回基线 10**（**绝不让"想要 20"冒充"已经是 20"**）。
级本身照常推进（记录为已用掉的放宽级），不会被这个条件永久卡住。
`recheck_degraded()` 每轮重探：条件恢复（预取补齐/排程扩到 20）即撤销标记并告警留痕。

⚠️ 本级的"扩"走既有通道，本模块**不新造扩容实现**：
`universe.n_target()` 是 `universe_regen._regenerate(--n n_target())` 的输入 ⇒ 下一次
排程重生成（`main.py:218` 的 `ensure_coverage()`，月粒度）自动产出 20 标的的桶。
本模块**不在每轮收敛点重生成排程**：那是会写 `state/`、要拉日线数据的月粒度操作，
塞进 cycle 收敛点既拖慢主循环又绕开排程的前视校验。

状态机
------
- **触发**：连续 `MIN_STALL_ROUNDS=50` 轮 `validated_count` 不增且 `promoted=0`
- **节流**：每次真放宽后至少观察 `MIN_OBSERVE_ROUNDS=30` 轮
  （`advance()` **不清零** `stall_streak` —— 放宽不改变"生成侧仍无产出"这个事实；
  若清零，则下次触发又要点满 50 轮，50>30 会让 30 轮节流**结构性永不生效**）
- **回退**：一旦 `promoted>0` ⇒ 回退一级并**锁定**（`locked=True`，不再自动推进）
- **终态**：第 5 级（自动推进上限）观察满 30 轮仍无产出 ⇒ 第 6 级终态，
  报「当前搜索空间无解」（`should_mark_exhausted` / `mark_exhausted`）

写端（P0-1）—— 本模块**必须被每轮调用**，否则整条阶梯运行时 100% 空转
--------------------------------------------------------------------
`tick(cycle, validated_count, promoted=None)` 是唯一的驱动入口，内部顺序固定：

    load_state → recheck_degraded → observe → should_rollback/rollback
              → should_advance/advance（或 should_mark_exhausted/mark_exhausted）
              → [level>=5] 抓入场前 p99 快照 → save_state

调用点在 `agent/graph.py::step()` 的 **evolve 节点返回之后**（每轮 cycle 收敛点）。
**不要挂 `ceo_review.py`**：它是每日一次（`last_ceo_review_date` 同日直接跳过），
"连续 50 轮"会变成「连续 50 天」一级 —— 那是 D-115「装了但没上膛」的同型失效。

`observe` 为什么存在（对给定 API 的微调，理由）
----------------------------------------------
任务给的 5 个函数里 `should_advance(state, stats)` 是**谓词**。若让它在内部累加
`stall_streak`，谓词就有副作用、重复调用会把 50 轮计成 100 轮。故把"记一轮观测"
拆成显式的 `observe()`，`should_advance` 保持纯函数。**代价已认**：调用方必须每轮调用
`tick()`；漏调 ⇒ `stall_streak` 恒 0 ⇒ **永不推进**（fail-closed 方向，不会误放宽）。

第 5 级的 DSR 分位（P1-2：修掉"max + 1σ"的棘轮自锁）
------------------------------------------------------
旧算式是 `aggregate().max + sd_robust`，而 `trials_ledger.record_results` 在候选
**进入终审门之前**就把它的 Sharpe 写进台账 ⇒ 门槛会跳到「候选自己的值 + 1σ」，
候选把自己挡在门外（自锁）。现在的算术是：
  · **固定分位** `p99`（不是 max，不是 max+σ）；
  · 取值来自 `dsr_p99_snapshot` —— 在**上一轮收敛点**抓的台账快照
    ⇒ **入场前历史**（当前候选与其同轮兄弟都不在里面）；
  · 快照缺失或保留样本 < `_DSR_P99_MIN_SAMPLE` ⇒ `available=False` ⇒
    `dsr_pass` **fail-closed 否决**（"测不到"绝不等于"门槛消失"）；
  · 无 `board_request.is_approved("LADDER_5")` ⇒ `dsr_pass` 行为**与 level 0 逐项相同**
    （回到 `dsr_pvalue <= 0.05`），第 5 级不许自己动 DSR 门槛。

消费方接线（`CONSUMPTION_POINTS`）
----------------------------------
各消费点属于**其它卡的写域**（第 2/4/5 级在 `evolve_gate.py`，是 D-129-B 的活），
本模块只登记逐字锚点与"为什么这个点等价于该级语义"。
`tests/test_relax_ladder.py` 与 `tests/test_d129_ladder_wiring.py` 对**本卡写域内**的点
（`universe.n_target` / `universe.n_cycle_budget`）逐字断言；对 B 卡的点用**关键词**
断言（防"接线悄悄消失"，又不会因 B 卡正常的文本改动假红）。
"""

from __future__ import annotations

import json
import logging
import os
import time
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger("relax_ladder")

import config
from config import (COST_STRESS_MULT, CRYPTO_TFS, FEE_BPS, SLIP_STRESS_BPS,
                    UNIVERSE_N, VALIDATE_RULE)

# 第一方依赖一律**裸导入**（与 agent/ 内其他模块同约定）：
# 生产与测试都由调用方把 `agent/` 放进 sys.path；
# 不用 `from agent import ...` 兜底 —— 那会被 test_no_third_party_imports
# 判成非标准依赖（2026-11-02 实测，本文件 :109 被点名）。
import board_request as _board

import objective_floor as _floor

# ---------------------------------------------------------------- 常量（机制旋钮）

#: 触发阈值：连续多少轮 `validated_count` 不增且 `promoted=0` 才允许放宽一级。
MIN_STALL_ROUNDS = 50

#: 节流：每次**真放宽**之后至少观察多少轮。
MIN_OBSERVE_ROUNDS = 30

#: D-132c（2026-11-03）：**放宽类**级别必须先取得董事会批准，不得自动降门禁。
#: 实测教训：11:57~18:44 六小时里阶梯自动从 0 推到 4（其中 2 级是放宽：
#: inner_n 30→20、E 门 0.20→0.15），161 轮停滞里换来 0 个晋升，且 audit.json
#: 一条记录都没有。现在：扩搜索类（1/3）保持自动；放宽类（2/4/5）需 board_request。
LADDER_ITEMS = {2: "LADDER_2", 4: "LADDER_4", 5: "LADDER_5"}

#: 阶梯事件落账目标（与 evolve_pop 同一本审计台账；测试可替换路径）。
AUDIT_FILE = config.D_EVOLUTION / "audit.json"

#: 自动推进上限（第 5 级）。到 5 级后不再自动放宽，第 6 级是终态。
MAX_AUTO_LEVEL = 5

#: 终态级：报「当前搜索空间无解」。
TERMINAL_LEVEL = 6

#: 第 5 级需要的董事会批准条目（`board_request.is_approved()` 的 item 名）。
LADDER_5_ITEM = "LADDER_5"

#: history 环形上限（防状态文件无界增长）。
_MAX_HISTORY = 200

#: `inner_n` 地板基线。与 `evolve_gate.REGIME_MIN_INNER_N` / `regime_eval.MIN_INNER_N`
#: 逐字相同（都是 30），由 `tests/test_relax_ladder.py` 的漂移判据锁死 ——
#: 本模块**不能** import 它们：`evolve_gate` 将来要 import 本模块（接线），
#: 反向 import 会成环。故用"声明 + 测试锁"代替 import。
_INNER_N_FLOOR_BASE = 30

#: DSR 门禁的 p 值门槛基线。与终审门的 `dsr_pvalue > 0.05` 逐字相同，
#: 同样由测试的源码文本判据锁死（不 import，理由同上）。
_DSR_PVALUE_BASE = 0.05

#: 第 5 级 p99 分位所需的最小保留样本数。**读 config 的单一口径**
#: `DSR_LEDGER_MIN_SAMPLE`（200，与 `trials_ledger` 测量 DSR 输入时同值）——
#: 不另立数字（D-071）；样本更少时分位数不可信 ⇒ fail-closed 否决。
_DSR_P99_MIN_SAMPLE = int(getattr(config, "DSR_LEDGER_MIN_SAMPLE", 200) or 200)

#: 唯一会 `degraded` 的级（扩标的依赖「排程桶 + 行情预热」两个外部条件）。
_DEGRADED_LEVEL = 1

#: 三条底线的字段名 —— 阶梯的 delta **永不允许**出现这些键（静态自检 + 逐级断言）。
_FLOOR_FIELDS = ("payoff_ratio", "turnover_yr", "hold_days")

#: delta 键名 → 对外 effective 键名（第 3 级用乘子，避免把"×2"写成常量）。
_DELTA_KEY_ALIAS = {"universe_cycle_budget_mult": "universe_cycle_budget"}

#: import 时刻的底线快照。任何后续漂移 = 董事会指令被绕过 ⇒ `FloorViolation`。
_FLOOR_SNAPSHOT = dict(_floor.floor_values())


class FloorViolation(RuntimeError):
    """三条底线被改动 / 阶梯试图触碰底线。**fail-loud，绝不静默降级。**"""


class LadderRefused(RuntimeError):
    """状态机拒绝该动作（损坏状态 / 已锁定 / 未批准 / 已到上限）。"""


# ---------------------------------------------------------------- 阶梯定义

#: 每一级**新增**的 delta（累积生效：level=4 ⇒ 1+2+3+4 的 delta 全部生效）。
LEVEL_DELTAS: Dict[int, Dict[str, Any]] = {
    0: {},
    1: {"universe_n": 20},                          # 🟢 扩搜索：标的 10 → 20（条件级）
    2: {"inner_n_floor": 20},                       # 🟡 放宽：inner_n 地板 30 → 20
    3: {"universe_cycle_budget_mult": 2},           # 🟢 扩搜索：每轮预算 ×2
    4: {"min_expectancy_r": 0.15},                  # 🟡 放宽：E 门 0.20 → 0.15
    5: {"dsr_mode": "hist_pre_entry_p99"},          # 🔴 董事会批准后才可推进
    6: {},                                          # ⛔ 终态（不产生任何 delta）
}

#: 各级类型（写进 history，供审计与日报区分"扩搜索"和"放宽"）。
LEVEL_KIND = {
    0: "baseline", 1: "expand", 2: "relax", 3: "expand",
    4: "relax", 5: "board_approved", 6: "terminal",
}

#: 各级的人类可读动作（写进 history 与日志）。
LEVEL_ACTION = {
    0: "基线：现状 config.VALIDATE_RULE",
    1: "扩搜索：universe 10 → 20 标的（排程桶+行情不足则 degraded）",
    2: "放宽：inner_n 地板 30 → 20",
    3: "扩搜索：universe_cycle_budget ×2（每轮多搜标的）",
    4: "放宽：min_expectancy_r 0.20 → 0.15",
    5: "需董事会批准：DSR 门槛 → 入场前历史 p99 固定分位",
    6: "终态：当前搜索空间无解",
}

# 静态自检：阶梯永不允许出现底线字段（否则就是绕过董事会）。
for _lv, _d in LEVEL_DELTAS.items():
    for _k in _d:
        if _k in _FLOOR_FIELDS or _k in _floor.FLOORS:
            raise FloorViolation(
                "第 %d 级的 delta 含底线字段 %r —— 阶梯不得触碰三条底线" % (_lv, _k))


# ---------------------------------------------------------------- 路径与状态

def state_path() -> str:
    """状态文件路径：`evolution/relax_state.json`（可用 env 覆盖，测试用）。

    覆盖变量 `RELAX_STATE_PATH` 是**为测试隔离**而设：测试若写进真实
    `evolution/`，会污染 C 类运行区并被闸门 15（零写入）当场打红。
    """
    p = os.environ.get("RELAX_STATE_PATH")
    if p:
        return p
    return str(config.D_EVOLUTION / "relax_state.json")


_CACHE: Dict[str, Any] = {"key": None, "state": None}


def clear_cache() -> None:
    """清空读缓存（测试用；生产不需要 —— 每次 `save_state` 自己会清）。"""
    _CACHE["key"] = None
    _CACHE["state"] = None


def _file_sig(p: str) -> Tuple[Any, ...]:
    try:
        st = os.stat(p)
        return (p, st.st_mtime_ns, st.st_size)
    except OSError:
        return (p, None, None)


def _empty_state(exists: bool, corrupt: bool = False) -> Dict[str, Any]:
    return {
        "level": 0,                 # 当前级别（0=基线）
        "since_cycle": None,        # 进入当前级的轮次
        "last_relax_cycle": None,   # 上次**真放宽**的轮次（节流基准）
        "last_cycle": None,         # 上次观测到的轮次
        "last_validated_count": None,
        "stall_streak": 0,          # 连续"零产出"轮数
        "locked": False,            # 回退后锁定：不再自动推进
        "terminal": False,          # 是否已到第 6 级终态
        "degraded": {},             # {"1": {reason, detail, cycle, at}} 条件级不可用证据
        "dsr_p99_snapshot": {},     # 第 5 级门槛：**入场前**台账 p99 快照
        "history": [],
        "updated_at": None,
        "exists": exists,
        "corrupt": corrupt,
        "path": state_path(),
    }


def _normalize(d: Dict[str, Any]) -> Dict[str, Any]:
    """把磁盘上的 dict 收敛成合法形状（**不猜测**，非法即按字段缺省值）。"""
    st = _empty_state(exists=True)
    try:
        lv = int(d.get("level", 0) or 0)
    except (TypeError, ValueError):
        lv = 0
    st["level"] = max(0, min(lv, TERMINAL_LEVEL))
    for k in ("since_cycle", "last_relax_cycle", "last_cycle", "last_validated_count"):
        v = d.get(k)
        try:
            st[k] = int(v) if v is not None else None
        except (TypeError, ValueError):
            st[k] = None
    for k in ("stall_streak",):
        try:
            st[k] = max(0, int(d.get(k, 0) or 0))
        except (TypeError, ValueError):
            st[k] = 0
    st["locked"] = bool(d.get("locked", False))
    st["terminal"] = bool(d.get("terminal", False))
    h = d.get("history")
    st["history"] = list(h) if isinstance(h, list) else []
    deg = d.get("degraded")
    st["degraded"] = ({str(k): dict(v) for k, v in deg.items() if isinstance(v, dict)}
                      if isinstance(deg, dict) else {})
    snap = d.get("dsr_p99_snapshot")
    st["dsr_p99_snapshot"] = dict(snap) if isinstance(snap, dict) else {}
    st["updated_at"] = d.get("updated_at")
    return st


def load_state() -> Dict[str, Any]:
    """读状态。**文件不存在 ⇒ level=0**；**损坏 ⇒ fail-closed 停在基线级**。

    fail-closed 的语义：读不出记录 ⇒ **不认任何放宽**（回到 config 原值），
    且 `corrupt=True` 会让 `should_advance` 一律 False、`save_state/advance` 拒绝
    覆盖（保留证据给人工处置）。**不把"读不到"当成"没有放宽过"就继续往前推**。
    """
    p = state_path()
    sig = _file_sig(p)
    if _CACHE["key"] == sig and _CACHE["state"] is not None:
        return dict(_CACHE["state"])

    try:
        with open(p, encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            raise ValueError("状态文件根节点不是 dict：%r" % type(raw).__name__)
        st = _normalize(raw)
    except FileNotFoundError:
        st = _empty_state(exists=False)
    except Exception as e:              # noqa: BLE001 - 损坏必须可见且 fail-closed
        log.warning("放宽阶梯状态不可解析（%s: %r）⇒ fail-closed：停在基线级 0，"
                    "不前进、不覆盖（证据保留）；需人工处置 %s",
                    type(e).__name__, e, p)
        st = _empty_state(exists=True, corrupt=True)
        st["error"] = "%s: %s" % (type(e).__name__, e)
    st["path"] = p
    _CACHE["key"] = sig
    _CACHE["state"] = dict(st)
    return st


def save_state(state: Dict[str, Any]) -> Dict[str, Any]:
    """原子写状态。**损坏状态拒绝覆盖**（保留证据）；**只有 `tick()` 调它**。"""
    st = dict(state)
    if st.get("corrupt"):
        raise LadderRefused(
            "状态文件损坏，拒绝覆盖（保留证据，需人工处置）：%s" % st.get("path"))
    p = state_path()
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    st["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    st.pop("exists", None)
    st.pop("corrupt", None)
    st.pop("path", None)
    st.pop("error", None)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    clear_cache()
    return st


# ---------------------------------------------------------------- 底线断言

def assert_floors_intact() -> Dict[str, Any]:
    """逐条断言三条底线与 import 时刻的快照一致。**任何漂移 ⇒ FloorViolation。**"""
    now = dict(_floor.floor_values())
    if now != _FLOOR_SNAPSHOT:
        raise FloorViolation(
            "三条底线的生效值发生了漂移（董事会指令，任何放宽阶梯都不得触及）：\n"
            "  快照 = %r\n  现在 = %r" % (_FLOOR_SNAPSHOT, now))
    # F1 必须仍等于 config 的赔率地板（防"改 config 绕过董事会"）
    try:
        cfg_f1 = float(VALIDATE_RULE["payoff_ratio_floor"])
    except (KeyError, TypeError, ValueError) as e:
        raise FloorViolation("config.VALIDATE_RULE['payoff_ratio_floor'] 不可读：%r" % (e,))
    if abs(cfg_f1 - float(now["F1"][2])) > 1e-12:
        raise FloorViolation(
            "config.payoff_ratio_floor=%.6g 与底线 F1=%.6g 不一致 —— "
            "F1 的唯一真源是 objective_floor，config 不得单方面改动"
            % (cfg_f1, float(now["F1"][2])))
    return now


# ---------------------------------------------------------------- 基线 / 生效值

def _cycle_budget_base() -> int:
    """`universe_cycle_budget` 的基线 = `config.UNIVERSE_CYCLE_BUDGET`（0=全量）。

    **每次调用现读 config**（不用 import 期快照）：该常量读 env，而
    `tests/test_universe.py` 会 `mock.patch.object(config, ...)` 改它 ⇒
    快照会把测试/运维的改档静默吃掉。
    """
    try:
        return max(0, int(getattr(config, "UNIVERSE_CYCLE_BUDGET", 0)))
    except (TypeError, ValueError):      # 声明：预算不可解析 ⇒ 0=全量（放宽前行为），不猜数字
        return 0


def _baseline(rule_key: str) -> Any:
    """level=0 时该键的**原值**。能从 config 读的一律读 config（不复制字面量）。"""
    if rule_key in VALIDATE_RULE:
        return VALIDATE_RULE[rule_key]
    if rule_key == "universe_n":
        return int(UNIVERSE_N)
    if rule_key == "inner_n_floor":
        return int(_INNER_N_FLOOR_BASE)
    if rule_key == "universe_cycle_budget":
        return _cycle_budget_base()
    if rule_key == "stress_fee_bps":
        return float(FEE_BPS) * float(COST_STRESS_MULT) + float(SLIP_STRESS_BPS)
    if rule_key == "dsr_pvalue_threshold":
        return float(_DSR_PVALUE_BASE)
    if rule_key == "dsr_mode":
        return "pvalue"
    raise KeyError("放宽阶梯不认识的规则键：%r（已知：%s）"
                   % (rule_key, ", ".join(sorted(_known_keys()))))


def _known_keys() -> List[str]:
    ks = set(VALIDATE_RULE) | {
        "universe_n", "inner_n_floor", "universe_cycle_budget",
        "stress_fee_bps", "dsr_pvalue_threshold", "dsr_mode",
        "dsr_min_sharpe",
    }
    return sorted(ks)


def _cycle_budget_mult(level: int) -> int:
    """累积乘子：1..level 里所有 `universe_cycle_budget_mult` 相乘。"""
    mult = 1
    for lv in range(1, min(int(level), TERMINAL_LEVEL) + 1):
        try:
            mult *= int((LEVEL_DELTAS.get(lv) or {}).get("universe_cycle_budget_mult", 1))
        except (TypeError, ValueError):
            continue
    return mult


def _level_value(level: int, rule_key: str) -> Any:
    """按累积语义算某级下该键的值（1..level 的 delta 依次覆盖）。"""
    if rule_key == "universe_cycle_budget":
        return int(_baseline(rule_key)) * int(_cycle_budget_mult(level))
    val = _baseline(rule_key)
    for lv in range(1, min(int(level), TERMINAL_LEVEL) + 1):
        d = LEVEL_DELTAS.get(lv) or {}
        if rule_key in d:
            val = d[rule_key]
    return val


# ---------------------------------------------------------------- 第 1 级：条件级探测

def _bars_ready(symbols: List[str]) -> Tuple[int, List[str]]:
    """逐个 (symbol, tf) 检查本地行情缓存是否存在。**只 stat，不加载 CSV。**

    → (就绪标的数, 缺失清单["SYM@tf", ...])。读不到 `data` 模块 ⇒ (0, [...]).
    """
    missing: List[str] = []
    ready = 0
    try:
        import data as _data
        cache_path = _data._cache_path
    except Exception as e:              # noqa: BLE001 —— 读不到就报"核不了"，不猜
        return 0, ["data_module_unavailable:%s" % type(e).__name__]
    tfs = tuple(CRYPTO_TFS)
    for s in symbols:
        bad = []
        for tf in tfs:
            try:
                p = cache_path("crypto_perp", tf, s)
            except Exception as e:      # noqa: BLE001
                bad.append("%s@%s(%s)" % (s, tf, type(e).__name__))
                continue
            if not os.path.exists(str(p)):
                bad.append("%s@%s" % (s, tf))
        if bad:
            missing.extend(bad)
        else:
            ready += 1
    return ready, missing


def _probe_universe_capacity(target_n: int) -> Dict[str, Any]:
    """只读探测：能否真的把搜索面扩到 `target_n` 个标的（**不抓数、不改排程**）。

    两个条件都满足才算 available：
      ① 排程/宇宙供给：`universe.active_symbols()` 的标的数 >= target_n
         （PIT = 当前月桶已固化的 `symbols`；FIXED = `config.UNIVERSE_FIXED`）
      ② 行情预热：这些标的的 `data/crypto_perp/{5m,15m,1h,4h}` 缓存都在
    """
    try:
        target_n = max(1, int(target_n))
    except (TypeError, ValueError):
        target_n = 1
    out: Dict[str, Any] = {
        "available": False,
        "reason": None,
        "detail": {
            "target_n": target_n,
            "mode": None,
            "n_bucket": None,
            "n_legal": None,
            "n_bars_ready": None,
            "bars_missing": [],
            "source": "universe.active_symbols()（PIT 当前桶 / FIXED 名单）"
                      " + data._cache_path('crypto_perp', tf, sym)",
        },
    }
    detail = out["detail"]
    try:
        import universe as _u
    except Exception as e:              # noqa: BLE001
        out["reason"] = "universe_import_failed"
        detail["error"] = "%s: %s" % (type(e).__name__, e)
        return out
    try:
        detail["mode"] = _u.mode()
    except Exception:                   # noqa: BLE001
        detail["mode"] = None
    try:
        syms = list(_u.active_symbols())
    except Exception as e:              # noqa: BLE001 —— PIT 排程缺失/损坏也走这里
        out["reason"] = "universe_supply_unreadable"
        detail["error"] = "%s: %s" % (type(e).__name__, e)
        return out
    detail["n_bucket"] = len(syms)
    try:
        detail["n_legal"] = len(list(_u.legal_symbols()))
    except Exception:                   # noqa: BLE001 —— 并集只是诊断信息，缺了不影响判据
        detail["n_legal"] = None
    if len(syms) < target_n:
        out["reason"] = "schedule_supply_%d_lt_target_%d" % (len(syms), target_n)
        return out
    ready, missing = _bars_ready(syms[:target_n])
    detail["n_bars_ready"] = ready
    detail["bars_missing"] = missing[:20]
    if ready < target_n:
        out["reason"] = "bars_not_prefetched_%d_of_%d" % (target_n - ready, target_n)
        return out
    out["available"] = True
    return out


def _degraded_entry(state: Dict[str, Any], level: int) -> Optional[Dict[str, Any]]:
    """该级的 degraded 证据（没有 ⇒ None）。"""
    deg = (state or {}).get("degraded") or {}
    if not isinstance(deg, dict):
        return None
    ent = deg.get(str(int(level)))
    return dict(ent) if isinstance(ent, dict) else None


def recheck_degraded(state: Dict[str, Any], cycle: Optional[int] = None) -> Dict[str, Any]:
    """重探已标 `degraded` 的级：条件恢复即撤销标记（**自愈，不留永久降级**）。

    不足则刷新 evidence（缺失清单/轮次）——让"还是不行"也有据可查，而不是
    一条永远不变的原因字符串。
    """
    st = dict(state or {})
    st["degraded"] = dict(st.get("degraded") or {})
    ent = _degraded_entry(st, _DEGRADED_LEVEL)
    if not ent:
        return st
    if int(st.get("level") or 0) < _DEGRADED_LEVEL:
        return st
    want = int((LEVEL_DELTAS.get(_DEGRADED_LEVEL) or {}).get("universe_n", 0) or 0)
    probe = _probe_universe_capacity(want)
    if probe.get("available"):
        st["degraded"].pop(str(_DEGRADED_LEVEL), None)
        log.warning("放宽阶梯：第 %d 级 degraded 条件已恢复（探测=%s）⇒ 撤销降级标记，"
                    "`universe_n` 生效值变为 %s", _DEGRADED_LEVEL,
                    probe.get("detail"), effective("universe_n"))
        return st
    st["degraded"][str(_DEGRADED_LEVEL)] = {
        "reason": probe.get("reason"),
        "detail": probe.get("detail"),
        "cycle": cycle,
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "action": "扩排程桶（universe_regen._regenerate 读 n_target）或补齐 "
                  "data/crypto_perp/{tf}/{sym}.csv 后自动恢复，无需人工 unlock",
    }
    return st


# ---------------------------------------------------------------- 第 5 级：入场前 p99

def _audit(record: Dict[str, Any]) -> None:
    """D-132c：阶梯事件必须进 `evolution/audit.json`（与 evolve_pop 同格式/同环形上限）。

    此前阶梯只写自己的状态文件 history，audit 台账 0 条、日报不渲染 ⇒ "谁在什么时候
    把门禁降了"在常规审计面里看不见。写失败只告警，不影响阶梯推进。
    """
    rec = dict(record)
    rec.setdefault("at", time.strftime("%Y-%m-%d %H:%M:%S"))
    p = str(AUDIT_FILE)
    try:
        recs = []
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                recs = json.load(fh)
        if not isinstance(recs, list):
            recs = []
        recs.append(rec)
        tmp = p + ".ladder.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(recs[-1000:], fh, ensure_ascii=False)
        os.replace(tmp, p)
    except Exception as e:              # noqa: BLE001 —— 审计写失败不得拖垮主循环
        log.warning("阶梯审计写入失败（%s: %r）⇒ 阶梯继续，但本条未入台账", type(e).__name__, e)


def _approved_for(level: int) -> bool:
    """该级是否已获董事会批准（扩搜索类不需要批准，返回 True）。读不到 ⇒ False。"""
    item = LADDER_ITEMS.get(int(level))
    if not item:
        return True
    try:
        return bool(_board.is_approved(item))
    except Exception as e:              # noqa: BLE001
        log.warning("第 %d 级审批查询失败（%s: %r）⇒ 按未批准处理（fail-closed）",
                    level, type(e).__name__, e)
        return False


def _ladder5_approved() -> bool:
    """第 5 级是否已获董事会批准。**读不到 ⇒ False**（fail-closed）。"""
    try:
        return bool(_board.is_approved(LADDER_5_ITEM))
    except Exception as e:              # noqa: BLE001
        log.warning("第 %d 级审批查询失败（%s: %r）⇒ 按未批准处理（fail-closed）",
                    MAX_AUTO_LEVEL, type(e).__name__, e)
        return False


def _hist_p99_now() -> Dict[str, Any]:
    """**此刻**台账保留样本的 p99（`trials_ledger.aggregate().winsor_hi`）。

    只读聚合器，不自己算第二份分位数（D-071：判据只能有一份实现）。
    不可测量 ⇒ `p99=None`（调用方 fail-closed）。
    """
    try:
        import trials_ledger as _ledger
        agg = _ledger.aggregate()
    except Exception as e:              # noqa: BLE001
        log.warning("第 %d 级：台账聚合不可读（%s: %r）⇒ p99 分位不可计算，"
                    "按 fail-closed 处理（该级不得放宽）",
                    MAX_AUTO_LEVEL, type(e).__name__, e)
        return {"p99": None, "reason": "ledger_unavailable", "error": repr(e)}
    p99 = agg.get("winsor_hi")
    n_ret = agg.get("n_retained")
    try:
        n_ret = int(n_ret or 0)
    except (TypeError, ValueError):
        n_ret = 0
    if p99 is None:
        return {"p99": None, "reason": "ledger_p99_unavailable", "n_retained": n_ret,
                "n": agg.get("n")}
    try:
        p99 = float(p99)
    except (TypeError, ValueError):
        return {"p99": None, "reason": "ledger_p99_not_numeric", "have": repr(p99),
                "n_retained": n_ret}
    return {"p99": p99, "n_retained": n_ret, "n": agg.get("n"),
            "method": "trials_ledger.aggregate().winsor_hi（保留样本 p99）",
            "winsor_lo": agg.get("winsor_lo")}


def _capture_dsr_p99(state: Dict[str, Any], cycle: Optional[int]) -> Dict[str, Any]:
    """把**此刻**的 p99 抓成快照（`st["dsr_p99_snapshot"]`）。**不落盘**。

    为什么是"快照"而不是每次判定现算：`trials_ledger.record_results` 在候选
    **进入终审门之前**就把它写进台账 ⇒ 现算等于把当前候选算进门槛（P1-2 的自锁）。
    快照在**上一轮收敛点**抓取 ⇒ 对本轮候选而言是**入场前历史**。
    """
    st = dict(state or {})
    snap = _hist_p99_now()
    snap["cycle"] = cycle
    snap["at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    st["dsr_p99_snapshot"] = snap
    if snap.get("p99") is None:
        log.warning("第 %d 级：入场前 p99 快照抓不到（%s）⇒ DSR 门槛不可计算，"
                    "dsr_pass 将 fail-closed 否决", MAX_AUTO_LEVEL, snap.get("reason"))
    else:
        log.info("第 %d 级：入场前 p99 快照 = %.4f（cycle=%s, n_retained=%s）",
                 MAX_AUTO_LEVEL, float(snap["p99"]), cycle, snap.get("n_retained"))
    return st


def _pre_entry_p99(state: Dict[str, Any]) -> Dict[str, Any]:
    """把快照翻译成 `effective("dsr_min_sharpe")` 的返回形状。"""
    snap = (state or {}).get("dsr_p99_snapshot") or {}
    if not isinstance(snap, dict) or snap.get("p99") is None:
        return {"available": False, "reason": snap.get("reason") or "no_pre_entry_snapshot",
                "snapshot": snap}
    try:
        val = float(snap["p99"])
    except (TypeError, ValueError):
        return {"available": False, "reason": "snapshot_p99_not_numeric",
                "have": repr(snap.get("p99"))}
    try:
        n_ret = int(snap.get("n_retained") or 0)
    except (TypeError, ValueError):
        n_ret = 0
    if n_ret and n_ret < _DSR_P99_MIN_SAMPLE:
        return {"available": False, "reason": "sample_too_small",
                "n_retained": n_ret, "min_sample": _DSR_P99_MIN_SAMPLE}
    return {"available": True, "value": val,
            "method": "入场前台账 p99 固定分位（快照，不含当前候选）",
            "snapshot_cycle": snap.get("cycle"), "snapshot_at": snap.get("at"),
            "n_retained": n_ret, "n": snap.get("n")}


# ---------------------------------------------------------------- 生效值

def effective(rule_key: str) -> Any:
    """当前级下的生效值。**level=0 或状态文件不存在 ⇒ 一律返回 config 原值。**

    这是纯读函数（除缓存外无副作用），可被门槛消费方按候选/按轮次调用。
    """
    assert_floors_intact()
    st = load_state()
    level = int(st.get("level") or 0)
    if rule_key == "dsr_min_sharpe":
        # 只在第 5 级 + 董事会批准后有意义；其余情形显式返回"未放宽"
        # （不是 None，避免消费方 float(None) 静默降级）。
        if st.get("corrupt") or level < MAX_AUTO_LEVEL:
            return {"available": False, "reason": "not_relaxed", "level": level}
        if not _ladder5_approved():
            return {"available": False, "reason": "board_not_approved",
                    "item": LADDER_5_ITEM, "level": level}
        return _pre_entry_p99(st)
    if st.get("corrupt"):
        # fail-closed：状态不可信 ⇒ 不认任何放宽
        return _baseline(rule_key)
    if level <= 0:
        return _baseline(rule_key)
    if rule_key == "universe_n" and _degraded_entry(st, _DEGRADED_LEVEL):
        # 条件级不可用：**返回基线**，绝不让"想要 20"冒充"已经是 20"
        return _baseline(rule_key)
    return _level_value(level, rule_key)


def stress_fee_kwargs() -> Dict[str, float]:
    """`backtest_lib.cost_sensitivity` 的费/滑点入参 —— **恒为默认值，任何级都不放宽**。

    宪法铁律 4（O-004 成本安全轨）是**唯一绝对底线**，不算筛选门槛：
    压力费 = `1.6 bps × 2.5 + 5.0 bps` = **9.0 bps/边**。D-129 已删除旧第 6 级
    「9.0 → 6.0 bps」—— 那等于把单边滑点从 5.0 砍到 2.0，在 F2 要求年化换手
    ≥300 倍的高频场景下放行的只会是"实盘必亏的摩擦幻觉"。

    返回值与 `backtest_lib.cost_sensitivity` 的形参默认值**逐值相同**，由
    `tests/test_relax_ladder.py` 用 `inspect.signature` 直接比对（不复制数字）。
    """
    assert_floors_intact()
    return {"fee_mult": float(COST_STRESS_MULT), "slip_bps": float(SLIP_STRESS_BPS)}


def _dsr_pass_by_pvalue(dsr_result: Dict[str, Any]) -> bool:
    """level 0 的 DSR 行为：`dsr_pvalue <= 0.05`（读不到 ⇒ 否决）。"""
    try:
        return float(dsr_result["dsr_pvalue"]) <= float(_DSR_PVALUE_BASE)
    except (KeyError, TypeError, ValueError) as e:
        log.warning("DSR 判定：dsr_pvalue 不可用（%s: %r）⇒ fail-closed 否决",
                    type(e).__name__, e)
        return False


def dsr_pass(observed_sharpe: Any, dsr_result: Dict[str, Any]) -> bool:
    """DSR 门禁判定（第 5 级的唯一分支点）。

    - 第 0~4 级：**照旧** `dsr_pvalue <= 0.05`（行为逐项不变）。
    - 第 5 级 + 已批准：观测 Sharpe >= **入场前历史 p99**（快照，不含当前候选）。
      门槛算不出 ⇒ **False（否决）**。
    - 第 5 级但**未批准**（防御：手改状态）⇒ 行为**与 level 0 逐项相同**，并告警。
    """
    st = load_state()
    level = int(st.get("level") or 0)
    if st.get("corrupt") or level < MAX_AUTO_LEVEL:
        return _dsr_pass_by_pvalue(dsr_result)
    if not _ladder5_approved():
        log.warning("DSR 判定：level=%d 但 board_request.is_approved(%r)=False ⇒ "
                    "回到 level 0 行为（p<=%.2f），阶梯不得自己动 DSR 门槛",
                    level, LADDER_5_ITEM, _DSR_PVALUE_BASE)
        return _dsr_pass_by_pvalue(dsr_result)
    info = effective("dsr_min_sharpe")
    if not info.get("available"):
        log.warning("DSR 判定：第 %d 级 p99 分位不可用（%s）⇒ fail-closed 否决",
                    MAX_AUTO_LEVEL, info.get("reason"))
        return False
    try:
        obs = float(observed_sharpe)
    except (TypeError, ValueError):
        log.warning("DSR 判定：observed_sharpe=%r 不可用 ⇒ fail-closed 否决",
                    observed_sharpe)
        return False
    thr = float(info["value"])
    passed = obs >= thr
    log.info("[DSR-LADDER] level=%d obs_sharpe=%.4f %s p99=%.4f (snapshot_cycle=%s)",
             level, obs, ">=" if passed else "<", thr, info.get("snapshot_cycle"))
    return passed


# ---------------------------------------------------------------- 观测与决策

def _int_or_none(v: Any) -> Optional[int]:
    if v is None:
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def observe(state: Dict[str, Any], stats: Dict[str, Any]) -> Dict[str, Any]:
    """记一轮观测（**不落盘**）。返回新的 state（不改入参）。

    `stats` 约定：`{"cycle": int, "validated_count": int, "promoted": int}`
    （`promoted` = 本轮被提升/出线的条数；缺失 ⇒ 视为不可用，**不计入也不清零**）。
    """
    st = dict(state or {})
    st["history"] = list(st.get("history") or [])
    if st.get("corrupt"):
        return st
    cycle = _int_or_none((stats or {}).get("cycle"))
    vc = _int_or_none((stats or {}).get("validated_count"))
    promoted = _int_or_none((stats or {}).get("promoted"))
    if cycle is not None:
        st["last_cycle"] = cycle
    if vc is None or promoted is None:
        st["stats_unavailable"] = True
        log.warning("放宽阶梯观测：stats 不可用（validated_count=%r promoted=%r）⇒ "
                    "本轮不计入停滞计数（fail-closed：不因读不到就放宽）", vc, promoted)
        return st
    st["stats_unavailable"] = False
    prev = _int_or_none(st.get("last_validated_count"))
    if promoted > 0:
        # 有产出 ⇒ 阶梯该回退；停滞计数清零（回退由 should_rollback/rollback 负责）
        if int(st.get("stall_streak") or 0) > 0:
            log.warning("放宽阶梯观测：promoted=%d>0 ⇒ 停滞计数由 %s 清零，"
                        "应回退一级（见 should_rollback/rollback）",
                        promoted, st.get("stall_streak"))
        st["stall_streak"] = 0
    elif prev is not None and vc > prev:
        st["stall_streak"] = 0
    else:
        st["stall_streak"] = int(st.get("stall_streak") or 0) + 1
    st["last_validated_count"] = vc
    return st


def should_rollback(state: Dict[str, Any], stats: Dict[str, Any]) -> Tuple[bool, str]:
    """`promoted>0` 且当前级 > 0 ⇒ 回退一级并锁定。"""
    st = state or {}
    if st.get("corrupt"):
        return False, "状态文件损坏 ⇒ fail-closed：不动作，需人工处置"
    level = int(st.get("level") or 0)
    if level <= 0:
        return False, "已在基线级 0，无可回退"
    if st.get("locked"):
        return False, "已锁定（回退后锁定；解锁需 operator 显式 unlock）"
    promoted = _int_or_none((stats or {}).get("promoted"))
    if promoted is None:
        return False, "promoted 不可用 ⇒ fail-closed：不动作"
    if promoted > 0:
        return True, "promoted=%d>0 ⇒ 回退一级并锁定（有产出就该收紧，不该继续放宽）" % promoted
    return False, "promoted=0，无需回退"


def should_advance(state: Dict[str, Any], stats: Dict[str, Any]) -> Tuple[bool, str]:
    """是否允许放宽一级。**纯谓词**（累计观测由 `observe()` 负责）。

    逐条判据（任何一条不满足 ⇒ False，reason 说明原因）：
    1. 状态损坏 / 已锁定 ⇒ False
    2. stats 不可用（`validated_count`/`promoted`/`cycle` 缺）⇒ False（fail-closed）
    3. `promoted>0` ⇒ False（应先回退）
    4. 停滞不足 `MIN_STALL_ROUNDS` ⇒ False
    5. 节流：距上次真放宽不足 `MIN_OBSERVE_ROUNDS` ⇒ False
    6. 已在第 `MAX_AUTO_LEVEL` 级（5）⇒ False（不再自动放宽，第 6 级是终态）
    7. 已在第 6 级终态 ⇒ False（当前搜索空间无解）
    8. 目标级 = 第 5 级但 `board_request.is_approved("LADDER_5")` 为假 ⇒ False
    """
    st = state or {}
    if st.get("corrupt"):
        return False, "状态文件损坏 ⇒ fail-closed：停在基线级，不前进"
    if st.get("locked"):
        return False, "已锁定（回退后锁定，需 operator unlock 才可恢复自动推进）"
    level = int(st.get("level") or 0)
    if st.get("terminal") or level >= TERMINAL_LEVEL:
        return False, "第 %d 级终态：当前搜索空间无解（需人工改假设，不是继续放宽）" % TERMINAL_LEVEL
    stats = stats or {}
    vc = _int_or_none(stats.get("validated_count"))
    promoted = _int_or_none(stats.get("promoted"))
    cycle = _int_or_none(stats.get("cycle"))
    if vc is None or promoted is None or cycle is None:
        return False, ("stats 不可用（validated_count=%r promoted=%r cycle=%r）⇒ "
                       "fail-closed：不前进" % (vc, promoted, cycle))
    if promoted > 0:
        return False, "promoted=%d>0 ⇒ 应回退一级（rollback），不前进" % promoted
    streak = int(st.get("stall_streak") or 0)
    if streak < MIN_STALL_ROUNDS:
        return False, "停滞 %d/%d 轮，未到放宽触发线" % (streak, MIN_STALL_ROUNDS)
    last_relax = _int_or_none(st.get("last_relax_cycle"))
    if last_relax is None and level > 0:
        # 已放宽过却没有"上次放宽轮次" ⇒ 无法证明观察窗已满（手改状态/旧格式）
        return False, ("level=%d 但 last_relax_cycle 缺失 ⇒ 无法证明放宽后已观察 %d 轮，"
                       "fail-closed 不前进（需人工核对状态文件）" % (level, MIN_OBSERVE_ROUNDS))
    if last_relax is not None and (cycle - last_relax) < MIN_OBSERVE_ROUNDS:
        return False, ("节流：上次放宽在 cycle %d，仅过 %d/%d 轮（放宽后必须观察满 %d 轮）"
                       % (last_relax, cycle - last_relax, MIN_OBSERVE_ROUNDS,
                          MIN_OBSERVE_ROUNDS))
    if level >= MAX_AUTO_LEVEL:
        return False, ("已在第 %d 级（自动推进上限）⇒ 不再自动放宽；"
                       "第 %d 级为终态，须报「当前搜索空间无解」交人工裁定"
                       % (MAX_AUTO_LEVEL, TERMINAL_LEVEL))
    target = level + 1
    if LEVEL_KIND.get(target) in ("relax", "board_approved"):
        item = LADDER_ITEMS.get(target, "LADDER_%d" % target)
        if not _approved_for(target):
            return False, ("第 %d 级（%s）需董事会批准：board_request.is_approved(%r)=False ⇒ "
                           "不推进（阶梯不能自己降门禁）"
                           % (target, LEVEL_KIND.get(target, "?"), item))
        return True, ("停滞 %d 轮且节流已满，第 %d 级已获董事会批准 ⇒ 可推进"
                      % (streak, target))
    return True, ("停滞 %d 轮且节流已满 ⇒ 可推进到第 %d 级（%s）"
                  % (streak, target, LEVEL_ACTION.get(target, "")))


def should_mark_exhausted(state: Dict[str, Any],
                          stats: Dict[str, Any]) -> Tuple[bool, str]:
    """是否该置终态（第 6 级「当前搜索空间无解」）。

    条件：已在第 `MAX_AUTO_LEVEL` 级 + 未锁定 + 观察窗已满
    （`cycle - last_relax_cycle >= MIN_OBSERVE_ROUNDS`）+ 仍零产出。
    **观察窗是承重的**：没有它，刚推进到第 5 级的下一轮就会被判"无解"
    （streak 在 advance 时不清零，恒 >= 50）。
    """
    st = state or {}
    if st.get("corrupt"):
        return False, "状态文件损坏 ⇒ fail-closed：不置终态"
    if st.get("terminal"):
        return False, "已终态"
    level = int(st.get("level") or 0)
    if level < MAX_AUTO_LEVEL:
        return False, "未到第 %d 级，仍可自动放宽" % MAX_AUTO_LEVEL
    if st.get("locked"):
        return False, "已锁定 ⇒ 不置终态（锁定优先，需 operator 处置）"
    stats = stats or {}
    promoted = _int_or_none(stats.get("promoted"))
    cycle = _int_or_none(stats.get("cycle"))
    if promoted is None or cycle is None:
        return False, "stats 不可用 ⇒ fail-closed：不置终态"
    if promoted > 0:
        return False, "promoted=%d>0 ⇒ 有产出，不置终态" % promoted
    streak = int(st.get("stall_streak") or 0)
    if streak < MIN_STALL_ROUNDS:
        return False, "停滞 %d/%d 轮，未到终态判据" % (streak, MIN_STALL_ROUNDS)
    last_relax = _int_or_none(st.get("last_relax_cycle"))
    if last_relax is None:
        return False, "last_relax_cycle 缺失 ⇒ 无法证明观察窗已满，不置终态"
    if (cycle - last_relax) < MIN_OBSERVE_ROUNDS:
        return False, ("第 %d 级的观察窗未满（%d/%d 轮）⇒ 尚不能判「无解」"
                       % (MAX_AUTO_LEVEL, cycle - last_relax, MIN_OBSERVE_ROUNDS))
    return True, ("第 %d 级观察满 %d 轮仍零产出 ⇒ 报「当前搜索空间无解」"
                  % (MAX_AUTO_LEVEL, MIN_OBSERVE_ROUNDS))


def _is_noop(level: int) -> bool:
    """该级的 delta 是否与上一级**逐键相同**（noop 级不需要 30 轮观察窗）。"""
    d = LEVEL_DELTAS.get(level) or {}
    if not d:
        return True
    for k in d:
        eff = _DELTA_KEY_ALIAS.get(k, k)
        if _level_value(level, eff) != _level_value(level - 1, eff):
            return False
    return True


def _deltas_report(level: int) -> List[Dict[str, Any]]:
    """该级**实际变化**的键（from → to），供 history/日志/披露。"""
    out = []
    for k in (LEVEL_DELTAS.get(level) or {}):
        eff = _DELTA_KEY_ALIAS.get(k, k)
        before = _level_value(level - 1, eff)
        after = _level_value(level, eff)
        if before != after:
            out.append({"key": eff, "from": before, "to": after})
    return out


def advance(state: Dict[str, Any], reason: str, cycle: Optional[int]) -> Dict[str, Any]:
    """推进一级（**不落盘**，由 `tick()` `save_state`）。

    noop 级会被记录并**在同一调用内链式跳过**；跳到第 5 级仍需董事会批准。
    推进到第 1 级时会做**条件探测**：不足 ⇒ `degraded`（级照推进，生效值回基线）。
    """
    st = dict(state or {})
    st["history"] = list(st.get("history") or [])
    if st.get("corrupt"):
        raise LadderRefused("状态文件损坏 ⇒ fail-closed：拒绝推进（需人工处置）")
    if st.get("locked"):
        raise LadderRefused("已锁定（回退后锁定）⇒ 拒绝自动推进；需 operator unlock")
    level = int(st.get("level") or 0)
    if st.get("terminal") or level >= TERMINAL_LEVEL:
        raise LadderRefused("已在第 %d 级终态 ⇒ 拒绝推进" % TERMINAL_LEVEL)
    if level >= MAX_AUTO_LEVEL:
        raise LadderRefused(
            "已在第 %d 级（自动推进上限）⇒ 拒绝自动推进；须报「当前搜索空间无解」"
            % MAX_AUTO_LEVEL)

    target = level + 1
    skipped: List[int] = []
    while True:
        if target >= TERMINAL_LEVEL:
            raise LadderRefused("目标级 %d 不是可放宽的级别" % target)
        if LEVEL_KIND.get(target) in ("relax", "board_approved") and not _approved_for(target):
            raise LadderRefused(
                "第 %d 级（%s）需董事会批准：board_request.is_approved(%r)=False"
                % (target, LEVEL_KIND.get(target, "?"),
                   LADDER_ITEMS.get(target, "LADDER_%d" % target)))
        noop = _is_noop(target)
        entry = {
            "at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "cycle": cycle,
            "kind": "advance",
            "from": target - 1,
            "to": target,
            "level_kind": LEVEL_KIND.get(target),
            "action": LEVEL_ACTION.get(target),
            "reason": reason,
            "deltas": _deltas_report(target),
            "noop": noop,
        }
        if noop:
            entry["skipped"] = True
        st["history"].append(entry)
        if noop:
            skipped.append(target)
            log.warning("放宽阶梯：第 %d 级为 noop（delta 与上一级逐键相同：%s）⇒ "
                        "记录后链式跳过，不占观察窗", target, LEVEL_ACTION.get(target))
            target += 1
            continue
        break

    st["level"] = target
    st["since_cycle"] = cycle
    st["last_relax_cycle"] = cycle
    # ⚠️ **刻意不清零 `stall_streak`**：`stall_streak` 量的是"生成侧连续多少轮没产出"，
    # 放宽并不改变这个事实。若在这里清零，则下一次触发又要点满 50 轮（50 > 30），
    # **30 轮的节流就结构性永远不生效 —— 即 D-115「装了但没上膛」**。
    # 保留 streak 后两条规则都承重：停滞满 50 轮给资格，节流给最小间隔 30 轮。
    st["locked"] = False
    st["history"] = st["history"][-_MAX_HISTORY:]

    # 第 1 级是**条件级**：先探测"排程桶 + 行情预热"够不够，不足则显式 degraded。
    if target == _DEGRADED_LEVEL:
        want = int((LEVEL_DELTAS.get(_DEGRADED_LEVEL) or {}).get("universe_n", 0) or 0)
        probe = _probe_universe_capacity(want)
        st["degraded"] = dict(st.get("degraded") or {})
        if probe.get("available"):
            st["degraded"].pop(str(_DEGRADED_LEVEL), None)
        else:
            st["degraded"][str(_DEGRADED_LEVEL)] = {
                "reason": probe.get("reason"),
                "detail": probe.get("detail"),
                "cycle": cycle,
                "at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "action": "扩排程桶（universe_regen._regenerate 读 n_target）或补齐 "
                          "data/crypto_perp/{tf}/{sym}.csv 后自动恢复，无需人工 unlock",
            }
            st["history"][-1]["degraded"] = probe.get("reason")
            log.warning(
                "放宽阶梯：第 %d 级 **degraded（显式不可用）** —— 想要 universe_n=%s，"
                "但条件不足：%s；探测详情=%s。生效值仍为基线 %s（不静默当已生效）；"
                "恢复路径：扩排程桶或预取行情，下一轮自动重探",
                _DEGRADED_LEVEL, want, probe.get("reason"),
                probe.get("detail"), _baseline("universe_n"))

    # 第 5 级：立刻抓一张**入场前** p99 快照（下一轮的门禁就用它）
    if target >= MAX_AUTO_LEVEL:
        _capture_dsr_p99(st, cycle)

    log.warning("放宽阶梯推进：level %d → %d | 类型=%s | 动作=%s | 原因=%s | 生效=%s%s",
                level, target, LEVEL_KIND.get(target), LEVEL_ACTION.get(target),
                reason, _deltas_report(target),
                (" | 跳过 noop 级=%s" % skipped) if skipped else "")
    return st


def rollback(state: Dict[str, Any], reason: str, cycle: Optional[int]) -> Dict[str, Any]:
    """回退一级并**锁定**（`promoted>0` 的处置）。**不落盘**。"""
    st = dict(state or {})
    st["history"] = list(st.get("history") or [])
    if st.get("corrupt"):
        raise LadderRefused("状态文件损坏 ⇒ fail-closed：拒绝回退（需人工处置）")
    level = int(st.get("level") or 0)
    target = max(0, level - 1)
    st["history"].append({
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "cycle": cycle,
        "kind": "rollback",
        "from": level,
        "to": target,
        "level_kind": LEVEL_KIND.get(target),
        "action": "回退并锁定：" + (LEVEL_ACTION.get(target) or ""),
        "reason": reason,
        "deltas": _deltas_report(level),
    })
    st["level"] = target
    st["since_cycle"] = cycle
    st["last_relax_cycle"] = cycle
    st["stall_streak"] = 0
    st["locked"] = True
    st["history"] = st["history"][-_MAX_HISTORY:]
    log.warning("放宽阶梯回退：level %d → %d | 原因=%s | 已锁定（不再自动推进，"
                "需 operator unlock）；撤销的放宽=%s",
                level, target, reason, _deltas_report(level))
    return st


def _notify_terminal(state: Dict[str, Any], reason: str, cycle: Optional[int]) -> None:
    """首次进入第 6 级终态时发送一次紧急董事会告警（失败显式留痕，不阻断落盘）。"""
    try:
        import notify as _notify
        snap = (state or {}).get("dsr_p99_snapshot") or {}
        p99_txt = ("%.4f" % float(snap["p99"])) if isinstance(snap, dict) and snap.get("p99") is not None else "-"
        msg = (
            f"⛔ 放宽阶梯进入终态（Level {TERMINAL_LEVEL}：当前搜索空间无解）\n"
            f"轮次：cycle={cycle} | 原因：{str(reason)[:200]}\n"
            f"当前 DSR p99 快照：{p99_txt} | LADDER_5_approved={_ladder5_approved()}\n"
            f"处置：继续放宽已无效，需人工干预假设/因子池/搜索空间。"
        )
        _notify.board(msg, tag="ladder_terminal", high=True)
    except Exception as e:  # noqa: BLE001 —— 通知失败绝不阻断终态持久化
        log.warning("放宽阶梯终态董事会通知失败(显式降级,终态照常落盘): %s", e)


def mark_exhausted(state: Dict[str, Any], reason: str,
                   cycle: Optional[int]) -> Dict[str, Any]:
    """置第 6 级终态：报「当前搜索空间无解」。**不落盘**。"""
    st = dict(state or {})
    st["history"] = list(st.get("history") or [])
    if st.get("corrupt"):
        raise LadderRefused("状态文件损坏 ⇒ fail-closed：拒绝置终态（需人工处置）")
    was_terminal = bool(st.get("terminal"))
    level = int(st.get("level") or 0)
    st["history"].append({
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "cycle": cycle,
        "kind": "terminal",
        "from": level,
        "to": TERMINAL_LEVEL,
        "level_kind": LEVEL_KIND.get(TERMINAL_LEVEL),
        "action": LEVEL_ACTION.get(TERMINAL_LEVEL),
        "reason": reason,
        "deltas": [],
    })
    st["level"] = TERMINAL_LEVEL
    st["terminal"] = True
    st["since_cycle"] = cycle
    st["stall_streak"] = 0
    st["history"] = st["history"][-_MAX_HISTORY:]
    # 若 LADDER_5 已批准且尚无有效 p99 快照，补抓一次以防 level=6 退回缺失拒绝
    snap = st.get("dsr_p99_snapshot")
    if _ladder5_approved() and (not isinstance(snap, dict) or snap.get("p99") is None):
        st = _capture_dsr_p99(st, cycle)
    log.warning("放宽阶梯终态：第 %d 级 —— 当前搜索空间无解 | 原因=%s | "
                "继续放宽不是解法，须人工改假设/扩机制", TERMINAL_LEVEL, reason)
    if not was_terminal:
        _notify_terminal(st, reason, cycle)
    return st


def unlock(state: Dict[str, Any], reason: str, cycle: Optional[int]) -> Dict[str, Any]:
    """解除回退后的锁定（**operator 显式动作**，不是自动路径）。**不落盘**。"""
    st = dict(state or {})
    st["history"] = list(st.get("history") or [])
    if st.get("corrupt"):
        raise LadderRefused("状态文件损坏 ⇒ fail-closed：拒绝解锁（需人工处置）")
    st["history"].append({
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "cycle": cycle,
        "kind": "unlock",
        "from": int(st.get("level") or 0),
        "to": int(st.get("level") or 0),
        "level_kind": LEVEL_KIND.get(int(st.get("level") or 0)),
        "action": "解除锁定（恢复自动推进资格）",
        "reason": reason,
        "deltas": [],
    })
    st["locked"] = False
    st["history"] = st["history"][-_MAX_HISTORY:]
    log.warning("放宽阶梯解锁：level=%s | 原因=%s | 由 operator 显式解锁",
                st.get("level"), reason)
    return st


# ---------------------------------------------------------------- 写端驱动（每轮收敛点）

def tick(cycle: Optional[int], validated_count: Any,
         promoted: Any = None) -> Tuple[Dict[str, Any], str]:
    """**每轮 cycle 收敛点的唯一驱动入口**：把状态机推进一步并落盘。

    顺序（固定，见模块头）::

        load_state → recheck_degraded → observe → should_rollback/rollback
                   → should_advance/advance（或 should_mark_exhausted/mark_exhausted）
                   → [level>=5] 抓入场前 p99 快照 → save_state

    `promoted=None` 时由 `validated_count` 相对上次观测的**增量**推断
    （`max(0, vc - last_validated_count)`；首次观测无从推断 ⇒ 0）。
    为什么这样推断：`nodes/evolve.py` 只把"本晋升 N 个"写进 digest 文本，
    没有结构化字段（该文件是禁区且本卡只许改一行）⇒ 只能用 validated_count 增量，
    **方向是安全的**：漏判只会"少回退一次"，不会"误回退"。

    返回 `(state, note)`。`note` 是一行摘要，供 graph 写进节点 digest。
    """
    cyc = _int_or_none(cycle)
    if cyc is None:
        raise LadderRefused("tick() 需要整数 cycle（拿到 %r）" % (cycle,))
    st = load_state()
    if st.get("terminal"):
        if int(st.get("level") or 0) >= MAX_AUTO_LEVEL and _ladder5_approved():
            snap = st.get("dsr_p99_snapshot")
            if not isinstance(snap, dict) or snap.get("p99") is None:
                st = _capture_dsr_p99(st, cyc)
                save_state(st)
        return st, "ladder=terminal(lv%d:搜索空间无解)" % int(st.get("level") or 0)
    if st.get("corrupt"):
        return st, "ladder=corrupt(不动作,需人工处置)"
    vc = _int_or_none(validated_count)
    if promoted is None:
        prev = _int_or_none(st.get("last_validated_count"))
        promoted = 0 if (vc is None or prev is None) else max(0, int(vc) - int(prev))
    stats = {"cycle": cyc, "validated_count": vc, "promoted": _int_or_none(promoted)}
    st = recheck_degraded(st, cyc)
    st = observe(st, stats)
    acted = "hold"
    ok, why = should_rollback(st, stats)
    if ok:
        _lvl = int(st.get("level") or 0)
        st = rollback(st, why, cyc)
        acted = "rollback"
        _audit({"action": "ladder_rollback", "cycle": cyc, "from": _lvl,
                "to": int(st.get("level") or 0), "why": str(why)[:300]})
    else:
        ok, why = should_advance(st, stats)
        if ok:
            _from = int(st.get("level") or 0)
            st = advance(st, why, cyc)
            acted = "advance"
            _audit({"action": "ladder_advance", "cycle": cyc, "from": _from,
                    "to": int(st.get("level") or 0),
                    "kind": LEVEL_KIND.get(int(st.get("level") or 0), "?"),
                    "why": why[:300]})
        else:
            if "需董事会批准" in why:
                _pending = int(st.get("level") or 0) + 1
                item = LADDER_ITEMS.get(_pending, "LADDER_%d" % _pending)
                # 去重看 board_request 自己的 pending 队列（状态文件不保存这个字段，
                # 每次 tick 都是新 dict ⇒ 用状态字段去重会每轮重复提交）
                try:
                    _pending_items = [str(r.get("item")) for r in (_board.pending() or [])]
                except Exception as e:          # noqa: BLE001
                    log.warning("阶梯：董事会 pending 查询失败（%s: %r）⇒ 本轮不重复提交",
                                type(e).__name__, e)
                    _pending_items = [item]
                if item not in _pending_items:
                    try:
                        _board.submit(
                            item,
                            from_value=LEVEL_ACTION.get(int(st.get("level") or 0), "?"),
                            to_value=LEVEL_ACTION.get(_pending, "?"),
                            reason=why,
                            expected_effect="放宽后观察 ≥%d 轮；无晋升则回退" % MIN_OBSERVE_ROUNDS,
                            risk="降低门禁会提高假阳性；仅董事会可批",
                            reversible=True, cycle=cyc)
                        _audit({"action": "ladder_blocked_需要董事会", "cycle": cyc,
                                "level": _pending, "why": why[:300]})
                        log.warning("阶梯停在 lv%d：第 %d 级属放宽/底线类，已提交董事会申请 "
                                    "（不自动推进）", int(st.get("level") or 0), _pending)
                    except Exception as e:      # noqa: BLE001
                        log.warning("阶梯第 %d 级董事会申请提交失败（%s: %r）⇒ 停在原级",
                                    _pending, type(e).__name__, e)
            ok2, why2 = should_mark_exhausted(st, stats)
            if ok2:
                st = mark_exhausted(st, why2, cyc)
                acted = "terminal"
    if int(st.get("level") or 0) >= MAX_AUTO_LEVEL and not st.get("terminal"):
        # 入场前 p99 快照：本轮收敛点抓，下一轮门禁用 ⇒ 不含下一轮的候选
        st = _capture_dsr_p99(st, cyc)
    save_state(st)
    lv = int(st.get("level") or 0)
    deg = _degraded_entry(st, _DEGRADED_LEVEL)
    note = "ladder=lv%d(%s)/%s streak=%d" % (
        lv, LEVEL_KIND.get(lv, "?"), acted, int(st.get("stall_streak") or 0))
    if deg:
        note += " degraded:lv%d=%s" % (_DEGRADED_LEVEL, deg.get("reason"))
    return st, note


# ---------------------------------------------------------------- 消费方接线（patch 点）
#
# 本模块只登记 patch 点与"为什么这个点等价于该级语义"。**写域归属**决定了谁去改：
#   · `agent/universe.py`（第 1/3 级）—— **D-129-A 本卡写域，已改**；
#   · `agent/nodes/evolve_gate.py`（第 2/4/5 级 + 成本不变式）—— D-129-B 写域。
#
# ⚠️ 为什么**必须**改 `evolve_gate.py`（不能只改搜索端的软门）：
#   第 2/4/5 级的门槛都在终审门里执法。只放宽 `challenge.E_GATE` /
#   `optimize.E_GATE` / `population._expectancy_factor` 而不改终审门 ⇒ 候选被生成、
#   被回测、然后被终审门按**原阈值**拒绝 ⇒ `validated_count` 一个也不会增 ⇒
#   阶梯是"装了但没上膛"（D-115 同型）。
#
# 每条 `old`/`new` 是**逐字锚点**；测试对本卡写域逐字断言，对 B 卡写域用
# `needles`（关键词全部在场）断言 —— 既防"接线悄悄消失"，又不会因 B 卡正常的
# 文本改动假红。

CONSUMPTION_POINTS: List[Dict[str, Any]] = [
    {
        "level": 1, "owner": "D-129-A", "file": "agent/universe.py",
        "why": "标的数 10→20 的排程侧输入：`universe.n_target()` 是 "
               "`universe_regen._regenerate(--n n_target())` 的唯一输入 ⇒ "
               "下一次排程重生成才产出 20 标的的桶（本轮不重生成，见模块头）",
        "old": 'return max(1, int(_relax.effective("universe_n")))',
        "needles": ['_relax.effective("universe_n")'],
    },
    {
        "level": 3, "owner": "D-129-A", "file": "agent/universe.py",
        "why": "每轮预算 ×2 的唯一消费点：`n_cycle_budget()` 决定 "
               "`select_for_cycle` 每轮搜几个标的（门控与 spec 生成同源）",
        "old": 'return max(0, int(_relax.effective("universe_cycle_budget")))',
        "needles": ['_relax.effective("universe_cycle_budget")'],
    },
    {
        "level": 2, "owner": "D-129-B", "file": "agent/nodes/evolve_gate.py",
        "why": "inner_n 地板 30→20 的终审门执法点（`REGIME_MIN_INNER_N` 只在此处比较；"
               "`regime_eval.MIN_INNER_N` 是同一数字的第二处，须同步）",
        "old": "if inner_n is None or inner_n < REGIME_MIN_INNER_N:",
        "needles": ['_relax.effective("inner_n_floor")'],
    },
    {
        "level": 4, "owner": "D-129-B", "file": "agent/nodes/evolve_gate.py",
        "why": "E 门 0.20→0.15 的两处判定点（regime 分支 + 终审门禁 4）——"
               "只改一处等于没改（候选照样被另一处拒）",
        "old": '_min_e = float(VALIDATE_RULE.get("min_expectancy_r", 0.20))',
        "needles": ['_relax.effective("min_expectancy_r")'],
    },
    {
        "level": 5, "owner": "D-129-B", "file": "agent/nodes/evolve_gate.py",
        "why": "DSR 门禁的唯一判定点；第 5 级把 `p<=0.05` 换成"
               "「观测 Sharpe >= 入场前历史 p99」，且**理由文本必须同步改**"
               "（否则呈现与判据不一致 = D-071）",
        "old": 'if dsr_result["dsr_pvalue"] > 0.05:\n'
               '        return _reject(f"DSR多重检验未过(p={dsr_result[\'dsr_pvalue\']:.3f}>0.05, "',
        "needles": ["_relax.dsr_pass("],
    },
    {
        "level": 0, "owner": "D-129-B", "file": "agent/nodes/evolve_gate.py",
        "why": "成本安全轨（铁律 4）：压力费**任何级都不许放宽**。本点只允许"
               "两种形态 —— 用 `_relax.stress_fee_kwargs()`（恒为默认值）或直接"
               "用 `cost_sensitivity` 的默认形参。**不得**出现按级变化的费/滑点。",
        "old": "cs = backtest_lib.cost_sensitivity(rows, spec)",
        "needles": ["cost_sensitivity("],
    },
]

#: 每个被接线文件都要加的 import 行（一次性）。
CONSUMPTION_IMPORTS: Dict[str, str] = {
    "agent/nodes/evolve_gate.py": "import relax_ladder as _relax",
    "agent/universe.py": "import relax_ladder as _relax",
}
