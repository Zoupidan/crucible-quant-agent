# -*- coding: utf-8 -*-
"""CEO 层自适应放宽阶梯（`agent/relax_ladder.py`）的机械锁 —— D-129 版（0..6 七级）。

## 这个文件在防什么

阶梯是**放宽**机制 —— 它每一级都在动一个门禁/搜索面参数。放宽机制的失效方向
不是"少放宽"，而是**放宽了不该放宽的东西**。故判据的重心是三条不可放宽的底线
（董事会指令：非对称盈亏比 / 高换手 / 周内持仓），其次是成本安全轨（铁律 4），
再次才是状态机本身。

## 判据结构（每条都自带"反向对照"或"边界"）

1. **level=0 逐键不变**：`effective()` 与 `config` 逐键相同 ⇒ 上膛不等于已经开火。
2. **状态机**：50 轮触发 / 30 轮节流 / 5 级自动上限 / 6 级终态 / 回退即锁定。
3. **三条底线**：**遍历所有 level 0..6 逐条断言不变** —— 本文件最重要的一条。
4. **成本安全轨**：任何 level 下 `stress_fee_kwargs()` 都等于
   `backtest_lib.cost_sensitivity` 的**形参默认值**（用 `inspect.signature` 读，不抄数字）。
5. **第 5 级审批 + 入场前 p99**：未批准 ⇒ 行为与 level 0 逐项相同；批准后门槛是
   **入场前历史 p99 快照**（不含当前候选 —— P1-2 的自锁就是"含自己的 max+1σ"）。
6. **第 1 级条件级**：排程桶只有 10 个标的时 `advance` 到 1 ⇒ 有告警 + `degraded`
   原因落盘 + `effective("universe_n")` **仍是 10**（不得静默当已生效）。
7. **fail-closed**：状态损坏/缺失 ⇒ 停在基线级、不前进、不覆盖证据。
8. **接线锚点**：`CONSUMPTION_POINTS` 里本卡写域的点逐字在场，B 卡写域的点按
   关键词在场（既防"接线悄悄消失"，又不因 B 卡正常改动假红）。

## 隔离

状态文件、审批文件、试验台账全部落在 `tempfile.mkdtemp()` 里
（`RELAX_STATE_PATH` / `DSH_STATE_DIR` / `DSR_LEDGER_DIR`），**绝不写真实
`evolution/` 与 `state/`** —— 否则会被闸门 15（`test_zz_no_writes_to_runtime_dirs`）打红。
"""
import inspect
import json
import logging
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ.setdefault("RELAX_STATE_PATH",
                      os.path.join(tempfile.mkdtemp(prefix="relax_env_"), "relax_state.json"))
# 注意：**不**在模块级 setdefault("DSH_STATE_DIR") / ("DSR_LEDGER_DIR") ——
# 那会把整个套件的 state / 台账目录改到临时目录、波及其它测试
# （本文件的 _Base.setUp 里逐个用例设/还原）。

import config                                                    # noqa: E402
import objective_floor                                           # noqa: E402
import relax_ladder as R                                         # noqa: E402


class _LogCapture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.msgs = []

    def emit(self, record):
        self.msgs.append(record.getMessage())


