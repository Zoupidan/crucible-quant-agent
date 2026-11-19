# -*- coding: utf-8 -*-
"""D-129 判据：**门禁链同源** + **三条底线进终审执法**（HANDOFF_20261103 §10 P0-2 / P0-3）。

本文件逐条对应 task-2 的验收判据：

| 判据 | 用例类 | 断言的核心 |
|---|---|---|
| 1 level=0 行为不变 | `TestLevelZeroBaseline` | 生效阈值 **逐值等于** `config` / 基线常量；`entry_e_gate` 判决与理由逐字一致（A/B 见 `docs/evidence_d129_gates.md`） |
| 2 `inner_n=25` | `TestInnerNFloorFollowsLadder` | level 0 被 `inner_n_too_small` 拦（降级回旧口径）；level 2（地板 20）**放行** |
| 3 `E=0.17` | `TestEGateFollowsLadder` | level 0 被 E 门拦；level 4（0.15）放行，**且能走到 `_final_gate` 并通过** |
| 4 底线执法 | `TestFloorGateInFinalGate` | `turnover_yr=200` 被 F2 拒、`hold_days=9` 被 F3 拒、F1 缺失（UNKNOWN）被拒、三项全过 ⇒ 放行；`check()` 抛异常 ⇒ fail-closed |
| 5 文案与判据同源 | `TestWordingMatchesEffectiveThreshold` | 告警打印**生效**地板（Level 2 下是 20 不是 30）；判定行带生效 E 门 |
| 6 全绿 | 全部 | — |

另有 `TestFloorViewBridge`（`_floor_view` 字段名桥接的等价性与"不覆盖"）与
`TestSourceLocks`（源码级锁：判定处不得再用常量 ⇒ **回退必红**）。

**只读纪律**：侧车写在 `tempfile.mkdtemp()`；放宽阶梯状态写进临时
`RELAX_STATE_PATH`；`_final_gate` 的重依赖（取数/DSR/置换/时间外推/锁定集/台账写入/
结构核验/风控覆盖）全部换成确定性桩 —— 与 `tests/test_regime_gate.py` 同一套桩思路
（本文件自带一份，避免跨文件耦合）。**绝不写真实 `backtests/` 与 `evolution/`。**
"""
import contextlib
import inspect
import json
import logging
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
AGENT = os.path.join(TRADING, "agent")
for _p in (AGENT, os.path.join(AGENT, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import backtest_lib  # noqa: E402
import ceo_controls  # noqa: E402
import challenge  # noqa: E402
import combo_structure  # noqa: E402
import config  # noqa: E402
import evolve_gate  # noqa: E402
import objective_floor  # noqa: E402
import optimize  # noqa: E402
import regime_eval  # noqa: E402
import relax_ladder  # noqa: E402
import template_breaker  # noqa: E402
import trials_ledger  # noqa: E402

#: 本文件专用的轮次（高位，避免与真实 `backtests/` 撞目录）
CYCLE = 990129


@contextlib.contextmanager
def _capture(logger_name, level=logging.INFO):
    """收集指定 logger 的日志消息（比 `assertLogs` 稳：不会因异常中断而误判）。"""
    lg = logging.getLogger(logger_name)
    recs = []

    class _H(logging.Handler):
        def emit(self, record):
            recs.append(record.getMessage())

    handler = _H()
    old_level = lg.level
    lg.addHandler(handler)
    lg.setLevel(level)
    try:
        yield recs
    finally:
        lg.removeHandler(handler)
        lg.setLevel(old_level)


def _code_only(fn):
    """函数源码里的**代码行**（去掉 docstring 与 `#` 注释）。

    源码级锁必须只看代码：本项目的 docstring 会**如实引用**被替换掉的旧文本
    （`MIN_INNER_N` / `VALIDATE_RULE["min_expectancy_r"]`），若连注释一起搜，
    「已经改读生效值」与「没改」会被判成同一结果（D-071 同型）。
    """
    src = inspect.getsource(fn)
    parts = src.split('"""')
    if len(parts) >= 3:                 # def 行 + docstring + 其余
        src = parts[0] + '"""'.join(parts[2:])
    return "\n".join(ln.split("#", 1)[0] for ln in src.splitlines())


def _cand(**over):
    """一条"其余门禁全过"的候选（与 `tests/test_regime_gate.py::_cand` 同形）。

    **D-129 新增 `turnover_yr`**：董事会 F2（年化换手 ≥ 250，v5.0 §2.3.1 锚定值，
    D-129 期为 300）从此真的执法，
    夹具必须携带**该公司已在生产口径上度量到**的证据（`turnover_yr = trades/years`
    = `trades_per_year`，见 `evolve_gate._floor_view` 的注释），否则门禁 4d 按
    "UNKNOWN 一票否决"拒绝它 —— 那不是放宽判据，是这条夹具过去缺了证据。

    其余取值刻意让 E/TPY/Payoff/R2/RF/CPCV/OOS/置换/WF/成本/锁定集全部过线，
    这样任何失败都只可能来自被测的那一道门（测试即规格：一条断言只钉一个变量）。
    """
    r = {
        "template": "factor_combo",
        "symbol": "XRPUSDT",
        "tf": "4h",
        "params": {"state_gate": "trend_up",
                   "factors": [{"name": "f_trend_1"}, {"name": "f_vol_2"}]},
        "trades": 110,
        "trades_per_year": 200.0,
        "turnover_yr": 400.0,
        "win_rate": 0.55,
        "payoff_ratio": 2.50,
        "is_sharpe": 1.20,
        "sharpe": 1.20,
        "years": 1.0,
        "equity_r2": 0.90,
        "recovery_factor": 2.0,
        "cpcv_ratio": 0.80,
        "oos_sharpe": 1.20,
        "oos_win_rate": 0.55,
        "oos_payoff_ratio": 2.50,
        "oos_trades": 20,
        "return_skewness": 0.0,
        "return_kurtosis": 3.0,
        "excess_sharpe": 0.10,
        "pos_slope_ratio": 0.90,
        "worst_trade": -0.01,
        "max_consec_stops": 2,
        "perm_p": 0.01,
        "wf_pos_ratio": 0.90,
        "avg_win": 0.05,
        "avg_loss": -0.02,
    }
    r.update(over)
    return r


def _state(**over):
    st = {"cycle": CYCLE, "tested_count": 100, "locked_tested": {},
          "locked_tested_regions": {}, "locked_region_nb_visits": {}}
    st.update(over)
    return st


@contextlib.contextmanager
def _stub_gate_deps():
    """把 `_final_gate` 的重依赖替换成确定性桩（只隔离被测逻辑，不改任何判据）。"""
    dsr_diag = {"n_trials": 2500, "n_from_ledger": 2500, "n_from_tested_count": 0,
                "n_floor": 2500, "var_trials": 0.5, "var_measured": 0.5,
                "var_source": "test", "var_floor": 0.5,
                "var_floored_to_floor": False, "n_retained": 2500, "n_pruned": 0,
                "expected_max_sr": 2.0}
    _cost = {"flips_negative": False, "oos_base": 0.10, "oos_stress": 0.05,
             "stress_fee_bps": 9.0}
    with mock.patch.object(evolve_gate, "_load_rows",
                           return_value=([{"close": 1.0}] * 60, "")):
        with mock.patch.object(combo_structure, "structural_credibility",
                               return_value={"k_eff": 1.0, "credibility": 0.6,
                                             "n": 2, "tags": [], "reasons": []}):
            with mock.patch.object(trials_ledger, "derive_dsr_inputs",
                                   return_value=(2500, 0.5, dsr_diag)):
                with mock.patch.object(trials_ledger, "record_discard",
                                       return_value=None):
                    with mock.patch.object(template_breaker, "record_rejection",
                                           return_value=None):
                        with mock.patch.object(ceo_controls, "risk_rule",
                                               return_value={}):
                            with mock.patch.object(
                                    backtest_lib, "deflated_sharpe_ratio",
                                    return_value={"dsr_pvalue": 0.01,
                                                  "deflated_sharpe": 1.0,
                                                  "expected_max_sr": 2.0}):
                                with mock.patch.object(
                                        backtest_lib, "permutation_pvalue",
                                        return_value=0.01):
                                    with mock.patch.object(
                                            backtest_lib, "walk_forward",
                                            return_value=[{"ret": 0.01}] * 4):
                                        with mock.patch.object(
                                                backtest_lib, "run_backtest",
                                                return_value={"sharpe": 1.0,
                                                              "total_return": 0.1}):
                                            with mock.patch.object(
                                                    backtest_lib,
                                                    "cost_sensitivity",
                                                    return_value=_cost):
                                                yield


class _Base(unittest.TestCase):
    """临时目录 + 放宽阶梯状态隔离 + 侧车写入（全部落在 tmp）。"""

    maxDiff = None

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d129_gate_floor_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        # 放宽阶梯状态：RELAX_STATE_PATH 只在临时目录（生产是 evolution/relax_state.json）
        self._old_relax = os.environ.get("RELAX_STATE_PATH")
        self._old_state = os.environ.get("DSH_STATE_DIR")
        os.environ["RELAX_STATE_PATH"] = os.path.join(self.tmp, "relax_state.json")
        os.environ["DSH_STATE_DIR"] = self.tmp
        relax_ladder.clear_cache()
        self.addCleanup(self._restore_env)
        # 侧车路径：`regime_eval.sidecar_path` 动态读 `config.D_BACKTESTS`；
        # `evolve_gate` 在 import 时已绑定同名常量 ⇒ 两处都要 patch。
        self._p_cfg = mock.patch.object(config, "D_BACKTESTS", Path(self.tmp))
        self._p_cfg.start()
        self.addCleanup(self._p_cfg.stop)
        self._old_eg_dbt = evolve_gate.D_BACKTESTS
        evolve_gate.D_BACKTESTS = self.tmp
        self.addCleanup(self._restore_eg_dbt)
        # fail-open 告警去重（模块级状态，用例之间必须隔离）
        regime_eval._ENTRY_WARN["cycle"] = object()
        regime_eval._ENTRY_WARN["done"] = set()
        evolve_gate._REGIME_WARN["cycle"] = object()
        evolve_gate._REGIME_WARN["done"] = set()
        evolve_gate._REGIME_SIDECAR_ID["cycle"] = object()
        evolve_gate._REGIME_SIDECAR_ID["sha1"] = None

    def _restore_env(self):
        for k, v in (("RELAX_STATE_PATH", self._old_relax),
                     ("DSH_STATE_DIR", self._old_state)):
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        relax_ladder.clear_cache()

    def _restore_eg_dbt(self):
        evolve_gate.D_BACKTESTS = self._old_eg_dbt

    # ---------- 夹具 ----------

    def set_level(self, level):
        """把放宽阶梯设到指定级（写临时状态文件；level 0 ⇒ 删文件 = 生产初始态）。"""
        path = os.environ["RELAX_STATE_PATH"]
        if int(level) <= 0:
            if os.path.exists(path):
                os.remove(path)
            relax_ladder.clear_cache()
            self.assertEqual(relax_ladder.load_state()["level"], 0)
            return
        st = relax_ladder.load_state()
        st["level"] = int(level)
        st["last_relax_cycle"] = 1
        st["since_cycle"] = 1
        relax_ladder.save_state(st)
        relax_ladder.clear_cache()
        self.assertEqual(relax_ladder.load_state()["level"], int(level))

    def _write_sidecar(self, items=(), cycle=CYCLE, classifier="factor_combo"):
        d = Path(self.tmp) / ("c%03d" % int(cycle))
        d.mkdir(parents=True, exist_ok=True)
        p = d / "regime_eval.json"
        p.write_text(json.dumps({"cycle": cycle, "classifier": classifier,
                                 "items": list(items)}, ensure_ascii=False),
                     encoding="utf-8")
        return p

    def _item(self, r, inner_e=0.30, inner_n=1354, status="ok", idx=0):
        """侧车条目：key 用 `regime_eval.base_key` 动态生成（不手抄键格式）。"""
        return {
            "key": "%s#%d" % (regime_eval.base_key(r), idx),
            "gate": "trend_up", "inner_n": inner_n, "outer_n": 787,
            "inner_pf": 1.83, "outer_pf": 0.87, "inner_E": inner_e,
            "inner_tpy": 1189.7, "inner_tpy_norm": 1189.7,
            "specificity_ok": True, "status": status, "note": "",
        }


# ================================================================ 判据 1：level=0 不变
class TestLevelZeroBaseline(_Base):
    """level=0 ⇒ 生效阈值**逐值**等于它自己的真源（= 改前行为）。"""

    def test_effective_inner_n_floor_equals_level0_baseline(self):
        self.set_level(0)
        self.assertEqual(regime_eval.effective_inner_n_floor(),
                         regime_eval.MIN_INNER_N)
        self.assertEqual(regime_eval.effective_inner_n_floor(), 30)

    def test_effective_e_gate_equals_config(self):
        self.set_level(0)
        self.assertEqual(regime_eval.effective_min_expectancy_r(),
                         float(config.VALIDATE_RULE["min_expectancy_r"]))
        self.assertEqual(regime_eval.effective_min_expectancy_r(), 0.20)

    def test_level0_module_constants_preserved_for_compat(self):
        """模块级常量保留为 level-0 基线（既有测试/文档引用它们）。"""
        self.assertEqual(challenge.E_GATE, 0.20)
        self.assertEqual(optimize.E_GATE, 0.20)
        self.assertEqual(evolve_gate.REGIME_MIN_INNER_N, 30)
        self.assertEqual(regime_eval.MIN_INNER_N, 30)

    def test_level0_entry_gate_verdict_is_baseline(self):
        """level 0：`inner_n=30`（恰在地板上）⇒ 用条件内 E；`inner_n=29` ⇒ 降级旧口径。"""
        r = _cand()
        self.set_level(0)
        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=30)])
        _p, info = regime_eval.entry_e_gate(
            r, CYCLE, legacy_e=challenge._expected_payoff(r), node="challenge")
        self.assertEqual(info["mode"], "regime")
        self.assertTrue(_p, info)

        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=29)])
        regime_eval._ENTRY_WARN["cycle"] = object()
        _p2, info2 = regime_eval.entry_e_gate(
            r, CYCLE, legacy_e=challenge._expected_payoff(r), node="challenge")
        self.assertEqual(info2["mode"], "legacy")
        self.assertEqual(info2["reason"], "inner_n_too_small")

    def test_level0_floor_gate_passes_a_fully_evidence_candidate(self):
        """三条底线的证据齐备 ⇒ 门禁 4d 在 level 0 不改变判决（放行）。"""
        self.set_level(0)
        r = _cand()
        with _stub_gate_deps():
            info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNotNone(info, why)
        self.assertEqual(why, "pass")


