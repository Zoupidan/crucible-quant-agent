# -*- coding: utf-8 -*-
"""D-064 观测口径契约锁（单一真源守卫）。

**这份测试的存在理由**：2026-09-25 → 09-27 同一批观测失真被"修了好几次"。
根因不是某处写错，而是**同一份事实有 N 个消费端各自实现读取**：

  · D-063 改了 notify.py 的告警面 → 日报仍报 108/107/96（2000 轮前的历史累计）；
  · daily_report.py 自带一份 `count >= 3` 判据 → 与 notify 各改各的；
  · daily_report.py 读 `controlled.json` 的 `reason` 键，而 nodes/control.py
    写的是 `why` ⇒ 键名契约断裂，24h 内 48 个候选 100% 塌成"未通过"；
  · daily_report.py 的 prompt 写死"【过去24小时系统实测数据】"，却把全时累计
    台账 + 4 分钟 token 窗口 + CEO 禁令文本一起倒给 LLM ⇒ **prompt 自己在撒谎**，
    LLM 只能编（实测"47个全灭/108-107-96/120单负偏态微止盈"三处失真）。

因此本文件把"哪些字段可信、哪些消费端必须委托"钉成**机械断言**：
新增第二份判据 / 断链的键名 / 未接真源的消费端 —— 任何一条出现即红。
"""
import io
import os
import re
import tokenize
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")


def _read(rel):
    p = os.path.join(AGENT, rel)
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8", errors="ignore") as f:
        return f.read()


def _code_only(rel):
    """返回剔除注释与**所有字符串字面量**后的源码（仅真代码）。

    必须如此：docstring 里引用旧 bug 原文（例如把 `cnt >= 3` 写进事故说明）
    是本文件 D-064 修复说明的一部分，若不剔除，契约锁会把自己的说明判成违规，
    锁即失效（false positive ⇒ 很快被绕过）。
    """
    p = os.path.join(AGENT, rel)
    if not os.path.exists(p):
        return ""
    with open(p, "rb") as f:
        raw = f.read()
    out = []
    try:
        for tok in tokenize.tokenize(io.BytesIO(raw).readline):
            if tok.type in (tokenize.COMMENT, tokenize.STRING):
                continue
            out.append(tok.string)
    except Exception:  # noqa: BLE001 —— 语法异常时退化为原文（由 py_compile 负责）
        return raw.decode("utf-8", "ignore")
    return "\n".join(out)


def _all_py():
    for base, dirs, files in os.walk(AGENT):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            if f.endswith(".py"):
                yield os.path.join(base, f)



