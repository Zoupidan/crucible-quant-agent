"""闸门 15 · 套件级"测试期禁真实外发出口"拦截器（共享模块，#31 二 / #32 ③）。

## 它治什么（实测雷）

验收方 #31 二：测试造损坏的 template_rejection.json ⇒ 触发
`template_breaker._read()` 的 fail-closed 分支 ⇒ 该分支调 `notify.alert_error`
⇒ **真实 Telegram 出口** —— 用户已实收 6 条误报并投诉（18:51/18:52/19:03/
19:16/19:19/19:33）。#30 另实测：notify 节流还会写真实 `state/alert_throttle.json`
（round3 的 19:19:03 写入即此）。

## 机制（一行版）

本模块 **import 时**把 notify 的两个真实网络出口
`_send_via_bridge` / `_send_direct` 替换为**记录器**：调用被记入
`NETWORK_CALLS`（函数名 + 文本头 200 字）并返回 False，**绝不触网**。

- 被测语义不变：throttle 记账、fail-closed 返回值、`send()` 的去重逻辑全部照常
  —— **fail-closed 不被削弱**，只是"出网"这一步被断开；
- 被显式 mock `notify.send` / `notify.alert_error` 的测试不受影响；
- 鉴别力：干净套件 ⇒ NETWORK_CALLS 为空 ⇒ test_zz 外部副作用闸绿；
  任何测试触达真实出口 ⇒ NETWORK_CALLS 非空 ⇒ test_zz 点名红。
  （历史反控：#31 二实测 6 条用户实收 = 无拦截时该路径必然真发。）

## 套件级 fail-closed 网（#62 二 / #63 四：停止逐缝打地鼠，升过程级）

历史教训（M4 取证，#62 一/#63 一）：非回环外发的归因用例两轮漂移
（`172.67.167.23` → `54.230.70.x` → `104.21.49.202`），根因是"缝的作用域 =
用例级"（P-08 族新增项）——同一模块里**没有沙箱的用例全是活口**。逐缝打补丁
= 打地鼠，永远修不完。故裁定（#62 二）：**任何**非回环 connect 在套件里
**直接失败**，漏点自己带着完整 traceback 报出用例名与产品帧。

- **布防范围 = 整个套件存活期**：本模块被 import（test_a00 先加载）即
  `_tripwire_depth` 置基线 1 ⇒ 非回环一律抛 `RuntimeError`；
- **回环白名单** = `ipaddress.ip_address(host).is_loopback`（覆盖 `127.0.0.0/8`
  与 `::1`）＋ `localhost`；解析不出 IP 的主机名一律视为非回环（fail-closed）；
- **双缝**：`socket.socket.connect`（主缝，stdlib `create_connection` /
  `http.client` / `urllib` 全部汇入）＋ `socket.create_connection`（防御缝：
  若某测试把 `socket.socket.connect` 打桩换掉，非回环地址仍在此被拦）；
- **报错信息** = 地址 + 线程 + 完整调用栈（含产品帧），满足 #62 三·B④；
- **沙箱级可嵌套保留**（#63 五）：`install_tripwire` / `remove_tripwire`
  在基线之上加减深度；`remove` 下限 = 基线 1，**绝不会**把套件级网撤掉；
- **账 C 兼容**：`SOCKET_CALLS` 记录先于 raise ⇒ 即使产品代码吞掉异常，
  test_zz 账 C 仍能看到该记录（不放宽）。

## socket 间谍（#54 二·5，只计数不判红）

套件级网络闸原先只封 notify 出口；data/LLM 出口没封（上次全量写 `data/`
CSV 即其症状）。故 install() 另挂一个**只计数、不改行为**的 socket 间谍：

- **只 patch `socket.socket.connect`**（最低缝：`create_connection` 内部即调它
  ⇒ 一处覆盖 urllib / http.client / 探针；`create_connection` 与 `connect`
  两处都 patch 会双计，故只 patch 这一处）；
- 记录进 `SOCKET_CALLS`：`(host:port, 触发用例名)`，随后**调用原方法**，
  行为完全不变；**不断言为 0**（是否升为硬闸由验收方裁）；
- 用例名归属：包一层 `unittest.case.TestCase.run`，把当前 `id()` 记进
  模块全局 `CURRENT_TEST`；
- 进程结束随进程消亡，**不要 stop**（与 notify 拦截同风格）；
- 边界（诚实标注）：本缝不覆盖子进程内发出的连接。

import 时安装是安全的：unittest discover 在**运行任何测试之前**完成全部
模块加载，故 a00 被 import ⇒ 本模块被 import ⇒ 拦截先于一切测试生效。
"""