# ================================================================ 判据 2：inner_n 地板
class TestInnerNFloorFollowsLadder(_Base):
    """`inner_n=25`：level 0 拦、level 2 放行（放宽阶梯第 2 级 = 地板 30→20）。"""

    def _entry(self, r, cycle=CYCLE):
        return regime_eval.entry_e_gate(
            r, cycle, legacy_e=challenge._expected_payoff(r), node="challenge")

    def test_level0_inner_n_25_is_below_baseline_floor(self):
        """must-pass（level 0 基线）：25 < 30 ⇒ `inner_n_too_small`，降级回旧口径。"""
        r = _cand()
        self.set_level(0)
        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=25)])
        _p, info = self._entry(r)
        self.assertEqual(info["reason"], "inner_n_too_small")
        self.assertEqual(info["mode"], "legacy")

    def test_level2_inner_n_25_is_accepted(self):
        """**must-fail（回退必红）**：第 2 级地板 20 ⇒ 25 笔可用 ⇒ 用条件内 E 放行。

        回退 `_item_for` 到 `MIN_INNER_N` 常量 ⇒ 这里会退回 legacy/FAIL。
        """
        r = _cand(win_rate=0.25, payoff_ratio=2.6, profit_factor=0.87)
        self.assertAlmostEqual(challenge._expected_payoff(r), -0.10, places=6,
                               msg="夹具前提：全样本 E=-0.10 ⇒ 旧口径必拒")
        self.set_level(0)
        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=25)])
        _p0, info0 = self._entry(r)
        self.assertEqual(info0["mode"], "legacy")
        self.assertFalse(_p0, "level 0：25<30 ⇒ 只能走旧口径，而旧口径 E=-0.10 ⇒ 拒")

        self.set_level(2)
        self.assertEqual(regime_eval.effective_inner_n_floor(), 20)
        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=25)])
        _p2, info2 = self._entry(r)
        self.assertEqual(info2["mode"], "regime", info2)
        self.assertTrue(_p2, info2)
        self.assertEqual(info2["inner_E"], 0.30)

    def test_level2_inner_n_19_still_below_floor(self):
        """地板 20 不是"取消地板"：19 笔仍须降级（方向对照，防放宽过头）。"""
        r = _cand()
        self.set_level(2)
        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=19)])
        _p, info = self._entry(r)
        self.assertEqual(info["reason"], "inner_n_too_small")

    def test_final_gate_regime_floor_follows_ladder(self):
        """终审门（`evolve_gate._regime_gate_decision`）读同一个地板。"""
        r = _cand()
        self.set_level(0)
        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=25)])
        d0 = evolve_gate._regime_gate_decision(
            _state(), r, evolve_gate.population.key_of(
                {"template": r["template"], "symbol": r["symbol"],
                 "tf": r["tf"], "params": r["params"]}))
        self.assertEqual(d0["mode"], "legacy")
        self.assertEqual(d0["reason"], "inner_n_too_small")

        self.set_level(2)
        evolve_gate._REGIME_WARN["cycle"] = object()
        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=25)])
        d2 = evolve_gate._regime_gate_decision(
            _state(), r, evolve_gate.population.key_of(
                {"template": r["template"], "symbol": r["symbol"],
                 "tf": r["tf"], "params": r["params"]}))
        self.assertEqual(d2["mode"], "regime", d2)
        self.assertTrue(d2["pass_"])

    def test_effective_floor_per_level(self):
        # 只钉到第 4 级：第 5/6 级由 `relax_ladder` 的状态机与董事会审批管
        # （A 卡正在改级定义，本文件**不**复制它的级表；第 2/4 级是本任务的定义）。
        want = {0: 30, 1: 30, 2: 20, 3: 20, 4: 20}
        for level, floor in want.items():
            self.set_level(level)
            self.assertEqual(regime_eval.effective_inner_n_floor(), floor,
                             "第 %d 级地板应为 %d" % (level, floor))


