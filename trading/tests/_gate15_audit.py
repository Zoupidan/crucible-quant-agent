# -*- coding: utf-8 -*-
"""闸门 15 · 零写入判据（2026-11-02 换成**进程作用域**判据）。

## 为什么换（旧判据结构性恒红）

旧判据 = 套件首/尾对 `knowledge/ strategies/ state/ evolution/ data/` 做**全量
sha1 快照**比对（`test_a00_zero_write_setup._snapshot` / `test_zz_zero_write_check`）。
它在生产上**几乎必然红**：生产跑全量时随时有在线 `trading-agent` 在写运行目录
（AGENTS.md §9 #3 实测 20 个活体文件：`strategies/c*.json` / `evolution/trials_ledger.jsonl`
/ `state/state.json` …）。差异里混着「服务写的」与「测试写的」，快照**分不开**
⇒ 「全量测试全绿」这个验收口径在生产上不可用；而加白名单/改 skip 都是掩盖。

## 新判据：只判**测试进程（树）自己**有没有写运行目录

1. **进程内**：`sys.addaudithook` 监听 `open`（仅写意图）/`os.rename`/`os.remove`/
   `os.mkdir`/`os.utime`/`shutil.*` 等事件，只记录**落在运行目录内**的路径。
2. **子进程**：Python 子进程经 `sitecustomize.py`（PYTHONPATH 注入，由本模块生成）
   装同一钩子，把记录追加到 `%TEMP%` 下的 JSONL 日志；本进程读回。

运行目录的**内容变化本身不再构成失败** —— 服务写的文件不会、也不能再冤枉测试；
反过来，测试进程真写了就一定会被点名（含 event 与 test id）。

## 诚实边界（不假装覆盖）

- ①只覆盖**本进程**；②只覆盖**继承了 PYTHONPATH 的 Python 子进程**。
  非 Python 子进程（`bash`/`sh`/`curl`）与显式覆盖 `PYTHONPATH` 的子进程
  （如 `tests/test_objective_profile.py` 自设 `PYTHONPATH=agent`）**不在**②的覆盖内。
  这是换取"生产可稳定判绿"付出的代价，已写进 `docs/bug_fix_log.md`（未闭合项）。
- 删除了旧的全局快照 ⇒ 不再检测"C 类文件被**外部**进程改了什么"。
  那个问题的正确出口是"部署形态"（服务在跑）而不是测试判据——已由本题的
  方案取舍显式记录，不是降低验收标准。
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

# trading/ 代码根（tests/ 的父目录）。**不依赖 cwd**。
ROOT = Path(__file__).resolve().parent.parent

WATCHED_DIRS = ("knowledge", "strategies", "state", "evolution", "data")
# #47 R3：排除项显式列名（运行日志/解释器缓存不属于"测试写运行区"）。
EXCLUDED_PARTS = frozenset(("logs", "__pycache__"))

# 子进程钩子的注入点（父进程写 sitecustomize.py，子进程 import 本模块）。
SITE_ENV = "GATE15_AUDIT_MODULE_DIR"
ROOTS_ENV = "GATE15_AUDIT_ROOTS"
JOURNAL_ENV = "GATE15_WRITE_JOURNAL"

# 进程内写入记录：[{"test","event","path","mode"}] —— zz 断言其为空
WRITE_EVENTS = []
INSTALLED = False

_roots = []          # 绝对路径前缀（watch 的目录）
_journal = None      # Path
_fd_written = None   # 仅用于生成 sitecustomize 一次
_in_hook = False
_hook_installed = False


def _tag():
    import hashlib
    return hashlib.sha1(str(ROOT).encode("utf-8")).hexdigest()[:8]


def journal_path() -> Path:
    """子进程写入日志（%TEMP%，不在运行目录内 ⇒ 不会自己污染自己）。"""
    env = os.environ.get(JOURNAL_ENV)
    if env:
        return Path(env)
    return Path(tempfile.gettempdir()) / ("gate15_child_writes_%s.jsonl" % _tag())


def default_roots():
    return [str((ROOT / d).resolve()) for d in WATCHED_DIRS]


def watch_roots():
    """当前被监视的绝对路径前缀（只读副本，自检用）。"""
    return list(_roots)


def set_roots(roots):
    """整体设置被监视根（自检用：默认 = 五个运行目录）。"""
    global _roots
    _roots = [os.path.abspath(str(r)) for r in roots]


def add_root(path):
    """追加一个被监视根（自检用；返回是否新增）。"""
    ap = os.path.abspath(str(path))
    if ap not in _roots:
        _roots.append(ap)
        return True
    return False


def remove_root(path):
    ap = os.path.abspath(str(path))
    if ap in _roots:
        _roots.remove(ap)
        return True
    return False


def clear_events():
    """清空进程内记录（自检清理用，绝不在正常运行路径里调用）。"""
    del WRITE_EVENTS[:]


def _excluded(abs_path):
    parts = set(Path(abs_path).parts)
    return bool(EXCLUDED_PARTS & parts)


def _match(path):
    """绝对路径 ⇒ 相对运行目录的路径（不在任何被监视根内 ⇒ None）。"""
    if not isinstance(path, str):
        return None
    try:
        ap = os.path.abspath(path)
    except (OSError, ValueError):
        return None
    for root in _roots:
        if ap == root or ap.startswith(root + os.sep):
            if _excluded(ap):
                return None
            try:
                return os.path.relpath(ap, str(ROOT))
            except ValueError:
                return ap
    return None


def _is_write_open(mode, flags):
    """open 事件是否为"写意图"（读不算；否则整个套件都会被读操作刷红）。"""
    if isinstance(mode, str) and any(c in mode for c in "wax+"):
        return True
    if isinstance(flags, int) and flags & (
            os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
        return True
    return False


# 事件 ⇒ ((path 下标, dir_fd 下标, 角色), ...)
#   角色 "target"    = 这次调用会**改动**它（写/建/删）
#   角色 "affected"  = 会被**搬走/删掉**的源（rename/link/move），也算改动
#   只被读的源（copyfile/copytree 的 args[0]、unpack_archive 的压缩包）**不入表**。
#
# ⚠️ 三个实测坑（2026-11-02，每一坑都先把我自己的判据打红，再改这里）：
#   ① `shutil.rmtree` 在 POSIX 上走 `_rmtree_safe_fd`，调用的是
#      `os.rmdir(entry.name, dir_fd=topfd)` —— **path 是相对名**（如 "state"），
#      真实位置由 `dir_fd` 决定。若只按 cwd 做 abspath，会把每个临时目录里的
#      `state/`、`evolution/` 都误判成代码根下的同名运行目录（实测 114 条假红）。
#      ⇒ 有 dir_fd 时必须用 `/proc/self/fd/<fd>` 反解父目录；解不出 ⇒ **不判**。
#   ② 审计事件在 syscall **之前**触发 ⇒ `mkdir(exist_ok=True)` 对已存在的目录、
#      `rmdir` 对不存在的目录都会"先报一声"。若照单全收，D-121 那种
#      "先确保 data/universe_1d/1d 存在" 的合法代码会永久假红（实测命中）。
#      ⇒ 见 `_will_write()`：只在"这次调用真的会改动文件系统"时才记。
#   ③ `shutil.copytree` 的 args[0] 是**源目录**（只读）。把源也当写入记，实测
#      一次 test_knowledge 就刷出 **45540 条**假红（它把真 knowledge/entries 拷到 temp）。
#      ⇒ 副本类事件只判"目标"；rename/link/move 的源确实被移走，才按 affected 判。
_AT_FDCWD = -100   # Linux 的 AT_FDCWD；CPython 审计参数里"未指定"实际传 **-1**
# （posixmodule 的 DEFAULT_DIR_FD）。两者都必须按"相对 cwd"处理，否则
# `os.mkdir(Path(...))` 这类最常见调用会被当成"dir_fd 解不出 ⇒ 不判"而**整体漏记**
# （实测：漏记后连 test_self_write 都只能靠 open 事件兜住，mkdir/rmdir 全丢）。
_EVENT_SPEC = {
    "os.remove": ((0, 1, "target"),),
    "os.rmdir": ((0, 1, "target"),),
    "os.mkdir": ((0, 2, "target"),),
    "os.rename": ((0, 2, "affected"), (1, 3, "target")),
    "os.link": ((0, 2, "affected"), (1, 3, "target")),
    "os.symlink": ((1, 2, "target"),),   # args[0]=目标文本，args[1]=落盘路径
    "os.chmod": ((0, 2, "target"),),
    "os.chown": ((0, 3, "target"),),
    "os.utime": ((0, None, "target"),),
    "os.truncate": ((0, None, "target"),),
    "shutil.copyfile": ((1, None, "target"),),
    "shutil.copymode": ((1, None, "target"),),
    "shutil.copystat": ((1, None, "target"),),
    "shutil.copytree": ((1, None, "target"),),
    "shutil.move": ((0, None, "affected"), (1, None, "target")),
    "shutil.rmtree": ((0, None, "target"),),
    "shutil.unpack_archive": ((1, None, "target"),),
}


def _fd_parent(fd):
    """把 dir_fd 反解成父目录绝对路径（POSIX `/proc/self/fd`；解不出 ⇒ None）。"""
    if not isinstance(fd, int) or fd < 0:   # -1 = 未指定、-100 = AT_FDCWD
        return None
    try:
        p = os.readlink("/proc/self/fd/%d" % fd)
    except (OSError, ValueError, TypeError):
        return None
    return p if os.path.isabs(p) else None


def _resolve(path, dir_fd):
    """事件里的路径 ⇒ 绝对路径；无法可靠归因 ⇒ None（宁可不判，不造假红）。"""
    if isinstance(path, (bytes, bytearray)):
        try:
            path = os.fsdecode(path)
        except Exception:
            return None
    elif not isinstance(path, str):
        # ★实测：`os.mkdir` 的审计参数是**调用方原样传的对象**，pathlib.Path 会
        # 原样进来（不是 str）⇒ 不转 fspath 就会静默漏记所有 Path.mkdir/rmdir。
        # （`open` 事件不同：CPython 先转成 str，所以 Path.write_text 一直能被记到。）
        try:
            path = os.fspath(path)
        except TypeError:
            return None
        if isinstance(path, (bytes, bytearray)):
            path = os.fsdecode(path)
    if dir_fd is None or (isinstance(dir_fd, int) and dir_fd < 0):
        return os.path.abspath(path)
    base = _fd_parent(dir_fd)
    if base is None:
        return None
    return os.path.normpath(os.path.join(base, path))


def _will_write(event, ap, role="target"):
    """这次调用是否**真的会**改动文件系统（审计钩子在 syscall 之前触发）。"""
    try:
        if role == "affected":
            # 被搬走/删掉的源：只有它真存在时这次调用才会改动文件系统
            return os.path.lexists(ap)
        if event in ("os.mkdir", "os.symlink"):
            return os.path.isdir(os.path.dirname(ap)) and not os.path.lexists(ap)
        if event == "os.rmdir":
            return os.path.isdir(ap) and not os.path.islink(ap)
        if event.startswith("shutil."):
            # 副本/解包类：目标是"父目录存在就会落盘"（目标本身可以还不存在）
            return os.path.isdir(os.path.dirname(ap))
        if event in ("os.remove", "os.rename", "os.link"):
            return os.path.lexists(ap)
        if event in ("os.chmod", "os.chown", "os.utime", "os.truncate"):
            return os.path.lexists(ap)
    except OSError:
        return False
    return True


def _record(event, rel, mode):
    """记一条（进程内 sink）。"""
    test = os.environ.get("GATE15_CURRENT_TEST") or "<unknown>"
    try:
        g = sys.modules.get("_gate15_guard")   # 只用已加载的模块，**不在钩子里 import**
        if g is not None:
            test = getattr(g, "CURRENT_TEST", test) or test
    except Exception:
        pass
    WRITE_EVENTS.append({"test": test, "event": event, "path": rel, "mode": mode})


def _record_child(event, rel, mode):
    """记一条（子进程 sink：追加 JSONL；O_APPEND + 单行写，跨进程安全）。"""
    p = journal_path()
    try:
        line = json.dumps({
            "pid": os.getpid(),
            "ppid": os.getppid(),
            "event": event,
            "path": rel,
            "mode": str(mode),
            "ts": round(time.time(), 3),
            "test": os.environ.get("GATE15_CURRENT_TEST", ""),
        }, ensure_ascii=False)
        with open(str(p), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def _make_hook(sink):
    def _antiaudit_hook(event, args):
        global _in_hook
        if _in_hook:
            return
        try:
            pairs = []
            if event == "open":
                path, mode, flags = args[0], args[1], args[2]
                if not _is_write_open(mode, flags):
                    return
                pairs.append((path, None, mode, "target"))
            else:
                spec = _EVENT_SPEC.get(event)
                if not spec:
                    return
                for i, j, role in spec:
                    if i >= len(args):
                        continue
                    dfd = args[j] if (j is not None and j < len(args)) else None
                    pairs.append((args[i], dfd, "", role))
            for path, dfd, mode, role in pairs:
                ap = _resolve(path, dfd)
                if ap is None:
                    continue
                if event != "open" and not _will_write(event, ap, role):
                    continue   # syscall 会失败 / exist_ok 空转 / 只是读源 ⇒ 不是"写了"
                rel = _match(ap)
                if rel is None:
                    continue
                _in_hook = True
                try:
                    sink(event, rel, mode)
                finally:
                    _in_hook = False
        except Exception:
            # 审计钩子里的异常必须自己吞掉（否则会打断被测代码的 open）
            pass
    return _antiaudit_hook


def _install_hook(sink):
    global _hook_installed
    if _hook_installed:
        return
    sys.addaudithook(_make_hook(sink))
    _hook_installed = True


_SITECUSTOMIZE_SRC = '''\
# 闸门15 · 子进程写入审计（由 tests/_gate15_audit.py 生成，勿手改）
import os as _os
import sys as _sys
_d = _os.environ.get("GATE15_AUDIT_MODULE_DIR")
if _d and _d not in _sys.path:
    _sys.path.insert(0, _d)
try:
    import _gate15_audit as _g
    _g.install_child_hook()
except Exception:
    pass
'''


def _sitecustomize_dir() -> Path:
    d = Path(tempfile.gettempdir()) / ("gate15_audit_site_%s" % _tag())
    d.mkdir(parents=True, exist_ok=True)
    return d


def install_child_hook() -> bool:
    """子进程入口：根从 env 取（父进程注入）；装钩子后所有写路径进 JSONL。"""
    raw = os.environ.get(ROOTS_ENV)
    if not raw:
        return False
    set_roots([x for x in raw.split(os.pathsep) if x])
    if not _roots:
        return False
    _install_hook(_record_child)
    return True


def install() -> None:
    """父进程入口（a00 调用一次）：装进程内钩子 + 给子进程装同款钩子。"""
    global INSTALLED, _journal
    if INSTALLED:
        return
    set_roots(default_roots())
    _journal = journal_path()
    try:
        _journal.parent.mkdir(parents=True, exist_ok=True)
        _journal.write_text("", encoding="utf-8")   # 套件起点清空
    except OSError:
        pass
    _install_hook(_record)
    # 子进程：sitecustomize 注入（PYTHONPATH 只加目录，不覆盖既有条目）
    site_dir = _sitecustomize_dir()
    try:
        (site_dir / "sitecustomize.py").write_text(_SITECUSTOMIZE_SRC, encoding="utf-8")
    except OSError:
        pass
    os.environ[SITE_ENV] = str(Path(__file__).resolve().parent)
    os.environ[ROOTS_ENV] = os.pathsep.join(_roots)
    os.environ[JOURNAL_ENV] = str(_journal)
    parts = [str(site_dir)]
    for p in os.environ.get("PYTHONPATH", "").split(os.pathsep):
        if p and p not in parts:
            parts.append(p)
    os.environ["PYTHONPATH"] = os.pathsep.join(parts)
    INSTALLED = True


def child_events():
    """读回子进程写入记录。坏行不静默丢：计入 `bad_lines`。"""
    p = journal_path()
    out = []
    if not p.exists():
        return out
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            out.append({"pid": "?", "event": "malformed-journal-line",
                        "path": line[:200], "test": ""})
    return out


def violations():
    """全部违规记录，已排版成可直接打进失败消息的字符串列表。"""
    out = []
    for e in WRITE_EVENTS:
        out.append("self :: %s :: %s :: %s" % (e["test"], e["event"], e["path"]))
    for e in child_events():
        out.append("child(pid=%s) :: %s :: %s :: %s" % (
            e.get("pid"), e.get("test") or "<no-test-env>",
            e.get("event"), e.get("path")))
    return out
