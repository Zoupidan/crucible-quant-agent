# -*- coding: utf-8 -*-
"""D-110 判据：CEO 终审两道**机械否决门**在依赖失效时必须 fail-closed，且必须留痕。

被测行为（本文件断言的全部内容）：
  1. `_red_flag_gate`     —— |Sharpe|/PF 超阈即否决；**阈值或指标不可得时不得放行**。
  2. `_factor_code_audit` —— 前视/已隔离因子硬否决；**依赖不可得时不得退化成「无违规」**。
  3. 两处降级都必须 `log.warning` 且带来源标记（铁律 10 / 铁律 14 ③）。
  4. 否决理由**只陈述真正触发的那一条**（D-071 家族：判据与呈现不一致）。

为什么要有这一条（不是「装上检测器」而是「装上并布防」）：
  修前的实测（tools/_d110_gate_probe.py，修前一次运行）——
      RED_FLAG_METRICS 失效          -> ''            ← |Sharpe|=9.5/PF=8.2 穿过硬门
      metrics={'sharpe': [1,2]}       -> ''            ← 同上
      load_registry 失效              -> ([], ['因子名'], [])  ← 全部落进 unknown，而
                                        unknown 按本函数自身约定**不否决** ⇒ 整门空转
      降级期间捕获到的日志条数          = 0
  上面三条就是本文件的已知答案对照：任何一条被改回去，本文件必须转红。
"""
import logging
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import evolve_gate  # noqa: E402
import signal_sandbox  # noqa: E402

EXTREME = {"is_sharpe": 9.5, "profit_factor": 8.2}
CLEAN = {"is_sharpe": 1.2, "profit_factor": 1.1}
SPEC = {"symbol": "BTCUSDT", "tf": "5m", "template": "factor_combo",
        "params": {"factors": [{"name": "some_factor_v1"}]}}


class LogCapture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.msgs = []

    def emit(self, record):
        try:
            self.msgs.append(record.getMessage() % record.args if record.args
                             else record.getMessage())
        except Exception:  # noqa: BLE001
            self.msgs.append(record.getMessage())


class _CaptureCtx:
    """把 root logger 的记录收进 list（模块 logger 名为 evolve / stats，向上冒泡到 root）。"""

    def __enter__(self):
        self.cap = LogCapture()
        self.root = logging.getLogger()
        self.old_level = self.root.level
        self.root.setLevel(logging.DEBUG)
        self.root.addHandler(self.cap)
        return self.cap

    def __exit__(self, *exc):
        self.root.removeHandler(self.cap)
        self.root.setLevel(self.old_level)
        return False


def _boom(*_a, **_k):
    raise RuntimeError("simulated dependency failure")


class RedFlagGateFailClosed(unittest.TestCase):
    """门禁一：极端指标硬门。返回 "" = 放行，所以任何降级都不得返回 ""。"""

    def test_normal_path_rejects_extreme_metrics(self):
        r = evolve_gate._red_flag_gate(dict(SPEC), dict(EXTREME))
        self.assertTrue(r, "正常路径必须否决 |Sharpe|=9.5 / PF=8.2")

    def test_normal_path_passes_clean_metrics(self):
        # 对照：证明上一条不是因为「本函数现在无脑否决」。
        self.assertEqual("", evolve_gate._red_flag_gate(dict(SPEC), dict(CLEAN)))

    def test_fails_closed_when_thresholds_unavailable(self):
        import config
        with mock.patch.object(config, "RED_FLAG_METRICS", _boom):
            r = evolve_gate._red_flag_gate(dict(SPEC), dict(EXTREME))
        self.assertTrue(r, "阈值不可得时不得放行（修前此处返回 ''）")
        self.assertIn("不可评估", r)

    def test_fails_closed_on_non_numeric_metric(self):
        r = evolve_gate._red_flag_gate(dict(SPEC), {"sharpe": [1, 2]})
        self.assertTrue(r, "指标非数值时不得放行（修前此处返回 ''）")

    def test_logs_source_marker_on_degradation(self):
        import config
        with _CaptureCtx() as cap:
            with mock.patch.object(config, "RED_FLAG_METRICS", _boom):
                evolve_gate._red_flag_gate(dict(SPEC), dict(EXTREME))
        hits = [m for m in cap.msgs if "GATE-REDFLAG-DEGRADED" in m]
        self.assertTrue(hits, "降级必须留痕（修前 0 条）：%r" % (cap.msgs[-3:],))
        self.assertIn("RED_FLAG_METRICS", hits[0])

    def test_message_names_only_triggered_condition(self):
        # 只因 |Sharpe| 超阈时，不得声称 PF 也超阈。
        r = evolve_gate._red_flag_gate(dict(SPEC), {"is_sharpe": 9.5})
        self.assertIn("|Sharpe|=9.50", r)
        self.assertNotIn("PF=", r, "未触发的条件不得出现在否决理由里（D-071 家族）")
        # 对照：两个都触发时两条都要在
        r2 = evolve_gate._red_flag_gate(dict(SPEC), {"is_sharpe": 9.5, "profit_factor": 8.2})
        self.assertIn("|Sharpe|=9.50", r2)
        self.assertIn("PF=8.20", r2)

    def test_override_lookup_failure_still_rejects_and_leaves_trace(self):
        # key_of 失效不得把超阈候选放行，且豁免通道失效必须留痕。
        with _CaptureCtx() as cap:
            with mock.patch.object(evolve_gate, "population",
                                   mock.Mock(key_of=_boom)):
                r = evolve_gate._red_flag_gate(dict(SPEC), dict(EXTREME))
        self.assertTrue(r)
        self.assertIn("key_of", "\n".join(m for m in cap.msgs if "DEGRADED" in m))


