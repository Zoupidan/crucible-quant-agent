"""主入口：加载磁盘状态 → 运行 State Graph → 异常自愈/告警/退出交给 systemd。

用法:
  python3 main.py --once     # 跑完一个完整循环后退出（验收/调试用）
  python3 main.py            # 常驻循环（systemd 用）
  python3 main.py --status   # 打印当前状态
  python3 main.py --reset    # 清空状态从头开始（知识库等产物保留）
"""
import argparse
import json
import logging
import logging.handlers
import os
from pathlib import Path
import sys
import time
import traceback

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AGENT_DIR)
sys.path.insert(0, os.path.join(AGENT_DIR, "nodes"))

import graph
import llm
import llm_backup  # noqa: F401  D-017 备用通道：导入即对 llm.chat 挂载熔断包装
import notify
import state as st
from config import CYCLE_SLEEP_S, D_EVOLUTION, D_LOGS, D_STATE, UPTIME_LIMIT_MIN, ensure_dirs

_IMPORT_D_STATE = D_STATE
PLANNED_RECYCLE_MAX_AGE_S = 600

T0 = time.time()

def setup_logging():
    ensure_dirs()
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    fh = logging.handlers.RotatingFileHandler(D_LOGS / "agent.log",
                                              maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logging.basicConfig(level=logging.INFO, handlers=[fh, sh])
    return logging.getLogger("main")

log = setup_logging()

def uptime_minutes():
    return (time.time() - T0) / 60

def ceo_sleep_seconds():
    """CYCLE_SLEEP 由审计层(CEO)动态决定：evolution/ceo_sleep.json 覆盖默认值。

    每轮循环后重新读取，不需要重启进程；文件缺失/非法时回退到 config 默认值。
    """
    try:
        rec = st.read_json(D_EVOLUTION / "ceo_sleep.json", {}) or {}
        s = int(rec.get("sleep_s", CYCLE_SLEEP_S) or 0)   # D-125: 显式 0 不再被 `or` 吞掉
        if 0 <= s <= 3600:                                # D-125: 下限 5s→0s（用户令：线上不要任何休眠）
            return s
    except Exception:  # noqa: BLE001
        pass
    return CYCLE_SLEEP_S

def _planned_recycle_flag_path():
    if D_STATE != _IMPORT_D_STATE:
        return Path(D_STATE) / "planned_recycle.flag"
    import config
    return Path(getattr(config, "D_STATE", D_STATE)) / "planned_recycle.flag"


def _write_planned_recycle_flag(now_ts=None):
    flag = _planned_recycle_flag_path()
    try:
        flag.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ts": float(time.time() if now_ts is None else now_ts),
            "at": st.now_iso(),
            "reason": "uptime_limit_recycle",
            "uptime_limit_min": UPTIME_LIMIT_MIN,
        }
        st.write_json_atomic(flag, payload)
    except Exception as e:  # noqa: BLE001 —— 回收标记写失败不阻断正常退出
        log.warning("写入计划回收标记失败(%s): %s", flag, e)


