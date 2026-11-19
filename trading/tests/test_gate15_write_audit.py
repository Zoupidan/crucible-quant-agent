# -*- coding: utf-8 -*-
"""缺陷 B 机械锁 · 零写入判据必须**只判测试进程树自己**（2026-11-02）。

## 病

旧判据 = 套件首尾对 `knowledge/ strategies/ state/ evolution/ data/` 做全量
sha1 快照比对。生产上跑全量时几乎必然有在线 `trading-agent` 在写运行目录
（AGENTS.md §9 #3 实测 20 个活体文件）⇒ 快照差异里混着"服务写的"与"测试写的"
⇒ **结构性恒红**，「全量测试全绿」这个验收口径在生产上不可用。

## 换成什么

判据 = **测试进程（树）自己有没有写运行目录**（`tests/_gate15_audit.py`）：
① 进程内 `sys.addaudithook`；② 继承 PYTHONPATH 的 Python 子进程（sitecustomize）。

## 本文件的双向证明

- **红向**：本进程写一个被监视目录里的文件 ⇒ `violations()` 立刻点名（event+路径）；
- **绿向**：**另一个进程**（不带审计 env）写同一个目录 ⇒ `violations()` 不变
  —— 这正是"不再依赖全局快照"的行为证据，也解释了生产上为什么能稳定判绿；
- **对照**：子进程**带上**审计 env 再写 ⇒ 会进 JSONL（证明绿向不是因为机制没装）；
- **源码向**：a00/zz 里不得再出现 `_snapshot(`/`SNAPSHOT_PATH`/`before.get(` 这类
  全局快照判据（防止有人"修回去"）。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent
for _p in (str(TESTS_DIR), str(ROOT / "agent"), str(ROOT / "agent" / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _gate15_audit  # noqa: E402

_gate15_audit.install()  # 幂等：全量套件里 a00 已装；单独跑本模块时自给自足

A00 = TESTS_DIR / "test_a00_zero_write_setup.py"
ZZ = TESTS_DIR / "test_zz_zero_write_check.py"

_WRITE_CHILD = """\
import sys
with open(sys.argv[1], "w", encoding="utf-8") as f:
    f.write("child-write")
