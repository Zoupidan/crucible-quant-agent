#!/usr/bin/env python3
"""架构孤儿扫描器：找出「造好了、测过了、但生产路径零引用」的模块。

## 为什么需要它（这是根因修复，不是文档）

本项目反复出现同一模式 —— **模块被造出来 + 单测通过 + 无人调用**：
  · `nodes/message.py` 的 critic/debate/reflection：`DEFAULT_NEXT` 里有这三跳，
    但 `NODES` 未注册、无节点返回它们，且**全仓零个模块 import message**
  · 交付白名单 8 个模板全部不可达（地基审计 F-A）
  · `positive_control.py`（标注"架构审计 P0"）、`factor_eval.py`（因子评估）等 8 个库型模块
  · `factor_eval.py` 更是**没有任何 main/`__main__`**，连手动跑都不可能 ——
    其产物 `evolution/factor_eval.json` 因此永不刷新，直接造成"846 个因子均匀抽样、
    仅 5 个有评估"（遗留问题 D3）

**根因是流程性的**：交付标准只验收"模块存在且测试通过"，不验收"是否被生产路径调用"。
本扫描器把该验收变成可机械执行、可纳入测试的判据。

用法：
    python3 scripts/arch_orphan_scan.py            # 打印报告
    python3 scripts/arch_orphan_scan.py --json     # 机器可读（供测试与 CI 消费）

判定口径（严格，避免误报）：
  「生产引用」= 除自身、除 `tests/`、除 `scripts/` 之外的任何
  `import X` / `from X import` / `"X"` 字符串引用。
  · 仅被 tests 引用 ⇒ `ORPHAN`（测试证明它能跑，不证明它被用）
  · 完全无人引用   ⇒ `ORPHAN-NOTEST`
  · 显式登记为入口/服务/工具（见 ENTRY_POINTS）⇒ 不算孤儿（它们本就不该被 import）
"""
import ast
import json
import os
import re
import sys

# 入口点 / 服务 / 独立工具：本就不该被任何模块 import，故不算孤儿。
# 每一项都必须有明确理由，否则就是拿白名单掩盖问题。
ENTRY_POINTS = {
    "main": "systemd 入口（ExecStart=python3 agent/main.py）",
    "webui": "只读监控面板，独立启动的 HTTP 服务",
    "prefetch": "行情预取工具，人工/定时调用",
    "ocserver": "opencode 反代服务，独立 systemd 服务",
    "ocexec": "opencode CLI 后端，被 ocserver 以子进程调用",
}

# 验收仪器（instrument_registry 登记的验收工具）：刻意不接生产线，由
# `instrument_registry.py --accept` 流程人工验收。不算孤儿，也不算原型。
INSTRUMENTS = {
    "canary": "对抗性金丝雀：门禁削弱/短路基自检（instrument_registry 登记）",
    "audit_lookahead": "前视/未来函数源码级审计（instrument_registry 登记）",
    "positive_control": "正对照验收：合成 edge 须过全部门禁（instrument_registry 登记）",
}

# 原型 / 一次性脚本（已清理）。
PROTOTYPES = set()