def startup_notify(state):
    """进程启动通知（限频 6 小时，防 crashloop 刷屏）。

    2026-09-11 精简：本进程有**设计上的 110 分钟主动回收**（见 main 循环末尾），
    原 30 分钟限频等于每 110 分钟必发一条"进程启动"——纯运维噪音，用户明确反馈
    属"废话"。现提高至 6 小时限频，并压缩成单行：日常回收不再刷屏，
    但进程若真在异常重启，6 小时内仍会被看见。
    D-140：若检测到新鲜的 `D_STATE/planned_recycle.flag`（<=600s），消费并跳过启动通知。
    进度信息由每天 8:00 的 CEO 日报统一承载，不需在此重复。
    """
    import datetime as dt
    flag = _planned_recycle_flag_path()
    if flag.exists():
        is_fresh = False
        age_s = None
        try:
            raw = flag.read_text(encoding="utf-8").strip()
            ts_val = None
            if raw.startswith("{"):
                data = json.loads(raw)
                if isinstance(data, dict) and data.get("ts") is not None:
                    ts_val = float(data["ts"])
            elif raw:
                ts_val = float(raw)
            if ts_val is None:
                ts_val = flag.stat().st_mtime
            age_s = time.time() - ts_val
            is_fresh = -60.0 <= age_s <= PLANNED_RECYCLE_MAX_AGE_S
        except Exception as e:  # noqa: BLE001
            log.warning("读取计划回收标记失败(%s): %s", flag, e)
        finally:
            try:
                flag.unlink(missing_ok=True)
            except Exception:  # noqa: BLE001
                pass
        if is_fresh:
            log.info("检测到新鲜计划内存回收标记(age=%.1fs <= %ds)，跳过启动通知",
                     age_s, PLANNED_RECYCLE_MAX_AGE_S)
            return
        log.info("计划内存回收标记已过期或无效(age=%s)，已清理并正常发送启动通知", age_s)

    now = dt.datetime.now(dt.timezone.utc)
    last = state.get("last_startup_notify")
    if last and (now - dt.datetime.fromisoformat(last)).total_seconds() < 21600:
        return
    notify.send(f"🔁 进程启动 c{state['cycle']} node={state['node']}", silent=True)
    state["last_startup_notify"] = st.now_iso()
    st.save(state)

def _write_error_hotfix(state, e):
    """把反复失败的节点错误写成 hotfix 任务，交给 self_improve(CEO执行层)处理。

    返回:
      "new"       -> 新错误，已交给 CEO，不打扰人
      "pending"   -> 已有同类任务在处理中，继续交给 CEO
      "escalate"  -> 同类任务此前已被 CEO 标记 failed，升级通知人
    """
    import hashlib
    node = state["node"]
    task = (f"节点 {node} 连续失败需修复: {type(e).__name__}: {e}。"
            "请定位代码/数据/配置问题并修复；禁止修改禁区文件与直接改 state.json。")
    tid = hashlib.md5(task.encode("utf-8")).hexdigest()[:12]
    hotfix_file = D_EVOLUTION / "audit_hotfixes.json"
    recs = st.read_json(hotfix_file, [])
    for r in recs:
        if r.get("task") == task and r.get("status") == "pending":
            return "pending"
        if r.get("task") == task and r.get("status") == "failed":
            return "escalate"
    recs.append({
        "id": f"e{state.get('cycle', '?')}-{tid}",
        "cycle": state.get("cycle"),
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "task": task,
        "status": "pending",
        "source": "main_error",
    })
    st.write_json_atomic(hotfix_file, recs[-50:])
    return "new"


def _d060_quota_exhausted() -> bool:
    """只读检查 self_improve D-060 日闸预算是否已耗尽。"""
    try:
        from nodes import self_improve as _si
        return bool(_si._quota_exhausted())
    except Exception:  # noqa: BLE001
        return False


