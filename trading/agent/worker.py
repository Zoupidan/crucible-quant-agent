"""回测 Worker：以独立子进程运行（进程隔离，防内存泄漏）。

v3：数据集分片并行（第一性原理：旧瓶颈=单进程逐策略串行 + 同份数据每策略重载）。
- 按 (symbol,tf) 分片：每个子进程只加载一份数据并算完该数据集全部策略
  → 消除重复加载，N 个数据集 N 路并行（multiprocessing 纯标准库，D-006 ✓）
- rotation 模板保持父进程串行（跨品种横截面，不适合分片）
- 输出 done.json / results.csv 格式与 v2 完全一致；结果按原 specs 顺序排列

用法: python3 worker.py <specs.json> <outdir>
"""
import csv
import json
import logging
import multiprocessing
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import BACKTEST_TIMEOUT_S, LOCKED_FRACTION, MIN_BARS_PER_TF, window_rows  # noqa: E402
import config  # noqa: E402   （并行开关在函数内直读，保证运行时配置生效）

BUDGET_S = 15 * 60
PER_STRATEGY_TIMEOUT_S = 240  # 单策略回测硬超时（防1m大数据集因子计算拖垮整批）
# 2026-09-18 路线丙：行窗口已收敛到 config.TF_WINDOW_ROWS（单一真源），
# 本模块不再自行截断（截断点分散是"留出集失效"的根因，见 config.py 注释）。
# 进程池单次等待硬上限：分片预算+单策略超时+余量。Pool 子进程被 OOM killer 杀死后
# map/imap 会永久阻塞在信号量上（实测 c1457/c1465/c1467/c1469 因此吃满外层 1200s），
# 必须显式 deadline 兜底，把"整批挂死"降级为"未完成项记错误"。
# 关键约束：worker 自身的兜底 deadline 必须**严格小于**父进程硬超时 BACKTEST_TIMEOUT_S，
# 否则父进程总先 SIGKILL 进程组（e1737 事故：1200s 击杀），worker 的 deadline 永远来不及
# 触发，done.json 写不出 → 整批结果全丢、断点续跑失效、连续失败。留 90s 余量落盘并退出。
POOL_WAIT_TIMEOUT_S = min(BUDGET_S + PER_STRATEGY_TIMEOUT_S + 120,
                          max(60.0, BACKTEST_TIMEOUT_S - 90))
log = logging.getLogger("worker")


def in_forked_child(mp=None):
    """本进程是不是某个进程池的 fork 子进程。

    D-130（2026-11-03 真机实测）：**不能用 `current_process().name` 判断** —— `fork` 会把
    `"MainProcess"` 这个名字原样继承给子进程，于是外层池（按分片）的每个 worker 都会以为
    自己是主进程、再 fork 一层内层池（按 spec）⇒ 进程爆炸、`outer pool deadline exceeded`
    （实测 24/24 全败）。`parent_process()` 才是可靠判据：主进程 None，fork 子进程非 None。

    单独成函数是为了让判据可被测试直接钉住（`tests/test_d130_worker_nesting.py`）。
    """
    if mp is None:
        import multiprocessing as mp  # noqa: PLC0415
    try:
        return mp.parent_process() is not None
    except (AttributeError, ValueError):
        # 极老的 multiprocessing 没有 parent_process，或进程已退出：保守当作"在子进程里"
        # ⇒ 不开内层池（宁慢不炸）。
        return True


