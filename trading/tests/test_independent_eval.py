# -*- coding: utf-8 -*-
"""独立评估器判据锁（第三块地基）。

**这一份测试要防的是什么**：本项目最大的隐性缺陷是「判据与它的 docstring 不一致」
（D-071）与「没测到被报成测了没问题」。所以这里不讲"跑通了"，只钉两件事：

1. **该 FAIL 的必须 FAIL**：前视、零成本、数据缺口、不可复现、收益集中在 1 个标的
   —— 每一维都有一个 must-fail 夹具，而且夹具是**真的坏**（前视插件是真读未来的
   代码，不是打标记）；
2. **测不到的必须是 UNKNOWN，且断言它不等于 PASS**：缺字段、空产物、只有模板没有
   可执行信号 —— 这些都**不许**悄悄变成 PASS。

还有两条结构锁：
3. **独立性**（AST + 源码文本）：本模块不得 import 任何生成/策略模块，
   **也不得 import `backtest_lib`** —— 后者是被评估的引擎本身；
4. **只读**：源码里不得出现写模式 `open` / `os.remove` / `write_json_atomic`。

以及一条容易忘但会直接毁掉判据的锁：**输出无时钟**（同一产物两次调用逐字节相同），
因为一个自己不可复现的评估器没资格要求产物可复现。
"""
import ast
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import tokenize
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import independent_eval as IE  # noqa: E402

STEP = 300
START_TS = 1600000000


# ===========================================================================
# 夹具（全部确定性构造，不用 random）
# ===========================================================================
def _rows_from(closes, step=STEP, start_ts=START_TS):
    rows = []
    for i, c in enumerate(closes):
        o = closes[i - 1] if i else c
        rows.append({
            "ts": start_ts + i * step,
            "open": o, "high": max(o, c), "low": min(o, c),
            "close": c, "volume": 1000.0,
        })
    return rows


def _trend_closes(n_seg=5, seg=400, up=0.0006, dn=-0.00045):
    """趋势/回调交替：sma_cross 能吃上涨段、避开下跌段（确定性）。"""
    px = [100.0]
    for s in range(n_seg):
        rate = up if s % 2 == 0 else dn
        for _ in range(seg):
            px.append(px[-1] * (1.0 + rate))
    return px


def _saw_closes(cycles=60, period=20, amp=0.001, drift=0.000002):
    """锯齿：动量策略频繁进出，毛利够薄 ⇒ 成本一提就翻负（V2 的 must-fail）。"""
    px = [100.0]
    for _ in range(cycles):
        for k in range(period):
            r = (amp / (period / 2.0)) if k < period // 2 else -(amp / (period / 2.0))
            px.append(px[-1] * (1.0 + r + drift))
    return px


def _monotone_closes(n=1200, rate=0.0004):
    px = [100.0]
    for _ in range(n - 1):
        px.append(px[-1] * (1.0 + rate))
    return px


#: 真·前视：用**下一根 bar** 定方向（经典写法，不是打标记）
LOOKAHEAD_1 = """
def signal(rows, params):
    n = len(rows)
    out = [0.0] * n
    for i in range(n - 1):
        out[i] = 1.0 if rows[i + 1]["close"] > rows[i]["close"] else 0.0
    return out
"""

#: 深 3 根的前视：影响面不止最后一根 ⇒ 过去段**收益**也会变（V1 的收益 arm）
LOOKAHEAD_3 = """
def signal(rows, params):
    n = len(rows)
    out = [0.0] * n
    for i in range(n - 3):
        out[i] = 1.0 if rows[i + 3]["close"] > rows[i]["close"] else 0.0
    return out
"""

#: 因果实现（只用 i 及以前）——V1 的 must-pass
CAUSAL_PLUGIN = """
def signal(rows, params):
    n = len(rows)
    out = [0.0] * n
    fast, slow = 5, 20
    for i in range(n):
        if i + 1 >= slow:
            f = sum(rows[j]["close"] for j in range(i - fast + 1, i + 1)) / fast
            s = sum(rows[j]["close"] for j in range(i - slow + 1, i + 1)) / slow
            out[i] = 1.0 if f > s else 0.0
    return out
"""