# ================================================================ 判据 3：E 门
class TestEGateFollowsLadder(_Base):
    """`E=0.17`：level 0 拦、level 4（0.15）放行，且能一路走到 `_final_gate` 通过。

    `wr=0.39, payoff=2.0 ⇒ E = 0.39*2.0 - 0.61 = +0.17`：
      · 低于 level 0 的 0.20 ⇒ 旧行为必拒；
      · 高于 level 4 的 0.15 ⇒ 放宽后放行；
      · 赔率 2.0 仍满足门禁 4b 的地板（v5.0 §2.3.1：1.50，D-129 期恰为 2.0）
        ⇒ 不会被我改动过的其它门干扰。
    """

    E017 = {"win_rate": 0.39, "payoff_ratio": 2.0,
            "oos_win_rate": 0.39, "oos_payoff_ratio": 2.0,
            "avg_win": 0.04, "avg_loss": -0.02}

    def test_fixture_premise_e_is_017(self):
        r = _cand(**self.E017)
        self.assertAlmostEqual(challenge._expected_payoff(r), 0.17, places=6)
        self.assertAlmostEqual(optimize._net_expected_payoff(r), 0.17, places=6)

    def test_effective_e_gate_per_level(self):
        # 同上：只钉 0~4（第 4 级 0.20→0.15 是本任务的定义；5/6 级由 A 卡的级表管）
        want = {0: 0.20, 1: 0.20, 2: 0.20, 3: 0.20, 4: 0.15}
        for level, gate in want.items():
            self.set_level(level)
            self.assertAlmostEqual(regime_eval.effective_min_expectancy_r(), gate,
                                   places=9, msg="第 %d 级 E 门" % level)

    def test_challenge_and_optimize_share_one_implementation(self):
        for level in (0, 4):
            self.set_level(level)
            want = regime_eval.effective_min_expectancy_r()
            self.assertEqual(challenge._e_gate(), want)
            self.assertEqual(optimize._e_gate(), want)

    def test_level0_entry_gate_rejects_e_017(self):
        r = _cand(**self.E017)
        self.set_level(0)
        self._write_sidecar([self._item(r, inner_e=0.17, inner_n=400)])
        _p, info = regime_eval.entry_e_gate(
            r, CYCLE, legacy_e=challenge._expected_payoff(r), node="challenge")
        self.assertFalse(_p, info)
        self.assertEqual(info["verdict"], "FAIL")
        self.assertIn("inner_E=0.170<0.20", info["reason"])

    def test_level4_entry_gate_releases_e_017(self):
        """**must-fail（回退必红）**：第 4 级 E 门 0.15 ⇒ 0.17 放行。

        回退 `entry_e_gate` 到 `VALIDATE_RULE` 直读 ⇒ 这里退回 FAIL。
        """
        r = _cand(**self.E017)
        self.set_level(4)
        self._write_sidecar([self._item(r, inner_e=0.17, inner_n=400)])
        _p, info = regime_eval.entry_e_gate(
            r, CYCLE, legacy_e=challenge._expected_payoff(r), node="challenge")
        self.assertTrue(_p, info)
        self.assertEqual(info["verdict"], "PASS")

    def test_level4_e_017_reaches_and_passes_final_gate(self):
        """判据 3 的完整形态：0.15<=E<0.20 的候选**能到** `_final_gate` 并放行。"""
        r = _cand(**self.E017)
        self.set_level(4)
        self._write_sidecar([self._item(r, inner_e=0.17, inner_n=400)])
        with _stub_gate_deps():
            info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNotNone(info, why)
        self.assertEqual(why, "pass")

    def test_level0_e_017_is_rejected_at_final_gate(self):
        """方向对照：同一个候选在 level 0 必须被终审的 E 门拒（说明放宽是真的生效了）。"""
        r = _cand(**self.E017)
        self.set_level(0)
        self._write_sidecar([self._item(r, inner_e=0.17, inner_n=400)])
        with _stub_gate_deps():
            info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertIn("数学期望不足", why)