def _pool_run_with_deadline(pool, fn, items, deadline_s, desc):
    """imap_unordered + 自适应 deadline 的 map 替代品。

    正常路径语义与 pool.map 等价（除乱序返回）；一旦有 worker 死亡/挂起，
    超时后 terminate 池并把未完成项标记为错误，绝不无限等待。
    返回 `(results, completed_all, reason)`——`reason` 为空表示全部完成；
    否则是 `timeout(..)` 或 `Type: msg`（D-130c：超时与异常必须分开报，
    否则会像旧版一样把 pickle 失败伪装成 "deadline exceeded"）。
    """
    it = pool.imap_unordered(fn, items, chunksize=1)
    results = []
    t0 = time.time()
    hard_deadline = t0 + deadline_s
    try:
        while len(results) < len(items):
            r = it.next(timeout=max(1.0, hard_deadline - time.time()))
            results.append(r)
    except multiprocessing.TimeoutError:
        log.error("pool_deadline_exceeded %s done=%d/%d elapsed=%.1fs —— terminate 池",
                  desc, len(results), len(items), time.time() - t0)
        pool.terminate()
        return results, False, "timeout(%.0fs)" % (time.time() - t0)
    except Exception as e:  # noqa: BLE001 —— 单项异常由 fn 自捕获；此处防 imap 迭代器断裂
        # D-130c：异常与超时必须分开报——此前一律被调用方改写成 "deadline exceeded"，
        # 导致真因（如 pickle 失败）在日志里完全不可见（D-071 同型）。
        log.error("pool_iter_failed %s: %s: %s", desc, type(e).__name__, e)
        pool.terminate()
        return results, False, "%s: %s" % (type(e).__name__, e)
    return results, True, ""

