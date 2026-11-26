"""evolve 终审门子系统（D-1 纯机械拆分，2026-09-13）。

内容：`_final_gate` 26 道一票否决门 + 区域防重计数器 + 门禁辅助
（niche/结构族/阈值/行加载）+ D-009 红旗门 + 因子源码级审计。
本文件由 evolve.py 逐字搬移生成，函数体零改动；公开符号由 facade `evolve.py` 重导出。
"""

# ==== 原 evolve.py 头部逐字复制（导入与常量，保证模块自洽）====
"""进化节点 = 种群管理器：保存/丢弃 + 终审验证 + 漂移退役 + 选择。

收敛闭环的最后一段：把所有本轮回测纳入种群（保存），对照通过的再走终审
（OOS/置换/锁定），通过者晋升 validated；衰减者退役；种群按适应度排名并裁剪。
"""
import ast
import json
import os
import shutil

import config
from config import (CODE_VERSION, D_BACKTESTS, D_EVOLUTION, D_KNOWLEDGE_ENTRIES,
                    D_STRATEGIES,
                    FUNNEL, HIGH_FREQ_TPY, INPLACE_EVERY, INPLACE_MAX_VARIANTS,
                    INPLACE_SL_GRID, INPLACE_TP_GRID, INPLACE_TRAIL_GRID,
                    KEEP_BACKTEST_CYCLES, KEEP_LESSONS, KEEP_STRATEGY_CYCLES,
                    RISK_RULE, VALIDATE_RULE)
import deliver
import factor_combo
import factors
import logging
import llm
import notify
import objective_floor
import params
import population
import relax_ladder as _relax
import template_breaker
import universe
import ceo_controls
from state import now_iso, read_json, slugify, today_str, write_json_atomic

log = logging.getLogger("evolve")

POP_CAP = 200
ALLOWED_TFS = ("5m", "15m", "1h", "4h")   # D-001 禁区：≥1d 一律不允许
GATE_REJECT_COOLDOWN = FUNNEL.get("gate_reject_cooldown", 8)
GATE_REJECT_PENALTY = FUNNEL.get("gate_reject_penalty", 1.5)




def _check_locked_region_duplicate(state, spec, eps=0.06, max_visits=None):
    """检查候选策略是否落在锁定集已测过的近邻区域内（区域内计数器预算制）。

    2026-09-13 采纳 ARCHITECTURE_REVIEW §11.6 方案 (b)：同区域允许至多
    `max_visits`（默认 FUNNEL["region_max_visits"]=3）次近邻复验——精确重复
    仍由 locked_tested 一票否决（L1-4/C 事故约束的本意是防**无限**重走漏斗，
    有限次复验不违背）；预算用尽后才拦。设 max_visits=1 等价旧行为。

    2026-09-13 审计 P2 修复语义漂移：预算原按"区域条目总数"计，区域内 3 个
    互不相邻的新岛屿即把近邻通道永久关死（over-blocking）。现改为**近邻复验
    专用计数器** `state["locked_region_nb_visits"]`（仅当受理的候选确为历史
    参数的近邻时 +1），非近邻新岛屿不消耗预算。返回 (is_dup, why, is_nb)。
    """
    if max_visits is None:
        max_visits = int(FUNNEL.get("region_max_visits", 3))
    nk = params.niche_key_of(spec)
    tpl = spec["template"]
    p_cand = spec["params"]
    locked_regions = state.setdefault("locked_tested_regions", {})
    history_params = locked_regions.get(nk, [])
    nb_raw = state.setdefault("locked_region_nb_visits", {}).get(nk)
    # 迁移规则：无计数器的历史区域按条目数保守计（旧数据无法区分近邻/非近邻受理）
    nb_visits = int(nb_raw) if nb_raw is not None else len(history_params)
    # 精确同参重复：零信息增量，且正是 c337/c322 事故的"无限重走"形态
    # ⇒ 一票否决，**不**消耗也不受区域预算豁免（预算只管近邻变体）。
    for p_past in history_params:
        if p_past == p_cand:
            return True, "锁定集已测过(同参精确重复)", False
    is_nb = any(params.is_micro_neighbor(tpl, p_cand, p, threshold=eps)
                for p in history_params)
    if is_nb and nb_visits >= max_visits:
        return True, (f"锁定集近邻区域已测过(防预算透支:"
                      f"本区域近邻复验{nb_visits}/{max_visits}次)"), True
    return False, "", is_nb

LOCKED_SKIP_PREFIX = "SKIP_LOCKED_TESTED:"


def _locked_skip(state, key, why):
    """D-155c B3：锁定集已测过 ⇒ 跳过（非拒绝）。不写 rejected_at_gate / template_breaker /
    台账丢弃，只计 state.locked_skip_count 并打 [LOCKED-SKIP] 审计行。"""
    state["locked_skip_count"] = int(state.get("locked_skip_count", 0) or 0) + 1
    log.info("[LOCKED-SKIP] cyc=%s key=%s why=%s (不进终审、不计拒绝)",
             state.get("cycle"), key, why)
    return None, LOCKED_SKIP_PREFIX + why


def is_locked_skip(why):
    return isinstance(why, str) and why.startswith(LOCKED_SKIP_PREFIX)


def _gate_key(c):
    """终审/槽位排序用的假设 key，与 _final_gate/种群同口径（含真实 symbol）。"""
    return population.key_of({"template": c["template"], "symbol": c.get("symbol", "CROSS"),
                              "tf": c.get("tf", "4h"), "params": c["params"]})

def _structure_family(spec):
    """结构族标识（组合探索反馈维度，D-003）：单模板=template，combo=gate|filter，多因子族=`<族名>:factors|gate`。
    用于识别"同一结构反复被拒、只是在调参数"的停滞模式，提示 agent 换结构。
    D-091：族名必须进标签——否则 factor_rank 与 factor_combo 会被当成同一结构，
    一个族的停滞把另一个族的成功一并掩盖，停滞检测随即失真。"""
    tpl = spec.get("template", "?")
    if tpl in factor_combo.MULTIFACTOR_TEMPLATES:
        p = spec.get("params") or {}
        factors_list = p.get("factors") or []
        fnames = "+".join(sorted(str(f.get("name", "?")) for f in factors_list if isinstance(f, dict)))
        mg = p.get("state_gate") or "all"
        return f"{tpl}:{fnames}|gate={mg}"
    if tpl != "combo":
        return f"single:{tpl}"
    p = spec.get("params") or {}
    g = (p.get("gate") or {}).get("template", "?")
    f = (p.get("filter") or {}).get("template", "-")
    return f"combo:{g}|{f}"

def _spec_has_frozen(s):
    """D-020/P5：冻结家族基因不得继续存活在种群中（含 combo 内层）。"""
    tpl = (s or {}).get("template")
    if tpl in config.FROZEN_TEMPLATES:
        return True
    if tpl == "combo":
        p = (s or {}).get("params") or {}
        for side in ("gate", "filter"):
            if (((p.get(side) or {}).get("template")) in config.FROZEN_TEMPLATES):
                return True
    return False


def _p_threshold(tested):
    for cap, p in VALIDATE_RULE["p_tiers"]:
        if tested < cap:
            return p
    return VALIDATE_RULE["p_tiers"][-1][1]

def _load_rows(symbol, tf):
    """终审/进化用的行窗口：必须与 worker 搜索段**同口径**（config.window_rows 单一真源）。

    2026-09-18 路线丙：此处此前取**全量**历史，而搜索段被截断到 10 万行，导致
    backtest_lib.py:35 写明的"locked 段从未进入 search 视野"不变量被打破
    （实测 1m/5m 的搜索评估段 100% 落在锁定段内部；1m 锁定段达搜索段的 6.9 倍）。
    统一窗口后：search = 同一 rows 的前 85%，locked = 同一 rows 的末 15%，严格互斥。
    """
    import data
    return data.get_bars(symbol, tf, window=config.window_rows(tf))


# ==============================================================================
# D9（2026-10-31 裁定书《条件内评估 v2》裁定 4 / 新 DoD D9）：门禁消费条件内侧车
#
# 侧车由 `backtest` 节点落盘：`backtests/c<cycle>/regime_eval.json`
# （`{"cycle": N, "classifier": "factor_combo", "items": [{key, gate, inner_n, ...}]}`）。
# 门禁在这里读它，**唯一**被换掉的判据是「样本内 E」：
#   · 样本内 E → `inner_E`（条件内期望，R 单位）。**OOS E 照旧否决**（返工 M1）：
#     条件外亏损会真实发生（`_persist_direction` 让仓位跨行情切换），OOS E 是
#     "策略在条件外到底亏多少"的唯一数值判据；全样本 E 则**不否决但必须观测落日志**
#     （它正是结构性歧视条件策略的那把尺子，留作对比）。
#   · TPY **不改**（M6 / 2026-10-31《裁定修正_TPY归一作废.md》）：门禁读的仍然是
#     `result.trades_per_year`（**全部**交易 / **全窗**年数，实测 163~543，全部 > 120）。
#     `inner_tpy_norm` 是**纯观测字段**：保留在侧车与 `[REGIME-GATE]` 日志里（事后看
#     频率），**不参与任何否决**。原裁定 4 的前提不成立——它把 `inner_tpy_window`
#     （`inner_n` / 全窗年数，13.2/17.8/33.8）当成了门禁读的量，而门禁从未读它
#     ⇒ D8 的 TPY 归一**整体作废**（含下方成本压力轨上的同名改动，见 M3 撤回说明）。
#   · `inner_n >= 30` 地板**保留**（返工 M2，理由改写）：`inner_E` 在 2~30 笔上就是
#     噪声（`W*Payoff-(1-W)` 的抽样方差随 n 走），用 2 笔的条件内期望替代全样本 E
#     等于取消这道门。这是**统计底线**，与 TPY 无关。
#   · Payoff **不变**（门禁 4b 仍用全样本实绩赔率，见下方 4b 段一字未改）
#   · 成本压力轨（O-004 唯一绝对底线）**不变**（M6）：只读全窗 `trades_per_year`。
#     返工 M3 曾加的 "regime 模式下 `inner_tpy_norm > HIGH_FREQ_TPY`" 第二触发量
#     与 D8 同源、同因作废——门禁与成本轨现在读**同一个量**，本就不存在 D-071 脱节。
#
# **fail-open 契约（本文件的硬约束）**：无侧车 / 侧车损坏 / 侧车缺 `cycle` /
# `classifier` / 条目缺 `status`（返工 M4：三键必须齐全且取值相符）/ 该候选无标签 /
# 字段缺失 / `inner_n` 地板以下（M2）/ 标签 status 非 ok ⇒ 一律 `mode="legacy"`，
# 调用方走**原代码路径**（旧口径逐字不变），并且必须 `log.warning` 可见。
# 同一 cycle 同一原因只告警一次（避免每候选一条把日志刷屏——D-112「噪声比沉默更糟」）；
# 但**每个候选**仍各打一行 `[REGIME-GATE]` 判定行（PASS / FAIL / LEGACY 三态）。
#
# 为什么不 fail-closed：侧车是**旁路产物**（backtest 节点里任何异常都只 warning、
# 不阻断主链路），其缺失只说明"没有条件内证据"，不说明"条件内不合格"。若此处
# fail-closed，一次侧车写失败就会让**全部**候选被拒 ⇒ 研究吞吐归零。这正是
# 本项目宪法判据「读不到 ≠ 不合格」「降级必须可见」的方向：显式化，而非收紧。
# ==============================================================================
REGIME_SIDECAR_NAME = "regime_eval.json"

#: 侧车**唯一**合法的 `classifier` 取值（裁定 1：主口径 = `factor_combo`）。
#: 真源是 `regime_eval.PRIMARY_CLASSIFIER`；本文件不 import 该模块（门禁不依赖
#: writer 的可导入性），改由 `tests/test_regime_gate.py` 钉死"两处必须逐字相同"
#: —— 抄两份而不加锁，正是 D-071「判据与实现各自漂移」的复发源。
REGIME_SIDECAR_CLASSIFIER = "factor_combo"

