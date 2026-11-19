#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scripts/analysis_inputs.py — 离线分析的**唯一**输入入口（地基第二块 · R1）。

为什么存在
----------
`evolve` 每轮裁剪 `backtests/`（`_prune_dirs(D_BACKTESTS, KEEP_BACKTEST_CYCLES)`）。
实测 2026-10-31：早上基线（09:36）的输入 `c14093`~`c14096` 在 1 小时内**全部消失**，
只剩 `c14104`~`c14109` ⇒ 那份基线**无法复现**；更糟的是脚本当时**不会报错**，
只是对着另一批数据又出了一份数字。**「静默换输入」比算错更贵**：算错能被发现，
换了输入没人知道。

本模块把「输入」变成一份可校验的**冻结快照**：任何离线分析只能从快照读；
快照不在、对不上、缺文件 —— 一律**抛错**，绝不回退到现存的 `backtests/`。

四种失败**互不相同**，绝不合并（D-071：判据与 docstring 必须一致）
------------------------------------------------------------------
* `SnapshotMissingError`   —— 根本没有可用快照（含显式 pin 的目录不存在/MANIFEST 缺失）
* `SnapshotIntegrityError` —— 快照字节被改动（sha1 不符）、MANIFEST 与 MANIFEST.sha1 不符
* `SnapshotIncompleteError`—— 快照存在但**不含**本次要用的输入（如旧版瘦身快照没有行情窗口）
* `InputLostError`         —— 调用方点名的 cycle 不在快照里（被裁掉/冻结时还没产生）

后三者都继承 `InputLostError`（对调用方都是「拿不到可信输入」），
但类型有别 ⇒ 测试与日志能区分「没冻结」「被篡改」「快照不全」「点名的不在」。

快照目录布局（schema 2，`scripts/freeze_snapshot.py` 产出）
-----------------------------------------------------------
    <snapshot_dir>/
      MANIFEST.json                 # 见 freeze_snapshot.py 的 _manifest()
      MANIFEST.sha1                 # sha1(MANIFEST.json)，单行 —— 校验清单自身
      backtests/c<cycle>.json.gz    # 逐字节 gzip(当时的 backtests/c<cycle>/done.json)
      market/<tf>/<sym>.csv.gz      # 行情窗口切片（含表头，行数见 MANIFEST.market[].window）

为什么快照里还要有行情
----------------------
只冻结 `done.json` **不足以复现**基线：`run_regime_baseline` 的判定依赖
`data/crypto_perp/{tf}/{sym}.csv` 的**尾部窗口**（`config.window_rows(tf)`），
而该 CSV 由 prefetch 持续追加 ⇒ 窗口随时间滑动、标签随之改变。
只冻候选不冻行情，等于换一半输入又出一份数。故 schema 2 把窗口切片一起冻结，
并把 `config.window_rows(tf)` 的**实际取值**写进 MANIFEST（口径单一真源，铁律 1：
**本模块不自己算窗口长度，只记录调用方给的**）。

