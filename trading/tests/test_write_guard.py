# -*- coding: utf-8 -*-
"""D-064 写码边界守卫测试（禁区语义的正确表达）。

禁区 `FORBIDDEN_FILES` 是**自愈层的自治边界**，不是"所有人都不许碰"。
本测试把该语义钉死，并对抗性验证三条不变式：

  1. 自愈层对禁区**绝对无权**（无任何豁免路径、任何路径写法都绕不过）
  2. operator 放行**绑定授权时刻的文件 md5** —— 文件再变则授权立即失效
  3. 允许与拒绝都留痕（审计面有界环形，可被观测面引用）

**隔离纪律**：守卫每次裁决都写审计面。测试在 `setUp` 里把三个台账路径全部
重定向到临时目录，`tearDown` 还原 —— 否则会污染 C 类运行区并触发
`test_zz_zero_write_check` 的零写总闸（实测首版未隔离即全量套件红）。
被测禁区文件本身**逐字节还原**，绝不留下改动。
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import config  # noqa: E402


class TestWriteGuard(unittest.TestCase):
    """D-064：guard 模块的三条不变式。"""

    def setUp(self):
        import guard
        self.guard = guard
        self.forb = list(config.FORBIDDEN_FILES)
        self.assertTrue(self.forb, "禁区清单不应为空")
        self.target = self.forb[0]
        self._tmp = tempfile.mkdtemp(prefix="d064_guard_")
        self._orig = (guard.AUTHZ_FILE, guard.AUDIT_FILE, guard.PROPOSAL_FILE)
        guard.AUTHZ_FILE = os.path.join(self._tmp, "operator_authz.json")
        guard.AUDIT_FILE = os.path.join(self._tmp, "write_guard_audit.json")
        guard.PROPOSAL_FILE = os.path.join(self._tmp, "zone_proposals.json")

    def tearDown(self):
        g = self.guard
        g.AUTHZ_FILE, g.AUDIT_FILE, g.PROPOSAL_FILE = self._orig
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _read_target(self):
        with open(os.path.join(AGENT, self.target), "rb") as f:
            return f.read()

    def _restore_target(self, blob):
        with open(os.path.join(AGENT, self.target), "wb") as f:
            f.write(blob)

    # ---------------- 不变式 1：自愈层绝对无权 ----------------
    def test_selfheal_denied_on_every_forbidden_file(self):
        """自愈层对**全部**禁区文件一律拒绝。"""
        for f in self.forb:
            with self.assertRaises(self.guard.WriteDenied,
                                   msg="自愈层竟被放行改禁区 %s" % f):
                self.guard.assert_selfheal_write_allowed(f)

    def test_selfheal_denied_via_path_aliases(self):
        """对抗性：各种路径写法都不得绕过禁区判定。

        本组用例在 D-064 抓出**三处**真实判定缺陷：
          · `OCEXEC.PY`（大小写变体）—— `resolve()` 曾用大小写敏感的
            `endswith(".py")`，在 Windows 上可绕过；
          · `/ocexec.py`（根相对路径）—— 未剥离即被越界检查误判，
            导致 `is_forbidden` 口径与主闸门不一致；
          · **绝对路径**（`/home/.../agent/ocexec.py`）—— **生产 Linux 实测抓到**：
            早前对所有输入无条件 `lstrip("/")`，把绝对路径拼成
            `agent/home/.../ocexec.py` 假嵌套路径。虽仍 fail-closed（因"不存在"被拒），
            但**拒绝理由错误** ⇒ 审计面把禁区命中记成"越界/不存在"，同样属失真。
            修法：绝对路径与根相对路径按**候选集**求解（两平台 isabs 语义不同，
            无法用 isabs 区分，见 guard.resolve 注释）。

        **平台语义差异（刻意如此，不是缺陷）**：`os.path.normcase` 在 POSIX 上是恒等
        （不转小写），因为 Linux 文件系统**大小写敏感**——`OCEXEC.PY` 在 Linux 上本就
        不存在，守卫以「不存在」拒它是**正确**行为。故：
          · 所有别名在**所有平台**都必须被**拒绝**（fail-closed）；
          · `is_forbidden` 只对大小写无关的别名断言为 True。
        """
        g = self.guard
        rel = self.target.replace(os.sep, "/")
        caseless = [
            "./" + rel,
            os.path.join(".", rel),
            "/" + rel,
            "\\" + rel,
            os.path.join(AGENT, rel),          # 真绝对路径
            os.path.join(AGENT, rel).replace("\\", "/"),
        ]
        cased = [rel.upper(), os.path.basename(rel).upper()]

        for a in caseless:
            with self.assertRaises(g.WriteDenied,
                                   msg="路径别名绕过了禁区: %r -> %s" % (a, self.target)):
                g.assert_selfheal_write_allowed(a)
            self.assertTrue(g.is_forbidden(a),
                            "is_forbidden 未识别别名: %r" % a)
        for a in cased:
            with self.assertRaises(g.WriteDenied,
                                   msg="大小写变体绕过了禁区: %r" % a):
                g.assert_selfheal_write_allowed(a)
            if os.path.normcase("A") != "a":
                continue  # 大小写敏感平台：该名字本就不存在，is_forbidden=False 正确
            self.assertTrue(g.is_forbidden(a),
                            "大小写不敏感平台上 is_forbidden 未识别: %r" % a)


    def test_selfheal_allowlist_untouched(self):
        """反控：守卫不得把非禁区文件也拒掉（否则自愈层会被整体瘫痪）。"""
        names = {os.path.basename(x) for x in self.forb}
        for f in ("stats.py", "notify.py", "token_usage.py", "guard.py"):
            if f in names or not os.path.isfile(os.path.join(AGENT, f)):
                continue
            self.assertEqual(self.guard.assert_selfheal_write_allowed(f), f)

    def test_traversal_outside_agent_rejected(self):
        """越界（逃出 agent/）必须拒绝。"""
        for bad in ("../config.py", "../../etc/passwd.py", "/etc/hosts.py",
                    "subdir/../../outside.py", "nodes/../../escape.py"):
            with self.assertRaises(self.guard.WriteDenied,
                                   msg="越界路径未被拒: %s" % bad):
                self.guard.assert_selfheal_write_allowed(bad)

    def test_non_python_rejected(self):
        """非 .py 一律拒绝（守卫只管代码文件，不放开数据/台账）。"""
        with self.assertRaises(self.guard.WriteDenied):
            self.guard.assert_selfheal_write_allowed("state/state.json")

    # ---------------- 不变式 2：授权绑定文件状态 ----------------
    def test_operator_denied_without_authorization(self):
        """无授权时 operator 也不得改禁区（授权必须显式）。"""
        with self.assertRaises(self.guard.WriteDenied):
            self.guard.assert_operator_write_allowed(self.target)
        self.assertFalse(self.guard.authorized_now(self.target))

    def test_grant_binds_md5_and_detects_drift(self):
        """授权只对**授权时刻的文件状态**有效；文件一变，授权立即失效。"""
        g = self.guard
        blob = self._read_target()
        try:
            cur = g.md5_of(self.target)
            self.assertIsNotNone(cur)
            ent = g.grant([self.target], by="tester", reason="D-064 单测",
                          ticket="T-1", ttl_hours=1)
            self.assertIn(self.target, ent["expect_md5"])
            self.assertTrue(g.authorized_now(self.target), "有效授权应放行")

            with open(os.path.join(AGENT, self.target), "ab") as f:
                f.write(b"\n# drift\n")
            self.assertFalse(
                g.authorized_now(self.target),
                "授权绑定状态失效后必须拒绝（防长期私改窗口）")
            with self.assertRaises(g.WriteDenied):
                g.assert_operator_write_allowed(self.target)
        finally:
            self._restore_target(blob)

    def test_expired_grant_denied(self):
        """过期授权必须拒绝（短时效是防私改窗口的配套）。"""
        g = self.guard
        blob = self._read_target()
        try:
            g.grant([self.target], by="tester", reason="expired",
                    ticket="T-2", ttl_hours=1)
            with open(g.AUTHZ_FILE, encoding="utf-8") as fh:
                d = json.load(fh)
            d["entries"][-1]["expires_at"] = "2000-01-01 00:00:00"
            with open(g.AUTHZ_FILE, "w", encoding="utf-8") as fh:
                json.dump(d, fh)
            self.assertFalse(g.authorized_now(self.target), "过期授权必须拒绝")
        finally:
            self._restore_target(blob)

    def test_grant_scope_is_exact(self):
        """授权只覆盖登记范围内的文件，不得扩散到其他禁区文件。"""
        g = self.guard
        others = [f for f in self.forb if f != self.target]
        if not others:
            self.skipTest("禁区清单不足两项")
        g.grant([self.target], by="tester", reason="scope", ticket="T-4")
        self.assertFalse(g.authorized_now(others[0]),
                         "授权不得扩散到未登记的禁区文件")

    # ---------------- 不变式 3：审计面 ----------------
    def test_audit_records_both_decisions(self):
        """允许与拒绝都必须留痕（否则"排除不可见"会退化成静默失效）。"""
        g = self.guard
        with self.assertRaises(g.WriteDenied):
            g.assert_selfheal_write_allowed(self.target)
        g.grant([self.target], by="tester", reason="audit", ticket="T-3")
        g.assert_operator_write_allowed(self.target)
        rows = g.audit_entries(10)
        self.assertTrue(rows, "审计面为空")
        decisions = {r["decision"] for r in rows}
        for want in ("deny", "allow", "grant"):
            self.assertIn(want, decisions, "%s 未留痕" % want)
        for r in rows:
            self.assertTrue(r.get("reason"), "审计条目缺原因：%r" % r)
            self.assertTrue(r.get("actor"), "审计条目缺 actor：%r" % r)

    def test_zone_proposal_channel_exists(self):
        """自愈层必须有"提议但不改"的出口（否则禁区诉求会静默消失）。"""
        g = self.guard
        row = g.record_zone_proposal(self.target, "想改门禁常量", cycle=1)
        self.assertEqual(row["status"], "pending")
        self.assertTrue(any(p["file"] == self.target
                            for p in g.zone_proposals("pending")))
        self.assertFalse(g.authorized_now(self.target),
                         "提案不等于授权，不得放行禁区写入")

    def test_audit_ring_is_bounded(self):
        """审计面必须有界（否则它自己会变成新的膨胀源）。"""
        g = self.guard
        self.assertGreater(g.AUDIT_MAX, 0)
        for i in range(g.AUDIT_MAX + 30):
            g._audit("deny", "x%d.py" % i, "test", "填充")
        self.assertLessEqual(len(g.audit_entries(g.AUDIT_MAX * 2)), g.AUDIT_MAX)

    # ---------------- 单一真源 ----------------
    def test_selfimprove_uses_guard_not_own_copies(self):
        """self_improve 的**写码路径**不得再自带第二份禁区判据（防再次漂移）。

        作用域说明：`_tool_ls` 仍有一份 `startswith(root+sep)` 的**目录列举**
        包含检查，那是不同职责（列目录 vs 写文件），不算重复判据，
        故只在 `_safe_abs` / `_apply_edits` 两个函数体内断言。
        """
        import re
        p = os.path.join(AGENT, "nodes", "self_improve.py")
        with open(p, encoding="utf-8", errors="ignore") as f:
            code = f.read()
        self.assertIn("assert_selfheal_write_allowed", code,
                      "self_improve 应委托 guard")
        self.assertIn("record_zone_proposal", code,
                      "self_improve 应在禁区被拒时登记提案")
        self.assertIn("authorized_now", code,
                      "self_improve 写后校验应区分授权内改动（防误伤回滚）")
        for fn in ("_safe_abs", "_apply_edits"):
            m = re.search(r"^def %s\(.*?(?=^def |\Z)" % fn, code, re.S | re.M)
            self.assertIsNotNone(m, "未找到函数 %s" % fn)
            body = m.group(0)
            self.assertNotIn("startswith(root + os.sep)", body,
                             "%s 复活了第二份路径越界判据（应委托 guard）" % fn)
            self.assertNotIn("normpath(relpath", body,
                             "%s 复活了第二份禁区比对（应委托 guard）" % fn)
            self.assertNotIn("FORBIDDEN_FILES", body,
                             "%s 直接比对禁区清单（应委托 guard）" % fn)

    def test_stats_surfaces_change_governance(self):
        """观测面必须能看到改码治理（谁改了禁区、何时、依据）。"""
        import stats
        gov = stats.change_governance()
        self.assertTrue(gov["available"], "改码治理面不可用（guard 导入失败？）")
        for k in ("guard", "recent_decisions", "pending_zone_proposals"):
            self.assertIn(k, gov)
        snap_keys = stats.collect({"cycle": 1, "structure_reject": {}})
        self.assertIn("change_governance", snap_keys,
                      "stats.collect 未携带改码治理面 ⇒ 日报看不到授权/提案")


if __name__ == "__main__":
    unittest.main()