# ================================================================ 判据 4：底线执法
class TestFloorGateInFinalGate(_Base):
    """`_final_gate` 门禁 4d：三条底线 `any_fail` **或** `UNKNOWN` ⇒ 拒绝。"""

    def _gate(self, r, level=0):
        self.set_level(level)
        with _stub_gate_deps():
            return evolve_gate._final_gate(_state(), r)

    # ---------- must-pass：三项全过 ⇒ 放行 ----------

    def test_all_floors_pass_released(self):
        info, why = self._gate(_cand())
        self.assertIsNotNone(info, why)
        self.assertEqual(why, "pass")

    def test_floor_fields_are_the_only_thing_blocking(self):
        """同一候选只把 F2 打穿 ⇒ 判决从放行变拒绝（单变量对照）。"""
        self.assertIsNotNone(self._gate(_cand())[0])
        info, why = self._gate(_cand(turnover_yr=40.0))
        self.assertIsNone(info)
        self.assertIn("三条底线未过", why)

    # ---------- must-fail：F2 / F3 / UNKNOWN ----------

    def test_turnover_200_rejected_by_f2(self):
        """治理锁（宪法 §93 D-129 / R3 2026-11-18）：F2 地板必须在终审门 4d 真实执法。

        R3 修订：F2 锚由 250 下调至 52.0（至少每周 1 笔往返交易基线）。
        测试低于地板的 turnover_yr=40.0（< 52），确认 F2 地板仍在终审门执法并由
        objective_floor 真源提供拒因文案。
        """
        info, why = self._gate(_cand(turnover_yr=40.0))
        self.assertIsNone(info)
        self.assertIn("高换手", why)          # 文案由 objective_floor 提供
        self.assertIn("底线 52", why)         # R3：F2 = 52.0（原 250）

    def test_hold_days_9_rejected_by_f3(self):
        info, why = self._gate(_cand(hold_days=9.0))
        self.assertIsNone(info)
        self.assertIn("周内持仓", why)
        self.assertIn("底线 7", why)

    def test_f1_unknown_rejected(self):
        """F1 度量缺失 ⇒ **UNKNOWN 一票否决**（不是"不适用"）。

        必须让候选处于 `regime` 模式（侧车给出 inner_E）：否则旧口径的
        "全样本 E" 会先一步拒（那是门禁 4，不是本条要测的门禁 4d）。
        """
        r = _cand()
        r.pop("payoff_ratio")           # F1 的唯一读数源；oos_payoff_ratio 仍在
        self.set_level(0)
        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=400)])
        info, why = self._gate(r)
        self.assertIsNone(info)
        self.assertIn("三条底线未过", why)
        self.assertIn("payoff_ratio", why)
        self.assertIn("度量不到", why)

    def test_f2_unknown_rejected(self):
        """既无 `turnover_yr` 也无 `trades_per_year` ⇒ F2 UNKNOWN ⇒ 拒。"""
        r = _cand()
        r.pop("turnover_yr")
        r.pop("trades_per_year")
        info, why = self._gate(r)
        self.assertIsNone(info)
        self.assertIn("三条底线未过", why)
        self.assertIn("turnover_yr", why)

    def test_check_raises_is_fail_closed(self):
        """否决门读不到依赖 ⇒ 拒绝并留痕（D-110 方向：不得 fail-open）。"""
        self.set_level(0)
        r = _cand()
        with _stub_gate_deps():
            with mock.patch.object(evolve_gate.objective_floor, "check",
                                   side_effect=RuntimeError("floor down")):
                with _capture("evolve", logging.WARNING) as recs:
                    info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info, "依赖不可读必须 fail-closed 拒绝")
        self.assertIn("不可度量", why)
        self.assertTrue(any("floor_unreadable" in m for m in recs), recs)

    # ---------- 审计行 ----------

    def test_floor_log_line_names_cyc_key_and_three_floors(self):
        self.set_level(0)
        r = _cand(turnover_yr=40.0)
        with _stub_gate_deps():
            with _capture("evolve", logging.WARNING) as recs:
                evolve_gate._final_gate(_state(), r)
        lines = [m for m in recs if m.startswith("[FLOOR] ")]
        self.assertEqual(len(lines), 1, recs)
        line = lines[0]
        self.assertIn("cyc=%d" % CYCLE, line)
        self.assertIn("key=", line)
        self.assertIn("F1=PASS", line)
        self.assertIn("F2=FAIL", line)
        self.assertIn("F3=PASS", line)
        self.assertIn("高换手", line)

    def test_floor_log_line_on_pass_is_info_and_names_all_three(self):
        self.set_level(0)
        r = _cand()
        with _stub_gate_deps():
            with _capture("evolve", logging.INFO) as recs:
                evolve_gate._final_gate(_state(), r)
        lines = [m for m in recs if m.startswith("[FLOOR] ")]
        self.assertEqual(len(lines), 1, recs)
        self.assertIn("F1=PASS", lines[0])
        self.assertIn("F2=PASS", lines[0])
        self.assertIn("F3=PASS", lines[0])

    # ---------- 顺序：底线门在 DSR 之前 ----------

    def test_floor_gate_runs_before_dsr(self):
        """F2 打穿的候选必须给出**底线**理由，而不是先烧 DSR 再报 DSR 理由。"""
        self.set_level(0)
        r = _cand(turnover_yr=40.0)
        with _stub_gate_deps():
            with mock.patch.object(backtest_lib, "deflated_sharpe_ratio",
                                   return_value={"dsr_pvalue": 0.99,
                                                 "deflated_sharpe": 0.0,
                                                 "expected_max_sr": 9.0}):
                _info, why = evolve_gate._final_gate(_state(), r)
        self.assertIn("三条底线未过", why)
        self.assertNotIn("DSR", why)

    def test_floor_reject_is_recorded_for_audit(self):
        self.set_level(0)
        r = _cand(turnover_yr=40.0)
        st = _state()
        with _stub_gate_deps():
            evolve_gate._final_gate(st, r)
        self.assertTrue(st.get("rejected_at_gate"), "拒绝必须记账（可审计）")