#: `inner_n` 地板在 **level 0（基线）** 的取值（返工 M2，**保留**；M6 起理由改写）。
#: **不是新发明的数**：它就是 writer 自己 `regime_eval` 的 `specificity_ok` 样本地板（30）。
#: 理由（M6 版）：`inner_E = W*Payoff-(1-W)` 的抽样方差随 n 走，**2~30 笔上的
#: `inner_E` 就是噪声** —— 拿 2 笔的条件内期望去替代全样本 E，等于取消门禁 4。
#: 这是统计底线，**与 TPY 无关**：返工 M2 原先把它与 `inner_tpy_norm >= 120` 叠在
#: 一起（"过 120 地板最少要 30 笔"），那个 TPY 判据本身已按《裁定修正_TPY归一作废》
#: 整体删除，地板单独留存即让"2 笔/3 天"那类小样本**不参与条件内判定**（降级回旧口径，而非否决——旧口径若本就通过则仍然通过）。
#:
#: ⚠️ **D-129 起本常量的角色变了**：它只是"level 0 基线"，**判定与日志都不得再读它**
#: （判定处读 `_relax.effective("inner_n_floor")`；告警文案同源）。保留常量是为了让
#: 「level 0 等于 writer 的样本地板 / 等于 `regime_eval.MIN_INNER_N`」仍可被测试与文档引用。
REGIME_MIN_INNER_N = 30

#: fail-open 告警去重状态（按 cycle 自动重置，避免长跑进程里无界增长）。
_REGIME_WARN = {"cycle": object(), "done": set()}

#: 侧车身份留痕去重（每 cycle 每 sha1 打一条 INFO，见 `_regime_sidecar_identity`）。
_REGIME_SIDECAR_ID = {"cycle": object(), "sha1": None}


def _regime_warn_once(state, reason, msg, *args):
    """fail-open 告警去重（同一 cycle 同一原因只打一条）。返回是否真的打了。"""
    cyc = state.get("cycle") if isinstance(state, dict) else None
    if _REGIME_WARN["cycle"] != cyc:
        _REGIME_WARN["cycle"] = cyc
        _REGIME_WARN["done"] = set()
    if reason in _REGIME_WARN["done"]:
        return False
    _REGIME_WARN["done"].add(reason)
    log.warning("[REGIME-GATE] fail-open reason=%s cycle=%s action=legacy_旧口径 " + msg,
                reason, cyc, *args)
    return True


def _regime_sidecar_identity(state, path, sha1_16, payload):
    """侧车**身份留痕**（返工 M4 的推荐半侧）：每 cycle 每 sha1 打一条 INFO。

    为什么需要：返工前门禁消费的侧车"是磁盘上任何人可写的文件"，而证据源原本是
    本轮进程内的 `r`（R_D9_审查 §4 B4）。把实际消费的字节指纹写进日志，至少让
    "门禁到底吃了哪一版侧车"事后可对账（`sha1sum backtests/c<N>/regime_eval.json`）。

    ⚠️ **未闭合（必须认）**：裁定 M4 推荐的"落盘时把 sha1 写进 `done.json`、门禁核对"
    需要改 `backtest.py`（本轮硬约束只许改 `evolve_gate.py` + 本测试文件），且
    `done.json` 实测 26~39MB（见 `backtest.py` 侧车落盘段的注释），门禁**逐候选**读它
    是不可接受的开销。故本轮只做"门禁侧留痕"，writer 侧写入与核对留待独立授权。
    """
    cyc = state.get("cycle") if isinstance(state, dict) else None
    if _REGIME_SIDECAR_ID["cycle"] == cyc and _REGIME_SIDECAR_ID["sha1"] == sha1_16:
        return
    _REGIME_SIDECAR_ID["cycle"] = cyc
    _REGIME_SIDECAR_ID["sha1"] = sha1_16
    items = payload.get("items")
    log.info("[REGIME-GATE] sidecar cycle=%s classifier=%s items=%s sha1_16=%s path=%s",
             cyc, payload.get("classifier"),
             len(items) if isinstance(items, list) else "-", sha1_16, path)


def _regime_number(value):
    """严格取数：非数值 / bool / NaN / ±inf 一律视为**不可用**（返回 None）。

    不可用必须走 fail-open，不能当成 0.0 去判 FAIL —— 那会把「没读到」
    读成「不合格」（宪法判据：读不到 ≠ 不合格）。
    """
    if isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if v != v or v in (float("inf"), float("-inf")):
        return None
    return v


def _regime_fmt(value):
    v = _regime_number(value)
    return "-" if v is None else "%.4f" % v


def _regime_sidecar_items(state):
    """读侧车 `items`。返回 `(items, reason)`；`items is None` 时 `reason` 说明原因。

    用 `json.load` 而不是 `state.read_json`：后者对「不存在 / 损坏 / 权限错」同回
    默认值，会**分不出「没有」与「读不到」**（D-117 已在本项目踩过），而本门禁的
    fail-open 告警必须带上**真实**原因。

    **M4（返工强制）：侧车三键必须齐全且取值相符，缺任一 / 不符 ⇒ fail-open 走 legacy。**
    返工前 `cycle` / `classifier` 都是"缺省即放行"：审查员用最小侧车
    `{"items":[{"key":<base>,"inner_E":999,"inner_tpy_norm":999}]}` 就把旧口径下
    死在 OOS E 的候选洗成 PASS，**0 条 warning**（R_D9_审查 §4 用例 A）。
    现在 `cycle` / `classifier` 必须存在且相等，条目 `status` 也必须存在（见
    `_regime_gate_decision`）——"缺省"不再等于"合规"。
    """
    cyc = state.get("cycle") if isinstance(state, dict) else None
    if cyc is None:
        _regime_warn_once(state, "no_cycle", "(state 无 cycle，无法定位侧车)")
        return None, "no_cycle"
    try:
        cyc_n = int(cyc)
    except (TypeError, ValueError):
        _regime_warn_once(state, "no_cycle", "(state cycle=%r 非整数，无法定位侧车)", cyc)
        return None, "no_cycle"
    # 目录名必须与 `backtest` 节点落盘时逐字相同：`D_BACKTESTS / f"c{cycle:03d}"`
    # （backtest.py 的 outdir 算式）。抄错格式 = 永远读不到侧车 ⇒ 静默退回旧口径。
    path = os.path.join(D_BACKTESTS, "c%03d" % cyc_n, REGIME_SIDECAR_NAME)
    if not os.path.exists(path):
        _regime_warn_once(state, "sidecar_missing", "path=%s (侧车不存在)", path)
        return None, "sidecar_missing"
    try:
        # 读字节再解码：指纹必须取**落盘字节**（`sha1sum` 对账口径），不能取
        # 重新序列化的对象。
        with open(path, "rb") as fh:
            raw_bytes = fh.read()
        payload = json.loads(raw_bytes.decode("utf-8"))
    except Exception as e:  # noqa: BLE001  旁路产物损坏不得改变门禁行为
        _regime_warn_once(state, "sidecar_corrupt", "path=%s err=%s: %s",
                          path, type(e).__name__, e)
        return None, "sidecar_corrupt"
    if not isinstance(payload, dict):
        _regime_warn_once(state, "sidecar_bad_shape", "path=%s (顶层不是对象)", path)
        return None, "sidecar_bad_shape"
    import hashlib
    _regime_sidecar_identity(state, path, hashlib.sha1(raw_bytes).hexdigest()[:16], payload)
    # ---- M4：`cycle` 必须存在、可解析、且等于本轮 ----
    _payload_cyc = payload.get("cycle")
    if _payload_cyc is None:
        # 返工前：`cycle` 缺省 ⇒ 跳过校验、照常消费（= 放行）。M4 起：fail-open。
        _regime_warn_once(state, "cycle_missing", "path=%s (侧车缺 cycle 键)", path)
        return None, "cycle_missing"
    try:
        _payload_cyc_n = int(_payload_cyc)
    except (TypeError, ValueError):
        _regime_warn_once(state, "cycle_invalid", "path=%s cycle=%r 非整数", path,
                          _payload_cyc)
        return None, "cycle_invalid"
    if _payload_cyc_n != cyc_n:
        # 侧车 cycle 与当前轮不符 = 读到了别的轮次的标签（拷贝/残留），
        # 用它会拿旧数据判新候选 ⇒ fail-open，绝不静默错用。
        _regime_warn_once(state, "cycle_mismatch", "path=%s payload_cycle=%s", path,
                          payload.get("cycle"))
        return None, "cycle_mismatch"
    # ---- M4：`classifier` 必须存在且等于约定值 ----
    _classifier = payload.get("classifier")
    if _classifier is None:
        _regime_warn_once(state, "classifier_missing", "path=%s (侧车缺 classifier 键)", path)
        return None, "classifier_missing"
    if str(_classifier) != REGIME_SIDECAR_CLASSIFIER:
        # 裁定 1：主口径必须是 `factor_combo`（ER 0.42，与 `state_gate` 在运行时的
        # 生效口径同源）；诊断口径 `state_labels` 的标签**明令不得作为判据**。
        _regime_warn_once(state, "classifier_mismatch", "path=%s classifier=%r", path,
                          _classifier)
        return None, "classifier_mismatch"
    items = payload.get("items")
    if not isinstance(items, list):
        _regime_warn_once(state, "sidecar_bad_shape", "path=%s (items 不是 list)", path)
        return None, "sidecar_bad_shape"
    return items, ""


def _regime_items_for_key(items, key):
    """按 base key 取侧车条目。

    侧车 `key` 由 `regime_eval.candidate_key` 生成 = `<base>#<idx>`，idx 是候选在
    本批 `results` 里的下标（保证同批唯一）。门禁侧拿不到 idx，故按 base 匹配；
    base 段本身（`{template}@{symbol}@{tf}:{params}`）与 `population.key_of` /
    `trials_ledger.key_of` **同一实现**（D-053），不是本文件另拼的键。
    params 段理论上可能含 '#'，故只剥**最后一个** '#' 之后的片段。
    """
    hit = []
    for it in items:
        if not isinstance(it, dict):
            continue
        ik = it.get("key")
        if not isinstance(ik, str):
            continue
        if ik == key or ik.rsplit("#", 1)[0] == key:
            hit.append(it)
    return hit


