# -*- coding: utf-8 -*-
"""机械纪律：**不得再新增孤儿模块**（架构审查 P0-① 的根因修复）。

## 这条纪律解决的是什么

本项目反复出现同一模式 —— **模块被造出来、单测通过、但没有任何生产路径调用它**：

| 实例 | 事实 |
|---|---|
| `nodes/message.py` 的 critic/debate/reflection | `DEFAULT_NEXT` 有这三跳，但 `NODES` 未注册、无节点返回它们；全仓**零个模块 import message** |
| 交付白名单 8 个模板 | 全部不可达（地基审计 F-A） |
| `positive_control.py`（标注"架构审计 **P0**"） | 23.7 KB，**连测试都没有**，零引用 |
| `factor_eval.py` | 26.2 KB，**没有任何 `main`/`__main__`**（连手动跑都不可能），产物 `evolution/factor_eval.json` 永不刷新 ⇒ 直接造成"846 个因子均匀抽样、仅 5 个有评估"（遗留 D3） |
| `canary.py` / `audit_lookahead.py` | 只被 D-006 白名单测试提到，无生产调用者 |

**根因是流程性的**：交付验收只检查"模块存在且测试通过"，不检查"是否被生产路径调用"。
一个模块可以通过全部测试、在目录里看起来很完整，却对系统毫无贡献 ——
而它的存在还会让审计者误以为该能力已被覆盖（`positive_control` 是最典型的例子）。

## 本测试的形态：棘轮（ratchet），不是一刀切

现存 8 个孤儿是**已知技术债**，需要逐个决策（接线 / 删除 / 明确降级为工具），
不能靠一条测试假装它们不存在。故本测试：

  · 断言**孤儿集合不增长**（新增即失败，并打印新增项）；
  · 已登记在 `BASELINE` 里的历史孤儿允许存在，但**必须附处置计划**；
  · 若某个孤儿被接线/删除（即从结果中消失），也**不失败** —— 那是改善，
    但测试会提示把它从 BASELINE 移除，保持清单诚实。

纯标准库；扫描口径见 `scripts/arch_orphan_scan.py`。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
for p in (SCRIPTS, os.path.join(ROOT, "agent"), os.path.join(ROOT, "agent", "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import arch_orphan_scan as scan  # noqa: E402

# 已登记的孤儿（架构审查 2026-09-12 §5-P0①）。
# 每项都必须有处置计划；**不允许无理由新增**。
# 已解决者必须从此表移除（由 test_baseline_entries_still_orphan_or_prompt_removal 强制）。
BASELINE = {
    # 模块名: (字节数量级, 处置计划)
    # ── 已解决（2026-09-12 第 8 轮）───────────────────────────────────────────
    # factor_eval: 26KB —— **已接线**。补 `main()`/`__main__`（旧版连手动跑都不可能）
    #   + 选择器 `build_active_report()` 输出与读者契约一致的 `active_factors`
    #   + `deploy/factor-eval-refresh.{service,timer}` 每日刷新
    #   + 并修正消费端 `strategy._candidate_factor_pool()`：活跃因子成为**准入闸门**。
    # ── 已解决（2026-09-13 D-2 清零轮，全部移出 BASELINE）────────────────────
    # canary:          **已接线** audit 节点每日金丝雀自检（nodes/audit._canary_check）。
    # audit_lookahead: **已接线**（此前即由 audit 节点以子进程运行，扫描器"仅认 import"
    #                   收紧后漏判；已在扫描器 INSTRUMENTS 豁免登记）。
    # positive_control: **保留为验收仪器**（instrument_registry --accept 流程），
    #                   扫描器 INSTRUMENTS 豁免登记。
    # message / stress_test_validated / factor_health_audit /
    # lead_lag_econometrics / cross_market_features / stdlib_math:
    #                   **已归档** `trading/_archive_orphans_20260913/`（真死代码，
    #                   全仓零生产 import；stdlib_math 唯一用户即被归档的两个研究模块）。
}

EXPECTED_MAX_TOTAL_BYTES = 8 * 1024   # 2026-09-13 孤儿清零；留少量登记噪声余量


class TestNoNewOrphanModules(unittest.TestCase):
    """★ 棘轮：孤儿模块集合与体积都不得增长。"""

    @classmethod
    def setUpClass(cls):
        cls.orphans = scan.find_orphans()
        cls.names = {o["module"] for o in cls.orphans}
        cls.total = sum(o["bytes"] for o in cls.orphans)

    def test_no_unregistered_new_orphan(self):
        """新出现的孤儿必须立刻暴露 —— 这是本纪律的全部要点。"""
        new = sorted(self.names - set(BASELINE))
        if new:
            detail = []
            for o in self.orphans:
                if o["module"] in new:
                    detail.append("    · %-28s %7d B  仅测试引用=%s"
                                  % (o["module"], o["bytes"],
                                     ",".join(o["only_tests"]) or "无"))
            self.fail(
                "发现未登记的新孤儿模块 %d 个（生产路径零引用）——\n%s\n"
                "  处置三选一：①接线到生产路径；②删除；③登记进 "
                "tests/test_no_new_orphan_modules.py::BASELINE 并说明理由。\n"
                "  注意：仅在 tests/ 里引用**不算**接线（测试证明它能跑，不证明它被用）。"
                % (len(new), "\n".join(detail)))

    def test_baseline_entries_still_orphan_or_prompt_removal(self):
        """已接线/已删除的模块应从 BASELINE 移除 —— 保持清单诚实。"""
        resolved = sorted(set(BASELINE) - self.names)
        if resolved:
            self.fail(
                "下列模块已不再是孤儿（已接线或已删除），请从 BASELINE 移除：%s\n"
                "  （这不是缺陷，是改善；清单必须反映现状，否则棘轮会被稀释成噪声）"
                % ", ".join(resolved))

    def test_total_orphan_budget(self):
        """总体积也要有上限 —— 防止"数量不变但每个都变大"的绕行。"""
        self.assertLessEqual(
            self.total, EXPECTED_MAX_TOTAL_BYTES,
            "孤儿模块总体积 %.0f KB 超预算 %.0f KB"
            % (self.total / 1024, EXPECTED_MAX_TOTAL_BYTES / 1024))


class TestEntryPointAllowlistDiscipline(unittest.TestCase):
    """入口点白名单必须有理由、且**变更必须显式** —— 否则它就成了掩盖孤儿的后门。

    ⚠️ **被替换掉的写法（记录以免重犯）**：初版我写了
    `test_entry_points_are_actually_used_as_entrypoints`，去扫**仓库父目录**的
    `deploy/`、`docs/` 里是否出现这些名字。结果**本地绿、线上红** ——
    因为线上 `/home/ubuntu/docs` 不存在，haystack 为空。
    这是**环境依赖型测试**，正是我在 F-I 里明令禁止的反模式（测试不得依赖
    因机器而异的目录/数据）。改为下面的做法：
      ① 白名单**冻结副本**：任何增删都要同步改测试 → 动作在 diff 里显式暴露；
      ② 只断言文件存在（纯仓库内属性，两镜像一致）；
      ③ 白名单每项必须有非空理由。
    这样既保住了"防塞后门"的目的，又完全不依赖环境。
    """

    # 入口点白名单的冻结副本。任何对 scan.ENTRY_POINTS 的增删都必须同步改这里，
    # 于是"往白名单里塞一个死模块"这个动作无法悄悄发生。
    FROZEN_ENTRY_POINTS = {
        "main", "webui",
        "prefetch", "ocserver", "ocexec",
    }

    def test_allowlist_is_frozen_and_reviewed(self):
        self.assertEqual(
            set(scan.ENTRY_POINTS), self.FROZEN_ENTRY_POINTS,
            "入口点白名单发生变更 —— 这是**需要人工复核**的动作（它可能被用来掩盖孤儿）。"
            "确认每个新增项都真的是入口/服务/工具、且不在生产 import 链中后，"
            "再同步更新 FROZEN_ENTRY_POINTS。")

    def test_every_entry_point_has_a_reason(self):
        for name, reason in scan.ENTRY_POINTS.items():
            self.assertTrue(reason and len(reason) >= 8,
                            "入口点 %s 缺少说明理由" % name)

    def test_entry_point_files_exist(self):
        """白名单每一项都必须对应真实文件（防止白名单挡住一个已删除的名字）。"""
        agent = os.path.join(ROOT, "agent")
        for name in scan.ENTRY_POINTS:
            self.assertTrue(os.path.exists(os.path.join(agent, name + ".py")),
                            "入口点 %s 声称存在但文件缺失" % name)


if __name__ == "__main__":
    unittest.main()