# ================================================================ 别名桥接
class TestFloorViewBridge(_Base):
    """`_floor_view`：只做**字段名映射**（`turnover_yr` ← `trades_per_year`），不改值。"""

    def test_missing_turnover_yr_is_bridged_and_f2_passes(self):
        """`{trades:360, years:0.9}`（turnover=400）且**不含** `turnover_yr` ⇒ F2=PASS。

        400 这个数**不是**测试自己算出来的第二套口径：它由
        `trials_ledger._cost_fields(360, 0.9)` 给出（生产写端同一实现）。
        """
        turnover, _drag = trials_ledger._cost_fields(360, 0.9)
        self.assertAlmostEqual(turnover, 400.0, places=3)   # 360/0.9
        r = {"payoff_ratio": 2.5, "trades": 360, "years": 0.9,
             "trades_per_year": turnover}
        self.assertNotIn("turnover_yr", r)
        raw = objective_floor.check(r)
        self.assertEqual(raw["F2"]["status"], objective_floor.UNKNOWN,
                         "原样传入 ⇒ F2 度量不到（这就是别名存在的理由）")
        view = evolve_gate._floor_view(r)
        self.assertEqual(objective_floor.check(view)["F2"]["status"],
                         objective_floor.PASS)
        self.assertAlmostEqual(view["turnover_yr"], turnover, places=3)

    def test_existing_turnover_yr_is_not_overwritten(self):
        """显式 `turnover_yr=40`（不合格）不得被 `trades_per_year=400` 覆盖 ⇒ F2=FAIL。"""
        r = {"payoff_ratio": 2.5, "trades": 360, "years": 0.9,
             "trades_per_year": 400.0, "turnover_yr": 40.0}
        view = evolve_gate._floor_view(r)
        self.assertEqual(view["turnover_yr"], 40.0, "已有字段不得被覆盖")
        self.assertEqual(objective_floor.check(view)["F2"]["status"],
                         objective_floor.FAIL)
        self.assertEqual(objective_floor.check(r)["F2"]["status"],
                         objective_floor.FAIL)

    def test_bridge_returns_copy_and_does_not_mutate_input(self):
        r = {"trades_per_year": 400.0, "payoff_ratio": 2.5}
        view = evolve_gate._floor_view(r)
        self.assertNotIn("turnover_yr", r, "不得改写调用方的候选字典")
        self.assertIsNot(view, r)
        self.assertEqual(view["turnover_yr"], 400.0)

    def test_bridge_tolerates_non_dict(self):
        self.assertEqual(evolve_gate._floor_view(None), {})


