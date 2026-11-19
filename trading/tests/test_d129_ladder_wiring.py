# -*- coding: utf-8 -*-
"""D-129-A 放宽阶梯**写端接线**（`agent/graph.py` 每轮收敛点）的机械锁。

## 这个文件在防什么（P0-1）

D-128 交付时 `relax_ladder` 只接了**读端**（`_relax.effective(...)` 有 4 处消费点），
**写端 0 调用** —— `evolution/relax_state.json` 永远不会被创建，`level` 永远卡在 0，
整条阶梯在运行时 100% 空转。这是 D-115「装了但没上膛」的复发形态。

这里做的是**真实跑通状态机**的判据：直接驱动 `graph.step()`（真的调度函数，
不是它的复刻），只把 `state` 落盘与 evolve 节点本身换成桩
（不许写真实 `state/`、不许真跑回测），其余全部走真代码：
`graph.step → graph.relax_ladder_tick → relax_ladder.tick → observe/advance/rollback/save_state`。

## 为什么挂 graph.step 而不是 ceo_review（P0-1 的架构陷阱）

`ceo_review` 每日一次 ⇒ "连续 50 轮零产出"会变成「连续 50 天」一级。
本文件的 50 轮用例正是拿这个做反控：**如果接线被挪回 ceo_review（或整段被删掉），
50 轮后 level 仍是 0 ⇒ 立刻红。**

## 隔离

`RELAX_STATE_PATH` / `DSH_STATE_DIR` / `DSR_LEDGER_DIR` 全部指向 `tempfile.mkdtemp()`；
`graph.st.save` / `append_summary` / `summarize_node` / `context` 与
`graph.archive_before_evolve` 逐个打桩 —— **绝不写真实运行区**（闸门 15）。
"""
import json
import logging
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ.setdefault("RELAX_STATE_PATH",
                      os.path.join(tempfile.mkdtemp(prefix="ladder_env_"),
                                   "relax_state.json"))

import config                                                    # noqa: E402
import graph                                                     # noqa: E402
import relax_ladder as R                                         # noqa: E402


class _LogCapture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.msgs = []

    def emit(self, record):
        self.msgs.append(record.getMessage())


def _fake_evolve(validated_count):
    """evolve 节点的**形状正确**的桩：累加 cycle、写 validated_count、返回 digest。

    刻意复刻 `nodes/evolve.py` 的两条真实行为：① `state["cycle"] += 1` 发生在 return 之前
    （写端据此取 completed cycle）；② `state["validated_count"]` 是本轮结果。
    """
    def fn(state, ctx):
        state["validated_count"] = validated_count
        state["cycle"] = int(state.get("cycle") or 0) + 1
        return {"node": "evolve", "next": "strategy", "digest": "种族N/已验证V"}
    return fn


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ladder_")
        self.state_file = os.path.join(self.tmp, "relax_state.json")
        self.ledger_dir = os.path.join(self.tmp, "ledger")
        os.makedirs(self.ledger_dir, exist_ok=True)
        self._old = {k: os.environ.get(k) for k in
                     ("RELAX_STATE_PATH", "DSH_STATE_DIR", "DSR_LEDGER_DIR")}
        os.environ["RELAX_STATE_PATH"] = self.state_file
        os.environ["DSH_STATE_DIR"] = self.tmp
        os.environ["DSR_LEDGER_DIR"] = self.ledger_dir
        # 同 test_relax_ladder._Base：graph.step→relax_ladder_tick+approve_ladder5 会经
        # _audit(ladder_advance) 写真实 evolution/audit.json ⇒ 闸门15 抓到的污染源之一，
        # 一并重定向进 tmp（本文件既用 mock.patch.object 惯用法，照用）。
        self._patches = [
            mock.patch.object(R, "AUDIT_FILE", os.path.join(self.tmp, "audit.json")),
            mock.patch.object(graph.st, "context", lambda state: {}),
            mock.patch.object(graph.st, "append_summary", lambda *a, **k: None),
            mock.patch.object(graph.st, "summarize_node", lambda *a, **k: "summary"),
            mock.patch.object(graph.st, "save", lambda s: None),
            mock.patch.object(graph, "archive_before_evolve", lambda: "skip"),
        ]
        for p in self._patches:
            p.start()
            self.addCleanup(p.stop)
        self.log = _LogCapture()
        R.log.addHandler(self.log)
        R.log.setLevel(logging.DEBUG)

    def tearDown(self):
        R.log.removeHandler(self.log)
        for k, v in self._old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        R.clear_cache()

    # ---------------------------------------------------------------- 驱动
    def new_state(self):
        return {"node": "evolve", "cycle": 0, "validated_count": 0,
                "errors": {}, "summaries": []}

    def run_evolve_rounds(self, state, n, validated_count=0):
        """跑 n 轮**真实的 graph.step**（evolve 节点是桩，其余是真代码）。"""
        with mock.patch.dict(graph.NODES, {"evolve": _fake_evolve(validated_count)}):
            out = None
            for _ in range(n):
                state["node"] = "evolve"
                out = graph.step(state)
        return state, out

    def disk_state(self):
        R.clear_cache()
        return R.load_state()

    def write_state(self, **kw):
        st = R.load_state()
        st.update(kw)
        R.save_state(st)
        return R.load_state()

    def write_ledger(self, xs):
        n = len(xs)
        mean = sum(xs) / n
        m2 = sum((x - mean) ** 2 for x in xs)
        st = {"version": 1, "n": n, "mean": mean, "m2": m2, "min": min(xs),
              "max": max(xs), "sample": list(xs), "n_pruned": 0, "duplicate_count": 0}
        with open(os.path.join(self.ledger_dir, "trials_ledger_stats.json"),
                  "w", encoding="utf-8") as f:
            json.dump(st, f)

    def approve_ladder5(self):
        with open(os.path.join(self.tmp, "board_requests.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"requests": [{"id": "BR-1", "item": "LADDER_5",
                                     "status": "approved"}]}, f)
        R.clear_cache()