def _regime_gate_decision(state, r, key):
    """D9 条件内门禁判定：**只判定、不否决**（否决仍在原门禁位置执行，顺序不变）。

    返回 dict：
      mode            "regime"（有可用标签）/ "legacy"（fail-open，走旧口径）
      pass_           条件内门禁整条是否通过（legacy 时 None）
      pass_e          样本内 E 换用 `inner_E` 后的分项（legacy 时 None）
      pass_tpy        **恒为 None**：TPY 归一已作废（M6），TPY 判据只有全窗
                      `trades_per_year`（在 `_final_gate` 里，与无侧车时同一段代码）
      inner_n, inner_E, inner_tpy_norm, gate, item  供日志/文档引用
                      （`inner_tpy_norm` **仅观测**，见下）
      reason          一句话原因（legacy 时是 fail-open 原因）

    逐条打印：本函数对**每个候选**打一行
    `[REGIME-GATE] key=… gate=… inner_n=… inner_E=… inner_tpy_norm=… 判定=… 原因=…`。
    legacy 候选的判定显式写作 LEGACY（**不写 PASS**）——避免旧口径被事后读成
    「条件内放行」。FAIL 用 warning，PASS/LEGACY 用 info。
    `inner_n` 进判定行是返工 M2 的可见性要求：审查员那例作弊输入（2 笔/3 天/TPY 243）
    必须能**在一行里**看出"样本量 2"是它被降级的原因。
    """
    def _out(mode, reason, item=None, pass_=None, pass_e=None, pass_tpy=None,
             inner_e=None, tpy=None):
        gate = None
        if isinstance(item, dict):
            gate = item.get("gate")
        if not gate:
            gate = ((r or {}).get("params") or {}).get("state_gate")
        _inner_n = item.get("inner_n") if isinstance(item, dict) else None
        verdict = {"regime": "PASS" if pass_ else "FAIL", "legacy": "LEGACY"}[mode]
        line = ("[REGIME-GATE] key=%s gate=%s inner_n=%s inner_E=%s inner_tpy_norm=%s "
                "判定=%s 原因=%s" % (key or "?", gate or "-",
                                    "-" if _inner_n is None else _inner_n,
                                    _regime_fmt(inner_e), _regime_fmt(tpy),
                                    verdict, reason))
        if mode == "regime" and not pass_:
            log.warning(line)
        else:
            log.info(line)
        return {"mode": mode, "pass_": pass_, "pass_e": pass_e, "pass_tpy": pass_tpy,
                "inner_E": inner_e, "inner_tpy_norm": tpy, "gate": gate, "item": item,
                "reason": reason, "line": line}

    try:
        items, why = _regime_sidecar_items(state)
        if items is None:
            return _out("legacy", why)
        hit = _regime_items_for_key(items, key)
        if not hit:
            _regime_warn_once(state, "label_missing", "key=%s (侧车无该候选标签)", key)
            return _out("legacy", "label_missing")
        if len(hit) > 1:
            sigs = set()
            for it in hit:
                # 2026-10-31 R2 终审：`inner_tpy_norm` 是**观测字段**，
                # 参与签名会把 PASS 打成 REJECT（D-071 型：说明与实现不一致）。
                sigs.add((it.get("inner_E"), it.get("status")))
            if len(sigs) > 1:
                _regime_warn_once(state, "label_ambiguous",
                                  "key=%s (同 base key 多条标签且被消费字段不一致)", key)
                return _out("legacy", "label_ambiguous")
        item = hit[0]
        status = item.get("status")
        # ---- M4：条目 `status` 必须存在（返工前 `status` 缺省 ⇒ 当成 ok 放行）----
        if status is None:
            _regime_warn_once(state, "status_missing",
                              "key=%s (侧车条目缺 status 键，不得按最小格式吃下)", key)
            return _out("legacy", "status_missing", item=item)
        if str(status) != "ok":
            _regime_warn_once(state, "label_not_ok", "key=%s status=%s", key, status)
            return _out("legacy", "label_status=%s" % status, item=item)
        # ---- M2：`inner_n` 地板（**保留**；M6 起理由 = `inner_E` 的小样本噪声，与 TPY 无关）----
        # D-129：判定与告警文案**同源**读 `_relax.effective("inner_n_floor")`
        # （level 0 == `REGIME_MIN_INNER_N`）。改前这里格式化的是硬编码常量 ——
        # D-071：文案与判据脱节，Level 2 下会打出 `inner_n=18 < 30` 的假阈值日志。
        # ⚠️ 两处都直接写 `int(_relax.effective(...))` 而不先存变量：`relax_ladder` 的
        #   接线锚点按**这一行文本**钉死（`tests/test_relax_ladder.py`），先存变量会让
        #   锚点变成「old/new 两者皆无」⇒ 判据红。两次读同一函数 ⇒ 同一生效值。
        inner_n = _regime_number(item.get("inner_n"))
        if inner_n is None or inner_n < int(_relax.effective("inner_n_floor")):
            _regime_warn_once(
                state, "inner_n_too_small",
                "key=%s inner_n=%r < %d (条件内样本量不足，inner_E 在该样本量上是噪声；"
                "本候选不参与条件内判定)", key, item.get("inner_n"),
                int(_relax.effective("inner_n_floor")))
            return _out("legacy", "inner_n_too_small", item=item)
        inner_e = _regime_number(item.get("inner_E"))
        if inner_e is None:
            _regime_warn_once(state, "field_missing",
                              "key=%s (inner_E=%r 不可用)", key, item.get("inner_E"))
            return _out("legacy", "field_missing", item=item)
        # ---- M6：`inner_tpy_norm` **只取来观测**（进日志），不参与任何判定 ----
        # 缺失/非数值 ⇒ 显示 `-` 并继续 regime 判定，**不得**降级 legacy：
        # 否则"观测字段的有无"会改变判决结果，等于让它间接参与了否决（D-071 同型）。
        tpy = _regime_number(item.get("inner_tpy_norm"))
        min_e = float(_relax.effective("min_expectancy_r"))
        pass_e = inner_e >= min_e
        if pass_e:
            reason = "条件内E过线(TPY归一已作废)"
        else:
            reason = "inner_E=%.3f<%.2f" % (inner_e, min_e)
        return _out("regime", reason, item=item, pass_=pass_e,
                    pass_e=pass_e, inner_e=inner_e, tpy=tpy)
    except Exception as e:  # noqa: BLE001  旁路判定故障不得改变门禁行为
        log.warning("[REGIME-GATE] fail-open reason=internal_error key=%s err=%s: %s",
                    key, type(e).__name__, e)
        return _out("legacy", "internal_error")


def _floor_view(r):
    """把候选 `r` 包装成 `objective_floor.check()` 认识的**字段视图**（D-129 门禁 4d）。

    为什么需要这一层：`objective_floor` 的 F2 读 `turnover_yr`，而回测产物
    （`backtests/c*/done.json:results[i]`）里只有 `trades_per_year` —— 两者是
    **同一个量**：
      · `backtest_lib`：`trades_per_year = trades / ((n-warm)/ppy)`；
      · `trials_ledger._cost_fields`：`turnover_yr = trades / years`，而
        `years` 就是 `(n-warm)/ppy`。
    不补这一层，F2 对**每一个**生产候选都会是 UNKNOWN ⇒ 门禁 4d 退化成"永远拒全部"，
    那不是执法而是停机（D-071 同型：判据读的字段在真实数据里根本不存在）。

    ⚠️ 只做**字段名映射**：不改值、不改底线、不发明第二个派生公式
    （`turnover_yr` 若已存在则原样使用，任何既有字段都不覆盖）。
    """
    if not isinstance(r, dict):
        return {}
    view = dict(r)
    if view.get("turnover_yr") is None:
        tpy = view.get("trades_per_year")
        if tpy is not None:
            view["turnover_yr"] = tpy
    return view


def _floor_line(state, key, chk):
    """门禁 4d 的审计行：`[FLOOR] cyc=… key=… F1=… F2=… F3=…`（每个候选一行）。

    三列的取值与状态**全部**来自 `objective_floor.check()` 的返回（含实测值/底线），
    本函数不复制任何底线数字（唯一真源 = `objective_floor.FLOORS`）。
    """
    def _cell(name):
        d = (chk or {}).get(name) or {}
        have = d.get("have")
        need = d.get("need")
        have_s = "-" if have is None else "%.4g" % float(have)
        need_s = "-" if need is None else "%.4g" % float(need)
        return "%s=%s(%s/%s)" % (name, d.get("status"), have_s, need_s)

    return ("[FLOOR] cyc=%s key=%s %s %s %s 判定=%s"
            % (state.get("cycle") if isinstance(state, dict) else None,
               key or "?",
               _cell("F1"), _cell("F2"), _cell("F3"),
               "PASS" if (chk or {}).get("all_pass") else "REJECT"))


#: D-149 簇级证据：每轮最多评估的簇数（成员按需重跑回测，算力上限）。
POOLED_MAX_CLUSTERS_PER_CYCLE = 2


def _pooled_tested_symbols(sk):
    """台账中该 structure_key 实际回测过的**全部**标的（成员固定，防事后挑选）。"""
    import dsr_effective
    syms = set()
    for row in dsr_effective._read_window_rows():
        try:
            if row.get("symbol") and dsr_effective.structure_key(row) == sk:
                syms.add(str(row["symbol"]))
        except Exception:  # noqa: BLE001
            continue
    return sorted(syms)


def _pooled_eligible(state, r):
    """D-149 额外晋升路径的准入：非 rotation、台账成员 >=2、本轮簇预算未满。
    返回 (structure_key, symbols) 或 None（None ⇒ 走原单标的否决，行为不变）。"""
    try:
        if r.get("template") == "rotation" or not r.get("symbol"):
            return None
        import dsr_effective
        import trials_ledger
        sk = dsr_effective.structure_key({"template": r.get("template"), "tf": r.get("tf", "15m"),
                                          "key": trials_ledger.key_of(r)})
        syms = _pooled_tested_symbols(sk)
        if len(syms) < 2 or str(r.get("symbol")) not in syms:
            return None
        b = state.setdefault("pooled_d149_budget", {})
        if b.get("cycle") != state.get("cycle"):
            b.clear()
            b.update({"cycle": state.get("cycle"), "n": 0})
        if int(b.get("n") or 0) >= POOLED_MAX_CLUSTERS_PER_CYCLE:
            log.info("[POOLED-D149] cyc=%s sk=%s 结论=skip 原因=本轮簇预算已满(%d)",
                     state.get("cycle"), sk, POOLED_MAX_CLUSTERS_PER_CYCLE)
            return None
        return sk, syms
    except Exception as e:  # noqa: BLE001 —— 准入异常 ⇒ 不开新路径（原路径否决）
        log.warning("[POOLED-D149] 准入异常 %s: %s action=fall_back_single", type(e).__name__, e)
        return None


def _pooled_member_floors(m, rows, spec):
    """单标的六项底线 → 六个布尔（与 _final_gate 对应门禁同口径；缺失/异常一律 False）。"""
    out = {k: False for k in ("oos_expectancy", "payoff", "tpy", "hold_days",
                              "stress_cost_9bps", "locked_isolation")}
    try:
        _min_e = float(_relax.effective("min_expectancy_r"))
        wr = float(m.get("oos_win_rate", 0.0) or 0.0)
        pf = float(m.get("oos_payoff_ratio", m.get("payoff_ratio", 0.0)) or 0.0)
        out["oos_expectancy"] = int(m.get("oos_trades", 0) or 0) >= 5 and (wr * pf - (1.0 - wr)) >= _min_e
        chk = objective_floor.check(_floor_view(m))
        st = lambda k: str((chk.get(k) or {}).get("status")) == objective_floor.PASS  # noqa: E731
        out["payoff"], out["tpy"], out["hold_days"] = st("F1"), st("F2"), st("F3")
        import backtest_lib
        cs = backtest_lib.cost_sensitivity(rows, spec, **_relax.stress_fee_kwargs())
        out["stress_cost_9bps"] = not cs["flips_negative"] and float(cs["oos_stress"]) > 0
        ser = m.get("oos_series") or {}
        out["locked_isolation"] = ser.get("window") == "oos" and bool(ser.get("ts"))
    except Exception as e:  # noqa: BLE001
        log.warning("[POOLED-D149] 成员底线不可度量 %s: %s action=fail_closed", type(e).__name__, e)
    return out


def _pooled_evaluate(state, r, sk, syms, n_trials, var_trials):
    """按需重跑全部成员（search 模式：锁定段物理截断），交 pooled_evidence 判定。"""
    import backtest_lib
    import pooled_evidence
    b = state.setdefault("pooled_d149_budget", {})
    b["n"] = int(b.get("n") or 0) + 1
    members, floors, bpd = {}, {}, 1
    try:
        for sym in syms:
            spec_m = {"template": r["template"], "symbol": sym, "tf": r.get("tf", "15m"),
                      "params": r["params"]}
            rows, _ = _load_rows(sym, spec_m["tf"])
            m = backtest_lib.run_backtest(rows, spec_m, mode="search", return_oos_series=True)
            ser = m.get("oos_series") or {}
            members[sym] = ser
            floors[sym] = _pooled_member_floors(m, rows, spec_m)
            bpd = max(1, int(round(float(ser.get("ppy") or 365.25) / 365.25)))
        res = pooled_evidence.evaluate_cluster(
            sk, members, syms, floors, n_trials, var_trials,
            p_perm_threshold=_p_threshold(state.get("tested_count", 0)), bars_per_day=bpd)
    except Exception as e:  # noqa: BLE001 —— 证据不可得 ⇒ 拒绝
        res = {"verdict": "reject", "reason": "簇级评估异常:%s" % type(e).__name__}
    log.info("[POOLED-D149] cyc=%s sk=%s members=%d pooled_sr=%s dsr_p=%s perm_p=%s 结论=%s 原因=%s",
             state.get("cycle"), sk, len(syms), res.get("pooled_sharpe"), res.get("dsr_pvalue"),
             res.get("perm_p"), res.get("verdict"), res.get("reason"))
    return res