# ================================================================ 判据 5：文案同源
class TestWordingMatchesEffectiveThreshold(_Base):
    """告警/判定行打印的阈值必须是**生效值**（不是硬编码 30 / 0.20）。"""

    def test_evolve_gate_warning_prints_level0_floor_30(self):
        r = _cand()
        self.set_level(0)
        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=25)])
        key = evolve_gate.population.key_of(
            {"template": r["template"], "symbol": r["symbol"],
             "tf": r["tf"], "params": r["params"]})
        with _capture("evolve", logging.WARNING) as recs:
            evolve_gate._regime_gate_decision(_state(), r, key)
        hits = [m for m in recs if "inner_n_too_small" in m and "inner_n=25" in m]
        self.assertTrue(hits, recs)
        self.assertIn("< 30", hits[0])

    def test_evolve_gate_warning_prints_level2_floor_20(self):
        """**must-fail（回退必红）**：Level 2 下文案必须是 `< 20`。

        回退到硬编码 `REGIME_MIN_INNER_N` ⇒ 这里会打出 `< 30`（D-071 脱节）。
        """
        r = _cand()
        self.set_level(2)
        self.assertEqual(regime_eval.effective_inner_n_floor(), 20)
        self._write_sidecar([self._item(r, inner_e=0.30, inner_n=19)])
        key = evolve_gate.population.key_of(
            {"template": r["template"], "symbol": r["symbol"],
             "tf": r["tf"], "params": r["params"]})
        with _capture("evolve", logging.WARNING) as recs:
            evolve_gate._regime_gate_decision(_state(), r, key)
        hits = [m for m in recs if "inner_n_too_small" in m and "inner_n=19" in m]
        self.assertTrue(hits, recs)
        self.assertIn("< 20", hits[0])
        self.assertNotIn("< 30", hits[0])

    def test_entry_line_carries_effective_e_gate(self):
        r = _cand(**TestEGateFollowsLadder.E017)
        for level, txt in ((0, "E门=0.2000"), (4, "E门=0.1500")):
            self.set_level(level)
            self._write_sidecar([self._item(r, inner_e=0.17, inner_n=400)])
            with _capture("regime_eval", logging.INFO) as recs:
                regime_eval.entry_e_gate(
                    r, CYCLE, legacy_e=challenge._expected_payoff(r), node="challenge")
                # `entry_e_gate` 本身不打印；判定行由调用方（节点）打印
                regime_eval.log_entry(
                    regime_eval.entry_e_gate(
                        r, CYCLE, legacy_e=challenge._expected_payoff(r))[1])
            got = [m for m in recs if "[REGIME-GATE-ENTRY]" in m and "E门=" in m]
            self.assertEqual(len(got), 1, recs)
            self.assertIn(txt, got[0])