# ================================================================ 1. 写端真的在动
class TestWriteEndDrivesTheMachine(_Base):
    """**判据 2**：连续 50 轮零产出 ⇒ level 0→1，history 有记录，state 落盘。"""

    def setUp(self):
        super().setUp()
        # 这一组只验状态机，把"第 1 级条件探测"打成可用（探测本身在
        # tests/test_relax_ladder.py::TestLevel1Degraded 用真探测验，两处分工不重叠）
        probe = mock.patch.object(R, "_probe_universe_capacity",
                                  lambda n: {"available": True, "reason": None,
                                             "detail": {"target_n": n}})
        probe.start()
        self.addCleanup(probe.stop)

    def test_50_rounds_through_graph_step_advances_to_level_1(self):
        self.assertFalse(os.path.exists(self.state_file),
                         "前置：测试开始时不应有状态文件")
        state, out = self.run_evolve_rounds(self.new_state(), 50)
        disk = self.disk_state()
        self.assertEqual(disk["level"], 1,
                         "50 轮零产出后必须推进到第 1 级（写端 0 调用就永远是 0）")
        self.assertTrue(os.path.exists(self.state_file), "state 必须落盘")
        self.assertEqual(len(disk["history"]), 1)
        self.assertEqual(disk["history"][0]["kind"], "advance")
        self.assertEqual((disk["history"][0]["from"], disk["history"][0]["to"]), (0, 1))
        self.assertTrue(any("放宽阶梯推进" in m for m in self.log.msgs),
                        "推进必须 log.warning 留痕：%r" % self.log.msgs[-3:])
        self.assertIn("ladder=", out["digest"],
                      "节点 digest 必须带一行 ladder=...（D-115：看不见=没上膛）")
        self.assertIn("lv1", out["digest"])

    def test_51st_round_is_throttled(self):
        state, _ = self.run_evolve_rounds(self.new_state(), 50)
        self.assertEqual(self.disk_state()["level"], 1)
        state, out = self.run_evolve_rounds(state, 1)
        disk = self.disk_state()
        self.assertEqual(disk["level"], 1,
                         "第 51 轮必须被 30 轮节流挡住（不得连推两级）")
        self.assertEqual(len([h for h in disk["history"] if h["kind"] == "advance"]), 1)
        self.assertIn("hold", out["digest"])

    def test_promoted_rolls_back_and_locks_through_the_wiring(self):
        """有产出 ⇒ 回退一级并锁定（判据 2 后半）。"""
        state, _ = self.run_evolve_rounds(self.new_state(), 50)
        self.assertEqual(self.disk_state()["level"], 1)
        # 下一轮出现 1 条晋升 ⇒ validated_count 由 0 → 1 ⇒ promoted=1
        state, out = self.run_evolve_rounds(state, 1, validated_count=1)
        disk = self.disk_state()
        self.assertEqual(disk["level"], 0, "promoted>0 必须回退一级")
        self.assertTrue(disk["locked"], "回退后必须锁定")
        self.assertEqual(disk["history"][-1]["kind"], "rollback")
        self.assertIn("rollback", out["digest"])
        self.assertTrue(any("回退" in m for m in self.log.msgs))

    def test_removing_the_wiring_makes_the_same_test_red(self):
        """**must-fail 对照**：把写端换成空实现，同样 50 轮 ⇒ level 仍是 0。

        这一条把"判据能不能发现 P0-1 复发"钉死在测试里：如果有人把
        `graph.step` 里那行 `relax_ladder_tick(state)` 删掉，上面三个用例会红；
        而这一条证明"红"确实来自写端缺失，不是别的原因。
        """
        with mock.patch.object(graph, "relax_ladder_tick",
                               lambda state: "ladder=skipped"):
            state, out = self.run_evolve_rounds(self.new_state(), 50)
        self.assertFalse(os.path.exists(self.state_file),
                         "写端被摘掉后不应产生状态文件（这正是 P0-1 的症状）")
        self.assertEqual(self.disk_state()["level"], 0)
        self.assertIn("skipped", out["digest"])


