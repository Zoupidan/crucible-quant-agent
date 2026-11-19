# -*- coding: utf-8 -*-
"""factor_eval 接线回归：让评估真正成为**准入闸门**（架构审查 P0-① / 遗留 D3）。

## 这个文件守的是什么（三层，缺一层都不成立）

**第 1 层：生产者与读者 schema 必须兼容。**
实测过的事实：`factor_eval.evaluate_factor_pool()` 的输出键是
`discrete_factors`/`continuous_factors`/`*_correlation`，而读者
`strategy._candidate_factor_pool()` 要的是 `active_factors` —— **交集只有 `symbol`**。
生产者全仓零调用者，于是 `evolution/factor_eval.json` 永不刷新，
"活跃因子"从来就不存在。

**第 2 层：生产者必须真的能被跑起来。**
旧 `factor_eval.py` **没有任何 `main`/`__main__`**，连手动执行都不可能。

**第 3 层（最容易被漏掉、也是我一度搞错的一层）：排序必须对消费端有效。**
即使前两层都修好，只要 `_candidate_factor_pool()` 仍把**全量 848 个注册因子**
无条件追加进池，而生成器用 `rng.sample(pool, k)` **均匀随机抽样**，
那么 IC 排序**毫无意义** —— 评估被完全旁路。
本文件第 3 组用例专门锁死这一点：活跃因子非空时，池必须**被它约束**。

纯标准库；不依赖真实行情（全部用合成数据），故跨环境结果一致。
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

import factor_eval as fe            # noqa: E402
import nodes.strategy as strategy   # noqa: E402


def _alt_rows(n=400, up=1.05, base=1.0):
    """交替上下的合成行情：closes = base, base*up, base, base*up, ..."""
    rows = []
    for i in range(n):
        c = base * up if i % 2 == 0 else base
        rows.append({"ts": i, "open": c, "high": c, "low": c, "close": c, "volume": 1.0})
    return rows


class TestSignalIcSign(unittest.TestCase):
    """★ IC 的符号必须正确 —— 否则筛选会把反预测因子当成好因子。"""

    def test_in_phase_signal_has_positive_ic(self):
        rows = _alt_rows(400)
        # 与 1-bar 前向收益同相：fwd[i] = closes[i+1]/closes[i]-1
        sig = [1 if float(rows[min(i + 1, len(rows) - 1)]["close"]) / float(rows[i]["close"]) - 1 > 0
               else -1 for i in range(len(rows))]
        out = fe.signal_ic_ir(sig, rows)
        self.assertGreater(out["ic"], 0.5, "同相信号的 IC 应显著为正：%s" % out)
        self.assertGreater(out["ic_chunks"], 0)

    def test_out_of_phase_signal_has_negative_ic(self):
        rows = _alt_rows(400)
        sig = [-1 if float(rows[min(i + 1, len(rows) - 1)]["close"]) / float(rows[i]["close"]) - 1 > 0
               else 1 for i in range(len(rows))]
        out = fe.signal_ic_ir(sig, rows)
        self.assertLess(out["ic"], -0.5, "反相信号的 IC 应显著为负：%s" % out)

    def test_constant_signal_yields_zero_and_no_crash(self):
        rows = _alt_rows(400)
        out = fe.signal_ic_ir([1] * len(rows), rows)
        self.assertEqual(out["ic"], 0.0)
        self.assertEqual(out["ic_chunks"], 0)

    def test_short_input_is_safe(self):
        rows = _alt_rows(10)
        out = fe.signal_ic_ir([1, 0] * 5, rows)
        self.assertEqual(out["ic_chunks"], 0)


class TestSelectActiveFactors(unittest.TestCase):
    """IC 门限 + 上限截断 + 冗余剔除。"""

    def _evals(self, pairs):
        return [{"factor": "%s@15m" % n, "tf": "15m", "ok": True, "ic": ic,
                 "ir": 0.5, "turnover": 0.1, "spread": 0.001, "win_rate": 0.5,
                 "active_rate": 0.2, "n_bars": 5000} for n, ic in pairs]

    def test_ic_threshold_filters(self):
        ev = self._evals([("good", 0.05), ("weak", 0.001), ("bad_negative", -0.04)])
        # 合成行情下相关性计算必然失败/为空 → 只剩 IC 门限与上限在起作用
        with mock.patch.object(fe, "compute_correlation_matrix",
                               side_effect=RuntimeError("no data")):
            sel = fe.select_active_factors(ev, _alt_rows(200),
                                           ic_threshold=0.005, max_active=25)
        names = [f["factor"] for f in sel["active_factors"]]
        self.assertIn("good@15m", names)
        self.assertIn("bad_negative@15m", names, "|IC| 达标即入选（负 IC 说明可反向用）")
        self.assertNotIn("weak@15m", names, "低于 IC 门限者必须被剔除")
        self.assertEqual(sel["passed_ic"], 2)

    def test_max_active_caps(self):
        ev = self._evals([("f%d" % i, 0.05 - i * 0.001) for i in range(40)])
        with mock.patch.object(fe, "compute_correlation_matrix",
                               side_effect=RuntimeError("no data")):
            sel = fe.select_active_factors(ev, _alt_rows(200), ic_threshold=0.005,
                                           max_active=7)
        self.assertLessEqual(len(sel["active_factors"]), 7)

    def test_unloadable_entries_are_ignored(self):
        ev = self._evals([("ok1", 0.05)])
        ev.append({"factor": "broken@15m", "tf": "15m", "ok": False})
        with mock.patch.object(fe, "compute_correlation_matrix",
                               side_effect=RuntimeError("no data")):
            sel = fe.select_active_factors(ev, _alt_rows(200))
        self.assertEqual([f["factor"] for f in sel["active_factors"]], ["ok1@15m"])


class TestReaderContractCompatibility(unittest.TestCase):
    """★ 第 1 层：生产者产出的 schema 必须能被读者消费（这是 D3 的直接根因）。"""

    REQUIRED_READER_KEYS = ("active_factors",)

    def _report(self):
        ev = [{"factor": "alpha101_006_v1@15m", "tf": "15m", "ok": True, "ic": 0.02,
               "ir": 0.8, "turnover": 0.17, "spread": 0.001, "win_rate": 0.5,
               "active_rate": 0.2, "n_bars": 5000},
              {"factor": "alpha101_012_v1@15m", "tf": "15m", "ok": True, "ic": 0.021,
               "ir": 0.6, "turnover": 0.67, "spread": 0.002, "win_rate": 0.52,
               "active_rate": 0.3, "n_bars": 5000}]
        with mock.patch.object(fe, "evaluate_registry_factors", return_value=ev), \
             mock.patch.object(fe, "compute_correlation_matrix",
                               side_effect=RuntimeError("no data")):
            return fe.build_active_report(_alt_rows(200), symbol="BTCUSDT", tf="15m")

    def test_report_exposes_reader_keys(self):
        rep = self._report()
        for k in self.REQUIRED_READER_KEYS:
            self.assertIn(k, rep, "读者要的键缺失：%s（这正是 D3 的根因）" % k)
        self.assertEqual(rep["active_factor_count"], len(rep["active_factors"]))
        for f in rep["active_factors"]:
            self.assertIn("factor", f, "strategy 读 entry['factor']")
            self.assertIn("name", f, "factor_health_audit 等读 entry['name']")

    def test_report_is_json_serialisable(self):
        rep = self._report()
        s = json.dumps(rep, ensure_ascii=False)
        self.assertIn("active_factors", s)


class TestPoolIsGatedBySelectionSurface(unittest.TestCase):
    """★ 第 3 层（最易漏）：活跃因子必须真的约束搜索池，而不是只影响排序。

    失败的旧形态：池 = [活跃因子…] + **全量 848 个注册因子**，而生成器
    均匀随机抽样 ⇒ 排序无效、评估被旁路（846 个均匀抽样、仅 5 个有评估）。
    """

    def _pool_with_active(self, active):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "factor_eval.json").write_text(
                json.dumps({"active_factors": active}, ensure_ascii=False),
                encoding="utf-8")
            with mock.patch.object(strategy, "D_EVOLUTION", d), \
                 mock.patch("ceo_controls.get_factor_priority", return_value=[]):
                return strategy._candidate_factor_pool()

    def test_active_surface_bounds_the_pool(self):
        active = [{"factor": "alpha101_006_v1@15m"}, {"factor": "alpha101_012_v1@15m"}]
        pool = self._pool_with_active(active)
        self.assertIn("alpha101_006_v1", pool)
        self.assertIn("alpha101_012_v1", pool)
        # 关键断言：不得再把全量注册表无条件追加进来
        self.assertLessEqual(
            len(pool), 12,
            "活跃因子已存在时，池仍被撑到 %d 个 —— 排序对 rng.sample 无效，"
            "D3 未修复" % len(pool))

    def test_empty_surface_falls_back_to_registry(self):
        """fail-open 边界：评估未跑/全部未达标时绝不饿死搜索。"""
        pool = self._pool_with_active([])
        self.assertGreater(len(pool), 50,
                           "选择面为空时必须回退到注册表，否则搜索会饿死")

    def test_missing_file_falls_back(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(strategy, "D_EVOLUTION", Path(td)), \
                 mock.patch("ceo_controls.get_factor_priority", return_value=[]):
                pool = strategy._candidate_factor_pool()
        self.assertGreater(len(pool), 50)

    def test_tf_suffix_is_stripped(self):
        """池里应当是**因子名**（不带 @tf），因为生成器用它做组合组件。"""
        pool = self._pool_with_active([{"factor": "alpha101_006_v1@15m"}])
        self.assertIn("alpha101_006_v1", pool)
        self.assertNotIn("alpha101_006_v1@15m", pool)


class TestEvaluationUniverseIsIndependent(unittest.TestCase):
    """★★ 评估的**输入空间必须独立于评估的输出** —— 否则形成自指死锁。

    失败的形态（我实际引入并复现过）：
        factor_eval.json(活跃 25) → _candidate_factor_pool()(被门控为 25)
            → factor_eval 只评估这 25 个 → factor_eval.json(仍是这 25 个)
    ⇒ 新注册因子永远进不了活跃集，**搜索面被永久冻结**。

    实测复现证据：先部署门控再触发的刷新只评估了 **12** 个因子；
    用全量宇宙的同一命令评估了 **849** 个。
    """

    def test_universe_is_not_the_gated_pool(self):
        """评估宇宙不得等于（被门控的）候选池 —— 二者必须解耦。"""
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            # 造一个"只有 2 个活跃因子"的选择面
            (d / "factor_eval.json").write_text(
                json.dumps({"active_factors": [{"factor": "alpha101_006_v1@15m"},
                                               {"factor": "alpha101_012_v1@15m"}]}),
                encoding="utf-8")
            with mock.patch.object(strategy, "D_EVOLUTION", d), \
                 mock.patch("ceo_controls.get_factor_priority", return_value=[]):
                gated = strategy._candidate_factor_pool()
            self.assertLessEqual(len(gated), 12, "前置条件：门控确实把池压小了")

        universe = fe._evaluation_universe()
        self.assertGreater(len(universe), 100,
                           "评估宇宙必须远大于被门控的池，否则刷新会自我封闭：%d"
                           % len(universe))

    def test_universe_excludes_quarantined(self):
        """宇宙必须排除 c1122 隔离因子（known_factor_names 已保证，此处锁死）。"""
        try:
            import signal_sandbox
            q = set(signal_sandbox.quarantined_names())
        except Exception:
            q = set()
        if not q:
            self.skipTest("本环境无隔离名单")
        self.assertEqual(set(fe._evaluation_universe()) & q, set(),
                         "评估宇宙里出现了被隔离的前视因子")

    def test_evaluate_uses_universe_by_default(self):
        """★ 直接断言默认输入来源：不得依赖 strategy._candidate_factor_pool。"""
        seen = {}

        def _fake_universe():
            seen["called"] = True
            return ["alpha101_006_v1"]

        with mock.patch.object(fe, "_evaluation_universe", side_effect=_fake_universe), \
             mock.patch.object(fe, "_signal_of", return_value=None):
            out = fe.evaluate_registry_factors(_alt_rows(120))
        self.assertTrue(seen.get("called"), "evaluate_registry_factors 必须走宇宙")
        self.assertEqual(len(out), 1)


class TestStructuralDedup(unittest.TestCase):
    """★ 去冗余必须用**组合层将被检验的判据**（共激活一致率），而非原始信号 Pearson。

    实测（ARCHITECTURE_REVIEW §14.5）：两类口径在 300 个因子对中**分歧 109 对（36%）**，例如
      · `squeeze_release_brk_v1 × taker_break_confirm_v2`：
        |Pearson| = 0.7096（< 0.85 ⇒ 旧判据不剔）但**一致率 1.0**、共激活 12323（完全冗余）
      · `taker_delta_reversal_v1_v1 × velocity_exhaustion_flip_v1`：
        |Pearson| = 0.6026（不剔）但**一致率 0.0**、共激活 56793（恒反向）
    这些因子进池后必然产出 E3/E4 结构性失效的组合，再被 D-045 折减到单因子档次
    —— 一个"选出来就是为了被折减"的闭环。
    """

    def _evals(self, names):
        return [{"factor": "%s@15m" % n, "tf": "15m", "ok": True,
                 "ic": 0.05 - i * 0.001, "ir": 0.5, "turnover": 0.1,
                 "spread": 0.001, "win_rate": 0.5, "active_rate": 0.2,
                 "n_bars": 400} for i, n in enumerate(names)]

    def _select(self, evals, sigs, n=400):
        """sigs: 因子名(不含@tf) -> 信号序列（各长 n）。"""
        def _fake(name, *a, **kw):
            return list(sigs.get(name))

        rows = _alt_rows(n)
        with mock.patch.object(fe, "_signal_of", side_effect=_fake), \
             mock.patch.object(fe, "compute_correlation_matrix",
                               side_effect=RuntimeError("no data")):
            return fe.select_active_factors(evals, rows, ic_threshold=0.005,
                                            max_active=25)

    def test_fully_redundant_pair_keeps_only_one(self):
        """信号完全相同（一致率 1.0）⇒ 只能留一个，且留下的是 IC 更高者。

        注：完全相同的信号 |Pearson| 也为 1.0，会**先被 Pearson 判据**剔除；
        故此处只断言**结果**（只留一个 + 留的是 IC 最高者），不苛求剔除原因的具体措辞。
        """
        sig = [1 if i % 2 == 0 else 0 for i in range(400)]
        sel = self._select(self._evals(["A", "B"]), {"A": sig, "B": sig})
        names = [f["factor"] for f in sel["active_factors"]]
        self.assertEqual(len(names), 1, "完全冗余的因子对必须只留一个：%s" % names)
        self.assertEqual(names[0], "A@15m", "应保留 IC 更高的 A")
        self.assertEqual(len(sel["dropped_redundant"]), 1)

    def test_always_conflicting_pair_keeps_only_one(self):
        """信号恒反向（一致率 0.0）⇒ 相互抵消，同样必须剔除。"""
        a = [1 if i % 2 == 0 else 0 for i in range(400)]
        b = [-1 if i % 2 == 0 else 0 for i in range(400)]
        sel = self._select(self._evals(["A", "B"]), {"A": a, "B": b})
        names = [f["factor"] for f in sel["active_factors"]]
        self.assertEqual(len(names), 1, "恒反向的因子对必须只留一个：%s" % names)
        self.assertEqual(names[0], "A@15m")
        self.assertEqual(len(sel["dropped_redundant"]), 1)

    def test_structurally_agreeing_pair_pruned_even_if_pearson_low(self):
        """★ 本改动的**核心场景**：一致率 1.0 但 Pearson 不高 ⇒ 旧判据会漏、新判据必须剔。

        构造：A 在 40 个 bar 上触发，B 在另 40 个 bar 上触发，共激活 60 个 bar
        且**全部同向**（一致率 1.0），但两者激活位置部分错开 ⇒ |Pearson| < 0.85。
        这正是线上实测那类因子对（如 squeeze_release_brk_v1 × taker_break_confirm_v2：
        |r|=0.7096 却被组合层判为完全冗余）。
        """
        a = [0] * 400
        b = [0] * 400
        for k in range(60):               # A: 60 个 bar（步长 5）⇒ 共激活 60 ≥ STRUCT_MIN_CO
            a[k * 5] = 1
            b[k * 5] = 1                   # B 与 A 在这 60 个 bar 上完全重合 ⇒ 一致率 1.0
        for i in range(300, 400):          # B 另有 100 个激活，A 全为 0 ⇒ 压低 |Pearson|
            b[i] = 1
        n = min(len(a), len(b))
        co = sum(1 for i in range(n) if a[i] != 0 and b[i] != 0)
        same = sum(1 for i in range(n) if a[i] != 0 and b[i] != 0 and a[i] == b[i])
        self.assertGreaterEqual(co, fe.STRUCT_MIN_CO, "前置：共激活需达阈值")
        self.assertEqual(same / co, 1.0, "前置：一致率需为 1.0")
        sel = self._select(self._evals(["A", "B"]), {"A": a, "B": b})
        names = [f["factor"] for f in sel["active_factors"]]
        self.assertEqual(len(names), 1,
                         "一致率 1.0 的对必须剔（即使 Pearson 不高）：%s" % names)

    def test_no_coactivation_is_not_pruned(self):
        """完全不共激活（共激活=0）⇒ 无结构性失效，**不得**误剔。"""
        a = [1 if i % 4 == 0 else 0 for i in range(400)]
        b = [1 if i % 4 == 1 else 0 for i in range(400)]
        c = [1 if i % 4 == 2 else 0 for i in range(400)]
        sel = self._select(self._evals(["A", "B", "C"]), {"A": a, "B": b, "C": c})
        self.assertEqual(len(sel["active_factors"]), 3,
                         "无共激活时不得误剔：%s" % sel["active_factors"])

    def test_low_coactivation_is_not_pruned(self):
        """共激活数低于 STRUCT_MIN_CO 时一致率不可靠 ⇒ 不据以剔除。

        构造：共激活 **20** 个 bar（< STRUCT_MIN_CO=50）且全部同向（一致率 1.0），
        但 B 另有大量 A 为 0 的激活 ⇒ |Pearson| 低（不会被 Pearson 判据剔除）
        ⇒ 唯一可能剔除它的就是新的结构判据，而它因样本不足**不应**剔除。
        """
        a = [0] * 400
        b = [0] * 400
        for k in range(20):               # 共激活 20 个 bar（< 50）
            a[k * 4] = 1
            b[k * 4] = 1
        for i in range(160, 400):          # B 另有 240 个激活把 |Pearson| 压低
            b[i] = 1
        sel = self._select(self._evals(["A", "B"]), {"A": a, "B": b})
        self.assertEqual(len(sel["active_factors"]), 2,
                         "共激活样本不足时不得据以剔除：%s" % sel["active_factors"])

    def test_inactive_factor_is_pruned(self):
        """★ 几乎不激活的因子必须被**前置剔除**（IC 是测量，测量必须有样本支撑）。

        实测缺陷：池内 6 个因子在 10 万 bar 内 active_rate ≤ 0.0001（几乎不激活），
        却以 |IC| ≈ 0.02~0.03 通过 IC 门 —— 因为 `signal_ic_ir` 按 5,000 bar 分块并
        **跳过信号恒定的块**，稀疏因子的 IC 只由一两个块撑起，`ir = mean/sd` 在
        1~2 个块时无统计意义（实测出现 ir=-9.987 这类伪值）。
        这类因子进组合后直接造成 E1「零激活配重」。
        """
        sig = [1 if i % 2 == 0 else 0 for i in range(400)]
        evals = [
            {"factor": "ALIVE@15m", "tf": "15m", "ok": True, "ic": 0.05, "ir": 2.0,
             "turnover": 0.3, "spread": 0.001, "win_rate": 0.5,
             "active_rate": 0.49, "n_bars": 400},
            {"factor": "DEAD@15m", "tf": "15m", "ok": True, "ic": 0.05, "ir": 0.0,
             "turnover": 0.0, "spread": 0.001, "win_rate": 0.0,
             "active_rate": 0.00003, "n_bars": 400},
        ]
        rows = _alt_rows(400)
        with mock.patch.object(fe, "_signal_of",
                               side_effect=lambda nm, *a, **kw: list(sig)), \
             mock.patch.object(fe, "compute_correlation_matrix",
                               side_effect=RuntimeError("no data")):
            sel = fe.select_active_factors(evals, rows, ic_threshold=0.005)
        kept = [f["factor"] for f in sel["active_factors"]]
        self.assertIn("ALIVE@15m", kept, "活跃因子应保留")
        self.assertNotIn("DEAD@15m", kept, "几乎不激活的因子必须被剔除")
        self.assertEqual(len(sel.get("dropped_inactive") or []), 1,
                         "剔除原因必须可观测（dropped_inactive）")

    def test_zero_turnover_factor_is_pruned(self):
        """信号从不变化（turnover=0）⇒ 不可交易，同属不可用。"""
        sig = [1 if i % 2 == 0 else 0 for i in range(400)]
        evals = [{"factor": "FROZEN@15m", "tf": "15m", "ok": True, "ic": 0.05,
                  "ir": 2.0, "turnover": 0.0, "spread": 0.001, "win_rate": 0.5,
                  "active_rate": 0.9, "n_bars": 400}]
        rows = _alt_rows(400)
        with mock.patch.object(fe, "_signal_of",
                               side_effect=lambda nm, *a, **kw: list(sig)), \
             mock.patch.object(fe, "compute_correlation_matrix",
                               side_effect=RuntimeError("no data")):
            sel = fe.select_active_factors(evals, rows, ic_threshold=0.005)
        self.assertEqual(sel["active_factors"], [],
                         "turnover=0 的因子必须被剔除")

    def test_late_ranked_factor_is_still_deduplicated(self):
        """★ 回归：**排名在 TOP_K_FOR_CORR 之外**的因子也必须参与去冗余。

        实测缺陷（2026-09-12）：`sig_map` 只对 `passed[:TOP_K_FOR_CORR]`（前 60）预建，
        而贪心循环遍历**全部** `passed`（当前 390）⇒ 对不在前 60 的因子，
        `sig_map.get()` 为 `None` ⇒ 两个判据都返回「无冗余」⇒ **完全绕过去冗余**。
        后果：去冗余口径修复上线后，新池仍残留 104 对结构失效因子对，
        其中 83 对在窗口下本可被剔除。

        本用例构造 TOP_K+10 个因子，令**第 0 名与第 TOP_K+5 名**信号完全相同，
        断言后者仍被剔除（若 `_sig_of` 改回预建截断，本用例会红）。
        """
        n_factors = fe.TOP_K_FOR_CORR + 10
        names = ["F%03d" % i for i in range(n_factors)]
        evals = [{"factor": "%s@15m" % n, "tf": "15m", "ok": True,
                  "ic": 0.20 - i * 0.001, "ir": 0.5, "turnover": 0.1,
                  "spread": 0.001, "win_rate": 0.5, "active_rate": 0.2,
                  "n_bars": 400} for i, n in enumerate(names)]

        sig = [1 if i % 2 == 0 else 0 for i in range(400)]
        sigs = {n: [0] * 400 for n in names}      # 其余因子互不共激活
        for k, n in enumerate(names):
            if k % 3 == 2:                        # 稀疏且互不重叠
                for t in range(k, 400, 37):
                    sigs[n][t] = 1
        late = names[fe.TOP_K_FOR_CORR + 5]
        sigs[names[0]] = list(sig)
        sigs[late] = list(sig)                    # 与第 0 名完全相同 ⇒ 必须被剔
        rows = _alt_rows(400)
        with mock.patch.object(fe, "_signal_of",
                               side_effect=lambda nm, *a, **kw: list(sigs.get(nm))), \
             mock.patch.object(fe, "compute_correlation_matrix",
                               side_effect=RuntimeError("no data")):
            sel = fe.select_active_factors(evals, rows, ic_threshold=0.005,
                                           max_active=n_factors)
        kept = [f["factor"] for f in sel["active_factors"]]
        self.assertIn(names[0] + "@15m", kept, "第 0 名应保留")
        self.assertNotIn(late + "@15m", kept,
                         "排名在 TOP_K_FOR_CORR 之外的冗余因子**必须**被剔除"
                         "（这正是 top-K 截断缺陷的回归点）")

    def test_struct_min_co_is_meaningful(self):
        self.assertGreaterEqual(fe.STRUCT_MIN_CO, 10)


if __name__ == "__main__":
    unittest.main()
