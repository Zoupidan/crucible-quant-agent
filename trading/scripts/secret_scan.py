"""密钥/凭据机械扫描（2026-09-13 凭据事故后加固）。

背景：`CONTRIBUTING.md` 一直写着"提交前跑密钥模式扫描"，但那只是**文字纪律**，
从无脚本与执行点 ⇒ 实测 8 组活凭据进入 git、且生产 SSH 私钥可从对象库恢复。
本脚本把该纪律变成**可执行断言**（`tests/test_no_tracked_secrets.py` 在跑测试时强制）。

用法：
    python3 scripts/secret_scan.py            # 扫本仓库**被跟踪**文件（默认，CI/测试口径）
    python3 scripts/secret_scan.py --all      # 扫工作区全部文件（含未跟踪）
    python3 scripts/secret_scan.py --path X   # 只扫指定文件/目录

退出码：0=干净；1=命中；2=环境问题（如无 git）。
"""
import argparse
import os
import re
import subprocess
import sys

# 明确的脱敏占位标记：出现这些字样即认为已被刻意遮蔽，不算泄漏
ALLOW_MARKERS = ("REDACTED", "TESTPLACEHOLDER", "PLACEHOLDER", "EXAMPLE",
                 "YOUR_", "CHANGEME", "<api", "xxxx")

# 高危形状（宁可误报不可漏报；误报用 ALLOW_MARKERS 或 --path 排除）
PATTERNS = [
    ("openai/deepseek 风格 key", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}")),
    ("方舟/ark 风格 key", re.compile(r"\bark-[A-Za-z0-9_\-]{20,}")),
    ("Telegram bot token", re.compile(r"\b\d{8,12}:[A-Za-z0-9_\-]{30,}")),
    ("key 命名的长字面量", re.compile(
        r"(?i)(api[_-]?key|secret|token|password|passwd)\s*[:=]\s*['\"]([A-Za-z0-9_\-]{24,})['\"]")),
    ("UUID 形态的 key 赋值", re.compile(
        r"(?i)(key|token|secret)\s*[:=]\s*['\"]"
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}['\"]")),
    ("私钥 PEM 头", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]

# 允许出现"形状像 key"的文件（正当用途，且本身被 .gitignore 排除在跟踪之外）
SKIP_NAMES = {"secret_scan.py", "test_no_tracked_secrets.py"}
SKIP_SUFFIX = (".pyc", ".png", ".jpg", ".webp", ".gz", ".tar", ".zip", ".pem")
TEXT_SUFFIX = (".py", ".sh", ".md", ".json", ".txt", ".yaml", ".yml", ".toml",
               ".service", ".timer", ".conf", ".cfg", ".ini", ".env", ".example", "")
MAX_BYTES = 2_000_000


def repo_root(start):
    out = subprocess.run(["git", "-C", start, "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True)
    if out.returncode != 0:
        return None
    return out.stdout.strip()


def tracked_files(root):
    out = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True)
    if out.returncode != 0:
        return []
    return [f for f in out.stdout.split("\n") if f]


def walk_files(root):
    skip_dirs = {".git", "node_modules", "__pycache__", ".pytest_cache", ".opencode"}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in skip_dirs]
        for f in fn:
            yield os.path.relpath(os.path.join(dp, f), root).replace("\\", "/")


def scan_file(path, rel):
    if os.path.basename(rel) in SKIP_NAMES or rel.endswith(SKIP_SUFFIX):
        return []
    if not rel.endswith(TEXT_SUFFIX):
        return []
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return []
        text = open(path, encoding="utf-8", errors="ignore").read()
    except OSError:
        return []
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if any(m in line for m in ALLOW_MARKERS):
            continue
        for label, rx in PATTERNS:
            for m in rx.finditer(line):
                token = m.group(0)
                if any(mk in token for mk in ALLOW_MARKERS):
                    continue
                head = token[:10] + "…"
                hits.append((rel, lineno, label, head))
    return hits


def main(argv=None):
    ap = argparse.ArgumentParser(description="密钥/凭据机械扫描")
    ap.add_argument("--all", action="store_true", help="扫工作区全部文件（默认只扫被跟踪文件）")
    ap.add_argument("--path", default=None, help="只扫指定文件或目录（相对 --root）")
    ap.add_argument("--root", default=None,
                    help="扫描根（默认取本脚本所在 git 仓库；可指向兄弟仓库如交接根目录）")
    args = ap.parse_args(argv)

    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(args.root) if args.root else (repo_root(here) or os.path.dirname(here))

    if args.path:
        target = os.path.abspath(os.path.join(root, args.path))
        if os.path.isfile(target):
            rels = [os.path.relpath(target, root).replace("\\", "/")]
        else:
            prefix = os.path.relpath(target, root).replace("\\", "/")
            rels = [f for f in walk_files(root) if f.startswith(prefix)]
    elif args.all:
        rels = list(walk_files(root))
    else:
        rels = tracked_files(root)
        if not rels:
            print("⚠ 未能取得被跟踪文件列表（git 不可用？）", file=sys.stderr)
            return 2
    hits = []
    for rel in rels:
        hits.extend(scan_file(os.path.join(root, rel), rel))

    if hits:
        print("🚨 发现疑似凭据（{} 处）：".format(len(hits)))
        for rel, lineno, label, head in hits:
            print("  {}:{}  [{}]  {}".format(rel, lineno, label, head))
        print("\n处置：脱敏为占位符（含 REDACTED/TESTPLACEHOLDER 字样即被本扫描器认可），"
              "并检查 git 历史（历史重写见 docs/SECRET_REMEDIATION_2026-09-13.md）。")
        return 1
    print("✅ 未发现疑似凭据（扫描范围：{}，共 {} 个文件）".format(
        "全工作区" if args.all else "被跟踪文件", len(rels)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