import ipaddress
import os
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if (ROOT / "trading").exists():
    _AGENT = ROOT / "trading" / "agent"
else:
    _AGENT = ROOT / "agent"
for _p in (str(_AGENT), str(_AGENT / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# (出口名, 文本头) 记录；test_zz 断言其为空
NETWORK_CALLS = []

# socket 间谍记录：(host:port, 触发用例名)；**只计数，不判红**（#54 二·5）
SOCKET_CALLS = []
CURRENT_TEST = "<no-test>"

# M4-a（#60 五）：GATE15_ATTRIB=1 时对每次 connect 增记 4 字段（线程名/偏移秒/
# 调用者帧 file:line/HTTPSConnection 是否已被替换），并在**非回环**记录旁 dump
# llm 模块级连接池 `_ark_idle_conns` 的逐连接状态（类型/sock/fileno）。
# 默认关，不影响常规全量耗时。只读池，不动池。
GATE15_ATTRIB = os.environ.get("GATE15_ATTRIB") == "1"
ATTRIB_DIRS = ("knowledge", "strategies", "state", "evolution", "data")
WRITE_ATTRIB = []  # (用例 id, [变更描述])
ATTRIB_NET = []  # (host:port, 用例, 线程, 偏移秒, 调用者帧, HTTPSConn被替换?) 仅非回环

_installed = False
_socket_spy_installed = False


def dump_ark_pools(tag=""):
    """M4-a：只读打印各 llm 模块身份的连接池内容（测试沙箱入口/出口均可调用）。
    池结构（agent/llm.py:119-141）：_ark_idle_conns = {(host, port, is_https): [conn,...]}。
    注意：dict 里有 key 只证明 _chat_ark 跑过（setdefault 建空列表），
    不证明有 conn 入池 —— key 与逐 conn 两层都要打印。"""
    for name in ("llm", "nodes.llm", "agent.llm"):
        mod = sys.modules.get(name)
        pool = getattr(mod, "_ark_idle_conns", None) if mod is not None else None
        if not isinstance(pool, dict):
            continue
        print(f"[gate15-net-attrib] pool {name} {tag}:", file=sys.stderr)
        for key, conns in pool.items():
            print(f"  key={key} len={len(conns)}", file=sys.stderr)
            for i, c in enumerate(conns):
                cls = f"{type(c).__module__}.{type(c).__qualname__}"
                s = getattr(c, "sock", None)
                if s is None:
                    desc = "sock=None"
                else:
                    try:
                        desc = (f"sock={type(s).__module__}.{type(s).__qualname__}"
                                f" fileno={s.fileno()}")
                    except Exception as e:  # noqa: BLE001
                        desc = f"sock={type(s).__name__} fileno_err={e}"
                print(f"    [{i}] {cls} {desc}", file=sys.stderr)


def _is_loopback_host(host):
    """#63 四回环白名单：`ipaddress.ip_address(host).is_loopback`（含
    127.0.0.0/8 与 ::1）＋ `localhost`。解析不出 IP 的主机名 ⇒ 非回环
    （fail-closed，#62 二）。"""
    if isinstance(host, (bytes, bytearray)):
        try:
            host = host.decode("utf-8")
        except Exception:  # noqa: BLE001
            return False
    if not isinstance(host, str):
        return False
    hb = host.strip("[]").lower()
    if hb == "localhost":
        return True
    try:
        return ipaddress.ip_address(hb).is_loopback
    except ValueError:
        return False


def _recorder(name):
    def _fake(text, *args, **kwargs):
        NETWORK_CALLS.append((name, str(text)[:200]))
        return False
    return _fake


def _install_socket_spy():
    """#54 二·5：套件级 socket 间谍。只计数、不改行为、不 stop。"""
    global _socket_spy_installed
    if _socket_spy_installed:
        return
    import socket
    import unittest
    import atexit
    import threading
    import time
    import traceback
    import http.client as _http_client
    _socket_spy_installed = True

    # #63 四：套件级基线布防 —— import 即生效（本函数仅在首次 install() 调用，
    # 而 install() 在模块尾部随 import 执行 ⇒ 先于一切测试）。沙箱级
    # install_tripwire 只能在此基线之上叠加，remove 下限 = 1，撤不掉。
    global _tripwire_depth
    _tripwire_depth = max(_tripwire_depth, 1)

    # M4-a：安装时刻 ≈ 套件起点（import 先于一切测试）；真类引用用于判"是否已被替换"
    _suite_t0 = time.time()
    _orig_https_conn = _http_client.HTTPSConnection

    def _dump_ark_pool(hp):
        """M4-a：非回环记录旁 dump 池。"""
        dump_ark_pools(f"@{hp}")

    def _attrib_net_record(hp, host):
        """M4-a：非回环 connect 才记录，避免 274 条回环噪音。
        （#63 四套件级网生效后非回环根本到不了这里，仅保留作纵深。）"""
        if _is_loopback_host(host):
            return
        # 调用者帧：从内往外跳过本文件帧，取前 6 个非 guard 帧
        # （前 3 帧常是 http.client/socket 内部，产品调用点 llm.py:130 在更外层）
        frames = []
        for fr in reversed(traceback.extract_stack()):
            if fr.filename.endswith("_gate15_guard.py"):
                continue
            frames.append(f"{fr.filename}:{fr.lineno}({fr.name})")
            if len(frames) >= 6:
                break
        rec = (
            hp,
            CURRENT_TEST,
            threading.current_thread().name,
            round(time.time() - _suite_t0, 3),
            " <- ".join(reversed(frames)),
            _http_client.HTTPSConnection is not _orig_https_conn,
        )
        ATTRIB_NET.append(rec)
        print(
            f"[gate15-net-attrib] {rec[0]} <- {rec[1]} | thread={rec[2]}"
            f" t+{rec[3]}s caller={rec[4]} HTTPSConn_replaced={rec[5]}",
            file=sys.stderr,
        )
        _dump_ark_pool(hp)

    original_connect = socket.socket.connect

    def _counting_connect(self, address):
        try:
            host, port = address[0], address[1]
        except Exception:
            host, port = repr(address), "?"
        hp = f"{host}:{port}"
        SOCKET_CALLS.append((hp, CURRENT_TEST))
        # D-105：归因必须在 raise **之前**跑。原顺序是「先拦后归因」⇒ 被拦下的
        # 外发**永远拿不到调用栈**，只剩一个 CURRENT_TEST 标签——而 CURRENT_TEST 是
        # 模块全局量，后台/跨用例的连接会被**贴到当时正在跑的那个用例头上**
        # （实测 2026-10-01：api.cheaperinference.com:443 被记成
        # test_09_worker_fails_fast_when_ark_fails，但该用例单独 armed 跑是 0 连接）。
        # 账 C 已在上面先记，不受此处顺序影响。
        if GATE15_ATTRIB:
            _attrib_net_record(hp, host)
        # #63 四：套件级 fail-closed —— 非回环一律 RuntimeError（回环白名单
        # 由 _is_loopback_host 裁定）。SOCKET_CALLS 已先记，账 C 不受影响。
        if _tripwire_depth > 0 and not _is_loopback_host(host):
            stack = "".join(traceback.format_stack()).rstrip()
            print(f"[gate15-tripwire] BLOCKED {hp} <- {CURRENT_TEST}", file=sys.stderr)
            # D-105：栈必须落到 stderr。被拦下的 RuntimeError 会被 llm.py:718 之类的
            # 宽 except 吞掉（那正是本行存在的意义），栈随异常消息一起消失 ⇒
            # 事后无法知道是谁发的。stderr 不会被吞。
            print("[gate15-tripwire] 栈:\n" + stack, file=sys.stderr)
            raise RuntimeError(
                f"[gate15-tripwire] 套件内禁止非回环外发 connect: {hp}"
                f" <- {CURRENT_TEST} | thread={threading.current_thread().name}"
                f"（#62 二 / #63 四 套件级网）\n完整调用栈:\n{stack}")
        return original_connect(self, address)

    socket.socket.connect = _counting_connect

    # 防御缝（#62 三·A 双缝之二）：若某测试把 socket.socket.connect 打桩换掉，
    # 非回环地址仍在此被拦。只做检查后放行原函数，正常路径不重复计数
    # （计数在 connect 包装里）。
    _orig_create_connection = socket.create_connection

    def _guarded_create_connection(address, *args, **kwargs):
        host = address[0] if isinstance(address, tuple) else address
        if _tripwire_depth > 0 and not _is_loopback_host(host):
            hp = f"{host}:{address[1] if isinstance(address, tuple) else '?'}"
            SOCKET_CALLS.append((hp, CURRENT_TEST))
            stack = "".join(traceback.format_stack()).rstrip()
            print(f"[gate15-tripwire] BLOCKED {hp} <- {CURRENT_TEST}", file=sys.stderr)
            # D-105：实测这条**防御缝**才是真正拦下外发的那一条（`socket.create_connection`，
            # 即 http.client/urllib3 走的路），不是上面的 socket.connect 主缝 ⇒ 只补主缝
            # 等于没补。栈落 stderr，因为下面这个 RuntimeError 会被 llm.py:718 的宽 except 吞掉。
            print("[gate15-tripwire] 栈:\n" + stack, file=sys.stderr)
            raise RuntimeError(
                f"[gate15-tripwire] 套件内禁止非回环外发 create_connection: {hp}"
                f" <- {CURRENT_TEST} | thread={threading.current_thread().name}"
                f"（#62 三·A 防御缝）\n完整调用栈:\n{stack}")
        return _orig_create_connection(address, *args, **kwargs)

    socket.create_connection = _guarded_create_connection

    # M3-c：对五目录树做逐用例前后 stat 快照（GATE15_ATTRIB=1 才生效）
    def _snapshot_attrib_tree():
        snap = {}
        base = ROOT
        for d in ATTRIB_DIRS:
            root = base / d
            if not root.exists():
                continue
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [x for x in dirnames if x != "__pycache__"]
                for fn in filenames:
                    p = os.path.join(dirpath, fn)
                    rel = os.path.relpath(p, base)
                    try:
                        st = os.stat(p)
                        snap[rel] = (st.st_size, st.st_mtime_ns, st.st_ino)
                    except OSError:
                        snap[rel] = None
        return snap

    def _attrib_diff(before, after):
        changed = []
        for k in sorted(set(before) | set(after)):
            b, a = before.get(k), after.get(k)
            if b == a:
                continue
            if b is None:
                changed.append(f"created {k}")
            elif a is None:
                changed.append(f"deleted {k}")
            else:
                changed.append(f"modified {k} (size {b[0]}->{a[0]})")
        return changed

    def _dump_write_attrib():
        if not GATE15_ATTRIB or not WRITE_ATTRIB:
            return
        print(
            f"[gate15-attrib] {len(WRITE_ATTRIB)} test(s) wrote into "
            f"{ATTRIB_DIRS}:",
            file=sys.stderr,
        )
        for tid, changes in WRITE_ATTRIB:
            print(f"  {tid}", file=sys.stderr)
            for c in changes:
                print(f"    {c}", file=sys.stderr)

    # 用例名归属：包一层 TestCase.run，把当前 id() 记进模块全局
    original_run = unittest.case.TestCase.run

    def _run_with_attribution(test_case, *args, **kwargs):
        global CURRENT_TEST
        prev = CURRENT_TEST
        CURRENT_TEST = test_case.id()
        if GATE15_ATTRIB:
            before = _snapshot_attrib_tree()
        try:
            return original_run(test_case, *args, **kwargs)
        finally:
            if GATE15_ATTRIB:
                changed = _attrib_diff(before, _snapshot_attrib_tree())
                if changed:
                    WRITE_ATTRIB.append((test_case.id(), changed))
            CURRENT_TEST = prev

    unittest.case.TestCase.run = _run_with_attribution

    # 清单交付（#54 二·5）：进程结束时把 (host:port, 用例) 去重计数打印到 stderr。
    # 只打印、不断言 0；进程结束随进程消亡，无状态残留。
    def _dump_socket_calls():
        _dump_write_attrib()  # M3-c：写入归属清单也走同一 atexit
        # M4-a：非回环取证记录汇总（现场已实时打印，此处汇总防 stderr 乱序丢失）
        if GATE15_ATTRIB and ATTRIB_NET:
            print(f"[gate15-net-attrib] summary: {len(ATTRIB_NET)} non-loopback record(s)",
                  file=sys.stderr)
            for rec in ATTRIB_NET:
                print(f"  {rec[0]} <- {rec[1]} | thread={rec[2]} t+{rec[3]}s"
                      f" caller={rec[4]} HTTPSConn_replaced={rec[5]}", file=sys.stderr)
        if not SOCKET_CALLS:
            print("[gate15-socket-spy] 0 real socket.connect()", file=sys.stderr)
            return
        from collections import Counter
        agg = Counter(SOCKET_CALLS)
        print(
            f"[gate15-socket-spy] {len(SOCKET_CALLS)} socket.connect() call(s):",
            file=sys.stderr,
        )
        for (hp, test), n in sorted(agg.items()):
            print(f"  {n}x {hp} <- {test}", file=sys.stderr)

    atexit.register(_dump_socket_calls)


def install_tripwire():
    """沙箱级嵌套装填（#63 四：套件基线已在 import 时置 1，本函数只是在
    基线之上 +1，供 tearDownModule 里 remove_tripwire 配对使用；
    历史红证：注入 203.0.113.1:443 必须炸，见台账 P-07）。"""
    global _tripwire_depth
    _install_socket_spy()  # connect 包装在位（幂等）
    _tripwire_depth += 1


def remove_tripwire():
    """下限 = 套件基线 1（#63 四）：沙箱撤防**绝不会**把套件级网撤掉。"""
    global _tripwire_depth
    _tripwire_depth = max(1, _tripwire_depth - 1)


_tripwire_depth = 0
ORIGINALS = {}


def install():
    """幂等安装拦截。返回 (已安装?, 拦截的属性名列表)。"""
    global _installed
    if _installed:
        return True, ("_send_via_bridge", "_send_direct")
    import notify
    # D-148b：保存真实出口，供"必须测 notify 本体硬闸"的用例临时还原（用例内仍有计数器兜底）
    ORIGINALS["_send_via_bridge"] = notify._send_via_bridge
    ORIGINALS["_send_direct"] = notify._send_direct
    p1 = mock.patch.object(notify, "_send_via_bridge", _recorder("bridge"))
    p2 = mock.patch.object(notify, "_send_direct", _recorder("direct"))
    p1.start()
    p2.start()
    _install_socket_spy()
    # 不 stop：拦截必须覆盖整个套件生命周期（进程结束即随进程消亡）
    _installed = True
    return True, ("_send_via_bridge", "_send_direct")


install()
