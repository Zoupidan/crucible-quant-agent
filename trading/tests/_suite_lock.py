# -*- coding: utf-8 -*-
"""闸门 15 · 全量测试互斥锁（2026-11-02）。

## 治的病（实测）

同一 checkout 并发跑两个 `python3 -m unittest discover -s tests` 会互相污染：
今晚实测两实例并行后，A/B 结论不可用——快照/临时产物/`%TEMP%` 下的哨兵文件
（旧闸门15 的 before 快照）互相覆盖，且两边都写同一批 `state/`、`evolution/` 之外
的临时资源；更根本的是**"两次运行"与"两次运行之差的语义"无法区分**。
故：**全量套件必须互斥**，第二个实例要么等待、要么明确报错退出，
绝不许静默并发跑。

## 机制

`test_a00_zero_write_setup.py`（discover 下**第一个**被 import 的模块）在 import
期调用 `acquire_or_exit()`：拿不到锁 ⇒ 往 stderr 打一段可诊断的话，然后
`os._exit(3)` **硬退出整个进程**。

为什么必须硬退出而不是抛异常（实测）：`unittest discover` 把 import 期的
`SystemExit` 当成"该模块加载失败"（`_FailedTest`），**其余测试照跑**
（实测 `raise SystemExit(3)` ⇒ `Ran 2 tests / FAILED (errors=1) / exit 1`），
那正是"静默并发"的一种伪装。只有 `os._exit` 能保证第二个实例一个测试都不跑。

## 锁的实现

- POSIX：`fcntl.flock(fd, LOCK_EX | LOCK_NB)`；Windows：`msvcrt.locking(fd, LK_NBLCK, 1)`
  （双端都要能跑：本地 `py -3.11` 与 WSL/生产 `python3`）。
- **非阻塞**：拿不到 ⇒ 立即报错退出（不静默等待）。默认 fail-fast 的理由：
  等待会让 CI/人工误判成"卡住"，而报错能一眼看出"有一个实例在跑"。
- 锁文件路径按 **BASE 的 sha1 后缀**派生 ⇒ 不同 checkout 不互相阻塞；
  `%TEMP%/gate15_suite_lock_<sha1(BASE)[:8]>.lock`，可用 `GATE15_SUITE_LOCK`
  覆盖（仅用于自检，见 `tests/test_suite_lock.py`）。
- 进程退出（含崩溃）时内核自动释放 ⇒ **不需要清理陈旧锁文件**；
  文件里写的 pid/host/started_at 只是留给"谁占着锁"的诊断线索。
"""
import hashlib
import json
import os
import socket
import sys
import tempfile
import time
from pathlib import Path

# trading/ 代码根（tests/ 的父目录）。**不依赖 cwd**（#35 ③ 的教训）。
ROOT = Path(__file__).resolve().parent.parent

LOCK_ENV = "GATE15_SUITE_LOCK"
# 第二个实例的 stderr 标记：测试用它在子进程输出里定位（不要静默改掉）。
LOCK_MARKER = "GATE15-SUITE-LOCK"

_fd = None
_lock_path_used = None

# Windows 的字节范围锁是**强制锁**（别人连读被锁区间都 PermissionError）。
# 若锁 0 字节处，`holder_note()`/排障时的 `cat 锁文件` 都会读不到诊断信息。
# ⇒ Windows 上把锁区间放到 4096 偏移（内容区保持可读），POSIX 用 flock 整文件。
_WIN_LOCK_OFFSET = 4096


def lock_path() -> Path:
    """锁文件路径：默认按 BASE 派生（跨 checkout 隔离），env 可覆盖（自检用）。"""
    override = os.environ.get(LOCK_ENV)
    if override:
        return Path(override)
    tag = hashlib.sha1(str(ROOT).encode("utf-8")).hexdigest()[:8]
    return Path(tempfile.gettempdir()) / ("gate15_suite_lock_%s.lock" % tag)


def try_acquire(path=None):
    """非阻塞尝试获取锁。返回 True=本进程已持有（直到进程退出）。

    失败返回 False（锁被别人持有），**不阻塞、不等待**。
    """
    global _fd, _lock_path_used
    if _fd is not None:
        return True
    p = Path(path) if path is not None else lock_path()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(p), os.O_RDWR | os.O_CREAT, 0o644)
    except OSError:
        # 连锁文件都建不出来：不静默放行，按"无法互斥"处理
        return False
    try:
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, _WIN_LOCK_OFFSET, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return False
    _fd = fd
    _lock_path_used = p
    try:
        os.lseek(fd, 0, os.SEEK_SET)
        os.ftruncate(fd, 0)
        os.write(fd, json.dumps({
            "pid": os.getpid(),
            "host": socket.gethostname(),
            "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "argv": sys.argv[:6],
            "cwd": os.getcwd(),
        }, ensure_ascii=False).encode("utf-8"))
    except OSError:
        pass  # 诊断信息写不进去不影响互斥本身
    return True


def holder_note(path=None) -> str:
    """读锁文件里的持有者信息（只为报错可诊断；读不到就明说读不到）。"""
    p = Path(path) if path is not None else lock_path()
    try:
        raw = p.read_text(encoding="utf-8", errors="replace").strip()
    except OSError as e:
        return "（锁文件 %s 读不到：%s）" % (p, type(e).__name__)
    if not raw:
        return "（锁文件 %s 为空，无持有者信息）" % p
    return "%s :: %s" % (p, raw)


def acquire_or_exit(path=None) -> None:
    """拿锁；拿不到就**明确报错并硬退出**（exit 3）。全量套件的唯一入口。"""
    if try_acquire(path):
        return
    msg = (
        "\n%s 另一个全量测试实例正在运行，本次拒绝启动（闸门15 互斥锁）。\n"
        "  锁文件: %s\n"
        "  持有者: %s\n"
        "  为什么不等待: 并发跑全量会互相污染（A/B 结论不可用）；本实例\n"
        "  **一个测试都不会跑**，直接 exit 3，绝不静默并发。\n"
        "  若确认没有别的实例在跑: 该锁由内核在进程退出时自动释放，\n"
        "  通常 1~2 秒后重试即可；仍失败说明持有者进程真的还活着（看上面的 pid）。\n"
        "  只跑单个模块（`-m unittest tests.test_xxx`）不经过本锁，但那也不是全量。\n"
        % (LOCK_MARKER, lock_path(), holder_note(path))
    )
    try:
        sys.stderr.write(msg)
        sys.stderr.flush()
    finally:
        # 必须硬退出：unittest 会把 import 期异常降级成 _FailedTest 后继续跑。
        os._exit(3)


def release() -> None:
    """显式释放（正常路径不需要：进程退出即释放）。仅供自检。"""
    global _fd
    if _fd is None:
        return
    try:
        if os.name == "nt":
            import msvcrt
            try:
                os.lseek(_fd, _WIN_LOCK_OFFSET, os.SEEK_SET)
                msvcrt.locking(_fd, msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
    finally:
        os.close(_fd)
        _fd = None
