#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scripts/prune_guard.py — 裁剪前归档（地基第二块 · R2）。**只复制，永不删除**。

背景（实测）
------------
`nodes/evolve.py:533` 每轮调 `evolve_pop._prune_dirs(D_BACKTESTS, KEEP_BACKTEST_CYCLES)`
把老的 `backtests/c<digits>/` 直接删掉。两个文件**都在禁区**
（`FORBIDDEN_FILES`），故本项**不改它们**，改为在 `evolve` **外部**加一层裁剪前钩子：

* 钩子点：`agent/graph.py::step()`，在调用 `evolve` 节点**之前**跑一次本脚本
  （`control` 节点之后、`evolve` 之前，见 `DEFAULT_NEXT`）—— 这是唯一
  保证「先归档再裁剪」的时序，且不侵入任何禁区文件。
* 本脚本也可独立跑（cron / systemd timer / 手工）：
  `python3 scripts/prune_guard.py [--dry-run] [--verify]`。

为什么是「复制」不是「移动」
----------------------------
`_prune_dirs` 的受害者集合由它自己算，本脚本**只做超集**：
把所有 `c<digits>` 按 cycle 排序，保留最新 `keep + margin` 个，其余全部归档。
换来的三条性质：

1. **本脚本永不删除任何东西** ⇒ 它自己出 bug 的最坏后果是浪费磁盘，
   不会造成数据丢失（对比：「移动」写错一个判断就永久毁掉输入）。
2. 受害集合是 `_prune_dirs` 的那个集合的**超集**（`margin >= 0` 时成立），
   多归档几轮只花几 MB，不损失正确性。
3. 删除仍由 `_prune_dirs` 负责 —— **口径不复制**（D-071：判据只能有一份实现）。
   本脚本只抄「保留窗口多大」这一个**数值**，且直接读 `agent/config.py` 的
   `KEEP_BACKTEST_CYCLES`（`--keep` / 环境变量可覆盖，覆盖会打印在头部）。

归档格式
--------
    backtests/_archive/c<cycle>.tar.gz        # 整个目录，成员路径以 c<cycle>/ 开头
    backtests/_archive/MANIFEST.jsonl         # 每行一条：cycle / tar sha1 / done.json sha1 / 成员数 / 时刻

tar.gz 而不是目录副本：一个 cycle 的 `done.json` 实测 24MB，gz 后 2.4MB（10:1），
归档 30 天 ≈ 200MB 而不是 2GB；复原是一条命令：
    tar -xzf backtests/_archive/c14104.tar.gz -C /tmp/restore
