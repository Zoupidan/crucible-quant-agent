# -*- coding: utf-8 -*-
"""仪器清单棘轮：**验收仪器在核心组件变更后必须重新验收**。

## 这条纪律解决的是什么（本项目真实教训）

本项目反复出现「**仪器静默失效**」——验证工具不再有效却无人察觉，而它给出的
（尤其是否决性的）结论会被当成事实：

| 实例 | 后果 |
|---|---|
| `positive_control` 写于 F1 之前 | 标定假设"每次注入恰 1 笔"在 F1 后失效（实测 2.05 笔/注入），**无人察觉**；随后它给出「管线过度门禁或已坏死」的**假阳**结论，把我引向"调门禁"的投降方向 |
| `factor_eval` 是孤儿 | 产物永不刷新 ⇒ 搜索面退化成"846 个因子均匀抽样、仅 5 个有评估" |
| `canary` / `audit_lookahead` | 可信度工具，**从未运行**（本轮实测 canary 灵敏度/特异度均 100% —— 它一直是好的，只是没人跑） |

**⇒ 本测试是棘轮**：
  · 任何仪器只要**依赖指纹变了**（即它检验的核心组件被改过）⇒ 必须重新验收，
    否则 `state == "STALE"` ⇒ 测试失败并指名道姓说明"什么变了"；
  · 已知从未验收的仪器必须**显式登记**在 `KNOWN_UNVERIFIED` 里并附处置计划，
    新增未验收仪器一律失败（不允许悄悄多出一个没验过的"把关者"）。

纯标准库；指纹基于文件内容哈希，故**跨环境结果一致**（同一份代码必然同指纹）。
"""
import json
import os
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

import instrument_registry as ir  # noqa: E402

# 已知尚未验收的仪器（**必须逐项附处置计划**，不允许无理由新增）。
# 出现在这里不是"通过"，而是"已知技术债 + 已排期"。
#
# 2026-09-12：`audit_lookahead` 已验收并移出本表 —— 此前记它"无 __main__、从未运行"
# 是**误判**：它是模块级可执行脚本（审计在模块顶层），`python3 agent/audit_lookahead.py`
# 可正常运行；实测 **13 项全部通过**（含 T9a/T9b 对 853 个插件因子的前视扫描），
# 并已以子进程方式接入每日审计。
# ⇒ 本表现为**空**：全部登记仪器均已验收且依赖未变。
KNOWN_UNVERIFIED = {}