def _final_gate(state, r):
    """终审（统计防过拟合核心）：OOS 保持 + 置换显著 + 锁定集。

    锁定集记账 key 必须与种群 key 同口径（含真实 symbol）——否则同一假设在
    锁定集会被反复测试，破坏"只测一次"的多重检验护栏（数据真实可信安全轨）。
    每次终审拒绝都记入 state.rejected_at_gate，供验证槽位软降级（D-003 相对竞争）。"""
    spec = {"template": r["template"], "symbol": r.get("symbol") or universe.primary_symbol(),
            "tf": r.get("tf", "15m"), "params": r["params"]}
    key = population.key_of(spec)

    def _reject(why):
        state.setdefault("rejected_at_gate", {})[key] = state["cycle"]
        # P1：内置模板重复失败计数→自动熔断（插件不算）
        template_breaker.record_rejection(state, spec, why, cycle=state["cycle"])
        # 试验台账丢弃标注（append-only，不改写既有试验记录）：
        # 让"哪些候选在第几道门为何被丢弃"可审计 —— 这是 DSR "file drawer problem"
        # 的配套证据链（N 记全量试验，此处记丢弃原因），best-effort 失败不影响门禁。
        try:
            import trials_ledger
            trials_ledger.record_discard(state.get("cycle"), key, why, stage="final_gate")
        except Exception:  # noqa: BLE001  审计留痕失败绝不影响门禁判定
            # D-110：不改方向（门禁判定照常），但 DSR「file drawer problem」的
            # 配套证据链会**静默**少一条 ⇒ 必须留痕，否则事后无法解释台账里
            # 为什么少了某个候选的丢弃原因。
            log.warning("[GATE-AUDIT-DEGRADED] source=trials_ledger.record_discard key=%s "
                        "action=discard_trail_lost", key)
        log.warning("Final gate rejected %s: %s", key, why)
        return None, why

    # D9：条件内门禁判定（**先判定、后在原位置否决**——既有门禁顺序/记账语义不变）。
    # 无侧车/无标签/字段缺失 ⇒ mode="legacy"，下面所有分支都走**原代码**。
    _rg = _regime_gate_decision(state, r, key)

    # ======================================================================
    # 物理硬门禁 0（2026-09-06 法证审计 D-003/D-001/D-028 一票否决，终审入口
    # 最前置——先于锁定集检查/区域记账，绝不让非法结构烧区域预算）：
    #
    # 【执法前置条件：完整频次证据】两道门禁仅在候选携带完整生产频次证据
    # （"trades" 与 "trades_per_year" 双在场）时执法。生产管线同一回测输出恒
    # 同时携带二者（backtest_lib :1631/:1648），故全部真实出线判定必受执法；
    # 两个字段都缺失的稀疏旧条目/温室探索期条目按本文件既有"字段缺失视为
    # 不适用"惯例（同 D-016 红线/excess_sharpe 口径）跳过，由其余统计门禁+
    # 去封口令后的 supervisor D-001 否决权兜底。
    #
    # 【V-D-02 半证据封堵（红军 2026-09-07 实测，中危）】"tpy 在场而 trades
    # 缺失"不构成稀疏旧条目——生产输出从不单独携带 tpy，该形态只可能是人为
    # 剥离 trades 字段以借道稀疏豁免绕过机械门禁 → 半证据一票否决。
    # rotation 全域豁免频次执法（含半证据），与硬门禁 A/B 豁免口径一致。
    # ======================================================================
    _tpy_claimed = r.get("trades_per_year") is not None
    _has_freq_evidence = ("trades" in r) and _tpy_claimed
    if _tpy_claimed and ("trades" not in r) \
            and str(r.get("template") or "") != "rotation":
        return _reject(
            "频次半证据(TPY在场而trades字段缺失, 疑似剥离生产频次指标借道"
            "稀疏豁免绕过机械门禁, 违反D-001/D-028完整频次证据要求, "
            "半证据一票否决)"
        )
    if _has_freq_evidence:
        # ---- D-045（董事会 2026-09-12 批复）：单因子禁令由**二元否决**改为**渐变先验** ----
        # 批复原文：「单因子出线没问题，但是在**现实概率**中非常低，不能一刀砍死」
        #          「但不能为了出线而组合，像前面你调查出来的一样，另一个因子完全没作用」
        #
        # 旧实现（原硬门禁 A/A2）有两个问题：
        #   ① 与 D-003 自身"严禁设立僵死机械参数门槛"相冲突，且会砍掉罕见的**真**单因子信号；
        #   ② 拦不住凑数组合 —— 实测（BTCUSDT 15m，26 个去重组合）**46.2% 的 factor_combo
        #      存在"零激活配重"**（某因子激活 0 次、从不产生信号），却凭 `len(factors)>=2`
        #      通过了伪 combo 检查。
        #
        # 现改为：不做模板否决，按**结构可信度乘子**折减先验（只影响排序，
        # **不放宽任何质量门禁**——TPY/E/赔率/R²/DSR/置换/锁定集一律不动）。
        # **不变量**：假组合（k_eff=1）的乘子恒等于单因子先验 ⇒ **凑组合无收益**。
        # 唯一保留的硬拒：**全部因子激活 0 次（k_eff<=0）** —— 那是"无信号"而非
        # "弱策略"，与 D-001 的频率地板同源，不属"一刀砍死单因子"。
        # D-091：同一硬拒已扩到全部多因子族。不扩 = 让新族按**更松**的标准过闸 ⇒ 门禁不对称。
        _tpl = str(r.get("template") or "")
        _cred = None
        try:
            import combo_structure as _cs
            _rows_c, _ = _load_rows(r.get("symbol", "BTCUSDT"), spec.get("tf", "15m"))
            _cred = _cs.structural_credibility({"key": key, "spec": spec}, _rows_c)
        except Exception as _ce:  # noqa: BLE001 —— 结构核验不可得时不阻塞（按不惩罚处理）
            log.warning("结构核验不可用(%s)，本候选按不折减处理：%s",
                        type(_ce).__name__, key)
        if isinstance(_cred, dict):
            r["struct_cred"] = _cred
            _keff = float(_cred.get("k_eff") or 0.0)
            _cv = float(_cred.get("credibility") or 1.0)
            if _keff <= 0.0 and _tpl in factor_combo.MULTIFACTOR_TEMPLATES:
                return _reject(
                    "结构核验: 组合内全部因子激活 0 次（无任何信号）——属'无策略'"
                    "而非'弱策略'，与 D-001 频率地板同源"
                )
            _mlp = float((getattr(config, "STRUCTURAL_CREDIBILITY", {}) or {})
                         .get("single_factor_prior", 0.35))
            if _cv <= _mlp + 1e-9:
                # 低先验**不拒绝**，但必须可见（禁止静默折减）
                log.info("结构先验折减 %s: cred=%.3f k_eff=%.2f n=%s tags=%s reasons=%s",
                         key, _cv, _keff, _cred.get("n"), _cred.get("tags"),
                         _cred.get("reasons"))
        # ---- 硬门禁 B：D-001/D-028 年化交易频次硬地板（低频死尸/小样本伪夏普一票否决）----
        # 口径：优先最新 1 年（trades_per_year_1y / trades_1y / metrics_tiered["1y"]，
        # 前向兼容字段，当前管线尚无生产方）；缺失则对全期 TPY 执法（工单认可口径）。
        # rotation 轮动为组合再平衡节奏，不适用日内单策略频次地板，豁免。
        # M6：本段**始终执行**（TPY 口径 = 全窗 `trades_per_year`，与有无侧车无关）。
        # 返工 M3/裁定 4 曾在此加过 `_rg["mode"] != "regime"` 守卫，并把判据换成
        # `inner_tpy_norm` —— 那个改动的前提（"门禁读的是 inner_tpy_norm"）不成立，
        # 已按《裁定修正_TPY归一作废》整体撤回（守卫与替代判据一并删除）。
        if _tpl != "rotation":
            _min_tpy = float(VALIDATE_RULE.get("min_trades_per_year", 52))
            _tpy_1y = None
            if r.get("trades_per_year_1y") is not None:
                _tpy_1y = r.get("trades_per_year_1y")
            elif r.get("trades_1y") is not None:
                _tpy_1y = r.get("trades_1y")
            else:
                _tiered = r.get("metrics_tiered")
                if isinstance(_tiered, dict) and isinstance(_tiered.get("1y"), dict):
                    _t1 = _tiered["1y"]
                    _t1_trades = _t1.get("trades")
                    _t1_years = _t1.get("years") or 1.0
                    if _t1_trades is not None:
                        _tpy_1y = (float(_t1_trades) / float(_t1_years)
                                   if _t1.get("trades_per_year") is None
                                   else _t1.get("trades_per_year"))
            try:
                _tpy_1y_val = float(_tpy_1y) if _tpy_1y is not None else None
            except (TypeError, ValueError) as e:
                _tpy_1y_val = 0.0
                log.warning("[GATE-FREQ-DEGRADED] source=metrics.metrics_tiered.1y err=%s: %s "
                            "action=fail_closed_tpy=0.0", type(e).__name__, e)
            try:
                _tpy_full_val = float(r.get("trades_per_year") or 0.0)
            except (TypeError, ValueError) as e:
                _tpy_full_val = 0.0
                log.warning("[GATE-FREQ-DEGRADED] source=metrics.trades_per_year err=%s: %s "
                            "action=fail_closed_tpy=0.0", type(e).__name__, e)
            if _tpy_1y_val is not None and _tpy_1y_val < _min_tpy:
                return _reject(
                    f"年化交易频次不足(TPY_1y={_tpy_1y_val:.1f}<{_min_tpy:.0f}, "
                    f"违反D-001/D-028最低每周1笔基线, 低频死尸/小样本伪夏普一票否决)"
                )
            if _tpy_full_val < _min_tpy:
                return _reject(
                    f"年化交易频次不足(TPY={_tpy_full_val:.1f}<{_min_tpy:.0f}, "
                    f"违反D-001/D-028最低每周1笔基线, 低频死尸/小样本伪夏普一票否决)"
                )

    # ---- M6（《裁定修正_TPY归一作废》）----
    # 此处原有一段**条件内 TPY 否决**：
    #     if _rg["mode"] == "regime" and not _rg["pass_tpy"]: reject 条件内年化频次不足
    # **整段删除**。理由：门禁实际读的量一直是 `result.trades_per_year`
    # （全部交易/全窗年数，实测 163~543，全部 > 120），而 `inner_tpy_norm`
    # （13.2/17.8/33.8 那个数量级来自 `inner_tpy_window` = `inner_n`/全窗年数）
    # **从未被门禁读过** ⇒ 拿它做判据等于换了一个不存在的口径，还会把
    # "条件内 2 笔 / 3 天 ⇒ 243 笔/年"这类小分母放大值当成合规证据。
    # 现在频次判据只有上面那一段（全窗 TPY，位置/顺序不变），有/无侧车一视同仁。

    # 防重三件事全部前置到终审入口（对抗审计 L1-4/C，2026-08-23）：
    # ① 精确 key 已测过 → 拦；② 近邻区域已测过 → 拦；③ 受理即记账（消耗区域预算）。
    # D-155c B3：已测过（精确 key / 同参 / 近邻预算用尽）= 零信息增量，**不是**假设失败 ⇒
    # 跳过：不写 rejected_at_gate、不计 template_breaker、不记台账丢弃（判据本身不变）。
    # 返回 why 以 LOCKED_SKIP_PREFIX 开头，调用方据此不计入拒绝统计。
    if key in state.setdefault("locked_tested", {}):
        return _locked_skip(state, key, "锁定集已测过")
    is_dup, dup_why, is_nb = _check_locked_region_duplicate(state, spec, eps=0.06)
    if is_dup:
        return _locked_skip(state, key, dup_why)
    state.setdefault("locked_tested_regions", {}).setdefault(
        params.niche_key_of(spec), []).append(spec["params"])
    if is_nb:
        # 2026-09-13 D-047 邻域专用计数：只有确为历史近邻的受理才消耗预算
        _nb = state.setdefault("locked_region_nb_visits", {})
        _nk = params.niche_key_of(spec)
        _nb[_nk] = int(_nb.get(_nk, 0)) + 1

    # ---- Board Directive 026: 硬核机械晋升门禁 (Non-Negotiable Promotion Gates) ----
    # 门禁 1: 对数线性拟合度 R^2 >= 0.75 (严打横盘突变型策略)
    #
    # ⚠️ 判据语义澄清（2026-09-12 第 11 轮，实测）：`equity_r2` 在 `backtest_lib`
    # 里是**符号门控的退化值**，不是纯 R²：
    #     if ss_tot > 1e-12 and beta > 0 and s_xx > 0:  r2 = clamp(beta*s_xy/ss_tot)
    #     else:                                        r2 = 0.0
    # 即 **beta <= 0（净值持平或下行）或净值无波动** 时一律返回 `0.00`。
    # 后果：三种本质不同的情形（净值持平 / 净值下行 / 拟合差）在日志里**长得一样**，
    # 都被报成"拟合度不足(R2=0.00)"。实测中它让我无法区分"策略不赚钱"与"指标退化"，
    # 而 `backtest_lib` 其实**已经返回 `beta` 字段**可用。
    # 故此处只**增强消息**（判定逻辑一字不动，避免改变门禁行为）。
    r2 = r.get("equity_r2")
    _r2_floor = float(VALIDATE_RULE.get("equity_r2_floor", 0.75))
    if r2 is not None and float(r2) < _r2_floor:
        _beta = r.get("beta")
        try:
            _b = float(_beta) if _beta is not None else None
        except (TypeError, ValueError):
            _b = None
        if _b is None:
            _shape = "净值斜率不可得"
        elif _b <= 0:
            _shape = (f"净值持平或下行(beta={_b:+.5f})——"
                      f"此非'拟合度'问题，而是策略不赚钱"
                      f"（equity_r2 在 beta<=0 时按退化约定归还 0.00）")
        else:
            _shape = f"净值上行但走势不齐(beta={_b:+.5f})"
        return _reject(f"净值曲线拟合度不足(R2={float(r2):.2f}<{_r2_floor:g}; {_shape})")

    # 门禁 2: 稳健恢复因子 Recovery Factor >= 1.50 (严格符号隔离，负收益归零)
    rf = r.get("recovery_factor")
    _rf_floor = float(VALIDATE_RULE.get("recovery_factor_floor", 1.50))
    if rf is not None and float(rf) < _rf_floor:
        return _reject(f"恢复因子不足(RF={float(rf):.2f}<{_rf_floor:g})")

    # 门禁 3: CPCV / 组合交叉样本外效率 >= 0.60
    cpcv = r.get("cpcv_ratio")
    if cpcv is None:
        cpcv = r.get("cpcv_efficiency")
    if cpcv is None:
        cpcv = r.get("cpcv")
    if cpcv is None and r.get("template") != "rotation":
        # 诚实失败原则（2026-09-06 法证审计 P0）：CPCV 评估异常 = 门禁3证据缺失，
        # 异常路径绝不允许等价于满分放行路径（旧版 except: cpcv=1.0 是"评估失败即过门"）。
        # 重试一次后仍失败 → 走 _reject 拒绝该候选并记录失败原因。
        _cpcv_err = None
        for _attempt in (1, 2):
            try:
                import backtest_lib
                rows_search, _ = _load_rows(r.get("symbol", "BTCUSDT"), spec["tf"])
                cpcv_eval = backtest_lib.cpcv_evaluate(rows_search, spec)
                cpcv = cpcv_eval.get("cpcv_efficiency", 1.0)
                r["cpcv_ratio"] = cpcv_eval.get("cpcv_ratio")
                r["cpcv_efficiency"] = cpcv
                _cpcv_err = None
                break
            except Exception as e:  # noqa: BLE001
                _cpcv_err = e
                cpcv = None
        if _cpcv_err is not None:
            return _reject(f"CPCV评估失败(诚实失败,拒绝以满分兜底): {type(_cpcv_err).__name__}: {_cpcv_err}")
    if cpcv is not None and float(cpcv) < float(VALIDATE_RULE.get("cpcv_floor", 0.60)):
        _cpcv_floor = float(VALIDATE_RULE.get("cpcv_floor", 0.60))
        return _reject(f"CPCV样本外效率不足(CPCV={float(cpcv):.2f}<{_cpcv_floor:g})")

    # 门禁 4: 数学期望一致性与移动止损负偏态防御 (E = W * Payoff - (1-W) >= +0.20 R)
    # 彻底杜绝靠锁定 +2%~+3% 利润微小盈利刷出 70%+ 虚假胜率、但赔率塌陷至 0.3 的负偏态灾难爆仓策略
    # 【DEF-2 修复 2026-09-12】阈值改由 VALIDATE_RULE["min_expectancy_r"] 单一真源提供：
    #   本门禁(+0.20R) 与搜索端 population._expectancy_factor、反问端 challenge.E_GATE、
    #   优选端 optimize.E_GATE（三处旧值均为 +0.15R）长期不一致——[0.15, 0.20) 区间的候选
    #   在软门拿部分信用、照常消耗验证槽位与反问/优化算力，却被本终审必然拒绝（整段白烧，
    #   目标函数与准入门禁互相打脸）。方向选择：**抬软门对齐硬门**，绝不下调本终审门禁
    #   （D-003 要求漏斗只收紧；0.20R 是"高胜率低赔率负偏态爆仓"的唯一机械防线）。
    _min_e = float(_relax.effective("min_expectancy_r"))
    # D9（裁定 4）：有可用条件内标签时，**样本内 E** 判据改用 `inner_E`（条件内期望）。
    #
    # ⚠️ **返工 M1（裁定书《裁定_D9返工》M1，强制）**：上一版补丁在这里同时取消了
    # OOS E 与全样本 E 的否决，被对抗审查判 BLOCK（R_D9_审查 §6）。现按裁定：
    #   · **OOS E 照旧否决**（下面 `if oos_e < _min_e:` 已删掉 regime 守卫）——
    #     执行层并不"只在条件内交易"：`_persist_direction`（D-026）让仓位跨过行情
    #     切换、止损后还会在任意 bar 重入 ⇒ 条件外亏损真实发生，OOS E 是它的唯一
    #     数值判据；OOS 保持率只查 Sharpe、门禁 4b 只查赔率，都替代不了 E 的期望语义。
    #   · **全样本 E 不保留为否决项**（它正是结构性歧视条件策略的那把尺子：条件外
    #     的稀疏亏损会把全样本期望拖到地板以下，而条件内期望才是该策略的实绩），
    #     但**必须保留为观测字段并落日志**（见下面 `[REGIME-GATE] 观测全样本E` 行），
    #     便于把 inner_E 与全样本 E 逐条对比。
    # Payoff 门禁 4b（全样本，见下）与全样本负偏态结构检查（本段末尾）不动。
    if _rg["mode"] == "regime" and not _rg["pass_e"]:
        return _reject(
            f"条件内数学期望不足(inner_E={_rg['inner_E']:+.3f}R<+{_min_e:.2f}R, "
            f"gate={_rg['gate'] or '?'}, 全样本E仅作观测值)")
    oos_wr = float(r.get("oos_win_rate", 0.0) or 0.0)
    oos_tr = int(r.get("oos_trades", 0) or 0)
    # D-155c B1：OOS 赔率缺失 ⇒ UNKNOWN 并拒绝（旧版回退全样本 payoff_ratio = 用样本内数据冒充 OOS 证据）
    if oos_tr >= 5 and r.get("oos_payoff_ratio") is None:
        log.warning("[OOS-E] cyc=%s key=%s 判定=UNKNOWN 原因=oos_payoff_ratio_missing "
                    "action=fail_closed_reject", state.get("cycle"), key)
        return _reject("OOS数学期望不可度量(oos_payoff_ratio缺失,UNKNOWN,不回退全样本)")
    oos_payoff = float(r.get("oos_payoff_ratio") or 0.0)
    oos_e = oos_wr * oos_payoff - (1.0 - oos_wr)
    if oos_tr >= 5 and oos_e < _min_e:
        # M1：**无 regime 守卫**。有标签时 OOS E 照旧否决（上一版在这里加了
        # `_rg["mode"] != "regime"` ⇒ 有标签即不再否决，是本次返工要修的第一处）。
        return _reject(f"OOS数学期望不足(E={oos_e:+.2f}R<+{_min_e:.2f}R, 胜率{oos_wr:.1%}与赔率{oos_payoff:.2f}不自洽)")

    full_wr = float(r.get("win_rate", 0.0) or 0.0)
    full_payoff = float(r.get("payoff_ratio", 0.0) or 0.0)
    full_tr = int(r.get("trades", 0) or 0)
    if full_tr >= 10:
        full_e = full_wr * full_payoff - (1.0 - full_wr)
        _rg["full_E"] = full_e
        if _rg["mode"] == "regime":
            # M1：全样本 E **不否决**（见上），但必须作为观测值落日志，否则
            # "inner_E 换掉了什么"事后无从对比（裁定 M1 原文要求"保留为观测字段"）。
            # 注意：本行**不含** `判定=`，不会与逐候选判定行混淆（测试按该 token 计数）。
            log.info("[REGIME-GATE] 观测全样本E key=%s full_E=%+.4fR full_n=%d "
                     "inner_E=%s oos_E=%+.4fR oos_n=%d gate=%s "
                     "(regime 模式下全样本E不作否决依据，OOS E 仍否决)",
                     key, full_e, full_tr, _regime_fmt(_rg.get("inner_E")), oos_e,
                     oos_tr, _rg.get("gate") or "-")
        elif full_e < _min_e:
            return _reject(f"全样本数学期望不足(E={full_e:+.2f}R<+{_min_e:.2f}R)")

        p_dict = r.get("params") or {}
        has_trail = float(p_dict.get("trail") or p_dict.get("trail_pct") or 0.0) > 0
        ret_skew = float(r.get("return_skewness", 0.0) or 0.0)
        if has_trail and ret_skew < -1.5 and full_e < 0.30:
            return _reject(f"移动止损负偏态陷阱(偏度gamma_3={ret_skew:.2f}<-1.5, 期望E={full_e:+.2f}R不足)")

    # ======================================================================
    # 门禁 4b（DEF-1 修复 2026-09-12，董事会工单）: D-001/D-028 非对称盈亏比硬地板
    #                                     （实绩口径，一票否决）
    #
    # 【为何必须显式设立】门禁 4 的 E = WR×Payoff − (1−WR) ≥ +0.20R 只是一条**隐式**赔率
    #   约束，可被"高胜率 + 低赔率"组合绕开。实测漏洞（修复前）：
    #       WR = 60%, Payoff = 1.05 → E = 0.60×1.05 − 0.40 = **+0.23R ≥ 0.20 → 放行**
    #   而 Payoff=1.05 与 D-001"极致高盈亏比非对称"第一前提（2.5:1~6:1）及
    #   "严禁微小固定止盈自废武功"的禁令直接冲突；D-028 Tier-1 亦明文要求
    #   "胜率≥50% 或 盈亏比≥2.0"。赔率塌陷策略必须被**显式**一票否决，不得靠期望值掩护。
    #
    # 【阈值取 2.0 而非 D-001 设计值 2.5 的三条证据】
    #   ① 语义分层：D-001 的 2.5:1~6:1 是**设计目标区间**（SL 1.5~2% + TP 4.5~7.5% 的
    #      出场几何）；本门禁读的是**实绩** avg_win/avg_loss，已含手续费/滑点/移动追踪
    #      提前截断，系统性低于设计值 → 把设计线硬套到实绩噪声上会误杀合法候选。
    #   ② 宪法自身的准入数字就是 2.0：D-028 Tier-1"胜率≥50% 或 盈亏比≥2.0"是宪法里唯一
    #      的实绩赔率准入线；且本文件既有 Novelty Shield 判据（下方 oos 保持率段落）已用
    #      `_payoff >= 2.0` 作为"D-001 非对称赔率结构成立"的实证标准。取 2.0 = 与宪法及
    #      本文件存量口径同源，不是新发明的参数（可审计、可追溯到条文）。
    #   ③ 实证无区分度损失：当前种群（evolution/population.json, n=10）实绩赔率呈双峰分布
    #      （中位数 1.56）；在带完整频次证据（tpy≥120）的 5 条真实候选中，地板取 2.0 与
    #      取 2.5 的存活数**完全相同**（均 2 条，赔率 4.6 / 6.77）。收紧到 2.5 不带来任何
    #      额外筛选力，只增加噪声误杀风险 → 取 2.0。
    #   D-001 更严的 2.5 设计意图由下方门禁 4c 从**参数面精确执法**，不用噪声实绩代理。
    #
    # 【接受的代价（tradeoff，据实记账，不粉饰）】硬地板 2.0 会否决当前种群中约 3/5 具备
    #   完整频次证据的活跃候选（实绩赔率 0.91~1.54 一档全灭）。这是 D-001 非对称第一前提
    #   的应有代价：系统当前 validated 交付数为 **0**（evolution/validated.json 为空），
    #   收紧门禁不会减少任何现有交付，只会把搜索压力导向 D-001 画像；搜索端已同步由
    #   population._payoff_keep 对 <2.0 赔率施加连续软惩罚（给演化梯度），本门禁负责硬否决。
    #
    # 【样本量护栏】赔率是比值统计量，<10 笔即噪声（分母 avg_loss 被单笔极值支配，一个
    #   大赢单即可把比值翻倍）。故比门禁 4 更严：OOS 证据须 oos_trades ≥ 10 方予采信；
    #   OOS 不可用时退到全样本 trades ≥ 30。两处证据皆不足 → 视为不适用（沿用本文件
    #   "字段缺失视为不适用"惯例，由其余统计门禁 + supervisor D-001 否决权兜底），
    #   绝不用噪声赔率误杀候选。
    # 【派生口径】复用 population.realized_payoff（payoff_ratio → avg_win/avg_loss →
    #   profit_factor 换算），与搜索端同源，杜绝两处 fallback 各自漂移（DEF-2 同型病根）。
    # ======================================================================
    _payoff_floor = float(VALIDATE_RULE.get("payoff_ratio_floor", 2.0))
    _pf_oos = population.realized_payoff({
        "payoff_ratio": r.get("oos_payoff_ratio"),
        "profit_factor": r.get("oos_profit_factor"),
        "win_rate": r.get("oos_win_rate"),
    })
    _pf_used, _pf_src = None, ""
    if oos_tr >= 10 and _pf_oos is not None:
        _pf_used, _pf_src = _pf_oos, f"OOS {oos_tr} 笔"
    else:
        _pf_full = population.realized_payoff(r)
        if full_tr >= 30 and _pf_full is not None:
            _pf_used, _pf_src = _pf_full, f"全样本 {full_tr} 笔"
    if _pf_used is not None and _pf_used < _payoff_floor:
        return _reject(
            f"盈亏比塌陷(Payoff={_pf_used:.2f}<{_payoff_floor:.1f}, {_pf_src}, "
            f"违反D-001非对称赔率第一前提与D-028 Tier-1赔率地板：拒绝以高胜率低赔率"
            f"伪策略出线，微小固定止盈自废武功结构不得靠高胜率掩护)"
        )

    # ======================================================================
    # 门禁 4c（DEF-1 附带封堵 2026-09-12）: D-001"微小固定止盈"结构禁区（参数面执法）
    #
    # 依据：D-001 明令"严禁使用微小固定止盈（0.5%~1%）自废武功"。
    # 【为何不能只靠门禁 4b】4b 只约束**赔率比值**，而微小固定止盈结构的赔率比值反而
    #   可能很高（tp=0.5% + sl=0.1% ⇒ 设计赔率 5.0，实绩同样可 >2.0）——赔率地板在数学上
    #   **无法**识别这一被禁结构，必须从参数面直接判定，否则 D-001 该条禁令依旧无机械执法。
    # 【判定】params.tp ≤ 1.0%（D-001 禁令区间上限）且无移动追踪（trail/trail_pct ≤ 0）
    #   ⇒ 一票否决。带 trail 的候选不受影响：D-001 的禁令对象是"**固定**止盈"，而移动追踪
    #   正是 D-001 要求配套的出场纪律（"单调移动追踪锁定盈利"）。tp 字段缺失视为不适用
    #   （部分模板以反向信号/时间出场，无固定止盈）。
    # 【证据面】tp/sl 是设计参数（精确、零噪声），不受样本量影响；rotation 无逐笔出场参数，
    #   与其它逐笔门禁（worst_trade / 连损熔断）一致豁免。
    # 【现状核对 2026-09-12】当前种群 10 条候选 tp∈{0.054, 0.015} 且均带 trail=0.018，
    #   本条命中 0 条——补的是一道"零误杀"的结构性封堵。另注：challenge.py 出场变体的
    #   tp 下钳位为 0.01（恰落在禁令区），该生成侧问题已另行报备，未在本次改动内修改。
    # ======================================================================
    if r["template"] != "rotation":
        _tp_dict = r.get("params") or {}
        _tp_val = float(_tp_dict.get("tp") or _tp_dict.get("tp_pct") or 0.0)
        _tp_trail = float(_tp_dict.get("trail") or _tp_dict.get("trail_pct") or 0.0)
        if 0.0 < _tp_val <= 0.010 and _tp_trail <= 0.0:
            return _reject(
                f"违反D-001微小固定止盈禁区(tp={_tp_val:.2%}<=1.0% 且无移动追踪, "
                f"属'自废武功'式截断盈利结构, D-001明令禁止)"
            )

    # ======================================================================
    # 门禁 4d（D-129 / HANDOFF_20261103 §10 P0-3）: 三条底线（F1/F2/F3）**执法**
    #
    # 【为什么必须有这一道】董事会三条底线（非对称盈亏比 / 高换手 / 周内持仓）
    #   此前处于「有声明、无拦截」：F1 由 4b 以实绩赔率执法，但
    #     · F2（年化换手 >= objective_floor.FLOORS 现值 52；D-138 由 300 下调，数值以该文件为准）：
    #       门禁 B 只查 `min_trades_per_year`（现值见 config.VALIDATE_RULE）
    #       ⇒ 历史上曾出现频次门放行而换手底线不达标的候选（HANDOFF §10 P0-3 实测）；
    #     · F3（平均持仓 <= 7 天）：**本文件此前没有任何持仓天数判据**。
    #   位置：4c 之后、DSR（门禁 5）之前 —— 代价最低的确定性判据先跑，
    #   不让一个已违反底线的候选白烧 DSR/置换/回测算力。
    #
    # 【单一真源】三条底线的**值**只存在于 `objective_floor.FLOORS`；本文件
    #   **不复制任何数字**：判定、理由、日志全部取自 `objective_floor.check()` 的返回。
    #   改这里就是改董事会指令 ⇒ 必须走申请通道（`board_request`）。
    #   `relax_ladder` 的静态自检也禁止任何阶梯 delta 触及这三个字段。
    #
    # 【方向：fail-closed（D-110）】这是一道**否决门**：
    #   · `any_fail` ⇒ 拒绝；
    #   · `unknown`  ⇒ **一票否决**（"度量不到" ≠ "通过"，与 `objective_floor`
    #     自己的 docstring 及董事会指令一致）；
    #   · `check()` 自身抛异常 ⇒ 拒绝（依赖不可读不得等于放行）。
    #   代价已认：字段缺失期间**所有**候选都会被拒 ⇒ 研究面停产，直到度量恢复。
    #   所以每个候选都打一行 `[FLOOR]`，让停产在日志里立刻可见（不计入 fail-open
    #   告警去重：这一行是**常规审计行**，不是降级告警）。
    #
    # ⚠️ **已知影响面（未豁免，必须显式认）**：`template=="rotation"` 的候选
    #   （插件通道 `strategy._plugin_rotation_specs`）在 `rotation.run_rotation` 里
    #   **不产出 `payoff_ratio`**（它没有逐笔盈亏概念）⇒ F1 恒为 UNKNOWN ⇒ 门禁 4d
    #   会否决**全部** rotation 候选。本文件其余门禁对 rotation 是**豁免**的
    #   （频次门 `_tpl != "rotation"`、4b/4c 亦豁免），此处**刻意不跟**：
    #   董事会三条底线是"任何放宽都不得触及"的最高约束，而 `objective_floor` 的
    #   契约是"UNKNOWN ≠ PASS"。若判定 rotation（组合再平衡）不受 F1 约束，
    #   属**董事会解释**问题，须在 `objective_floor` 层显式登记，不得在门禁侧私开豁免。
    # ======================================================================
    try:
        _fchk = objective_floor.check(_floor_view(r))
    except Exception as _fe:  # noqa: BLE001 —— 否决门读不到依赖必须 fail-closed
        log.warning("[FLOOR] cyc=%s key=%s 判定=UNKNOWN 原因=floor_unreadable err=%s: %s "
                    "action=fail_closed_reject",
                    state.get("cycle"), key, type(_fe).__name__, _fe)
        return _reject(f"三条底线不可度量(objective_floor 不可读: {type(_fe).__name__}: {_fe})")
    _floor_log = _floor_line(state, key, _fchk)
    _floor_bad = [k for k in ("F1", "F2", "F3")
                  if str((_fchk.get(k) or {}).get("status")) != objective_floor.PASS]
    if _floor_bad:
        log.warning("%s 原因=%s", _floor_log,
                    " | ".join(str((_fchk.get(k) or {}).get("reason") or k)
                               for k in _floor_bad))
    else:
        log.info("%s", _floor_log)
    if _fchk.get("any_fail") or _fchk.get("unknown"):
        # 理由逐条点名（哪条底线、实测值 vs 底线）——文案由 objective_floor 提供，
        # 本文件不复制底线数字（D-071：文案与判据同一真源）。
        _why = " | ".join(str((_fchk.get(k) or {}).get("reason") or k)
                          for k in _floor_bad)
        return _reject(
            "三条底线未过(董事会不可放宽): %s [F1/F2/F3 见 [FLOOR] 审计行]" % (_why,))

    # 门禁 5: Deflated Sharpe Ratio (DSR) 多重检验降准门禁（N 与 V 均由试验台账**测量**）
    #
    # 【DEF-3 治本修复 2026-09-12】旧实现两处 fail-open，均已在本次根治：
    #   ① `var_trials=0.5` 是与数据无关的硬编码常数。DSR 的 SR0 = sqrt(V[{SR_n}]) * (…)
    #      ⇒ var_trials 是**一阶控制量**（实测 sd 差 2 倍即可把结论从"通过"摆到"完全不过"）。
    #      0.5 从来不是任何测量结果，等于给门禁装了一个凭空的旋钮。
    #   ② `n_trials=max(state.get("tested_count", 0), 1)` 无下限 ⇒ state.json 丢失即静默
    #      退化为 N=1，SR0→0，门禁变空操作（且下文 `if tested_n >= 10` 直接短路放行）。
    # 现改为 agent/trials_ledger.py 的试验台账**测量**：
    #   n_trials  = max(台账累计 N, state.tested_count, DSR_N_FLOOR=2500)
    #   var_trials = max(台账 winsor(1,99) 年化夏普方差, DSR_VAR_TRIALS_FLOOR=0.5)
    # 台账由 backtest 节点在"完整试验集"第一现场登记（含随后被 pre-gate 丢弃者）——
    # 这是 Bailey/LdP PBO §5.2 "file drawer problem" 的机械修补（漏记被丢弃候选 =
    # 已知方向的乐观偏差）。derive_dsr_inputs 自带 fail-loud 断言护栏：任何会让门禁
    # 静默失效的输入（N<2500 / var≤0 / var<0.5）在此**直接炸掉**，绝不静默降级。
    # 口径一致性：台账登记的 sharpe 与 observed_sharpe 同为**日收益年化夏普**
    #   （crypto ann_days=365.25），t_samples 传天数 —— 三量同频，见 trials_ledger docstring。
    import backtest_lib
    import trials_ledger
    tested_n, var_trials, _dsr_diag = trials_ledger.derive_dsr_inputs(state)
    obs_sharpe = float(r.get("sharpe", 0.0) or 0.0)
    ret_skew = float(r.get("return_skewness", 0.0) or 0.0)
    ret_kurt = float(r.get("return_kurtosis", 3.0) or 3.0)

    t_days = int(float(r.get("years", 3.0) or 3.0) * 365.25) if r.get("t_samples") is None else int(r["t_samples"])
    import dsr_effective  # D-155c：DSR_V_MATCH=on 时按候选 years/tf 匹配估 V（默认 off ⇒ 原值）
    var_trials = dsr_effective.matched_var(r.get("years"), r.get("tf"), var_trials, _dsr_diag)
    dsr_result = backtest_lib.deflated_sharpe_ratio(
        observed_sharpe=obs_sharpe,
        n_trials=tested_n,
        skew=ret_skew,
        kurt=ret_kurt,
        t_samples=max(100, t_days),
        var_trials=var_trials,
    )
    r["dsr_pvalue"] = dsr_result["dsr_pvalue"]
    r["deflated_sharpe"] = dsr_result["deflated_sharpe"]
    r["expected_max_sr"] = dsr_result["expected_max_sr"]
    # 审计留痕（可 journalctl 检索）：把全部 DSR 输入写到候选身上，便于事后复核
    r["dsr_inputs"] = {k: _dsr_diag.get(k) for k in (
        "n_trials", "n_from_ledger", "n_from_tested_count", "n_floor",
        "var_trials", "var_measured", "var_source", "var_floor", "var_floored_to_floor",
        "var_raw_full_history", "n_retained", "n_pruned", "expected_max_sr")}
    # [DSR] 审计行（HANDOFF §5 T5 交付要求）：全部 DSR 输入必须可被
    # `journalctl -u trading-agent | grep '\[DSR\]'` 事后复核。
    # 这是"结论可复现"的最低条件——没有这行，事后只能看到 p 值却无从验证 N 与 V。
    # 注意：_final_gate(state, r) 无 cyc 形参，轮次从 state 取（缺省 None 不炸）。
    log.info(
        "[DSR] cyc=%s key=%s | n_trials=%s (ledger=%s tested_count=%s floor=%s) | "
        "var_trials=%.4f (measured=%s src=%s floor=%s floored=%s) | "
        "expected_max_sr=%.4f observed_sr=%.4f p=%.4f | ledger_retained=%s pruned=%s | "
        "t_samples=%s years=%s V_mode=%s",
        state.get("cycle"), r.get("template"), _dsr_diag.get("n_trials"),
        _dsr_diag.get("n_from_ledger"), _dsr_diag.get("n_from_tested_count"),
        _dsr_diag.get("n_floor"), var_trials, _dsr_diag.get("var_measured"),
        _dsr_diag.get("var_source"), _dsr_diag.get("var_floor"),
        _dsr_diag.get("var_floored_to_floor"), dsr_result["expected_max_sr"],
        obs_sharpe, dsr_result["dsr_pvalue"], _dsr_diag.get("n_retained"),
        _dsr_diag.get("n_pruned"), dsr_result.get("t_samples"), r.get("years"),
        _dsr_diag.get("V_mode", "legacy"))

    # 门禁判定：N 下限与 var 下限已由 derive_dsr_inputs 的 fail-loud 护栏保证，
    # 故此处不再保留 `tested_n >= 10` 的短路（旧实现的空操作逃逸口）。
    # D-149：DSR 单标的未过时，若该结构在台账里有 >=2 个实测标的且本轮簇预算未满，
    # 则**暂缓否决**，其余门禁照常单标的执法，最后在锁定集前做簇级 DSR/置换判定。
    # 不满足条件 ⇒ 与原路径逐字相同地立即否决。
    _pooled_defer = None
    if not _relax.dsr_pass(obs_sharpe, dsr_result):
        _why_dsr = (f"DSR未过(level={_relax.load_state().get('level')}, p={dsr_result['dsr_pvalue']:.3f}, "
                    f"期望最大Sharpe={dsr_result['expected_max_sr']:.2f}, "
                    f"累计试验N={tested_n}(台账{_dsr_diag.get('n_from_ledger')}), "
                    f"var_trials={var_trials:.4f} src={_dsr_diag.get('var_source')})")
        _pel = _pooled_eligible(state, r)
        if _pel is None:
            return _reject(_why_dsr)
        _pooled_defer = {"sk": _pel[0], "syms": _pel[1], "why": [_why_dsr]}

    # 样本外 Sharpe 保持率（终审交付门禁：严格全量校验，探索期 is_shielded 绝不可作为生产出线豁免通道）
    # 【Novelty Shield — 显式界定作用范围（2026-09-06 法证审计修复）】
    # 唯一豁免对象 = 本道 OOS 保持率检查（且仅此一道），豁免三条件缺一不可：
    #   ① 出生当轮新生变异体（r.cycle == state.cycle，g_age=1）：其 OOS 证据来自
    #      与出生同轮的过早单折评估切片，此时单折 OOS 崩溃不具终审证据效力；
    #   ② 盈亏比 ≥ 2.0（D-001 非对称赔率结构成立，误杀代价真实存在）；
    #   ③ 无全量频次证据（"trades" 不在场 = 温室探索期条目）。凡携带生产口径
    #      全量指标（trades 在场）的候选，无论年龄/盈亏比一律严格执法——
    #      孵化池保护与生产交付门禁彻底解耦（对抗审计 Attack-5 契约）。
    #   g_age≥2 起即视为 OOS 证据已成熟，撤销豁免。
    _shielded = False
    if "oos_sharpe" in r and r.get("cycle") is not None \
            and state.get("cycle") is not None and int(r["cycle"]) == int(state["cycle"]):
        _aw = float(r.get("avg_win") or 0.0)
        _al = abs(float(r.get("avg_loss") or 0.0))
        _payoff = (_aw / _al) if _al > 0 else float(r.get("payoff_ratio") or 0.0)
        if _payoff >= 2.0 and "trades" not in r:
            _shielded = True
    is_s = max(float(r.get("is_sharpe", 0) or 0), 0.05)
    if "oos_sharpe" in r:
        oos_s = float(r["oos_sharpe"])
        if not _shielded and oos_s < VALIDATE_RULE["oos_keep_ratio"] * is_s:
            return _reject(f"oos崩溃(keep={oos_s/is_s:.2f})")

    if r["template"] == "rotation":
        p = r.get("perm_p", 1.0)
        pos_ratio = r.get("wf_pos_ratio", 0.0)
    else:
        import backtest_lib
        try:
            rows, _ = _load_rows(r.get("symbol", "BTCUSDT"), spec["tf"])
            p = backtest_lib.permutation_pvalue(rows, spec, r.get("sharpe", 0.0))
            # 时间外推：滚动分段，要求最近一段仍盈利（模拟真实上线）
            blocks = backtest_lib.walk_forward(rows, spec, folds=4)
            if not blocks:
                return _reject("时间外推无有效分块")
            pos_ratio = sum(1 for b in blocks if b["ret"] > 0) / len(blocks)
            if blocks[-1]["ret"] <= 0:
                return _reject(f"最近段未盈利(时间外推失败: {blocks[-1]['ret']:+.1%})")
        except Exception as e:  # noqa: BLE001
            return _reject(f"检验异常:{type(e).__name__}")
    p_th = _p_threshold(state.get("tested_count", 0))
    if p > p_th:
        if _pooled_defer is None:
            return _reject(f"置换p={p:.3f}>{p_th}")
        _pooled_defer["why"].append(f"置换p={p:.3f}>{p_th}")
    if pos_ratio < VALIDATE_RULE["wf_pass_ratio"]:
        return _reject(f"时间外推一致率{pos_ratio:.0%}<{VALIDATE_RULE['wf_pass_ratio']}")
    # O-004 安全轨（唯一绝对底线，不算筛选门槛）：高频策略必须过成本敏感性检查
    # —— 0.02% maker 口径易虚高，按真实 taker(手续费×乘子+滑点) 重算，OOS 由正转负即拒绝。
    # **M6（《裁定修正_TPY归一作废》）**：触发量**只有**全窗 `trades_per_year`。
    # 返工 M3 曾加第二触发量 "regime 模式下 `inner_tpy_norm > HIGH_FREQ_TPY`"，
    # 与 D8 TPY 归一**同源、同因作废**：
    #   · 前提不成立——门禁与成本轨本来就都读 `trades_per_year`，不存在 D-071 脱节；
    #   · 后果是**无依据的额外负担**：regime 模式过线的候选必有
    #     `inner_tpy_norm >= 120 > 60` ⇒ 成本压力轨对它们**恒触发**（M3 的直接后果）。
    if r["template"] != "rotation" and (r.get("trades_per_year") or 0) > HIGH_FREQ_TPY:
        cs = backtest_lib.cost_sensitivity(rows, spec, **_relax.stress_fee_kwargs())
        if cs["flips_negative"]:
            return _reject(f"成本压力OOS转负({cs['oos_base']:+.1%}→{cs['oos_stress']:+.1%}"
                           f"@{cs['stress_fee_bps']}bps单边)")
    # D-010 安全轨：全天候抗周期与震荡市压力测试（警惕牛市Beta陷阱）
    # 若在震荡市严重亏损（Range_PF < 0.5 且样本量足够），说明纯粹为牛市单边伪装，直接拦截。
    range_pf = r.get("range_pf")
    range_trades = r.get("range_trades", 0)
    if range_pf is not None and range_trades >= 10 and float(range_pf) < 0.50:
        return _reject(f"震荡市灾难性失血(Range_PF={float(r['range_pf']):.2f}<0.50,交易{range_trades}笔)")
    # D-016 批复②（董事会 2026-08-24）：超额 Sharpe 对照——跑不赢买入持有的候选
    # 只是 beta 伪装，无论绝对曲线多"完美"都无出线资格（数据真实性安全轨，
    # 非 D-003 相对竞争门槛；字段缺失视为不适用，不追溯旧条目）。
    exc = r.get("excess_sharpe")
    if exc is not None and float(exc) <= 0.0:
        return _reject(f"beta伪装(超额Sharpe={float(exc):.2f}<=0,未跑赢买入持有)")
    # 季度正斜率比例健康度检查（D-026 宪法口径：季度正斜率占比 ≥ 75%，
    # 2026-09-06 法证审计修正——旧代码 30% 低于宪法值，属违宪松弛）
    pos_slope = r.get("pos_slope_ratio")
    _ps_floor = float(VALIDATE_RULE.get("pos_slope_floor", 0.75))
    if pos_slope is not None and float(pos_slope) < _ps_floor:
        return _reject(f"季度正斜率比例过低(pos_slope={float(pos_slope):.0%}<{_ps_floor:.0%}, D-026)")
    # D-016 风控红线（董事会 2026-08-24 批复 / 2026-08-27 中间态重构）：单笔灾难亏损(4.0%)。
    # rotation 无逐笔撮合不适用；字段缺失(旧条目)视为不适用。
    if r["template"] != "rotation" and r.get("worst_trade") is not None:
        _risk_override = ceo_controls.risk_rule()
        max_trade_loss = float(_risk_override.get("max_trade_loss", RISK_RULE.get("max_trade_loss", 0.040)))
        if float(r["worst_trade"]) < -max_trade_loss:
            return _reject(f"单笔灾难亏损{float(r['worst_trade']):+.1%}"
                           f"<-{max_trade_loss:.1%}(止损纪律缺失)")
    # D-016 连续止损熔断（2026-09-06 法证审计 R3.1 修复：宪法地板 = 4 次）。
    # 覆盖链 ceo_controls.risk_rule() → RISK_RULE（当前=10，Board Directive 026）只能
    # 收紧不得放宽；执法线取 min(覆盖项, config.CONSEC_STOP_FLOOR)。旧实现把熔断
    # 检查嵌在 worst_trade 存在性分支内且被 10 次覆盖项架空（腐烂根因，见 report）。
    # rotation 豁免；字段缺失(旧条目)视为不适用。
    if r["template"] != "rotation" and r.get("max_consec_stops") is not None:
        _risk_override = ceo_controls.risk_rule()
        consec_breaker = min(
            int(_risk_override.get("consec_stop_breaker",
                                   RISK_RULE.get("consec_stop_breaker", 10))),
            int(getattr(config, "CONSEC_STOP_FLOOR", 4)),
        )
        if int(r.get("max_consec_stops") or 0) >= consec_breaker:
            return _reject(f"连续止损{r['max_consec_stops']}次达熔断线"
                           f"(≥{consec_breaker})")
    # D-149：单标的 DSR（及置换）未过但已暂缓的候选，此处以簇级证据替换这两项判定；
    # 其余门禁已全部单标的执法完毕。簇级未过 ⇒ 以原单标的理由 + 簇级理由拒绝。
    if _pooled_defer is not None:
        _pres = _pooled_evaluate(state, r, _pooled_defer["sk"], _pooled_defer["syms"],
                                 tested_n, var_trials)
        r["pooled_d149"] = {k: _pres.get(k) for k in (
            "verdict", "reason", "structure_key", "n_members", "pooled_sharpe",
            "dsr_pvalue", "perm_p", "expected_max_sr")}
        if _pres.get("verdict") != "pass":
            return _reject("; ".join(_pooled_defer["why"]) +
                           " | 簇级D-149未过: %s" % _pres.get("reason"))
        p = min(p, float(_pres.get("perm_p") if _pres.get("perm_p") is not None else 1.0))
    # 锁定集实测（只测一次）：精确 key 与近邻区域的拦截已在终审入口前置完成
    import backtest_lib
    if r["template"] == "rotation":
        verdict = {"locked_sharpe": r.get("locked_sharpe", 0), "locked_return": r.get("locked_return", -1)}
    else:
        rows, _ = _load_rows(r.get("symbol", "BTCUSDT"), spec["tf"])
        m = backtest_lib.run_backtest(rows, spec, mode="locked")
        verdict = {"locked_sharpe": m["sharpe"], "locked_return": m["total_return"]}
    # 区域测试点已在终审入口记账（L1-4/C 修复），此处不再重复 append
    if (verdict["locked_sharpe"] < VALIDATE_RULE["locked_sharpe"]
            or verdict["locked_return"] <= VALIDATE_RULE["locked_return"]):
        state["locked_tested"][key] = verdict  # 失败即记账：锁定集只许测一次
        return _reject(f"锁定集未过(S={verdict['locked_sharpe']},r={verdict['locked_return']:+.0%})")
    # 锁定集通过：暂不记账，待 supervisor 意图验收通过后由调用方写入 locked_tested。
    return {"perm_p": round(p, 3), "wf_pos_ratio": round(pos_ratio, 3), "locked": verdict}, "pass"