def _p99_linear(sorted_xs, q):
    """**独立实现**的线性插值分位数（已知答案对照用；故意不复用 trials_ledger）。"""
    n = len(sorted_xs)
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = min(n - 1, lo + 1)
    frac = pos - lo
    return sorted_xs[lo] * (1.0 - frac) + sorted_xs[hi] * frac


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="relax_")
        self.state_file = os.path.join(self.tmp, "relax_state.json")
        self.ledger_dir = os.path.join(self.tmp, "ledger")
        os.makedirs(self.ledger_dir, exist_ok=True)
        self._old = {k: os.environ.get(k) for k in
                     ("RELAX_STATE_PATH", "DSH_STATE_DIR", "DSR_LEDGER_DIR")}
        os.environ["RELAX_STATE_PATH"] = self.state_file
        os.environ["DSH_STATE_DIR"] = self.tmp
        os.environ["DSR_LEDGER_DIR"] = self.ledger_dir
        # 闸门15 实测抓到的污染源（2026-11-13 修复）：_audit(ladder_advance) 写
        # R.AUDIT_FILE（relax_ladder.py:169 指向真实 evolution/audit.json），
        # 本文件此前只重定向了 RELAX/DSH/DSR 三个路径 ⇒ 全量套件里 a00+zz 恒红。
        # 照 test_d132c_ladder_approval.py 的既范，把审计文件也重定向进 tmp。
        self._old_audit_file = R.AUDIT_FILE
        R.AUDIT_FILE = os.path.join(self.tmp, "audit.json")
        R.clear_cache()
        self.log = _LogCapture()
        R.log.addHandler(self.log)
        R.log.setLevel(logging.DEBUG)

    def tearDown(self):
        R.log.removeHandler(self.log)
        R.AUDIT_FILE = self._old_audit_file
        for k, v in self._old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        R.clear_cache()

    # ---- 辅助 ----
    def write_state(self, **kw):
        st = R.load_state()
        st.update(kw)
        R.save_state(st)
        return R.load_state()

    def run_rounds(self, st, n, cycle, validated=0, promoted=0):
        stats = {"cycle": cycle, "validated_count": validated, "promoted": promoted}
        for _ in range(n):
            cycle += 1
            stats = {"cycle": cycle, "validated_count": validated, "promoted": promoted}
            st = R.observe(st, stats)
        return st, stats

    def approve_ladder5(self, status="approved"):
        p = os.path.join(self.tmp, "board_requests.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"requests": [{"id": "BR-1", "item": "LADDER_5",
                                     "status": status}]}, f)
        R.clear_cache()

    def write_ledger(self, xs):
        """写一份真台账的 stats 快照（`trials_ledger.aggregate()` 的输入）。"""
        n = len(xs)
        mean = sum(xs) / n
        m2 = sum((x - mean) ** 2 for x in xs)
        st = {"version": 1, "n": n, "mean": mean, "m2": m2, "min": min(xs),
              "max": max(xs), "sample": list(xs), "n_pruned": 0,
              "duplicate_count": 0}
        p = os.path.join(self.ledger_dir, "trials_ledger_stats.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(st, f)
        return xs

    # ---- 第 1 级探测打桩 ----
    def patch_universe_supply(self, symbols, bars_ok=True):
        """把 `universe.active_symbols()` 打桩成给定标的清单；可选让行情缓存"就位"。"""
        import universe
        old = universe.active_symbols
        universe.active_symbols = lambda at=None: list(symbols)
        self.addCleanup(lambda: setattr(universe, "active_symbols", old))
        if bars_ok:
            import data
            fake = os.path.join(self.tmp, "fake_bars.csv")
            with open(fake, "w", encoding="utf-8") as f:
                f.write("ts,o,h,l,c,v\n")
            old_cp = data._cache_path
            data._cache_path = lambda kind, tf, symbol: __import__("pathlib").Path(fake)
            self.addCleanup(lambda: setattr(data, "_cache_path", old_cp))


# ================================================================ 1. level=0 不变
class TestLevelZeroIsByteIdentical(_Base):
    def test_effective_matches_config_for_every_validate_rule_key(self):
        """level=0（文件不存在）时，`effective()` 与 `config.VALIDATE_RULE` **逐键相同**。"""
        st = R.load_state()
        self.assertEqual(st["level"], 0)
        self.assertFalse(st["exists"])
        self.assertFalse(st["corrupt"])
        self.assertFalse(os.path.exists(self.state_file), "只读 load_state 不得写盘")
        checked = 0
        for k in sorted(config.VALIDATE_RULE):
            self.assertEqual(R.effective(k), config.VALIDATE_RULE[k],
                             "level=0 时 %r 必须与 config 逐字相同" % k)
            checked += 1
        self.assertGreaterEqual(checked, 15, "必须真的遍历到 config 的键，不能空转")
        # 判据 1 的字面要求：**遍历所有 effective 键**（含非 config 派生的键）
        all_keys = R._known_keys()
        self.assertGreaterEqual(len(all_keys), 20, "已知键清单不像全集：%r" % all_keys)
        for k in all_keys:
            if k == "dsr_min_sharpe":
                # 第 5 级门槛在 level=0 显式"不可用"（不是 None、也不是数字）
                info = R.effective(k)
                self.assertFalse(info["available"])
                self.assertEqual(info["reason"], "not_relaxed")
                continue
            self.assertEqual(R.effective(k), R._baseline(k),
                             "level=0 时 %r 必须等于它自己的基线" % k)

    def test_level_zero_baselines_match_their_true_sources(self):
        """非 VALIDATE_RULE 的键，level=0 必须等于它自己的真源（不复制字面量）。"""
        self.assertEqual(R.effective("universe_n"), config.UNIVERSE_N)
        self.assertEqual(R.effective("universe_cycle_budget"), config.UNIVERSE_CYCLE_BUDGET)
        self.assertEqual(R.effective("inner_n_floor"), 30)
        self.assertEqual(R.effective("stress_fee_bps"),
                         config.FEE_BPS * config.COST_STRESS_MULT
                         + config.SLIP_STRESS_BPS)
        self.assertEqual(R.effective("dsr_mode"), "pvalue")

    def test_removed_keys_are_gone_not_soft_deprecated(self):
        """D-129 删掉的三个键必须**抛 KeyError**（留着返回默认值=第二套真源）。"""
        for gone in ("n_families", "template_families", "timeframes"):
            with self.assertRaises(KeyError, msg="键 %r 应已删除" % gone):
                R.effective(gone)
            with self.assertRaises(KeyError):
                R._baseline(gone)
            self.assertNotIn(gone, R._known_keys())

    def test_level_zero_stress_fee_kwargs_equal_cost_sensitivity_defaults(self):
        """level=0 的 `stress_fee_kwargs()` 必须等于 `cost_sensitivity` 的**形参默认值**。

        用 `inspect.signature` 读真源（不抄数字）—— 铁律 4 的口径锚是
        `backtest_lib.cost_sensitivity(fee_mult=2.5, slip_bps=5.0)`。
        """
        import backtest_lib
        sig = inspect.signature(backtest_lib.cost_sensitivity)
        self.assertEqual(R.stress_fee_kwargs(),
                         {"fee_mult": sig.parameters["fee_mult"].default,
                          "slip_bps": sig.parameters["slip_bps"].default})
        kw = R.stress_fee_kwargs()
        self.assertAlmostEqual(kw["fee_mult"], 2.5)
        self.assertAlmostEqual(kw["slip_bps"], 5.0)
        total = config.FEE_BPS * kw["fee_mult"] + kw["slip_bps"]
        self.assertAlmostEqual(total, 9.0, msg="基线压力费必须是 9.0 bps/边")

    def test_select_for_cycle_identical_to_pre_change_formula(self):
        """level=0 时 `select_for_cycle` 必须与改前**逐项相同**（判据 1 的后半）。

        独立算法：`start = (cycle*b) % n`，`b = config.UNIVERSE_CYCLE_BUDGET`
        （0 ⇒ 全量）。不调用被测实现来生成期望值。
        """
        import universe
        syms = ["AUSDT", "BUSDT", "CUSDT", "DUSDT", "EUSDT"]
        old_fixed = config.UNIVERSE_FIXED
        old_mode = config.UNIVERSE_MODE
        old_budget = config.UNIVERSE_CYCLE_BUDGET
        try:
            config.UNIVERSE_FIXED = list(syms)
            config.UNIVERSE_MODE = universe.MODE_FIXED
            for budget in (0, 1, 2, 3):
                config.UNIVERSE_CYCLE_BUDGET = budget
                for c in (0, 1, 2, 7, 1908):
                    b = len(syms) if budget <= 0 else min(budget, len(syms))
                    start = (c * b) % len(syms)
                    want = [syms[(start + i) % len(syms)] for i in range(b)]
                    self.assertEqual(universe.select_for_cycle(c), want,
                                     "budget=%d cycle=%d 的轮转子集变了" % (budget, c))
        finally:
            config.UNIVERSE_FIXED = old_fixed
            config.UNIVERSE_MODE = old_mode
            config.UNIVERSE_CYCLE_BUDGET = old_budget

    def test_unknown_rule_key_raises_not_returns_none(self):
        """未知键必须 KeyError（返回 None 会让 `float(None)` 在门禁里静默降级）。"""
        with self.assertRaises(KeyError):
            R.effective("no_such_rule_key_xyz")


# ================================================================ 2. 状态机
class TestTriggerAndThrottle(_Base):
    def test_50_zero_output_rounds_advance_to_level_1_with_history(self):
        st = R.load_state()
        st, stats = self.run_rounds(st, 50, cycle=0)
        ok, why = R.should_advance(st, stats)
        self.assertTrue(ok, "连续 50 轮零产出必须允许放宽一级：%s" % why)
        st = R.advance(st, why, stats["cycle"])
        R.save_state(st)
        disk = R.load_state()
        self.assertEqual(disk["level"], 1)
        hist = disk["history"]
        self.assertEqual(len(hist), 1)
        self.assertEqual(hist[0]["kind"], "advance")
        self.assertEqual((hist[0]["from"], hist[0]["to"]), (0, 1))
        self.assertIn("reason", hist[0])
        self.assertEqual(hist[0]["cycle"], stats["cycle"])
        self.assertEqual(hist[0]["deltas"],
                         [{"key": "universe_n", "from": 10, "to": 20}])

    def test_49_rounds_do_not_advance(self):
        """边界反向对照：49 轮不许推进（否则触发线写错成 49 也没人发现）。"""
        st, stats = self.run_rounds(R.load_state(), 49, cycle=0)
        ok, why = R.should_advance(st, stats)
        self.assertFalse(ok)
        self.assertIn("49/50", why)

    def test_throttle_30_rounds_after_relaxation(self):
        """放宽后 30 轮内不得再推进 —— 且节流必须**真的承重**（不能被 streak 遮住）。"""
        st, stats = self.run_rounds(R.load_state(), 50, cycle=0)
        ok, why = R.should_advance(st, stats)
        self.assertTrue(ok)
        st = R.advance(st, why, stats["cycle"])
        self.assertEqual(st["level"], 1)
        # 刚放宽，节流应立刻挡住（streak 保留 = 50 轮，已过触发线，故挡它的只能是节流）
        ok, why = R.should_advance(st, stats)
        self.assertFalse(ok)
        self.assertIn("节流", why)
        st, stats = self.run_rounds(st, 29, cycle=stats["cycle"])
        ok, why = R.should_advance(st, stats)
        self.assertFalse(ok, "放宽后 29 轮仍应被节流挡住")
        self.assertIn("29/30", why)
        st, stats = self.run_rounds(st, 1, cycle=stats["cycle"])
        # D-132c：第 2 级属「放宽」类，必须董事会批准；本节测的是节流，故模拟已批准
        _old = R._board.is_approved
        R._board.is_approved = lambda item: True
        try:
            ok, why = R.should_advance(st, stats)
        finally:
            R._board.is_approved = _old
        self.assertTrue(ok, "满 30 轮且仍在停滞 ⇒ 可推进下一级：%s" % why)

    def test_validated_count_increase_resets_streak(self):
        st, stats = self.run_rounds(R.load_state(), 40, cycle=0)
        self.assertEqual(st["stall_streak"], 40)
        st = R.observe(st, {"cycle": 41, "validated_count": 1, "promoted": 0})
        self.assertEqual(st["stall_streak"], 0, "validated_count 增长必须清零停滞计数")
        st, stats = self.run_rounds(st, 10, cycle=41, validated=1)
        ok, _ = R.should_advance(st, stats)
        self.assertFalse(ok, "计数刚增长，10 轮后不得推进")

    def test_level_without_last_relax_cycle_is_fail_closed(self):
        """手改状态（level>0 但缺 last_relax_cycle）⇒ 无法证明观察窗，不前进。"""
        st = self.write_state(level=3, stall_streak=60)
        ok, why = R.should_advance(st, {"cycle": 9999, "validated_count": 0,
                                        "promoted": 0})
        self.assertFalse(ok)
        self.assertIn("last_relax_cycle", why)

    def test_stats_unavailable_is_fail_closed(self):
        st, stats = self.run_rounds(R.load_state(), 60, cycle=0)
        for bad in ({"cycle": 61, "validated_count": None, "promoted": 0},
                    {"cycle": 61, "validated_count": 0, "promoted": None},
                    {"validated_count": 0, "promoted": 0}):
            ok, why = R.should_advance(st, bad)
            self.assertFalse(ok, "stats 不可用必须 fail-closed（不前进）：%r" % (bad,))
            self.assertIn("不可用", why)
        st2 = R.observe(st, {"cycle": 61, "validated_count": None, "promoted": 0})
        self.assertEqual(st2["stall_streak"], st["stall_streak"],
                         "读不到 stats 的轮次不得计入停滞（也不得清零）")


class TestUpperBoundAndTerminal(_Base):
    def test_level_5_does_not_auto_advance(self):
        st = self.write_state(level=5, stall_streak=500, last_relax_cycle=1)
        self.approve_ladder5()
        ok, why = R.should_advance(st, {"cycle": 9999, "validated_count": 0,
                                        "promoted": 0})
        self.assertFalse(ok, "第 5 级后不得自动推进")
        self.assertIn("上限", why)
        with self.assertRaises(R.LadderRefused):
            R.advance(st, "想再放宽", 9999)

    def test_level_6_is_terminal(self):
        st = self.write_state(level=5, stall_streak=500, last_relax_cycle=1)
        st = R.mark_exhausted(st, "5 级走完仍无解", 500)
        R.save_state(st)
        disk = R.load_state()
        self.assertEqual(disk["level"], 6)
        self.assertTrue(disk["terminal"])
        self.assertEqual(disk["history"][-1]["kind"], "terminal")
        ok, why = R.should_advance(disk, {"cycle": 10000, "validated_count": 0,
                                          "promoted": 0})
        self.assertFalse(ok)
        self.assertIn("无解", why)
        with self.assertRaises(R.LadderRefused):
            R.advance(disk, "继续", 10000)
        with self.assertRaises(R.LadderRefused):
            R.advance(self.write_state(level=6, terminal=True), "继续", 10001)

    def test_mark_exhausted_requires_full_observe_window(self):
        """**观察窗承重**：刚推进到第 5 级的下一轮不得直接判"无解"。"""
        st = self.write_state(level=5, stall_streak=50, last_relax_cycle=100)
        ok, why = R.should_mark_exhausted(st, {"cycle": 101, "validated_count": 0,
                                               "promoted": 0})
        self.assertFalse(ok)
        self.assertIn("观察窗", why)
        ok, why = R.should_mark_exhausted(st, {"cycle": 130, "validated_count": 0,
                                               "promoted": 0})
        self.assertTrue(ok, "观察满 30 轮仍零产出 ⇒ 应判「无解」：%s" % why)
        # 未到第 5 级时不许判无解
        st2 = self.write_state(level=3, stall_streak=500, last_relax_cycle=1)
        ok, _ = R.should_mark_exhausted(st2, {"cycle": 9999, "validated_count": 0,
                                              "promoted": 0})
        self.assertFalse(ok)


class TestRollback(_Base):
    def test_promoted_positive_triggers_rollback_and_lock(self):
        st, stats = self.run_rounds(R.load_state(), 50, cycle=0)
        ok, why = R.should_advance(st, stats)
        st = R.advance(st, why, stats["cycle"])
        # D-132c：进入第 2 级（放宽）需董事会批准，本节测回退，故模拟已批准
        _old = R._board.is_approved
        R._board.is_approved = lambda item: True
        try:
            st = R.advance(st, "再到 2 级", stats["cycle"] + 40)
        finally:
            R._board.is_approved = _old
        self.assertEqual(st["level"], 2)
        stats = {"cycle": stats["cycle"] + 41, "validated_count": 0, "promoted": 1}
        st = R.observe(st, stats)
        self.assertEqual(st["stall_streak"], 0, "promoted>0 ⇒ 停滞计数清零")
        ok, why = R.should_rollback(st, stats)
        self.assertTrue(ok)
        self.assertIn("promoted", why)
        ok2, why2 = R.should_advance(st, stats)
        self.assertFalse(ok2, "有产出时不得继续放宽")
        st = R.rollback(st, why, stats["cycle"])
        R.save_state(st)
        disk = R.load_state()
        self.assertEqual(disk["level"], 1, "回退一级")
        self.assertTrue(disk["locked"], "回退后必须锁定")
        self.assertEqual(disk["history"][-1]["kind"], "rollback")
        # 锁定后：即使再停滞 500 轮也不许推进
        disk, stats2 = self.run_rounds(disk, 500, cycle=stats["cycle"])
        ok, why = R.should_advance(disk, stats2)
        self.assertFalse(ok)
        self.assertIn("锁定", why)
        with self.assertRaises(R.LadderRefused):
            R.advance(disk, "锁定后想推进", stats2["cycle"])
        # operator 显式解锁后才恢复资格（第 2 级是放宽类：模拟董事会已批准）
        disk = R.unlock(disk, "operator 复核后解锁", stats2["cycle"])
        _old = R._board.is_approved
        R._board.is_approved = lambda item: True
        try:
            ok, _ = R.should_advance(disk, stats2)
        finally:
            R._board.is_approved = _old
        self.assertTrue(ok, "解锁后（仍在停滞且节流已过）应恢复推进资格")

    def test_rollback_at_level_zero_is_noop(self):
        st = R.load_state()
        ok, why = R.should_rollback(st, {"cycle": 1, "validated_count": 0, "promoted": 3})
        self.assertFalse(ok)
        self.assertIn("基线级", why)


# ================================================================ 3. 第 5 级审批
class TestLevel5Approval(_Base):
    def test_level_5_requires_board_approval(self):
        st = self.write_state(level=4, stall_streak=60, last_relax_cycle=1)
        stats = {"cycle": 100, "validated_count": 0, "promoted": 0}
        ok, why = R.should_advance(st, stats)
        self.assertFalse(ok, "未批准 ⇒ 不得推进到第 5 级")
        self.assertIn("LADDER_5", why)
        with self.assertRaises(R.LadderRefused):
            R.advance(st, "想动 DSR", 100)

    def test_pending_approval_is_not_enough(self):
        st = self.write_state(level=4, stall_streak=60, last_relax_cycle=1)
        self.approve_ladder5(status="pending")
        ok, why = R.should_advance(st, {"cycle": 100, "validated_count": 0,
                                        "promoted": 0})
        self.assertFalse(ok, "pending 绝不能被读成已批准")
        self.assertIn("LADDER_5", why)

    def test_approved_then_advances_and_switches_dsr_mode(self):
        st = self.write_state(level=4, stall_streak=60, last_relax_cycle=1)
        self.approve_ladder5()
        stats = {"cycle": 100, "validated_count": 0, "promoted": 0}
        ok, why = R.should_advance(st, stats)
        self.assertTrue(ok, "批准后应可推进：%s" % why)
        st = R.advance(st, why, 100)
        R.save_state(st)
        disk = R.load_state()
        self.assertEqual(disk["level"], 5)
        self.assertEqual(R.effective("dsr_mode"), "hist_pre_entry_p99")
        entry = [h for h in disk["history"] if h["to"] == 5][-1]
        self.assertEqual(entry["level_kind"], "board_approved")
        self.assertEqual(entry["deltas"],
                         [{"key": "dsr_mode", "from": "pvalue",
                           "to": "hist_pre_entry_p99"}])

    def test_approval_query_failure_is_fail_closed(self):
        st = self.write_state(level=4, stall_streak=60, last_relax_cycle=1)
        orig = R._board.is_approved

        def _boom(*a, **k):
            raise RuntimeError("申请文件读不到")

        R._board.is_approved = _boom
        try:
            ok, why = R.should_advance(st, {"cycle": 100, "validated_count": 0,
                                            "promoted": 0})
            self.assertFalse(ok)
            self.assertIn("LADDER_5", why)
            with self.assertRaises(R.LadderRefused):
                R.advance(st, "想推进", 100)
        finally:
            R._board.is_approved = orig


# ================================================================ 4. 三条底线（最重要）
class TestFloorsUntouchedAtEveryLevel(_Base):
    """**本文件最重要的一条**：遍历 level 0..6，逐条断言三条底线不变。"""

    def test_floors_identical_at_every_level(self):
        snapshot = dict(objective_floor.floor_values())
        self.assertEqual(set(snapshot), {"F1", "F2", "F3"})
        # 已知答案（董事会锚点数字），防止 snapshot 自己就是错的。
        # v5.0 §2.3.1 授权重锚：F1 2.0 → 1.50（与 config.VALIDATE_RULE["payoff_ratio_floor"]
        # 同源接线不变）、F2 300 → 250（objective_floor._F2_BOARD）；F3=7 天不动。
        # 不变量本身原样保留：三条底线在 level 0..6 全程逐条不变（阶梯不得触碰）。
        self.assertEqual(snapshot["F1"][2], 1.50,
                         "F1 非对称盈亏比必须 = 1.50（v5.0 §2.3.1 锚定值，原 2.0）")
        self.assertEqual(snapshot["F2"][2], 52.0,
                         "F2 高换手必须 = 52（R3 每周至少 1 笔基线，原 250）")
        self.assertEqual(snapshot["F3"][2], 7.0, "F3 周内持仓必须 = 7 天")

        for level in range(0, R.TERMINAL_LEVEL + 1):
            self.write_state(level=level, terminal=(level >= R.TERMINAL_LEVEL))
            now = dict(objective_floor.floor_values())
            for k in ("F1", "F2", "F3"):
                self.assertEqual(now[k], snapshot[k],
                                 "level=%d 时底线 %s 被改动了：%r != %r"
                                 % (level, k, now[k], snapshot[k]))
            # 阶梯自己算出的生效值也不得触碰底线字段
            self.assertAlmostEqual(float(R.effective("payoff_ratio_floor")),
                                   float(snapshot["F1"][2]),
                                   msg="level=%d 时赔率地板被放宽了" % level)
            for field in R._FLOOR_FIELDS:
                for p in R.CONSUMPTION_POINTS:
                    self.assertNotIn(field, " ".join(p.get("needles") or []),
                                     "接线点 %s 的 needles 动了底线字段 %r"
                                     % (p["file"], field))
            for lv, d in R.LEVEL_DELTAS.items():
                for bad in R._FLOOR_FIELDS:
                    self.assertNotIn(bad, d, "第 %d 级 delta 含底线字段 %r" % (lv, bad))

    def test_floor_drift_raises_floor_violation(self):
        """反向对照：底线被改动时 `effective()` 必须**抛错**，不能静默继续放宽。

        毒化值说明：旧版毒化为 1.5（对 v4.0 真地板 2.0 构成漂移）；v5.0 §2.3.1 后 F1
        真地板恰为 1.50 ⇒ 1.5 不再是漂移、锁会假绿。改毒化为 1.2（≠ 1.50，且与下方
        `test_config_payoff_floor_mismatch_raises` 的 config 侧毒化值同源），
        "漂移 ⇒ FloorViolation"的语义原样保留。
        """
        orig = dict(objective_floor.FLOORS["F1"])
        try:
            objective_floor.FLOORS["F1"]["value"] = 1.2   # ≠ 真地板 1.50（v5.0 §2.3.1）
            with self.assertRaises(R.FloorViolation):
                R.effective("universe_n")
            with self.assertRaises(R.FloorViolation):
                R.assert_floors_intact()
            with self.assertRaises(R.FloorViolation):
                R.stress_fee_kwargs()
        finally:
            objective_floor.FLOORS["F1"]["value"] = orig["value"]
        R.assert_floors_intact()

    def test_config_payoff_floor_mismatch_raises(self):
        """反向对照：只改 config 的赔率地板也必须被抓（防"改 config 绕过董事会"）。"""
        orig = config.VALIDATE_RULE["payoff_ratio_floor"]
        try:
            config.VALIDATE_RULE["payoff_ratio_floor"] = 1.2
            with self.assertRaises(R.FloorViolation):
                R.assert_floors_intact()
        finally:
            config.VALIDATE_RULE["payoff_ratio_floor"] = orig
        R.assert_floors_intact()

    def test_floor_field_in_delta_is_rejected_at_import(self):
        """已知答案对照：把某一级的 delta 换成底线字段，**import 期的自检必须抛错**。

        判据直接执行改过的模块源码（不是断言"代码里有个字符串"）——
        否则这条判据只是装饰（D-071：判据必须量被测行为，不能量注释）。
        """
        with open(R.__file__, encoding="utf-8") as f:
            src = f.read()
        poisoned = src.replace('4: {"min_expectancy_r": 0.15}',
                               '4: {"payoff_ratio": 1.5}')
        self.assertNotEqual(poisoned, src, "毒化替换没命中，判据会变成空转")
        ns = {"__name__": "poisoned_relax_ladder", "__file__": R.__file__}
        # 注意：exec 出来的是**另一个** FloorViolation 类对象，故只能按基类 + 类名断言。
        with self.assertRaises(RuntimeError) as ctx:
            exec(compile(poisoned, "<poisoned>", "exec"), ns)   # noqa: S102
        self.assertEqual(type(ctx.exception).__name__, "FloorViolation")
        self.assertIn("底线字段", str(ctx.exception))
        # 反向对照：未毒化的源码必须能正常执行完（否则上面的红是假红）
        ns2 = {"__name__": "clean_relax_ladder", "__file__": R.__file__}
        exec(compile(src, "<clean>", "exec"), ns2)               # noqa: S102
        self.assertEqual(ns2["LEVEL_DELTAS"][4]["min_expectancy_r"], 0.15)

    def test_no_level_delta_touches_floor_fields(self):
        """逐级普查：任何一级的 delta 都不得出现底线字段/底线键。"""
        for lv, d in R.LEVEL_DELTAS.items():
            for key in d:
                self.assertNotIn(key, R._FLOOR_FIELDS,
                                 "第 %d 级 delta 含底线字段 %r" % (lv, key))
                self.assertNotIn(key, objective_floor.FLOORS,
                                 "第 %d 级 delta 含底线键 %r" % (lv, key))
        self.assertEqual(sorted(R._FLOOR_FIELDS),
                         sorted(["payoff_ratio", "turnover_yr", "hold_days"]))


# ================================================================ 5. 成本安全轨（铁律 4）
class TestStressFeeNeverRelaxed(_Base):
    """**判据 4**：任何 level 下 `stress_fee_kwargs()` 都等于 cost_sensitivity 默认值。"""

    def test_every_level_returns_the_same_kwargs(self):
        import backtest_lib
        sig = inspect.signature(backtest_lib.cost_sensitivity)
        want = {"fee_mult": sig.parameters["fee_mult"].default,
                "slip_bps": sig.parameters["slip_bps"].default}
        self.assertEqual(want, {"fee_mult": 2.5, "slip_bps": 5.0},
                         "已知答案对照：cost_sensitivity 默认值被改了？")
        for level in range(0, R.TERMINAL_LEVEL + 1):
            self.write_state(level=level, terminal=(level >= R.TERMINAL_LEVEL))
            self.assertEqual(R.stress_fee_kwargs(), want,
                             "level=%d 时压力费被放宽了（铁律 4 绝对底线）" % level)
            # 压力费口径键本身也不得随级变化
            self.assertAlmostEqual(float(R.effective("stress_fee_bps")), 9.0,
                                   msg="level=%d 时 stress_fee_bps 变了" % level)

    def test_old_stress_fee_level_is_structurally_gone(self):
        """旧第 6 级「压力费 9→6」必须**结构上**不存在（不是被注释掉）。"""
        for lv, d in R.LEVEL_DELTAS.items():
            self.assertNotIn("stress_fee_bps", d,
                             "第 %d 级仍在放宽压力费口径" % lv)
            self.assertNotIn("stress_fee", " ".join(d),
                             "第 %d 级仍挂着压力费相关 delta：%r" % (lv, d))


# ================================================================ 6. fail-closed
class TestCorruptOrMissingState(_Base):
    def test_missing_state_is_level_zero_and_not_corrupt(self):
        st = R.load_state()
        self.assertEqual(st["level"], 0)
        self.assertFalse(st["corrupt"])
        self.assertFalse(st["exists"])

    def test_corrupt_state_fails_closed_to_baseline(self):
        with open(self.state_file, "w", encoding="utf-8") as f:
            f.write("{not json")
        R.clear_cache()
        st = R.load_state()
        self.assertTrue(st["corrupt"], "损坏必须被标出来，不能静默当成默认状态")
        self.assertEqual(st["level"], 0, "fail-closed：损坏 ⇒ 不认任何放宽")
        # 生效值回到 config 原值
        for k in ("universe_n", "inner_n_floor", "min_expectancy_r",
                  "universe_cycle_budget", "stress_fee_bps"):
            self.assertEqual(R.effective(k), R._baseline(k),
                             "损坏状态时 %r 必须回到 config 原值" % k)
        ok, why = R.should_advance(st, {"cycle": 10, "validated_count": 0,
                                        "promoted": 0})
        self.assertFalse(ok)
        self.assertIn("损坏", why)
        with self.assertRaises(R.LadderRefused):
            R.advance(st, "想推进", 10)
        with self.assertRaises(R.LadderRefused):
            R.rollback(st, "想回退", 10)
        # tick 不抛（它是每轮调用的写端）：返回 corrupt 摘要且不覆盖证据
        st2, note = R.tick(10, 0)
        self.assertIn("corrupt", note)
        self.assertTrue(R.load_state()["corrupt"])

    def test_corrupt_state_is_not_overwritten(self):
        """证据保留：损坏状态下 `save_state` 拒绝写，磁盘字节必须原样。"""
        with open(self.state_file, "w", encoding="utf-8") as f:
            f.write("{not json")
        with open(self.state_file, "rb") as f:
            before = f.read()
        R.clear_cache()
        st = R.load_state()
        with self.assertRaises(R.LadderRefused):
            R.save_state(st)
        with open(self.state_file, "rb") as f:
            after = f.read()
        self.assertEqual(after, before,
                         "损坏的状态文件不得被覆盖（保留证据给人工处置）")

    def test_non_dict_root_is_corrupt(self):
        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump([1, 2, 3], f)
        R.clear_cache()
        self.assertTrue(R.load_state()["corrupt"])

    def test_dsr_min_sharpe_before_level_5_is_explicitly_unavailable(self):
        info = R.effective("dsr_min_sharpe")
        self.assertFalse(info["available"])
        self.assertEqual(info["reason"], "not_relaxed")


# ================================================================ 7. 逐级语义
class TestLevelSemantics(_Base):
    def test_each_level_applies_its_delta(self):
        cases = {
            1: ("universe_n", 20),
            2: ("inner_n_floor", 20),
            4: ("min_expectancy_r", 0.15),
        }
        for level, (key, want) in cases.items():
            self.write_state(level=level)
            self.assertEqual(R.effective(key), want,
                             "第 %d 级：%s 应为 %r" % (level, key, want))

    def test_level_3_doubles_the_cycle_budget_from_live_config(self):
        """第 3 级 = `universe_cycle_budget ×2`，且**基数每次现读 config**。

        反控：把 config 改到 3 再算，必须是 6（不是 import 时的 2×0=0）。
        """
        old = config.UNIVERSE_CYCLE_BUDGET
        try:
            config.UNIVERSE_CYCLE_BUDGET = 3
            self.write_state(level=2)
            self.assertEqual(R.effective("universe_cycle_budget"), 3,
                             "第 2 级不得动预算")
            self.write_state(level=3)
            self.assertEqual(R.effective("universe_cycle_budget"), 6,
                             "第 3 级必须是 ×2")
            config.UNIVERSE_CYCLE_BUDGET = 0
            self.assertEqual(R.effective("universe_cycle_budget"), 0,
                             "0 = 全量，×2 仍是 0（不是把 0 夹成 1）")
        finally:
            config.UNIVERSE_CYCLE_BUDGET = old

    def test_level_3_reaches_select_for_cycle(self):
        """第 3 级必须真的改变 `select_for_cycle` 的每轮子集大小（消费点承重）。"""
        import universe
        old = (config.UNIVERSE_CYCLE_BUDGET, config.UNIVERSE_FIXED,
               config.UNIVERSE_MODE)
        try:
            config.UNIVERSE_CYCLE_BUDGET = 2
            config.UNIVERSE_FIXED = ["AUSDT", "BUSDT", "CUSDT", "DUSDT",
                                     "EUSDT", "FUSDT", "GUSDT", "HUSDT"]
            config.UNIVERSE_MODE = universe.MODE_FIXED
            self.write_state(level=0)
            self.assertEqual(len(universe.select_for_cycle(0)), 2)
            self.write_state(level=3)
            self.assertEqual(len(universe.select_for_cycle(0)), 4,
                             "第 3 级下每轮应搜 4 个标的（预算 ×2）")
        finally:
            (config.UNIVERSE_CYCLE_BUDGET, config.UNIVERSE_FIXED,
             config.UNIVERSE_MODE) = old

    def test_deltas_are_cumulative(self):
        """第 4 级必须同时带着 1/2/3 级的放宽（不是"只生效最后一级"）。"""
        old = config.UNIVERSE_CYCLE_BUDGET
        try:
            config.UNIVERSE_CYCLE_BUDGET = 3
            self.write_state(level=4)
            self.assertEqual(R.effective("universe_n"), 20)
            self.assertEqual(R.effective("inner_n_floor"), 20)
            self.assertEqual(R.effective("universe_cycle_budget"), 6)
            self.assertEqual(R.effective("min_expectancy_r"), 0.15)
            self.assertAlmostEqual(float(R.effective("stress_fee_bps")), 9.0,
                                   msg="任何级下压力费都不得变")
        finally:
            config.UNIVERSE_CYCLE_BUDGET = old

    def test_each_real_level_changes_something(self):
        """0..5 每一级都必须**真的改变点东西**（旧"加 15m"/"家族 3→5"是 noop，已删）。

        反控在同一个用例里：预算=0（全量）时第 3 级**确实是 noop**（×2 仍是全量）
        —— `_is_noop` 必须认得出来，否则 `advance` 会为一次没变化的"放宽"白等 30 轮。
        """
        old = config.UNIVERSE_CYCLE_BUDGET
        try:
            config.UNIVERSE_CYCLE_BUDGET = 3
            for lv in range(1, R.MAX_AUTO_LEVEL + 1):
                self.assertFalse(R._is_noop(lv),
                                 "第 %d 级是 noop —— 那就不该占一级（旧 D-128 的缺陷）" % lv)
                self.assertTrue(R._deltas_report(lv),
                                "第 %d 级的 deltas 报告为空" % lv)
            config.UNIVERSE_CYCLE_BUDGET = 0
            self.assertTrue(R._is_noop(3),
                            "全量预算下第 3 级（×2）不可改变任何东西 ⇒ 必须识别为 noop")
            for lv in (1, 2, 4, 5):
                self.assertFalse(R._is_noop(lv),
                                 "第 %d 级与预算无关，任何配置下都不该是 noop" % lv)
        finally:
            config.UNIVERSE_CYCLE_BUDGET = old


# ================================================================ 8. 第 1 级：条件级
class TestLevel1Degraded(_Base):
    """**判据 3**：排程桶只有 10 个标的时，advance 到 1 ⇒ 告警 + degraded + effective 仍是 10。"""

    def test_degraded_when_schedule_bucket_has_only_10_symbols(self):
        self.patch_universe_supply(["S%dUSDT" % i for i in range(10)], bars_ok=False)
        st = self.write_state(stall_streak=60)
        st = R.advance(st, "测试推进到第 1 级", 100)
        R.save_state(st)
        disk = R.load_state()
        self.assertEqual(disk["level"], 1, "条件不足不阻止级推进（只标 degraded）")
        deg = (disk.get("degraded") or {}).get("1")
        self.assertIsNotNone(deg, "条件不足必须把 degraded 原因写进状态文件")
        self.assertEqual(deg["reason"], "schedule_supply_10_lt_target_20")
        self.assertEqual(deg["detail"]["n_bucket"], 10)
        self.assertEqual(deg["detail"]["target_n"], 20)
        self.assertIn("action", deg, "degraded 必须给出恢复路径")
        self.assertEqual(R.effective("universe_n"), 10,
                         "条件不足时 effective 必须**仍是基线 10**，不得静默当已生效")
        self.assertTrue(any("degraded" in m and "schedule_supply_10_lt_target_20" in m
                            for m in self.log.msgs),
                        "必须有明确的 log.warning 说明缺什么：%r" % self.log.msgs[-3:])
        # history 也要留痕（不许只活在日志里）
        self.assertEqual(disk["history"][-1].get("degraded"),
                         "schedule_supply_10_lt_target_20")

    def test_available_when_supply_and_bars_are_ready(self):
        """反控：供给 20 个标的且行情就位 ⇒ 不 degraded，effective 真的是 20。"""
        self.patch_universe_supply(["S%dUSDT" % i for i in range(20)], bars_ok=True)
        st = self.write_state(stall_streak=60)
        st = R.advance(st, "测试推进到第 1 级", 100)
        R.save_state(st)
        disk = R.load_state()
        self.assertEqual(disk["level"], 1)
        self.assertFalse((disk.get("degraded") or {}).get("1"),
                         "条件已满足却记了 degraded")
        self.assertEqual(R.effective("universe_n"), 20)

    def test_recheck_clears_degraded_when_condition_recovers(self):
        """自愈：条件恢复后下一轮自动撤销 degraded（不留永久降级）。"""
        self.patch_universe_supply(["S%dUSDT" % i for i in range(10)], bars_ok=False)
        st = self.write_state(level=1, stall_streak=60,
                              degraded={"1": {"reason": "schedule_supply_10_lt_target_20",
                                              "detail": {}, "cycle": 1}})
        self.assertEqual(R.effective("universe_n"), 10)
        # 条件恢复
        self.patch_universe_supply(["S%dUSDT" % i for i in range(20)], bars_ok=True)
        st = R.recheck_degraded(st, 101)
        self.assertFalse((st.get("degraded") or {}).get("1"))
        R.save_state(st)
        self.assertEqual(R.effective("universe_n"), 20)


# ================================================================ 9. DSR 第 5 级
class TestDsrGate(_Base):
    def test_level_lt_5_uses_pvalue(self):
        self.write_state(level=4)
        self.assertTrue(R.dsr_pass(0.0, {"dsr_pvalue": 0.04}))
        self.assertFalse(R.dsr_pass(9.9, {"dsr_pvalue": 0.06}))

    def test_level_5_without_approval_behaves_exactly_like_level_0(self):
        """**判据 5 后半**：无 board 批准 ⇒ `dsr_pass` 与 level 0 逐项相同。"""
        self.write_state(level=5)
        info = R.effective("dsr_min_sharpe")
        self.assertFalse(info["available"])
        self.assertEqual(info["reason"], "board_not_approved")
        for pv in (0.0, 0.04, 0.05, 0.0501, 0.06, 0.99):
            self.assertEqual(R.dsr_pass(99.0, {"dsr_pvalue": pv}),
                             pv <= 0.05,
                             "无批准时 p=%r 的判定必须与 level 0 相同" % pv)

    def test_level_5_unmeasurable_threshold_rejects(self):
        self.write_state(level=5)
        self.approve_ladder5()
        # 没有快照 ⇒ 不可测量 ⇒ 否决
        info = R.effective("dsr_min_sharpe")
        self.assertFalse(info["available"])
        self.assertEqual(info["reason"], "no_pre_entry_snapshot")
        self.assertFalse(R.dsr_pass(99.0, {"dsr_pvalue": 0.0}),
                         "门槛算不出 ⇒ 必须否决（不得当成门槛消失）")

    def test_level_5_uses_pre_entry_p99_from_snapshot(self):
        self.approve_ladder5()
        self.write_ledger([float(i) for i in range(1000)])   # p99 = 989.01
        st = self.write_state(level=4, stall_streak=60, last_relax_cycle=1)
        st, note = R.tick(100, 0)                            # → level 5 + 抓快照
        self.assertEqual(st["level"], 5, note)
        info = R.effective("dsr_min_sharpe")
        self.assertTrue(info["available"], info)
        self.assertAlmostEqual(info["value"], 989.01, places=6)
        self.assertEqual(info["snapshot_cycle"], 100)
        self.assertTrue(R.dsr_pass(990.0, {"dsr_pvalue": 0.99}))
        self.assertFalse(R.dsr_pass(989.0, {"dsr_pvalue": 0.0}))

    def test_pre_entry_snapshot_excludes_the_current_candidate(self):
        """**判据 5 前半 + P1-2 自锁**：门槛必须来自**入场前**历史。

        构造：入场前历史 = 1000 条 `[0..999]`（p99=989.01）。随后**当前轮次**的试次
        在进入终审门**之前**被 `record_results` 写进台账（真实链路：backtest 步先记录）。
        这里写 2000 条 Sharpe=5000 的当前轮次试次 —— 若门槛现算，p99 会被当前轮次
        主导（实测跳到 5000.0）；快照口径下门槛仍是 989.01。
        另外顺带把旧口径 `max + 1σ` 的自锁钉死：门槛被候选自己顶到 5000 以上，
        候选自己过不去（P1-2 的棘轮）。
        """
        self.approve_ladder5()
        pre = [float(i) for i in range(1000)]
        self.write_ledger(pre)
        st = self.write_state(level=4, stall_streak=60, last_relax_cycle=1)
        st, _ = R.tick(100, 0)                               # 抓入场前快照
        self.assertEqual(st["level"], 5)

        # 当前轮次的试次进台账（门禁之前）
        self.write_ledger(pre + [5000.0] * 2000)
        live = R._hist_p99_now()
        self.assertGreaterEqual(live["p99"], 5000.0,
                                "现算口径确实已被当前轮次主导（live p99=%r）"
                                % live["p99"])
        # 旧口径 max+1σ：候选自己把门槛顶到它头上 ⇒ 自锁
        import trials_ledger
        agg = trials_ledger.aggregate()
        old_threshold = float(agg["max"]) + float(agg["sd_robust"])
        self.assertGreater(old_threshold, 5000.0,
                           "旧 max+1σ 门槛应被候选自己顶到 5000 以上（实测 %r）"
                           % old_threshold)
        self.assertFalse(5000.0 >= old_threshold, "旧口径下候选自己过不去 ⇒ 自锁")

        # 快照口径：门槛与当前轮次无关
        info = R.effective("dsr_min_sharpe")
        self.assertAlmostEqual(info["value"], 989.01, places=6)
        self.assertTrue(R.dsr_pass(5000.0, {"dsr_pvalue": 0.99}),
                        "入场前 p99 口径下，远高于历史的新候选必须能过")

    def test_snapshot_is_taken_before_the_gate_not_after(self):
        """时序判据：`tick()` 在**收尾**抓快照 ⇒ 下一轮门禁拿到的必是入场前历史。

        反控（同一用例内）：同一轮里"先抓快照再喂当前候选"与"先喂再抓"必须给出
        **不同**门槛 —— 证明快照的时序是承重的，不是摆设。
        """
        self.approve_ladder5()
        pre = [float(i) for i in range(1000)]
        self.write_ledger(pre)
        self.write_state(level=4, stall_streak=60, last_relax_cycle=1)
        st, _ = R.tick(100, 0)
        self.assertAlmostEqual(float(st["dsr_p99_snapshot"]["p99"]), 989.01, places=6)
        # 如果快照在这之后再抓（= 把当前轮次算进去），门槛会变
        self.write_ledger(pre + [5000.0] * 2000)
        later, _ = R.tick(101, 0)
        self.assertGreaterEqual(float(later["dsr_p99_snapshot"]["p99"]), 5000.0,
                                "下一轮抓的快照应已包含上一轮的历史（≥5000）")
        self.assertNotAlmostEqual(float(st["dsr_p99_snapshot"]["p99"]),
                                  float(later["dsr_p99_snapshot"]["p99"]),
                                  msg="两轮快照相同 ⇒ 时序判据是空转")

    def test_snapshot_sample_too_small_is_fail_closed(self):
        self.approve_ladder5()
        self.write_ledger([float(i) for i in range(10)])
        st = self.write_state(level=5, dsr_p99_snapshot={
            "p99": 9.0, "n_retained": 10, "n": 10, "cycle": 1})
        info = R.effective("dsr_min_sharpe")
        self.assertFalse(info["available"])
        self.assertEqual(info["reason"], "sample_too_small")
        self.assertFalse(R.dsr_pass(99.0, {"dsr_pvalue": 0.0}))

    def test_ledger_unreadable_is_fail_closed(self):
        self.approve_ladder5()
        orig = R._hist_p99_now
        R._hist_p99_now = lambda: {"p99": None, "reason": "ledger_unavailable"}
        try:
            self.write_state(level=5)
            st, _ = R.tick(100, 0)
            info = R.effective("dsr_min_sharpe")
            self.assertFalse(info["available"])
            self.assertEqual(info["reason"], "ledger_unavailable")
            self.assertFalse(R.dsr_pass(99.0, {"dsr_pvalue": 0.0}),
                             "台账不可读 ⇒ 必须否决（不是门槛消失）")
        finally:
            R._hist_p99_now = orig


# ================================================================ 10. 留痕与接线
class TestVisibilityAndAnchors(_Base):
    def test_advance_and_rollback_emit_warning_logs(self):
        st, stats = self.run_rounds(R.load_state(), 50, cycle=0)
        ok, why = R.should_advance(st, stats)
        st = R.advance(st, why, stats["cycle"])
        R.save_state(st)
        self.assertTrue(any("放宽阶梯推进" in m for m in self.log.msgs),
                        "放宽必须 log.warning 留痕，不许静默：%r" % self.log.msgs)
        st = R.rollback(st, "promoted>0", stats["cycle"] + 1)
        self.assertTrue(any("回退" in m for m in self.log.msgs))

    def test_consumption_anchors_still_present_in_target_files(self):
        """接线锚点漂移判据。

        本卡写域（`agent/universe.py`）的锚点：**逐字**在场。
        B 卡写域（`agent/nodes/evolve_gate.py`）的锚点：`needles` 关键词全部在场
        —— B 卡正在改那个文件，逐字锚点会因正常改动假红（判据必须量"接线是否还在"，
        不是量"文案有没有变"）。
        """
        self.assertGreaterEqual(len(R.CONSUMPTION_POINTS), 6)
        for p in R.CONSUMPTION_POINTS:
            path = os.path.join(TRADING, p["file"].replace("/", os.sep))
            self.assertTrue(os.path.exists(path), "接线目标不存在：%s" % path)
            with open(path, encoding="utf-8") as f:
                src = f.read()
            needles = p.get("needles") or []
            self.assertTrue(needles, "锚点 %s 没有 needles" % p["file"])
            for nd in needles:
                self.assertIn(nd, src,
                              "接线锚点消失（%s）：%r 不在文件里 —— "
                              "该消费点被删或被改回原样" % (p["file"], nd))
            self.assertIn("why", p)
            if p.get("owner") == "D-129-A":
                self.assertIn(p["old"], src,
                              "本卡写域的逐字锚点不在文件里（%s）：%r"
                              % (p["file"], p["old"]))

    def test_inner_n_baseline_matches_gate_and_regime_eval(self):
        """`inner_n` 地板基线不得与两处真源漂移（本模块不 import 它们，靠判据锁）。"""
        import evolve_gate
        import regime_eval
        self.assertEqual(R.effective("inner_n_floor"), evolve_gate.REGIME_MIN_INNER_N)
        self.assertEqual(R.effective("inner_n_floor"), regime_eval.MIN_INNER_N)

    def test_dsr_pvalue_baseline_matches_gate_source(self):
        """`dsr_pvalue` 基线 0.05 必须与终审门源码里的字面量/接线一致。"""
        path = os.path.join(TRADING, "agent", "nodes", "evolve_gate.py")
        with open(path, encoding="utf-8") as f:
            src = f.read()
        _literal = 'dsr_result["dsr_pvalue"] > %s' % R._DSR_PVALUE_BASE
        _wired = "_relax.dsr_pass(" in src
        # 上膛前后都认：未接线时看字面量，已接线时看 dsr_pass 调用。
        self.assertTrue(_literal in src or _wired,
                        "终审门的 DSR 判定既无字面量基线、也无 dsr_pass 接线 —— "
                        "门已被绕过或阈值漂移到无法追溯")

    def test_state_file_is_only_written_by_save_state(self):
        """`observe/advance/rollback/recheck` 都不得自己落盘（落盘只在 `save_state`）。"""
        st, stats = self.run_rounds(R.load_state(), 50, cycle=0)
        ok, why = R.should_advance(st, stats)
        st = R.advance(st, why, stats["cycle"])
        self.assertFalse(os.path.exists(self.state_file),
                         "advance 不得自己写盘（否则收敛点无法原子提交）")
        st = R.recheck_degraded(st, stats["cycle"])
        self.assertFalse(os.path.exists(self.state_file))
        R.save_state(st)
        self.assertTrue(os.path.exists(self.state_file))

    def test_module_docstring_documents_why_new_file(self):
        """AGENTS.md §1.3：新建模块必须写明「为什么不能扩展既有 X」。"""
        doc = R.__doc__ or ""
        for need in ("ceo_controls", "board_request", "objective_floor",
                     "trials_ledger"):
            self.assertIn(need, doc, "docstring 必须点名既有模块 %r 及为何不扩展" % need)


if __name__ == "__main__":
    unittest.main(verbosity=2)