def _base_dir():
    return os.environ.get(
        "TRADING_HOME",
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _module_name(path):
    return os.path.splitext(os.path.basename(path))[0]


def _collect_refs(scan_files):
    """返回 (refs, origin)：refs[源模块] = 它引用的模块名集合；origin[源模块] = prod/test/scripts。"""
    refs, origin = {}, {}
    for p in scan_files:
        name = _module_name(p)
        norm = p.replace("/", os.sep).replace("\\", os.sep)
        parts = norm.split(os.sep)
        if "tests" in parts or os.path.basename(p).startswith("test_"):
            origin[name] = "test"
        elif "scripts" in parts:
            origin[name] = "scripts"
        else:
            origin[name] = "prod"
        try:
            with open(p, encoding="utf-8") as f:
                text = f.read()
            tree = ast.parse(text)
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    found.add(a.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                found.add(node.module.split(".")[0])
        # ⚠️ 曾经这里还有一条"字符串字面量也算引用"的启发式，用于捕获
        # `subprocess`/动态加载。但它会**误报**：任何只是**提到**某模块名的字符串
        # 都会被算作"接线"。实测教训 —— `instrument_registry.py` 为了给仪器算
        # 依赖指纹而写下 `"agent/audit_lookahead.py"` 这样的路径串，
        # 于是 `audit_lookahead` 被误判为"已接线"并**从孤儿清单里消失**，
        # 棘轮随之报"BASELINE 条目已解决"。
        # 「提到」不等于「调用」—— 故收紧为**仅认 import**
        # （systemd 直接启动的模块由 _unit_launched_modules 单独识别）。
        refs.setdefault(name, set())
        refs[name] |= found
    return refs, origin


def _unit_launched_modules(base=None):
    """从 `deploy/*.service|*.timer` 的 ExecStart 解析被 **systemd 直接启动**的模块。

    为什么这是合法的"接线"：本系统整体由 systemd 驱动 —— 连 `main.py` 也只是被
    ExecStart 拉起（`systemctl` 启动，没有任何模块 import 它）。因此一个模块若被 unit
    直接执行（例如"每日刷新因子评估面"这类**不应占用主服务内存预算**的独立任务），
    它就是生产路径的一部分，不应判为孤儿。
    判据严格：必须是 ExecStart/ExecStop/ExecReload 行里出现的 `<name>.py`。
    """
    base = base or _base_dir()
    d = os.path.join(base, "deploy")
    out = set()
    if not os.path.isdir(d):
        return out
    for fn in sorted(os.listdir(d)):
        if not fn.endswith((".service", ".timer")):
            continue
        try:
            with open(os.path.join(d, fn), encoding="utf-8", errors="ignore") as f:
                txt = f.read()
        except OSError:
            continue
        for line in txt.splitlines():
            s = line.strip()
            if s.startswith(("ExecStart", "ExecStop", "ExecReload")):
                out.update(re.findall(r"([a-z_][a-z0-9_]+)\.py", s))
    return out


def find_orphans(base=None):
    """返回孤儿模块清单：[{module, bytes, kind, only_tests}]。

    kind: ORPHAN（仅测试引用） / ORPHAN-NOTEST（完全无人引用）
    已从结果中剔除 ENTRY_POINTS（入口/服务/工具，本就不该被 import）
    与 systemd unit 直接启动的模块。
    """
    base = base or _base_dir()
    agent = os.path.join(base, "agent")
    nodes = os.path.join(agent, "nodes")

    prod_files = []
    init_files = []          # __init__.py：它们是**接线者**（例如 nodes/__init__.py 里
                             # `from learn import run as learn_run` 就是节点的注册方式），
                             # 故必须计入"谁引用了谁"，但它们自身不是待判孤儿。
    for d in (agent, nodes):
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".py"):
                continue
            if fn == "__init__.py":
                init_files.append(os.path.join(d, fn))
            else:
                prod_files.append(os.path.join(d, fn))
    prod_mods = {_module_name(p): p for p in prod_files}

    scan_files = list(prod_files) + list(init_files)
    for d in (os.path.join(base, "tests"), os.path.join(base, "scripts")):
        if os.path.isdir(d):
            for fn in sorted(os.listdir(d)):
                if fn.endswith(".py"):
                    scan_files.append(os.path.join(d, fn))
    # 顶层入口（main.py 可能被 gui/服务调用）
    _m = os.path.join(agent, "main.py")
    if os.path.exists(_m) and _m not in scan_files:
        scan_files.append(_m)

    refs, origin = _collect_refs(scan_files)
    via_unit = _unit_launched_modules(base)

    out = []
    for mod, path in sorted(prod_mods.items()):
        if (mod in ENTRY_POINTS or mod in PROTOTYPES
                or mod in INSTRUMENTS or mod in via_unit):
            continue
        prod_users, test_users = [], []
        for src, targets in refs.items():
            if src == mod or mod not in targets:
                continue
            (test_users if origin.get(src) == "test" else prod_users).append(src)
        if prod_users:
            continue
        try:
            size = os.path.getsize(path)
        except OSError:
            size = 0
        out.append({
            "module": mod,
            "bytes": size,
            "kind": "ORPHAN" if test_users else "ORPHAN-NOTEST",
            "only_tests": sorted(test_users),
        })
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    orph = find_orphans()
    if "--json" in argv:
        print(json.dumps(orph, ensure_ascii=False, indent=1))
        return 0
    print("=" * 96)
    print("架构孤儿模块（生产路径零引用，已剔除入口点/原型）")
    print("=" * 96)
    total = 0
    for o in sorted(orph, key=lambda x: -x["bytes"]):
        total += o["bytes"]
        print("  %-14s %7d B  %-26s 仅测试引用=%s"
              % (o["kind"], o["bytes"], o["module"],
                 ",".join(o["only_tests"]) or "无"))
    print("  ---- 合计 %d 个 / %.0f KB" % (len(orph), total / 1024))
    print()
    print("  已登记入口/服务/工具（不算孤儿）: %s" % ", ".join(sorted(ENTRY_POINTS)))
    print("  原型脚本（位置问题，非接线问题）: %s" % ", ".join(sorted(PROTOTYPES)))
    return 1 if orph else 0


if __name__ == "__main__":
    raise SystemExit(main())
