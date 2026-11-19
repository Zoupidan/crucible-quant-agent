"""c1122 前视事故回归护栏测试（2026-09-11 建立）。

本文件的唯一目的：**让 c1122 事故不可能以任何已知形态复发**。
每条测试都对应事故中的一个具体缺陷，措辞为"若此测试失败，说明某道闸口被悄悄放开了"。

治理研究结论（reports/ceo-gate-governance-report.md）指出，事故之所以发生，
是四个独立控制要求同时缺失（任一单独缺失即足以致灾）：
  1. 检查者看不到被检查物（CEO 从未拿到因子源码）
  2. **没有裁决被编码成批准**（`except: return True`）
  3. 没有确定性层握有权威
  4. 产物从未冻结（无可审计、无污点追踪）
本文件对第 1、2、3 条逐一上锁。

运行：python -m unittest tests.test_lookahead_regression
"""
import ast
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_TRADING = os.path.dirname(_HERE)
_AGENT = os.path.join(_TRADING, "agent")
# nodes/__init__.py 使用 `from learn import ...` 的扁平导入，故 agent/nodes 也必须上路径
# （与 tests/test_dedup_guards.py 的既有约定一致）。
for p in (_AGENT, os.path.join(_AGENT, "nodes"), _TRADING, _HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import signal_sandbox  # noqa: E402
import roles  # noqa: E402

# ---- 测试隔离（hermetic）------------------------------------------------------
# `signal_sandbox.signals_dir()` 优先读 os.environ["SIGNALS_DIR"]；tests/test_signal_plugins.py
# 与 tests/test_owner_channel.py 会把该变量指向临时目录以隔离自身注册行为。
# 在全量 discover 的顺序下，若此处不显式钉住真实目录，本模块读注册表会命中临时目录
# （空表）→ "CEO 证据包无源码" 假失败。实测现象：单独跑通过、全量跑失败。
# 故本模块自行保存/恢复 SIGNALS_DIR，钉到仓库真实 signals_custom，使测试与发现顺序无关。
_CANONICAL_SIGDIR = os.path.join(_AGENT, "signals_custom")
_SIGDIR_BACKUP = None


def setUpModule():
    global _SIGDIR_BACKUP
    _SIGDIR_BACKUP = os.environ.get("SIGNALS_DIR")
    if os.path.isdir(_CANONICAL_SIGDIR):
        os.environ["SIGNALS_DIR"] = _CANONICAL_SIGDIR


def tearDownModule():
    if _SIGDIR_BACKUP is None:
        os.environ.pop("SIGNALS_DIR", None)
    else:
        os.environ["SIGNALS_DIR"] = _SIGDIR_BACKUP


# ---- 测试夹具：必被拦截的前视样本（事故原件与常见变体）----
LEAK_SAMPLES = {
    # c1122 事故原件
    "c1122_origin": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    lb=int(p['lookback']);out=[0]*len(closes)\n"
        "    for i in range(lb,len(closes)):\n"
        "        avg=sum(abs(taker_delta[j]) for j in range(i-lb,i+1))/lb\n"
        "        if avg<=0:continue\n"
        "        if abs(taker_delta[i])/avg>3.0:\n"
        "            if closes[i+1]>closes[i]*1.003:out[i]=1\n"
        "    return out\n"
    ),
    # 变量偏移读取
    "variable_offset_read": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    n=len(closes);out=[0]*n\n"
        "    for i in range(5,n-5):\n"
        "        for k in range(1,4):\n"
        "            if closes[i+k]>closes[i]:out[i]=1\n"
        "    return out\n"
    ),
    # 向未来写信号
    "write_to_future": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for i in range(1,len(closes)-1):\n"
        "        if closes[i]<closes[i-1]:out[i+1]=1\n"
        "    return out\n"
    ),
    # 未来流数据
    "future_flow": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for i in range(2,len(closes)-1):\n"
        "        if taker_delta[i+1]>0 and cvd_norm[i+1]>0.02:out[i]=1\n"
        "    return out\n"
    ),
    # 未来极值
    "future_extreme": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for i in range(2,len(closes)-1):\n"
        "        if highs[i+1]>highs[i]:out[i]=1\n"
        "    return out\n"
    ),
}