#: 沙箱越界：想开文件（只读信任边界必须拦住 ⇒ UNKNOWN，不许 PASS）
PLUGIN_USES_OPEN = """
def signal(rows, params):
    with open("/etc/passwd") as f:
        f.read()
    return [0.0] * len(rows)
"""

_NO_SIGNAL = """
x = 1
"""


def _art_plugin(code, rows=None, **extra):
    a = {"plugin_code": code, "symbol": "BTCUSDT", "tf": "5m",
         "rows": rows if rows is not None else _rows_from(_saw_closes())}
    a.update(extra)
    return a


def _clean_artifact(rows=None):
    """五维全绿的最小产物：自带因果信号 + 完整行情 + 跨标的贡献 + 两次一致跑次。"""
    art = {
        "plugin_code": CAUSAL_PLUGIN,
        "symbol": "BTCUSDT", "tf": "5m",
        "rows": rows if rows is not None else _rows_from(_trend_closes()),
        "fee_bps": IE.FEE_BPS_BASE,
        "by_symbol": {
            "AAA": {"total_return": 0.12},
            "BBB": {"total_return": 0.08},
            "CCC": {"total_return": 0.05},
            "DDD": {"total_return": 0.03},
        },
        "runs": [
            {"sharpe": 0.7412, "total_return": 0.1531, "trades": 37},
            {"sharpe": 0.7412, "total_return": 0.1531, "trades": 37},
        ],
    }
    return art


def _dim(res, key):
    return (res.get("dimensions") or {}).get(key) or {}


_CLOCK_KEY_NAMES = {"timestamp", "evaluated_at", "generated_at", "created_at",
                    "run_at", "now", "now_ms", "elapsed_ms", "elapsed_s", "duration_s"}


def _clock_keys(obj, found=None):
    """递归收集输出里的"时钟字段名"（按键名判，不按子串判）。"""
    found = set() if found is None else found
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in _CLOCK_KEY_NAMES:
                found.add(k)
            _clock_keys(v, found)
    elif isinstance(obj, list):
        for v in obj:
            _clock_keys(v, found)
    return found


def _code_only(path):
    """剔除注释与**所有字符串字面量**后的源码（与 test_stats_contract 同源口径）。

    必须如此：docstring 里刻意写着「不 import backtest_lib」这类说明，
    不剔除会把说明本身判成违规。
    """
    with open(path, encoding="utf-8") as f:
        src = f.read()
    out = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type in (tokenize.COMMENT, tokenize.STRING):
                continue
            out.append(tok.string)
    except (tokenize.TokenError, IndentationError):
        return src
    return "\n".join(out)


