"""宇宙排程到期自检与按月重生成（闸门 7，验收方 #29 三 / #37 二，2026-09-18）。

## 为什么必须存在（物理后果，非可选优化）

`state/universe_schedule.json` 的末桶 `t1 = 2026-10-01T00:00Z`；`agent/universe.py:279-283`
`bucket_at()` 在时刻超出覆盖范围时抛 `UniverseError`（"排程已过期，必须重新生成"）。
U5 翻 PIT 后，从那一刻起**每个 cycle 都会抛错、产不出任何候选**（PIT 明确绝不静默
退回单标的）。而 `build_universe_schedule.py` 此前**主流程零调用**（#29 实测 grep 空）
⇒ 若无人接线 = **定时停摆（自 2026-10-01T00:00Z）**。

本模块 = 主流程内的**无人值守自愈**（#29 三.1）：
    cycle 内到期自检 → 临近过期即**先刷数据**再重生成 → `universe.reload()` → 写日志；
    失败**响亮**（notify.alert_error + 抛 `UniverseError`），绝不静默跳到下一轮。

## ★D-121（2026-10-01）：上面这套自愈只覆盖了依赖链的一半，物理停机 5 小时

上面 docstring 预测的「定时停摆」真的发生了，**而且自愈没能挡住**。实测根因**不是**
重生成没跑，而是**重生成在结构上不可能成功**：

- `scripts/build_universe_schedule.py` 是 `data/universe_1d/1d/*.csv` 的**纯函数消费方**，
  而**全仓没有任何代码写这份数据**（一次性产物：`manifest.generated_at=
  2026-09-18T08:35:53`，107 个 CSV 的末 bar **全部**是 `2026-09-18`）。
- ⇒ 每个 cycle 都真跑了生成器、退出码 0、文件确实被重写、`generated_at` 在推进，
  而末桶 `t1` **恒为 2026-10-01T00:00Z**，纹丝不动。告警 30 分钟重发 66 次。
- 第二层缺陷：末桶 `t1 = next_month(t0)`，而 `t0` 只取到**数据末月** ⇒ 覆盖范围恒止于
  「数据末月的下一个月 1 日 00:00Z」⇒ **即使把数据刷到当月末，末桶 t1 仍是本月 1 日
  00:00Z，当天照样过不了墙**。这是每个自然月都会复发一段的结构性空洞。

⇒ 修法两端齐上：**①** 新增 `scripts/universe_1d_refresh.py`（增量补日线），
**②** `build_universe_schedule.py` 的 `t_list` 追加一个再平衡日（判据未放宽，
`build_bucket`/`selfcheck` 照旧把关）。本模块在两者之间接线。

## 纪律边界（D-121 已修订）

- `agent/universe.py` 仍**零改动**。
- ~~`scripts/build_universe_schedule.py` 零改动~~ ——
  **2026-10-01 解除**：该边界是 M1/M2 验收条件（#4 ⛔），不是永久禁令；
  而 00:00Z 的物理墙证明「不产出新桶」本身就是停机源。改动仅限 `build()` 里**多产一个
  再平衡日**与把失败原因落进 `coverage_gap`，**取数口径、排名口径、selfcheck 判据一律未动**
  （宪法 §84）。
- 生成器脚本路径解析顺序：`UNIVERSE_REGEN_SCRIPT` 环境变量 →
  `<trading根>/scripts/build_universe_schedule.py` → `<trading根>/../scripts/…`
  （工作区布局）。都找不到 ⇒ 响亮失败（self-heal 不可能时必须喊出来）。
- systemd timer（#29 三.2）为可选第二道，未实现 —— 主路径是本自检，生产侧部署
  属上线执行序，不在本批。

## 参数

- `UNIVERSE_REGEN_BUFFER_DAYS`（默认 3.0，#29 要求缓冲 ≥3 天）：
  `now >= 末桶.t1 - buffer` 即触发重生成。
"""
import logging
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import config
import universe

log = logging.getLogger(__name__)

BUFFER_DAYS_DEFAULT = 3.0

_BUILDER_NAME = "build_universe_schedule.py"
# ★D-121：数据刷新器。排程是数据的纯函数 ⇒ 不刷数据，重排程只是空转。
_REFRESHER_NAME = "universe_1d_refresh.py"


class RegenError(universe.UniverseError):
    """排程重生成失败。响亮失败：告警 + 抛出，绝不静默跳过。"""


def _buffer_days():
    raw = os.environ.get("UNIVERSE_REGEN_BUFFER_DAYS", "")
    try:
        v = float(raw)
        if v < 0:
            raise ValueError
        return v
    except ValueError:
        return BUFFER_DAYS_DEFAULT