class TestStatsSingleSource(unittest.TestCase):
    """D-064：观测口径单一真源守卫。"""

    #: 唯一允许实现"结构停滞"判据的文件
    CANONICAL = "notify.py"
    #: 唯一允许实现"观测口径"的模块（stats 只做委托，不复制判据）
    STATS = "stats.py"

    # ------------------------------------------------------------------
    # 1. 判据唯一性
    # ------------------------------------------------------------------
    def test_no_duplicate_stagnation_threshold(self):
        """全仓只允许 notify.py 持有 `count >= 3` 停滞判据。"""
        offenders = []
        pat = re.compile(r"(cnt|_n|n|count)\s*>=\s*3\b")
        for path in _all_py():
            if os.path.basename(path) == self.CANONICAL:
                continue
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            sub = os.path.relpath(path, AGENT).replace("\\", "/")
            code = _code_only(sub)
            for i, line in enumerate(code.splitlines(), 1):
                if pat.search(line) and (
                        "reject" in line.lower() or "stuck" in line.lower()
                        or "stagn" in line.lower() or "停滞" in line):
                    offenders.append("%s:%d: %s" % (rel, i, line.strip()[:90]))
        self.assertEqual(
            offenders, [],
            "结构停滞判据出现第二份实现（应统一委托 "
            "notify.filter_active_stagnation）：\n  " + "\n  ".join(offenders))

    def test_every_stagnation_consumer_delegates(self):
        """所有读 structure_reject 的消费端必须接统一判据或墓碑标记。

        2026-09-27 全仓普查结果（7 个消费文件）：
          需委托：daily_report / nodes/audit / nodes/evolve / nodes/evolve_review /
                  nodes/strategy
          不需：notify（真源）、template_breaker（累计语义，**故意不改**——
                熔断阈值本就是"历史累计"语义，改它会动熔断行为）、
                positive_control（只造合成 state，不消费）
        """
        must_delegate = [
            "daily_report.py",
            "nodes/audit.py",
            "nodes/evolve.py",
            "nodes/evolve_review.py",
            "nodes/strategy.py",
        ]
        bad = []
        for rel in must_delegate:
            text = _read(rel)
            if not text:
                bad.append(rel + " (文件缺失)")
                continue
            has = ("filter_active_stagnation" in text
                   or "explain_stagnation_exclusions" in text
                   or "active_stagnation" in text
                   or "_is_archived" in text
                   or 'get("archived")' in text)
            if not has:
                bad.append(rel)
        self.assertEqual(
            bad, [],
            "以下消费端未接统一停滞判据/墓碑标记（读原始台账会说谎）：%s" % bad)

    def test_template_breaker_keeps_cumulative_semantics(self):
        """反向锁：template_breaker 必须保持**累计**语义，不得被误改成窗口口径。

        这是一条"防过度修复"锁——D-064 审查时曾考虑把它也接墓碑，
        但熔断阈值（rejected N times ⇒ ban）本就是历史累计语义，
        接窗口过滤会让已熔断模板复活。锁死该语义，防止后续"为统一而统一"。
        """
        tb = _read("template_breaker.py")
        self.assertIn("def seed_historical", tb,
                      "template_breaker.seed_historical 不应被删除")
        self.assertIn("TEMPLATE_REJECT_THRESHOLD", tb,
                      "熔断阈值引用丢失——累计语义可能被误改")

    # ------------------------------------------------------------------
    # 2. 键名契约（why vs reason）
    # ------------------------------------------------------------------
    def test_controlled_json_key_contract(self):
        """键名契约：control.py 写 `why`，消费端必须读 `why`，不得读 `reason`。

        扫描**剔除字符串字面量**后的真代码——docstring 里复述旧 bug 属正常，
        只有真代码里出现 `get("reason")` 才是断链复发。
        """
        ctl = _code_only("nodes/control.py")
        dr = _code_only("daily_report.py")
        self.assertIn("why", ctl, "control.py 应以 `why` 键落盘（实测真源键名）")
        self.assertNotIn(
            "get(\"reason\"", dr,
            "daily_report 不得读 `reason`（该键从不存在，2026-09-27 实测 "
            "24h 内 48/48 候选缺此键 ⇒ 拒因恒为'未通过'）")
        self.assertNotIn(
            "get(\"reason\"", _code_only(self.STATS),
            "stats 亦不得读 `reason`；真实键是 `why`")


    def test_stats_reads_real_why_key(self):
        """stats 必须真的从 `why` 取拒因（否则 stats 自己也成了断链的一端）。"""
        st = _read(self.STATS)
        self.assertIn('item.get("why")', st,
                      "stats 应从 control 落盘的真源键 `why` 采集拒因")

    # ------------------------------------------------------------------
    # 3. 口径标注（防"张冠李戴"复发）
    # ------------------------------------------------------------------
    def test_daily_report_prompt_declares_windows(self):
        """日报必须显式区分多种口径，且禁止把历史累计当 24h 战况。

        旧 prompt 标题写死"过去24小时系统实测数据"却喂入全时累计台账 ⇒
        **prompt 自身撒谎**是失真的根因，故对 prompt 文本本身加锁。
        注意：这里查的是**字符串内容**（prompt 本身要读），但要避开 docstring
        里的事故复述——故只查「带【】的标题形式」，复述用的是无括号写法。
        """
        dr = _read("daily_report.py")
        for token in ("禁止编造", "口径", "历史累计"):
            self.assertIn(token, dr, "日报 prompt 缺少口径纪律约束：%s" % token)
        self.assertNotIn("【过去24小时系统实测数据】", dr,
                         "旧 prompt 标题仍在——它把混合口径谎称为纯 24h 实测")
        # 结构性要求：prompt 载荷必须按口径分栏，而不是一坨混装 JSON
        for col in ("A_滚动24h实测", "B_终审门真实拒因", "C_历史累计_非24h"):
            self.assertIn(col, dr, "prompt 载荷缺少口径分栏：%s" % col)


    def test_stats_keeps_four_calibers_separated(self):
        """stats.collect 必须保持四类口径物理分离（消费端不得跨类取值）。"""
        st = _read(self.STATS)
        for key in ("window_24h", "final_gate", "history_cum", "cost_period"):
            self.assertIn('"%s"' % key, st,
                          "stats.collect 缺少口径分栏：%s" % key)

    def test_control_verdict_labelled_as_non_final_gate(self):
        """control 的 verdict 必须始终标注"非终审"。

        实测事故：日报把 control 的邻点稳健性对照（verdict=overfit/pass）
        讲成终审判决 —— 张冠李戴。VERDICT_SEMANTICS 是防复发的锚。
        """
        st = _read(self.STATS)
        self.assertIn("VERDICT_SEMANTICS", st)
        self.assertIn("非终审", st, "verdict 语义说明必须含'非终审'字样")

    # ------------------------------------------------------------------
    # 4. Token 周期口径
    # ------------------------------------------------------------------
    def test_token_summary_supports_closed_period(self):
        """token_usage 必须支持读**闭合周期**，否则日报拿到的永远是新周期头几分钟。"""
        tu = _read("token_usage.py")
        self.assertIn("def summary(period=", tu,
                      "summary 需支持 period 参数（D-064）")
        self.assertIn("last_closed", tu)
        self.assertIn("_append_history", tu,
                      "闭合周期必须归档——原实现滚动时覆盖基线，账目永久销毁")
        self.assertIn("HISTORY_MAX", tu, "归档需有深度上限")

    def test_stats_token_uses_closed_period(self):
        """stats 必须显式取闭合周期，并在拿不到时标注不可用（不得拿 current 冒充）。"""
        st = _read(self.STATS)
        self.assertIn("last_closed", st,
                      "stats 未取闭合周期（实测日报窗口仅 4 分钟）")
        self.assertIn("available", st, "需携带 available 标志供消费方降级")

    def test_token_summary_backward_compatible(self):
        """`summary()` 无参调用必须仍返回 current 口径（main --status / webui 依赖）。"""
        tu = _read("token_usage.py")
        self.assertRegex(
            tu, r'def summary\(period="current"\)',
            "summary 默认参数必须是 current，保持既有消费方行为不变")

    # ------------------------------------------------------------------
    # 5. 成本口径
    # ------------------------------------------------------------------
    def test_cost_table_present_and_sourced(self):
        """成本必须来自带来源的价目表；未知模型走 unknown，不得猜价。"""
        st = _read(self.STATS)
        self.assertIn("PRICE_TABLE", st, "缺价目表——日报成本会再次靠 LLM 编")
        self.assertIn("PRICE_TABLE_SOURCE", st, "价目表必须带来源标注")
        self.assertIn("unknown_models", st,
                      "未知模型必须显式列出（禁止猜价后当真实成本汇报）")
        self.assertIn("GO_PLAN", st, "订阅事实（月费/上限）需落成单一真源")

    # ------------------------------------------------------------------
    # 6. 统计正确性（真源行为）
    # ------------------------------------------------------------------
    def test_active_stagnation_excludes_archived_and_stale(self):
        """活跃停滞判据：墓碑 + 超窗口 + 无时间戳 三类必须全部排除。"""
        state = {
            "cycle": 1000,
            "structure_reject": {
                "hot:x": {"count": 9, "last_cyc": 995},            # 活跃 → 保留
                "tomb:x": {"count": 108, "last_cyc": 500,
                           "archived": True},                      # 墓碑 → 排除
                "old:x": {"count": 50, "last_cyc": 100},            # 超窗口 → 排除
                "notime:x": {"count": 40},                          # 无时间戳 → 排除
            },
        }
        import sys
        if AGENT not in sys.path:
            sys.path.insert(0, AGENT)
        import stats
        got = {f for f, _n in stats.active_stagnation(state, limit=10)}
        self.assertIn("hot:x", got, "近窗口活跃族群必须保留")
        self.assertNotIn("tomb:x", got, "墓碑族群必须排除（D-063 语义）")
        self.assertNotIn("old:x", got, "超滚动窗口族群必须排除")
        self.assertNotIn("notime:x", got, "无 last_cyc 不可证活跃，必须排除")

    def test_final_gate_rejects_tombstoned(self):
        """终审拒因视图同样必须排除墓碑（否则又拿 2000 轮前的账当今天）。"""
        state = {"cycle": 1000, "structure_reject": {
            "hot:x": {"count": 5, "last_cyc": 998, "last_why": "锁定集近邻区域已测过"},
            "tomb:y": {"count": 9, "last_cyc": 997, "last_why": "老账",
                       "archived": True},
        }}
        import sys
        if AGENT not in sys.path:
            sys.path.insert(0, AGENT)
        import stats
        fams = {r["family"] for r in stats.final_gate_rejections(state)}
        self.assertIn("hot:x", fams)
        self.assertNotIn("tomb:y", fams)

    def test_bucket_reason_does_not_invent(self):
        """拒因归类：归不上的必须落"其他"，不得生成貌似具体的假原因。"""
        import sys
        if AGENT not in sys.path:
            sys.path.insert(0, AGENT)
        import stats
        self.assertEqual(stats._bucket_reason("邻点fitness塌陷"), "邻点稳健性不足(刀锋)")
        self.assertTrue(stats._bucket_reason("完全无法归类的怪东西")
                        .startswith("其他"))

    def test_token_cost_estimate_marks_unknown_models(self):
        """成本估算：未定价模型必须进 unknown_models，且 usd 为 None 时不得编。"""
        import sys
        if AGENT not in sys.path:
            sys.path.insert(0, AGENT)
        import stats
        known = stats.cost_estimate(
            {"by_model": {"mimo-v2.6-flash": {"input": 1_000_000,
                                              "output": 1_000_000,
                                              "calls": 1}}})
        self.assertAlmostEqual(known["usd"], 0.14 + 0.28, places=6)
        unknown = stats.cost_estimate(
            {"by_model": {"who-knows": {"input": 10, "output": 10, "calls": 1}}})
        self.assertIsNone(unknown["usd"], "无挂牌价时不得给出臆测金额")
        self.assertIn("who-knows", unknown["unknown_models"])


if __name__ == "__main__":
    unittest.main()