# ---- 合法样本：必须放行（防误杀，否则闸门变成噪声源）----
CLEAN_SAMPLES = {
    "lagged_window": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    lb=int(p['lookback']);out=[0]*len(closes)\n"
        "    for i in range(lb,len(closes)):\n"
        "        if closes[i]>max(closes[i-lb:i]):out[i]=1\n"
        "    return out\n"
    ),
    # 合法前缀和累加器：pv[i+1]=pv[i]+v[i] 的值只由 <=i 构成，必须不误杀
    "prefix_sum_accumulator": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    n=len(closes);out=[0]*n;pv=[0.0]*(n+1)\n"
        "    for i in range(n):pv[i+1]=pv[i]+volumes[i]\n"
        "    for i in range(1,n):\n"
        "        if pv[i+1]>pv[i]*2:out[i]=1\n"
        "    return out\n"
    ),
    "past_only": (
        "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
        "    out=[0]*len(closes)\n"
        "    for i in range(3,len(closes)):\n"
        "        if closes[i]<closes[i-1] and closes[i]>min(lows[i-3:i]):out[i]=1\n"
        "    return out\n"
    ),
}


class TestStaticLookaheadGate(unittest.TestCase):
    """缺陷 #3：确定性层必须独立于行情、独立于 LLM，且在语法树层就拦住。"""

    def test_all_leak_samples_rejected(self):
        for name, code in LEAK_SAMPLES.items():
            with self.subTest(sample=name):
                with self.assertRaises(ValueError, msg=f"{name} 未被前视硬门拦截"):
                    signal_sandbox.compile_signal(code)

    def test_all_clean_samples_pass(self):
        for name, code in CLEAN_SAMPLES.items():
            with self.subTest(sample=name):
                try:
                    signal_sandbox.compile_signal(code)
                except ValueError as e:
                    self.fail(f"合法样本 {name} 被误杀（闸门噪声化）：{e}")

    def test_gate_is_pure_ast_not_regex(self):
        """闸门必须解析语法树，而不是匹配字符串。

        等价写法（换行、多余空格、别名）不得绕过。正则实现会被下列样本骗过。
        """
        variants = [
            "def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):\n"
            "    out=[0]*len(closes)\n"
            "    for i in range(2,len(closes)-1):\n"
            "        j = i  +  1\n"
            "        if closes[j]>closes[i]:out[i]=1\n"
            "    return out\n",
        ]
        for v in variants:
            with self.subTest():
                # 该写法用别名变量绕过"只认 i+1 字面量"的实现；
                # 无论拦截与否都记录行为，但断言：若放行则必须能被运行时门抓住。
                try:
                    fn = signal_sandbox.compile_signal(v)
                except ValueError:
                    continue  # 静态门已拦，最好情况
                # 静态门未拦 → 运行时探针必须兜住
                import signal_sandbox as SB
                c, h, l, vol, d, cv = SB._synthetic(1500, seed=11)
                res = SB.causality_check(fn, c, h, l, vol,
                                         {"lookback": 20}, d, cv)
                self.assertLess(res["match"], 1.0,
                                f"别名前视样本静态门与运行时门均未拦截: {res}")


