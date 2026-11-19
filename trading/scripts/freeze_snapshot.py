#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scripts/freeze_snapshot.py — 把「现在的分析输入」冻成可校验快照（地基第二块 · R1/R3）。

为什么需要
----------
生产 `evolve` 每轮 `_prune_dirs(D_BACKTESTS, KEEP_BACKTEST_CYCLES)`。实测
2026-10-31：早上基线用的 `c14093`~`c14096` 1 小时内全被裁，只剩 `c14104`~`c14109`
⇒ 那份基线**无法复现**。本脚本把输入冻到**不被裁剪**的地方，并给出 MANIFEST
（cycle 列表 + 每个文件 sha1 + 冻结时刻 + 源码 HEAD + 脚本 sha1）。

冻什么（schema 2，全保真 verbatim）
-----------------------------------
1. `backtests/c<cycle>.json.gz` —— 当时 `backtests/c<cycle>/done.json` 的**逐字节**
   gzip（不瘦身：瘦身会悄悄丢掉别的分析要用的字段，那是另一种静默换输入）
2. `market/<tf>/<sym>.csv.gz`   —— 该批候选用到的行情**尾部窗口**切片
   （行数 = `config.window_rows(tf)`；口径单一真源，不在本脚本里另写一份）
3. `MANIFEST.json` + `MANIFEST.sha1` —— 清单与清单自身的校验和

为什么连行情一起冻
------------------
`run_regime_baseline` 的判定依赖 CSV 的**尾部窗口**，而 prefetch 持续追加 ⇒
窗口滑动、标签改变。只冻候选不冻行情 = 换一半输入又出一份数。

用法
----
    python3 scripts/freeze_snapshot.py                       # 冻结 live 全部主轮次
    python3 scripts/freeze_snapshot.py --limit 6             # 只冻最新 6 轮
    python3 scripts/freeze_snapshot.py --cycles c14104,c14109
    python3 scripts/freeze_snapshot.py --from-archive c14093 # 已被裁掉的，从 _archive 复原
    python3 scripts/freeze_snapshot.py --no-market            # 只冻候选（会失去逐位复现，慎用）
    python3 scripts/freeze_snapshot.py --tag mytag --out-base /tmp/snaps