def _audit_unavailable(spec, source: str, err: BaseException):
    """D-110：前视审计的**依赖不可得**时的唯一出口——一律 fail-closed。

    为什么不返回 `([], [], [])`：那三元组在本函数里等于「审计通过」。
    原实现在 `import signal_sandbox` / `load_registry` / `quarantined_names`
    三处抛异常时都归到空结果 ⇒ **前视硬门与隔离因子纵深防御整体静默失效**
    （实测：注册表不可读时每个因子都落进 `unknown`，而 `unknown` 按本函数
    自身的约定**不否决** ⇒ 整道门变成空转）。这与 `population.py:702` 的
    `except: banned = set()` 是同一个失效方向。

    为什么归入 `unreadable` 而不是新造第四个返回值：本函数有 2 个调用点
    （`evolve_review.py:135` 与经 `evolve.py:60` 导入），改元数会波及它们；
    而 `unreadable` 在本函数的 docstring 里已定义为「硬否决」⇒ 复用它
    不改契约、不改判据、不改调用点。

    代价（必须认）：依赖失效期间**所有候选都被硬否决** ⇒ 研究面停产，
    直到依赖恢复。这是一道**安全门该有的方向**（宁可停机不可放行），
    但代价是真的——所以必须 `log.warning`，让停产在日志里立刻可见。
    """
    names = []
    for f in ((spec or {}).get("params") or {}).get("factors") or []:
        n = str((f or {}).get("name") or "")
        if n:
            names.append(n)
    log.warning("[GATE-LOOKAHEAD-DEGRADED] source=%s err=%s: %s action=fail_closed_unreadable "
                "rejected_factors=%d", source, type(err).__name__, err, len(names))
    return [], names, []