# ===========================================================================
# V1 前视（扰动法）
# ===========================================================================
class TestV1Lookahead(unittest.TestCase):
    def test_must_fail_one_step_lookahead(self):
        """must-fail：用未来 bar 定方向 ⇒ V1 FAIL，总判 FAIL。"""
        res = IE.evaluate(_art_plugin(LOOKAHEAD_1))
        d = _dim(res, "V1_lookahead")
        self.assertEqual(d["status"], IE.FAIL, d.get("reason"))
        self.assertEqual(res["verdict"], IE.FAIL)
        # 证据必须是"切点之前就有 bar 变了"，而不是空口
        self.assertGreater(d["evidence"]["n_ran"], 0)
        bad = [c for c in d["evidence"]["checks"]
               if (c.get("mismatch_count") or 0) > 0]
        self.assertTrue(bad, "FAIL 必须有具体命中的检查项")
        # 命中的 bar 必须落在切点之前（说明"过去"被未来污染）
        self.assertLessEqual(bad[0]["first_mismatch_idx"], bad[0]["cut"])
        # **关键**：挡住它的必须是**扰动**臂，不能只靠"截断"这条更容易的路
        # （单切点曾把这个前视插件判成 PASS，是 zigzag_down 相位才把判读翻过来的）
        self.assertTrue([c for c in bad if c["mode"] in IE.PERTURB_MODES],
                        "前视必须被扰动法抓住，而不是只有截断 arm 命中")

    def test_must_fail_deep_lookahead_changes_past_pnl(self):
        """must-fail：深 3 根前视 ⇒ 过去段**收益**也跟着变（任务要的"重算收益"）。"""
        res = IE.evaluate(_art_plugin(LOOKAHEAD_3))
        d = _dim(res, "V1_lookahead")
        self.assertEqual(d["status"], IE.FAIL, d.get("reason"))
        deltas = [c.get("pnl_head_delta") for c in d["evidence"]["checks"]
                  if c.get("pnl_head_delta") not in (None, 0.0)]
        self.assertTrue(deltas, "深前视必须让过去段收益变化，否则收益 arm 没生效")

    def test_must_pass_causal_plugin(self):
        """must-pass：因果插件在 5 切点 × 4 扰动 + 截断下全 0 命中 ⇒ V1 PASS。"""
        res = IE.evaluate(_clean_artifact())
        d = _dim(res, "V1_lookahead")
        self.assertEqual(d["status"], IE.PASS, d.get("reason"))
        self.assertEqual(len(d["evidence"]["checks"]), 5 * (1 + len(IE.PERTURB_MODES)))
        self.assertTrue(all(c.get("mismatch_count") == 0
                            for c in d["evidence"]["checks"]))

    def test_template_spec_is_unknown_not_pass(self):
        """模板 spec 无判别力 ⇒ UNKNOWN（**不许**自证 PASS）。"""
        art = {"spec": {"template": "sma_cross", "symbol": "BTCUSDT", "tf": "5m",
                        "params": {"fast": 5, "slow": 20}},
               "rows": _rows_from(_trend_closes())}
        res = IE.evaluate(art)
        d = _dim(res, "V1_lookahead")
        self.assertEqual(d["status"], IE.UNKNOWN, d.get("reason"))
        self.assertEqual(d["evidence"].get("arm"), "self_reimplementation_only")

    def test_plugin_without_signal_is_unknown(self):
        """插件没定义 signal ⇒ UNKNOWN（不是 PASS）。"""
        res = IE.evaluate(_art_plugin(_NO_SIGNAL))
        d = _dim(res, "V1_lookahead")
        self.assertEqual(d["status"], IE.UNKNOWN)
        self.assertIn("不可执行", d["reason"])

    def test_plugin_sandbox_blocks_file_access(self):
        """插件试图 open() ⇒ 沙箱拒绝 ⇒ UNKNOWN（只读约束不许被产物打破）。"""
        res = IE.evaluate(_art_plugin(PLUGIN_USES_OPEN))
        d = _dim(res, "V1_lookahead")
        self.assertEqual(d["status"], IE.UNKNOWN)
        # 理由必须点出"open 拿不到"，而不是含糊的"信号不可用"
        self.assertIn("open", d["reason"])
        self.assertIn("NameError", d["reason"])


# ===========================================================================
# V2 成本真实性
# ===========================================================================
class TestV2Cost(unittest.TestCase):
    def test_must_fail_zero_fee(self):
        """must-fail：不扣费（fee_bps=0）⇒ V2 FAIL。"""
        art = {"symbol": "BTCUSDT", "fee_bps": 0.0, "sharpe": 2.1, "trades": 40,
               "total_return": 0.44}
        res = IE.evaluate(art)
        d = _dim(res, "V2_cost")
        self.assertEqual(d["status"], IE.FAIL, d.get("reason"))
        self.assertEqual(d["evidence"]["arm"], "zero_cost_declared")
        self.assertEqual(res["verdict"], IE.FAIL)

    def test_must_fail_cost_model_none(self):
        art = {"symbol": "BTCUSDT", "cost_model": "none", "sharpe": 2.1}
        self.assertEqual(_dim(IE.evaluate(art), "V2_cost")["status"], IE.FAIL)

    def test_must_fail_gross_equals_net(self):
        """must-fail：毛利==净利且 trades>0 ⇒ 成本没落地 ⇒ FAIL。"""
        art = {"symbol": "BTCUSDT", "fee_bps": 1.6, "trades": 55,
               "gross_total_return": 0.31, "total_return": 0.31}
        d = _dim(IE.evaluate(art), "V2_cost")
        self.assertEqual(d["status"], IE.FAIL, d.get("reason"))

    def test_must_fail_replay_sign_flip(self):
        """must-fail：独立复算下 1.6bps 为正、9.0bps 为负 ⇒ 依赖低成本 ⇒ FAIL。"""
        art = {"spec": {"template": "momentum", "symbol": "BTCUSDT", "tf": "5m",
                        "params": {"lookback": 1}},
               "rows": _rows_from(_saw_closes())}
        d = _dim(IE.evaluate(art), "V2_cost")
        self.assertEqual(d["status"], IE.FAIL, d.get("reason"))
        self.assertGreater(d["evidence"]["base_total_return"], 0.0)
        self.assertLessEqual(d["evidence"]["stress_total_return"], 0.0)

    def test_must_pass_both_costs_positive(self):
        art = {"spec": {"template": "sma_cross", "symbol": "BTCUSDT", "tf": "5m",
                        "params": {"fast": 5, "slow": 20}},
               "rows": _rows_from(_trend_closes())}
        d = _dim(IE.evaluate(art), "V2_cost")
        self.assertEqual(d["status"], IE.PASS, d.get("reason"))
        self.assertGreater(d["evidence"]["stress_total_return"], 0.0)

    def test_missing_cost_evidence_is_unknown(self):
        """缺成本证据 ⇒ UNKNOWN（**明确断言不等于 PASS**）。"""
        d = _dim(IE.evaluate({"sharpe": 1.2, "total_return": 0.3}), "V2_cost")
        self.assertEqual(d["status"], IE.UNKNOWN)
        self.assertNotEqual(d["status"], IE.PASS)
        self.assertIn("不判", d["reason"])

    def test_declared_stress_flip_fails(self):
        art = {"fee_bps": 1.6, "sharpe": 0.52, "total_return": 0.03,
               "stress_sharpe": -0.31, "stress_total_return": -0.01}
        self.assertEqual(_dim(IE.evaluate(art), "V2_cost")["status"], IE.FAIL)