class FactorAuditFailClosed(unittest.TestCase):
    """门禁二：因子源码前视审计。三元组里空 = 审计通过，所以依赖不可得不得返回空。"""

    def test_normal_path_reports_clean_registered_factor(self):
        # 对照：注册表可读、因子已注册、源码可解析 ⇒ 不该被误杀。
        reg = signal_sandbox.load_registry()
        name = None
        for n, e in reg.items():
            if e.get("file") and os.path.exists(
                    os.path.join(signal_sandbox.signals_dir(), e["file"])):
                name = n
                break
        self.assertIsNotNone(name, "需要一个注册且可读的对照因子")
        spec = {"params": {"factors": [{"name": name}]}}
        viol, unreadable, unknown = evolve_gate._factor_code_audit(spec)
        self.assertEqual(([], [], []), (viol, unreadable, unknown),
                         "正常路径不得把干净因子判成不可读/未知")

    def _assert_rejected_not_ignored(self, spec):
        viol, unreadable, unknown = evolve_gate._factor_code_audit(spec)
        self.assertEqual(([], []), (viol, unknown))
        self.assertEqual(["some_factor_v1"], unreadable,
                         "依赖不可得时必须落进 unreadable（=硬否决），不得退化成 unknown")

    def test_fails_closed_when_registry_unavailable(self):
        with mock.patch.object(signal_sandbox, "load_registry", side_effect=_boom):
            self._assert_rejected_not_ignored(dict(SPEC))

    def test_fails_closed_when_quarantine_list_unavailable(self):
        with mock.patch.object(signal_sandbox, "quarantined_names", side_effect=_boom):
            self._assert_rejected_not_ignored(dict(SPEC))

    def test_fails_closed_when_sandbox_unimportable(self):
        with mock.patch.dict(sys.modules, {"signal_sandbox": None}):
            self._assert_rejected_not_ignored(dict(SPEC))

    def test_logs_source_marker_on_degradation(self):
        with _CaptureCtx() as cap:
            with mock.patch.object(signal_sandbox, "load_registry", side_effect=_boom):
                evolve_gate._factor_code_audit(dict(SPEC))
        hits = [m for m in cap.msgs if "GATE-LOOKAHEAD-DEGRADED" in m]
        self.assertTrue(hits, "降级必须留痕（修前 0 条）")
        self.assertIn("load_registry", hits[0])


class ConsumerActuallyRejects(unittest.TestCase):
    """① 消费方那一关：unreadable / 非空否决理由在真实消费方处**真的变成拒绝**。

    `_supervisor_review` 的机械否决块在任何 LLM 调用之前，所以不需要 mock LLM；
    走到否决就返回 ⇒ 若门失效，测试会因为「真的去调 LLM」而失败。
    """

    def _review(self):
        import evolve_review
        with mock.patch.object(evolve_review, "_log_ceo_warning",
                               lambda *a, **k: None):
            return evolve_review._supervisor_review(dict(SPEC), dict(EXTREME))

    def test_extreme_metric_candidate_is_rejected_by_real_consumer(self):
        ok, why = self._review()
        self.assertFalse(ok)
        self.assertIn("极端指标", why)

    def test_unreadable_factor_is_rejected_by_real_consumer(self):
        import evolve_review
        with mock.patch.object(evolve_review, "_log_ceo_warning",
                               lambda *a, **k: None):
            with mock.patch.object(signal_sandbox, "load_registry", side_effect=_boom):
                ok, why = evolve_review._supervisor_review(dict(SPEC), dict(EXTREME))
        self.assertFalse(ok)
        self.assertIn("源码不可得", why)


if __name__ == "__main__":
    unittest.main()