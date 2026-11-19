# -*- coding: utf-8 -*-
"""S1/S2：自进化作用域白名单 + 工程指标验收（第四道闸）。

## 立项依据（实测，不是推断）

`agent/nodes/self_improve.py` 原本只有三道护栏：禁区哈希 → py_compile → 回滚。
它们能证明"没改坏语法、没碰禁区"，**证不出"改完系统有没有变好"**：
14 天（2026-10-17→10-31）200 条台账里 194 条 noop、仅 3 次真实改动
（stats.py×2、universe_regen.py×1）。而 alpha 方向的验收信号是零/负
（38,676 条试次净 Sharpe −1.17、买入持有 +0.61、跑赢 BH 9.0%）——
**拿它当自进化目标等于把噪声当奖赏**。

⇒ **S1**：作用域白名单（默认拒绝、alpha 路径硬禁、拒绝必须可见）；
   **S2**：工程指标验收（数据管道缺口 / 相关测试通过数 / 报告台账可写），
   任一退化即走**同一条**回滚路径。

## 本文件锁定的契约

- must-fail：改 `nodes/strategy.py` / `factor_combo.py` ⇒ 被拒 **且有 warning**（不许静默）
- must-pass：改 `stats.py` ⇒ 放行（工程指标未退化时）
- must-fail：工程指标退化 ⇒ 回滚（**run() 级**，以"逐字节还原"为证）
- 边界：白名单为空 / 文件不存在 / 路径穿越（`../`）/ 绝对路径 / 非 .py

## 隔离纪律

全部 hermetic：`AGENT_DIR` / `D_EVOLUTION` / guard 三个台账路径一律重定向到临时目录
（否则会污染 C 类运行区，被闸门 15 `test_zz_no_writes_to_runtime_dirs` 当场打红）。
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import ceo_controls            # noqa: E402
import config                  # noqa: E402
import guard                   # noqa: E402
import llm                     # noqa: E402
import notify                  # noqa: E402
import nodes.self_improve as si  # noqa: E402


def _metrics(**over):
    """一份"全部合格"的工程指标快照（测试夹具；各用例只覆盖需要退化的那一格）。"""
    m = {
        "measured_at": "2026-10-31 00:00:00",
        "probe_ok": True,
        "probe_failures": [],
        "data": {"ok": True, "missing": 9, "present": 121, "expected": 130},
        "universe": {"ok": True, "days_left": 29.0},
        "tests": {"ok": True, "ran": 57, "passed": 56, "failures": 1, "errors": 0},
        "writable": {"ok": True},
    }
    m.update(over)
    return m


class _TmpAgent(unittest.TestCase):
    """把需要落盘的模块级路径全部重定向到临时目录（A 类文件逐字节不动）。"""

    FILES = {
        "stats.py": "COUNT = 1\n",
        "config.py": "VALUE = 1\n",            # 禁区基线（run() 要求它存在）
        "main.py": "MAIN = 1\n",               # 白名单外
        "factor_combo.py": "F = 1\n",          # alpha：factor_*.py
        "nodes/strategy.py": "W = 1\n",        # alpha：策略生成
    }

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="si_scope_")
        self.agent = os.path.join(self.tmp, "agent")
        self.evo = os.path.join(self.tmp, "evolution")
        os.makedirs(os.path.join(self.agent, "nodes"))
        os.makedirs(self.evo)
        for rel, body in self.FILES.items():
            p = os.path.join(self.agent, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(body)
        self._orig = (si.AGENT_DIR, si.D_EVOLUTION, si.HOTFIX_FILE, si._DAY_FILE,
                      si.FORBIDDEN_FILES, guard.AGENT_DIR,
                      guard.AUTHZ_FILE, guard.AUDIT_FILE, guard.PROPOSAL_FILE)
        si.AGENT_DIR = self.agent
        si.D_EVOLUTION = Path(self.evo)
        si.HOTFIX_FILE = Path(self.evo) / "audit_hotfixes.json"
        si._DAY_FILE = Path(self.evo) / "self_improve_day.json"
        si.FORBIDDEN_FILES = ("config.py",)
        guard.AGENT_DIR = self.agent
        guard.AUTHZ_FILE = os.path.join(self.evo, "operator_authz.json")
        guard.AUDIT_FILE = os.path.join(self.evo, "write_guard_audit.json")
        guard.PROPOSAL_FILE = os.path.join(self.evo, "zone_proposals.json")
        self.addCleanup(self._tear)

    def _tear(self):
        (si.AGENT_DIR, si.D_EVOLUTION, si.HOTFIX_FILE, si._DAY_FILE,
         si.FORBIDDEN_FILES, guard.AGENT_DIR,
         guard.AUTHZ_FILE, guard.AUDIT_FILE, guard.PROPOSAL_FILE) = self._orig
        shutil.rmtree(self.tmp, ignore_errors=True)

    def read(self, rel):
        with open(os.path.join(self.agent, rel), encoding="utf-8") as f:
            return f.read()


# ---------------------------------------------------------------------------
# S1：作用域判定（纯函数面）
# ---------------------------------------------------------------------------
class TestScopeCheck(_TmpAgent):
    def test_01_engineering_whitelist_allowed(self):
        for f in si.SELF_IMPROVE_SCOPE_ALLOWED:
            ok, why = si.self_improve_scope_check(f)
            self.assertTrue(ok, "%s 应在白名单内: %s" % (f, why))
            self.assertEqual(why, "")

    def test_02_every_alpha_path_denied(self):
        for f in si.SELF_IMPROVE_SCOPE_ALPHA:
            ok, why = si.self_improve_scope_check(f)
            self.assertFalse(ok, "%s 属 alpha 生成/评估路径，必须拒绝" % f)
            self.assertIn("alpha", why)
            self.assertIn("禁止自改", why)

    def test_03_factor_glob_denied(self):
        for f in ("factor_combo.py", "factor_eval.py", "factor_rank.py",
                  "factor_anything_new.py", "factors.py"):
            ok, why = si.self_improve_scope_check(f)
            self.assertFalse(ok, "%s 必须被 factor_* 模式拒绝" % f)
            self.assertIn("alpha", why)

    def test_04_default_deny_outside_whitelist(self):
        for f in ("main.py", "state.py", "token_usage.py", "nodes/analyze.py",
                  "nodes/evolve_pop.py", "worker.py"):
            ok, why = si.self_improve_scope_check(f)
            self.assertFalse(ok, "%s 不在白名单 ⇒ 默认拒绝" % f)
            self.assertIn("白名单", why)

    def test_05_traversal_and_absolute_rejected(self):
        for f in ("../agent/stats.py", "nodes/../stats.py", "../../etc/passwd.py",
                  "..", "/home/ubuntu/trading/agent/stats.py",
                  "C:\\trading\\agent\\stats.py"):
            ok, why = si.self_improve_scope_check(f)
            self.assertFalse(ok, "%r 必须被拒（越界写法不能变成合法路径）" % f)

    def test_06_empty_and_non_py_rejected(self):
        for f in ("", "   ", None, 123, "stats.json", "README.md", "."):
            ok, why = si.self_improve_scope_check(f)
            self.assertFalse(ok, "%r 必须被拒" % (f,))
            self.assertTrue(why)

    def test_07_dot_prefix_is_normalized_not_traversal(self):
        ok, why = si.self_improve_scope_check("./stats.py")
        self.assertTrue(ok, "`./stats.py` 是同一文件的写法，应放行: %s" % why)

    def test_08_scope_violations_detects_posthoc_change(self):
        """写后复验：磁盘上真的变了的文件必须按**相对 agent/ 的路径**再判一次。"""
        main_py = os.path.join(self.agent, "main.py")
        stats_py = os.path.join(self.agent, "stats.py")
        cfg_py = os.path.join(self.agent, "config.py")
        bad = si.self_improve_scope_violations([main_py])
        self.assertEqual(len(bad), 1, bad)
        self.assertIn("main.py", bad[0])
        self.assertEqual(si.self_improve_scope_violations([stats_py]), [])
        # 禁区文件不在此判（由硬校验1 + D-064 授权语义负责，否则会误伤 operator 授权改动）
        self.assertEqual(si.self_improve_scope_violations([cfg_py]), [])


# ---------------------------------------------------------------------------
# S1：写前闸（_apply_edits 集成面）—— 拒绝必须可见、且一个字节都不许动
# ---------------------------------------------------------------------------
class TestApplyEditsScope(_TmpAgent):
    def test_09_alpha_edit_rejected_with_visible_warning(self):
        edits = [{"file": "nodes/strategy.py", "find": "W = 1",
                  "replace": "W = 2", "summary": "想调策略层参数"}]
        with self.assertLogs("self_improve", level="WARNING") as cm:
            applied, errs = si._apply_edits(edits)
        self.assertEqual(applied, [])
        self.assertTrue(any("作用域拒绝" in e for e in errs), errs)
        text = "".join(cm.output)
        self.assertIn("nodes/strategy.py", text, "拒绝必须留 warning（不许静默）")
        self.assertIn("alpha", text)
        self.assertEqual(self.read("nodes/strategy.py"), "W = 1\n",
                         "被拒的 edit 不许写一个字节")
        # 诉求不消失：落 zone_proposals（与禁区提案同一通道）
        props = guard.zone_proposals()
        self.assertTrue(any(p.get("file") == "nodes/strategy.py" for p in props), props)

    def test_10_factor_edit_rejected(self):
        edits = [{"file": "factor_combo.py", "find": "F = 1", "replace": "F = 2"}]
        with self.assertLogs("self_improve", level="WARNING") as cm:
            applied, errs = si._apply_edits(edits)
        self.assertEqual(applied, [])
        self.assertIn("factor_combo.py", "".join(cm.output))
        self.assertEqual(self.read("factor_combo.py"), "F = 1\n")

    def test_11_engineering_file_edit_applied(self):
        edits = [{"file": "stats.py", "find": "COUNT = 1", "replace": "COUNT = 2"}]
        applied, errs = si._apply_edits(edits)
        self.assertEqual(applied, ["stats.py"])
        self.assertEqual(errs, [])
        self.assertEqual(self.read("stats.py"), "COUNT = 2\n")

    def test_12_missing_file_does_not_crash(self):
        os.remove(os.path.join(self.agent, "stats.py"))
        edits = [{"file": "stats.py", "find": "COUNT = 1", "replace": "COUNT = 2"}]
        applied, errs = si._apply_edits(edits)
        self.assertEqual(applied, [])
        self.assertTrue(errs, "文件不存在必须给出可见错误")

    def test_13_traversal_to_whitelisted_target_still_rejected(self):
        """`nodes/../stats.py` 归一化后就是白名单里的 stats.py —— 仍必须拒。

        否则"作用域收缩"只对写法生效、对意图不生效，且审计面读不出真实目标。
        """
        edits = [{"file": "nodes/../stats.py", "find": "COUNT = 1",
                  "replace": "COUNT = 2"}]
        with self.assertLogs("self_improve", level="WARNING"):
            applied, errs = si._apply_edits(edits)
        self.assertEqual(applied, [])
        self.assertEqual(self.read("stats.py"), "COUNT = 1\n")


# ---------------------------------------------------------------------------
# S2：工程指标判定（纯函数面）
# ---------------------------------------------------------------------------
class TestEngineeringRegressions(unittest.TestCase):
    def test_14_identical_metrics_pass(self):
        m = _metrics()
        self.assertEqual(si.engineering_regressions(m, m), [])

    def test_15_data_gap_increase_blocks(self):
        after = _metrics(data={"ok": True, "missing": 10, "present": 120,
                               "expected": 130})
        reasons = si.engineering_regressions(_metrics(), after)
        self.assertTrue(any("数据管道缺口增加" in r for r in reasons), reasons)

    def test_16_test_pass_count_decrease_blocks(self):
        after = _metrics(tests={"ok": False, "ran": 57, "passed": 55,
                                "failures": 2, "errors": 0})
        reasons = si.engineering_regressions(_metrics(), after)
        self.assertTrue(any("测试通过数减少 56→55" in r for r in reasons), reasons)

    def test_17_writable_failure_blocks(self):
        after = _metrics(writable={"ok": False, "why": "disk full"})
        reasons = si.engineering_regressions(_metrics(), after)
        self.assertTrue(any("dry-run 落盘失败" in r for r in reasons), reasons)

    def test_18_probe_failure_blocks(self):
        after = _metrics(probe_ok=False, probe_failures=["tests"])
        reasons = si.engineering_regressions(_metrics(), after)
        self.assertTrue(any("探针不可用" in r for r in reasons), reasons)
        before_bad = _metrics(probe_ok=False, probe_failures=["data"])
        reasons = si.engineering_regressions(before_bad, _metrics())
        self.assertTrue(any("基线不可比" in r for r in reasons), reasons)

    def test_19_universe_coverage_drop_blocks(self):
        after = _metrics(universe={"ok": True, "days_left": 20.0})
        reasons = si.engineering_regressions(_metrics(), after)
        self.assertTrue(any("宇宙排程余量下降" in r for r in reasons), reasons)
        # 抖动 < 容差不算退化（秒级两次测量不可能动到天）
        after = _metrics(universe={"ok": True, "days_left": 28.99})
        self.assertEqual(si.engineering_regressions(_metrics(), after), [])

    def test_20_no_sharpe_or_backtest_metrics_wired(self):
        """S2 **刻意不接**回测/Sharpe/DSR 类指标（那正是被证伪的方向）。"""
        reasons = si.engineering_regressions(_metrics(), _metrics())
        self.assertEqual(reasons, [])
        for key in ("sharpe", "dsr", "backtest"):
            self.assertNotIn(key, json.dumps(_metrics()))


# ---------------------------------------------------------------------------
# S2：三组探针（真实现）
# ---------------------------------------------------------------------------
class TestProbes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="si_probe_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _mk(self, rel, body="a,b\n1,2\n"):
        p = os.path.join(self.tmp, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(body)
        return p

    def test_21_data_metric_detects_missing_artifact(self):
        for tf in ("5m", "1h"):
            for sym in ("AAAUSDT", "BBBUSDT"):
                self._mk(os.path.join("data", "crypto_perp", tf, sym + ".csv"))
        self._mk(os.path.join("data", "flow_long", "oi", "AAAUSDT.csv"))
        root = os.path.join(self.tmp, "data")
        before = si.data_pipeline_metric(root=root)
        self.assertTrue(before["ok"], before)
        self.assertEqual(before["missing"], 0, before)
        os.remove(os.path.join(root, "crypto_perp", "1h", "BBBUSDT.csv"))
        after = si.data_pipeline_metric(root=root)
        self.assertEqual(after["missing"], before["missing"] + 1)
        self.assertTrue(any("crypto_perp/1h/BBBUSDT" in x
                            for x in after["missing_examples"]), after["missing_examples"])

    def test_22_data_metric_missing_root_is_not_ok(self):
        m = si.data_pipeline_metric(root=os.path.join(self.tmp, "nope"))
        self.assertFalse(m["ok"])
        self.assertIn("不存在", m["why"])

    def test_23_data_metric_counts_zero_byte_as_gap(self):
        p = self._mk(os.path.join("data", "crypto_perp", "5m", "AAAUSDT.csv"))
        root = os.path.join(self.tmp, "data")
        self.assertEqual(si.data_pipeline_metric(root=root)["missing"], 0)
        with open(p, "w", encoding="utf-8"):
            pass                                  # 0 字节 = 缺口
        self.assertEqual(si.data_pipeline_metric(root=root)["missing"], 1)

    def test_24_writable_metric_dry_run(self):
        m = si.writable_metric()
        self.assertTrue(m["ok"], m)

    def test_25_parse_unittest_summary(self):
        ran, f, e = si._parse_unittest_summary(
            "\nRan 57 tests in 3.202s\n\nFAILED (failures=7, errors=1, skipped=8)\n")
        self.assertEqual((ran, f, e), (57, 7, 1))
        self.assertEqual(si._parse_unittest_summary("Ran 3 tests in 0.1s\n\nOK\n"),
                         (3, 0, 0))
        self.assertEqual(si._parse_unittest_summary("完全不是 unittest 输出"),
                         (None, None, None))

    def test_26_tests_metric_real_subprocess(self):
        """子进程真跑一组 hermetic 测试：证明这条探针在生产上不会"静默失效"。"""
        m = si.tests_metric(modules=("test_write_guard",), timeout=180)
        self.assertIsNotNone(m.get("ran"), m)
        self.assertGreater(m["ran"], 10, m)
        self.assertEqual(m["failures"], 0, m)
        self.assertEqual(m["errors"], 0, m)
        self.assertEqual(m["passed"], m["ran"])

    def test_27_engineering_test_modules_exist(self):
        for mod in si._ENG_TEST_MODULES:
            p = os.path.join(ROOT, "tests", mod + ".py")
            self.assertTrue(os.path.isfile(p), "工程指标子集里的模块不存在: %s" % mod)


# ---------------------------------------------------------------------------
# S1：白名单表自身的不变量（防"名单烂掉"）
# ---------------------------------------------------------------------------
class TestScopeTableIntegrity(unittest.TestCase):
    def test_28_allowlist_files_exist(self):
        for f in si.SELF_IMPROVE_SCOPE_ALLOWED:
            self.assertTrue(os.path.isfile(os.path.join(AGENT, f)),
                            "白名单指向不存在的文件（名单已烂）: %s" % f)

    def test_29_allowlist_cannot_loosen_forbidden(self):
        forb = {f.replace("\\", "/").lower() for f in config.FORBIDDEN_FILES}
        overlap = [f for f in si.SELF_IMPROVE_SCOPE_ALLOWED if f.lower() in forb]
        self.assertEqual(overlap, [], "白名单无权放宽 20 禁区: %s" % overlap)

    def test_30_allow_and_alpha_disjoint(self):
        a = {x.lower() for x in si.SELF_IMPROVE_SCOPE_ALLOWED}
        b = {x.lower() for x in si.SELF_IMPROVE_SCOPE_ALPHA}
        self.assertEqual(a & b, set(), "同一文件同时允许又禁止 ⇒ 判定顺序造歧义")

    def test_31_prompt_advertises_scope(self):
        cap = {}

        def _fake(messages, **kw):
            cap.setdefault("first", messages[0]["content"])
            return "这不是 JSON"

        with mock.patch.object(llm, "chat", side_effect=_fake):
            with self.assertRaises(RuntimeError):
                si._agent_edit_via_llm("作用域探针")
        text = cap["first"]
        self.assertIn("作用域白名单", text, "白名单必须写进 prompt，否则模型白烧轮次")
        for f in si.SELF_IMPROVE_SCOPE_ALLOWED:
            self.assertIn(f, text)
        self.assertIn("nodes/strategy.py", text)
        self.assertIn("工程指标验收", text)


# ---------------------------------------------------------------------------
# S2：run() 级 A/B —— 第四道闸真的会回滚
# ---------------------------------------------------------------------------
class TestRunEngineeringGate(_TmpAgent):
    def _do_edit(self, ctx):
        with open(os.path.join(self.agent, "stats.py"), "w", encoding="utf-8") as f:
            f.write("COUNT = 2\n")
        return "原因: 测试\n改动: stats.py\n说明: 改测试文件\n错误: (无)"

    def _run(self, before, after, edit=None):
        self.edit_mock = mock.Mock(side_effect=edit or self._do_edit)
        self.probe_calls = []

        def _probe(label):
            self.probe_calls.append(label)
            return before if label == "before" else after

        state = {"cycle": 4242, "generation": 3, "population_size": 10,
                 "validated_count": 0, "tested_count": 1}
        with mock.patch.object(ceo_controls, "is_frozen", return_value=False), \
             mock.patch.object(ceo_controls, "pending_orders", return_value=[]), \
             mock.patch.object(si, "_quota_exhausted", return_value=False), \
             mock.patch.object(si, "_quota_consume", return_value=None), \
             mock.patch.object(si, "_engineering_probe_safe", side_effect=_probe), \
             mock.patch.object(si, "_agent_edit_via_llm", self.edit_mock), \
             mock.patch.object(si, "_git_commit", return_value=None), \
             mock.patch.object(notify, "t3_heal", return_value=None):
            return si.run(state, {})

    def _audit(self):
        p = os.path.join(self.evo, "self_evolution.json")
        with open(p, encoding="utf-8") as f:
            return json.load(f)

    def test_32_regression_rolls_back_bytes(self):
        after = _metrics(data={"ok": True, "missing": 10, "present": 120,
                               "expected": 130})
        ret = self._run(_metrics(), after)
        self.assertTrue(self.edit_mock.called)
        self.assertEqual(ret["changed"], [])
        self.assertIn("回滚", ret["digest"])
        self.assertIn("S2工程指标退化", ret["digest"])
        self.assertIn("数据管道缺口增加", ret["digest"])
        self.assertEqual(self.read("stats.py"), "COUNT = 1\n",
                         "回滚必须逐字节还原（不许只改台账）")
        last = self._audit()[-1]
        self.assertEqual(last["action"], "self_rollback")
        self.assertEqual(last["eng"]["before"]["data_missing"], 9)
        self.assertEqual(last["eng"]["after"]["data_missing"], 10)
        self.assertFalse(os.path.isfile(
            os.path.join(self.evo, "restart_requested.json")),
            "回滚轮不得申请重启")

    def test_33_metrics_ok_applies_change(self):
        ret = self._run(_metrics(), _metrics())
        self.assertEqual(ret["changed"], ["stats.py"])
        self.assertEqual(self.read("stats.py"), "COUNT = 2\n")
        self.assertIn("自进化改码1个文件", ret["digest"])
        self.assertTrue(os.path.isfile(
            os.path.join(self.evo, "restart_requested.json")))
        last = self._audit()[-1]
        self.assertEqual(last["action"], "self_applied")
        self.assertEqual(last["eng"]["tests_passed"], 56)

    def test_34_test_count_drop_rolls_back(self):
        after = _metrics(tests={"ok": False, "ran": 57, "passed": 56,
                                "failures": 1, "errors": 0})
        # 通过数不变（56）但用例数掉到 50 ⇒ 也必须拦（用例被"掉包"）
        after["tests"]["ran"] = 50
        ret = self._run(_metrics(), after)
        self.assertEqual(ret["changed"], [])
        self.assertIn("测试用例数减少", ret["digest"])
        self.assertEqual(self.read("stats.py"), "COUNT = 1\n")

    def test_35_zero_change_round_skips_after_probe(self):
        ret = self._run(_metrics(), _metrics(),
                        edit=lambda ctx: "模型判断无安全改进点，未改动")
        self.assertEqual(ret["changed"], [])
        self.assertEqual(self.probe_calls, ["before"],
                         "零改动轮不该再跑一遍 after 探针（白烧 CPU）")
        self.assertEqual(self.read("stats.py"), "COUNT = 1\n")

    def test_36_probe_failure_blocks_before_llm_call(self):
        bad = _metrics(probe_ok=False, probe_failures=["tests"])
        ret = self._run(bad, _metrics())
        self.assertFalse(self.edit_mock.called,
                         "基线不可用 ⇒ 连 LLM 都不该调用（fail-closed）")
        self.assertEqual(ret["changed"], [])
        self.assertIn("fail-closed", ret["digest"])
        self.assertEqual(self.read("stats.py"), "COUNT = 1\n")
        self.assertEqual(self._audit()[-1]["action"], "self_noop")

    def test_37_writable_failure_rolls_back(self):
        after = _metrics(writable={"ok": False, "why": "read-only fs"})
        ret = self._run(_metrics(), after)
        self.assertEqual(ret["changed"], [])
        self.assertIn("dry-run 落盘失败", ret["digest"])

    def test_38_operator_authorized_forbidden_change_not_rolled_back(self):
        """D-064 误伤防线：本轮唯一变动是 operator **授权内**改的禁区文件时，

        既没有"自愈改动"可验收（不该再跑 after 探针），也**不得**被 S1/S2 回滚
        —— 否则第四道闸会变成一个误伤合法改动的第二类缺陷（旧实现的 S2 空白
        处正是这类误伤最容易长出来的地方）。
        """

        def _edit_forbidden(ctx):
            with open(os.path.join(self.agent, "config.py"), "w",
                      encoding="utf-8") as f:
                f.write("VALUE = 2\n")
            return "原因: operator 授权改动\n改动: config.py\n说明: x\n错误: (无)"

        with mock.patch.object(guard, "authorized_now", return_value=True):
            ret = self._run(_metrics(), _metrics(), edit=_edit_forbidden)
        self.assertEqual(self.probe_calls, ["before"],
                         "没有自愈改动 ⇒ 不该跑 after 探针")
        self.assertEqual(ret["changed"], ["config.py"])
        self.assertEqual(self.read("config.py"), "VALUE = 2\n",
                         "授权内禁区改动不得被 S1/S2 回滚（禁止误伤）")


if __name__ == "__main__":
    unittest.main()