# ================================================================ 源码锁（回退必红）
class TestSourceLocks(_Base):
    """判定处不得再用常量：源码文本级锁，实现一被回退立刻转红。"""

    def test_item_for_delegates_to_effective_floor(self):
        code = _code_only(regime_eval._item_for)
        self.assertIn("effective_inner_n_floor()", code)
        self.assertNotIn("MIN_INNER_N", code)

    def test_evaluate_delegates_to_effective_floor(self):
        code = _code_only(regime_eval._evaluate)
        self.assertIn("effective_inner_n_floor()", code)
        self.assertNotIn(">= 30", code)

    def test_entry_e_gate_does_not_read_validate_rule(self):
        code = _code_only(regime_eval.entry_e_gate)
        self.assertIn("effective_min_expectancy_r()", code)
        self.assertNotIn('VALIDATE_RULE["min_expectancy_r"]', code)

    def test_final_gate_calls_objective_floor_check(self):
        code = _code_only(evolve_gate._final_gate)
        self.assertIn("objective_floor.check(", code)
        self.assertIn("[FLOOR]", code)

    def test_final_gate_copies_no_floor_values(self):
        """门禁 4d 的运行代码里不得出现底线数字（注释不算）。"""
        code = _code_only(evolve_gate._final_gate)
        self.assertNotIn("300", code, "F2 的 300 只能来自 objective_floor")
        self.assertIn("objective_floor.PASS", code)

    def test_inner_n_constant_no_longer_compared_in_evolve_gate(self):
        code = _code_only(evolve_gate._regime_gate_decision)
        self.assertNotIn("inner_n < REGIME_MIN_INNER_N", code)
        self.assertIn('int(_relax.effective("inner_n_floor"))', code)

    def test_nodes_do_not_compare_against_module_constant(self):
        ch = _code_only(challenge.run)
        self.assertNotIn("score < E_GATE", ch)
        self.assertIn("_e_gate_now", ch)
        op = _code_only(optimize.run)
        self.assertNotIn('net_expected_payoff") or 0.0) < E_GATE', op)
        self.assertIn("_e_gate_now", op)

    def test_level_zero_equivalence_still_locked(self):
        """level 0 等价仍被钉死：`MIN_INNER_N` == 终审门基线 == 30，E 门 == config。"""
        self.assertEqual(regime_eval.MIN_INNER_N, 30)
        self.assertEqual(evolve_gate.REGIME_MIN_INNER_N, 30)
        self.assertEqual(regime_eval.effective_inner_n_floor(),
                         evolve_gate.REGIME_MIN_INNER_N)
        self.assertEqual(regime_eval.effective_min_expectancy_r(),
                         float(config.VALIDATE_RULE["min_expectancy_r"]))


if __name__ == "__main__":
    unittest.main()
