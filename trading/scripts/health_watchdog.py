#!/usr/bin/env python3
"""外部健康看门狗 —— 地基审计 F-F 的补救（2026-09-12）；D134 扩展为可执行看门狗。

## 为什么需要它（这条是第一性原理，不是补丁）

实测：自 cycle ≈1166（2026-09-11 凌晨）起，**三条独立子系统链路同时静默停摆**
（终审拒绝记录、结构拒绝台账、自进化改动），而主循环**照常满速运行了约 29 小时、
250 轮，没有任何告警**。

`_reject`（写 `rejected_at_gate` / `structure_reject` 的唯一入口）定义在
`_final_gate` 内部，`_final_gate` 又只在有候选进入终审时被调用 ——
所以"拒绝记录不再增长"与"管线没有候选可审"是同一件事。
**系统对自己的停滞完全没有观测能力。**

前任那次"用错 journalctl 服务名 → 空输入 → `grep -c` 得 0 → 误判 R² 门禁休眠"
是同一类病的轻症。**故此看门狗必须独立于被监控进程**：主循环死了、卡了、
或语义上停摆了，它都要能发现并报警。

## D134 扩展（E1–E5，02 §3）

在既有只读巡检（C1–C3 事件）之上**加**进程级动作：
- **C0 服务存活**：`systemctl is-active trading-agent` ∈ {inactive,failed} **连续 2 次** ⇒ 重启候选
  （activating/deactivating 不计，110min 回收空窗不误判，见 TC-04/TC-31）；
- **C4 心搏**：`logs/agent.log`(+`.1`) 最后 `循环完成` 距今 > `WATCHDOG_STALL_S=5400s` ⇒ 重启候选；
- **C5 维护标记** `state/watchdog.pause` 存在 ⇒ 不动作；**C5b 未布防** `state/watchdog.armed`
  缺失 ⇒ 不动作（WSL 重启不复活服务）；**C6 关机中** `systemctl is-system-running`
  ∈ {stopping,offline,maintenance} ⇒ 跳过；**C7 日志不可读** 连续 3 次 ⇒ 仅事件 unreadable；
- **动作只在 `--apply` 且命中 C0/C4 时执行**：`pause/armed/关机` 检查 → 冷却 300s →
  30min 内 <3 次 → `restart_fn`（默认 `sudo -n systemctl restart trading-agent`）→
  写 `evolution/watchdog.jsonl`（有界 5000） + `state/watchdog.json`；超限 ⇒ 记 escalated 并
  **熔断**（此后不再自动动作，直到人工删除 `state/watchdog.escalated`——**删除即自动恢复**，
  以该文件存在性为唯一真源，状态里的 escalated 残留会被自动清除）；
- **默认不发 LLM、不发 Telegram**（`--notify` 仅人工排障保留）。
- **E5**：C1 基准快照**只在 cycle 推进时重写**（否则停滞期间 `at` 被每轮刷新 ⇒ C1 永不累积到 45min）。

## 设计纪律

1. **只读**除动作外：不写 `state/state.json`、种群、台账。动作副作用有界且留痕。
2. **判据是"不该安静的地方安静了"**，而不是"某处报错"——后者自己会进日志。
3. **阈值必须可解释**，且默认值取自实测分布（见各项注释），不拍脑袋。

用法：
    python3 scripts/health_watchdog.py                 # 只打印（计划，不动作）
    python3 scripts/health_watchdog.py --json          # 机器可读（计划，不动作）
    python3 scripts/health_watchdog.py --apply         # 命中 C0/C4 且满足门禁 ⇒ 执行重启
    python3 scripts/health_watchdog.py --notify        # 异常时发 Telegram（人工排障用）

退出码：0=健康；1=有告警（未动作或计划动作）；2=自身读不到状态；10=已执行动作。
单元 SuccessExitStatus 必须同步 `0 1 2 10`（不许把 10 洗成 0）。
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_AGENT = _HERE.parent / "agent"
for _p in (str(_AGENT), str(_AGENT / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config  # noqa: E402

SNAP_PATH = Path(os.environ.get("HEALTH_WATCHDOG_SNAP", "/tmp/health_watchdog_snap.json"))
# 上次**已通知**的告警签名 —— 用于「条件不变就不重复打扰」（见 _alert_signature）
NOTIFY_STATE_PATH = Path(os.environ.get(
    "HEALTH_WATCHDOG_NOTIFY_STATE", "/tmp/health_watchdog_notified.json"))

# ── D134 可执行看门狗的持久化与开关（env 可注入，便于单测指向 tmp；绝不默认写运行态） ──
_STATE = Path(config.D_STATE)
_EVOLUTION = Path(config.D_EVOLUTION)
_LOGS = Path(config.BASE) / "logs"
WD_STATE_PATH = Path(os.environ.get("HEALTH_WATCHDOG_STATE", str(_STATE / "watchdog.json")))
WD_JSONL_PATH = Path(os.environ.get("HEALTH_WATCHDOG_JSONL", str(_EVOLUTION / "watchdog.jsonl")))
WD_PAUSE = Path(os.environ.get("HEALTH_WATCHDOG_PAUSE", str(_STATE / "watchdog.pause")))
WD_ARMED = Path(os.environ.get("HEALTH_WATCHDOG_ARMED", str(_STATE / "watchdog.armed")))
WD_ESCALATED = Path(os.environ.get("HEALTH_WATCHDOG_ESCALATED", str(_STATE / "watchdog.escalated")))

# 默认阈值（依据见各检查项注释）
DEF_STALL_CYCLES = 50        # 既无终审拒绝、又无晋升的连续轮数上限
# ⚠️ 2026-09-12 标定修正：原值 1800s(30min) 注释称"≈5 轮 @335s"，
# 但实测一轮约 **14 分钟**（840s）⇒ 30 分钟只够 2 轮，`trials_ledger` 等
# 每轮才写的信标会**系统性误报**（实测出现「已 32 分钟未更新(>30)」）。
# 改为 3600s(60min) ≈ 4 轮，留出正常抖动余量。
DEF_BEACON_AGE_S = 3600
# C1 循环停滞的判定窗口（秒）。原实现是"与上次巡检相比 cycle 未推进"，
# 而巡检间隔约一轮时长 ⇒ **几乎每轮都会误报**（实测 8 小时 69 条告警行）。
# 改为"在连续 stall_minutes 内始终未推进"才报。
DEF_STALL_MINUTES = 45

# D134 动作阈值
DEF_LOOP_STALL_S = int(os.environ.get("WATCHDOG_STALL_S", "5400"))     # C4 循环完成心搏
DEF_RESTART_COOLDOWN_S = int(os.environ.get("WATCHDOG_COOLDOWN_S", "300"))
DEF_MAX_RESTARTS_WINDOW = int(os.environ.get("WATCHDOG_MAX_RESTARTS", "3"))
DEF_RESTART_WINDOW_S = 1800                                            # 30min 风暴窗
# 重启后宽限期：刚重启的进程还没跑完第一轮，C4 的"最后循环完成"仍是旧值；
# 若不设宽限，慢轮（实测 p95=408s、max=970s）> 冷却 300s 会被再杀一次，形成重启风暴。
DEF_POST_RESTART_GRACE_S = int(os.environ.get("WATCHDOG_POST_RESTART_GRACE_S", "1200"))
DEF_C0_CONSEC = 2                                                     # C0 连续确认
DEF_LOG_UNREADABLE_CONSEC = 3                                         # C7 连续确认
WATCHDOG_JSONL_CAP = 5000

_LOOP_DONE_MARK = "循环完成"


def _read_json(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _write_json_atomic(p, obj):
    try:
        p = Path(p)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(p.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
        os.replace(tmp, p)
        return True
    except OSError:
        return False


def _age(p):
    try:
        return time.time() - os.path.getmtime(p)
    except OSError:
        return None


def _max_cyc_of(ledger):
    """取台账里"最后活动轮次"。兼容 dict（值可能是 int 或带 last_cyc 的 dict）。"""
    best = None
    if isinstance(ledger, dict):
        for v in ledger.values():
            c = None
            if isinstance(v, dict):
                c = v.get("last_cyc")
            elif isinstance(v, int):
                c = v
            if isinstance(c, int) and (best is None or c > best):
                best = c
    return best


# ── 外部探测（只读；systemctl 不可用时返回 None，不误判） ──

def _run(cmd, timeout=5.0):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout or "").strip()
    except Exception:  # noqa: BLE001 —— 无 systemctl（Windows）/超时 ⇒ 未知
        return None


def _service_state():
    return _run(["systemctl", "is-active", "trading-agent"])


def _system_running():
    return _run(["systemctl", "is-system-running"])


def _tail_lines(p, n):
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.readlines()[-n:]
    except OSError:
        return None


def _parse_ts(line):
    """解析行首 `YYYY-MM-DD HH:MM:SS[,mmm]`（agent.log 格式）→ epoch 秒。"""
    if len(line) < 19:
        return None
    head = line[:19]
    try:
        return datetime.strptime(head, "%Y-%m-%d %H:%M:%S").timestamp()
    except ValueError:
        return None


def _loop_done_age(log_dir):
    """最后一条 `循环完成` 距今秒数。

    - 在 agent.log / agent.log.1 尾部找最后一条含 `循环完成` 的行并解析其时间戳；
    - 有日志但尾部无该行 / 时间戳不可解析 ⇒ 回落该文件 mtime（避免误判为停滞）；
    - 两个日志都不可用 ⇒ None（由 C4 记 info、C7 记 unreadable）。
    """
    newest_mtime_age = None
    for name in ("agent.log", "agent.log.1"):
        p = Path(log_dir) / name
        if not p.exists():
            continue
        a = _age(p)
        if a is not None and (newest_mtime_age is None or a < newest_mtime_age):
            newest_mtime_age = a
        lines = _tail_lines(p, 4000)
        if not lines:
            continue
        for line in reversed(lines):
            if _LOOP_DONE_MARK in line:
                ts = _parse_ts(line)
                if ts is not None:
                    return max(0.0, time.time() - ts)
                break  # 找到标志行但时间戳不可解析 → 用 mtime
    return newest_mtime_age


def _logs_readable(log_dir):
    for name in ("agent.log", "agent.log.1"):
        p = Path(log_dir) / name
        try:
            if p.exists():
                with open(p, "rb") as f:
                    f.read(1)
                return True
        except OSError:
            continue
    return False


def collect():
    st = _read_json(config.D_STATE / "state.json", {}) or {}
    pop = _read_json(config.D_EVOLUTION / "population.json", []) or []
    se = _read_json(config.D_EVOLUTION / "self_evolution.json", []) or []
    r = {
        "cycle": st.get("cycle"),
        "node": st.get("node"),
        "generation": st.get("generation"),
        "population_size": st.get("population_size"),
        "validated_count": st.get("validated_count"),
        "state_age_s": _age(config.D_STATE / "state.json"),
        "rejected_at_gate_max": _max_cyc_of(st.get("rejected_at_gate") or {}),
        "locked_tested_n": len(st.get("locked_tested") or {}),
        "structure_reject_max": _max_cyc_of(st.get("structure_reject") or {}),
        "self_evolution_max": max(
            [int(x.get("cycle")) for x in se
             if isinstance(x, dict) and str(x.get("cycle", "")).isdigit()] or [None]
        ) if isinstance(se, list) and se else None,
        "self_evolution_n": len(se) if isinstance(se, list) else 0,
        "validated_n": sum(1 for e in pop if isinstance(e, dict)
                           and e.get("status") == "validated"),
        "ledger_age_s": _age(config.D_EVOLUTION / "trials_ledger.jsonl"),
        "archive_age_s": _age(config.BASE / "research_archive" / "latest.json"),
        "main_pid_alive": _pid_alive(),
        # D134 新探测
        "service_state": _service_state(),
        "system_running": _system_running(),
        "loop_done_age_s": _loop_done_age(_LOGS),
        "logs_readable": _logs_readable(_LOGS),
        "pause_exists": WD_PAUSE.exists(),
        "armed_exists": WD_ARMED.exists(),
    }
    return r


def _pid_alive():
    """主进程是否在跑（辅证；不作为唯一判据 —— 看门狗要在进程死了时也能报）。"""
    me = os.getpid()
    try:
        for d in os.listdir("/proc"):
            if not d.isdigit():
                continue
            pid = int(d)
            if pid == me:
                continue
            try:
                with open("/proc/%d/cmdline" % pid, "rb") as f:
                    cmd = f.read().decode("utf-8", "replace")
            except OSError:
                continue
            if "trading/agent/main.py" in cmd:
                return True
    except OSError:
        # 非 Linux（如本地 Windows）→ 视为未知，返回 None 而不是 False
        return None
    return False


def evaluate(d, prev, stall_cycles, beacon_age_s):
    alerts, infos = [], []
    # 2026-09-13 审计 P1-2 修复：C1 引用的 stall_minutes 此前未定义（NameError），
    # 停滞场景整轮崩溃且退出码被 SuccessExitStatus 洗白
    stall_minutes = DEF_STALL_MINUTES
    cyc = d.get("cycle")
    if not isinstance(cyc, int):
        return ["读不到 state.cycle —— 状态文件缺失/损坏"], infos

    # C1 循环停滞（★ 2026-09-12 重新标定；E5：快照只在推进时重写）
    if prev and isinstance(prev.get("cycle"), int) and isinstance(prev.get("at"), (int, float)):
        mins = (time.time() - float(prev["at"])) / 60.0
        if cyc <= prev["cycle"]:
            if mins >= stall_minutes:
                alerts.append("C1 循环停滞：%.0f 分钟未推进（上次 %s → 现在 %s，阈值 %.0f 分钟）"
                              % (mins, prev["cycle"], cyc, stall_minutes))
    else:
        infos.append("C1 无上次快照，跳过推进比对")

    # C2 活性信标：每轮必写的文件是否跟上
    if d.get("state_age_s") is not None and d["state_age_s"] > beacon_age_s:
        alerts.append("C2 state.json 已 %.0f 分钟未更新（>%.0f 分钟）"
                      % (d["state_age_s"] / 60.0, beacon_age_s / 60.0))
    for name, key in (("trials_ledger.jsonl", "ledger_age_s"),
                      ("research_archive/latest.json", "archive_age_s")):
        a = d.get(key)
        if a is None:
            infos.append("C2 %s 不存在（可能尚未生成）" % name)
        elif a > beacon_age_s:
            alerts.append("C2 %s 已 %.0f 分钟未更新（>%.0f 分钟）"
                          % (name, a / 60.0, beacon_age_s / 60.0))

    # C3 子系统静默（F-F 类）：逐链距离当前 cycle 的轮数
    for label, key in (("终审拒绝记录(rejected_at_gate)", "rejected_at_gate_max"),
                       ("结构拒绝台账(structure_reject)", "structure_reject_max"),
                       ("自进化改动(self_evolution)", "self_evolution_max")):
        m = d.get(key)
        if m is None:
            infos.append("C3 %s 无任何记录" % label)
            continue
        gap = cyc - m
        if gap > stall_cycles:
            alerts.append("C3 %s 已 %d 轮无活动（>%d）—— 属 F-F 型静默停摆"
                          % (label, gap, stall_cycles))

    # ── D134 新增 ──
    # C0 服务存活：inactive/failed 连续 DEF_C0_CONSEC 次才报（110min 回收空窗 + RestartSec≈10s）
    svc = d.get("service_state")
    if svc in ("inactive", "failed"):
        streak = d.get("svc_bad_streak")
        if isinstance(streak, int) and streak >= DEF_C0_CONSEC:
            alerts.append("C0 服务未运行：systemctl is-active=%s（连续 %d 次）" % (svc, streak))
        else:
            infos.append("C0 服务未运行一次（%s），待连续 %d 次确认" % (svc, DEF_C0_CONSEC))
    elif svc in ("activating", "deactivating"):
        infos.append("C0 服务过渡态=%s（不计）" % svc)

    # C4 心搏：最后 循环完成 距今超 WATCHDOG_STALL_S（5400s）
    la = d.get("loop_done_age_s")
    if la is None:
        infos.append("C4 无可用『循环完成』日志（见 C7）")
    elif la > DEF_LOOP_STALL_S:
        alerts.append("C4 循环心搏停滞：最后『循环完成』已 %.0f 分钟（>%.0f 分钟，age_s=%.0f）"
                      % (la / 60.0, DEF_LOOP_STALL_S / 60.0, la))

    # C7 日志不可读：连续 DEF_LOG_UNREADABLE_CONSEC 次
    lr_streak = d.get("log_unreadable_streak")
    if d.get("logs_readable") is False and isinstance(lr_streak, int) \
            and lr_streak >= DEF_LOG_UNREADABLE_CONSEC:
        alerts.append("C7 日志不可读：agent.log/.1 均不可用（连续 %d 次）" % lr_streak)

    # C5 / C5b / C6（信息项；动作在 decide_actions 里跳过）
    if d.get("pause_exists"):
        infos.append("C5 维护标记存在（state/watchdog.pause）⇒ 跳过动作")
    if d.get("armed_exists") is False:
        infos.append("C5b 未布防（state/watchdog.armed 缺失）⇒ 不动作（WSL 重启不复活服务）")
    sr = d.get("system_running")
    if sr in ("stopping", "offline", "maintenance"):
        infos.append("C6 关机中(%s) ⇒ 跳过全部动作" % sr)

    # INFO 产出跨度（历史 92% 轮次本就 0 晋升，单独报警会噪声淹没）
    infos.append("INFO 种群 %s 条 / validated %s 条 / 锁定集记账 %s 条"
                 % (d.get("population_size"), d.get("validated_n"), d.get("locked_tested_n")))

    # C5 进程存活（辅证）
    if d.get("main_pid_alive") is False:
        alerts.append("C5 主进程 main.py 未在运行")
    elif d.get("main_pid_alive") is None:
        infos.append("C5 无法判定进程存活（非 Linux 环境）")

    return alerts, infos


# ── D134 动作决策（纯函数；测试缝见 02 §3.5） ──

def decide_actions(alerts, d, flags):
    """把告警映射为**动作计划**（不含 IO/执行）。

    flags 需含：armed / pause / escalated / system_running / now /
    last_restart_at / restarts_in_window / cooldown_s / max_restarts / window_s。
    只有命中 C0/C4 才可能是 restart；其余检查（C1/C2/C3/C7）仅事件。
    """
    restart_reasons = [a for a in alerts if a.startswith("C0") or a.startswith("C4")]
    if not restart_reasons:
        return []
    if flags.get("pause"):
        return [{"action": "paused", "reasons": ["state/watchdog.pause 存在"]}]
    if not flags.get("armed"):
        return [{"action": "not_armed", "reasons": ["state/watchdog.armed 缺失"]}]
    if flags.get("system_running") in ("stopping", "offline", "maintenance"):
        return [{"action": "skip", "reasons": ["system_running=%s" % flags.get("system_running")]}]
    if flags.get("escalated"):
        return [{"action": "escalated_hold",
                 "reasons": ["熔断中：需人工删除 state/watchdog.escalated"]}]
    now = flags.get("now", time.time())
    last = flags.get("last_restart_at")
    cool = flags.get("cooldown_s", DEF_RESTART_COOLDOWN_S)
    if isinstance(last, (int, float)) and (now - last) < cool:
        return [{"action": "cooldown", "wait_s": round(cool - (now - last), 1),
                 "reasons": restart_reasons}]
    # 重启后宽限期：只压 C4（旧日志心搏），C0（进程真死）不享受宽限。
    if isinstance(last, (int, float)) and restart_reasons and all(
            r.startswith("C4") for r in restart_reasons):
        grace = flags.get("post_restart_grace_s", DEF_POST_RESTART_GRACE_S)
        if (now - last) < grace:
            return [{"action": "post_restart_wait",
                     "wait_s": round(grace - (now - last), 1),
                     "reasons": restart_reasons}]
    n = flags.get("restarts_in_window", 0)
    mx = flags.get("max_restarts", DEF_MAX_RESTARTS_WINDOW)
    if n >= mx:
        return [{"action": "escalate",
                 "reasons": ["%d 次重启 / %ds 窗口 ≥ %d"
                             % (n, flags.get("window_s", DEF_RESTART_WINDOW_S), mx)]}]
    return [{"action": "restart", "reasons": restart_reasons}]


def _count_window(wd, now, window=DEF_RESTART_WINDOW_S):
    arr = [t for t in (wd.get("restarts") or [])
           if isinstance(t, (int, float)) and (now - t) <= window]
    return len(arr)


def _count_streak(d, wd, key, bad):
    return int(wd.get(key, 0)) + 1 if bad else 0


def run_once(d, prev, wd, flags, restart_fn=None, now=None, execute=True):
    """单轮决策 + （可选）执行。返回 (exit_code, alerts, infos, actions, effects, wd)。

    `execute=False` 仅规划（不调用 restart_fn、不落任何 effect 的副作用），供干跑/单测。
    连续态（C0 2 次、C7 3 次）由 wd 持久化，跨轮累积。
    """
    now = time.time() if now is None else now
    wd = dict(wd or {})
    svc = d.get("service_state")
    wd["svc_bad_streak"] = _count_streak(d, wd, "svc_bad_streak", svc in ("inactive", "failed"))
    wd["log_unreadable_streak"] = _count_streak(
        d, wd, "log_unreadable_streak", d.get("logs_readable") is False)
    dd = dict(d)
    dd["svc_bad_streak"] = wd["svc_bad_streak"]
    dd["log_unreadable_streak"] = wd["log_unreadable_streak"]

    alerts, infos = evaluate(dd, prev, int(flags.get("stall_cycles", DEF_STALL_CYCLES)),
                             float(flags.get("beacon_age_s", DEF_BEACON_AGE_S)))
    fl = dict(flags)
    fl["now"] = now
    if fl.get("system_running") is None:
        fl["system_running"] = d.get("system_running")
    if fl.get("last_restart_at") is None:
        fl["last_restart_at"] = wd.get("last_restart_at")
    fl["restarts_in_window"] = _count_window(wd, now, fl.get("window_s", DEF_RESTART_WINDOW_S))
    actions = decide_actions(alerts, dd, fl)

    effects = []
    exit_code = 1 if alerts else 0
    for act in actions:
        a = act.get("action")
        if a == "restart":
            if not execute or restart_fn is None:
                continue
            ok, msg = restart_fn()
            if ok:
                wd["last_restart_at"] = now
                wd.setdefault("restarts", []).append(now)
                wd["last_action"] = "restart"
                effects.append({"event": "restart", "ok": True, "msg": msg,
                                "cycle": d.get("cycle"), "reasons": act.get("reasons", []),
                                "loop_done_age_s": d.get("loop_done_age_s"),
                                "age_s": d.get("loop_done_age_s"), "at": now})
                exit_code = 10
            else:
                effects.append({"event": "restart_failed", "ok": False, "msg": msg,
                                "cycle": d.get("cycle"), "reasons": act.get("reasons", []),
                                "at": now})
                exit_code = 1
        else:
            effects.append({"event": a, "cycle": d.get("cycle"),
                            "reasons": act.get("reasons", []),
                            "wait_s": act.get("wait_s"), "at": now})
            if a == "escalate":
                wd["escalated"] = True
            if alerts:
                exit_code = 1

    if execute and any(a.startswith("C1") for a in alerts):
        effects.append({"event": "stalled", "cycle": d.get("cycle"), "at": now})
    if execute and any(a.startswith("C7") for a in alerts):
        effects.append({"event": "unreadable", "cycle": d.get("cycle"), "at": now})
    if execute and wd.get("last_action") == "restart" and not actions and not alerts:
        effects.append({"event": "recovered", "cycle": d.get("cycle"), "at": now})
        wd["last_action"] = "recovered"
    return exit_code, alerts, infos, actions, effects, wd


def _append_bounded_jsonl(path, obj, cap=WATCHDOG_JSONL_CAP):
    try:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = []
        if path.exists():
            with open(path, encoding="utf-8") as f:
                lines = f.readlines()
        lines.append(json.dumps(obj, ensure_ascii=False) + "\n")
        if len(lines) > cap:
            lines = lines[-cap:]
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(lines)
    except OSError:
        pass


def _default_restart():
    """默认重启动作（sudo -n 免密；单元 NoNewPrivileges=false 才可提权）。"""
    try:
        r = subprocess.run(["sudo", "-n", "systemctl", "restart", "trading-agent"],
                           capture_output=True, text=True, timeout=60)
        return r.returncode == 0, ((r.stderr or "") + (r.stdout or "")).strip()[:400]
    except Exception as e:  # noqa: BLE001
        return False, str(e)


def _build_flags(d, wd, now=None):
    now = time.time() if now is None else now
    return {
        "armed": WD_ARMED.exists(),
        "pause": WD_PAUSE.exists(),
        "escalated": WD_ESCALATED.exists(),
        "system_running": d.get("system_running"),
        "now": now,
        "last_restart_at": wd.get("last_restart_at"),
        "restarts_in_window": _count_window(wd, now),
        "cooldown_s": DEF_RESTART_COOLDOWN_S,
        "max_restarts": DEF_MAX_RESTARTS_WINDOW,
        "window_s": DEF_RESTART_WINDOW_S,
    }


def _maybe_write_snapshot(prev, d):
    """E5：只在 cycle 推进（或首轮）时重写 C1 基准快照；停滞期保留旧 at 以便累积。"""
    cur = d.get("cycle")
    if not isinstance(cur, int):
        return
    if prev is None or not isinstance(prev.get("cycle"), int) or cur > prev["cycle"]:
        try:
            SNAP_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(SNAP_PATH, "w", encoding="utf-8") as f:
                json.dump({"cycle": cur, "at": time.time()}, f)
        except OSError:
            pass


def main(argv=None, restart_fn=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--notify", action="store_true", help="异常时经 notify 发消息（人工排障）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--apply", action="store_true",
                    help="命中 C0/C4 且满足门禁 ⇒ 执行重启（默认只计划不动作）")
    ap.add_argument("--stall-cycles", type=int, default=DEF_STALL_CYCLES)
    ap.add_argument("--beacon-age-s", type=float, default=DEF_BEACON_AGE_S)
    ap.add_argument("--no-snapshot", action="store_true", help="不写/不读上次快照")
    ap.add_argument("--no-state", action="store_true",
                    help="不读写 watchdog.json（干跑用，避免写运行态）")
    a = ap.parse_args(argv)

    d = collect()
    prev = None
    if not a.no_snapshot:
        prev = _read_json(SNAP_PATH)
    wd = {} if a.no_state else (_read_json(WD_STATE_PATH, {}) or {})
    # D134 H2：熔断以 state/watchdog.escalated 文件为唯一真源；文件不存在即视为已解除，
    # 否则 wd["escalated"] 会残留 ⇒ 人工删文件后仍永久 escalated_hold。
    if not WD_ESCALATED.exists() and wd.get("escalated"):
        wd["escalated"] = False
    flags = _build_flags(d, wd)
    flags["stall_cycles"] = a.stall_cycles
    flags["beacon_age_s"] = a.beacon_age_s

    if a.apply:
        exit_code, alerts, infos, actions, effects, wd = run_once(
            d, prev, wd, flags, restart_fn=restart_fn or _default_restart, execute=True)
        if not a.no_state:
            for e in effects:
                _append_bounded_jsonl(WD_JSONL_PATH, e)
            _write_json_atomic(WD_STATE_PATH, wd)
            if wd.get("escalated"):
                try:
                    WD_ESCALATED.parent.mkdir(parents=True, exist_ok=True)
                    WD_ESCALATED.touch()
                except OSError:
                    pass
    else:
        exit_code, alerts, infos, actions, effects, wd = run_once(
            d, prev, wd, flags, restart_fn=None, execute=False)

    if a.json:
        print(json.dumps({"state": d, "alerts": alerts, "infos": infos, "actions": actions},
                         ensure_ascii=False, indent=1))
    else:
        print("健康看门狗 @ %s%s" % (time.strftime("%Y-%m-%d %H:%M:%S"),
                                     " [APPLY]" if a.apply else " [DRY]"))
        print("  cycle=%s node=%s 种群=%s validated=%s 服务=%s"
              % (d.get("cycle"), d.get("node"), d.get("population_size"),
                 d.get("validated_n"), d.get("service_state")))
        print("  最近活动轮次: 终审拒绝=%s 结构拒绝=%s 自进化=%s"
              % (d.get("rejected_at_gate_max"), d.get("structure_reject_max"),
                 d.get("self_evolution_max")))
        for i in infos:
            print("  · %s" % i)
        if alerts:
            print("  ⚠️ 告警 %d 条:" % len(alerts))
            for x in alerts:
                print("    - %s" % x)
        else:
            print("  ✅ 无告警")
        if actions:
            print("  ▶ 计划动作:")
            for x in actions:
                print("    - %s %s" % (x.get("action"), x.get("reasons")))
        for e in effects:
            print("  ✍ 已记 %s" % e.get("event"))

    if not a.no_snapshot:
        _maybe_write_snapshot(prev, d)

    # ── 通知抑制：**条件不变就不重复打扰**（2026-09-12，用户明确反馈"消息轰炸"）──
    if alerts and a.notify:
        try:
            import hashlib
            import re as _re
            _norm = sorted(_re.sub(r"\d+", "#", x).split("（")[0].strip() for x in alerts)
            _sig = hashlib.sha256("\n".join(_norm).encode("utf-8")).hexdigest()[:16]
            _prev = (_read_json(NOTIFY_STATE_PATH) or {}).get("sig")
            if _sig == _prev:
                print("  (告警内容与上次相同，已抑制通知 —— 条件不变不重复打扰)")
            else:
                import notify
                notify.send("🩺【健康看门狗告警】cycle=%s node=%s\n%s"
                            % (d.get("cycle"), d.get("node"),
                               "\n".join("· " + x for x in alerts)))
                try:
                    NOTIFY_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
                    with open(NOTIFY_STATE_PATH, "w", encoding="utf-8") as f:
                        json.dump({"sig": _sig, "at": time.time()}, f)
                except OSError:
                    pass
        except Exception as e:  # noqa: BLE001 —— 发不出去也不能让看门狗本身崩
            print("  (notify 发送失败: %s)" % e, file=sys.stderr)
    elif a.notify:
        try:
            _prev = (_read_json(NOTIFY_STATE_PATH) or {}).get("sig")
            if _prev:
                import notify
                notify.send("✅【健康看门狗】告警已全部恢复（cycle=%s）" % d.get("cycle"))
                try:
                    with open(NOTIFY_STATE_PATH, "w", encoding="utf-8") as f:
                        json.dump({"sig": "", "at": time.time()}, f)
                except OSError:
                    pass
        except Exception:  # noqa: BLE001
            pass

    if not isinstance(d.get("cycle"), int):
        return 2
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
