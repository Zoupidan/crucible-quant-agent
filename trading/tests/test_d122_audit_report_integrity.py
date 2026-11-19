"""D-122 契约测试：CEO 日报的三处报表失真（2026-10-01）。

背景
----
2026-10-02 的每日审计告警（`evolution/daily_audit.json` 末条 cycle 3927，verdict `alarm`）
里，三条**事实**全部为真，但**报表把它们印成了另一种东西**，于是 supervisor LLM 据此下达了
指向已下线测试夹具的处置指令。三个缺陷全在 `agent/nodes/audit.py`（**非**禁区文件）：

① **同一段自相矛盾的扫描数**（`_lookahead_audit_check`）
   汇总行硬编码 `"853 因子扫描"`（2026-09-12 的插件数），而**紧接着的下一行**挂着 T9a
   实测的「覆盖 854 个因子（扫描文件数=854）」⇒ 同一份日报同时声称 853 与 854。
   真机 `evolution/factor_eval.json` 实测 `evaluated_count=854`。
   ⇒ 判据：扫描数**只从本轮 T9a 实测行取**；取不到就**不写数**，不许回落到陈旧常量。

② **点估计当结论**（`_canary_check`）
   原样印 `sensitivity`/`specificity` 两个点估计且不带分母。真机实测 **1.0 / 1.0，
   而干净金丝雀只有 4 只** ⇒ 告警把它读成「门禁自曝能力正常」。4 只样本上「特异度 1.0」
   的分辨率只有 1/4。
   ⇒ 判据：分母与分辨率**必须印在同一行**。**不改** ✅/⚠️/🚨 判定、不动 canary 门禁本身
   （小样本不是缺陷；改成告警即 D-112 刷屏）。

③ **「读不到」被渲染成「池空了」+「下线因子的共线对被当成活跃池的问题」**
   （`_factor_pool_health_check`）
   * `except Exception: pass` ⇒ 任何读取失败都渲染成「在册活跃因子≈**0**个」「无高相关对」
     （D-117：空 ≠ 读不到）。**方向：显式化**，不翻转门禁。
   * `high_corr_pairs[:4]` 原样取前 4 条当真机池的共线性问题报出。真机实测
     **32 对全部发生在已判 `dropped_redundant`/`dropped_inactive` 的因子之间、
     活跃池内部 0 对**（其中 28 对是 `causal_test_plugin_v1~v8` 这 8 份自愈层
     写入的克隆夹具）⇒ 告警据此下达的「每簇保留一个代表、组合层加同簇互斥与权重上限」
     **指向的是已下线的测试夹具**。
   ⇒ 判据：按**池成员身份分区**并披露分母。**不加阈值**（AGENTS.md §1.2：不得拿拟合阈值
     当门禁；§9 #1：继续调门禁是错的方向）。

本文件**不改任何门禁行为**，只钉死「报表必须说的和真读数一致」。
"""
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for _p in (AGENT, os.path.join(AGENT, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nodes.audit as audit  # noqa: E402

SRC = Path(audit.__file__).read_text(encoding="utf-8")

# 真机实测 T9a 行（`evolution/daily_audit.json` cycle 3927, 2026-10-02）
T9A_REAL = "✅ T9a 插件因子前视扫描覆盖 854 个因子（不再是 0） (扫描文件数=854)"


class _FakeProc(object):
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def _lookahead(out, rc=0):
    return mock.patch("subprocess.run",
                      return_value=_FakeProc(rc, out))


# ---------------------------------------------------------------- ① 扫描数
class TestD122ScanCountDerived(unittest.TestCase):
    """汇总行里的因子扫描数必须来自本轮实测，且不许写死。"""

    def test_count_matches_measured_t9a(self):
        """must-fail：真机本轮实测 854 ⇒ 汇总行不得再说 853。"""
        with _lookahead(T9A_REAL + "\n"):
            res = audit._lookahead_audit_check()
        joined = " ".join(res)
        self.assertIn("854 因子扫描", joined)
        self.assertNotIn("853", joined)

    def test_no_two_counts_in_one_report_block(self):
        """must-fail：同一段里出现两个不同的因子扫描数 = 自相矛盾（原缺陷的精确形态）。

        ⚠️ **这条判据的第一版只数 `N 个因子`，被 negtest 打红后才补全**（第一版在回退树
        上是绿的 ⇒ 它压根没抓到原缺陷）：修前汇总行写的是「**853 因子扫描**」、
        T9a 行写的是「覆盖 **854 个因子**」，两种措辞都出现、却只有一个匹配 `个因子`。
        ⇒ 两种形态都必须计入，否则「自相矛盾」这个不变量形同虚设。
        """
        with _lookahead(T9A_REAL + "\n"):
            res = audit._lookahead_audit_check()
        counts = set(re.findall(r"(\d+)\s*(?:个因子|因子扫描)", " ".join(res)))
        self.assertLessEqual(len(counts), 1, "同一段日报出现多个互相矛盾的因子扫描数: %s" % counts)
        # 能力自检：判据必须能抓到**修前的那个具体形态**（不是「能匹配正则」而已）
        self.assertEqual(set(re.findall(r"(\d+)\s*(?:个因子|因子扫描)",
                                        "853 因子扫描 + 覆盖 854 个因子")),
                         {"853", "854"}, "判据抓不到修前的矛盾形态")

    def test_absent_t9a_writes_no_number(self):
        """must-fail：T9a 行取不到时**不许**回落到任何陈旧常量。"""
        with _lookahead("全部通过\n"):
            res = audit._lookahead_audit_check()
        summary = res[0]
        self.assertTrue(summary.startswith("✅ 前视审计全部通过"))
        self.assertNotRegex(summary, r"\d", "取不到实测值时汇总行仍写死了数字: %r" % summary)

    def test_fail_path_unchanged(self):
        """对照：未通过时的 🚨 措辞与失败项列示不变（本轮没动门禁）。"""
        with _lookahead("❌ T9a 因子 x 前视\n❌ T9b 因子 y 前视\n", rc=1):
            res = audit._lookahead_audit_check()
        self.assertTrue(res[0].startswith("🚨 前视审计未通过"))
        self.assertIn("失败项 2 条", res[0])
        self.assertIn("T9a 因子 x 前视", res[1])

    def test_source_has_no_hardcoded_scan_count(self):
        """源码文本锁：任何**字符串字面量**里都不许带死数字 + 因子扫描（D-071 复发源）。

        判据按 AST 取 `ast.Constant` 字面量，**不是**正则扫全文——否则注释里引用旧值的
        说明文字会把判据带红（这正是我自己第一版的错：注释里的 `"853 因子扫描"`）。
        """
        import ast
        lits = [n.value for n in ast.walk(ast.parse(SRC))
                if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        bad = [s for s in lits if re.search(r"\d+\s*因子扫描", s)]
        self.assertEqual(bad, [], "报表字符串里写死了因子扫描数: %s" % bad)
        # 反向锁：判据本身必须真能抓到（拿一个已知坏字符串试它）
        self.assertTrue(re.search(r"\d+\s*因子扫描", '"853 因子扫描"'),
                        "判据失去检测能力：连已知坏样本都抓不到")


# ---------------------------------------------------------------- ② 金丝雀
class TestD122CanaryDenominator(unittest.TestCase):
    """点估计必须带着分母与分辨率一起报。"""

    @staticmethod
    def _run(payload):
        with mock.patch.dict(sys.modules):
            fake = mock.MagicMock()
            fake.run_canary_suite.return_value = payload
            sys.modules["canary"] = fake
            return audit._canary_check()

    def test_discloses_denominators(self):
        """must-fail：原实现印 1.0/1.0 但不带分母 ⇒ 告警读成「门禁自曝能力正常」。"""
        line = self._run({"sensitivity": 1.0, "specificity": 1.0,
                          "leak_canaries": 12, "clean_canaries": 4})[0]
        self.assertIn("12", line)
        self.assertIn("4 只干净金丝雀", line)
        self.assertIn("分辨率", line)
        self.assertIn("点估计", line)

    def test_small_n_specificity_not_presented_as_proof(self):
        """must-fail：4 只干净金丝雀上的 1.0 必须自带 1/4 分辨率。"""
        line = self._run({"sensitivity": 1.0, "specificity": 1.0,
                          "leak_canaries": 12, "clean_canaries": 4})[0]
        self.assertIn("1/4", line)
        self.assertIn("不构成", line)

    def test_large_n_no_new_alarm(self):
        """对照：n 变大不得翻成 ⚠️/🚨（D-112：不得靠刷屏表达样本量小）。

        ⚠️ 这条**必须能在回退树上绿** —— 它守的是「不新增告警」这个方向；
        若把分辨率措辞也塞进来，它就只在修后成立，negtest 的 R2 控制组就会假红
        （第一版就是这样被 negtest 判为「分类错」的）。
        """
        line = self._run({"sensitivity": 1.0, "specificity": 1.0,
                          "leak_canaries": 500, "clean_canaries": 500})[0]
        self.assertTrue(line.startswith("✅"), "样本量大时不该告警: %r" % line)

    def test_large_n_reports_resolution(self):
        """must-fail：n 大了也要报分辨率（1/500），不能只在小 n 时给分母。"""
        line = self._run({"sensitivity": 1.0, "specificity": 1.0,
                          "leak_canaries": 500, "clean_canaries": 500})[0]
        self.assertIn("1/500", line)

    def test_zero_n_does_not_crash(self):
        """方向对照：分母缺失/为 0 时不许 ZeroDivisionError，也不许把 n 说成 0 分辨率。"""
        line = self._run({"sensitivity": 1.0, "specificity": 1.0,
                          "leak_canaries": 0, "clean_canaries": None})[0]
        self.assertTrue(line.startswith("✅"))
        self.assertNotIn("1/0", line)

    def test_incident_and_noisy_unchanged(self):
        """对照：事故/噪声两条分支逐字不变（本轮只改通过分支的呈现）。"""
        inc = self._run({"incident": True, "escaped_leaks": ["t9a:x"],
                         "sensitivity": 0.0, "specificity": 1.0})
        self.assertTrue(inc[0].startswith("🚨 金丝雀事故"))
        self.assertIn("t9a:x", inc[0])
        noisy = self._run({"noisy_gate": True, "false_positives": ["clean:y"],
                           "sensitivity": 1.0, "specificity": 0.0})
        self.assertTrue(noisy[0].startswith("⚠️ 金丝雀噪声化"))
        self.assertIn("clean:y", noisy[0])


# ------------------------------------------------------- ③ 因子池：分区/读数
def _prod_factor_eval():
    """真机 `evolution/factor_eval.json`（2026-10-01 04:36 产物）的结构与比例。

    实测：active_factor_count=25、evaluated_count=854、high_correlation_pairs=32
    （其中 28 对涉及 `causal_test_plugin_v1~v8`）、dropped_redundant=126、
    dropped_inactive=130。**32 对全部落在已下线两桶，活跃池内部 0 对。**
    """
    actives = [{"factor": "alpha%03d_001_v1@15m" % i, "ic": 0.021, "ir": 0.4,
                "active_rate": 0.5, "turnover": 0.3, "tf": "15m", "name": "n%03d" % i}
               for i in range(1, 26)]
    actives[2]["ic"] = 0.001                       # 供「低信息系数预警」对照使用
    pairs, redundant, inactive = [], [], []
    for v in range(1, 9):                          # 8 份自愈层写入的克隆夹具
        fid = "causal_test_plugin_v%d@15m" % v
        redundant.append({"factor": fid, "ic": -0.033,
                          "redundant_with": "velocity_exhaustion_flip_v1@15m(结构全冗余)"})
        for w in range(v + 1, 9):
            pairs.append({"factor_a": fid, "factor_b": "causal_test_plugin_v%d@15m" % w,
                          "correlation": 1.0})
    for i in range(1, 10):                          # 28 对夹具对之外的普通因子对
        pairs.append({"factor_a": "cvd_a_v%d@15m" % i, "factor_b": "cvd_b_v%d@15m" % i,
                      "correlation": 0.91})
        inactive.append({"factor": "cvd_a_v%d@15m" % i, "ic": 0.01, "turnover": 0.2})
    redundant += [{"factor": "extra_redundant_v%d@15m" % i, "ic": 0.004,
                   "redundant_with": "x@15m"} for i in range(1, 118)]
    inactive += [{"factor": "extra_inactive_v%d@15m" % i, "ic": 0.002,
                  "turnover": 0.1} for i in range(1, 119)]
    return {
        "active_factor_count": len(actives), "active_factors": actives,
        "evaluated_count": 854, "correlation_matrix": [],
        "high_correlation_pairs": pairs, "dropped_redundant": redundant,
        "dropped_inactive": inactive,
        "governance": {"ic_threshold": 0.005, "correlation_threshold": 0.85,
                       "max_active_factors": 25, "generator": "factor_eval.build_active_report"},
    }


class _EvalFixture(object):
    """把 `D_EVOLUTION` 指向临时目录，写真实形状的 `factor_eval.json`。"""

    def __init__(self, payload, raw=None):
        self.payload = payload
        self.raw = raw

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        if self.raw is None:
            (root / "factor_eval.json").write_text(
                json.dumps(self.payload, ensure_ascii=False), encoding="utf-8")
        elif self.raw is not None:
            (root / "factor_eval.json").write_text(self.raw, encoding="utf-8")
        self._paused = mock.patch.object(audit, "D_EVOLUTION", root)
        self._ctl = mock.patch.object(audit.ceo_controls, "load_controls",
                                      return_value={"factor_paused": [
                                          "causal_test_plugin_v2@15m",
                                          "causal_test_plugin_v3@15m",
                                          "causal_test_plugin_v4@15m",
                                          "causal_test_plugin_v5@15m"]})
        self._paused.start()
        self._ctl.start()
        return self

    def __exit__(self, *exc):
        self._ctl.stop()
        self._paused.stop()
        self._tmp.cleanup()
        return False


def _run_pool(payload=None, raw=None):
    with _EvalFixture(payload, raw) if (payload is not None or raw is not None) else \
            mock.patch.object(audit.ceo_controls, "load_controls", return_value={}):
        return audit._factor_pool_health_check({"cycle": 3927})


class TestD122PoolPartitioned(unittest.TestCase):
    """已下线因子的共线对不得被当成活跃池的治理问题报出。"""

    def test_off_pool_pairs_not_reported_as_pool_problem(self):
        """must-fail：真机形状下 32 对全在已下线桶 ⇒ 不得建议去重/暂停。"""
        out = _run_pool(_prod_factor_eval())
        joined = "\n".join(out)
        self.assertIn("活跃池内 0 对", joined)
        self.assertIn("涉及已下线因子 37 对", joined)
        self.assertNotIn("建议去重/暂停次优因子", joined)

    def test_in_pool_pairs_still_actionable(self):
        """对照：活跃池内部真有共线对时，告警与去重建议**必须**照旧出现（不得把真问题也消音）。"""
        payload = _prod_factor_eval()
        payload["high_correlation_pairs"].insert(0, {
            "factor_a": "alpha001_001_v1@15m", "factor_b": "alpha002_001_v1@15m",
            "correlation": 0.97})
        out = "\n".join(_run_pool(payload))
        self.assertIn("活跃池内 1 对", out)
        self.assertIn("建议去重/暂停次优因子", out)
        self.assertIn("alpha001_001_v1@15m", out)

    def test_in_pool_pair_still_gets_action_advice(self):
        """对照：活跃池内部真有共线对时，**去重/暂停建议必须照旧发出**。

        与上面那条分开是刻意的：本轮修的是「不把已下线因子的对当成池内问题」，
        **不是**取消去重建议。D-071：若判据把这两件事混成一条，修好一个方向就会
        把另一个方向悄悄消音，而检测器看不出来。
        """
        payload = _prod_factor_eval()
        payload["high_correlation_pairs"].insert(0, {
            "factor_a": "alpha001_001_v1@15m", "factor_b": "alpha002_001_v1@15m",
            "correlation": 0.97})
        out = "\n".join(_run_pool(payload))
        self.assertIn("建议去重/暂停次优因子", out)
        self.assertIn("alpha002_001_v1@15m", out)

    def test_unknown_bucket_disclosed(self):
        """must-fail：既不在活跃池、也不在已下线两桶的对必须显式披露，不得静默混进前者。"""
        payload = _prod_factor_eval()
        payload["high_correlation_pairs"].insert(0, {
            "factor_a": "ghost_a@15m", "factor_b": "ghost_b@15m", "correlation": 0.99})
        out = "\n".join(_run_pool(payload))
        self.assertIn("口径不明 1 对", out)
        self.assertIn("ghost_a@15m", out)
        self.assertIn("活跃池内 0 对", out)

    def test_count_line_still_carries_pause_list(self):
        """对照：健康数据的计数栏与暂停清单照旧（没顺手删掉有用信息）。"""
        out = "\n".join(_run_pool(_prod_factor_eval()))
        self.assertIn("在册活跃因子≈25个", out)
        self.assertIn("当前已暂停因子4个", out)
        self.assertIn("causal_test_plugin_v2@15m", out)

    def test_low_ic_line_preserved(self):
        """对照：低信息系数预警不受本次改动影响。"""
        out = "\n".join(_run_pool(_prod_factor_eval()))
        self.assertIn("低信息系数预警", out)
        self.assertIn("alpha003_001_v1@15m", out)

    def test_no_pairs_writes_no_corr_line(self):
        """对照：没有共线对时不许凭空造一栏（D-112 不得刷屏）。"""
        payload = _prod_factor_eval()
        payload["high_correlation_pairs"] = []
        out = "\n".join(_run_pool(payload))
        self.assertNotIn("高相关共线性对", out)
        self.assertNotIn("口径不明", out)


class TestD122UnreadableNotZero(unittest.TestCase):
    """「读不到」必须显式化，且不得渲染成「池空了」（D-117）。"""

    def test_corrupt_json_not_rendered_as_zero(self):
        """must-fail：损坏的产物原先被渲染成「在册活跃因子≈0个」。"""
        out = "\n".join(_run_pool(raw="{ this is not json"))
        self.assertIn("不可得", out)
        self.assertNotIn("≈0", out)
        self.assertNotIn("高相关共线性对", out)
        self.assertIn("不是「活跃因子 0 个」", out)

    def test_missing_file_not_rendered_as_zero(self):
        """方向对照：文件缺失同样必须披露，不许写 0。"""
        with _EvalFixture(_prod_factor_eval()):
            Path(audit.D_EVOLUTION / "factor_eval.json").unlink()
            out = "\n".join(audit._factor_pool_health_check({"cycle": 1}))
        self.assertIn("不可得", out)
        self.assertIn("不存在", out)
        self.assertNotIn("≈0", out)

    def test_wrong_shape_disclosed_not_silently_empty(self):
        """must-fail：一个键都认不出来的形状不得静默给「≈0 个」的空读数（D-117）。"""
        out = "\n".join(_run_pool(raw='{"unexpected_key": 1}'))
        self.assertIn("不可得", out)
        self.assertIn("形状无法识别", out)
        self.assertNotIn("≈0", out)

    def test_legitimately_empty_pool_still_reports_zero(self):
        """对照：真的空池（键在、数组为空）照实报 0，不许把「空」也当成不可得。"""
        payload = {"active_factors": [], "high_correlation_pairs": [],
                   "dropped_redundant": [], "dropped_inactive": []}
        out = "\n".join(_run_pool(payload))
        self.assertIn("在册活跃因子≈0个", out)
        self.assertNotIn("不可得", out)

    def test_read_failure_is_logged(self):
        """判据须有可观测出口：读不到必须打日志（D-110/113 的可见性要求）。"""
        with self.assertLogs(audit.log, level="WARNING") as cm:
            _run_pool(raw="{ broken")
        self.assertTrue(any("FACTOR-POOL-READ-FAIL" in m for m in cm.output), cm.output)


class TestD122NoGateChange(unittest.TestCase):
    """本轮不得顺手加阈值、改门禁或引入新告警级别（D-071：不得按计数批量修）。"""

    def test_no_new_gate_constants(self):
        self.assertNotRegex(SRC, r"threshold\s*=\s*0?\.\d+",
                            "不得在本文件新增拟合阈值（AGENTS.md §1.2）")

    @staticmethod
    def _code_strings(src):
        """取**可执行代码**里的字符串字面量，排除 docstring（注释本就不进 AST）。

        ⚠️ 判据必须量「代码在拿因子名做什么判断」，不是「文件里有没有出现过这个名字」——
        本函数自己的 docstring 就把这 8 个夹具名当证据引着（第一版因此假红）。
        """
        import ast
        tree = ast.parse(src)
        docs = {id(n.value) for n in ast.walk(tree)
                if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
                and isinstance(n.value.value, str)}
        return [n.value for n in ast.walk(tree)
                if isinstance(n, ast.Constant) and isinstance(n.value, str)
                and id(n) not in docs]

    def test_partition_uses_artifact_buckets(self):
        """must-fail：分区判据必须来自 factor_eval.json 自带的桶。

        回退树里这三个键**只有 `active_factors` 出现过**（实测），即修前根本不分区 ——
        这正是「已下线因子的 37 对被当活跃池问题」的成因。
        """
        for key in ("dropped_redundant", "dropped_inactive", "active_factors"):
            self.assertIn(key, SRC, "分区判据必须来自 factor_eval.json 自带的 %s" % key)

    def test_no_factor_name_pattern_judgement(self):
        """对照（回退树也必须绿）：判据不许靠因子**名字**做模式匹配。

        方向与上一条相反 —— 这一条守的是「不得拟合」：哪怕修后分区要靠名字，
        这条也必须红。它能在两棵树上同时绿，才说明它不是缺陷探测器。
        """
        hits = [s for s in self._code_strings(SRC) if "causal_test" in s or "mock_cvd" in s]
        self.assertEqual(hits, [], "不得靠测试夹具的名字模式做判据（那是拟合出来的规则）: %s" % hits)
        # 能力自检：判据必须真能在代码里抓到（拿一个已知坏样本试它）
        self.assertEqual([s for s in self._code_strings('if n == "causal_test_plugin_v1": pass')
                          if "causal_test" in s],
                         ['causal_test_plugin_v1'], "判据失去检测能力")

    def test_check_still_returns_three_kinds(self):
        """对照：健康路径仍返回 计数 + 低IC + 共线分区 三类行，不回归。"""
        out = _run_pool(_prod_factor_eval())
        self.assertGreaterEqual(len(out), 3)
        self.assertTrue(out[0].startswith("因子池监控"))


if __name__ == "__main__":
    unittest.main()
