"""闸门 15 · 套件级零写入总闸 —— 复核端（discover 下最后一个运行）。

与 `test_a00_zero_write_setup.py` 构成"首-尾"哨兵对。复核三道账：

A. **测试进程树零写入**（2026-11-02 换判据）：`_gate15_audit.violations()` 必须为空。
   记录来自 ① 本进程的 `sys.addaudithook`（open 写意图 / os.rename / os.remove /
   os.mkdir / os.utime / shutil.*，只记五个 C 类运行目录内的路径）
   ② 继承 PYTHONPATH 的 Python 子进程（sitecustomize 装同款钩子 → JSONL → 读回）。
   **运行目录的内容变化本身不再是判据**：生产上在线服务一直在写 `state/`、
   `strategies/`…，旧的全量 sha1 快照判据把"服务写的"与"测试写的"混在一起，
   结构性恒红（AGENTS.md §9 #3）。现在服务写多少都不影响本判据，
   而测试自己写一个文件就点名红。
B. **外部副作用零外发**：`_gate15_guard.NETWORK_CALLS` 必须为空（谁试图调
   notify 的真实网络出口）。与 A 同源的 2026-11-01 事故：用户实收 3 条测试期告警。
C. **非回环 connect 必须 = 0**（#55 四升硬闸）。

另加两条"护栏还在"的哨兵（缺失即红，不是跳过）：
- 互斥锁仍被本进程持有（并发保护没被中途撤掉）；
- `DSH_TEST_MODE` 仍为 "1" 且 `notify.test_mode_active()` 为真（禁外发没被某个
  用例改完忘恢复——这类泄漏会让**后续**用例重新具备真发能力）。

判定口径：a00 未先运行（锁/审计/日志缺失）⇒ **响亮失败**；失败消息自带诊断
（用例名 + event + 路径 + 子进程 pid），防"一侧为空/根解析错"被误读。
"""
import os
import sys
import unittest
from pathlib import Path

_TESTS_DIR = str(Path(__file__).resolve().parent)
if _TESTS_DIR not in sys.path:
    sys.path.insert(0, _TESTS_DIR)

try:
    from _gate15_guard import NETWORK_CALLS, SOCKET_CALLS, _installed as _GUARD_INSTALLED
    from _gate15_audit import (
        INSTALLED as _AUDIT_INSTALLED,
        journal_path as _journal_path,
        violations as _violations,
    )
    from _suite_lock import _fd as _LOCK_FD, lock_path as _lock_path
except ImportError:  # 包式调用（py -m unittest tests.test_zz…）时 tests/ 不在 sys.path
    from _gate15_guard import NETWORK_CALLS, SOCKET_CALLS, _installed as _GUARD_INSTALLED
    from _gate15_audit import (
        INSTALLED as _AUDIT_INSTALLED,
        journal_path as _journal_path,
        violations as _violations,
    )
    from _suite_lock import _fd as _LOCK_FD, lock_path as _lock_path


class ZeroWriteCheck(unittest.TestCase):
    maxDiff = None

    def test_zz_no_writes_to_runtime_dirs(self):
        # —— 哨兵①：互斥锁仍被本进程持有（并发保护中途失效 = 本次结论不可信）——
        self.assertIsNotNone(
            _LOCK_FD,
            "闸门15 互斥锁已不在本进程手里（%s）—— 本次全量可能与另一个实例并发"
            % _lock_path())

        # —— 哨兵②：套件级禁外发开关仍在位（被某用例改完没恢复 ⇒ 后续用例能真发）——
        self.assertEqual(
            os.environ.get("DSH_TEST_MODE"), "1",
            "套件级禁外发开关在运行期间被改动且未恢复（DSH_TEST_MODE=%r）"
            % os.environ.get("DSH_TEST_MODE"))
        import notify
        self.assertTrue(notify.test_mode_active(),
                        "notify 已不在测试模式 —— 测试期可能真发告警")

        # —— 账 B：外发出口拦截器必须已安装（a00 import 时装）——
        self.assertTrue(
            _GUARD_INSTALLED,
            "闸门15 外发拦截器未安装 —— test_a00_zero_write_setup 未先被加载，"
            "哨兵对失效（拒绝静默放行）")

        # —— 账 B：测试期不得触达真实 Telegram/桥出口 ——
        self.assertEqual(
            NETWORK_CALLS, [],
            "套件运行期间测试触达了真实外发出口（闸门15·#31 二）：\n"
            + "\n".join(f"  - [{name}] {head}" for name, head in NETWORK_CALLS[:20])
            + (f"\n  ...共 {len(NETWORK_CALLS)} 条" if len(NETWORK_CALLS) > 20 else ""))

        # —— 账 B′：外发计数（唯一真源）必须为 0 ——
        stats = notify.delivery_stats()
        self.assertEqual(
            stats["external_calls"], 0,
            "套件运行期间有 %d 次真实外发（notify.delivery_stats().external_calls）"
            "—— 测试隔离失效" % stats["external_calls"])

        # —— 账 C：非回环 connect 必须 = 0（#55 四升硬闸 / #57 二.4）——
        non_loopback = [
            (hp, t) for hp, t in SOCKET_CALLS
            if hp.rsplit(":", 1)[0].strip("[]") not in ("127.0.0.1", "::1", "localhost")
        ]
        self.assertEqual(
            non_loopback, [],
            "套件运行期间出现非回环外发 connect（闸门15·#55 四硬闸，先证能红见台账 P-07）：\n"
            + "\n".join(f"  - {hp} <- {t}" for hp, t in non_loopback[:20])
            + (f"\n  ...共 {len(non_loopback)} 条" if len(non_loopback) > 20 else ""))

        # —— 账 A：测试进程树零写入（2026-11-02 新判据）——
        self.assertTrue(_AUDIT_INSTALLED,
                        "闸门15 写入审计未安装 —— a00 未先运行（哨兵对失效）")
        self.assertTrue(
            _journal_path().exists(),
            "闸门15 子进程写入日志不存在（%s）—— a00 未先运行（哨兵对失效）"
            % _journal_path())
        found = _violations()
        self.assertEqual(
            found, [],
            "套件运行期间**测试进程（树）**写入了 C 类运行区（闸门15 零写入）：\n"
            + "\n".join("  - " + v for v in found[:25])
            + (f"\n  ...共 {len(found)} 条" if len(found) > 25 else "")
            + "\n  [+ 子进程日志 %s]" % _journal_path())


if __name__ == "__main__":
    unittest.main()