def _factor_code_audit(spec):
    """因子源码级前视审计（CEO 机械否决权，2026-09-11 c1122 事故后新增）。

    事故复盘：CEO 终审原有「数据完整性红旗：前视/未来函数」条款，但从不接触因子
    源码，只能凭指标"像不像"定性判断——c1007 的 supervisor 因此把含 `closes[i+1]`
    的组合明确判为「无未来数据嫌疑」而 ACCEPT（假阴性）。本函数把代码级证据变成
    确定性硬门：遍历候选 spec 的全部因子，静态扫描前视索引，命中即返回违规清单，
    不经过任何 LLM，无法被"推理"绕过。

    返回 (violations, unreadable, unknown)：
      - violations  源码已读且含前视索引 → 硬否决
      - unreadable  注册表**有条目**但源码文件缺失/不可读 → 硬否决
                    （这是"隔离了因子却留下注册条目"或"删文件绕过扫描"的真实攻击面）
      - unknown     名字**不在注册表**中（占位符/菜单模板/未注册引用）→ 不否决
                    理由：未知因子在回测分发层必然报错，产不出有效回测，不构成可
                    被利用的绕过路径；在此否决只会误杀测试与占位候选（实测：
                    曾使 tests/test_ceo_council 等合法流程被短路）。

    ⚠️ **D-110：`unknown` 只在「注册表可读」时才是安全的默认分支。**
    注册表读不出来时「未知」与「没查」长得一模一样，而 `unknown` 不否决
    ⇒ 门整体空转。故依赖不可得一律走 `_audit_unavailable`（归 `unreadable`
    = 硬否决），不再退化成空结果。
    """
    try:
        import signal_sandbox
    except Exception as e:  # noqa: BLE001
        return _audit_unavailable(spec, "signal_sandbox.import", e)
    params = (spec or {}).get("params") or {}
    factors = params.get("factors") or []
    try:
        reg = signal_sandbox.load_registry()
    except Exception as e:  # noqa: BLE001
        return _audit_unavailable(spec, "signal_sandbox.load_registry", e)
    viol, unreadable, unknown = [], [], []
    # 已隔离因子 = 永久禁用：任何规格引用它都硬否决（纵深防御）。
    # 池过滤（is_paused）只是第一层；user_tasks 等通道可直接注入因子名，
    # 故必须在终审再做一次确定性拦截（该缺口由 tests/test_owner_channel 实测暴露）。
    try:
        _quarantined = signal_sandbox.quarantined_names()
    except Exception as e:  # noqa: BLE001
        return _audit_unavailable(spec, "signal_sandbox.quarantined_names", e)
    for f in factors:
        name = str((f or {}).get("name") or "")
        if not name:
            continue
        base = name.split("@")[0]
        if base in _quarantined:
            viol.append(f"{name}: 已隔离(前视事故)因子，禁止再引用")
            continue
        entry = reg.get(name) or reg.get(base)
        if entry is None:
            unknown.append(name)
            continue
        path = None
        if entry.get("file"):
            path = os.path.join(signal_sandbox.signals_dir(), entry["file"])
        if not path or not os.path.exists(path):
            unreadable.append(name)
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
        except Exception as e:  # noqa: BLE001
            unreadable.append(name)
            log.warning("[GATE-LOOKAHEAD-DEGRADED] source=factor_source_parse file=%s "
                        "err=%s: %s action=fail_closed_unreadable", path,
                        type(e).__name__, e)
            continue
        v = signal_sandbox.future_index_violations(tree)
        if v:
            viol.append(f"{name}: {', '.join(v[:3])}")
    return viol, unreadable, unknown