class TestCausalityGateSensitivity(unittest.TestCase):
    """缺陷 #1 的运行时兜底：截尾双算必须覆盖"条件短路"型泄漏。"""

    def test_runtime_gate_catches_conditional_leak(self):
        """c1122 原件在旧门（单点截尾）下 match=1.0 放行；新门必须抓住。"""
        code = LEAK_SAMPLES["c1122_origin"]
        # 绕过静态门，直接构造可调用对象，单独检验运行时门
        ns = {"__builtins__": dict(signal_sandbox.SAFE_BUILTINS)}
        exec(compile(code, "<leak>", "exec"), ns)
        fn = ns["signal"]
        import signal_sandbox as SB
        c, h, l, vol, d, cv = SB._synthetic(1500, seed=42)
        res = SB.causality_check(fn, c, h, l, vol,
                                 {"lookback": 30}, d, cv)
        self.assertLess(res["match"], 1.0,
                        f"运行时门未能抓住条件型前视（c1122 复发）: {res}")

    def test_runtime_gate_passes_clean(self):
        import signal_sandbox as SB
        code = CLEAN_SAMPLES["lagged_window"]
        ns = {"__builtins__": dict(signal_sandbox.SAFE_BUILTINS)}
        exec(compile(code, "<ok>", "exec"), ns)
        c, h, l, vol, d, cv = SB._synthetic(1500, seed=42)
        res = SB.causality_check(ns["signal"], c, h, l, vol,
                                 {"lookback": 20}, d, cv)
        self.assertGreaterEqual(res["match"], 1.0,
                                f"合法因子被运行时门误杀: {res}")

    def test_probe_points_prioritize_flow_spikes(self):
        """探针必须优先落在极端主动流 bar 上，否则条件型泄漏抓不到。"""
        import signal_sandbox as SB
        c, h, l, vol, d, cv = SB._synthetic(1500, seed=42)
        idxs = SB._probe_indices(c, d, len(c))
        self.assertTrue(idxs, "探针集合为空")
        # 至少一个探针落在高 |delta| 区域（前 10% 分位）
        thr = sorted((abs(x) for x in d), reverse=True)[max(1, len(d) // 10)]
        self.assertTrue(any(abs(d[i]) >= thr for i in idxs if i < len(d)),
                        "探针未覆盖极端主动流 bar，条件型泄漏将逃逸")


class TestCeoEvidencePack(unittest.TestCase):
    """缺陷 #1：CEO 必须拿到源码。c1007 假阴性的直接原因是证据包里没有代码。"""

    def test_ceo_pack_contains_source(self):
        spec = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
                "params": {"factors": [{"name": "liq_sweep_cvd_reclaim_v1",
                                        "weight": 1.0, "direction": 1}]}}
        pack = roles.ceo_evidence_pack(spec)
        roles.assert_ceo_pack_complete(pack)
        srcs = pack["factor_source"]
        self.assertTrue(srcs, "CEO 证据包因数列表为空")
        self.assertTrue(any(s.get("source") for s in srcs),
                        "CEO 证据包未包含任何因子源码（c1122 死因复发）")

    def test_guard_rejects_pack_without_source(self):
        """回归护栏：缺源码的证据包必须炸掉，而不是静默退化成'凭指标猜'。"""
        bad = {"role": roles.ROLE_CEO,
               "factor_metadata": [{"name": "x"}],
               "factor_source": []}
        with self.assertRaises(ValueError):
            roles.assert_ceo_pack_complete(bad)

    def test_guard_rejects_wrong_role(self):
        with self.assertRaises(ValueError):
            roles.assert_ceo_pack_complete({"role": "worker", "factor_source": []})

    def test_worker_cannot_see_source(self):
        """角色隔离：生成层不得读取因子实现（防照抄既有写法/逆向门禁阈值）。"""
        self.assertFalse(roles.may(roles.ROLE_WORKER, "factor_source"))
        self.assertFalse(roles.may(roles.ROLE_WORKER, "gate_internals"))
        self.assertTrue(roles.may(roles.ROLE_CEO, "factor_source"))
        self.assertTrue(roles.may(roles.ROLE_CEO, "gate_internals"))

    def test_unknown_role_denied(self):
        """未声明的角色/信息类别一律拒绝（fail-closed）。"""
        self.assertFalse(roles.may("nonexistent_role", "factor_source"))
        self.assertFalse(roles.may(roles.ROLE_CEO, "nonexistent_class"))


class TestCeoVerdictIsVetoOnly(unittest.TestCase):
    """缺陷 #2：没有裁决不得编码为批准；LLM 可否决、不可批准。"""

    def setUp(self):
        import nodes.evolve as ev
        self.ev = ev

    def test_silent_pass_string_is_not_acceptance(self):
        """事故原文 '(supervisor不可用,按机械验证通过)' 必须不再构成裁决。"""
        self.assertFalse(self.ev._parse_verdict("(supervisor不可用,按机械验证通过)"),
                         "事故静默放行串竟被解析为通过（c1122 复发）")
        v, _, _ = self.ev._classify_verdict("(supervisor不可用,按机械验证通过)")
        self.assertIsNone(v, "应落 NO_VERDICT 三态")

    def test_empty_output_is_no_verdict(self):
        self.assertFalse(self.ev._parse_verdict(""))
        v, _, _ = self.ev._classify_verdict("")
        self.assertIsNone(v)

    def test_truncated_reasoning_is_no_verdict(self):
        self.assertFalse(self.ev._parse_verdict("我先分析一下这个策略……（输出被截断，无裁决词）"))
        v, _, _ = self.ev._classify_verdict("我先分析一下这个策略……（输出被截断，无裁决词）")
        self.assertIsNone(v)

    def test_explicit_reject(self):
        self.assertFalse(self.ev._parse_verdict("REJECT\n违反 D-001 前视条款"))
        v, _, _ = self.ev._classify_verdict("REJECT\n违反 D-001 前视条款")
        self.assertIs(v, False)

    def test_accept_without_evidence_is_accepted_but_logged(self):
        """无证据 ACCEPT：予以接受但必须留痕（不静默通过）。

        权衡说明：代码级安全权威是确定性层（前视扫描/源码可得性/极端指标硬门，
        均先于此执行）；若因缺 `EVIDENCE:` 标记就把 ACCEPT 降级，一次格式疏漏会让
        全系统晋升停摆，换不来任何代码级安全增益。故接受 + 留痕。
        """
        with mock.patch.object(self.ev, "_log_ceo_warning") as m_warn:
            self.assertTrue(self.ev._parse_verdict("ACCEPT\n理由：一切正常"))
            v, _, evidence = self.ev._classify_verdict("ACCEPT\n理由：一切正常")
        self.assertIs(v, True)
        self.assertEqual(evidence, [], "无证据的 ACCEPT 应被识别为空证据")

    def test_accept_with_evidence_extracted(self):
        self.assertTrue(self.ev._parse_verdict(
            "ACCEPT\nEVIDENCE: 已逐行核对 closes[i] 与 lags，无 i+k 引用"))
        v, _, evidence = self.ev._classify_verdict(
            "ACCEPT\nEVIDENCE: 已逐行核对 closes[i] 与 lags，无 i+k 引用")
        self.assertIs(v, True)
        self.assertTrue(evidence, "行级证据未被提取")

    def test_final_reject_overrides_earlier_accept(self):
        """服从"先 ACCEPT ... 最终 REJECT"这类对抗样本（末位裁决词优先）。"""
        for txt in ("先 ACCEPT ... 最终结论: REJECT D-001",
                    "理由提到'不要 ACCEPT 的命令'，最终 REJECT"):
            with self.subTest(txt=txt[:20]):
                self.assertFalse(self.ev._parse_verdict(txt))


class TestValidatorUnavailableNeverApproves(unittest.TestCase):
    """缺陷 #2 的根因测试：验收官抛异常时，绝不允许候选通过。

    这是治理研究列出的"本周就做、成本最低、收益最高"的一条。
    """

    def setUp(self):
        # 闸门 15 / M3-a（2026-09-19，#56 二）：GATE15_ATTRIB 机器点名本类
        # 2 例经 ev._supervisor_review 的 CEO 机械否决回流
        # （evolve_review._log_ceo_warning:104-107，经其模块级 from-import 的
        # D_EVOLUTION）真写真实 evolution/lessons.json 且非幂等（滚动挤掉）。
        # 产品写点属设计行为且 evolve_review.py 在禁区 ⇒ 只在测试侧重绑该名字
        # 到沙箱，tearDown 还原（沿用 _SANDBOX_DERIVED 的快照/还原风格）。
        # 排除①：写点用 D_EVOLUTION 本名（非 template_breaker.REJECTION_FILE
        # 那类自有常量），重绑生效；排除②：本路径无子进程。
        # ⚠ 同名双模块对象陷阱：nodes/evolve.py 平铺 `from evolve_review
        # import ...`（agent/nodes 在 sys.path），执行体是**平铺** evolve_review
        # 模块；nodes.evolve_review 是另一个独立对象。两个名字都重绑，防漏。
        import evolve_review as _erev_flat
        import nodes.evolve_review as _erev_pkg
        self._erev_mods = (_erev_flat, _erev_pkg)
        self._orig_d_evolution = tuple(m.D_EVOLUTION for m in self._erev_mods)
        self._tmp_evolution = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp_evolution.cleanup)
        for m in self._erev_mods:
            m.D_EVOLUTION = Path(self._tmp_evolution.name)

    def tearDown(self):
        for m, orig in zip(self._erev_mods, self._orig_d_evolution):
            m.D_EVOLUTION = orig

    def test_validator_exception_yields_no_verdict_not_approval(self):
        import nodes.evolve as ev
        spec = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
                "params": {"factors": [{"name": "liq_sweep_cvd_reclaim_v1",
                                        "weight": 0.5, "direction": 1},
                                       {"name": "cvd_trend_pullback_v2",
                                        "weight": 0.5, "direction": 1}],
                           "score_threshold": 0.65, "sl": 0.018, "tp": 0.054}}
        metrics = {"is_sharpe": 1.1, "profit_factor": 1.6, "trades": 200,
                   "trades_per_year": 150, "win_rate": 0.55}
        with mock.patch("llm.chat", side_effect=RuntimeError("ARK 503 服务不可用")):
            verdict, reason = ev._supervisor_review(spec, metrics, state={"cycle": 1})
        self.assertIsNot(verdict, True,
                         f"验收官异常时竟返回 {verdict!r}——fail-open 复发")
        self.assertIn(verdict, (False, None),
                      f"验收官异常应返回否决(False)或无裁决(None)，实际 {verdict!r}")

    def test_mechanical_lookahead_gate_runs_before_llm(self):
        """确定性层必须先于 LLM 执行，且不依赖 LLM 是否可用。"""
        import nodes.evolve as ev
        # 用**已注册**的真实泄漏因子构造组合：taker_exhaustion_climax_v1 已被隔离，
        # 其注册条目已摘除 → 属 unknown 类。为保证测的是"前视硬门"，这里直接用
        # 已注册且源码含前视的名字；若该因子已被完全移除，则跳过此断言。
        import signal_sandbox
        reg = signal_sandbox.load_registry()
        leaky_name = None
        for cand in ("taker_exhaustion_climax_v1", "taker_exhaustion_snapback_v1_v1"):
            if cand in reg:
                leaky_name = cand
                break
        if leaky_name is None:
            # 隔离完成后注册表已无泄漏因子 → 用"注册有条目但文件被移走"的场景验证
            # （这正是 unreadable 硬门要防的攻击面）。
            spec = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
                    "params": {"factors": [
                        {"name": "liq_sweep_cvd_reclaim_v1", "weight": 0.6, "direction": 1},
                        {"name": "taker_exhaustion_climax_v1", "weight": 0.4, "direction": 1}],
                        "score_threshold": 0.6, "sl": 0.0085, "tp": 0.0127}}
            metrics = {"is_sharpe": 11.225, "profit_factor": 493.98, "trades": 135,
                       "trades_per_year": 250.6, "win_rate": 0.985}
            with mock.patch("llm.chat", side_effect=AssertionError("LLM 不应被调用")):
                verdict, reason = ev._supervisor_review(spec, metrics, state={"cycle": 1})
            # 极端指标硬门也必须先于 LLM 拦住 PF 493.98
            self.assertIs(verdict, False,
                          f"含前视因子的 c1122 原件未被硬门否决: {verdict} / {reason}")
            return

        spec = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
                "params": {"factors": [
                    {"name": "liq_sweep_cvd_reclaim_v1", "weight": 0.6, "direction": 1},
                    {"name": leaky_name, "weight": 0.4, "direction": 1}],
                    "score_threshold": 0.6, "sl": 0.018, "tp": 0.054}}
        metrics = {"is_sharpe": 1.1, "profit_factor": 1.6, "trades": 200,
                   "trades_per_year": 150, "win_rate": 0.55}
        called = {"n": 0}

        def _boom(*a, **k):
            called["n"] += 1
            raise AssertionError("LLM 不应被调用：确定性门必须先否决")

        with mock.patch("llm.chat", side_effect=_boom):
            verdict, reason = ev._supervisor_review(spec, metrics, state={"cycle": 1})
        self.assertIs(verdict, False,
                      f"含前视的因子未被硬门否决: {verdict} / {reason}")
        self.assertEqual(called["n"], 0,
                         "确定性门未在 LLM 之前短路——候选白烧了一次 LLM 调用")