# ===========================================================================
# V3 数据完整度
# ===========================================================================
class TestV3Completeness(unittest.TestCase):
    def test_must_pass_complete_series(self):
        art = {"symbol": "BTCUSDT", "tf": "5m",
               "rows": _rows_from(_trend_closes())}
        d = _dim(IE.evaluate(art), "V3_completeness")
        self.assertEqual(d["status"], IE.PASS, d.get("reason"))

    def test_must_fail_24h_gap(self):
        """must-fail：存在 ≥24h 连续缺口 ⇒ FAIL。"""
        rows = _rows_from(_monotone_closes(1000))
        # 抹掉 idx 301..876（相邻差 173100s ≈ 48h）→ 缺口 47.5h
        rows = rows[:301] + rows[877:]
        d = _dim(IE.evaluate({"symbol": "BTCUSDT", "tf": "5m", "rows": rows}),
                 "V3_completeness")
        self.assertEqual(d["status"], IE.FAIL, d.get("reason"))
        self.assertGreaterEqual(
            d["evidence"]["per_symbol"]["BTCUSDT"]["max_gap_seconds"], IE.GAP_MAX_S)

    def test_must_fail_missing_rate_without_big_gap(self):
        """must-fail：缺失率 >2% 且**没有** 24h 缺口 ⇒ 也要 FAIL（两条判据各自独立）。"""
        rows = _rows_from(_monotone_closes(1000))
        kept = [r for i, r in enumerate(rows) if i % 20 != 19]  # 每 20 根掉 1 根 ≈5%
        d = _dim(IE.evaluate({"symbol": "BTCUSDT", "tf": "5m", "rows": kept}),
                 "V3_completeness")
        self.assertEqual(d["status"], IE.FAIL, d.get("reason"))
        ev = d["evidence"]["per_symbol"]["BTCUSDT"]
        self.assertLess(ev["max_gap_seconds"], IE.GAP_MAX_S)   # 缺口不是判它的原因
        self.assertGreater(ev["missing_rate"], IE.MISSING_RATE_MAX)

    def test_no_timestamp_is_unknown(self):
        rows = [{"open": 1.0, "close": 2.0, "high": 2.0, "low": 1.0} for _ in range(50)]
        d = _dim(IE.evaluate({"symbol": "BTCUSDT", "tf": "5m", "rows": rows}),
                 "V3_completeness")
        self.assertEqual(d["status"], IE.UNKNOWN)
        self.assertIn("时间戳", d["reason"])

    def test_stock_calendar_is_unknown_not_fail(self):
        """股票有周末/节假日缺口 ⇒ 不许当数据缺失判 FAIL，也不许判 PASS。"""
        rows = _rows_from(_monotone_closes(300), step=86400)
        d = _dim(IE.evaluate({"symbol": "AAPL", "tf": "1d", "rows": rows}),
                 "V3_completeness")
        self.assertEqual(d["status"], IE.UNKNOWN)
        self.assertIn("非 USDT", d["reason"])

    def test_no_rows_is_unknown(self):
        d = _dim(IE.evaluate({"symbol": "BTCUSDT", "tf": "5m"}), "V3_completeness")
        self.assertEqual(d["status"], IE.UNKNOWN)