def _red_flag_override_keys():
    """CEO 显式豁免清单：只有把候选 key 写进 ceo_controls["red_flag_override"]
    才允许极端指标候选继续晋升（把"顾问式红旗"升级为"CEO accountable 硬门"）。"""
    try:
        ctrl = ceo_controls.load_controls() or {}
        return set(str(x) for x in (ctrl.get("red_flag_override") or []))
    except Exception as e:  # noqa: BLE001
        # 空集 = 没有豁免 ⇒ 方向是**多否决**（安全），但 CEO 写下的合法放行会
        # 静默失效 ⇒ 留痕，否则「为什么 CEO 放行的候选还是被拒」无从追查。
        log.warning("[GATE-REDFLAG-DEGRADED] source=ceo_controls.load_controls err=%s: %s "
                    "action=override_unavailable", type(e).__name__, e)
        return set()


def _red_flag_gate(spec, metrics):
    """极端指标硬门（D-009 升格）：返回否决理由字符串，未命中返回 ""。

    2026-09-11 c1122 事故前，RED_FLAG_METRICS 仅由每日审计节点"提示"，
    不参与晋升路径，且该节点带当日去重闸——PF 493.98 / |Sharpe| 11.2 的红旗
    在 00:31 广播前从未被人看到。现升格为终审硬门：命中即否决，唯一放行途径
    是 CEO 把候选 key 显式写入 ceo_controls["red_flag_override"]（留痕可追责）。
    """
    try:
        from config import RED_FLAG_METRICS as _RF
        s = abs(float((metrics or {}).get("is_sharpe") or (metrics or {}).get("sharpe") or 0.0))
        pf = float((metrics or {}).get("profit_factor") or 0.0)
        thr_s = float(_RF.get("sharpe_abs", 3.0))
        thr_pf = float(_RF.get("profit_factor", 3.0))
    except Exception as e:  # noqa: BLE001
        # D-110：本函数是**机械否决门**，返回 "" 在这里等于「放行」。
        # 原实现在这一整段抛异常时返回 "" ⇒ 阈值读不到 / metrics 出现非数值时，
        # |Sharpe|=9.5、PF=8.2 的候选**静默穿过**本门（实测，见 tools/_d110_gate_probe.py）。
        # 改为 fail-closed：不可评估 ≠ 合规。
        log.warning("[GATE-REDFLAG-DEGRADED] source=config.RED_FLAG_METRICS err=%s: %s "
                    "action=fail_closed_reject", type(e).__name__, e)
        return (f"【CEO 机械否决·极端指标硬门不可评估】阈值或指标不可得"
                f"（{type(e).__name__}: {e}），按 fail-closed 处理："
                "本门不得因自身降级而放行候选。依赖恢复后请重跑本候选。")
    if s <= thr_s and pf <= thr_pf:
        return ""
    try:
        key = population.key_of(spec)
    except Exception as e:  # noqa: BLE001
        # 不改判定方向（超阈仍会被下面的 return 否决），但**豁免通道被静默作废**
        # ⇒ CEO 写进 red_flag_override 的合法放行会无声失效。必须留痕。
        log.warning("[GATE-REDFLAG-DEGRADED] source=population.key_of err=%s: %s "
                    "action=override_unavailable", type(e).__name__, e)
        key = ""
    if key and key in _red_flag_override_keys():
        return ""
    # D-110：**只报真正触发的那一条**。原措辞把两个条件都写成「已触发」，
    # 于是只因 |Sharpe| 超阈的候选会带着一条根本没发生的「PF=0.00 (>3.0)」
    # 出现在否决记录里（D-071 家族：判据与呈现不一致，且落在审计轨迹上）。
    _hit = [f"|Sharpe|={s:.2f} (> {thr_s:g})"] if s > thr_s else []
    if pf > thr_pf:
        _hit.append(f"PF={pf:.2f} (> {thr_pf:g})")
    return (f"【CEO 机械否决·极端指标硬门】" + "、".join(_hit) +
            f" 触发 D-009 数据完整性红旗。该量级在真实 BTCUSDT 5m 微观结构上属物理不可能，"
            f"必须先逐笔反推证伪；如需放行，必须由 CEO 将该候选 key 写入 "
            f"ceo_controls[\"red_flag_override\"] 留痕。")


def _factor_source_digest(spec, max_chars=4000):
    """把候选全部因子的**真实源码**注入终审 prompt。

    c1007 假阴性的直接原因：supervisor 只看到指标数字与因子名，没有源码，
    于是把含 `closes[i+1]` 的组合判为「无未来数据嫌疑」。给它源码，让它能自己看。
    证据包由 roles.ceo_evidence_pack 构建（角色权限契约），并用
    roles.assert_ceo_pack_complete 做回归护栏——防止未来重构再次把源码丢掉。
    """
    try:
        import roles
        pack = roles.ceo_evidence_pack(spec, max_chars=max_chars)
        roles.assert_ceo_pack_complete(pack)
        return roles.render_for_prompt(pack)
    except Exception as e:  # noqa: BLE001 —— 护栏触发即拒绝在缺证据下终审
        log.warning("CEO 证据包构建失败，按不可信处理: %s", e)
        return f"（因子源码不可得：{type(e).__name__}: {e} —— 按不可信处理，从严裁决）"
