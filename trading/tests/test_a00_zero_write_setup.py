"""闸门 15 · 套件级护栏安装端（discover 下第一个运行）。

纪律出处：验收方回信 #26（2026-09-18）。实测雷：test_knowledge.py 曾把真实
知识库绑给被测代码，全量测试会重写 trading/knowledge/*.md —— 在生产上跑
全量测试（上线执行序 ③）时会覆盖真知识库。

本模块在**任何其它测试运行之前**做四件事（import 期完成，早于一切用例）：

1. **互斥锁**（`_suite_lock` 的 `acquire_or_exit`，2026-11-02）：
   同一 checkout 已有全量实例在跑 ⇒ 往 stderr 报错并 `os._exit(3)`，
   **一个用例都不跑**。理由：并发跑全量会互相污染，A/B 结论不可用。
2. **套件级禁外发**（`DSH_TEST_MODE=1`，2026-11-02）：
   `notify.send()` 的唯一出口 `_deliver()` 据此换成 null sink ⇒ 任何测试
   （含**单独跑**某模块时漏 mock 的路径）都不可能真发 Telegram/桥。
   实证：2026-11-01 23:29/23:37 用户实收 3 条「宇宙排程重生成失败」。
3. **外发出口拦截器**（`_gate15_guard`，#31 二）：把 notify 的两条真实网络
   出口换成记录器，调用记入 `NETWORK_CALLS` —— 与 2 是**两条独立的网**
   （2 管"到不了网络"，3 管"谁试图调出口"，后者由 test_zz 判红）。
4. **写入审计**（`_gate15_audit.install()`）：`sys.addaudithook` 记录
   **本进程（含继承 PYTHONPATH 的 Python 子进程）**对五个 C 类运行目录的写入。

## 判据（2026-11-02 已换，见 `_gate15_audit` 模块头）

旧判据是"套件首尾全量 sha1 快照比对"，在生产上**结构性恒红**（在线服务
同时在写 `state/`、`strategies/` 等），把"测试写了"与"服务写了"混在一起。
现判据 = **只判测试进程树自己有没有写运行目录**：服务写多少都不影响判定，
测试写一个文件就点名红。

判定口径：**护栏缺失 = 响亮失败**（锁未持有 / 审计未装 / 日志文件不存在 /
快照式判据被重新引入），绝不静默放行——沉默即放行正是本闸门要治的病。
"""
import os
import sys
import unittest
from pathlib import Path

# standalone 入口（`py -3.11 -m unittest tests.test_a00_zero_write_setup`）需要
# tests/ 自身在 sys.path 上才能 import 同目录的 _gate15_guard。`discover` 会自动
# 插入 start dir，所以这个洞只在独立调用时暴露——属被运行方式掩盖的导入缺陷。
_TESTS_DIR = str(Path(__file__).resolve().parent)
if _TESTS_DIR not in sys.path:
    sys.path.insert(0, _TESTS_DIR)

# 同理：agent/ 与 agent/nodes/ 也要在 path 上（`import notify` 等）。
# ROOT 已是 trading/ 代码根，**不要**再套一层 "trading"（那是 trading/trading/）。
ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / "agent"), str(ROOT / "agent" / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# —— 1) 互斥锁：必须在最前面（拿不到就 exit 3，后面一个字节都不执行）——
import _suite_lock  # noqa: E402

_suite_lock.acquire_or_exit()

# —— 2) 套件级禁外发：显式开关（生产不设 = 行为不变；套件内强制开）——
# 直接赋值而不是 setdefault：**套件绝不允许外发**，运维环境里的
# `DSH_TEST_MODE=0` 不得把这条网关掉（要测生产路径的用例在自己的上下文里
# 临时覆盖并恢复，见 tests/test_notify_sink_isolation.py）。
os.environ["DSH_TEST_MODE"] = "1"

# —— 3) 外发出口拦截器（#31 二）——
import _gate15_guard  # noqa: E402,F401  # import 即安装

# —— 4) 写入审计（进程内 + Python 子进程）——
import _gate15_audit  # noqa: E402

_gate15_audit.install()

# 双端实测：`ROOT/"trading"` **两端都不存在**（本地 `trading\trading`、生产
# `/home/ubuntu/trading/trading` 均无），故不再做"是否存在 trading/ 子目录"的
# 条件分支——它曾因工作树里残留的空目录把枚举根解析到空树上。
BASE = ROOT
WATCHED_DIRS = _gate15_audit.WATCHED_DIRS


class ZeroWriteSetup(unittest.TestCase):
    """安装端自检：四条护栏必须真的在位（缺一条 ⇒ 后面的复核端是假绿）。"""

    def test_a00_guardrails_installed(self):
        # 锁：本进程必须真的持有（`_fd` 非空 = flock/msvcrt 已生效）
        self.assertIsNotNone(
            _suite_lock._fd,
            "闸门15 互斥锁未持有 —— 本次全量可能与另一个实例并发（拒绝静默并发）")
        self.assertTrue(
            _suite_lock.lock_path().exists(),
            "闸门15 锁文件不存在（%s）—— 锁没落盘" % _suite_lock.lock_path())

        # 禁外发：显式开关必须在位，且 notify 真读到它
        self.assertEqual(os.environ.get("DSH_TEST_MODE"), "1",
                         "闸门15 套件级禁外发开关未置位")
        import notify
        self.assertTrue(notify.test_mode_active(),
                        "notify 未进入测试模式 —— 测试期可能真发告警")

        # 外发出口拦截器
        self.assertTrue(
            _gate15_guard._installed,
            "外发出口拦截器未安装 —— _gate15_guard.install() 失败？")

        # 写入审计：钩子 + 子进程日志必须在位（日志缺失 = 复核端输入缺失）
        self.assertTrue(_gate15_audit.INSTALLED, "闸门15 写入审计未安装")
        self.assertTrue(
            _gate15_audit.journal_path().exists(),
            "闸门15 子进程写入日志不存在（%s）—— 复核端将拿不到子进程账"
            % _gate15_audit.journal_path())


if __name__ == "__main__":
    unittest.main()