# ================================================================ 2. 写端不许拖垮主循环
class TestWriteEndNeverBreaksTheCycle(_Base):
    def test_tick_exception_is_swallowed_but_visible(self):
        state = self.new_state()
        graph_log = _LogCapture()
        graph.log.addHandler(graph_log)
        graph.log.setLevel(logging.DEBUG)
        self.addCleanup(graph.log.removeHandler, graph_log)

        def boom(*a, **k):
            raise RuntimeError("模拟状态文件权限错")

        with mock.patch.object(R, "tick", boom), \
                mock.patch.dict(graph.NODES, {"evolve": _fake_evolve(0)}):
            state["node"] = "evolve"
            out = graph.step(state)                 # 不得抛
        self.assertEqual(state["node"], "strategy", "主循环必须照常流转")
        self.assertIn("ladder=failed:RuntimeError", out["digest"])
        self.assertTrue(any("放宽阶梯写端失败" in m for m in graph_log.msgs),
                        "失败必须 log.warning（不静默）")

    def test_non_evolve_nodes_do_not_touch_the_ladder(self):
        """写端只挂 evolve 收敛点：其它节点不得写状态文件（否则每轮写多次）。"""
        with mock.patch.dict(graph.NODES,
                             {"analyze": lambda s, c: {"digest": "ok"}}):
            state = {"node": "analyze", "cycle": 7, "validated_count": 0}
            graph.step(state)
        self.assertFalse(os.path.exists(self.state_file),
                         "非 evolve 节点不应驱动放宽阶梯")

    def test_state_path_isolation(self):
        """测试必须落在 temp（不是真实 evolution/）——否则会污染 C 类运行区。"""
        state, _ = self.run_evolve_rounds(self.new_state(), 1)
        disk = self.disk_state()
        self.assertEqual(os.path.abspath(disk["path"]),
                         os.path.abspath(self.state_file))


