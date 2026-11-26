"""State Graph 引擎：节点调度 + 摘要滚动 + 状态原子落盘。

整个系统没有裸 while 循环式的"隐式状态"——所有流转由 state.json 驱动，
进程被 systemd 重启后从磁盘状态断点续跑（需求 4.2.A/D）。
"""
import logging
import os
import subprocess
import sys
import time

import llm
import state as st
from config import ensure_dirs
from nodes import NODES

log = logging.getLogger("graph")

class GraphError(Exception):
    pass


# ──────────────────────────────────────────────────────────────────────────────
# 裁剪前归档（地基第二块 R2）：`nodes/evolve.py` 与 `evolve_pop._prune_dirs` 都在
# 禁区（`config.FORBIDDEN_FILES`），所以**不进去改**，改为在调用 evolve **之前**
# 跑一个外部钩子 `scripts/prune_guard.py`：把「马上要被裁掉的」`backtests/c<digits>/`
# 复制到 `backtests/_archive/c<cycle>.tar.gz`。
#
# 为什么挂在这里而不是 cron/systemd timer：
#   · 时序确定 —— 本函数就在 evolve 那一步**之前**，不存在「裁剪先跑、钩子后跑」的竞态；
#   · 零基础设施 —— 不需要 root 装 timer、不会出现「timer 没装上而无人察觉」
#     （这正是本项要防的那类失败：没人会想起来跑的补救等于没有）；
#   · 代价 = 每轮一次 python 启动（实测 <0.2s，只在 evolve 前跑）。
# 三条硬约束：**只复制不删除**（删除仍归 `_prune_dirs`，口径不复制）、
# **超时 180s**、**任何异常只 log.warning 不抛**（归档不许阻塞或拖垮循环）。
_PG_SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "prune_guard.py")
_PG_TIMEOUT = 180


