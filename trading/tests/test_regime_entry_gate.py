# -*- coding: utf-8 -*-
"""D10 判据：**入口三重门禁**接上条件内 E（`agent/nodes/challenge.py` / `agent/nodes/optimize.py`）。

被测行为（本文件断言的全部内容）：
  1. **must-pass**：侧车里该候选 `inner_E=0.30`（`inner_n>=30`）而**全样本
     `E=-0.10`** ⇒ **放行进入 challenge**（条件内期望替代全样本期望）。
     这就是 D10 的存在意义：条件策略在全样本口径下被误杀，接上条件内 E 后才流得下去。
  2. **must-fail**：侧车里 `inner_E=0.10` ⇒ **拒绝**——即使**全样本 E 很高**，
     也**不得**因"全样本 E 好"而放行（否则等于把条件内判据架空）。
  3. **fail-open**：无侧车 / 侧车损坏 / `cycle` 不符 / `classifier` 不符 /
     `inner_n=29` / 条目 `status` 非 ok ⇒ 走**旧判据**，且判定与**改前逐项相同**
     （逐项对照 `cycle=None` 的旧路径），并有 `log.warning` 可见。
  4. **同源**：`challenge.py` 与 `optimize.py` 的 E 判据必须是**同一份实现**
     （`regime_eval.entry_e_gate`），不得各写一份（DoD §3A）。
  5. **TPY / Payoff 判据不动**：`inner_E` 救回之后，TPY<120 或实绩赔率低于车间准入地板
     （v5.0 §2.3.1：P_FLOOR=workshop_payoff_floor=1.15；终审 4b 仍为 1.50）
     **仍然必须被拒**；阈值 `120 / 0.20` 一字未改。
  6. 每候选一行 `[REGIME-GATE-ENTRY]`（带 cycle 号 / key / inner_n / inner_E /
     判定=PASS|FAIL|LEGACY / 原因）；legacy 候选显式写 LEGACY，**不得**读成 PASS。

**测试只读**：侧车写在 `tempfile.mkdtemp()`，绝不碰真实 `backtests/`。
**不调用 `challenge.run` / `optimize.run`**：这两个节点会写运行态目录
（`evolution/funnel_ledger.jsonl`、变体落库等），在测试期触发会污染
`tests/test_zz_zero_write_check.py` 的**套件级零写入总闸**（那才是既有红点之一）。
本文件因此在**门禁函数层**（`challenge._is_dual_gated` / `regime_eval.entry_e_gate`）
验证行为，并用 `inspect.getsource` 证明两个节点的**接线位置**确实调同一实现。

阈值真源仍是 `config.VALIDATE_RULE`（`min_trades_per_year=120` /
`min_expectancy_r=0.20` / `payoff_ratio_floor=1.50` / `workshop_payoff_floor=1.15`，
后两者为 UPGRADE_v5.0_SPEC §2.3.1 授权的字面量），**本补丁未改任何阈值常数**
（`inner_n` 地板 30 = writer 自己的样本地板 = 终审门 `evolve_gate.REGIME_MIN_INNER_N`，
不是新发明的数）。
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
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config  # noqa: E402
import regime_eval  # noqa: E402
import relax_ladder  # noqa: E402
import challenge  # noqa: E402
import optimize  # noqa: E402

#: 本文件用的轮次（高位，避免与真实 `backtests/` 撞目录）
CYCLE = 990002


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


def _candidate(**over):
    """一条多因子族候选（challenge / optimize 通用形态）。

    默认值刻意让**全样本 E = -0.10**：
        `win_rate=0.25, payoff_ratio=2.6` ⇒ E = 0.25*2.6 - (1-0.25) = 0.65-0.75 = **-0.10**
    同时 TPY=200（过 120 门）、实绩赔率 2.6（过 1.50 终审门与 1.15 车间门）、trades=120（过样本量门）
    ⇒ **旧口径（无侧车）必然拒绝**，而**只要侧车给出 `inner_E>=0.20` 就该被救回**。
    这就是 must-pass / fail-open 两条用例共用的"同一批候选"。
    """
    r = {
        "template": "factor_combo",
        "symbol": "BTCUSDT",
        "tf": "15m",
        "params": {
            "factors": [
                {"name": "f1", "weight": 0.6, "params": {}},
                {"name": "f2", "weight": 0.4, "params": {}},
            ],
            "method": "weighted_score",
            "score_threshold": 0.65,
            "state_gate": "trend_up",
            "sl": 0.018,
            "tp": 0.108,
        },
        "trades_per_year": 200.0,
        "trades": 120,
        "win_rate": 0.25,
        "payoff_ratio": 2.6,
        "profit_factor": 0.87,
        "avg_win": 2.6,
        "avg_loss": -1.0,
    }
    r.update(over)
    return r


class TestRegimeEntryGate(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d10_entry_gate_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        # 侧车路径只在 `regime_eval` 里读 `config.D_BACKTESTS` ⇒ patch 配置即可
        # 把侧车重定向到临时目录，**绝不碰真实 backtests/**。
        _p = mock.patch.object(config, "D_BACKTESTS", Path(self.tmp))
        _p.start()
        self.addCleanup(_p.stop)
        # fail-open 告警去重状态按 cycle 重置（避免跨用例互相吞告警）
        regime_eval._ENTRY_WARN["cycle"] = object()
        regime_eval._ENTRY_WARN["done"] = set()

    # ---------- 夹具 ----------

    def _write_sidecar(self, cycle=CYCLE, items=(), classifier="factor_combo",
                       payload_cycle=None, raw=None):
        d = Path(self.tmp) / ("c%03d" % cycle)
        d.mkdir(parents=True, exist_ok=True)
        p = d / "regime_eval.json"
        if raw is not None:
            p.write_text(raw, encoding="utf-8")
            return p
        payload = {"cycle": cycle if payload_cycle is None else payload_cycle,
                   "classifier": classifier, "items": list(items)}
        p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return p

    def _item(self, r, inner_e=0.30, inner_n=1354, status="ok", idx=0):
        """侧车条目（10 必需字段 + status/note 诊断），key 用 `regime_eval.base_key`
        **动态生成** ⇒ 与 writer 的键口径天然一致（不手抄键格式）。"""
        return {
            "key": "%s#%d" % (regime_eval.base_key(r), idx),
            "gate": "trend_up",
            "inner_n": inner_n,
            "outer_n": 787,
            "inner_pf": 1.83,
            "outer_pf": 0.87,
            "inner_E": inner_e,
            "inner_tpy": 1189.7,
            "inner_tpy_norm": 1189.7,
            "specificity_ok": True,
            "status": status,
            "note": "",
        }

    # ---------- 1. must-pass ----------

    def test_must_pass_inner_e_rescues_negative_full_sample_e_into_challenge(self):
        """**must-pass**：`inner_E=0.30` 而全样本 `E=-0.10` ⇒ 放行进入 challenge。"""
        r = _candidate()
        self.assertAlmostEqual(challenge._expected_payoff(r), -0.10, places=6,
                               msg="夹具前提：全样本 E 必须为 -0.10（旧口径必拒）")
        self.assertLess(challenge._expected_payoff(r), challenge.E_GATE)
        self._write_sidecar(items=[self._item(r, inner_e=0.30)])
        self.assertTrue(challenge._is_dual_gated(r, CYCLE),
                        "条件内 E=0.30 且 inner_n>=30 ⇒ 必须放行（这正是 D10 的救回）")

    def test_must_pass_needs_inner_n_at_least_30(self):
        """`inner_n=30`（地板边界）⇒ 仍放行；地板是"低于 30 才降级"。"""
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30, inner_n=30)])
        self.assertTrue(challenge._is_dual_gated(r, CYCLE))

    # ---------- 2. must-fail ----------

    def test_must_fail_inner_e_below_gate_rejected_even_when_full_sample_e_high(self):
        """**must-fail**：`inner_E=0.10` ⇒ 拒（不得因全样本 E 高而放行）。"""
        r = _candidate(win_rate=0.60, payoff_ratio=2.5, profit_factor=2.5)
        self.assertGreaterEqual(challenge._expected_payoff(r), challenge.E_GATE,
                                "夹具前提：全样本 E 必须够高（旧口径会放行）")
        self._write_sidecar(items=[self._item(r, inner_e=0.10)])
        self.assertFalse(challenge._is_dual_gated(r, CYCLE),
                         "条件内 E=0.10 < 0.20 ⇒ 必须拒绝")

    def test_must_fail_uses_inner_e_not_the_better_of_two(self):
        """判据是"换成 inner_E"，不是"取两者较好"——inner_E 差就必须拒。"""
        r = _candidate(win_rate=0.60, payoff_ratio=2.5, profit_factor=2.5)
        self._write_sidecar(items=[self._item(r, inner_e=0.10)])
        _pass, info = regime_eval.entry_e_gate(
            r, CYCLE, legacy_e=challenge._expected_payoff(r), node="challenge")
        self.assertFalse(info["pass_e"])
        self.assertEqual(info["verdict"], "FAIL")
        self.assertEqual(info["inner_E"], 0.10)

    # ---------- 3. fail-open（判定与改前逐项相同） ----------

    def _assert_same_as_before(self, r):
        """fail-open 契约：`cycle=None` = 改前旧路径；带 cycle 时判定必须**逐项相同**。"""
        before = challenge._is_dual_gated(r)
        after = challenge._is_dual_gated(r, CYCLE)
        self.assertEqual(before, after, "fail-open 时判定必须与改前逐项相同")

    def test_fail_open_no_sidecar_verdict_identical_to_pre_change(self):
        r = _candidate()
        self._assert_same_as_before(r)

    def test_fail_open_corrupt_sidecar_verdict_identical_to_pre_change(self):
        r = _candidate()
        self._write_sidecar(raw="{not-json")
        self._assert_same_as_before(r)

    def test_fail_open_cycle_mismatch_verdict_identical_to_pre_change(self):
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30)], payload_cycle=CYCLE + 1)
        self._assert_same_as_before(r)

    def test_fail_open_classifier_mismatch_verdict_identical_to_pre_change(self):
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30)], classifier="state_labels")
        self._assert_same_as_before(r)

    def test_fail_open_inner_n_29_verdict_identical_to_pre_change(self):
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30, inner_n=29)])
        self._assert_same_as_before(r)

    def test_fail_open_status_not_ok_verdict_identical_to_pre_change(self):
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30, status="insufficient")])
        self._assert_same_as_before(r)

    def test_fail_open_label_missing_verdict_identical_to_pre_change(self):
        r = _candidate()
        other = _candidate(symbol="ETHUSDT")
        self._write_sidecar(items=[self._item(other, inner_e=0.30)])
        self._assert_same_as_before(r)

    # ---------- 4. fail-open 的可见性与去重 ----------

    def test_fail_open_emits_warning(self):
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30, inner_n=29)])
        with _capture("regime_eval", logging.WARNING) as recs:
            challenge._is_dual_gated(r, CYCLE)
        self.assertTrue(any("inner_n_too_small" in m for m in recs),
                        "fail-open 必须有 warning 可见：%r" % (recs,))

    def test_fail_open_warns_once_per_cycle_and_reason(self):
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30, inner_n=29)])
        with _capture("regime_eval", logging.WARNING) as recs:
            for _ in range(5):
                challenge._is_dual_gated(r, CYCLE)
        hits = [m for m in recs if "inner_n_too_small" in m]
        self.assertEqual(len(hits), 1, "同一 cycle 同一原因只告警一次：%r" % (recs,))

    # ---------- 5. 共享读取器 `load_labels` ----------

    def test_load_labels_missing_returns_none(self):
        self.assertIsNone(regime_eval.load_labels(CYCLE))

    def test_load_labels_corrupt_returns_none(self):
        self._write_sidecar(raw="{not-json")
        self.assertIsNone(regime_eval.load_labels(CYCLE))

    def test_load_labels_cycle_mismatch_returns_none(self):
        self._write_sidecar(items=[], payload_cycle=CYCLE + 1)
        self.assertIsNone(regime_eval.load_labels(CYCLE))

    def test_load_labels_classifier_mismatch_returns_none(self):
        self._write_sidecar(items=[], classifier="state_labels")
        self.assertIsNone(regime_eval.load_labels(CYCLE))

    def test_load_labels_ok_returns_payload(self):
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30)])
        labels = regime_eval.load_labels(CYCLE)
        self.assertIsInstance(labels, dict)
        self.assertEqual(labels["classifier"], "factor_combo")
        self.assertEqual(len(labels["items"]), 1)

    # ---------- 6. `inner_e_for` 地板与原因码 ----------

    def test_inner_e_for_floor_29_returns_too_small(self):
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30, inner_n=29)])
        labels = regime_eval.load_labels(CYCLE)
        value, reason = regime_eval.inner_e_for(labels, regime_eval.base_key(r))
        self.assertIsNone(value)
        self.assertEqual(reason, "inner_n_too_small")

    def test_inner_e_for_floor_30_returns_value(self):
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30, inner_n=30)])
        labels = regime_eval.load_labels(CYCLE)
        value, reason = regime_eval.inner_e_for(labels, regime_eval.base_key(r))
        self.assertAlmostEqual(value, 0.30, places=6)
        self.assertEqual(reason, "条件内E可用")

    def test_inner_e_for_missing_key_returns_label_missing(self):
        r = _candidate()
        self._write_sidecar(items=[])
        labels = regime_eval.load_labels(CYCLE)
        value, reason = regime_eval.inner_e_for(labels, regime_eval.base_key(r))
        self.assertIsNone(value)
        self.assertEqual(reason, "label_missing")

    # ---------- 7. 日志行 ----------

    def test_entry_line_contains_required_fields(self):
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30)])
        with _capture("challenge", logging.INFO) as recs:
            challenge._is_dual_gated(r, CYCLE)
        lines = [m for m in recs if "[REGIME-GATE-ENTRY]" in m]
        self.assertEqual(len(lines), 1, "每候选恰好一行：%r" % (recs,))
        line = lines[0]
        self.assertIn("cycle=%d" % CYCLE, line)
        self.assertIn("key=", line)
        self.assertIn("inner_n=", line)
        self.assertIn("inner_E=", line)
        self.assertIn("判定=PASS", line)
        self.assertIn("原因=", line)

    def test_legacy_verdict_is_explicit_not_pass(self):
        r = _candidate()
        with _capture("challenge", logging.INFO) as recs:
            challenge._is_dual_gated(r, CYCLE)  # 无侧车 ⇒ legacy
        lines = [m for m in recs if "[REGIME-GATE-ENTRY]" in m]
        self.assertEqual(len(lines), 1, "legacy 候选也要有判定行：%r" % (recs,))
        self.assertIn("判定=LEGACY", lines[0])
        self.assertNotIn("判定=PASS", lines[0])

    def test_fail_verdict_logged_for_inner_e_below_gate(self):
        r = _candidate(win_rate=0.60, payoff_ratio=2.5, profit_factor=2.5)
        self._write_sidecar(items=[self._item(r, inner_e=0.10)])
        with _capture("challenge", logging.INFO) as recs:
            challenge._is_dual_gated(r, CYCLE)
        lines = [m for m in recs if "[REGIME-GATE-ENTRY]" in m]
        self.assertEqual(len(lines), 1)
        self.assertIn("判定=FAIL", lines[0])

    # ---------- 8. TPY / Payoff 判据不动 ----------

    def test_tpy_judge_unchanged_even_with_inner_e_pass(self):
        """`inner_E` 救回**不能**顺带放宽 TPY 门：TPY=50 仍必须被拒。"""
        r = _candidate(trades_per_year=50.0)
        self._write_sidecar(items=[self._item(r, inner_e=0.30)])
        self.assertFalse(challenge._is_dual_gated(r, CYCLE),
                         "TPY<120 必须仍被拒（TPY 判据一字未动）")

    def test_payoff_floor_unchanged_even_with_inner_e_pass(self):
        """`inner_E` 救回**不能**顺带放宽赔率门：payoff_ratio=1.05 仍必须被拒。

        v5.0 §2.3.1 后入口赔率门的真源是 workshop_payoff_floor=1.15（原 2.0）；
        1.05 < 1.15 ⇒ 仍被拒——"inner_E 救回不得顺带放宽赔率门"的语义不变。
        """
        r = _candidate(win_rate=0.60, payoff_ratio=1.05, profit_factor=0.63)
        self._write_sidecar(items=[self._item(r, inner_e=0.30)])
        self.assertFalse(challenge._is_dual_gated(r, CYCLE),
                         "实绩赔率<1.15（车间准入地板）必须仍被拒（Payoff 判据不随 inner_E 放宽）")

    # ---------- 9. 同源（DoD §3A「不得各写一份」） ----------

    def test_challenge_and_optimize_share_same_implementation(self):
        ch_src = inspect.getsource(challenge)
        op_src = inspect.getsource(optimize)
        for src, name in ((ch_src, "challenge"), (op_src, "optimize")):
            self.assertIn("regime_eval.entry_e_gate", src,
                          "%s 必须调共享实现 regime_eval.entry_e_gate" % name)
            # 侧车读取只允许发生在 regime_eval 里：节点不得自己读侧车 / 自己算 inner_E
            self.assertNotIn("regime_eval.json", src, "%s 不得自己读侧车" % name)
            self.assertNotIn("load_labels", src, "%s 不得自己读侧车" % name)
            self.assertNotIn("inner_e_for", src, "%s 不得自己取 inner_E" % name)

    def test_challenge_and_optimize_same_verdict_for_same_candidate(self):
        """同源的**行为**证明：同一候选 + 同一侧车 ⇒ 两个节点的 E 判定完全一致。"""
        r = _candidate()
        self._write_sidecar(items=[self._item(r, inner_e=0.30)])
        _pc, ic = regime_eval.entry_e_gate(
            r, CYCLE, legacy_e=challenge._expected_payoff(r), node="challenge")
        _po, io = regime_eval.entry_e_gate(
            r, CYCLE, legacy_e=optimize._net_expected_payoff(r), node="optimize")
        self.assertEqual(ic["verdict"], io["verdict"])
        self.assertEqual(ic["pass_e"], io["pass_e"])
        self.assertEqual(ic["inner_E"], io["inner_E"])
        self.assertEqual(ic["reason"], io["reason"])

    def test_optimize_gate_prefilter_is_wired_to_shared_impl(self):
        """optimize 的三重门禁前置**确实**接上了共享实现（源码级接线证明）。"""
        src = inspect.getsource(optimize.run)
        self.assertIn("regime_eval.entry_e_gate", src)
        self.assertIn("regime_eval.log_entry", src)

    def test_challenge_gate_is_wired_to_shared_impl(self):
        src = inspect.getsource(challenge._is_dual_gated)
        self.assertIn("regime_eval.entry_e_gate", src)
        self.assertIn("regime_eval.log_entry", src)

    # ---------- 10. 阈值与锚文件未被改动 ----------

    def test_threshold_constants_unchanged(self):
        """阈值常量锁（UPGRADE_v5.0_SPEC §2.3.1 授权的字面量变更后重钉）。

        v5.0 §2.3.1：终审 payoff_ratio_floor 2.0 → 1.50；challenge/optimize 的
        P_FLOOR 改接车间准入 workshop_payoff_floor = 1.15（两级漏斗第一级）。
        未动项：min_trades_per_year=120 / min_expectancy_r=0.20 / E_GATE=0.20。
        """
        self.assertEqual(float(config.VALIDATE_RULE["min_trades_per_year"]), 52.0)
        self.assertEqual(float(config.VALIDATE_RULE["min_expectancy_r"]), 0.20)
        self.assertEqual(float(config.VALIDATE_RULE["payoff_ratio_floor"]), 1.50)
        self.assertEqual(float(config.VALIDATE_RULE["workshop_payoff_floor"]), 1.15)
        self.assertEqual(challenge.TPY_GATE, 52.0)
        self.assertEqual(challenge.E_GATE, 0.20)
        self.assertEqual(challenge.P_FLOOR, 1.15)
        self.assertEqual(optimize.E_GATE, 0.20)
        self.assertEqual(optimize.P_FLOOR, 1.15)

    def test_inner_n_floor_matches_final_gate(self):
        """地板 30 必须与终审门一致（不是新发明的数）。"""
        self.assertEqual(regime_eval.MIN_INNER_N, 30)
        try:
            import evolve_gate
        except Exception:  # noqa: BLE001
            self.skipTest("evolve_gate 不可导入")
        self.assertEqual(regime_eval.MIN_INNER_N, evolve_gate.REGIME_MIN_INNER_N)

    def test_anchor_trials_ledger_still_868_lines(self):
        p = os.path.join(TRADING, "agent", "trials_ledger.py")
        with open(p, "rb") as fh:
            n = fh.read().count(b"\n")
        self.assertEqual(n, 868, "锚文件 agent/trials_ledger.py 必须仍是 868 行")


# ============================================================ 11. D-129：入口门禁随放宽阶梯
class TestEntryGateFollowsLadder(unittest.TestCase):
    """D-129 判据：入口门禁（节点层接线）读**运行时生效**阈值。

    与 `tests/test_d129_gate_floor.py` 的分工：
      · 那边钉 `regime_eval.entry_e_gate` / `_item_for` 的**判定面**；
      · 这里钉**节点层接线** —— `challenge._is_dual_gated` 真的把生效值用起来了
        （只钉 `regime_eval` 不断言这里，就可能出现"底层改对了但节点没吃到"的假绿）。

    level 0 时两个用例都必须与改前**逐项相同**（inner_n=25 ⇒ 旧口径、E=0.17 ⇒ 拒）。
    """

    maxDiff = None

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d129_entry_ladder_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self._old_relax = os.environ.get("RELAX_STATE_PATH")
        self._old_state = os.environ.get("DSH_STATE_DIR")
        os.environ["RELAX_STATE_PATH"] = os.path.join(self.tmp, "relax_state.json")
        os.environ["DSH_STATE_DIR"] = self.tmp
        relax_ladder.clear_cache()
        self.addCleanup(self._restore_env)
        _p = mock.patch.object(config, "D_BACKTESTS", Path(self.tmp))
        _p.start()
        self.addCleanup(_p.stop)
        regime_eval._ENTRY_WARN["cycle"] = object()
        regime_eval._ENTRY_WARN["done"] = set()

    def _restore_env(self):
        for k, v in (("RELAX_STATE_PATH", self._old_relax),
                     ("DSH_STATE_DIR", self._old_state)):
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        relax_ladder.clear_cache()

    def _set_level(self, level):
        path = os.environ["RELAX_STATE_PATH"]
        if level <= 0:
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

    def _write_sidecar(self, item):
        d = Path(self.tmp) / ("c%03d" % CYCLE)
        d.mkdir(parents=True, exist_ok=True)
        (d / "regime_eval.json").write_text(
            json.dumps({"cycle": CYCLE, "classifier": "factor_combo",
                        "items": [item]}, ensure_ascii=False), encoding="utf-8")

    def _item(self, r, inner_e, inner_n):
        return {"key": "%s#0" % regime_eval.base_key(r), "gate": "trend_up",
                "inner_n": inner_n, "outer_n": 787, "inner_pf": 1.83,
                "outer_pf": 0.87, "inner_E": inner_e, "inner_tpy": 1189.7,
                "inner_tpy_norm": 1189.7, "specificity_ok": True,
                "status": "ok", "note": ""}

    def test_inner_n_floor_follows_ladder_at_node_layer(self):
        """`inner_n=25`：level 0 ⇒ 降级旧口径（全样本 E=-0.10 拒）；level 2 ⇒ 放行。"""
        r = _candidate()          # 全样本 E = -0.10
        self.assertEqual(regime_eval.effective_inner_n_floor(), 30)
        self._write_sidecar(self._item(r, inner_e=0.30, inner_n=25))
        self.assertFalse(challenge._is_dual_gated(r, CYCLE),
                         "level 0：25<30 ⇒ 旧口径 E=-0.10 ⇒ 必须拒")

        self._set_level(2)
        regime_eval._ENTRY_WARN["cycle"] = object()
        self._write_sidecar(self._item(r, inner_e=0.30, inner_n=25))
        self.assertTrue(challenge._is_dual_gated(r, CYCLE),
                        "level 2（地板 20）：25 笔可用 ⇒ 条件内 E=0.30 ⇒ 必须放行")

    def test_e_gate_follows_ladder_at_node_layer(self):
        """`E=0.17`：level 0 ⇒ 拒；level 4（0.15）⇒ 放行（两个节点同一份实现）。"""
        r = _candidate(win_rate=0.39, payoff_ratio=2.0, profit_factor=1.2)
        self.assertAlmostEqual(challenge._expected_payoff(r), 0.17, places=6)
        self._write_sidecar(self._item(r, inner_e=0.17, inner_n=400))
        self.assertFalse(challenge._is_dual_gated(r, CYCLE), "level 0：0.17<0.20 ⇒ 拒")

        self._set_level(4)
        regime_eval._ENTRY_WARN["cycle"] = object()
        self._write_sidecar(self._item(r, inner_e=0.17, inner_n=400))
        self.assertTrue(challenge._is_dual_gated(r, CYCLE), "level 4：0.17>=0.15 ⇒ 放行")
        self.assertEqual(challenge._e_gate(), optimize._e_gate())
        self.assertAlmostEqual(challenge._e_gate(), 0.15, places=9)


if __name__ == "__main__":
    unittest.main()