# ================================================================ 3. 判据 3：L1 不可用路径
class TestLevel1DegradedThroughWiring(_Base):
    """**判据 3**（接线版）：排程桶只有 10 个标的 ⇒ advance 到 1 后：
    日志有明确 warning、state 有 degraded 原因、`effective("universe_n")` 仍 10。"""

    def test_schedule_bucket_of_10_yields_degraded_and_baseline(self):
        import universe
        old_symbols = universe.active_symbols
        universe.active_symbols = lambda at=None: ["S%dUSDT" % i for i in range(10)]
        self.addCleanup(lambda: setattr(universe, "active_symbols", old_symbols))
        state, out = self.run_evolve_rounds(self.new_state(), 50)
        disk = self.disk_state()
        self.assertEqual(disk["level"], 1)
        deg = (disk.get("degraded") or {}).get("1")
        self.assertIsNotNone(deg, "state 文件必须写 degraded 原因（不许只活在日志里）")
        self.assertEqual(deg["reason"], "schedule_supply_10_lt_target_20")
        self.assertEqual(R.effective("universe_n"), 10,
                         "条件不足时 effective 必须仍是 10")
        self.assertEqual(universe.n_target(), 10,
                         "`universe.n_target()`（排程重生成器的输入）也必须仍是 10")
        self.assertIn("degraded", out["digest"])
        self.assertTrue(any("degraded" in m and "schedule_supply_10_lt_target_20" in m
                            for m in self.log.msgs),
                        "必须有明确 warning：%r" % self.log.msgs[-3:])

    def test_condition_recovery_is_self_healing(self):
        """条件恢复（预取/排程到位）后下一轮自动撤销 degraded，无需人工 unlock。"""
        import universe
        old_symbols = universe.active_symbols
        supply = {"syms": ["S%dUSDT" % i for i in range(10)]}
        universe.active_symbols = lambda at=None: list(supply["syms"])
        self.addCleanup(lambda: setattr(universe, "active_symbols", old_symbols))
        # 行情缓存就位（否则恢复后也会因 bars 不足继续 degraded）
        import data
        fake = os.path.join(self.tmp, "fake_bars.csv")
        with open(fake, "w", encoding="utf-8") as f:
            f.write("ts,o,h,l,c,v\n")
        old_cp = data._cache_path
        data._cache_path = lambda kind, tf, symbol: __import__("pathlib").Path(fake)
        self.addCleanup(lambda: setattr(data, "_cache_path", old_cp))

        state, _ = self.run_evolve_rounds(self.new_state(), 50)
        self.assertIsNotNone((self.disk_state().get("degraded") or {}).get("1"))
        # 供给恢复
        supply["syms"] = ["S%dUSDT" % i for i in range(20)]
        state, out = self.run_evolve_rounds(state, 1)
        disk = self.disk_state()
        self.assertFalse((disk.get("degraded") or {}).get("1"),
                         "条件恢复后 degraded 必须被撤销（自愈，不留永久降级）")
        self.assertEqual(R.effective("universe_n"), 20)
        self.assertIn("lv1", out["digest"])


# ================================================================ 4. 判据 4：成本安全轨
class TestStressFeeInvariantAtRuntime(_Base):
    def test_every_level_through_tick_keeps_stress_fee(self):
        for level in range(0, R.TERMINAL_LEVEL + 1):
            self.write_state(level=level, terminal=(level >= R.TERMINAL_LEVEL),
                             stall_streak=0, last_relax_cycle=1)
            state, _ = self.run_evolve_rounds(self.new_state(), 1)
            self.assertEqual(R.stress_fee_kwargs(),
                             {"fee_mult": 2.5, "slip_bps": 5.0},
                             "level=%d 下压力费被放宽了（铁律 4）" % level)


# ================================================================ 5. 判据 5：第 5 级接线
class TestLevel5ThroughWiring(_Base):
    def test_level_5_needs_approval_and_then_uses_pre_entry_p99(self):
        self.write_ledger([float(i) for i in range(1000)])     # p99 = 989.01
        self.write_state(level=4, stall_streak=60, last_relax_cycle=1)
        # 未批准：推进被拒（停留第 4 级），且不产生快照
        # 注意 cycle 要给到 100：否则被 30 轮节流挡住，判据就分不清"为什么没推进"
        state = self.new_state()
        state["cycle"] = 100
        state, out = self.run_evolve_rounds(state, 1)
        disk = self.disk_state()
        self.assertEqual(disk["level"], 4, "未批准不得推进到第 5 级")
        self.assertFalse(disk.get("dsr_p99_snapshot"))
        ok, why = R.should_advance(disk, {"cycle": 101, "validated_count": 0,
                                          "promoted": 0})
        self.assertFalse(ok)
        self.assertIn("LADDER_5", why, "挡住它的必须是审批，不是别的判据：%r" % why)
        # 批准后：推进到第 5 级并抓入场前 p99 快照
        self.approve_ladder5()
        state = self.new_state()
        state["cycle"] = 100
        state, _ = self.run_evolve_rounds(state, 1)
        disk = self.disk_state()
        self.assertEqual(disk["level"], 5)
        info = R.effective("dsr_min_sharpe")
        self.assertTrue(info["available"], info)
        self.assertAlmostEqual(info["value"], 989.01, places=6)
        self.assertTrue(R.dsr_pass(990.0, {"dsr_pvalue": 0.99}))
        self.assertFalse(R.dsr_pass(989.0, {"dsr_pvalue": 0.0}))

    def test_unapproved_level_5_is_level0_dsr_behaviour(self):
        self.write_state(level=5, dsr_p99_snapshot={"p99": 1.0, "n_retained": 1000,
                                                    "cycle": 1})
        for pv in (0.0, 0.04, 0.051, 0.9):
            self.assertEqual(R.dsr_pass(99.0, {"dsr_pvalue": pv}), pv <= 0.05,
                             "无批准时必须与 level 0 逐项相同（p=%r）" % pv)