# ===========================================================================
# V4 可复现性
# ===========================================================================
class TestV4Reproducibility(unittest.TestCase):
    def test_must_pass_identical_runs(self):
        art = {"runs": [{"sharpe": 0.5, "total_return": 0.1, "trades": 7},
                        {"sharpe": 0.5, "total_return": 0.1, "trades": 7}]}
        d = _dim(IE.evaluate(art), "V4_reproducibility")
        self.assertEqual(d["status"], IE.PASS, d.get("reason"))

    def test_must_fail_bitwise_difference(self):
        """must-fail：末位不同也算不一致（逐位比较，没有容差）。"""
        art = {"runs": [{"sharpe": 0.5, "total_return": 0.1},
                        {"sharpe": 0.5000000001, "total_return": 0.1}]}
        res = IE.evaluate(art)
        d = _dim(res, "V4_reproducibility")
        self.assertEqual(d["status"], IE.FAIL, d.get("reason"))
        self.assertEqual(res["verdict"], IE.FAIL)

    def test_runs_without_comparable_keys_is_unknown(self):
        art = {"runs": [{"note": "a"}, {"note": "a"}]}
        d = _dim(IE.evaluate(art), "V4_reproducibility")
        self.assertEqual(d["status"], IE.UNKNOWN)
        self.assertIn("缺可比较", d["reason"])

    def test_no_evidence_is_unknown(self):
        d = _dim(IE.evaluate({"sharpe": 1.0}), "V4_reproducibility")
        self.assertEqual(d["status"], IE.UNKNOWN)

    def test_cross_process_replay_is_bitwise(self):
        """跨进程（PYTHONHASHSEED 不同）复算逐字节相同 ⇒ PASS。

        这是**唯一**非平凡的可复现性判据：纯函数跑两遍一样是同义反复，
        只有换哈希种子才能暴露"浮点聚合依赖 dict/set 迭代序"的缺陷。
        """
        art = {"spec": {"template": "sma_cross", "symbol": "BTCUSDT", "tf": "5m",
                        "params": {"fast": 5, "slow": 20}},
               "rows": _rows_from(_monotone_closes(400))}
        d = _dim(IE.evaluate(art), "V4_reproducibility")
        if d["status"] == IE.UNKNOWN:      # 环境没有可用 python 子进程
            self.assertIn("子进程", d["reason"])
        else:
            self.assertEqual(d["status"], IE.PASS, d.get("reason"))
            self.assertEqual(d["evidence"]["arm"], "subprocess")


