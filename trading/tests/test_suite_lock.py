# -*- coding: utf-8 -*-
"""缺陷 C 机械锁 · 全量测试互斥（2026-11-02）。

## 病

同一 checkout 并发跑两个 `python3 -m unittest discover -s tests` 会互相污染：
今晚实测两实例并行后 A/B 结论不可用。要求：**第二个实例要么等待、要么明确
报错退出，不许静默并发跑**。

## 本文件的判据（全部行为化，不用"看代码像不像"当结论）

1. 第二个实例 **rc=3** 且 stderr 里有可诊断的标记与"持有者"信息（不是静默挂起）；
2. 持有者退出后锁**自动释放**（内核行为），随后实例能拿到 ⇒ 不是"一次失败永久锁死"；
3. 对照：换一个锁文件路径 ⇒ 同一段子进程代码能拿到锁 ⇒ 证明 rc=3 的原因是**锁**
   （而不是子进程脚本本身坏了）；
4. a00（discover 下第一个 import 的模块）**且仅在它**里调用 `acquire_or_exit()`，
   且在 `import _gate15_guard` 之前 ⇒ 任何用例跑起来之前锁已生效。
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent
for _p in (str(TESTS_DIR), str(ROOT / "agent"), str(ROOT / "agent" / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _suite_lock  # noqa: E402

A00 = TESTS_DIR / "test_a00_zero_write_setup.py"

_CHILD = """\
import sys, time
sys.path.insert(0, %(tests)r)
import _suite_lock
_suite_lock.acquire_or_exit()
print("ACQUIRED", flush=True)
time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 0.0)
"""


def _child_env(lock_path=None):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(TESTS_DIR) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    if lock_path is None:
        env.pop("GATE15_SUITE_LOCK", None)
    else:
        env["GATE15_SUITE_LOCK"] = str(lock_path)
    return env


def _run_child(lock_path=None, sleep=0.0, timeout=60):
    return subprocess.run(
        [sys.executable, "-c", _CHILD % {"tests": str(TESTS_DIR)}, str(sleep)],
        capture_output=True, text=True, env=_child_env(lock_path), timeout=timeout)


def _spawn_holder(lock_path, sleep=30):
    return subprocess.Popen(
        [sys.executable, "-c", _CHILD % {"tests": str(TESTS_DIR)}, str(sleep)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        env=_child_env(lock_path))


class TestSuiteLock(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="gate15_lock_selftest_")
        self.addCleanup(td.cleanup)
        self.tmp = Path(td.name)
        self.lock = self.tmp / "suite.lock"

    def _assert_rejected(self, lock_path=None):
        r = _run_child(lock_path)
        self.assertEqual(r.returncode, 3,
                         "第二个实例必须 exit 3（不许静默并发）；stdout=%r stderr=%r"
                         % (r.stdout, r.stderr))
        self.assertIn(_suite_lock.LOCK_MARKER, r.stderr,
                      "拒绝信息必须带可检索标记（否则日志里分不清是崩溃还是互斥）")
        self.assertIn("另一个全量测试实例", r.stderr)
        self.assertIn("exit 3", r.stderr, "必须明确告诉人：本实例一个测试都没跑")
        self.assertNotIn("ACQUIRED", r.stdout, "被拒实例不得进入测试流程")
        return r

    # —— 1) 第二个实例被明确拒绝 ——
    def test_second_instance_is_rejected(self):
        holder = _spawn_holder(self.lock)
        try:
            line = holder.stdout.readline()
            self.assertIn("ACQUIRED", line, "持有者没起来：%r" % line)
            r = self._assert_rejected(self.lock)
        finally:
            holder.kill()
            holder.wait(timeout=30)
            try:
                holder.stdout.close()
                holder.stderr.close()
            except OSError:
                pass
        self.assertIn(str(self.lock), r.stderr, "拒绝信息必须点名锁文件")

    # —— 2) 持有者退出 ⇒ 锁自动释放（不是永久锁死）——
    def test_lock_released_after_holder_dies(self):
        holder = _spawn_holder(self.lock)
        try:
            self.assertIn("ACQUIRED", holder.stdout.readline())
            r1 = _run_child(self.lock)
            self.assertEqual(r1.returncode, 3)
        finally:
            holder.kill()
            holder.wait(timeout=30)
            try:
                holder.stdout.close()
                holder.stderr.close()
            except OSError:
                pass
        deadline = time.time() + 30
        last = None
        while time.time() < deadline:
            last = _run_child(self.lock)
            if last.returncode == 0:
                break
            time.sleep(0.2)
        self.assertEqual(last.returncode, 0,
                         "持有者已退出，锁必须已被内核释放；stderr=%r" % last.stderr)
        self.assertIn("ACQUIRED", last.stdout)

    # —— 3) 对照：换锁路径 ⇒ 同一段代码能拿到（证明 rc=3 的原因在锁）——
    def test_control_other_lock_path_is_acquired(self):
        self.assertEqual(_run_child(self.lock).returncode, 0,
                         "对照失败：锁空闲时同一段子进程代码必须能拿到锁")

    # —— 4) 本套件自己持有的就是默认锁路径（a00 那条）——
    def test_default_lock_path_is_held_by_this_suite(self):
        self.assertTrue(_suite_lock.try_acquire(),
                        "本进程拿不到默认锁路径（a00 没装锁？）")
        r = self._assert_rejected(None)  # 子进程用默认派生路径
        self.assertIn(str(_suite_lock.lock_path()), r.stderr)

    # —— 5) 锁文件带持有者诊断信息（pid/host/argv）——
    def test_lock_file_records_holder(self):
        holder = _spawn_holder(self.lock)
        try:
            self.assertIn("ACQUIRED", holder.stdout.readline())
            raw = self.lock.read_text(encoding="utf-8").strip()
            info = json.loads(raw)
            self.assertEqual(info["pid"], holder.pid,
                             "锁文件里的 pid 必须就是持有者（诊断要靠它）")
            self.assertIn("host", info)
            self.assertIn("started_at", info)
        finally:
            holder.kill()
            holder.wait(timeout=30)
            try:
                holder.stdout.close()
                holder.stderr.close()
            except OSError:
                pass

    # —— 6) 接线：a00 在 import 期、且在其它护栏之前拿锁 ——
    def test_a00_acquires_before_any_other_guard(self):
        src = A00.read_text(encoding="utf-8")
        self.assertEqual(src.count("_suite_lock.acquire_or_exit()"), 1,
                         "acquire_or_exit 只允许有一个调用点（单一实现）")
        self.assertIn("import _suite_lock", src)
        i_lock = src.index("\n_suite_lock.acquire_or_exit()")
        i_guard = src.index("\nimport _gate15_guard")
        i_audit = src.index("\n_gate15_audit.install()")
        self.assertLess(i_lock, i_guard, "拿锁必须早于外发拦截器安装")
        self.assertLess(i_lock, i_audit, "拿锁必须早于写入审计安装")

    def test_lock_module_documents_hard_exit_rationale(self):
        """硬退出的理由必须写在实现里（否则后人会"优化"成 SystemExit 假互斥）。"""
        src = (TESTS_DIR / "_suite_lock.py").read_text(encoding="utf-8")
        self.assertIn("os._exit", src)
        self.assertIn("_FailedTest", src,
                      "必须写明 discover 会把 import 期 SystemExit 降级成 _FailedTest")
        self.assertIn("msvcrt", src, "双端（Windows/WSL）锁实现必须都在")


if __name__ == "__main__":
    unittest.main()
