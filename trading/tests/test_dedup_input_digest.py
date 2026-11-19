# -*- coding: utf-8 -*-
"""机械锁 · 三个复现脚本的哈希实现必须只有一份（2026-11-02，消除重复实现）。

✅ 先纠正任务书里的一个前提（实测）
-----------------------------------
任务书说「三个复现脚本各自实现了 sha256/manifest」。**实测不是 sha256**：
`scripts/analysis_inputs.py` / `freeze_snapshot.py` / `prune_guard.py` 算的都是
**40 位 sha1**（`MANIFEST.sha1` / `MANIFEST.jsonl` 的既有契约），仓库里根本没有
第二份 `sha256` 实现。所以真正重复的是 **sha1 的四份实现**（analysis_inputs 的
bytes/file 两份 + freeze_snapshot._sha1 + prune_guard._sha1_file + prune_guard 内联）。

❌ 为什么**不能**换成 `archive._sha256_file()`
---------------------------------------------
1. 它是 **sha256 截断到 16 位**（`agent/archive.py:60-65`，`hexdigest()[:16]`），
   而本项目的清单契约是 40 位 sha1 —— `tests/test_r1r2r3_reproducible.py:125`
   明写「每文件必须是完整 sha1（**不是 16 位**）」。
2. 换算法/换截断 ⇒ 既有冻结快照的 `MANIFEST.sha1` 校验、`prune_guard --verify`
   已落盘的 `tar_sha1` / `done_sha1` **全部对不上**，且判据从 160 bit 降到 64 bit。
   那是**把校验变弱**，不是复用。
3. 归档对象不同（archive 归「结果」，这三个归「输入」）⇒ 只统一哈希实现，
   不合并快照结构（任务书原话）。

被锁死的不变量
--------------
I1 `sha1_bytes` / `sha1_file` / `sha1_stream` 是**唯一**实现（`scripts/analysis_inputs.py`）。
I2 freeze_snapshot / prune_guard 里的哈希调用**全部委托**它，不再有本地 hashlib 循环。
I3 判据不变：摘要仍是 40 位十六进制，结果与 `hashlib.sha1` 逐位相同（有独立 oracle 对照）。
"""
import hashlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "agent"
SCRIPTS = ROOT / "scripts"
for _p in (str(AGENT), str(SCRIPTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import analysis_inputs as ai  # noqa: E402
import archive  # noqa: E402
import freeze_snapshot as fs  # noqa: E402
import prune_guard as pg  # noqa: E402


def _src(p):
    return p.read_text(encoding="utf-8")


class TestSingleImplementation(unittest.TestCase):
    """I1 + I2：三处哈希都必须落回 analysis_inputs。"""

    def test_freeze_snapshot_delegates(self):
        self.assertIn("ai.sha1_bytes", _src(SCRIPTS / "freeze_snapshot.py"),
                      "freeze_snapshot._sha1 必须委托 analysis_inputs.sha1_bytes")

    def test_prune_guard_uses_same_module_object(self):
        self.assertIs(pg.ai, ai, "prune_guard 必须复用同一个 analysis_inputs 模块")
        self.assertIn("ai.sha1_file", _src(SCRIPTS / "prune_guard.py"))
        self.assertIn("ai.sha1_stream", _src(SCRIPTS / "prune_guard.py"),
                      "tar 成员流也必须走同一个流式哈希实现")

    def test_no_local_hashlib_loop_left(self):
        for p in (SCRIPTS / "freeze_snapshot.py", SCRIPTS / "prune_guard.py"):
            src = _src(p)
            self.assertNotIn("hashlib.sha1(", src,
                             "%s 里还有本地 sha1 实现（应委托 analysis_inputs）" % p.name)
            self.assertNotIn("import hashlib", src,
                             "%s 不应再直接依赖 hashlib（哈希只允许一份实现）" % p.name)

    def test_analysis_inputs_owns_the_only_loop(self):
        src = _src(SCRIPTS / "analysis_inputs.py")
        self.assertEqual(src.count("hashlib.sha1()"), 1,
                         "sha1 的构造只允许出现在 analysis_inputs.sha1_stream 一处")


class TestBehaviourUnchanged(unittest.TestCase):
    """I3：摘要仍是 40 位，且与 hashlib 逐位相同（独立 oracle，不是自证）。"""

    def test_sha1_bytes_matches_hashlib(self):
        blob = b"freeze-snapshot-manifest\n"
        self.assertEqual(ai.sha1_bytes(blob), hashlib.sha1(blob).hexdigest())
        self.assertEqual(len(ai.sha1_bytes(blob)), 40)
        self.assertEqual(fs._sha1(blob), hashlib.sha1(blob).hexdigest(),
                         "freeze_snapshot._sha1 的取值必须逐位不变（历史快照要靠它校验）")

    def test_sha1_file_and_stream_match(self):
        td = tempfile.TemporaryDirectory(prefix="hash_single_")
        self.addCleanup(td.cleanup)
        p = os.path.join(td.name, "blob.bin")
        blob = os.urandom(3 * (1 << 20) + 7)      # 跨 chunk 边界
        with open(p, "wb") as f:
            f.write(blob)
        want = hashlib.sha1(blob).hexdigest()
        self.assertEqual(ai.sha1_file(p), want)
        self.assertEqual(pg._sha1_file(p), want, "prune_guard 的摘要必须与单一实现逐位相同")
        with open(p, "rb") as f:
            self.assertEqual(ai.sha1_stream(f), want, "流式实现必须与文件实现一致")

    def test_manifest_entry_contract_is_still_40_hex(self):
        """判据强度不许降：清单摘要必须是 40 位（16 位截断会被 r1r2r3 的机械锁打红）。"""
        self.assertEqual(len(fs._sha1(b"x")), 40)


class TestWhyNotArchiveSha256(unittest.TestCase):
    """把「为什么不用 archive._sha256_file」变成可执行的证据，而不是一句注释。"""

    def test_archive_sha256_is_truncated_to_16_hex(self):
        td = tempfile.TemporaryDirectory(prefix="hash_archive_")
        self.addCleanup(td.cleanup)
        p = os.path.join(td.name, "blob.bin")
        with open(p, "wb") as f:
            f.write(b"x")
        got = archive._sha256_file(p)
        self.assertIsNotNone(got)
        self.assertEqual(len(got), 16,
                         "archive._sha256_file 返回 16 位截断摘要 ⇒ 不能顶替 40 位清单契约")
        self.assertEqual(got, hashlib.sha256(b"x").hexdigest()[:16])


if __name__ == "__main__":
    unittest.main()
