# -*- coding: utf-8 -*-
"""D-130 契约锁：worker 的进程池嵌套判定。

真机事故（2026-11-03 09:36）：把 `WORKER_PARALLEL=on` 打开后 backtest 24/24 全败，
错误是 `outer pool deadline exceeded`。根因是内层池的"是否主进程"守卫用的是
`current_process().name == "MainProcess"`，而 `fork` 会把这个名字继承给子进程 ⇒
外层池（按分片）的每个 worker 又 fork 了一层内层池（按 spec）⇒ 进程爆炸。

判据改成 `parent_process() is not None`，并在此机械锁死：
  ① 主进程里 in_forked_child() 必须是 False；
  ② fork 子进程里必须是 True；
  ③ 源码里不许再出现按名字判断的写法。
"""
import multiprocessing as mp
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import worker  # noqa: E402


def _child_probe(q):
    q.put(worker.in_forked_child())


class TestWorkerNesting(unittest.TestCase):
    def test_main_process_is_not_child(self):
        self.assertFalse(worker.in_forked_child())

    def test_fork_child_is_child(self):
        if "fork" not in mp.get_all_start_methods():
            self.skipTest("no fork on this platform")
        ctx = mp.get_context("fork")
        q = ctx.Queue()
        p = ctx.Process(target=_child_probe, args=(q,))
        p.start()
        try:
            self.assertTrue(q.get(timeout=10), "fork 子进程必须被判定为子进程")
        finally:
            p.join(10)
            if p.is_alive():
                p.terminate()

    def test_source_does_not_judge_by_process_name(self):
        import inspect
        src = inspect.getsource(worker)
        self.assertIn("parent_process()", src)
        self.assertNotIn('current_process().name == "MainProcess"', src)

    def test_shard_fn_is_module_level_and_picklable(self):
        """D-130c：分片任务函数必须在模块级，否则 Pool 投递时无法 pickle。

        若日后有人把 `_run_shard_indexed` 重构回函数内部，这条会立刻红
        （局部函数 pickle 必抛 AttributeError）。
        """
        import pickle
        self.assertNotIn("<locals>", worker._run_shard_indexed.__qualname__,
                         "分片函数不能是局部函数")
        pickle.dumps(worker._run_shard_indexed)  # 不抛即通过

    def test_pool_reports_pickle_error_not_timeout(self):
        """D-130c：池异常必须报真实原因，不能伪装成 deadline（D-071 同型）。"""
        if "fork" not in mp.get_all_start_methods():
            self.skipTest("no fork on this platform")
        import time

        def local_fn(x):          # 局部函数 ⇒ 不可 pickle
            return x

        ctx = mp.get_context("fork")
        pool = ctx.Pool(1)
        try:
            t0 = time.time()
            res, done, reason = worker._pool_run_with_deadline(pool, local_fn, [1], 30, "probe")
            elapsed = time.time() - t0
        finally:
            pool.terminate()
            pool.join()
        self.assertFalse(done, "局部函数投递必然失败")
        self.assertTrue(reason, "失败必须带原因")
        self.assertIn("pickle", reason.lower(), f"原因应指向 pickle，实际={reason!r}")
        self.assertLess(elapsed, 25, "不应等到 deadline 才报错")


if __name__ == "__main__":
    unittest.main()
