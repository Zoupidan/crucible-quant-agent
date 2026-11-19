#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""普查「无声明的静默降级」：两种形态（D-113 + D-114）

  形态 A `pass/continue` —— except 体只有 pass/continue，且所在物理行无解释性注释、
        处理器内无任何 log./logging. 调用。
  形态 B `return 常量` —— except 体只有一条 `return <expr>`。**这是铁律 10 点名的
        同罪形态**（「`except: return []` 与本条同罪」），D-113 首版**结构上看不见它**
        （`_is_pass_continue` 只认 pass/continue）⇒ 已发布的「119→118」是漏计，
        见宪法 §77 / D-114。

形态 B 再分三档（**分类是给人看的，不是缺陷计数**，D-071）：
  · `disclosed`     —— 返回值里带字符串（理由随值一起交给消费方），如
                       `return (False, f'signal_sandbox 不可用: {e}')`
  · `silent_const`  —— 返回裸常量/空容器，理由无处可寻，如 `return []`
  · `nonconst`      —— 返回非常量（部分构建出的对象、命名默认值），需人工判读

与 tools/audit_silent_degradation.py 的区别（两者是**不同的判据**，别混引）：
  · audit_silent_degradation 判「except 块内无 log 且无来源字符串」⇒ 覆盖**全部** except
    （469 个），返回上界；
  · 本工具只判**未声明**的吞异常：体为空转**或常量兜底**，且**无注释**、**无 log**、
    且返回值**不带理由**。

判据可脚本化（§1.1 第③关）；退出码：0 = 扫到了东西并正常报告，2 = 零结果（fail-closed，
不许把「没扫到」渲染成「全都干净」——D-105 教训）。
⚠️ 本文件有**常驻正/负控制** `tests/test_d114_bare_except_census.py`：D-113 首版的
  单元自检是一次性跑的、没进树，等于没有；而 `_is_declaration` 的 pragma 剥离规则
  已经因为误判阳性样本返工过两版，没有常驻锁就会再退回去。