class TestNoStaleInstruments(unittest.TestCase):
    """★ 棘轮核心：核心组件改过之后，仪器必须重新验收。"""

    @classmethod
    def setUpClass(cls):
        # 用**临时**验收记录，避免依赖运行态文件（保持跨环境一致）
        cls._tmp = tempfile.TemporaryDirectory(prefix="ir_iso_")
        cls._orig = ir.ACCEPTED_PATH
        ir.ACCEPTED_PATH = Path(cls._tmp.name) / "accepted.json"
        # 先对全部仪器做一次"基线验收"，再逐一制造变更来验证 STALE 能被检出
        for nm in ir.INSTRUMENTS:
            ir.accept(nm, note="baseline", base=Path(ROOT))

    @classmethod
    def tearDownClass(cls):
        ir.ACCEPTED_PATH = cls._orig
        cls._tmp.cleanup()

    def test_all_instruments_have_declared_dependencies(self):
        """没有依赖声明的仪器等于无法判失效 —— 不允许登记。"""
        for nm, spec in ir.INSTRUMENTS.items():
            self.assertTrue(spec.get("deps"), "%s 未声明依赖文件" % nm)
            self.assertTrue(spec.get("verifies"), "%s 未声明它验证什么" % nm)

    def test_fingerprint_detects_dependency_change(self):
        """★ 核心能力：依赖文件内容一变，指纹必须变（否则棘轮形同虚设）。"""
        for nm in ("positive_control", "canary"):
            deps = ir.INSTRUMENTS[nm]["deps"]
            with tempfile.TemporaryDirectory(prefix="ir_fake_") as td:
                base = Path(td)
                for rel in deps:
                    p = base / rel
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text("v1", encoding="utf-8")
                fp1 = ir.fingerprint(nm, base)
                # 模拟"核心组件被修改"
                target = base / deps[0]
                target.write_text("v2-changed", encoding="utf-8")
                fp2 = ir.fingerprint(nm, base)
                self.assertNotEqual(fp1, fp2,
                                    "%s 的依赖变了但指纹没变 —— 棘轮失效" % nm)

    def test_missing_dependency_is_visible(self):
        """依赖文件缺失必须体现为指纹变化（不能静默忽略）。"""
        nm = "positive_control"
        deps = ir.INSTRUMENTS[nm]["deps"]
        with tempfile.TemporaryDirectory(prefix="ir_miss_") as td:
            base = Path(td)
            for rel in deps:
                p = base / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("v1", encoding="utf-8")
            fp_all = ir.fingerprint(nm, base)
            (base / deps[0]).unlink()
            self.assertNotEqual(fp_all, ir.fingerprint(nm, base))

    def test_status_transitions(self):
        """VERIFIED → (依赖变更) → STALE → (重新验收) → VERIFIED。"""
        nm = "combo_structure"
        with tempfile.TemporaryDirectory(prefix="ir_tr_") as td:
            base = Path(td)
            for rel in ir.INSTRUMENTS[nm]["deps"]:
                p = base / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("v1", encoding="utf-8")
            self.assertTrue(ir.accept(nm, note="t", base=base))
            self.assertEqual(ir.status(nm, base)[0]["state"], "VERIFIED")
            (base / ir.INSTRUMENTS[nm]["deps"][0]).write_text("v2", encoding="utf-8")
            st = ir.status(nm, base)[0]
            self.assertEqual(st["state"], "STALE")
            self.assertEqual(st["changed_deps"],
                             [ir.INSTRUMENTS[nm]["deps"][0]])
            ir.accept(nm, note="re-validated", base=base)
            self.assertEqual(ir.status(nm, base)[0]["state"], "VERIFIED")

    def _seeded_runtime(self, corrupt=False):
        """自造运行态（hermetic，2026-09-18）：temp base 写全部 deps + 逐仪器验收。

        2026-09-18 清理后本地无 evolution/ 运行态目录（C 类不镜像，AGENTS §5），
        真实 ACCEPTED_PATH 必缺失 ⇒ 全仪器 UNVERIFIED 恒红；改自造前置、自清理。
        语义不变，且**禁 skipIf**（验收方回信 #17 裁定）。
        """
        td = tempfile.TemporaryDirectory(prefix="ir_rt_")
        self.addCleanup(td.cleanup)
        base = Path(td.name)
        for nm, spec in ir.INSTRUMENTS.items():
            for rel in spec["deps"]:
                p = base / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("seed-v1", encoding="utf-8")
        orig = ir.ACCEPTED_PATH
        ir.ACCEPTED_PATH = base / "accepted.json"
        self.addCleanup(lambda: setattr(ir, "ACCEPTED_PATH", orig))
        for nm in ir.INSTRUMENTS:
            self.assertTrue(ir.accept(nm, note="seed", base=base),
                            "%s 基线验收失败" % nm)
        return base

    def _rows(self, base):
        """在自造运行态上取状态（替代旧 _real_rows）。"""
        return ir.status(base=base)

    def test_unverified_allowlist_is_honest(self):
        """运行态里未被验收的仪器必须已在 KNOWN_UNVERIFIED 中登记。"""
        base = self._seeded_runtime()
        unv = [r["name"] for r in self._rows(base) if r["state"] == "UNVERIFIED"]
        unknown = sorted(set(unv) - set(KNOWN_UNVERIFIED))
        self.assertEqual(
            unknown, [],
            "出现未登记、也未验收的仪器：%s\n"
            "  处置二选一：① 实际跑一遍并 --accept；"
            "② 登记进 KNOWN_UNVERIFIED 并附处置计划。" % unknown)

    def test_known_unverified_entries_are_still_unverified_or_prompt_removal(self):
        """已验收的仪器应从 KNOWN_UNVERIFIED 移除 —— 保持清单诚实。"""
        base = self._seeded_runtime()
        unv = {r["name"] for r in self._rows(base) if r["state"] == "UNVERIFIED"}
        resolved = sorted(set(KNOWN_UNVERIFIED) - unv)
        self.assertEqual(
            resolved, [],
            "下列仪器已不再是 UNVERIFIED，请从 KNOWN_UNVERIFIED 移除：%s\n"
            "  （这不是缺陷，是改善；清单必须反映现状）" % resolved)

    def test_stale_instruments_are_reported(self):
        """运行态里不得存在 STALE（存在即说明核心改过而仪器没重新验收）。"""
        base = self._seeded_runtime()
        stale = [r for r in self._rows(base) if r["state"] == "STALE"]
        detail = "\n".join(
            "    · %s 自上次验收已变更: %s" % (r["name"], ", ".join(r["changed_deps"]))
            for r in stale)
        self.assertEqual(
            stale, [],
            "存在 %d 个 STALE 仪器 —— 其依赖的核心组件已改动，"
            "既往结论需重新确认后才能引用：\n%s\n"
            "  确认无误后执行：python3 agent/instrument_registry.py --accept <name>"
            % (len(stale), detail))

    def test_fingerprint_mismatch_is_detected(self):
        """★ 负控（2026-09-18，验收方回信 #19 要求）：指纹错位必须被判 STALE。

        它能拒绝什么：防止上一条 STALE 检查退化成"全验收恒绿"的自证 ——
        本条证明：只要任一依赖文件内容与验收记录错位，该仪器**必然**被
        判 STALE 且点名变更文件；UNVERIFIED（记录缺失）同理可检出。
        """
        base = self._seeded_runtime()
        # ① 指纹错位：改一个 dep 的内容 ⇒ 该仪器必须 STALE
        nm = next(iter(ir.INSTRUMENTS))
        dep0 = ir.INSTRUMENTS[nm]["deps"][0]
        (base / dep0).write_text("seed-v2-tampered", encoding="utf-8")
        rows = {r["name"]: r for r in self._rows(base)}
        self.assertEqual(rows[nm]["state"], "STALE",
                         "依赖内容与验收记录错位，必须判 STALE（棘轮失效则本负控红）")
        self.assertEqual(rows[nm]["changed_deps"], [dep0],
                         "STALE 必须点名错位的依赖文件")
        # ② 记录缺失：删掉验收文件 ⇒ 该仪器必须 UNVERIFIED
        ir.ACCEPTED_PATH.unlink()
        rows2 = {r["name"]: r for r in self._rows(base)}
        self.assertEqual(rows2[nm]["state"], "UNVERIFIED",
                         "验收记录缺失必须判 UNVERIFIED，不许静默当作已验收")


if __name__ == "__main__":
    unittest.main()