def handle_cycle_error(state, e):
    """节点级自愈：连续失败≤2 次原地重试；超过则先交给 CEO/self_improve 修复，
    CEO 也修不了（同类任务已 failed）或 D-060 耗尽仍连续失败才升级通知人。"""
    node = state["node"]
    state.setdefault("errors", {})
    state["errors"][node] = state["errors"].get(node, 0) + 1
    n = state["errors"][node]
    log.error("节点 %s 第 %d 次失败: %s", node, n, e)
    log.error("%s", traceback.format_exc())  # 2026-09-13 审计：DEBUG 级使堆栈永不落盘
    if n <= 2:
        time.sleep(60 * n)
        return  # 原节点重试
    level = _write_error_hotfix(state, e)
    quota_exhausted = _d060_quota_exhausted()
    if level == "escalate":
        notify.alert_error(f"cycle {state['cycle']} 节点 {node} 连续{n}次失败，"
                           f"且CEO/self_improve未解决，升级到董事会\n"
                           f"{type(e).__name__}: {e}")
    elif n >= 5 and (n in (5, 15, 30) or n % 15 == 0):
        notify.alert_error(f"cycle {state['cycle']} 节点 {node} 连续{n}次失败"
                           f"(hotfix={level}, D-060耗尽={quota_exhausted})，升级到董事会\n"
                           f"{type(e).__name__}: {e}")
    else:
        log.info("节点 %s 连续失败(第%d次)，已交给CEO/self_improve修复(hotfix=%s, D-060耗尽=%s)，暂不打扰董事会",
                 node, n, level, quota_exhausted)
    if quota_exhausted:
        # D-060 日闸耗尽时切入 self_improve 会立即 0s 跳过并回到死节点形成 crash-loop；
        # 改为重置到 strategy 让主循环跳出死节点。
        log.warning("D-060 日闸预算已耗尽，跳过 self_improve 并将节点重置为 strategy "
                    "(原失败节点=%s, 第%d次, cycle=%s)", node, n, state.get("cycle"))
        state["node"] = "strategy"
    else:
        # 把状态机指向 self_improve，避免重启后继续在同一坏节点 crash-loop
        state["node"] = "self_improve"
    st.save(state)
    time.sleep(15)
    sys.exit(1)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="只跑一个完整循环")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--daily-report", action="store_true", help="立即生成并发送CEO早8点投研日报")
    args = ap.parse_args()

    if args.daily_report:
        import daily_report
        s = st.load()
        ok = daily_report.check_and_run_daily_report(s, force=True)
        print(f"CEO Daily Report sent: {ok}")
        return

    if args.status:
        s = st.load()
        print(f"node={s['node']} cycle={s['cycle']} generation={s['generation']} "
              f"knowledge={s['knowledge_count']} profitable={len(s['profitable'])} "
              f"best_sharpe={s['best_sharpe']} llm={llm.stats()}")
        try:
            import token_usage
            t = token_usage.summary()
            print(f"token统计: 自{t['since']} 调用{t['calls']}次(无明细{t['unknown_calls']}) "
                  f"输入{t['input']:,} 输出{t['output']:,} 推理{t['reasoning']:,} "
                  f"缓存读{t['cache_read']:,} 总计{t['total_tokens']:,}")
            for m, v in sorted(t["by_model"].items(), key=lambda x: -x[1]["calls"])[:5]:
                print(f"  {m}: {v['calls']}次 {v['input']:,}in/{v['output']:,}out")
        except Exception as e:  # noqa: BLE001
            print(f"token统计不可用: {e}")
        print("summaries:")
        for x in s["summaries"]:
            print(f"  [{x['cycle']}|{x['node']}] {x['text'][:100]}")
        return

    if args.reset:
        os.environ["TRADING_ALLOW_REGRESS"] = "1"   # 显式重置允许回退
        st.save(st.default_state())
        log.info("状态已重置")

    state = st.load()
    startup_notify(state)
    log.info("启动: node=%s cycle=%s G%s", state["node"], state["cycle"], state["generation"])

    # D134 T1：工单账本启动恢复（单消费者：上轮 claimed/running 全部回 open）。
    # TICKETS_ENABLED=0（默认/shadow 未开）时整块跳过，不建目录、不写文件、零副作用。
    if os.environ.get("TICKETS_ENABLED", "0") != "0":
        try:
            import ticket_store
            from config import D_STATE
            ticket_store.init({"state_dir": str(D_STATE), "evolution_dir": str(D_EVOLUTION)})
            _n_ts = ticket_store.resume_all()
            if _n_ts:
                log.info("ticket_store: 恢复 %d 张中断工单回 open", _n_ts)
            try:  # D134 T7：影子启动导入五通道存量 pending（幂等；源只读）
                import tickets_adapters
                _imp = tickets_adapters.import_pending()
                if _imp:
                    log.info("ticket_store: 影子导入存量 %s", _imp)
            except Exception as _e_imp:  # noqa: BLE001
                log.warning("ticket_store 影子导入失败（不阻塞）: %s", _e_imp)
        except Exception as _e_ts:  # noqa: BLE001 —— 账本故障不得阻塞主循环
            log.warning("ticket_store 启动恢复失败（不阻塞主循环）: %s", _e_ts)

    # 2026-09-13 审计修复：SIGTERM 兜底——systemd stop/restart 此前直接杀死进程，
    # finally 落盘与退出日志全部跳过。捕获后保存状态再退出（丢失上限=当前节点进度）。
    def _graceful_exit(signum, frame):
        log.info("收到信号 %s，保存状态后退出", signum)
        try:
            st.save(state)
        except Exception as _e:  # noqa: BLE001
            log.error("SIGTERM 保存状态失败: %s", _e)
        sys.exit(0)

    try:
        import signal as _signal
        _signal.signal(_signal.SIGTERM, _graceful_exit)
    except (ValueError, OSError, AttributeError):  # noqa: BLE001 —— 非主线程/平台限制
        pass

    while True:
        try:
            # 每日早 8 点自主触发 CEO 24小时日报
            try:
                import daily_report
                daily_report.check_and_run_daily_report(state)
            except Exception as _e_dr:
                log.warning("CEO日报定时触发异常: %s", _e_dr)

            # 每日系统评估（2026-09-18 用户裁定）：CEO 审查回报与产出 -> bug 定位
            # -> 授权修复并下发 hotfix 队列 -> self_improve 执行 + 自动 git commit
            try:
                import ceo_review
                ceo_review.run_ceo_system_review(state)
            except Exception as _e_cr:
                log.warning("CEO系统评估定时触发异常: %s", _e_cr)

            # 闸门7（验收方 #29 三，2026-09-18）：宇宙排程到期自检 ——
            # 临近末桶 t1（默认缓冲 3 天）即重生成 + universe.reload()；
            # 失败响亮（模块内 alert_error + 抛 RegenError，向上传播进
            # handle_cycle_error），绝不静默跳到下一轮 —— 否则 2026-10-01T00:00Z
            # 起每个 cycle 必抛 UniverseError（定时停摆）。
            import universe_regen
            universe_regen.ensure_coverage()

            if args.once:
                steps = graph.run_cycle(state)
                log.info("循环完成(%d步)。--once 模式退出。", steps)
                break
            _c0 = time.time()
            _steps = graph.run_cycle(state)
            # D134 H1：运行期回收孤儿工单（claimed/running 心跳超 TICKET_STALE_S）。
            # 仅 TICKETS_ENABLED!=0；失败只告警，不阻塞主循环。
            if os.environ.get("TICKETS_ENABLED", "0") != "0":
                try:
                    import ticket_store
                    _n_stale = ticket_store.tick_stale()
                    if _n_stale:
                        log.info("ticket_store: tick_stale 回收 %d 张孤儿工单", _n_stale)
                except Exception as _e_st:  # noqa: BLE001
                    log.warning("ticket_store.tick_stale 失败（不阻塞）: %s", _e_st)
            # 执行总监改码后请求重启：立即退出让 systemd 用新代码拉起
            _restart_file = D_EVOLUTION / "restart_requested.json"
            if _restart_file.exists():
                log.info("检测到self_improve重启请求，退出交systemd")
                try:
                    _restart_file.unlink(missing_ok=True)
                except Exception:  # noqa: BLE001
                    pass
                break
            _sleep_s = ceo_sleep_seconds()
            log.info("循环完成 cycle=%s steps=%d 用时=%.0fs，休眠 %ds 后继续",
                     state["cycle"], _steps, time.time() - _c0, _sleep_s)
            time.sleep(_sleep_s)
        except KeyboardInterrupt:
            log.info("手动中断")
            break
        except SystemExit:
            raise
        except Exception as e:  # noqa: BLE001 —— 所有未知异常进自愈/告警逻辑
            handle_cycle_error(state, e)
        finally:
            st.save(state)
        # Worker 隔离：进程存活超过上限，主动干净退出，systemd 拉起全新进程（防内存膨胀）
        if uptime_minutes() > UPTIME_LIMIT_MIN:
            log.info("存活超 %d 分钟，主动回收进程", UPTIME_LIMIT_MIN)
            _write_planned_recycle_flag()
            break

    log.info("进程退出，llm stats=%s", llm.stats())

if __name__ == "__main__":
    main()