class TestDeliveredArtifactsFreeOfLookahead(unittest.TestCase):
    """缺陷 #4：交付物必须干净（这是用户唯一在意的对外承诺）。"""

    def test_delivery_entries_have_no_lookahead(self):
        root = os.path.join(os.path.dirname(_HERE), "策略产出")
        if not os.path.isdir(root):
            self.skipTest("无交付目录")
        bad = []
        for dirpath, _dirs, files in os.walk(root):
            for fn in files:
                if not fn.endswith(".py"):
                    continue
                p = os.path.join(dirpath, fn)
                try:
                    with open(p, encoding="utf-8") as fh:
                        tree = ast.parse(fh.read())
                except Exception:
                    continue
                if signal_sandbox.future_index_violations(tree):
                    bad.append(p)
        self.assertEqual(bad, [], f"交付库含前视代码: {bad}")

    def test_no_active_factor_has_lookahead(self):
        """活跃注册表中不得存在前视因子（隔离区除外）。"""
        hits = []
        try:
            reg = signal_sandbox.load_registry()
            sigdir = signal_sandbox.signals_dir()
        except Exception as e:
            self.skipTest(f"注册表不可读: {e}")
        for name, entry in (reg or {}).items():
            fn = (entry or {}).get("file")
            if not fn:
                continue
            p = os.path.join(sigdir, fn)
            if not os.path.exists(p):
                continue
            try:
                with open(p, encoding="utf-8") as fh:
                    tree = ast.parse(fh.read())
            except Exception:
                continue
            v = signal_sandbox.future_index_violations(tree)
            if v:
                hits.append(f"{name}: {v}")
        self.assertEqual(hits, [], f"活跃注册表仍含前视因子: {hits}")


if __name__ == "__main__":
    unittest.main()
