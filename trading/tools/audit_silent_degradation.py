#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-066 普查：全仓 LLM 消费端的"失败是否可见"矩阵。

判据（照 audit.py 2026-09-13 R4 先例立的三条标准）：
  ① 失败时是否 log（留下原因）
  ② 产物/返回值里是否标注来源（下游可观测）
  ③ 降级后的内容是否可能被误当成真实结论（说谎风险）
"""
import ast
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
AG = os.path.join(TRADING, "agent")
if AG not in sys.path:
    sys.path.insert(0, AG)

LOG_NAMES = {"log", "logger", "info", "warning", "warn", "error", "exception",
             "critical", "debug", "board", "notify", "print", "_log", "emit"}
SOURCE_HINTS = ('"source"', "'source'", "source=", "fallback", "degraded",
                "unavailable", "llm_ok", "llm_failed")

rows = []
parse_fail = []
if not os.path.isdir(AG):
    sys.stderr.write("FATAL: agent/ 目录不存在：%s\n" % AG)
    raise SystemExit(2)
for base, dirs, files in os.walk(AG):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    for fn in sorted(files):
        if not fn.endswith(".py"):
            continue
        p = os.path.join(base, fn)
        rel = os.path.relpath(p, TRADING).replace("\\", "/")
        try:
            src = io.open(p, encoding="utf-8").read()
            tree = ast.parse(src)
        except Exception as _e:
            # D-105：原先静默 continue —— 文件读不到/语法错就从普查里消失，
            # 而报告对此只字不提（同样是「没测到报成测了」）。改为记账并报出。
            parse_fail.append((rel, "%s: %s" % (type(_e).__name__, _e)))
            continue
        lines = src.splitlines()
        # 找出所有 except 块，判断是否 (a) 记日志 (b) 提到 source/降级
        for node in ast.walk(tree):
            if not isinstance(node, ast.ExceptHandler):
                continue
            has_log = False
            mentions_source = False
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call):
                    nm = (getattr(sub.func, "attr", None)
                          or getattr(sub.func, "id", None) or "")
                    if nm in LOG_NAMES:
                        has_log = True
                if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                    if any(h.strip('"\'') in sub.value
                           for h in SOURCE_HINTS if len(h) > 4):
                        mentions_source = True
            # D-105：原先取「except 行起固定 14 行」的窗口 ⇒ 短处理器（`except: pass`
            # 只有 1 行）会**继承后面 13 行无关代码**的 log/来源标记，把真正不可见的
            # 降级误判成「有日志」⇒ 本普查一直朝**乐观**方向偏，而这正是要查的那一侧。
            # 改为只取**处理器真实体**的跨度。判据必须是它实际度量的东西。
            end = getattr(node, "end_lineno", None)
            if not end:
                end = max((getattr(s, "end_lineno", None) or s.lineno)
                          for s in node.body)
            body = "\n".join(lines[node.lineno - 1:end])
            rows.append((rel, node.lineno, has_log, mentions_source,
                         body.strip()[:70].replace("\n", " | ")))

print("=" * 96)
# D-105：0 个 except 块时旧版打印 "0 / 0 (0%)" 并照样打出「全仓性问题」的结论横幅
# ⇒ 一次路径没对上的调用会读成「全仓干净」。普查什么都没看时必须响亮失败。
if not rows:
    sys.stderr.write(
        "FATAL: 解析到 0 个 except 块，但 agent/ 下存在 .py 文件 —— "
        "本工具**没有普查到任何东西**，绝不可读成「0%% 不可见 = 干净」。\n"
        "  AG=%s\n  .py 文件数=%d\n  解析失败=%d\n"
        % (AG, sum(1 for _b, _d, _f in os.walk(AG) for x in _f if x.endswith(".py")),
           len(parse_fail)))
    raise SystemExit(2)
if parse_fail:
    print("  ⚠ 解析失败（未计入本普查）= %d：" % len(parse_fail))
    for rel, why in parse_fail:
        print("      %-30s %s" % (rel, why))
    print()
print("全仓 agent/ 下 except 块的可观测性普查  共 %d 个 except 块" % len(rows))
print("=" * 96)
silent = [r for r in rows if not r[2]]
silent_no_src = [r for r in silent if not r[3]]
print("  异常被捕获但不记日志 = %d / %d  (%.0f%%)"
      % (len(silent), len(rows), 100.0 * len(silent) / max(1, len(rows))))
print("  既不记日志、也不提来源 = %d / %d  (%.0f%%)   <<< 这类失败对外完全不可见"
      % (len(silent_no_src), len(rows),
         100.0 * len(silent_no_src) / max(1, len(rows))))
print()

# 只看与 LLM 有关的（同一个文件里有 chat/chat_json/_chat_ark 调用）
print("=" * 96)
print("其中【与 LLM 调用同文件】的（这些失败会让 LLM 结果悄悄消失）")
print("=" * 96)
llm_files = set()
for base, dirs, files in os.walk(AG):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    for fn in files:
        if not fn.endswith(".py"):
            continue
        p = os.path.join(base, fn)
        try:
            s = io.open(p, encoding="utf-8").read()
        except Exception:
            continue
        if any(k in s for k in ("llm.chat", "llm.chat_json", "_chat_ark",
                                 "chat_json(", "llm._chat")):
            llm_files.add(os.path.relpath(p, TRADING).replace("\\", "/"))
sub = [r for r in rows if r[0] in llm_files]
sub_silent = [r for r in sub if not r[2]]
sub_worst = [r for r in sub if not r[2] and not r[3]]
print("  LLM 相关文件的 except 块 = %d" % len(sub))
print("  其中不记日志 = %d (%.0f%%)"
      % (len(sub_silent), 100.0 * len(sub_silent) / max(1, len(sub))))
print("  其中既不记日志也不标来源 = %d (%.0f%%)"
      % (len(sub_worst), 100.0 * len(sub_worst) / max(1, len(sub))))
print()
print("  --- 完全不可见的（按文件计数，top 12）---")
import collections
cc = collections.Counter(r[0] for r in sub_worst)
for f, n in cc.most_common(12):
    tot = sum(1 for r in sub if r[0] == f)
    print("    %-32s %d / %d" % (f, n, tot))
print()
print("  --- analyze / audit 的对照（audit 已修，analyze 未修）---")
for f in ("agent/nodes/analyze.py", "agent/nodes/audit.py"):
    a = [r for r in sub if r[0] == f]
    b = [r for r in a if not r[2] and not r[3]]
    print("    %-28s except=%d 完全不可见=%d" % (f, len(a), len(b)))
print()
print("=" * 96)
print("结论：'失败不可见'是**全仓性**问题，不是 analyze 单点。")
print("      但 analyze 是**唯一**把不可见失败直接写进进化闭环（lessons.json → 喂 LLM）的。")
print("=" * 96)