def _script_path():
    """定位生成器脚本。返回绝对路径或 None（None = 找不到，调用方响亮失败）。"""
    env = os.environ.get("UNIVERSE_REGEN_SCRIPT", "").strip()
    if env:
        p = Path(env)
        return str(p.resolve()) if p.is_file() else None
    root = Path(config.BASE).resolve()
    for cand in (root / "scripts" / _BUILDER_NAME,
                 root.parent / "scripts" / _BUILDER_NAME):
        if cand.is_file():
            return str(cand)
    return None


def coverage_end():
    """当前排程的末桶 t1（aware UTC datetime）。文件缺失/损坏 ⇒ UniverseError。"""
    sched = universe.load_schedule()
    return sched["buckets"][-1]["_t1"]


def _fail(msg):
    """响亮失败：告警（每进程一次由 notify 节流）+ 抛 RegenError。"""
    log.error("宇宙排程重生成失败: %s", msg)
    try:
        import notify
        notify.alert_error(
            "🚨 宇宙排程重生成失败（闸门7 自愈失效）\n%s\n"
            "物理墙到达后引擎将无法产出候选（universe.bucket_at 抛 UniverseError）。"
            % msg)
    except Exception as _e:  # noqa: BLE001 —— 告警通道坏了也必须先抛
        log.error("重生成失败告警发送失败: %s", _e)
    raise RegenError("宇宙排程重生成失败: %s" % msg)


def _refresh_script_path():
    env = os.environ.get("UNIVERSE_REFRESH_SCRIPT", "").strip()
    if env:
        return env
    root = Path(config.BASE).resolve()
    for cand in (root / "scripts" / _REFRESHER_NAME,
                 root.parent / "scripts" / _REFRESHER_NAME):
        if cand.is_file():
            return str(cand)
    return None


def _refresh_data(now):
    """★D-121：在重排程**之前**把 `data/universe_1d/1d/*.csv` 增量补到最新收盘日线。

    为什么必须在这一步：排程生成器是这份数据的**纯函数**，而全仓**没有任何代码写这份
    数据**（一次性产物，生产 `manifest.generated_at=2026-09-18T08:35:53`、107 个 CSV 的
    末 bar 全是 09-18）。只重排程 ⇒ 每个 cycle 重算出同一个末桶 ⇒ 永远过不了墙
    （2026-10-01 实测：告警 30 分钟重发 66 次，每轮生成器退出码 0、文件确实被重写、
    `generated_at` 在推进，末桶 t1 纹丝不动）。**自愈链原本只覆盖了依赖的一半。**

    刷新失败**不直接判死**：数据刷新是新增的一环，它坏了不该让闸门彻底停摆
    （仍可能只差最后一个桶）。但它必须**显式降级**（铁律 14③：标来源 + log.warning），
    并把失败原因带进随后的重排程错误里，不许静默。
    """
    script = _refresh_script_path()
    if script is None:
        msg = ("找不到数据刷新脚本 %s（UNIVERSE_REFRESH_SCRIPT 未设；候选 "
               "<trading根>/scripts/ 与 <trading根>/../scripts/ 均不存在）"
               % _REFRESHER_NAME)
        log.warning("[UNIVERSE-REFRESH-MISSING] %s —— 继续重排程（数据可能已陈旧）", msg)
        return {"ok": False, "reason": msg}
    data_root = Path(config.D_DATA) / "universe_1d"
    # 热修 e13907-94662619a0c7：数据目录可能整体缺失（被清理/首次部署/磁盘恢复），
    # 此时刷新器无法落盘、build_universe_schedule.discover() 会直接抛
    # ScheduleError「数据目录不存在: .../universe_1d/1d」，自愈链在第一环断掉。
    # 调用刷新器前先确保目录存在，使其能从零重建日线 CSV；
    # 目录已存在时 mkdir(exist_ok=True) 是无操作，不改变任何取数/排程口径。
    (data_root / "1d").mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, script, "--data-root", str(data_root),
           "--sleep", str(float(getattr(config, "UNIVERSE_REFRESH_SLEEP", 0.2)))]
    log.warning("排程重生成前先刷新宇宙 1d 数据: %s", " ".join(cmd))
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    except Exception as exc:  # noqa: BLE001
        msg = "数据刷新子进程异常: %r" % (exc,)
        log.warning("[UNIVERSE-REFRESH-FAIL] %s", msg)
        return {"ok": False, "reason": msg}
    if proc.returncode != 0:
        msg = ("数据刷新退出码 %d（stderr 尾部: %s）"
               % (proc.returncode, (proc.stderr or "")[-400:]))
        log.warning("[UNIVERSE-REFRESH-FAIL] %s", msg)
        return {"ok": False, "reason": msg}
    log.info("宇宙 1d 数据刷新完成: %s", (proc.stdout or "").strip().splitlines()[-1:])
    return {"ok": True}