print("WROTE")
"""


def _clean_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GATE15_")}
    env.pop("PYTHONPATH", None)
    return env


def _run_child(path, env):
    return subprocess.run([sys.executable, "-c", _WRITE_CHILD, str(path)],
                          capture_output=True, text=True, env=env, timeout=120)


class TestCriterionIsProcessScoped(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gate15_audit_selftest_"))
        self._n = len(_gate15_audit.WRITE_EVENTS)
        _gate15_audit.add_root(self.tmp)
        self._journal = self.tmp / "child.jsonl"
        self.addCleanup(self._teardown_tmp)

    def _teardown_tmp(self):
        try:
            _gate15_audit.remove_root(self.tmp)
        finally:
            del _gate15_audit.WRITE_EVENTS[self._n:]
            shutil.rmtree(self.tmp, ignore_errors=True)

    def _new_events(self):
        return _gate15_audit.WRITE_EVENTS[self._n:]

    # —— 源码向：判据不得退回全局快照 ——
    def test_source_no_longer_uses_global_snapshot(self):
        a00 = A00.read_text(encoding="utf-8")
        zz = ZZ.read_text(encoding="utf-8")
        for bad in ("_snapshot(", "SNAPSHOT_PATH", "json.dumps(snap"):
            self.assertNotIn(bad, a00, "a00 不得再依赖全局快照判据（%s）" % bad)
            self.assertNotIn(bad, zz, "zz 不得再依赖全局快照判据（%s）" % bad)
        for bad in ("before.get(", "_sha1_file", "sha1_file("):
            self.assertNotIn(bad, zz, "zz 不得再对全量文件做哈希比对（%s）" % bad)
        self.assertIn("_gate15_audit.install()", a00, "a00 必须安装写入审计")
        self.assertIn("_violations()", zz, "zz 必须用进程作用域判据")

    # —— 红向：本进程写了 ⇒ 点名 ——
    def test_self_write_is_flagged(self):
        target = self.tmp / "state_like.json"
        target.write_text("x", encoding="utf-8")
        paths = [e["path"] for e in self._new_events()]
        self.assertTrue(paths, "本进程写入被监视目录必须被记录（判据不能是瞎的）")
        self.assertTrue(any(p.endswith("state_like.json") for p in paths),
                        "记录必须点名具体路径；实际=%r" % paths)
        self.assertEqual(self._new_events()[0]["event"], "open")
        joined = "\n".join(_gate15_audit.violations())
        self.assertIn("state_like.json", joined)

    # —— 绿向（核心）：**别的进程**写 ⇒ 不受影响（不再依赖全局快照）——
    def test_external_process_write_is_not_flagged(self):
        target = self.tmp / "written_by_other_process.json"
        r = _run_child(target, _clean_env())
        self.assertEqual(r.returncode, 0, "外部写者子进程失败：%r" % r.stderr)
        self.assertEqual(self._new_events(), [],
                         "另一个进程写入不得被算到测试头上（旧快照判据的结构性红点）")

    # —— 负控（实测过的假红源①）：临时目录里叫 state/evolution 的子目录 ——
    def test_rmtree_tempdir_with_runtime_like_names_not_flagged(self):
        """`shutil.rmtree` 用 `os.rmdir(name, dir_fd=...)`：path 是相对名。

        若按 cwd 做 abspath，临时目录里的 `state/` 会被误判成代码根下的
        `state/`（首轮全量实测 114 条假红）。本用例钉住这个坑。
        """
        outside = Path(tempfile.mkdtemp(prefix="gate15_rmtree_lookalike_"))
        (outside / "state").mkdir()
        (outside / "evolution").mkdir()
        (outside / "state" / "x.json").write_text("{}", encoding="utf-8")
        shutil.rmtree(outside)
        self.assertEqual(self._new_events(), [],
                         "临时目录里的 state/evolution 被误判成运行目录（dir_fd 未解析）")

    # —— 负控（实测过的假红源②）：mkdir(exist_ok=True) 对已存在目录是空转 ——
    def test_mkdir_existing_dir_is_not_a_write(self):
        """审计事件在 syscall 之前触发 ⇒ 空转调用也会"先报一声"，必须过滤。"""
        d = self.tmp / "already_there"
        d.mkdir()
        del _gate15_audit.WRITE_EVENTS[self._n:]   # 只看"空转"这一次
        d.mkdir(exist_ok=True)                     # 不会改动文件系统
        self.assertEqual(self._new_events(), [],
                         "已存在目录的 mkdir(exist_ok=True) 被记成写入 ⇒ 合法代码永久假红")

    # —— 正控：真的新建目录/删目录必须记到 ——
    def test_real_mkdir_and_rmdir_are_flagged(self):
        d = self.tmp / "brand_new_dir"
        d.mkdir()
        os.rmdir(str(d))
        events = [(e["event"], e["path"]) for e in self._new_events()]
        self.assertTrue(any(ev == "os.mkdir" and p.endswith("brand_new_dir")
                            for ev, p in events), events)
        self.assertTrue(any(ev == "os.rmdir" and p.endswith("brand_new_dir")
                            for ev, p in events), events)

    # —— 对照：子进程带审计 env 再写 ⇒ 进 JSONL（证明上面的绿不是"机制没装"）——
    def test_child_python_writer_is_covered_when_env_inherited(self):
        target = self.tmp / "written_by_audited_child.json"
        env = dict(os.environ)
        env["GATE15_AUDIT_ROOTS"] = str(self.tmp)
        env["GATE15_WRITE_JOURNAL"] = str(self._journal)
        r = _run_child(target, env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self._journal.exists(), "子进程审计日志未生成")
        lines = [l for l in self._journal.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertTrue(lines, "子进程写入没有被记录（子进程账是空的 = 判据有洞）")
        rec = json.loads(lines[-1])
        self.assertTrue(rec["path"].endswith("written_by_audited_child.json"), rec)
        self.assertNotEqual(rec["pid"], os.getpid(), "记录必须来自子进程")

    # —— 负控：读文件不算写 ——
    def test_read_only_open_not_recorded(self):
        target = self.tmp / "read_me.txt"
        target.write_text("data", encoding="utf-8")
        del _gate15_audit.WRITE_EVENTS[self._n:]   # 只留"写"这一步之后的观察窗
        with open(target, encoding="utf-8") as f:
            f.read()
        self.assertEqual(self._new_events(), [],
                         "读打开被误记为写 ⇒ 整个套件会假红")

    # —— 负控：范围外的写入不记 ——
    def test_write_outside_watched_roots_not_recorded(self):
        other = Path(tempfile.mkdtemp(prefix="gate15_audit_outside_"))
        try:
            (other / "x.txt").write_text("x", encoding="utf-8")
            self.assertEqual(self._new_events(), [],
                             "未被监视的目录写入不得计入")
        finally:
            shutil.rmtree(other, ignore_errors=True)

    # —— 范围口径：__pycache__ 是解释器合法临时物（沿用旧排除表）——
    def test_pycache_is_excluded(self):
        pyc = self.tmp / "__pycache__"
        pyc.mkdir(parents=True, exist_ok=True)
        (pyc / "m.pyc").write_bytes(b"0")
        self.assertEqual(self._new_events(), [])


class TestInstallWiring(unittest.TestCase):
    def test_install_is_idempotent_and_wires_env(self):
        _gate15_audit.install()
        _gate15_audit.install()
        self.assertTrue(_gate15_audit.INSTALLED)
        self.assertTrue(_gate15_audit.journal_path().exists(),
                        "子进程日志必须存在（zz 的 fail-closed 输入）")
        self.assertTrue(os.environ.get("GATE15_AUDIT_ROOTS"),
                        "子进程必须能拿到被监视根（否则子进程账永远是空的）")
        self.assertTrue(os.environ.get("GATE15_AUDIT_MODULE_DIR"),
                        "子进程必须能 import 到审计实现（sitecustomize 注入点）")
        pp = os.environ.get("PYTHONPATH", "").split(os.pathsep)
        site_dirs = [p for p in pp if "gate15_audit_site_" in p]
        self.assertEqual(len(site_dirs), 1,
                         "sitecustomize 目录只允许注入一次（重复会污染 PYTHONPATH）")

    def test_default_roots_are_the_five_runtime_dirs(self):
        roots = [os.path.basename(r) for r in _gate15_audit.default_roots()]
        self.assertEqual(sorted(roots), sorted(_gate15_audit.WATCHED_DIRS))
        self.assertIn("knowledge", roots)
        self.assertIn("state", roots)


if __name__ == "__main__":
    unittest.main()