# ===========================================================================
# V5 分布稳定性
# ===========================================================================
class TestV5Stability(unittest.TestCase):
    def test_must_fail_profit_from_single_symbol(self):
        """must-fail：只在 1 个标的上赚钱 ⇒ FAIL（脆弱）。"""
        art = {"by_symbol": {"AAA": {"total_return": 0.30},
                             "BBB": {"total_return": -0.10},
                             "CCC": {"total_return": -0.05}}}
        res = IE.evaluate(art)
        d = _dim(res, "V5_stability")
        self.assertEqual(d["status"], IE.FAIL, d.get("reason"))
        self.assertEqual(d["evidence"]["n_positive"], 1)
        self.assertEqual(res["verdict"], IE.FAIL)

    def test_must_fail_two_of_four(self):
        art = {"by_symbol": {"A": 0.2, "B": 0.1, "C": -0.05, "D": -0.02}}
        self.assertEqual(_dim(IE.evaluate(art), "V5_stability")["status"], IE.FAIL)

    def test_must_pass_three_positive(self):
        art = {"by_symbol": {"A": 0.2, "B": 0.1, "C": 0.02, "D": -0.01}}
        d = _dim(IE.evaluate(art), "V5_stability")
        self.assertEqual(d["status"], IE.PASS, d.get("reason"))

    def test_single_sample_is_unknown(self):
        """样本 <3 ⇒ UNKNOWN（2 个样本没有离散度可谈，不是"稳定"）。"""
        d = _dim(IE.evaluate({"by_symbol": {"A": 0.2, "B": 0.1}}), "V5_stability")
        self.assertEqual(d["status"], IE.UNKNOWN)
        self.assertNotEqual(d["status"], IE.PASS)

    def test_no_breakdown_is_unknown(self):
        d = _dim(IE.evaluate({"sharpe": 1.0}), "V5_stability")
        self.assertEqual(d["status"], IE.UNKNOWN)

    def test_segments_arm(self):
        art = {"segments": [{"total_return": 0.05}, {"total_return": 0.04},
                            {"total_return": -0.01}, {"total_return": 0.02}]}
        d = _dim(IE.evaluate(art), "V5_stability")
        self.assertEqual(d["status"], IE.PASS, d.get("reason"))
        self.assertEqual(d["evidence"]["arm"], "declared_segments")

    def test_replay_segment_arm(self):
        """无分解数据时用行情切三段复算（证据里必须写明这一路的局限）。"""
        art = {"spec": {"template": "sma_cross", "symbol": "BTCUSDT", "tf": "5m",
                        "params": {"fast": 5, "slow": 20}},
               "rows": _rows_from(_monotone_closes(1200))}
        d = _dim(IE.evaluate(art), "V5_stability")
        self.assertEqual(d["evidence"]["arm"], "replay_by_segment")
        self.assertEqual(d["evidence"]["n_samples"], 3)


# ===========================================================================
# 总判定规则与 UNKNOWN 语义
# ===========================================================================
class TestVerdictRule(unittest.TestCase):
    def test_empty_artifact_is_unknown_not_pass(self):
        """must-UNKNOWN：空产物 ⇒ 总 UNKNOWN，**明确断言不等于 PASS**。"""
        res = IE.evaluate({})
        self.assertEqual(res["verdict"], IE.UNKNOWN)
        self.assertNotEqual(res["verdict"], IE.PASS)
        for k in ("V1_lookahead", "V2_cost", "V3_completeness",
                  "V4_reproducibility", "V5_stability"):
            self.assertEqual(_dim(res, k)["status"], IE.UNKNOWN, k)
            self.assertTrue(_dim(res, k)["reason"], "%s 的 UNKNOWN 必须带原因" % k)
        self.assertEqual(len(res["unknown_reasons"]), 5)

    def test_rule_fail_wins_over_unknown(self):
        art = {"fee_bps": 0.0, "sharpe": 1.0}      # V2 FAIL，其余 UNKNOWN
        res = IE.evaluate(art)
        self.assertEqual(_dim(res, "V2_cost")["status"], IE.FAIL)
        self.assertEqual(res["verdict"], IE.FAIL)

    def test_rule_all_pass_is_pass(self):
        res = IE.evaluate(_clean_artifact())
        statuses = {k: v["status"] for k, v in res["dimensions"].items()}
        self.assertEqual(statuses, {k: IE.PASS for k in statuses}, statuses)
        self.assertEqual(res["verdict"], IE.PASS)

    def test_overall_rule_locked(self):
        """总判定规则写死：FAIL > UNKNOWN > PASS。"""
        self.assertEqual(IE._overall({"a": {"status": IE.PASS}}), IE.PASS)
        self.assertEqual(IE._overall({"a": {"status": IE.PASS},
                                      "b": {"status": IE.UNKNOWN}}), IE.UNKNOWN)
        self.assertEqual(IE._overall({"a": {"status": IE.UNKNOWN},
                                      "b": {"status": IE.FAIL}}), IE.FAIL)
        self.assertEqual(IE._overall({"a": {"status": IE.FAIL},
                                      "b": {"status": IE.PASS}}), IE.FAIL)

    def test_no_fitted_thresholds_self_report(self):
        """meta 自报不含拟合阈值；常数表非空（供人审计）。"""
        res = IE.evaluate({})
        th = res["meta"]["thresholds"]
        self.assertEqual(th["fitted_thresholds"], 0)
        self.assertEqual(th["fee_bps_base_per_edge"], 1.6)
        self.assertEqual(th["fee_bps_stress_per_edge"], 9.0)
        self.assertEqual(th["missing_rate_max"], 0.02)
        self.assertEqual(th["gap_max_seconds"], 86400)

    def test_cost_basis_matches_config(self):
        """9.0 bps 不是拍的：必须等于 config 的 1.6*2.5+5.0 算术结果。"""
        chk = IE.evaluate({})["meta"]["cost_basis"]["project_source_check"]
        if not chk.get("checked"):
            self.skipTest("config.py 不可读：%s" % chk.get("why"))
        self.assertTrue(chk["matches_base"], chk)
        self.assertTrue(chk["matches_stress"], chk)