产物默认落在 `docs/delivery/snapshot_<YYYYmmdd_HHMM>/`（`analysis_inputs` 的搜索面）。
"""
from __future__ import absolute_import

import argparse
import csv
import gzip
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import analysis_inputs as ai  # noqa: E402

SCHEMA = 2
FIDELITY = "verbatim"


# ──────────────────────────────────────────────────────────────────────────────
# 基础
# ──────────────────────────────────────────────────────────────────────────────
def _sha1(blob):
    """**委托 `analysis_inputs.sha1_bytes`**（哈希实现只允许一份，AGENTS.md §1.3）。

    为什么不是 `archive._sha256_file`：那是 sha256 **截断到 16 位**的私有实现，
    而本脚本 MANIFEST 的契约是 40 位 sha1（`tests/test_r1r2r3_reproducible.py:125`
    明写「必须是完整 sha1（不是 16 位）」）。换算法 = 让所有历史快照的校验全部
    失败，且判据从 160 bit 降到 64 bit —— 那是把校验变弱，不是复用。
    """
    return ai.sha1_bytes(blob)


def _read_gz(path):
    with open(path, "rb") as f:
        return gzip.decompress(f.read())


def _write_gz(path, blob):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # mtime=0：同一份输入重复冻结得到**逐字节相同**的 .gz（否则头部 mtime 会变），
    # 于是 sha1 稳定，测试才能用 sha1 判等。
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=6, mtime=0) as gz:
        gz.write(blob)
    with open(path, "wb") as f:
        f.write(buf.getvalue())


def window_rows():
    """`config.window_rows` 的唯一真源；取不到时返回 ("unknown", None) 并披露。"""
    try:
        sys.path.insert(0, os.path.join(ROOT, "agent"))
        import config  # noqa: E402
        return config.window_rows, config
    except Exception as e:  # noqa: BLE001 —— 只影响窗口长度，不影响已读到的候选
        sys.stderr.write("[warn] config 不可用（%s: %s），无法按 window_rows 截窗口\n"
                         % (type(e).__name__, e))
        return None, None


def default_out_base():
    env = (os.environ.get(ai.ENV_BASE) or "").strip()
    if env:
        return env
    d = os.path.dirname(ai.DEFAULT_BASE_WSL)
    if os.path.isdir(d):
        return ai.DEFAULT_BASE_WSL
    return os.path.join(ROOT, "docs", "delivery")


# ──────────────────────────────────────────────────────────────────────────────
# 主轮次目录 / 归档
# ──────────────────────────────────────────────────────────────────────────────
def live_cycles(root=None):
    return ai.live_main_cycles(root or ROOT)


def _archive_tar(root, cycle):
    return os.path.join(root or ROOT, "backtests", "_archive", "c%d.tar.gz" % int(cycle))


def read_from_archive(cycle, root=None):
    """从 `backtests/_archive/c<cycle>.tar.gz` 取回 done.json 的**原始字节**。"""
    import tarfile
    tar_path = _archive_tar(root, cycle)
    if not os.path.isfile(tar_path):
        return None, tar_path
    with tarfile.open(tar_path, "r:gz") as tf:
        for m in tf.getmembers():
            if m.isfile() and os.path.basename(m.name) == "done.json":
                f = tf.extractfile(m)
                if f is not None:
                    return f.read(), tar_path
    return None, tar_path


# ──────────────────────────────────────────────────────────────────────────────
# 行情窗口切片
# ──────────────────────────────────────────────────────────────────────────────
def slice_market(csv_path, win):
    """→ (plain_csv_bytes, info)。行数与 `run_regime_baseline._load_frame` **同一口径**：
    全读后取尾部 `win` 行（`config.window_rows(tf)`），不在这里另写截断规则。"""
    with open(csv_path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(text)))
    fields = list(rows[0].keys()) if rows else []
    kept = rows[-win:] if (win and len(rows) > win) else rows
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    for r in kept:
        w.writerow({k: r.get(k, "") for k in fields})
    plain = out.getvalue().encode("utf-8")
    info = {
        "source_file": csv_path,
        "source_bytes": len(raw),
        "source_sha1": _sha1(raw),
        "source_rows": len(rows),
        "rows": len(kept),
        "window": int(win) if win else None,
        "truncated": bool(win and len(rows) > win),
    }
    return plain, info


# ──────────────────────────────────────────────────────────────────────────────
# 冻结
# ──────────────────────────────────────────────────────────────────────────────
def _collect_pairs(cycles_payload):
    """从 done.json 的 results 里收集 (symbol, tf) —— 与基线实际会读的对子同集。"""
    pairs = set()
    for _cyc, done in cycles_payload:
        for r in (done.get("results") or []):
            if not isinstance(r, dict) or "error" in r:
                continue
            sym, tf = r.get("symbol"), r.get("tf")
            if sym and tf:
                pairs.add((str(sym), str(tf)))
    return sorted(pairs)


def freeze(out_base, tag=None, cycles=None, limit=None, market=True,
           root=None, from_archive=(), now=None, data_dir=None, win_fn=None):
    """冻结一份快照，返回 (snapshot_dir, manifest)。异常向上抛（由 main 转 exit code）。

    `data_dir` / `win_fn` 只为可测性而存在（生产缺省 = `config.D_DATA` /
    `config.window_rows`）：**生产路径上没有第二个窗口口径**。
    """
    root = os.path.abspath(root or ROOT)
    tag = tag or time.strftime("%Y%m%d_%H%M")
    out = os.path.join(out_base, "snapshot_" + tag)
    os.makedirs(out, exist_ok=True)

    live = live_cycles(root)
    requested = sorted({int(c) for c in cycles}) if cycles else list(live)
    if limit:
        requested = requested[-int(limit):]
    recovered = []
    payload = []          # [(cycle, done_dict, raw_bytes, origin)]
    missing = []
    from_archive = set(int(c) for c in from_archive or ())

    for cyc in requested:
        src = os.path.join(root, "backtests", "c%d" % cyc, "done.json")
        if os.path.isfile(src):
            with open(src, "rb") as f:
                raw = f.read()
            payload.append((cyc, json.loads(raw.decode("utf-8")), raw, "live"))
            continue
        if cyc in from_archive:
            raw, tar_path = read_from_archive(cyc, root)
            if raw is not None:
                payload.append((cyc, json.loads(raw.decode("utf-8")), raw, "archive"))
                recovered.append({"cycle": cyc, "archive": tar_path})
                continue
        missing.append(cyc)

    if not payload:
        raise ai.InputLostError(
            "没有任何可冻的主轮次（live=%s，请求=%s）。\n"
            "若 cycle 已被裁剪，先确认 `backtests/_archive/` 里有没有归档：\n"
            "  python3 scripts/freeze_snapshot.py --from-archive %s"
            % (["c%d" % c for c in live][:6] or "（空）",
               ["c%d" % c for c in requested] or "全部",
               ",".join("c%d" % c for c in requested) or "auto"))

    # ── 候选 ────────────────────────────────────────────────────────────────
    man_cycles = []
    for cyc, done, raw, origin in sorted(payload, key=lambda x: x[0]):
        rel = os.path.join("backtests", "c%d.json.gz" % cyc)
        stored = None
        _write_gz(os.path.join(out, rel), raw)
        stored = _read_gz(os.path.join(out, rel))
        if stored != raw:
            raise ai.SnapshotIntegrityError("cycle %d 冻结后回读不一致（gz 往返失败）" % cyc)
        entry = {
            "cycle": int(cyc),
            "file": rel.replace(os.sep, "/"),
            "sha1": ai.sha1_file(os.path.join(out, rel)),   # 存盘字节（gz）的 sha1
            "raw_sha1": _sha1(raw),                         # done.json 原始字节 sha1
            "raw_bytes": len(raw),
            "n_results": len(done.get("results") or []),
            "origin": origin,
        }
        if origin == "archive":
            entry["recovered_from"] = _archive_tar(root, cyc)
        man_cycles.append(entry)

    # ── 行情窗口 ────────────────────────────────────────────────────────────
    man_market = []
    pairs = _collect_pairs([(c, d) for c, d, _r, _o in payload])
    if win_fn is None and market:
        win_fn, config_mod = window_rows()
    else:
        config_mod = None
    data_dir = data_dir or (str(config_mod.D_DATA) if config_mod is not None else None)
    if market:
        if win_fn is None:
            raise ai.InputLostError("config.window_rows 不可用 ⇒ 无法切片行情窗口"
                                    "（要只冻候选请显式加 --no-market）")
        if not data_dir:
            raise ai.InputLostError("拿不到行情根目录（config.D_DATA 不可用）"
                                    "（要只冻候选请显式加 --no-market）")
        for sym, tf in pairs:
            src = os.path.join(data_dir, "crypto_perp", tf, sym + ".csv")
            if not os.path.isfile(src):
                raise ai.SnapshotIncompleteError(
                    "%s@%s 行情文件不存在：%s（**输入已丢失**，不能只冻一半）" % (sym, tf, src))
            plain, info = slice_market(src, win_fn(tf))
            rel = os.path.join("market", tf, sym + ".csv.gz")
            _write_gz(os.path.join(out, rel), plain)
            entry = {"symbol": sym, "tf": tf, "file": rel.replace(os.sep, "/"),
                     "sha1": ai.sha1_file(os.path.join(out, rel)),
                     "raw_sha1": _sha1(plain)}
            entry.update(info)
            man_market.append(entry)

    # ── 清单 ────────────────────────────────────────────────────────────────
    frozen_at = ai._now_iso()
    live_digest = _sha1("\n".join("%d:%s" % (e["cycle"], e["raw_sha1"])
                                  for e in man_cycles).encode("utf-8"))
    manifest = {
        "schema": SCHEMA,
        "frozen_at": frozen_at,
        "frozen_at_tag": tag,
        "fidelity": FIDELITY,
        "source_root": root,
        "source_head": {"commit": ai.source_head(root)},
        "runtime": {"python": sys.version.split()[0]},
        "windows": dict((tf, win_fn(tf)) for tf in sorted({t for _s, t in pairs}))
                   if win_fn else {},
        "provenance": {
            "generated_at": frozen_at,
            "source_head": ai.source_head(root),
            "input_snapshot": "%s/backtests @sha1:%s" % (root, live_digest),
            "script": "scripts/freeze_snapshot.py @sha1:%s" % ai.script_sha1(__file__),
        },
        "cycles": man_cycles,
        "market": man_market,
        "recovered": recovered,
        "not_found": [int(c) for c in missing],
    }
    man_path = os.path.join(out, "MANIFEST.json")
    blob = json.dumps(manifest, ensure_ascii=False, indent=1).encode("utf-8")
    with open(man_path, "wb") as f:
        f.write(blob)
    with open(os.path.join(out, "MANIFEST.sha1"), "w", encoding="utf-8") as f:
        f.write(_sha1(blob) + "  MANIFEST.json\n")
    return out, manifest


# ──────────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────────
def _parse_cycles(txt):
    out = []
    for part in (txt or "").split(","):
        part = part.strip()
        if not part:
            continue
        out.append(int(part[1:]) if part[0] in "cC" else int(part))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="冻结分析输入（backtests 候选 + 行情窗口）为快照")
    ap.add_argument("--out-base", default=None, help="快照基目录（默认 docs/delivery）")
    ap.add_argument("--tag", default=None, help="快照名后缀（默认时间戳）")
    ap.add_argument("--cycles", default=None, help="只冻这些 cycle（逗号分隔，如 c14104,c14105）")
    ap.add_argument("--limit", type=int, default=None, help="只冻最新 N 轮")
    ap.add_argument("--from-archive", default=None,
                    help="允许从 backtests/_archive/ 复原这些 cycle（逗号分隔）")
    ap.add_argument("--no-market", action="store_true",
                    help="不冻行情窗口（**会失去逐位复现**，仅用于排障）")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    out_base = args.out_base or default_out_base()
    try:
        out, man = freeze(
            out_base, tag=args.tag, cycles=_parse_cycles(args.cycles) or None,
            limit=args.limit, market=not args.no_market,
            from_archive=_parse_cycles(args.from_archive))
    except ai.InputLostError as e:
        print("[FAIL] %s" % e, file=sys.stderr)
        return 3

    prov = man["provenance"]
    print("快照目录 = %s" % out)
    for k in ("generated_at", "source_head", "input_snapshot", "script"):
        print("  %-14s %s" % (k, prov[k]))
    print("  cycles=%d（%s）  market=%d 组  未找到=%s"
          % (len(man["cycles"]),
             ", ".join("c%d" % e["cycle"] for e in man["cycles"]),
             len(man["market"]),
             ["c%d" % c for c in man["not_found"]] or "无"))
    if not args.quiet:
        for e in man["cycles"]:
            print("  c%-6d results=%-4d raw=%7.1fKB origin=%s sha1[:16]=%s"
                  % (e["cycle"], e["n_results"], e["raw_bytes"] / 1024.0,
                     e["origin"], e["sha1"][:16]))
        for e in man["market"]:
            print("  %s@%-4s rows=%-7d/%d window=%s%s sha1[:16]=%s"
                  % (e["symbol"], e["tf"], e["rows"], e["source_rows"], e["window"],
                     "" if e["truncated"] else "（未截断：源行数不足）", e["sha1"][:16]))
    print("MANIFEST.sha1 = %s" % open(os.path.join(out, "MANIFEST.sha1"),
                                      encoding="utf-8").read().split()[0])
    print("\n下一步（分析只从快照读）：\n  python3 scripts/analysis_inputs.py --snapshot %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