def archive_before_evolve():
    """→ "ok" | "skip" | "disabled" | "failed:<why>"（不抛异常，供测试与日志断言）。"""
    if os.environ.get("PRUNE_GUARD_DISABLE") not in (None, "", "0"):
        return "disabled"
    if not os.path.isfile(_PG_SCRIPT):
        log.warning("裁剪前归档：钩子脚本不存在（%s）⇒ 本轮 backtests 无归档", _PG_SCRIPT)
        return "skip"
    try:
        proc = subprocess.run([sys.executable, _PG_SCRIPT, "--quiet"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=_PG_TIMEOUT, check=False)
    except (OSError, subprocess.SubprocessError) as e:
        log.warning("裁剪前归档失败（%s: %s）⇒ 继续 evolve（归档不阻塞循环，"
                    "但本轮被裁的 backtests 目录将无归档）", type(e).__name__, e)
        return "failed:%s" % type(e).__name__
    err = (proc.stderr or b"").decode("utf-8", "replace").strip()
    if proc.returncode != 0:
        log.warning("裁剪前归档非零退出 rc=%d：%s", proc.returncode, err[-400:] or "（无 stderr）")
        return "failed:rc%d" % proc.returncode
    out = (proc.stdout or b"").decode("utf-8", "replace").strip()
    log.info("裁剪前归档：%s", out.splitlines()[0] if out else "ok")
    return "ok"


def relax_ladder_tick(state):
    """放宽阶梯的**写端**驱动（D-129 P0-1）：每轮 cycle 收敛点推进一步。

    为什么挂在这里（**不是** `ceo_review.py`）：
      · `ceo_review.run_ceo_system_review()` 是**每日一次**（`last_ceo_review_date`
        同日直接跳过）⇒ 阶梯的"连续 50 轮零产出"会变成「连续 50 天」一级；
      · 本函数所在位置是 **evolve 节点返回之后、`st.save(state)` 之前** ——
        每轮 cycle 恰好一次，且此时 `state["validated_count"]` 已是本轮结果。

    职责边界（单一真源）：这里**只**算"本轮 cycle 号 + validated_count"，
    状态机的全部策略（50 轮触发 / 30 轮节流 / promoted 回退 / 终态）都在
    `relax_ladder.tick()` 里 —— 本文件不复制任何判据（D-071）。

    失败方向：阶梯故障**绝不影响主循环**，但必须可见（`log.warning` + digest 里留痕）。
    阶梯不推进 = level 停在原值 = 不放宽（fail-closed 方向，不会误放宽）。
    """
    try:
        import relax_ladder as _relax
        # evolve 节点在 return 之前已 `state["cycle"] += 1`，故刚跑完的那一轮是 cycle-1。
        cycle = int(state.get("cycle") or 0) - 1
        if cycle < 0:
            cycle = 0
        _st, note = _relax.tick(cycle, state.get("validated_count"))
        return str(note) if note else "ladder=?"
    except Exception as e:              # noqa: BLE001 —— 阶梯不许拖垮主循环
        log.warning("放宽阶梯写端失败（%s: %s）⇒ 本轮不推进（level 停在原值，"
                    "不会误放宽）；写端文件/环境需人工核查",
                    type(e).__name__, e)
        return "ladder=failed:%s" % type(e).__name__


def factor_miner_tick(state, ladder_note=""):
    """D-154 接线：每轮收敛点（阶梯推进之后）按独立预算调用 factor_miner。

    - `FACTOR_MINER_MODE=off` ⇒ 直接返回 ""，**不导入模块**（回退即设 off）；
    - lv6 终态（note 以 `ladder=terminal` 开头）⇒ 挖掘提升为优先：当日名额未用完即本轮执行；
      终态 note 改为**每日一次**摘要（不改 relax_ladder 状态机，只压缩 graph 侧重复刷屏）；
    - 任何异常只 log.warning（fail-closed：不入池），不拖垮主循环。
    """
    m = str(os.environ.get("FACTOR_MINER_MODE", "shadow") or "shadow").strip().lower()
    # D-154c：开源确定性吸收独立开关（默认 on）；两者都 off 才不导入模块
    om = str(os.environ.get("FACTOR_MINER_OSS_MODE", "on") or "on").strip().lower()
    terminal = str(ladder_note or "").startswith("ladder=terminal")
    if m == "off" and om == "off":
        return ""
    try:
        import factor_miner as _fm
        note = _fm.tick(state, terminal=terminal)
        if terminal:
            if _fm.lv6_digest_due():
                s = _fm.daily_summary()
                log.warning("放宽阶梯 lv6 终态（每日摘要）：搜索空间无解 → 已转向新因子挖掘[%s]："
                            "%d 个候选 / %d 个通过 / %d 个数据缺口 / LLM 调用 %d",
                            s["mode"], s["candidates"], s["passed"], s["gaps"], s["llm_calls"])
            else:
                log.debug("lv6 终态：今日摘要已出，本轮不重复")
        return note
    except Exception as e:              # noqa: BLE001 —— 挖掘不许拖垮主循环
        log.warning("factor_miner 接线失败（%s: %s）⇒ 本轮不挖掘（不入池）", type(e).__name__, e)
        return "miner=failed:%s" % type(e).__name__


def step(state):
    """执行当前节点一步：run → 压缩摘要 → 滚动裁剪 → 落盘 → 移动到下一节点。"""
    name = state["node"]
    fn = NODES.get(name)
    if fn is None:
        # 未知节点免疫（防崩溃风暴）：状态机必须对任意状态闭合。
        # 未注册的 next 目标一律降级回 strategy 并告警一次，
        # 绝不让进程进入 GraphError crashloop（audit 风暴教训的制度化）。
        log.error("未知节点 %s，降级到 strategy 继续", name)
        try:
            import notify
            notify.t3_heal(incident_type="closure_guard",
                           text=f"未知节点 {name} 已降级为 strategy(闭包守卫)")
        except Exception:  # noqa: BLE001 —— 告警失败不阻塞降级
            pass
        state["node"] = "strategy"
        st.save(state)
        return {"node": name, "next": "strategy",
                "digest": f"未知节点{name}已降级->strategy"}
    ctx = st.context(state)  # 进入节点的全部历史 = 滚动摘要（防爆）
    if name == "evolve":
        # R2：evolve 内部（禁区）会 `_prune_dirs(backtests)` ⇒ 先归档再让它裁。
        archive_before_evolve()
    _t0 = time.time()
    result = fn(state, ctx)
    _dt = time.time() - _t0
    if name == "evolve":
        # D-129 写端：每轮 cycle 收敛点（evolve 返回后）驱动放宽阶梯。
        # 摘要里带一行 `ladder=...`，让"阶梯到底有没有在动"每天都看得见（D-115）。
        _ladder_note = relax_ladder_tick(state)
        _miner_note = factor_miner_tick(state, _ladder_note)
        if _miner_note:
            _ladder_note = _ladder_note + "; " + _miner_note
        _prev = result.get("digest") or ""
        result = dict(result)
        result["digest"] = (_prev + "; " + _ladder_note) if _prev else _ladder_note
    digest = result.get("digest") or str(result)[:200]
    summary = st.summarize_node(name, digest, llm)
    st.append_summary(state, name, state["cycle"], summary)
    state["node"] = result.get("next") or DEFAULT_NEXT.get(name, "learn")
    st.save(state)
    log.info("[%s] %.1fs %s", name, _dt, digest)
    return result

DEFAULT_NEXT = {
    "learn": "knowledge", "knowledge": "strategy", "strategy": "backtest",
    "backtest": "analyze", "analyze": "challenge", "challenge": "optimize",
    "optimize": "control", "control": "evolve", "evolve": "strategy",
    "self_improve": "strategy", "audit": "strategy",
    # 2026-09-13 清理：移除已注销节点 critic/debate/reflection 的死配置
    # （NODES 无此三节点，历史 message.py 事故痕迹；残留会误导后人并稀释闭包守卫）
}

def run_cycle(state):
    """跑完一个完整循环（从当前节点直到再次到达 evolve 并跳转）。"""
    start_cycle = state["cycle"]
    steps = 0
    while True:
        was_evolve = state["node"] == "evolve"
        step(state)
        steps += 1
        if was_evolve and state["node"] in ("strategy", "learn"):
            break  # evolve 完成并已切换到下一循环
        if state["cycle"] != start_cycle:
            break
        if steps > 30:
            raise GraphError("单循环步数超限（图可能成环未收敛）")
    return steps