# ================================================================ 6. 判据 6：底线
class TestFloorsThroughWiring(_Base):
    def test_floors_identical_after_every_level_is_driven(self):
        import objective_floor
        snapshot = dict(objective_floor.floor_values())
        for level in range(0, R.TERMINAL_LEVEL + 1):
            self.write_state(level=level, terminal=(level >= R.TERMINAL_LEVEL),
                             stall_streak=0, last_relax_cycle=1)
            self.run_evolve_rounds(self.new_state(), 1)
            self.assertEqual(dict(objective_floor.floor_values()), snapshot,
                             "level=%d 下三条底线被改动了" % level)


# ================================================================ 7. 结构：接线点在场
class TestWiringAnchorInGraphSource(unittest.TestCase):
    def test_graph_calls_the_write_end_after_evolve(self):
        """源码级锚点：`step()` 里 evolve 分支必须调用写端（防"被悄悄删掉"）。"""
        path = os.path.join(TRADING, "agent", "graph.py")
        with open(path, encoding="utf-8") as f:
            src = f.read()
        self.assertIn("relax_ladder_tick(state)", src)
        # 位置正确性：调用必须出现在 `result = fn(state, ctx)` 之后、
        # `state["node"] = result.get(...)` 之前（= evolve 节点返回之后的收敛点）
        i_call = src.index("_ladder_note = relax_ladder_tick(state)")
        i_fn = src.index("result = fn(state, ctx)")
        i_next = src.index('state["node"] = result.get("next")')
        self.assertGreater(i_call, i_fn, "写端必须在节点函数返回之后调用")
        self.assertLess(i_call, i_next, "写端必须在状态机推进到下一节点之前调用")


class TestEvolveRestored(unittest.TestCase):
    """`nodes/evolve.py:522` 已恢复成 `for t in config.TEMPLATES:`（D-129 删键的落地）。

    为什么单列一条：`template_families` 键被删了，但如果消费点还写着
    `_relax.effective("template_families")`，运行时就是 `KeyError` 把 evolve 每轮炸掉
    （或更糟：有人为了让测试变绿，把键又加回去 —— 那就回到了 D-128 的假放宽）。
    """

    def test_evolve_loop_uses_config_templates_not_a_relax_key(self):
        path = os.path.join(TRADING, "agent", "nodes", "evolve.py")
        with open(path, encoding="utf-8") as f:
            src = f.read()
        self.assertIn("for t in config.TEMPLATES:", src,
                      "evolve 的生态位休眠循环必须回到 config.TEMPLATES")
        self.assertNotIn("template_families", src,
                         "evolve 仍在读已被删除的 template_families 键 ⇒ 运行时 KeyError")
        self.assertNotIn('effective("n_families")', src)

    def test_relax_ladder_no_longer_mentions_the_removed_keys_as_live_keys(self):
        with open(R.__file__, encoding="utf-8") as f:
            src = f.read()
        # 允许出现在"已删除"的说明里，但不许出现在 LEVEL_DELTAS / _known_keys 的实现里
        self.assertNotIn('"template_families":', src)
        self.assertNotIn('"n_families":', src)
        self.assertNotIn('"timeframes":', src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
