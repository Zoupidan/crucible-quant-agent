"""清理钩子补漏回归（2026-09-13 管理员指令）：文件型产物必须被清理。

锁定契约：_prune_files 对 c*.json / c*-analysis.json 文件、_prune_dirs 对 c* 目录，
均按**周期号数值**排序保留最近 keep 个；KEEP_ANALYSIS_CYCLES 存在于 config。

⚠️ 2026-09-14 事故修复③（D-046 授权）：原契约第 2 句写「目录清理(_prune_dirs)
语义不变」，等于把 _prune_files 修复② 的同源字典序缺陷在目录版上**锁死**——
见 test_07 文档字符串。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import config                     # noqa: E402
import evolve_pop                 # noqa: E402


class TestPruneFiles(unittest.TestCase):
    def setUp(self):
        import tempfile
        self._tmp = tempfile.TemporaryDirectory()
        self.base = __import__("pathlib").Path(self._tmp.name)
        for i in range(1, 26):
            (self.base / f"c{i:03d}.json").write_text("{}", encoding="utf-8")
        self.addCleanup(self._tmp.cleanup)

    def test_01_files_pruned_to_keep(self):
        evolve_pop._prune_files(self.base, 20, pattern=r"c\d+\.json")
        left = sorted(p.name for p in self.base.iterdir())
        self.assertEqual(len(left), 20)
        self.assertEqual(left[0], "c006.json", "必须保留最新的 20 个")
        self.assertEqual(left[-1], "c025.json")

    def test_02_analysis_suffix_only(self):
        (self.base / "c001-analysis.json").write_text("{}", encoding="utf-8")
        (self.base / "c002-analysis.json").write_text("{}", encoding="utf-8")
        evolve_pop._prune_files(self.base, 20, pattern=r"c\d+\.json")  # 只清 cNNN.json
        self.assertTrue((self.base / "c001-analysis.json").exists(),
                        "后缀不匹配的文件不得误删")
        evolve_pop._prune_files(self.base, 1, pattern=r"c\d+-analysis\.json")
        self.assertFalse((self.base / "c001-analysis.json").exists())
        self.assertTrue((self.base / "c002-analysis.json").exists())

    def test_03_config_has_analysis_keep(self):
        self.assertGreaterEqual(config.KEEP_ANALYSIS_CYCLES, 10)

    def test_03b_council_ledger_not_matched(self):
        (self.base / "council_memos_raw.json").write_text("{}", encoding="utf-8")
        evolve_pop._prune_files(self.base, 20, pattern=r"c\d+\.json")
        self.assertTrue((self.base / "council_memos_raw.json").exists(),
                        "council_*.json 不得被 cNNN.json 清理误删")

    def test_04_dirs_semantics_unchanged(self):
        for i in (1, 2):
            d = self.base / f"c{i:03d}-opt"
            d.mkdir()
            (d / "x.csv").write_text("x", encoding="utf-8")
        evolve_pop._prune_dirs(self.base, 1)
        self.assertFalse((self.base / "c001-opt").exists())
        self.assertTrue((self.base / "c002-opt").exists())

    def test_05_numeric_order_across_digit_boundary(self):
        """cycle 跨过 999→1000 后，"保留最近 keep 个" 不得退化为字典序。

        2026-09-13 实测事故：`key=lambda p: p.name` 是**字典序**，"c1500" < "c980"
        （第 2 个字符 '1' < '9'），于是 keep=20 保留的是 c980..c999（500 轮前的陈旧
        产物），并把**当轮**的 c1505.json 删掉——清理钩子的选择逻辑完全反向。
        """
        import tempfile
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        for i in range(980, 1000):                      # 3 位数尾段（陈旧）
            (d / f"c{i}.json").write_text("{}", encoding="utf-8")
        for i in range(1500, 1507):                     # 4 位数（最新）
            (d / f"c{i}.json").write_text("{}", encoding="utf-8")
        evolve_pop._prune_files(d, 5, pattern=r"c\d+\.json")
        left = sorted(p.name for p in d.iterdir())
        self.assertEqual(
            ["c1502.json", "c1503.json", "c1504.json", "c1505.json", "c1506.json"],
            left, "必须按数值保留最新的 5 个，而不是字典序最大的 5 个")

    def test_06_analysis_numeric_order_across_boundary(self):
        import tempfile
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        for i in range(970, 1000):
            (d / f"c{i}-analysis.json").write_text("{}", encoding="utf-8")
        (d / "c1505-analysis.json").write_text("{}", encoding="utf-8")
        evolve_pop._prune_files(d, 2, pattern=r"c\d+-analysis\.json")
        left = sorted(p.name for p in d.iterdir())
        self.assertCountEqual(["c999-analysis.json", "c1505-analysis.json"], left,
                              "跨位数边界必须按数值取最新")

    def test_07_numeric_order_across_digit_boundary(self):
        """2026-09-14 事故修复③：_prune_dirs 的排序键曾是字典序（与修复② 同源）。

        实测：14:52 `backtests/` 有 14 个目录（c997/c998/c999 系 10 个 + c1670 系 4 个）
        → 15:05 只剩 10 个，**c1670 系全灭**，留下的正是 9-06 遗留的三位数目录；
        算术恰为 14 - keep(10) = 4。cycle≥1000 的回测产物自 9-07 起每轮被删。

        本护栏用 4 位数（最新，1500..1506）×4 后缀 vs 3 位数（陈旧，980..999）×4
        复现该边界：字典序下 "c1500" < "c980"（第 2 字符 '1' < '9'），
        保留逻辑会反向退化为「保留最旧的一批」。
        """
        import tempfile
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        for i in range(980, 1000):                        # 3 位数尾段（陈旧）
            for suf in ("", "-opt", "-ctrl", "-challenge"):
                (d / f"c{i}{suf}").mkdir()
        for i in range(1500, 1507):                       # 4 位数（最新）
            for suf in ("", "-opt", "-ctrl", "-challenge"):
                (d / f"c{i}{suf}").mkdir()

        evolve_pop._prune_dirs(d, 10, long_keep=10)   # long_keep=keep：隔离排序键，不带保留策略

        left = sorted(p.name for p in d.iterdir())
        self.assertEqual(len(left), 10, "必须精确保留 keep 个")
        self.assertTrue(
            all(n.startswith("c150") for n in left),
            "必须按数值保留最新的一批，而不是字典序最大的一批；实际留下 %s" % left)

    def _mk_cycle_dirs(self, d, lo, hi):
        """造 lo..hi 每轮 4 个目录：c{n} / -opt / -ctrl / -challenge。"""
        for i in range(lo, hi):
            for suf in ("", "-opt", "-ctrl", "-challenge"):
                (d / f"c{i}{suf}").mkdir()

    def test_08_ctrl_long_retention_keeps_tail(self):
        """2026-09-14 保留策略修复④（董事会指令："从后面开始留，前面的丢无所谓"）。

        日报 `get_past_24h_stats` 只读 `c*-ctrl/controlled.json`，而真实速率为
        162 轮/24h；keep=10 个目录 ≈ 2.5 轮 ≈ 22 分钟，故 24h 统计恒低于真值
        约 50–80 倍。全量产物撑 24h 需 ≈7.8GB（不可行），仅 `-ctrl` 需 ≈0.5GB。

        断言：`-ctrl` 按 long_keep 长保留，其余仍按 keep 严格裁剪。
        """
        import tempfile
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        self._mk_cycle_dirs(d, 1600, 1620)                 # 20 轮 × 4 = 80 个目录

        evolve_pop._prune_dirs(d, 4, long_keep=50)

        left = sorted(p.name for p in d.iterdir())
        ctrl = sorted(n for n in left if n.endswith("-ctrl"))
        other = sorted(n for n in left if not n.endswith("-ctrl"))
        self.assertEqual(ctrl, [f"c{i}-ctrl" for i in range(1600, 1620)],
                         "-ctrl 必须按 long_keep 全长保留（日报的唯一数据源）")
        self.assertEqual(other,
                         ["c1618-opt", "c1619", "c1619-challenge", "c1619-opt"],
                         "非 -ctrl 目录必须仍按 keep 严格裁剪（不跟着放开）")

    def test_09_long_keep_not_greater_falls_back(self):
        """回滚路径：long_keep <= keep 时必须退化为旧的单一分组行为。

        `KEEP_BACKTEST_CTRL_CYCLES` 设成与 `KEEP_BACKTEST_CYCLES` 相同即恢复旧行为，
        这是本项改动的即时回滚开关，必须有护栏。
        """
        import tempfile
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        self._mk_cycle_dirs(d, 1600, 1620)

        evolve_pop._prune_dirs(d, 4, long_keep=4)

        left = sorted(p.name for p in d.iterdir())
        self.assertEqual(left, ["c1619", "c1619-challenge", "c1619-ctrl", "c1619-opt"],
                         "long_keep<=keep 必须退化为纯 keep 行为")


if __name__ == "__main__":
    unittest.main()