def _regenerate(now):
    script = _script_path()
    if script is None:
        _fail("找不到生成器脚本 %s（UNIVERSE_REGEN_SCRIPT=%r；候选 "
              "<trading根>/scripts/ 与 <trading根>/../scripts/ 均不存在）"
              % (_BUILDER_NAME, os.environ.get("UNIVERSE_REGEN_SCRIPT", "")))
    out_path = universe.schedule_path()
    data_root = Path(config.D_DATA) / "universe_1d"
    # ★D-121：顺序是硬约束 —— 排程是数据的纯函数，先刷数据再重排程，反过来是空转。
    refresh = _refresh_data(now)
    cmd = [
        sys.executable, script,
        "--out", out_path,
        "--data-root", str(data_root),
        "--lookback-d", str(getattr(config, "UNIVERSE_LOOKBACK_D", 30)),
        "--n", str(universe.desired_n_target() if hasattr(universe, "desired_n_target") else universe.n_target()),
    ]
    log.warning("排程临近过期，触发重生成: %s", " ".join(cmd))
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    except Exception as exc:  # noqa: BLE001
        _fail("生成器子进程异常: %r" % (exc,))
    if proc.returncode != 0:
        _fail("生成器退出码 %d（stderr 尾部: %s）"
              % (proc.returncode, (proc.stderr or "")[-400:]))

    # 重生成后必须能覆盖当前时刻 —— 不达标等同失败（绝不带病继续）
    universe.reload()  # universe.py:126 提供的缓存清除，正是为这个场景
    try:
        universe.bucket_at(now)
    except universe.UniverseError as exc:
        # D-121：把「数据刷新这一环的状态」一起写进失败原因。2026-10-01 那次事故的
        # 失败原因只说「重生成后仍不可用」，操作者看不出真正病根是**数据陈旧**。
        _fail("重生成后 bucket_at(%s) 仍不可用: %s ｜ 数据刷新: %s"
              % (now.isoformat(), exc,
                 refresh.get("reason") if not refresh.get("ok")
                 else "已执行（若仍失败说明数据本身不足以支撑覆盖，看 scripts/universe_1d_refresh.py 的 failed 清单）"))
    new_end = coverage_end()
    log.info("宇宙排程重生成完成: new_end=%s script=%s out=%s",
             new_end.isoformat(), script, out_path)
    return new_end


def ensure_coverage(now=None):
    """cycle 内到期自检入口。

    返回值：
      None            —— 未到期，无动作；
      datetime(新t1)  —— 已重生成并回装成功。
    文件缺失 ⇒ FIXED 模式合法态，记日志返回 None（PIT 模式下 universe 层会响亮）；
    文件损坏/校验失败/重生成失败 ⇒ **响亮**（告警 + RegenError）。
    """
    if now is None:
        now = universe.now_utc()
    path = universe.schedule_path()
    if not os.path.exists(path):
        # #40 二①（2026-09-18）：「缺失=合法」只对 FIXED 成立。PIT 模式下排程是
        # 唯一燃料（strategy 收敛点 select_for_cycle → load_schedule 必读），
        # 缺失就必须现在响亮（告警+RegenError），不能等 cycle 内 universe 层才炸、
        # 更不能沿用 FIXED 的静默跳过把停摆风险藏到 09-28。
        if universe.mode() == universe.MODE_FIXED:
            log.info("宇宙排程不存在（%s）—— FIXED 模式合法态，跳过自检", path)
            return None
        _fail("UNIVERSE_MODE=PIT 下宇宙排程缺失（%s）—— 排程是 PIT 的唯一燃料，"
              "缺失即响亮失败，绝不静默跳过（#37二 反控3 / #40 二①）" % path)
    end = coverage_end()  # 损坏 ⇒ UniverseError 直接抛（universe 层已响亮）
    threshold = end - timedelta(days=_buffer_days())
    if now < threshold:
        return None
    log.warning(
        "宇宙排程临近过期: 末桶t1=%s 缓冲=%.1f天 阈值=%s now=%s",
        end.isoformat(), _buffer_days(), threshold.isoformat(), now.isoformat())
    return _regenerate(now)