def execute(specs, outdir, timeout=BACKTEST_TIMEOUT_S):
    """批量执行回测（子进程隔离），返回 results 列表。供 optimize/control 等节点复用。"""
    import subprocess as _sp
    os.makedirs(outdir, exist_ok=True)
    specs_path = os.path.join(outdir, "specs.json")
    with open(specs_path, "w", encoding="utf-8") as f:
        json.dump(specs, f, ensure_ascii=False)
    proc = _sp.Popen([sys.executable, __file__, specs_path, str(outdir)],
                     stdout=_sp.PIPE, stderr=_sp.PIPE, text=True,
                     start_new_session=True)
    try:
        _out, err = proc.communicate(timeout=timeout)
    except _sp.TimeoutExpired:
        # 杀整个进程组：Pool 孙进程不杀会变孤儿继续吃内存，放大后续批次不稳定
        import signal as _signal
        try:
            os.killpg(os.getpgid(proc.pid), _signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        _out, err = proc.communicate()
        raise RuntimeError(
            f"worker 超时({timeout}s，已击杀进程组)；stderr尾部: {(err or '')[-500:]}")
    if proc.returncode != 0:
        raise RuntimeError(f"worker exit={proc.returncode}: {err[-500:]}")
    with open(os.path.join(outdir, "done.json"), encoding="utf-8") as f:
        return json.load(f).get("results", [])


def _shard_key(spec):
    """数据集分片键：rotation 横截面单独成片（父进程串行），其余按 (symbol,tf)。"""
    if spec.get("template") == "rotation":
        return ("__rotation__",)
    return (spec.get("symbol", "?"), spec.get("tf", "1d"))


def group_shards(specs):
    """稳定分组：保持首次出现顺序，返回 [(key, [(idx, spec), ...]), ...]。"""
    order, groups = [], {}
    for i, s in enumerate(specs):
        k = _shard_key(s)
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append((i, s))
    return [(k, groups[k]) for k in order]


def _meta(i, s):
    out = {"idx": i}
    for k in ("template", "tf", "rationale"):
        if k in s:
            out[k] = s[k]
    return out


def _run_rotation_spec(idx, spec):
    import rotation
    try:
        closes = rotation.load_universe(spec.get("universe_n", 30))
        metrics = rotation.run_rotation(closes, spec)
        return {"idx": idx, "symbol": "CROSS-SECTIONAL",
                "data_note": f"fresh:_okx_perp[{len(closes)}币]",
                **{k: spec[k] for k in ("template", "params", "rationale") if k in spec},
                **metrics}
    except Exception as e:  # noqa: BLE001
        return {**_meta(idx, spec), "error": f"{type(e).__name__}: {e}"}


_SHARED_ROWS = None
_SHARED_SYM = None
_SHARED_NOTE = None
_SHARED_TF = None
_SHARED_SHARD_T0 = None


def _eval_item_worker(item):
    """子进程并发执行单策略回测（利用 Linux fork 零拷贝共享行情数据）。"""
    i, s = item
    global _SHARED_ROWS, _SHARED_SYM, _SHARED_NOTE, _SHARED_TF, _SHARED_SHARD_T0
    import backtest_lib
    if _SHARED_SHARD_T0 and (time.time() - _SHARED_SHARD_T0) > BUDGET_S:
        return {**_meta(i, s), "symbol": _SHARED_SYM, "tf": _SHARED_TF,
                "error": "shard budget exceeded (parallel)"}
    t0 = time.time()
    try:
        m = backtest_lib.run_backtest(_SHARED_ROWS, s, compute_state_edge=True)
        elapsed = time.time() - t0
        if elapsed > 60:  # 记录耗时超过60秒的策略
            log.warning("slow_strategy idx=%d elapsed=%.1fs template=%s symbol=%s tf=%s",
                       i, elapsed, s.get("template", "?"), _SHARED_SYM, _SHARED_TF)
        return {"idx": i, "symbol": _SHARED_SYM, "data_note": _SHARED_NOTE,
                **{k: s[k] for k in ("template", "params", "rationale") if k in s},
                **m}
    except Exception as e:
        elapsed = time.time() - t0
        log.error("strategy_failed idx=%d elapsed=%.1fs error=%s template=%s symbol=%s tf=%s",
                 i, elapsed, f"{type(e).__name__}: {e}", s.get("template", "?"), _SHARED_SYM, _SHARED_TF)
        return {**_meta(i, s), "symbol": _SHARED_SYM, "tf": _SHARED_TF,
                "error": f"{type(e).__name__}: {e}"}


def _run_shard(args):
    """子进程入口：加载数据集一次，算完该数据集全部策略。结果按 idx 对齐回原顺序。"""
    key, items = args
    sym, tf = key[0], key[1]
    shard_t0 = time.time()
    win = window_rows(tf)
    try:
        import data
        rows, note = data.get_bars(sym, tf, window=win)
    except Exception as e:  # noqa: BLE001 —— 整片数据失败=该片全部报错，不拖垮其他分片
        msg = f"{type(e).__name__}: {e}"
        return [{**_meta(i, s), "symbol": sym, "error": msg} for i, s in items]
    min_bars = MIN_BARS_PER_TF.get(tf, 200)
    if not rows or "unavailable" in note or "unsupported" in note:
        msg = f"数据不可用({note})"
        return [{**_meta(i, s), "symbol": sym, "error": msg} for i, s in items]
    if len(rows) < min_bars:
        msg = f"K线不足: {len(rows)}<{min_bars}({note})"
        return [{**_meta(i, s), "symbol": sym, "error": msg} for i, s in items]

    # 行窗口已在**数据边界**统一施加（config.TF_WINDOW_ROWS 单一真源，2026-09-18 路线丙）。
    # 此处不再自行截断：backtest_lib 的 search 段与终审 locked 段必须拿到**同一个 rows**，
    # 否则"锁定段从未进入 search 视野"的留出集不变量会被打破（1m/5m 实测搜索段 100% 落入锁定段）。
    # len(rows) >= win ⇒ 窗口已生效（读取被限制在 win 行），标注供审计核对。
    if len(rows) >= win:
        note = f"{note}[win:{win}]"

    # ── v5.0 §2.5.1：Fork 前 CoW 预热（必须早于内层 ctx.Pool 创建）────────────────
    # Linux fork 下子进程通过操作系统页表**零拷贝**继承已冻结的 DatasetCtx（连 IPC 都不需要），
    # 分片内全部出场变体共享同一份 opens/highs/lows/closes/atr14/states/cvd/funding。
    # search 段与全量段**都**要预热：run_backtest(mode="search") 会物理截断锁定段，截断后的
    # rows 是另一个内容指纹，不预热就等于每个子进程各自冷算一遍（预热收益直接归零）。
    # Windows（spawn）下无 CoW，本调用只把主进程缓存填热，无副作用、可安全调用。
    try:
        import backtest_lib
        backtest_lib.warm_dataset_ctx(rows[:int(len(rows) * (1 - LOCKED_FRACTION))], sym)
        backtest_lib.warm_dataset_ctx(rows, sym)
    except Exception as e:  # noqa: BLE001 —— 预热失败只降级为冷算，绝不拖垮整片
        log.warning("dataset_ctx_warm_failed symbol=%s tf=%s error=%s",
                    sym, tf, f"{type(e).__name__}: {e}")

    # 算力拉满：如果系统支持 fork（Linux 环境）且为主进程分派单分片，支持在分片内多进程并发跑变体
    import multiprocessing as mp
    can_fork = hasattr(mp, "get_all_start_methods") and "fork" in mp.get_all_start_methods()
    # D-130（2026-11-03 真机实测）：**嵌套判定不能看进程名**。
    # `fork` 会把 `current_process().name`（"MainProcess"）原样继承给子进程 ⇒ 原来这行让
    # **外层池的每个分片 worker 又 fork 一层内层池**（外层按分片、内层按 spec 同时开）：
    # 实测 09:36 打开 `WORKER_PARALLEL=on` 后 `outer pool deadline exceeded`、24/24 全败。
    is_main = not in_forked_child(mp)
    max_p = getattr(config, "WORKER_MAX_PROCS", 0) or (os.cpu_count() or 2)
    n_workers = min(len(items), max_p)

    if can_fork and is_main and len(items) > 1 and n_workers > 1 and getattr(config, "WORKER_PARALLEL", "auto") != "off":
        global _SHARED_ROWS, _SHARED_SYM, _SHARED_NOTE, _SHARED_TF, _SHARED_SHARD_T0
        _SHARED_ROWS = rows
        _SHARED_SYM = sym
        _SHARED_NOTE = note
        _SHARED_TF = tf
        _SHARED_SHARD_T0 = shard_t0
        ctx = mp.get_context("fork")
        log.info("parallel_start symbol=%s tf=%s items=%d workers=%d", sym, tf, len(items), n_workers)
        t0 = time.time()
        with ctx.Pool(processes=n_workers) as pool:
            pool_out, done_all, why = _pool_run_with_deadline(
                pool, _eval_item_worker, items, POOL_WAIT_TIMEOUT_S, f"inner {sym}@{tf}")
        results = list(pool_out)
        if not done_all:
            done_idx = {r.get("idx") for r in results if isinstance(r, dict)}
            results.extend({**_meta(i, s), "symbol": sym, "tf": tf,
                            "error": "inner pool %s" % (why or "incomplete")}
                           for i, s in items if i not in done_idx)
        log.info("parallel_done symbol=%s tf=%s elapsed=%.1fs", sym, tf, time.time() - t0)
        return results

    import backtest_lib
    out = []
    strategy_t0 = time.time()
    log.info("serial_start symbol=%s tf=%s items=%d", sym, tf, len(items))
    for idx, (i, s) in enumerate(items):
        shard_elapsed = time.time() - shard_t0
        if shard_elapsed > BUDGET_S:
            log.warning("shard_budget_exceeded symbol=%s tf=%s elapsed=%.1fs remaining=%d",
                       sym, tf, shard_elapsed, len(items) - idx)
            out.append({**_meta(i, s), "symbol": sym, "tf": tf,
                        "error": "shard budget exceeded"})
            continue
        strat_elapsed = time.time() - strategy_t0
        if strat_elapsed > PER_STRATEGY_TIMEOUT_S:
            log.warning("per_strategy_timeout symbol=%s tf=%s idx=%d elapsed=%.1fs",
                       sym, tf, i, strat_elapsed)
            out.append({**_meta(i, s), "symbol": sym, "tf": tf,
                        "error": f"per-strategy timeout ({PER_STRATEGY_TIMEOUT_S}s)"})
            strategy_t0 = time.time()
            continue
        try:
            t0 = time.time()
            m = backtest_lib.run_backtest(rows, s, compute_state_edge=True)
            elapsed = time.time() - t0
            if elapsed > 60:
                log.warning("slow_strategy idx=%d elapsed=%.1fs template=%s symbol=%s tf=%s",
                           i, elapsed, s.get("template", "?"), sym, tf)
            out.append({"idx": i, "symbol": sym, "data_note": note,
                        **{k: s[k] for k in ("template", "params", "rationale") if k in s},
                        **m})
        except Exception as e:  # noqa: BLE001 —— 单个策略失败不拖垮整片
            elapsed = time.time() - t0
            log.error("strategy_failed idx=%d elapsed=%.1fs error=%s template=%s symbol=%s tf=%s",
                     i, elapsed, f"{type(e).__name__}: {e}", s.get("template", "?"), sym, tf)
            out.append({**_meta(i, s), "symbol": sym, "tf": tf,
                        "error": f"{type(e).__name__}: {e}"})
        strategy_t0 = time.time()
    log.info("serial_done symbol=%s tf=%s items=%d elapsed=%.1fs", sym, tf, len(items), time.time() - shard_t0)
    return out


def _run_shard_indexed(payload):
    """外层进程池的任务入口（**必须是模块级函数**）。

    D-130c（2026-11-03 实测）：它原先定义在 `_run_batch` 内部（局部函数）。
    `multiprocessing.Pool` 的任务队列要经 pickle 投递 `(fn, item)`，而 **pickle 无法序列化
    局部函数** —— 实测 `AttributeError: Can't pickle local object
    '_run_batch.<locals>._run_shard_indexed'`。异常发生在 feeder 线程里被吞掉，主线程只看
    到"池没交回结果"，于是被下面 `not done_all` 分支误标成 `outer pool deadline exceeded`
    （D-071 同型：文案与事实不符）。提到模块级后即可正常 pickle。
    """
    si, sh = payload
    return si, _run_shard(sh)


def _parallel_enabled(n_shards):
    mode = config.WORKER_PARALLEL
    max_procs = config.WORKER_MAX_PROCS
    if mode == "off":
        return False
    if mode == "on":
        return n_shards > 1
    procs = max_procs or (os.cpu_count() or 2)
    return n_shards > 1 and procs >= 2   # auto：2核心以上都启用并行

def main():
    # 2026-09-13 审计：worker 子进程从未配置 logging → 全部 INFO 级日志（worker_start/
    # serial_start/shard_done 等）走 lastResort 静默丢弃，父进程 capture 的 stderr
    # 在超时取证时为空（c1499 三连超时无任何现场）。此处补基本配置。
    if not logging.getLogger().handlers:
        logging.basicConfig(stream=sys.stderr, level=logging.INFO,
                            format="%(asctime)s %(levelname)s %(name)s %(message)s")
    specs_path, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    with open(specs_path, encoding="utf-8") as f:
        specs = json.load(f)
    t0 = time.time()
    log.info("worker_start specs=%d path=%s", len(specs), specs_path)

    shards = group_shards(specs)
    results = [None] * len(specs)

    rot_items = next((items for k, items in shards if k == ("__rotation__",)), [])
    data_shards = [(k, items) for k, items in shards if k != ("__rotation__",)]

    # rotation 先行（父进程串行，横截面逻辑不适合多进程切分）
    for i, s in rot_items:
        if time.time() - t0 > BUDGET_S:
            results[i] = {"idx": i, "error": "worker budget exceeded"}
            continue
        results[i] = _run_rotation_spec(i, s)

    n_procs = max(2, min(len(data_shards), config.WORKER_MAX_PROCS or (os.cpu_count() or 2)))
    mode = "parallel" if (data_shards and _parallel_enabled(len(data_shards))) else "serial"
    log.info("batch specs=%d shards=%d mode=%s procs=%d",
             len(specs), len(data_shards), mode, n_procs if mode == "parallel" else 1)
    if data_shards and _parallel_enabled(len(data_shards)):
        import multiprocessing as mp
        ctx = mp.get_context("fork")   # Linux fork：子进程零拷贝继承，启动开销最小
        indexed = [(si, sh) for si, sh in enumerate(data_shards)]

        with ctx.Pool(processes=min(len(data_shards), n_procs)) as pool:
            outs, done_all, why = _pool_run_with_deadline(
                pool, _run_shard_indexed, indexed, POOL_WAIT_TIMEOUT_S, "outer")
        for r in outs:
            si, shard_out = r
            _t1 = time.time()
            for item in shard_out:
                results[item["idx"]] = item
            key = data_shards[si][0]
            errs = sum(1 for x in shard_out if "error" in x)
            log.info("shard_done %s@%s items=%d err=%d %.1fs",
                     key[0], key[1], len(shard_out), errs, time.time() - _t1)
        if not done_all:
            finished = {si for si, _o in outs}
            for si, (key, items) in enumerate(data_shards):
                if si not in finished:
                    log.error("outer_pool_incomplete shard %s@%s items=%d 未完成（%s），全部记错误",
                              key[0], key[1], len(items), why or "incomplete")
                    for i, _s in items:
                        results[i] = {"idx": i, "symbol": key[0], "tf": key[1],
                                      "error": "outer pool %s" % (why or "incomplete")}
    else:
        for sh in data_shards:
            if time.time() - t0 > BUDGET_S:
                for i, _s in sh[1]:
                    results[i] = {"idx": i, "error": "worker budget exceeded"}
                continue
            _t1 = time.time()
            for r in _run_shard(sh):
                results[r["idx"]] = r
            errs = sum(1 for r in sh[1] if False)  # serial path: counted via results below
            log.info("shard_done_serial %s@%s %.1fs", sh[0][0], sh[0][1], time.time() - _t1)

    results = [r for r in results if r is not None]
    fields = ["idx", "template", "symbol", "tf", "params", "total_return",
              "sharpe", "is_sharpe", "oos_sharpe", "oos_total_return",
              "oos_trades", "oos_max_drawdown", "degradation",
              "bh_sharpe", "bh_total_return", "excess_sharpe", "beta",
              "up_capture", "down_capture", "cvar5", "worst5_bars", "ppy",
              "max_drawdown", "trades", "win_rate", "exposure", "regime",
              "data_note", "rationale", "error"]
    with open(os.path.join(outdir, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in results:
            r = dict(r)
            r["params"] = json.dumps(r.get("params", {}), ensure_ascii=False)
            if isinstance(r.get("worst5_bars"), list):
                r["worst5_bars"] = json.dumps(r["worst5_bars"])
            if isinstance(r.get("regime"), dict):
                r["regime"] = json.dumps(r["regime"], ensure_ascii=False)
            w.writerow(r)
    elapsed = time.time() - t0
    log.info("batch_done specs=%d ok=%d elapsed=%.1fs out=%s",
             len(specs), sum(1 for r in results if "error" not in r),
             elapsed, outdir)
    with open(os.path.join(outdir, "done.json"), "w", encoding="utf-8") as f:
        json.dump({"done": True, "elapsed_s": round(elapsed, 1),
                   "specs": len(specs), "ok": sum(1 for r in results if "error" not in r),
                   "results": results}, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