"""
import ast
import io
import os
import sys
import tokenize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")


_PRAGMA_PREFIXES = ("noqa", "type:", "pylint", "pragma", "nosec", "flake8",
                    "isort", "fmt:", "ruff", "mypy", "coverage")


def _is_declaration(text):
    """该注释是否**声明了意图**。

    ⚠️ linter 指令（`# noqa: BLE001` 等）**不算**声明——它是对工具说的，不是对读者的。
    首版把 `# noqa: BLE001` 当成「已声明」，导致 `evolve_pop.py:346` 这个**已知的
    阳性样本**被过滤掉（判据抓不到已知失败 ⇒ 不是检测器）。

    ⚠️ 但一条注释**可以既是指令又是声明**（`# noqa: BLE001 —— 单个补测失败不阻塞`）。
    第二版整条丢弃 ⇒ 误报 `evolve_pop.py:460/:533` 这类**已声明**的兄弟。
    正确规则：**剥掉开头的 pragma 标记后，若还剩解释文字，才算声明**。
    判据自检见 tests/test_d114_bare_except_census.py（必须同时抓到已知阳性、
    且不误报已声明的兄弟）。
    """
    t = text.lstrip("#").strip()
    if not t:
        return False
    low = t.lower()
    for p in _PRAGMA_PREFIXES:
        if not low.startswith(p):
            continue
        rest = t[len(p):]
        if rest.startswith(":"):
            rest = rest[1:]
        # 贪心吃掉「代码 token」——`BLE001` / `ignore` / `disable=E501` 都不是解释文字。
        # 遇到破折号/分号等分隔符即停，剩下的才是**对读者说的**声明。
        i = 0
        while i < len(rest) and (rest[i].isalnum() or rest[i] in "_,-= \t[]"):
            i += 1
        rest = rest[i:].lstrip(" \t—–-:;,.")
        return bool(rest)
    return bool(t.strip(" \t—–-:;,.?!、。！"))


def _comment_lines(path):
    out = set()
    try:
        with open(path, "rb") as f:
            for tok in tokenize.tokenize(f.readline):
                if tok.type != tokenize.COMMENT:
                    continue
                if _is_declaration(tok.string):
                    out.add(tok.start[0])
    except Exception:
        pass
    return out


def _handler_body(node):
    """去掉纯常量表达式（docstring 之类）后的处理器体。"""
    return [n for n in node.body
            if not isinstance(n, ast.Expr)
            or not isinstance(getattr(n, "value", None), ast.Constant)]


def _is_pass_continue(node):
    """形态 A：体是空转。"""
    body = _handler_body(node)
    if not body:
        return False
    for n in body:
        if isinstance(n, ast.Pass):
            continue
        if isinstance(n, ast.Continue):
            continue
        return False
    return True


def _classify_return(value):
    """形态 B：给 `return <expr>` 分类，返回 (档位, 文本)。

    ⚠️ 分档**不是缺陷计数**：三者都可能是对的（`disclosed` 那档通常是 D-110 式
    fail-closed 且带理由，`nonconst` 多为部分构建结果）。工具的职责是**枚举 + 标出
    「静默」那一档**，不是替人下结论。
    """
    if value is None:
        return "silent_const", "None"
    try:
        text = ast.unparse(value)
    except Exception:
        return "nonconst", "<?>"
    # 理由随值走 ⇒ 自披露
    for n in ast.walk(value):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return "disclosed", text
    # 裸常量/空容器 ⇒ 理由无处可寻
    # ⚠️ 必须滤掉 `ast.expr_context`（Load/Store/Del）：`ast.walk` 会把它一起吐出来，
    # 而它是 `List`/`Name` 的子节点，**不是**「这个值来自计算」的证据。
    # 漏掉它 ⇒ `return []` 被错分到 nonconst ⇒ 静默降级计数被系统性低估。
    nodes = [n for n in ast.walk(value)
             if not isinstance(n, ast.expr_context)]
    trivial_types = (ast.Constant, ast.List, ast.Dict, ast.Set, ast.Tuple)
    if nodes and all(isinstance(n, trivial_types) for n in nodes):
        return "silent_const", text
    return "nonconst", text


def _is_return_fallback(node):
    """形态 B：体只有一条 `return <expr>`（含 `return` 裸体）。"""
    body = _handler_body(node)
    if len(body) != 1 or not isinstance(body[0], ast.Return):
        return None
    return _classify_return(body[0].value)


def _has_log_call(node):
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            nm = getattr(f, "attr", None) or getattr(f, "id", None) or ""
            if nm in ("warning", "error", "exception", "info", "critical", "log"):
                return True
        if isinstance(n, ast.Attribute) and n.attr in ("warning", "error", "exception"):
            return True
    return False


def scan(agent_dir=None):
    """返回 (rel, lineno, shape, tier, text, exc) 六元组；shape ∈ {A,B,PARSE_FAIL}。

    ⚠️ `agent_dir` 是**唯一可注入出口**（判据自检纪律：判据必须能被合成样本驱动，
    否则就只能被真实树的结构绑架，改了判据自己不知道）。`tools/_d114_negtest.py`
    靠它做**内存回退**：把形态 B 的规则退回成 D-113 首版的 pass-only，重跑同一批
    断言，必须「该红全红、不该红全绿」。
    """
    base = os.path.dirname(os.path.abspath(agent_dir or AGENT))
    rows = []
    for dirpath, _dirs, files in os.walk(agent_dir or AGENT):
        for fn in sorted(files):
            if not fn.endswith(".py"):
                continue
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, base).replace(os.sep, "/")
            try:
                with io.open(p, encoding="utf-8") as fh:
                    src = fh.read()
                tree = ast.parse(src)
            except Exception as e:
                rows.append((rel, 0, "PARSE_FAIL", "", "", str(e)[:60]))
                continue
            comments = _comment_lines(p)
            for node in ast.walk(tree):
                if not isinstance(node, ast.ExceptHandler):
                    continue
                if _is_pass_continue(node):
                    shape, tier, text = "A", "empty", "pass/continue"
                else:
                    got = _is_return_fallback(node)
                    if got is None:
                        continue
                    tier, text = got
                    shape = "B"
                    if tier == "disclosed":
                        # 理由随值交给消费方：不是「静默」，不报。
                        continue
                if _has_log_call(node):
                    continue
                ln = node.lineno
                has_cmt = any((ln - 1) <= c <= (node.end_lineno or ln) for c in comments)
                if has_cmt:
                    continue
                exc = ast.unparse(node.type) if node.type else "bare"
                rows.append((rel, ln, shape, tier, text, exc))
    return rows


def main():
    if not os.path.isdir(AGENT):
        sys.stderr.write("agent/ 缺失，普查无效\n")
        return 2
    rows = scan()
    real = [r for r in rows if r[2] != "PARSE_FAIL"]
    if not real:
        sys.stderr.write("零结果：agent/ 下未扫到任何未声明的静默降级——"
                         "这是空普查，不是「全都干净」\n")
        return 2
    a_rows = [r for r in real if r[2] == "A"]
    b_silent = [r for r in real if r[2] == "B" and r[3] == "silent_const"]
    b_other = [r for r in real if r[2] == "B" and r[3] == "nonconst"]
    for r in sorted(real, key=lambda x: (x[0], x[1])):
        print("%-40s :%-5d %s/%-12s %-30s %s" % (r[0], r[1], r[2], r[3], r[4], r[5]))
    print("=" * 72)
    print("形态 A 无声明空转 except（体仅 pass/continue）      = %d" % len(a_rows))
    print("形态 B 无声明常量兜底 except（体仅 return 常量）    = %d" % len(b_silent))
    print("  └ 其中 nonconst（需人工判读，不等于缺陷）        = %d" % len(b_other))
    print("合计未声明静默降级 = %d" % len(real))
    print("⚠️ 这是**上界不是缺陷数**：判据只能标出「静默」形态，方向必须逐条判读（D-071）。")
    for r in rows:
        if r[2] == "PARSE_FAIL":
            print("  ⚠ 解析失败（未计入本普查）：%s :%d %s" % (r[0], r[1], r[5]))
    return 0


if __name__ == "__main__":
    sys.exit(main())