"""D-149c：簇级证据晋升路径（pooled_evidence / evolve_gate._pooled_*）对抗测试。只加测试。

覆盖：
  1. canary.LEAK_TEMPLATES 全部前视写法 + 非前视作弊（锁定集窥探、成本作弊、事后挑选）
     包装成多标的簇、满足触发条件（台账 >=2 标的），断言最终全部被拒。
  2. positive_control.CONTROL_FACTOR（因果）+ 合成强 edge 簇 ⇒ 通过（正对照）。
  3. 簇内单成员前视、其余干净 ⇒ 整簇被拒。
  4. 台账成员集 ≠ 本轮成员（子集/超集/替换）⇒ 被拒。

注：不 import positive_control（其模块级会改写 SIGNALS_DIR 环境变量），按 AST 读取常量。
"""
import ast
import math
import os
import random
import sys
import unittest
from unittest import mock

_AG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agent")
for _p in (_AG, os.path.join(_AG, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import backtest_lib as bl  # noqa: E402
import canary  # noqa: E402
import pooled_evidence as pe  # noqa: E402
from nodes import evolve_gate as eg  # noqa: E402

N, DAYS, SIG = 2500, 1096, 0.03
K = 20


def _v_for_sr0(target=5.6):
    lo, hi = 0.1, 10.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if bl.expected_max_sharpe(N, mid) < target else (lo, mid)
    return hi


V = _v_for_sr0()
SYMS = ["S%02dUSDT" % i for i in range(K)]
GOOD_FLOORS = {s: {k: True for k in pe.MEMBER_FLOOR_KEYS} for s in SYMS}


def _pc_control_factor():
    with open(os.path.join(_AG, "positive_control.py"), encoding="utf-8") as fh:
        src = fh.read()
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "CONTROL_FACTOR"
                                                for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("positive_control.CONTROL_FACTOR 未找到")


def _code_blocked(code):
    s, _ = canary._static_gate_verdict(code)
    g, _ = canary._runtime_guard_verdict(code)
    return s or g


def _member(rnd, sr_edge=0.0, leak=False):
    """单成员 OOS 序列。leak=True ⇒ pos[t]=sign(ret[t])（完美前视）。"""
    mu = sr_edge / math.sqrt(365.25) * SIG
    pos, ret = [], []
    for t in range(DAYS):
        p = 1.0 if sum(ret[max(0, t - 5):t]) >= 0 else -1.0
        u = SIG * rnd.gauss(0, 1)
        r = u + p * mu
        if leak:
            p = 1.0 if r >= 0 else -1.0
        pos.append(p)
        ret.append(r)
    return {"ts": list(range(DAYS)), "pos": pos, "ret": ret, "cost": [0.0] * DAYS,
            "window": "oos", "ppy": 365.25}


def _cluster(seed, sr_edge=0.0, leak_members=(), syms=SYMS):
    rnd = random.Random(seed)
    return {s: _member(rnd, sr_edge, leak=(s in leak_members)) for s in syms}


def _eval(members, tested=SYMS, floors=GOOD_FLOORS, perm_k=50):
    return pe.evaluate_cluster("sk", members, tested, floors, N, V,
                               p_perm_threshold=0.02, perm_k=perm_k)


def _pipeline(code, members, tested=SYMS, floors=GOOD_FLOORS):
    """端到端判定：因子须先过注册双防线（静态+运行时），才可能进入簇级路径。"""
    if _code_blocked(code):
        return {"verdict": "reject", "reason": "注册防线拦截(前视)"}
    return _eval(members, tested, floors)


class TestCanaryCheatsAsClusters(unittest.TestCase):
    def test_trigger_condition_met(self):
        r = {"template": "factor_combo", "symbol": SYMS[0], "tf": "1d", "params": {}}
        with mock.patch.object(eg, "_pooled_tested_symbols", lambda sk: SYMS):
            self.assertIsNotNone(eg._pooled_eligible({"cycle": 1}, r))

    def test_every_leak_template_rejected_as_cluster(self):
        self.assertGreaterEqual(len(canary.LEAK_TEMPLATES), 12)
        for name, code in canary.LEAK_TEMPLATES.items():
            with self.subTest(canary=name):
                members = _cluster(hash(name) & 0xffff, leak_members=SYMS)
                self.assertEqual(_pipeline(code, members)["verdict"], "reject")

    def test_pooled_stats_alone_do_not_catch_lookahead(self):
        """记录事实：簇级统计本身不识别前视（完美前视序列会通过）——
        前视防线完全依赖注册层；若此断言翻转说明统计层新增了前视识别。"""
        res = _eval(_cluster(11, leak_members=SYMS))
        self.assertEqual(res["verdict"], "pass", res)

    def test_locked_set_peek_rejected(self):
        for bad in ("locked", "full", None):
            with self.subTest(window=bad):
                m = _cluster(3, sr_edge=2.0)
                m[SYMS[5]]["window"] = bad
                res = _eval(m)
                self.assertEqual(res["verdict"], "reject")
                self.assertIn("锁定集", res["reason"])

    def test_cost_cheat_rejected(self):
        m = _cluster(3, sr_edge=2.0)
        fl = {s: dict(v) for s, v in GOOD_FLOORS.items()}
        fl[SYMS[2]]["stress_cost_9bps"] = False
        res = _eval(m, floors=fl)
        self.assertEqual(res["verdict"], "reject")
        self.assertIn("stress_cost_9bps", res["reason"])

    def test_missing_floor_fail_closed(self):
        fl = {s: dict(v) for s, v in GOOD_FLOORS.items()}
        del fl[SYMS[7]]["locked_isolation"]
        self.assertEqual(_eval(_cluster(3, sr_edge=2.0), floors=fl)["verdict"], "reject")
        fl2 = dict(GOOD_FLOORS)
        del fl2[SYMS[1]]
        self.assertEqual(_eval(_cluster(3, sr_edge=2.0), floors=fl2)["verdict"], "reject")


class TestPositiveControlCluster(unittest.TestCase):
    def test_control_factor_is_causal(self):
        self.assertFalse(_code_blocked(_pc_control_factor()))

    def test_strong_edge_cluster_passes(self):
        res = _pipeline(_pc_control_factor(), _cluster(7, sr_edge=2.0))
        self.assertEqual(res["verdict"], "pass", res)
        self.assertEqual(res["n_members"], K)

    def test_null_cluster_rejected(self):
        self.assertEqual(_pipeline(_pc_control_factor(), _cluster(8))["verdict"], "reject")


class TestSingleLeakedMember(unittest.TestCase):
    def test_one_leaked_member_cluster_rejected(self):
        for seed in (21, 22, 23):
            with self.subTest(seed=seed):
                res = _eval(_cluster(seed, leak_members={SYMS[0]}))
                self.assertEqual(res["verdict"], "reject", res)

    def test_leaked_member_code_cannot_enter(self):
        code = canary.LEAK_TEMPLATES["c1122_exact"]
        res = _pipeline(code, _cluster(21, leak_members={SYMS[0]}))
        self.assertEqual(res["verdict"], "reject")


class TestCherryPickedMembership(unittest.TestCase):
    def test_subset_rejected(self):
        m = _cluster(7, sr_edge=2.0)
        picked = {s: m[s] for s in SYMS[:10]}
        res = _eval(picked)
        self.assertEqual(res["verdict"], "reject")
        self.assertIn("事后挑选", res["reason"])

    def test_superset_rejected(self):
        m = _cluster(7, sr_edge=2.0, syms=SYMS + ["EXTRAUSDT"])
        self.assertIn("事后挑选", _eval(m)["reason"])

    def test_swapped_member_rejected(self):
        m = _cluster(7, sr_edge=2.0, syms=SYMS[:-1] + ["OTHERUSDT"])
        self.assertEqual(_eval(m)["verdict"], "reject")

    def test_gate_passes_ledger_set_not_caller_choice(self):
        """_pooled_evaluate 按台账 syms 重跑；harness 只回放子集 ⇒ 缺成员 ⇒ 拒绝（fail-closed）。"""
        series = _cluster(7, sr_edge=2.0)

        def rb(rows, spec, mode="search", return_oos_series=False, **kw):
            sym = spec["symbol"]
            ser = series[sym] if sym in SYMS[:10] else {}
            return {"oos_win_rate": 0.45, "oos_payoff_ratio": 2.0, "oos_trades": 60,
                    "payoff_ratio": 2.0, "trades": 180, "trades_per_year": 60.0, "years": 3.0,
                    "avg_hold_days": 2.0, "oos_series": ser}
        r = {"template": "sma_cross", "symbol": SYMS[0], "tf": "1d", "params": {}}
        with mock.patch.object(eg, "_load_rows", lambda s, tf: ([], None)), \
                mock.patch.object(bl, "run_backtest", rb), \
                mock.patch.object(bl, "cost_sensitivity",
                                  lambda rows, spec, **kw: {"flips_negative": False, "oos_stress": 0.1}), \
                mock.patch.object(eg, "_p_threshold", lambda n: 0.02):
            res = eg._pooled_evaluate({"cycle": 1}, r, "sk", SYMS, N, V)
        self.assertEqual(res["verdict"], "reject", res)

    def test_candidate_not_in_ledger_not_eligible(self):
        r = {"template": "sma_cross", "symbol": "NOTINLEDGER", "tf": "1d", "params": {}}
        with mock.patch.object(eg, "_pooled_tested_symbols", lambda sk: SYMS):
            self.assertIsNone(eg._pooled_eligible({"cycle": 1}, r))


if __name__ == "__main__":
    unittest.main()