# ===========================================================================
# 结构与只读锁
# ===========================================================================
class TestStructuralLocks(unittest.TestCase):
    SRC_PATH = os.path.join(AGENT, "independent_eval.py")

    def _src(self):
        with open(self.SRC_PATH, encoding="utf-8") as f:
            return f.read()
    def test_module_is_independent(self):
        """AST 锁：只 import 标准库，且**没有** import 任何生成/策略/引擎模块。"""
        tree = ast.parse(self._src())
        mods = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    mods.add(a.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                self.assertIsNone(node.level, "不得使用相对 import")
                mods.add((node.module or "").split(".")[0])
        self.assertTrue(mods <= IE_ALLOWED_IMPORTS,
                        "出现未授权依赖：%s" % (mods - IE_ALLOWED_IMPORTS))
        forbidden = {"strategy", "challenge", "optimize", "regime_eval",
                     "backtest_lib", "signal_sandbox", "positive_control",
                     "factor_combo", "factor_eval", "factors"}
        self.assertEqual(mods & forbidden, set())

    def test_source_text_has_no_generation_imports(self):
        """源码文本 grep（**剔除注释与字符串字面量后**）：不得 import 生成/策略/引擎模块。

        必须剔除注释与字符串：本模块的 docstring 里**刻意**写着「不 import
        `backtest_lib`」这类说明，不剔除会把说明本身判成违规（假阳性 ⇒ 判据很快被绕过，
        D-071 的老路）。做法与 `tests/test_stats_contract.py::_code_only` 同源。
        """
        code = _code_only(self.SRC_PATH)
        for name in ("strategy", "challenge", "optimize", "factor_combo",
                     "factor_eval", "factors", "regime_eval", "backtest_lib"):
            hit = re.search(r"^\s*(?:from|import)\s+%s\b" % re.escape(name),
                            code, re.M)
            self.assertIsNone(hit, "代码里出现了对 %s 的 import" % name)

    def test_module_is_read_only(self):
        """只读锁：源码里不得出现任何写文件 / 删文件 / 建目录的调用。"""
        src = self._src()
        for bad in ("write_json_atomic", "os.remove", "os.unlink",
                    "os.makedirs", "os.mkdir", "os.replace", "os.rename",
                    "shutil.", "write_text", ".rename("):
            self.assertNotIn(bad, src, "只读模块出现写操作：%s" % bad)
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id == "open":
                self.assertFalse([k for k in node.keywords if k.arg == "mode"],
                                 "open() 不得带 mode 参数（可能是写模式）")
                self.assertLessEqual(len(node.args), 1,
                                     "open() 第二位置参数可能是写模式")

    def test_module_has_no_clock(self):
        """无时钟锁：输出里不含任何"跑这次评估的时刻"。

        不能只 grep "timestamp"：V3 的 arm 名就叫 `timestamps`（那是**数据**的时间戳，
        不是**评估时刻**）—— 按子串判会把正确实现判成违规。所以按**键名**判。
        """
        res = IE.evaluate(_clean_artifact())
        bad = _clock_keys(res)
        self.assertEqual(bad, set(), "输出里出现时钟字段：%s" % bad)
        self.assertTrue(res["meta"]["clock_free"])
        self.assertTrue(res["meta"]["read_only"])

    def test_output_is_byte_identical_across_calls(self):
        """同一产物两次调用逐字节相同（评估器自己必须先满足 V4）。"""
        art = _art_plugin(LOOKAHEAD_1)
        a = json.dumps(IE.evaluate(art), sort_keys=True, ensure_ascii=False)
        b = json.dumps(IE.evaluate(art), sort_keys=True, ensure_ascii=False)
        self.assertEqual(a, b)

    def test_path_artifact_is_accepted(self):
        """`artifact` 也接受 JSON 路径（任务书：产物可以是"脚本产出的 JSON"）。"""
        tmp = tempfile.mkdtemp(prefix="ie_path_")
        try:
            p = os.path.join(tmp, "a.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"fee_bps": 0.0, "sharpe": 3.0}, f)
            a = IE.evaluate(p)
            b = IE.evaluate({"fee_bps": 0.0, "sharpe": 3.0})
            self.assertEqual(a["verdict"], IE.FAIL)
            self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        finally:
            try:
                os.remove(os.path.join(tmp, "a.json"))
                os.rmdir(tmp)
            except OSError:
                pass

    def test_no_write_calls_during_evaluate(self):
        """行为锁：跑完一次评估，`open()` 一次**写模式**都没有。

        源码锁（AST）证明"代码里没有写操作"；这条证明"跑起来真的没写"。
        D-114 的教训：判据必须量**实际行为**，不能只量源码文本。
        """
        import builtins
        real_open = builtins.open
        seen = []

        def spy(file, mode="r", *a, **kw):
            m = str(mode)
            seen.append(m)
            if any(c in m for c in "wax+"):
                raise AssertionError("评估器试图写文件: %r mode=%r" % (file, m))
            return real_open(file, mode, *a, **kw)

        builtins.open = spy
        try:
            res = IE.evaluate(_clean_artifact())
        finally:
            builtins.open = real_open
        self.assertEqual(res["verdict"], IE.PASS)
        self.assertTrue(seen, "评估过程应至少读过一次文件（config.py 口径核对）")
        self.assertFalse([m for m in seen if any(c in m for c in "wax+")], seen)


#: 允许的依赖面（只有标准库；新增依赖必须同步改这条锁并说明理由）
IE_ALLOWED_IMPORTS = {"ast", "csv", "json", "math", "os", "re", "subprocess", "sys"}


# ===========================================================================
# CLI
# ===========================================================================
class TestCli(unittest.TestCase):
    SCRIPT = os.path.join(ROOT, "scripts", "run_independent_eval.py")

    def _run(self, args, stdin=None):
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        return subprocess.run([sys.executable, self.SCRIPT] + args,
                              input=stdin, capture_output=True, text=True,
                              timeout=180, env=env, cwd=ROOT)

    def test_exit_codes_and_json_out(self):
        tmp = tempfile.mkdtemp(prefix="ie_cli_")
        try:
            clean = os.path.join(tmp, "clean.json")
            with open(clean, "w", encoding="utf-8") as f:
                json.dump(_clean_artifact(_rows_from(_trend_closes(3, 300))), f)
            out_json = os.path.join(tmp, "out.json")
            p = self._run([clean, "--json-out", out_json])
            self.assertEqual(p.returncode, 0, p.stderr[-2000:])
            self.assertIn("V1_lookahead", p.stdout)
            with open(out_json, encoding="utf-8") as f:
                payload = json.load(f)
            self.assertEqual(payload["verdict"], IE.PASS)

            # UNKNOWN：不加 --strict 退 0，加了退 3
            p = self._run(["-"], stdin="{}")
            self.assertEqual(p.returncode, 0, p.stderr[-2000:])
            self.assertIn("UNKNOWN", p.stdout)
            p = self._run(["-", "--strict"], stdin="{}")
            self.assertEqual(p.returncode, 3, p.stderr[-2000:])

            # FAIL：无论 --strict 与否都退 2
            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w", encoding="utf-8") as f:
                json.dump({"fee_bps": 0.0, "sharpe": 3.0}, f)
            self.assertEqual(self._run([bad]).returncode, 2)
            self.assertEqual(self._run([bad, "--strict"]).returncode, 2)

            # 读不到产物：退 1（**不是** 2，别把用法错误当失败结论）
            self.assertEqual(self._run([os.path.join(tmp, "nope.json")]).returncode, 1)
        finally:
            for n in os.listdir(tmp):
                try:
                    os.remove(os.path.join(tmp, n))
                except OSError:
                    pass
            try:
                os.rmdir(tmp)
            except OSError:
                pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