schema 1（旧：`snapshot_20261031_1036`）兼容
-------------------------------------------
旧清单只有 `sha1_16`（16 位）、做了字段瘦身、没有行情块。本模块**照读不误**，
但会把 `fidelity="slim"` / `integrity="sha1_16"` / `market_frozen=False` 原样写进
`Snapshot.meta()`，由调用方打进产物头部 —— **瘦身快照算出来的数不许冒充全保真**。
"""
from __future__ import absolute_import

import csv
import gzip
import hashlib
import io
import json
import os
import re
import subprocess
import sys

SCHEMA = 2
ENV_PIN = "TRADING_ANALYSIS_SNAPSHOT"      # 直接钉一个快照目录
ENV_BASE = "TRADING_SNAPSHOT_BASE"         # 覆盖快照搜索的基目录
DEFAULT_BASE_WSL = "/mnt/d/Box/HK-交易Agent交接/docs/delivery"
SNAPSHOT_PREFIX = "snapshot_"
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ──────────────────────────────────────────────────────────────────────────────
# 异常：四类失败，语义互不相同
# ──────────────────────────────────────────────────────────────────────────────
class InputLostError(RuntimeError):
    """拿不到可信输入的总类。**调用方不得吞掉它继续算**。"""


class SnapshotMissingError(InputLostError):
    """没有可用快照（目录不存在 / MANIFEST 缺失 / 搜索面里一个也没有）。"""


class SnapshotIntegrityError(InputLostError):
    """快照字节被改动（sha1 不符）。"""


class SnapshotIncompleteError(InputLostError):
    """快照存在且完好，但**不含**本次要用的输入。"""


# ──────────────────────────────────────────────────────────────────────────────
# 小工具
# ──────────────────────────────────────────────────────────────────────────────
def sha1_bytes(blob):
    return hashlib.sha1(blob).hexdigest()


def sha1_stream(fh):
    """对**已打开的字节流**算 sha1（tar 成员等无路径对象用，与 sha1_file 同一实现）。"""
    h = hashlib.sha1()
    for chunk in iter(lambda: fh.read(1 << 20), b""):
        h.update(chunk)
    return h.hexdigest()


def sha1_file(path):
    """文件 sha1（40 位十六进制）。**全仓唯一实现**：scripts/ 下其余脚本一律委托它。"""
    with open(path, "rb") as f:
        return sha1_stream(f)


def script_sha1(path):
    """脚本自身的 sha1（产物头部要带，才能知道数是哪一版代码算的）。"""
    try:
        return sha1_file(path)
    except OSError:
        return "unknown"


def _read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def source_head(root=None):
    """源码 HEAD commit（短 sha）。取不到就返回 `"unknown"`，**不抛**。

    为什么不报 dirty：本仓库工作树常年挂着上万个运行态改动（`git status` 实测
    ~1.5 万项），逐项判定极慢且与「这份数是哪版代码算的」无关；
    commit + 脚本 sha1 已能定位代码版本。
    """
    root = root or REPO_ROOT
    try:
        out = subprocess.run(
            ["git", "-C", root, "rev-parse", "--short", "HEAD"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10,
            check=False)
        if out.returncode == 0:
            txt = out.stdout.decode("utf-8", "replace").strip()
            if txt:
                return txt
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


def _now_iso():
    import datetime
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def default_bases(root=None):
    """快照搜索面：环境变量 > 仓库内 `docs/delivery` > Windows 工作区投递目录。

    多基目录是刻意的：本机既有 `/mnt/d/Box/.../docs/delivery`（给人看的投递区），
    也可能有仓库内 `docs/delivery`。同 tag 时按 `frozen_at` 取最新，
    **不按基目录优先级** —— 优先级会让新快照被排在后面的基目录遮住。
    """
    root = root or REPO_ROOT
    out = []
    env = (os.environ.get(ENV_BASE) or "").strip()
    if env:
        out.append(env)
    out.append(os.path.join(root, "docs", "delivery"))
    out.append(DEFAULT_BASE_WSL)
    seen, uniq = set(), []
    for p in out:
        ap = os.path.abspath(os.path.expanduser(p))
        if ap not in seen:
            seen.add(ap)
            uniq.append(ap)
    return uniq


# ──────────────────────────────────────────────────────────────────────────────
# 快照
# ──────────────────────────────────────────────────────────────────────────────
class Snapshot(object):
    """一份已校验的冻结快照。**所有数据读取都经过 sha1 校验**。"""

    def __init__(self, root, manifest, manifest_sha1, integrity, verified_manifest):
        self.root = os.path.abspath(root)
        self.manifest = manifest
        self.manifest_sha1 = manifest_sha1
        self.integrity = integrity                  # "sha1" | "sha1_16"
        self.manifest_verified = verified_manifest  # MANIFEST.sha1 是否校验通过
        self.schema = int(manifest.get("schema") or 1)
        self.frozen_at = str(manifest.get("frozen_at") or "")
        self.frozen_at_tag = str(manifest.get("frozen_at_tag") or os.path.basename(self.root))
        sh = manifest.get("source_head")
        self.source_head = sh.get("commit") if isinstance(sh, dict) else sh
        self.fidelity = str(manifest.get("fidelity") or "slim")
        self.cycles = {}       # cycle(int) -> entry(dict)
        self._load_cycle_index()
        self.market = {}       # (sym, tf) -> entry(dict)
        self._load_market_index()

    # ── 索引 ────────────────────────────────────────────────────────────────
    def _load_cycle_index(self):
        for entry in (self.manifest.get("cycles") or []):
            try:
                cyc = int(entry.get("cycle"))
            except (TypeError, ValueError):
                continue
            self.cycles[cyc] = entry

    def _load_market_index(self):
        for entry in (self.manifest.get("market") or []):
            sym, tf = entry.get("symbol"), entry.get("tf")
            if sym and tf:
                self.market[(str(sym), str(tf))] = entry

    # ── 元信息（打产物头部用）────────────────────────────────────────────────
    def cycle_ids(self):
        return sorted(self.cycles)

    def has(self, cycle):
        return int(cycle) in self.cycles

    def market_pairs(self):
        return sorted(self.market)

    def sha1_of(self, cycle):
        entry = self.cycles.get(int(cycle)) or {}
        return entry.get("sha1") or entry.get("sha1_16") or "unknown"

    def descriptor(self):
        """`<快照路径> @sha1:<清单 sha1>` —— 产物头部的 `input_snapshot` 字段。"""
        return "%s @sha1:%s" % (self.root, self.manifest_sha1 or "unknown")

    def meta(self):
        """可 JSON 序列化的输入描述（R3 `input_snapshot` 的完整版）。"""
        return {
            "path": self.root,
            "manifest_sha1": self.manifest_sha1,
            "manifest_verified": self.manifest_verified,
            "integrity": self.integrity,
            "fidelity": self.fidelity,
            "schema": self.schema,
            "frozen_at": self.frozen_at,
            "source_head": self.source_head,
            "cycles": self.cycle_ids(),
            "market_frozen": bool(self.market),
            "market_pairs": ["%s@%s" % (s, t) for s, t in self.market_pairs()],
        }

    # ── 校验 ────────────────────────────────────────────────────────────────
    def _verify_bytes(self, entry, blob, what):
        want = entry.get("sha1")
        if want:
            got = sha1_bytes(blob)
            if got != want:
                raise SnapshotIntegrityError(
                    "%s 字节被改动：%s 记 sha1=%s，实测=%s（快照=%s）"
                    % (what, entry.get("file"), want, got, self.root))
            return
        want16 = entry.get("sha1_16")
        if want16:
            got16 = sha1_bytes(blob)[:16]
            if got16 != want16:
                raise SnapshotIntegrityError(
                    "%s 字节被改动：%s 记 sha1[:16]=%s，实测=%s（快照=%s）"
                    % (what, entry.get("file"), want16, got16, self.root))
            return
        raise SnapshotIntegrityError(
            "%s 无 sha1 记录（清单=%s），无法校验 ⇒ 拒绝当作可信输入"
            % (what, os.path.join(self.root, "MANIFEST.json")))

    def verify_all(self):
        """逐文件校验（`--verify` 与测试用）。返回 {file: sha1}。"""
        out = {}
        for cyc in self.cycle_ids():
            out[self.cycles[cyc]["file"]] = sha1_bytes(self._cycle_blob(cyc))
        for pair in self.market_pairs():
            out[self.market[pair]["file"]] = sha1_bytes(self._market_blob(pair))
        return out

    # ── 读取 ────────────────────────────────────────────────────────────────
    def _stored_path(self, entry):
        return os.path.join(self.root, entry.get("file") or "")

    def _load_stored(self, entry, what):
        path = self._stored_path(entry)
        if not os.path.isfile(path):
            raise SnapshotIncompleteError(
                "%s 缺失：清单记的 `%s` 不存在（快照=%s）。**输入已丢失**，不是「空数据」。\n"
                "如何冻结（先冻结，再分析）：\n%s"
                % (what, entry.get("file"), self.root, freeze_hint()))
        with open(path, "rb") as f:
            blob = f.read()
        if path.endswith(".gz"):
            try:
                return gzip.decompress(blob), blob
            except OSError as e:
                raise SnapshotIntegrityError(
                    "%s 解压失败（%s: %s）" % (what, type(e).__name__, e))
        return blob, blob

    def _cycle_blob(self, cycle):
        entry = self.cycles[int(cycle)]
        raw, stored = self._load_stored(entry, "cycle %d" % int(cycle))
        self._verify_bytes(entry, stored, "cycle %d" % int(cycle))
        return raw

    def _market_blob(self, pair):
        entry = self.market[pair]
        raw, stored = self._load_stored(entry, "%s@%s 行情" % pair)
        self._verify_bytes(entry, stored, "%s@%s 行情" % pair)
        return raw

    def read_done(self, cycle):
        """→ 与 live `done.json` **同形**的 dict（`{"results": [...]}` 等）。

        `_snapshot` 子键是本模块加的溯源信息，其余与冻结时逐字节相同。
        **刻意不缓存**：一份 `done.json` 实测 24MB，缓存 7 轮就吃掉几百 MB 常驻内存
        （线上 MemoryMax=1200M）。调用方要重用就自己留着自己那份。
        """
        cyc = int(cycle)
        if cyc not in self.cycles:
            raise InputLostError(self.missing_message([cyc]))
        raw = self._cycle_blob(cyc)
        try:
            done = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as e:
            raise SnapshotIntegrityError(
                "cycle %d 不是合法 JSON（%s: %s）" % (cyc, type(e).__name__, e))
        if not isinstance(done, dict):
            raise SnapshotIntegrityError("cycle %d 顶层不是对象" % cyc)
        done.setdefault("cycle", cyc)
        done["_snapshot"] = {"path": self.root, "manifest_sha1": self.manifest_sha1,
                             "sha1": self.sha1_of(cyc)}
        return done

    def read_bars_rows(self, symbol, tf):
        """→ 冻结的行情窗口行（`csv.DictReader` 的 dict 列表，与 live CSV 同列）。"""
        pair = (str(symbol), str(tf))
        if pair not in self.market:
            raise SnapshotIncompleteError(
                "快照未冻结 %s@%s 的行情窗口（快照=%s，schema=%d，已冻 %d 组）。\n"
                "**输入已丢失**：只冻候选不冻行情无法复现基线（CSV 尾部窗口会滑动）。\n%s"
                % (pair[0], pair[1], self.root, self.schema, len(self.market),
                   freeze_hint()))
        raw = self._market_blob(pair)
        return list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))

    # ── 报错文案 ────────────────────────────────────────────────────────────
    def missing_message(self, cycles):
        missing = sorted(int(c) for c in cycles if int(c) not in self.cycles)
        have = self.cycle_ids()
        return (
            "**输入已丢失**：请求的 cycle %s 不在冻结快照里；快照只含 %s（共 %d 轮，%s）。\n"
            "被裁掉的 cycle 无法在 `backtests/` 里找回 —— 这正是本模块存在的原因。\n"
            "如何冻结（先冻结，再分析）：\n%s"
            % (["c%d" % c for c in missing],
               ("c%d~c%d" % (have[0], have[-1])) if have else "（空）",
               len(have), self.root, freeze_hint(cycles=missing)))


def freeze_hint(root=None, cycles=None):
    """「怎么冻结」的**可执行**提示（错误信息里原样给出）。"""
    root = root or REPO_ROOT
    cmd = "cd %s && python3 scripts/freeze_snapshot.py" % root
    if cycles:
        cmd += " --cycles %s" % ",".join("c%d" % int(c) for c in sorted(set(cycles)))
    tail = ",".join("c%d" % int(c) for c in sorted(set(cycles or []))) or "auto"
    return ("  %s\n"
            "  然后重跑本脚本并指到新快照：--snapshot <新的 snapshot_* 目录>\n"
            "  （若那些 cycle 已被裁掉，用 `--from-archive` 从 backtests/_archive/ 复原：\n"
            "    python3 scripts/freeze_snapshot.py --from-archive %s）" % (cmd, tail))


# ──────────────────────────────────────────────────────────────────────────────
# 打开 / 发现
# ──────────────────────────────────────────────────────────────────────────────
def open_snapshot(path):
    """按目录打开并校验一份快照（数据文件在**读取时**才校验）。"""
    root = os.path.abspath(os.path.expanduser(str(path)))
    manifest_path = os.path.join(root, "MANIFEST.json")
    if not os.path.isdir(root):
        raise SnapshotMissingError("快照目录不存在：%s\n%s" % (root, freeze_hint()))
    if not os.path.isfile(manifest_path):
        raise SnapshotMissingError(
            "快照目录缺 MANIFEST.json：%s（**不是**快照）\n%s" % (root, freeze_hint()))
    blob = _read_bytes(manifest_path)
    try:
        manifest = json.loads(blob.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise SnapshotIntegrityError("MANIFEST.json 不是合法 JSON（%s: %s）：%s"
                                     % (type(e).__name__, e, manifest_path))
    if not isinstance(manifest, dict):
        raise SnapshotIntegrityError("MANIFEST.json 顶层不是对象：%s" % manifest_path)

    want = None
    side = os.path.join(root, "MANIFEST.sha1")
    if os.path.isfile(side):
        with open(side, "r", encoding="utf-8") as f:
            want = (f.read().split() or [""])[0].strip().lower() or None
    got = sha1_bytes(blob)
    if want is not None and want != got:
        raise SnapshotIntegrityError(
            "MANIFEST.json 被改动：MANIFEST.sha1=%s，实测=%s（快照=%s）" % (want, got, root))

    cycles = manifest.get("cycles") or []
    integrity = "sha1" if all(c.get("sha1") for c in cycles) else "sha1_16"
    snap = Snapshot(root, manifest, want or got, integrity, want is not None)
    if not snap.cycles:
        raise SnapshotIntegrityError("快照清单里没有任何 cycle：%s" % manifest_path)
    return snap


def discover(bases=None, root=None):
    """在搜索面里取**最新且清单自洽**的一份快照。一个都没有 ⇒ SnapshotMissingError。"""
    bases = bases or default_bases(root)
    cands = []
    for base in bases:
        if not os.path.isdir(base):
            continue
        try:
            names = os.listdir(base)
        except OSError:
            continue
        for name in names:
            if not name.startswith(SNAPSHOT_PREFIX):
                continue
            path = os.path.join(base, name)
            if not os.path.isfile(os.path.join(path, "MANIFEST.json")):
                continue
            try:
                cands.append(open_snapshot(path))
            except InputLostError:
                continue     # 坏的候选跳过；若全坏，下面的报错会说明「一个可用的都没有」
    if not cands:
        raise SnapshotMissingError(
            "没有任何可用快照（搜索面：%s）。\n"
            "**本模块拒绝直接读 backtests/** —— 那里每小时被裁剪，读数无法复现。\n%s"
            % (", ".join(bases) or "（空）", freeze_hint(root)))
    cands.sort(key=lambda s: (s.frozen_at, s.frozen_at_tag, s.root), reverse=True)
    return cands[0]


def resolve(pin=None, bases=None, root=None):
    """统一入口：`pin`（路径）> 环境变量 `TRADING_ANALYSIS_SNAPSHOT` > 最新快照。"""
    path = (pin or "").strip() or (os.environ.get(ENV_PIN) or "").strip()
    if path:
        return open_snapshot(path)
    return discover(bases=bases, root=root)


# ──────────────────────────────────────────────────────────────────────────────
# 与 live `backtests/` 的关系：只用于**披露**，永不用于读取
# ──────────────────────────────────────────────────────────────────────────────
_CYCLE_DIR_RE = re.compile(r"^c(\d+)$")


def live_main_cycles(root=None):
    """live `backtests/c<digits>/done.json` 的 cycle 列表（只列名字，不读内容）。"""
    root = root or REPO_ROOT
    base = os.path.join(root, "backtests")
    out = []
    try:
        names = os.listdir(base)
    except OSError:
        return out
    for name in names:
        if not _CYCLE_DIR_RE.match(name):
            continue
        if os.path.isfile(os.path.join(base, name, "done.json")):
            out.append(int(name[1:]))
    return sorted(out)


def live_drift(snap, root=None):
    """快照 vs live 的差集，**必须原样打进产物头部**。

    不是错误：快照天生滞后。但若不说，「只算了 6 轮」与「全 37 轮都算了」
    在产物上长得一模一样 —— 那是另一种静默换输入。
    """
    live = live_main_cycles(root)
    return {
        "live_cycles": live,
        "not_frozen": [c for c in live if not snap.has(c)],
        "gone_from_live": [c for c in snap.cycle_ids() if c not in live],
    }


# ──────────────────────────────────────────────────────────────────────────────
# R3：产物溯源的四个字段（generated_at / source_head / input_snapshot / script）
# ──────────────────────────────────────────────────────────────────────────────
def provenance(script_path, snapshot=None, root=None, extra=None):
    """→ dict，**必有**这四个键（R3）：

    * `generated_at`   生成时刻（带本地时区偏移的 ISO 8601）
    * `source_head`    源码 HEAD commit（取不到为 `"unknown"`）
    * `input_snapshot` 输入 `<快照路径> @sha1:<清单 sha1>`（**路径+sha1**）
    * `script`         `<脚本相对路径> @sha1:<脚本 sha1>`（**路径+sha1**）
    """
    root = os.path.abspath(root or REPO_ROOT)
    sp = os.path.abspath(script_path)
    try:
        rel = os.path.relpath(sp, root)
    except ValueError:
        rel = sp
    out = {
        "generated_at": _now_iso(),
        "source_head": source_head(root),
        "input_snapshot": snapshot.descriptor() if snapshot is not None
                          else "none（本脚本不读分析输入）",
        "script": "%s @sha1:%s" % (rel.replace(os.sep, "/"), script_sha1(sp)),
    }
    if snapshot is not None:
        out["input_snapshot_meta"] = snapshot.meta()
    if extra:
        out.update(extra)
    return out


_FIELD_ORDER = ("generated_at", "source_head", "input_snapshot", "script")


def header_lines(prov, note=None):
    """→ markdown 头部的行（字段值与 JSON 逐字相同）。"""
    lines = []
    for k in _FIELD_ORDER:
        if k in prov:
            lines.append("- `%s`: `%s`" % (k, prov[k]))
    for k in sorted(prov):
        if k in _FIELD_ORDER or k == "input_snapshot_meta":
            continue
        v = prov[k]
        if isinstance(v, (dict, list)):
            v = json.dumps(v, ensure_ascii=False)
        lines.append("- `%s`: `%s`" % (k, v))
    if note:
        lines.append("- %s" % note)
    return lines


def require_cycles(snap, cycles):
    """点名的 cycle 必须都在快照里，否则抛 `InputLostError`（**不回退、不跳过**）。"""
    missing = sorted(int(c) for c in cycles if not snap.has(c))
    if missing:
        raise InputLostError(snap.missing_message(missing))
    return True


def main(argv=None):
    """巡检：`python3 scripts/analysis_inputs.py [--snapshot DIR]` —— 校验一份快照。"""
    argv = list(sys.argv[1:] if argv is None else argv)
    pin = None
    if "--snapshot" in argv:
        i = argv.index("--snapshot")
        pin = argv[i + 1] if i + 1 < len(argv) else None
    try:
        snap = resolve(pin)
    except InputLostError as e:
        print("[FAIL] %s" % e, file=sys.stderr)
        return 3
    print("快照   = %s" % snap.root)
    print("清单   = sha1:%s（MANIFEST.sha1 %s）"
          % (snap.manifest_sha1,
             "已校验" if snap.manifest_verified else "缺失(旧schema)"))
    print("冻结于 = %s  HEAD=%s  schema=%d  fidelity=%s  integrity=%s"
          % (snap.frozen_at, snap.source_head, snap.schema, snap.fidelity, snap.integrity))
    print("cycles = %s" % (["c%d" % c for c in snap.cycle_ids()],))
    print("行情   = %s" % (["%s@%s" % p for p in snap.market_pairs()] or "（未冻结）",))
    try:
        digests = snap.verify_all()
        print("校验   = %d 个文件全部通过" % len(digests))
    except InputLostError as e:
        print("[FAIL] %s" % e, file=sys.stderr)
        return 3
    drift = live_drift(snap)
    shown = ["c%d" % c for c in drift["live_cycles"]]
    if len(shown) > 5:
        shown = shown[:5] + ["…"]
    print("live   = %s；未冻结 %s；已从 live 消失 %s"
          % (shown, ["c%d" % c for c in drift["not_frozen"]][:6],
             ["c%d" % c for c in drift["gone_from_live"]]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
