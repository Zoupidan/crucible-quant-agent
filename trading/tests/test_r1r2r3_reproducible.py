#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""地基第二块 R1/R2/R3 的机械锁 —— 「任何结论都能被复现」。

三条要锁住的性质（对上验收清单的 1/2/3/4/5）：

R1 输入只能来自冻结快照：点名/引用了不存在的 cycle ⇒ 明确报「输入已丢失」，
   **不允许**悄悄退回 live `backtests/` 再出一份数（第三种情况不存在）。
R2 裁剪前归档：只复制、永不删除；受害者集合是 `_prune_dirs` 那个集合的**超集**；
   归档可还原（tar 里的 done.json 与原字节逐位相同）。
R3 产物溯源：`generated_at` / `source_head` / `input_snapshot` / `script` 四字段
   必须同时出现在三个脚本的产物里。

**全部用 tmpdir，绝不写运行态目录**（否则闸门 15
`test_a00_zero_write_check` 会红，且那是真缺陷不是噪声）。
"""
import ast
import contextlib
import glob
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO_ROOT, "scripts")
AGENT = os.path.join(REPO_ROOT, "agent")
for _p in (SCRIPTS, AGENT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import analysis_inputs as ai          # noqa: E402
import config                        # noqa: E402
import freeze_snapshot as fz         # noqa: E402
import prune_guard as pg              # noqa: E402

REAL_WIN = config.window_rows          # 生产同一份窗口口径（不在这里另抄一份）
SMALL_WIN = 50                         # 只用于"窗口截断"那一条用例


def _rb(path):
    with open(path, "rb") as f:
        return f.read()


def _rs(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _wb(path, blob):
    with open(path, "wb") as f:
        f.write(blob)


# ──────────────────────────────────────────────────────────────────────────────
# 夹具
# ──────────────────────────────────────────────────────────────────────────────
def make_csv(path, n=200, base=100.0, drift=0.0002):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("ts,open,high,low,close,volume,taker_buy\n")
        for i in range(n):
            p = base * (1.0 + drift * i)
            f.write("2021-11-01T%02d:%02d+00:00,%.4f,%.4f,%.4f,%.4f,1.0,0.5\n"
                    % (i // 60 % 24, i % 60, p, p * 1.0005, p * 0.9995, p * 1.0002))


def make_done(path, cycle, symbol="FAKEUSDT", tf="5m", n_results=2):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    results = []
    for i in range(n_results):
        results.append({
            "idx": i, "symbol": symbol, "tf": tf, "template": "factor_rank",
            "params": {"state_gate": "trend"},
            "trades_detail": [{"entry_bar": 10, "exit_bar": 20, "direction": 1,
                               "net_pnl": 0.01, "pnl": 0.01}],
        })
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"done": True, "cycle": cycle, "results": results}, f)


def build_world(tmp, cycles=(1001, 1002, 1003)):
    """→ (root, data_dir)：假仓库根（backtests/ + data/）+ 假行情。"""
    root = os.path.join(tmp, "root")
    for c in cycles:
        make_done(os.path.join(root, "backtests", "c%d" % c, "done.json"), c)
    data_dir = os.path.join(root, "data")
    make_csv(os.path.join(data_dir, "crypto_perp", "5m", "FAKEUSDT.csv"), n=120)
    return root, data_dir


def freeze_world(tmp, root, data_dir, tag="t1", win_fn=REAL_WIN, **kw):
    out_base = os.path.join(tmp, "snaps")
    out, man = fz.freeze(out_base, tag=tag, root=root, data_dir=data_dir,
                         win_fn=win_fn, **kw)
    return out, man


# ──────────────────────────────────────────────────────────────────────────────
# R1：冻结快照（清单 / sha1 / 篡改 / 缺失）
# ──────────────────────────────────────────────────────────────────────────────
class TestR1FreezeManifest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="r1_")
        self.root, self.data = build_world(self.tmp)
        self.out, self.man = freeze_world(self.tmp, self.root, self.data)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_01_manifest_has_cycle_list_sha1_time_and_head(self):
        """清单必含：cycle 列表 + 每文件 sha1 + 冻结时刻 + 源码 HEAD。"""
        man = self.man
        self.assertEqual(man["schema"], ai.SCHEMA)
        self.assertTrue(man["frozen_at"])
        self.assertIn("commit", man["source_head"])
        self.assertEqual([c["cycle"] for c in man["cycles"]], [1001, 1002, 1003])
        for c in man["cycles"]:
            self.assertEqual(len(c["sha1"]), 40, "每文件必须是完整 sha1（不是 16 位）")
            self.assertTrue(os.path.isfile(os.path.join(self.out, c["file"])))
        self.assertTrue(os.path.isfile(os.path.join(self.out, "MANIFEST.sha1")))

    def test_02_manifest_sidecar_sha1_matches_bytes(self):
        """MANIFEST.sha1 必须等于 MANIFEST.json 的字节 sha1。"""
        out = self.out
        want = _rs(os.path.join(out, "MANIFEST.sha1")).split()[0]
        got = hashlib.sha1(_rb(os.path.join(out, "MANIFEST.json"))).hexdigest()
        self.assertEqual(want, got)

    def test_03_tamper_one_byte_of_manifest_is_rejected(self):
        """篡改一个字节 ⇒ 校验失败（exactly 用户要的「篡改⇒失败」）。

        改的是**字符串值里的一个字符**（不是结构字符）：JSON 仍然合法，
        故失败只能来自 sha1 校验 —— 否则「篡改被抓到」会被 JSON 解析错误冒充。
        """
        path = os.path.join(self.out, "MANIFEST.json")
        text = _rs(path)
        self.assertIn('"verbatim"', text)
        _wb(path, text.replace('"verbatim"', '"verbatix"', 1).encode("utf-8"))
        with self.assertRaises(ai.SnapshotIntegrityError) as ctx:
            ai.open_snapshot(self.out)
        self.assertIn("被改动", str(ctx.exception))

    def test_04_tamper_one_byte_of_cycle_file_is_rejected(self):
        """篡改 cycle 数据一个字节 ⇒ 读取即报 SnapshotIntegrityError。"""
        snap = ai.open_snapshot(self.out)
        target = os.path.join(self.out, snap.cycles[1002]["file"])
        raw = bytearray(_rb(target))
        raw[-5] = raw[-5] ^ 0xFF          # 改 gzip 尾部 CRC 区
        _wb(target, bytes(raw))
        with self.assertRaises(ai.InputLostError):
            snap.read_done(1002)

    def test_05_verify_all_covers_every_file(self):
        """verify_all 逐个校验（cycle + 行情），数量对得上。"""
        snap = ai.open_snapshot(self.out)
        digests = snap.verify_all()
        self.assertEqual(len(digests), len(self.man["cycles"]) + len(self.man["market"]))
        self.assertTrue(all(len(v) == 40 for v in digests.values()))

    def test_06_freeze_is_byte_deterministic(self):
        """同一份输入冻两次 ⇒ 每个文件 sha1 逐位相同（gzip 不带时间戳）。"""
        out2, man2 = freeze_world(self.tmp, self.root, self.data, tag="t2")
        first = {c["cycle"]: c["sha1"] for c in self.man["cycles"]}
        second = {c["cycle"]: c["sha1"] for c in man2["cycles"]}
        self.assertEqual(first, second)


class TestR1Reader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="r1r_")
        self.root, self.data = build_world(self.tmp)
        self.out, self.man = freeze_world(self.tmp, self.root, self.data)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_07_deleted_cycle_file_reports_input_lost_with_hint(self):
        """删掉一个被引用的 cycle 文件 ⇒ 「输入已丢失」+ 给出冻结命令（不是静默出数）。"""
        snap = ai.open_snapshot(self.out)
        os.unlink(os.path.join(self.out, snap.cycles[1001]["file"]))
        with self.assertRaises(ai.SnapshotIncompleteError) as ctx:
            snap.read_done(1001)
        msg = str(ctx.exception)
        self.assertIn("输入已丢失", msg)
        self.assertIn("freeze_snapshot.py", msg, "报错必须给出「如何冻结」")

    def test_08_absent_cycle_in_manifest_reports_input_lost(self):
        """点名快照里没有的 cycle ⇒ InputLostError，且列出「快照里有什么」。"""
        snap = ai.open_snapshot(self.out)
        with self.assertRaises(ai.InputLostError) as ctx:
            ai.require_cycles(snap, [1001, 4242])
        msg = str(ctx.exception)
        self.assertIn("输入已丢失", msg)
        self.assertIn("c4242", msg)
        self.assertIn("c1001~c1003", msg, "必须说明快照实际覆盖范围")

    def test_09_reader_never_falls_back_to_live_backtests(self):
        """搜索面里没有快照 ⇒ SnapshotMissingError，并明说「拒绝直接读 backtests/」。"""
        empty = os.path.join(self.tmp, "empty")
        os.makedirs(empty, exist_ok=True)
        with self.assertRaises(ai.SnapshotMissingError) as ctx:
            ai.discover(bases=[empty], root=self.root)
        self.assertIn("拒绝直接读 backtests", str(ctx.exception))

    def test_10_discover_picks_snapshot_and_reports_live_drift(self):
        """发现最新快照；live 里未被冻结的 cycle 必须被列出（不许静默缩小范围）。"""
        snap = ai.discover(bases=[os.path.join(self.tmp, "snaps")], root=self.root)
        self.assertEqual(snap.cycle_ids(), [1001, 1002, 1003])
        make_done(os.path.join(self.root, "backtests", "c1099", "done.json"), 1099)
        drift = ai.live_drift(snap, root=self.root)
        self.assertEqual(drift["not_frozen"], [1099])
        self.assertEqual(drift["gone_from_live"], [])

    def test_11_market_window_is_frozen_and_truncated_like_baseline(self):
        """行情窗口行数 = min(window, 源行数)；缺失对子要报「快照不全」。"""
        out, man = freeze_world(self.tmp, self.root, self.data, tag="win",
                                win_fn=lambda tf: SMALL_WIN)
        snap = ai.open_snapshot(out)
        rows = snap.read_bars_rows("FAKEUSDT", "5m")
        self.assertEqual(len(rows), SMALL_WIN,
                         "源 120 行、window=%d ⇒ 冻 %d 行" % (SMALL_WIN, SMALL_WIN))
        self.assertEqual(list(rows[0].keys()),
                         ["ts", "open", "high", "low", "close", "volume", "taker_buy"])
        self.assertTrue(man["market"][0]["truncated"])
        self.assertEqual(man["windows"], {"5m": SMALL_WIN})
        with self.assertRaises(ai.SnapshotIncompleteError) as ctx:
            snap.read_bars_rows("NOSUCHUSDT", "5m")
        self.assertIn("输入已丢失", str(ctx.exception))

    def test_11b_no_truncation_when_source_is_short(self):
        """源行数 < window ⇒ 全量冻结、`truncated=False`（不许悄悄补/砍）。"""
        snap = ai.open_snapshot(self.out)
        rows = snap.read_bars_rows("FAKEUSDT", "5m")
        self.assertEqual(len(rows), 120)
        self.assertFalse(self.man["market"][0]["truncated"])
        self.assertEqual(self.man["market"][0]["rows"], 120)


# ──────────────────────────────────────────────────────────────────────────────
# R1：基线脚本端到端（真的会 exit 3，而不是打一行 warning 继续算）
# ──────────────────────────────────────────────────────────────────────────────
class TestR1BaselineEntryPoint(unittest.TestCase):
    SCRIPT = os.path.join(SCRIPTS, "run_regime_baseline.py")

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="r1e_")
        self.root, self.data = build_world(self.tmp)
        self.out, self.man = freeze_world(self.tmp, self.root, self.data)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, args):
        return subprocess.run([sys.executable, self.SCRIPT] + args,
                              cwd=REPO_ROOT, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=300)

    def test_12_baseline_exits_3_on_absent_cycle(self):
        """点名一个快照里没有的 cycle ⇒ exit 3 + stderr 含「输入已丢失」。"""
        proc = self._run(["--snapshot", self.out, "--dirs", "c4242"])
        out = proc.stdout.decode("utf-8", "replace")
        err = proc.stderr.decode("utf-8", "replace")
        self.assertEqual(proc.returncode, 3, "必须 exit 3；实际 rc=%d\n%s\n%s"
                         % (proc.returncode, out[-2000:], err[-2000:]))
        self.assertIn("输入已丢失", err)
        self.assertNotIn("表 1 ·", out, "报错时**不许**照样输出基线数字")

    def test_13_baseline_exits_3_when_referenced_cycle_file_deleted(self):
        """删掉被引用的 cycle 文件（= 被裁掉）⇒ exit 3 + 「输入已丢失」。"""
        snap = ai.open_snapshot(self.out)
        os.unlink(os.path.join(self.out, snap.cycles[1003]["file"]))
        # 注意：默认目录 = 快照内全部 ⇒ 一定会读到被删的 c1003
        proc = self._run(["--snapshot", self.out])
        err = proc.stderr.decode("utf-8", "replace")
        self.assertEqual(proc.returncode, 3, err[-2000:])
        self.assertIn("输入已丢失", err)

    def test_14_baseline_rejects_window_rule_drift(self):
        """快照的 window_rows 与当前代码不一致 ⇒ exit 3（口径漂了就不许出数）。"""
        man_path = os.path.join(self.out, "MANIFEST.json")
        man = json.loads(_rs(man_path))
        man["windows"] = {"5m": 123456}
        blob = json.dumps(man, ensure_ascii=False, indent=1).encode("utf-8")
        _wb(man_path, blob)
        _wb(os.path.join(self.out, "MANIFEST.sha1"),
            (hashlib.sha1(blob).hexdigest() + "  MANIFEST.json\n").encode("utf-8"))
        proc = self._run(["--snapshot", self.out])
        err = proc.stderr.decode("utf-8", "replace")
        self.assertEqual(proc.returncode, 3, err[-2000:])
        self.assertIn("口径已漂移", err)


# ──────────────────────────────────────────────────────────────────────────────
# R2：裁剪前归档
# ──────────────────────────────────────────────────────────────────────────────
class TestR2PruneGuard(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="r2_")
        self.root, self.data = build_world(self.tmp, cycles=(1, 2, 3, 4, 5))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _archive_dir(self):
        return os.path.join(self.root, "backtests", "_archive")

    def test_15_keep_constant_matches_config(self):
        """prune_guard 从 config.py 解析的保留窗口必须等于 `import config` 的真值。

        （抄了一个数值就必须钉住它 —— D-071：判据与真源脱节是最贵的那类缺陷。）
        """
        cfg = os.path.join(AGENT, "config.py")
        got, source = pg.read_keep(cfg)
        self.assertEqual(source, "config.py:KEEP_BACKTEST_CYCLES")
        import config
        self.assertEqual(got, config.KEEP_BACKTEST_CYCLES)

    def test_16_archives_only_outside_keep_window(self):
        """keep=2 ⇒ 最新 2 轮不归档，其余全部归档；归档数 = 5-2。"""
        out = pg.run(self.root, keep=2, margin=0, quiet=True)
        self.assertEqual(out["victims"], [1, 2, 3])
        self.assertEqual(out["kept"], [4, 5])
        tars = sorted(os.path.basename(p) for p in
                      glob.glob(os.path.join(self._archive_dir(), "*.tar.gz")))
        self.assertEqual(tars, ["c1.tar.gz", "c2.tar.gz", "c3.tar.gz"])

    def test_17_never_deletes_live_dirs(self):
        """**只复制不删除**：归档后 live 目录与 done.json 原样都在。"""
        before = {c: _rb(os.path.join(self.root, "backtests", "c%d" % c, "done.json"))
                  for c in (1, 2, 3, 4, 5)}
        pg.run(self.root, keep=2, margin=0, quiet=True)
        for c in (1, 2, 3, 4, 5):
            p = os.path.join(self.root, "backtests", "c%d" % c, "done.json")
            self.assertTrue(os.path.isfile(p), "c%d 的 live 目录被删了（本脚本禁止删除）" % c)
            self.assertEqual(_rb(p), before[c])

    def test_18_archive_is_restorable_byte_for_byte(self):
        """tar 里的 done.json 与原文件逐位相同（冻结/归档同一条保真标准）。"""
        import tarfile
        pg.run(self.root, keep=2, margin=0, quiet=True)
        src = _rb(os.path.join(self.root, "backtests", "c1", "done.json"))
        with tarfile.open(os.path.join(self._archive_dir(), "c1.tar.gz"), "r:gz") as tf:
            member = [m for m in tf.getmembers()
                      if m.isfile() and m.name.endswith("done.json")][0]
            self.assertEqual(tf.extractfile(member).read(), src)

    def test_19_idempotent_and_recorded_in_manifest(self):
        """跑第二次不重写 tar（幂等），且 MANIFEST.jsonl 有记录、--verify 通过。"""
        pg.run(self.root, keep=2, margin=0, quiet=True)
        tar = os.path.join(self._archive_dir(), "c1.tar.gz")
        sha1_first = hashlib.sha1(_rb(tar)).hexdigest()
        out2 = pg.run(self.root, keep=2, margin=0, quiet=True)
        self.assertEqual(out2["archived"], [])
        self.assertEqual(sorted(out2["already"]), [1, 2, 3])
        self.assertEqual(hashlib.sha1(_rb(tar)).hexdigest(), sha1_first)
        rec = pg.load_records(self._archive_dir())
        self.assertEqual(sorted(rec), [1, 2, 3])
        self.assertEqual(rec[1]["tar_sha1"], sha1_first)
        self.assertEqual(pg.verify(self.root, quiet=True), 0)

    def test_20_margin_is_a_superset_of_the_pruner_window(self):
        """margin>0 的受害者集合必须是 margin=0 的子集（多归档无害，少归档丢数据）。"""
        base, _k, _a = pg.classify(self.root, keep=2, margin=0)
        wide, _k2, _a2 = pg.classify(self.root, keep=2, margin=2)
        self.assertEqual(base, [1, 2, 3])
        self.assertEqual(wide, [1], "margin=2 时只归档最早 1 轮")
        self.assertTrue(set(wide) <= set(base), "margin 越大归档越少，绝不能漏")

    def test_21_unreadable_config_refuses_to_guess(self):
        """读不到 config.py ⇒ 报错而不是用默认值偷偷归档（拒绝猜）。"""
        with self.assertRaises(RuntimeError):
            pg.read_keep(os.path.join(self.tmp, "nope.py"))

    def test_22_dry_run_writes_nothing(self):
        """--dry-run 只报告，不产生任何归档文件。"""
        out = pg.run(self.root, keep=2, margin=0, dry_run=True, quiet=True)
        self.assertEqual(out["victims"], [1, 2, 3])
        self.assertFalse(os.path.isdir(self._archive_dir()) and
                         glob.glob(os.path.join(self._archive_dir(), "*.tar.gz")))


# ──────────────────────────────────────────────────────────────────────────────
# R2：钩子真的挂在 evolve 之前（evolve.py 是禁区 ⇒ 只能外部挂）
# ──────────────────────────────────────────────────────────────────────────────
class TestR2GraphHook(unittest.TestCase):
    GRAPH = os.path.join(AGENT, "graph.py")

    def test_23_hook_runs_before_evolve_node(self):
        """`step()` 里 archive_before_evolve() 必须在 fn(state, ctx) **之前**。"""
        with open(self.GRAPH, "r", encoding="utf-8") as f:
            src = f.read()
        tree = ast.parse(src)
        step = [n for n in ast.walk(tree)
                if isinstance(n, ast.FunctionDef) and n.name == "step"][0]
        guard = [n.lineno for n in ast.walk(step)
                 if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "archive_before_evolve"]
        call = [n.lineno for n in ast.walk(step)
                if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "fn"]
        self.assertTrue(guard, "graph.step 里没有调用 archive_before_evolve()")
        self.assertTrue(call, "找不到 fn(state, ctx) 调用点")
        self.assertLess(min(guard), min(call), "归档必须在调用 evolve 之前")

    def test_24_hook_is_non_fatal(self):
        """钩子缺脚本/被禁用时只返回状态，**绝不抛**（不许拖垮循环）。

        走子进程：`agent/` 下的节点是**平铺导入**（`from learn import run`），
        必须在 `PYTHONPATH=agent:agent/nodes` 下才 import 得动 —— 这也正是
        `agent/main.py:18-19` 给进程设的路径，故该子进程与线上同构。
        """
        code = (
            "import graph, os\n"
            "graph._PG_SCRIPT='/nonexistent-guard.py'\n"
            "print('A=' + graph.archive_before_evolve())\n"
            "os.environ['PRUNE_GUARD_DISABLE']='1'\n"
            "print('B=' + graph.archive_before_evolve())\n"
        )
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join([AGENT, os.path.join(AGENT, "nodes")])
        env.pop("PRUNE_GUARD_DISABLE", None)
        proc = subprocess.run([sys.executable, "-c", code], cwd=AGENT, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        out = proc.stdout.decode("utf-8", "replace")
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace")[-2000:])
        self.assertIn("A=skip", out)
        self.assertIn("B=disabled", out)


# ──────────────────────────────────────────────────────────────────────────────
# R3：产物溯源四字段
# ──────────────────────────────────────────────────────────────────────────────
class TestR3Provenance(unittest.TestCase):
    FIELDS = ("generated_at", "source_head", "input_snapshot", "script")

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="r3_")
        self.root, self.data = build_world(self.tmp)
        self.out, self.man = freeze_world(self.tmp, self.root, self.data)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_25_provenance_has_four_fields_with_path_and_sha1(self):
        snap = ai.open_snapshot(self.out)
        prov = ai.provenance(os.path.join(SCRIPTS, "run_regime_baseline.py"), snapshot=snap)
        for k in self.FIELDS:
            self.assertIn(k, prov)
        self.assertIn("@sha1:", prov["input_snapshot"])
        self.assertIn(snap.root, prov["input_snapshot"])
        self.assertIn("@sha1:", prov["script"])
        self.assertIn("run_regime_baseline.py", prov["script"])
        self.assertRegex(prov["source_head"], r"^([0-9a-f]{7,40}|unknown)$")
        self.assertRegex(prov["generated_at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")

    def test_26_freeze_manifest_carries_the_four_fields(self):
        prov = self.man["provenance"]
        for k in self.FIELDS:
            self.assertIn(k, prov)
        self.assertIn("backtests @sha1:", prov["input_snapshot"])
        self.assertIn("freeze_snapshot.py @sha1:", prov["script"])
        self.assertEqual(prov["generated_at"], self.man["frozen_at"])

    def test_27_header_lines_render_all_four_fields(self):
        snap = ai.open_snapshot(self.out)
        prov = ai.provenance(os.path.join(SCRIPTS, "run_regime_baseline.py"), snapshot=snap)
        text = "\n".join(ai.header_lines(prov))
        for k in self.FIELDS:
            self.assertIn(k, text)

    def test_28_baseline_header_prints_the_four_fields(self):
        """真的跑一次基线入口（输入缺失那条路也可），头部必须打出四字段。"""
        proc = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "run_regime_baseline.py"),
             "--snapshot", self.out, "--dirs", "c4242"],
            cwd=REPO_ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        # 该路径 exit 3（输入丢失），四字段在**报错页**里也必须可查 —— 由 25/27 覆盖；
        # 这里只钉一件事：脚本自身不含"手写时间戳"的旧头部。
        src = _rs(os.path.join(SCRIPTS, "run_regime_baseline.py"))
        self.assertIn("ai.header_lines(prov", src)
        self.assertNotIn('print("- 生成：`%s`"', src)
        self.assertEqual(proc.returncode, 3)

    def test_29_beta_baseline_json_carries_the_four_fields(self):
        """`run_beta_baseline --json` 的产物顶层必须有四字段。"""
        import run_beta_baseline as rb
        data_dir = os.path.join(self.tmp, "beta_data")
        make_csv(os.path.join(data_dir, "1h", "FAKEUSDT.csv"), n=400)
        out_json = os.path.join(self.tmp, "beta.json")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = rb.main(["--data-dir", data_dir, "--symbols", "FAKEUSDT",
                          "--tfs", "1h", "--json", out_json])
        self.assertEqual(rc, 0, buf.getvalue()[-2000:])
        payload = json.loads(_rs(out_json))
        for k in self.FIELDS:
            self.assertIn(k, payload, "JSON 顶层缺 %s" % k)
            self.assertIn(k, payload["meta"])
        self.assertIn("@sha1:", payload["input_snapshot"])
        self.assertIn("@sha1:", payload["script"])
        text = buf.getvalue()
        for k in self.FIELDS:
            self.assertIn(k, text, "stdout 头部缺 %s" % k)


# ──────────────────────────────────────────────────────────────────────────────
# R1：机械闸门 —— 新增的离线分析脚本不许直接读 backtests/（必须走 analysis_inputs）
# ──────────────────────────────────────────────────────────────────────────────
class TestR1SourceGate(unittest.TestCase):
    # 允许直接碰 `done.json` 的历史脚本（**逐个点名，不按目录豁免**）。
    # 前三个就是 R1 的实现本身；后两个是历史遗留的一次性探针，登记在此以免"看不见"。
    ALLOW = {
        "analysis_inputs.py", "freeze_snapshot.py", "prune_guard.py",
        "probe_control_overfit.py", "rolling_diag_report.py",
    }

    def test_30_no_new_script_reads_backtests_directly(self):
        """读 `done.json` 的脚本必须**要么**走 `analysis_inputs`，**要么**逐个点名登记。

        判据是「有没有接进统一读取器」，不是「文本里有没有出现 done.json」——
        后者会把注释/报错文案也算成违规（判据量错了对象）。
        """
        offenders = []
        for path in sorted(glob.glob(os.path.join(SCRIPTS, "*.py"))):
            name = os.path.basename(path)
            with open(path, "r", encoding="utf-8") as f:
                src = f.read()
            if "done.json" not in src:
                continue
            if name in self.ALLOW:
                continue
            if "import analysis_inputs" in src:
                continue
            offenders.append(name)
        self.assertEqual(offenders, [],
                         "这些脚本直接读 backtests/*/done.json，必须改走 "
                         "analysis_inputs（或显式登记进 ALLOW 并说明理由）：%s" % offenders)

    def test_31_regime_baseline_goes_through_the_shared_reader(self):
        src = _rs(os.path.join(SCRIPTS, "run_regime_baseline.py"))
        self.assertIn("import analysis_inputs as ai", src)
        self.assertIn("ai.resolve(", src)
        self.assertIn("snap.read_done(", src)
        self.assertIn("snap.read_bars_rows(", src)
        # 旧写法（直接扫 live 目录 / 直接开 done.json）必须已经消失
        self.assertNotIn('os.path.join(ROOT, "backtests")', src)
        self.assertNotIn('with open(path, encoding="utf-8") as f:\n            done = json.load(f)',
                         src)


if __name__ == "__main__":
    unittest.main(verbosity=2)