"""
from __future__ import absolute_import

import argparse
import json
import os
import re
import sys
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import analysis_inputs as ai  # noqa: E402 —— 哈希实现的单一真源（不得再写一份）
ARCHIVE_DIRNAME = "_archive"
MANIFEST_NAME = "MANIFEST.jsonl"
DEFAULT_KEEP = 10                      # = config.KEEP_BACKTEST_CYCLES 的兜底（读不到时**报错**，不静默用）
DEFAULT_MARGIN = 2                     # 超集余量：多归档 2 轮，吸收"谁先谁后"的时序误差
DEFAULT_MAX_ITEMS = 40                 # 单次钩子最多归档几轮（积压时逐轮追平，不撞超时）
STALE_TMP_SECONDS = 3600               # 半途失败留下的 *.tmp 超过该时长即清掉
CYCLE_RE = re.compile(r"^c(\d+)$")
CONFIG_RE = re.compile(r"^KEEP_BACKTEST_CYCLES\s*=\s*(\d+)", re.M)


# ──────────────────────────────────────────────────────────────────────────────
# 保留下限：唯一真源 = agent/config.py 的 KEEP_BACKTEST_CYCLES
# ──────────────────────────────────────────────────────────────────────────────
def read_keep(config_path=None):
    """→ (keep, source)。**不猜**：读不到就抛，由调用方决定是否带 --keep 显式给值。

    这里逐字解析 `config.py` 而不 `import config`：钩子每轮都要跑，import 一个
    6000 行的配置模块只为拿一个整数不划算，且 config 的导入会读 env 文件。
    风险是「抄了一个数值」—— 故 `tests/test_r1r2r3_reproducible.py` 有一条
    机械锁：解析值必须等于 `import config` 的取值，否则测试红。
    """
    env = (os.environ.get("PRUNE_GUARD_KEEP") or "").strip()
    if env:
        return max(0, int(env)), "env:PRUNE_GUARD_KEEP"
    path = config_path or os.path.join(ROOT, "agent", "config.py")
    try:
        with open(path, "r", encoding="utf-8") as f:
            txt = f.read()
    except OSError as e:
        raise RuntimeError("读不到 %s（%s: %s）⇒ 无法确定保留窗口；"
                           "请显式给 --keep" % (path, type(e).__name__, e))
    m = CONFIG_RE.search(txt)
    if not m:
        raise RuntimeError("%s 里找不到 KEEP_BACKTEST_CYCLES 的整数定义 ⇒ 拒绝猜；"
                           "请显式给 --keep" % path)
    return max(0, int(m.group(1))), "config.py:KEEP_BACKTEST_CYCLES"


def classify(build_root=None, keep=None, margin=DEFAULT_MARGIN):
    """→ (victims, kept, all_cycles)。victims = 该归档的 cycle（升序）。

    「受害者」= 除最新 `keep + margin` 个之外的所有 `c<digits>`（有 done.json 的）。
    """
    build_root = build_root or ROOT
    bt = os.path.join(build_root, "backtests")
    cyc = []
    try:
        for name in os.listdir(bt):
            m = CYCLE_RE.match(name)
            if not m:
                continue
            if not os.path.isfile(os.path.join(bt, name, "done.json")):
                continue
            cyc.append(int(m.group(1)))
    except OSError:
        return [], [], []
    cyc.sort()
    window = max(0, int(keep)) + max(0, int(margin))
    cut = max(0, len(cyc) - window)
    return cyc[:cut], cyc[cut:], cyc


# ──────────────────────────────────────────────────────────────────────────────
# 归档
# ──────────────────────────────────────────────────────────────────────────────
def _sha1_file(path):
    """**委托 `analysis_inputs.sha1_file`**（哈希实现只允许一份，AGENTS.md §1.3）。

    为什么不换成 `archive._sha256_file`：见 freeze_snapshot._sha1 的注释 ——
    本脚本 MANIFEST.jsonl 的历史记录是 40 位 sha1（`tar_sha1` / `done_sha1`），
    换算法会让既有归档的 `--verify` 全部报红，且 16 位截断比 40 位弱。
    """
    return ai.sha1_file(path)


def load_records(archive_dir):
    """→ {cycle: record}（后写的覆盖先写的；jsonl 可被人工追加）。"""
    out = {}
    path = os.path.join(archive_dir, MANIFEST_NAME)
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue          # 半行/损坏行跳过（下一次 append 会补新记录）
                if "cycle" in rec:
                    out[int(rec["cycle"])] = rec
    except OSError:
        pass
    return out


def _append_record(archive_dir, record):
    path = os.path.join(archive_dir, MANIFEST_NAME)
    line = json.dumps(record, ensure_ascii=False, sort_keys=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def _cleanup_stale_tmp(archive_dir):
    """清掉半途被杀留下的 `*.tar.gz.tmp`（钩子超时/SIGKILL 会留）。

    只删该目录下**我们自己的**临时文件，且只删超过 1 小时的：刚写完的 .tmp 可能
    正被另一个并发的钩子写入（虽然正常不该并发），宁可留着让它自然老旧。
    """
    try:
        names = os.listdir(archive_dir)
    except OSError:
        return 0
    now, killed = time.time(), 0
    for name in names:
        if not name.endswith(".tar.gz.tmp"):
            continue
        path = os.path.join(archive_dir, name)
        try:
            if now - os.path.getmtime(path) > STALE_TMP_SECONDS:
                os.unlink(path)
                killed += 1
        except OSError:
            pass
    return killed


def archive_one(build_root, cycle, archive_dir, keep=None, margin=None,
                records=None, dry_run=False):
    """归档单个 cycle → (status, record)。status ∈ {archived, already, missing, error}。"""
    src = os.path.join(build_root, "backtests", "c%d" % cycle)
    done = os.path.join(src, "done.json")
    if not os.path.isdir(src):
        return "missing", {"cycle": cycle, "reason": "目录不存在"}
    if not os.path.isfile(done):
        return "missing", {"cycle": cycle, "reason": "无 done.json"}
    tar_path = os.path.join(archive_dir, "c%d.tar.gz" % cycle)
    records = records if records is not None else {}
    prev = records.get(int(cycle))
    if prev and os.path.isfile(tar_path) and prev.get("tar_sha1"):
        if _sha1_file(tar_path) == prev["tar_sha1"]:
            return "already", prev
    if dry_run:
        return "archived", {"cycle": cycle, "dry_run": True, "would_write": tar_path}

    os.makedirs(archive_dir, exist_ok=True)
    members = 0
    tmp = tar_path + ".tmp"
    try:
        with tarfile.open(tmp, "w:gz") as tf:
            for name in sorted(os.listdir(src)):
                p = os.path.join(src, name)
                if os.path.isfile(p):
                    tf.add(p, arcname="c%d/%s" % (cycle, name))
                    members += 1
            for name in sorted(os.listdir(src)):
                p = os.path.join(src, name)
                if os.path.isdir(p):
                    for sub in sorted(os.listdir(p)):
                        sp = os.path.join(p, sub)
                        if os.path.isfile(sp):
                            tf.add(sp, arcname="c%d/%s/%s" % (cycle, name, sub))
                            members += 1
        os.replace(tmp, tar_path)
    except (OSError, tarfile.TarError) as e:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except OSError:
            pass
        return "error", {"cycle": cycle, "reason": "%s: %s" % (type(e).__name__, e)}

    record = {
        "cycle": int(cycle),
        "archived_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "tar": os.path.basename(tar_path),
        "tar_sha1": _sha1_file(tar_path),
        "tar_bytes": os.path.getsize(tar_path),
        "done_sha1": _sha1_file(done),
        "done_bytes": os.path.getsize(done),
        "members": members,
        "keep": keep,
        "margin": margin,
    }
    _append_record(archive_dir, record)
    return "archived", record


def run(build_root=None, keep=None, margin=DEFAULT_MARGIN, dry_run=False,
        quiet=False, archive_dir=None, max_items=None):
    """→ summary dict。**不删除任何 live 目录**（删除仍归 `_prune_dirs`）。

    `max_items`：单次最多归档几轮（默认 `DEFAULT_MAX_ITEMS`=40）。**必须有上限** ——
    第一次上线时积压可能有 200+ 轮（实测 `backtests/` 252 个目录），一轮跑完会
    撞穿钩子超时（180s）并留下半途状态；有上限则**每轮前进一段**，直到追平。
    受害者按 cycle **升序**处理 ⇒ 先归档马上要被删的那几轮（最紧急的先保）。
    """
    build_root = build_root or ROOT
    archive_dir = archive_dir or os.path.join(build_root, "backtests", ARCHIVE_DIRNAME)
    max_items = DEFAULT_MAX_ITEMS if max_items is None else max(0, int(max_items))
    source = "arg"
    if keep is None:
        keep, source = read_keep()
    victims, kept, allc = classify(build_root, keep, margin)
    records = load_records(archive_dir)
    if not dry_run:
        _cleanup_stale_tmp(archive_dir)
    pending = [c for c in victims if not _already_done(records, archive_dir, c)]
    batch = pending[:max_items] if max_items else []
    out = {"keep": keep, "margin": margin, "keep_source": source,
           "victims": victims, "kept": kept, "archived": [], "already": [],
           "missing": [], "errors": [], "dry_run": bool(dry_run),
           "archive_dir": archive_dir, "live_cycles": len(allc),
           "pending_total": len(pending), "deferred": len(pending) - len(batch)}
    for cyc in victims:
        if cyc not in batch:
            if cyc in pending:
                continue          # 本轮不上（留给下一轮）
            out["already"].append(int(cyc))
            continue
        status, rec = archive_one(build_root, cyc, archive_dir, keep=keep,
                                  margin=margin, records=records, dry_run=dry_run)
        if status == "archived":
            out["archived"].append(rec)
            if not dry_run:
                records[int(cyc)] = rec
        elif status == "already":
            out["already"].append(int(cyc))
        elif status == "missing":
            out["missing"].append(rec)
        else:
            out["errors"].append(rec)
    if not quiet:
        print("[prune_guard] live=%d 轮；保留 %d+%d=%d 轮（%s）；待归档 %d 轮，本轮 %d 轮%s"
              % (out["live_cycles"], keep, margin, keep + margin, source,
                 len(pending), len(batch),
                 "，余 %d 轮留待下一轮" % out["deferred"] if out["deferred"] else ""))
        for rec in out["archived"]:
            print("  → 归档 c%-6d %s（%d 个成员，%.1f KB）%s"
                  % (rec["cycle"], rec.get("tar", ""), rec.get("members", 0),
                     (rec.get("tar_bytes") or 0) / 1024.0,
                     "（dry-run）" if dry_run else ""))
        for cyc in out["already"]:
            print("  = 已归档 c%d（跳过）" % cyc)
        for rec in out["missing"]:
            print("  ! c%d %s" % (rec["cycle"], rec.get("reason")), file=sys.stderr)
        for rec in out["errors"]:
            print("  x c%d %s" % (rec["cycle"], rec.get("reason")), file=sys.stderr)
    return out


def _already_done(records, archive_dir, cycle):
    rec = records.get(int(cycle))
    if not rec or not rec.get("tar_sha1"):
        return False
    tar_path = os.path.join(archive_dir, rec.get("tar") or ("c%d.tar.gz" % int(cycle)))
    return os.path.isfile(tar_path)


def verify(build_root=None, archive_dir=None, quiet=False):
    """校验归档完整性：tar sha1 + 归档内的 done.json sha1 都要与记录一致。"""
    build_root = build_root or ROOT
    archive_dir = archive_dir or os.path.join(build_root, "backtests", ARCHIVE_DIRNAME)
    records = load_records(archive_dir)
    bad, ok = [], []
    for cyc in sorted(records):
        rec = records[cyc]
        tar_path = os.path.join(archive_dir, rec.get("tar") or ("c%d.tar.gz" % cyc))
        if not os.path.isfile(tar_path):
            bad.append((cyc, "tar 不存在：%s" % tar_path))
            continue
        got = _sha1_file(tar_path)
        if rec.get("tar_sha1") and got != rec["tar_sha1"]:
            bad.append((cyc, "tar sha1 不符：记 %s 实测 %s" % (rec["tar_sha1"], got)))
            continue
        try:
            with tarfile.open(tar_path, "r:gz") as tf:
                m = None
                for mem in tf.getmembers():
                    if mem.isfile() and os.path.basename(mem.name) == "done.json":
                        m = mem
                        break
                if m is None:
                    bad.append((cyc, "归档内没有 done.json"))
                    continue
                f = tf.extractfile(m)
                if rec.get("done_sha1") and ai.sha1_stream(f) != rec["done_sha1"]:
                    bad.append((cyc, "done.json sha1 不符：记 %s 实测 %s"
                                % (rec["done_sha1"], h.hexdigest())))
                    continue
        except (OSError, tarfile.TarError) as e:
            bad.append((cyc, "解不开：%s: %s" % (type(e).__name__, e)))
            continue
        ok.append(cyc)
    if not quiet:
        print("[prune_guard --verify] 记录 %d 条：通过 %d / 失败 %d"
              % (len(records), len(ok), len(bad)))
        for cyc, why in bad:
            print("  x c%d %s" % (cyc, why), file=sys.stderr)
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="裁剪前归档（只复制，永不删除）")
    ap.add_argument("--keep", type=int, default=None,
                    help="保留最新 N 轮（默认读 agent/config.py 的 KEEP_BACKTEST_CYCLES）")
    ap.add_argument("--margin", type=int, default=DEFAULT_MARGIN, help="超集余量（默认 2）")
    ap.add_argument("--build-root", default=None, help="仓库根（默认本脚本上一级）")
    ap.add_argument("--dry-run", action="store_true", help="只报告，不写归档")
    ap.add_argument("--verify", action="store_true", help="只校验已有归档")
    ap.add_argument("--max-items", type=int, default=None,
                    help="单次最多归档几轮（默认 %d；积压时逐轮追平）" % DEFAULT_MAX_ITEMS)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    if args.verify:
        return verify(args.build_root, quiet=args.quiet)
    try:
        out = run(args.build_root, keep=args.keep, margin=args.margin,
                  dry_run=args.dry_run, quiet=args.quiet, max_items=args.max_items)
    except (RuntimeError, OSError) as e:
        print("[FAIL] %s" % e, file=sys.stderr)
        return 2
    return 1 if out["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
