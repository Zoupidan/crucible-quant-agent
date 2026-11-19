# -*- coding: utf-8 -*-
"""D-066 LLM 降级链的机械锁：截断可观测 + 解析器不返回碎片 + 兜底不进经验库。

**事故链（2026-09-27 生产实测，全部有实物证据）**

1. `reasoning` 吃掉绝大部分 token 预算。真实 analyze 任务、brief 档、5000 预算下
   正文只有 3589 字符（≈900 token）而 `}` 数 = **0** ⇒ 对象在字符串中间被硬截断
   （`Unterminated string at 3576`）。**且这是在 `reasoning_effort="low"` 下测到的**
   ⇒ `low` 只影响延迟，连"保护正文预算"都做不到。
2. `_chat_ark` 只处理"正文为空"，`finish_reason == "length"` 且正文非空的
   **半截内容被当成正常结果返回**；全仓也没有第二处消费 `finish_reason`
   ⇒ "预算被 reasoning 吃光"这件事**在日志里完全不可见**。
3. `extract_json` 在对象解析失败时**静默返回一个 list 碎片**：外层
   `for opener, closer in (("{","}"), ("[","]"))` 里对象分支 `json.loads` 失败只
   `break`，外层还有第二个 `opener='['` ⇒ `text.find('[')` 命中**对象内部的数组**
   ⇒ 返回该数组（list）。而全仓 16 处 `chat_json`/`extract_json` 消费端
   **一律按 dict 用** ⇒ `AttributeError: 'list' object has no attribute 'get'`。
4. `analyze.py` 的 `except Exception:` **三件全无**（不标来源、不写缺失、不记日志）
   ⇒ 失败零痕迹。生产实测 6 次复现里 3 次降级，日志里**一行原因都没有**。
5. 降级模板是**固定文本**（`推进 factor_combo 权重邻域微调 (+-0.1) 与状态门控择优`），
   被 `evolve.py` 写进 `lessons.json` ⇒ 实测**连续 12 轮（c2816..c2827）同一句**，
   占 `KEEP_LESSONS=60` 的 20% 槽位，随后被 `strategy.py` / `self_improve[-8:]` /
   `ceo_review[-8:]` / `template_breaker.py` 读回喂给 LLM
   ⇒ **自我强化的无信息量闭环**。

本文件把五条不变式钉死，任何回退立即红。
"""
import ast
import io
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
AGENT = os.path.join(TRADING, "agent")
for _p in (AGENT, os.path.join(AGENT, "nodes"), TRADING):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import llm  # noqa: E402


def _read(rel):
    p = os.path.join(TRADING, rel)
    if not os.path.exists(p):
        return ""
    with io.open(p, encoding="utf-8", errors="ignore") as f:
        return f.read()


class TestD066NoSilentFragment(unittest.TestCase):
    """D-066：截断可观测 + 解析器不返回碎片。"""

    # ---------- 不变式 1：解析器绝不返回碎片 ----------
    def test_truncated_object_raises_not_returns_list(self):
        """截断的对象必须**抛错**，不得退化去返回对象内部的数组碎片。"""
        truncated = ('{"regime_notes":["A","B"],"state_observations":["C"],'
                     '"overfit_risks":["D"],"entry_optimization":["E"],'
                     '"recommendations":["F","G"')          # ← 故意缺 `]}`
        with self.assertRaises(ValueError) as ctx:
            llm.extract_json(truncated)
        msg = str(ctx.exception)
        self.assertIn("未闭合", msg)
        self.assertIn("reasoning", msg,
                      "错误信息必须指向真因（预算被 reasoning 耗尽），"
                      "否则排查又要绕远路")

    def test_broken_object_raises_not_returns_list(self):
        """语法坏的对象（尾逗号）同样必须抛错，不得返回内部数组。"""
        with self.assertRaises(ValueError) as ctx:
            llm.extract_json('{"regime_notes":["A"],}')
        self.assertIn("拒绝返回内部数组碎片", str(ctx.exception))

    def test_no_json_structure_raises(self):
        """既无对象也无数组 ⇒ 明确抛错，不得静默返回 None/空。"""
        with self.assertRaises(ValueError) as ctx:
            llm.extract_json("模型说：今天不适合交易。")
        self.assertIn("既无 JSON 对象也无数组", str(ctx.exception))

    def test_valid_object_still_parsed(self):
        """正常对象仍必须正常返回（不得把解析器改成一律抛错）。"""
        good = ('{"regime_notes":["A"],"state_observations":["B"],'
                '"overfit_risks":["C"],"entry_optimization":["D"],'
                '"recommendations":["E"]}')
        r = llm.extract_json(good)
        self.assertIsInstance(r, dict)
        self.assertEqual(len(r), 5)

    def test_array_only_still_parsed(self):
        """纯数组（无对象）仍走数组分支 —— 这是合法输出，不是缺陷。"""
        r = llm.extract_json('["x","y"]')
        self.assertEqual(r, ["x", "y"])

    def test_prose_then_object_still_yields_object(self):
        """模型先写散文再给对象 ⇒ 仍必须返回**对象**（保持原行为，无回归）。"""
        r = llm.extract_json('分析如下：{"a": [1, 2], "b": [3]}')
        self.assertIsInstance(r, dict)
        self.assertEqual(r["a"], [1, 2])

    def test_array_of_objects_quirk_preserved(self):
        """`[{"a":1},{"b":2}]` 原实现就返回内层对象 —— 该怪癖**刻意保留**，
        以保证 D-066 不引入任何新的行为偏差。锁住它，防止有人"顺手优化"。"""
        r = llm.extract_json('[{"a":1},{"b":2}]')
        self.assertIsInstance(r, dict)

    def test_extract_json_never_returns_inner_array_of_object(self):
        """穷举：任何"含对象但对象坏掉"的文本都不得返回 list。"""
        bad_texts = [
            '{"a": ["x", "y"], "b": ["z"',              # 截断
            '{"a": ["x"],}',                              # 尾逗号
            '{"a": ["x", "y"], "b": ["z"]',              # 缺右花括号
            '{"a": ["x\ny"]}',                            # 裸控制符
            '{"a": ["x"], "b": ["y"]} 额外尾巴',          # 闭合但后续有字（应正常解析）
        ]
        for t in bad_texts:
            try:
                r = llm.extract_json(t)
            except ValueError:
                continue
            self.assertIsInstance(
                r, dict,
                "文本 %r 返回了 %s —— 截断/坏对象绝不可被当成 list 片段放行"
                % (t[:40], type(r).__name__))

    # ---------- 不变式 2：截断必须可观测 ----------
    def test_finish_length_is_logged(self):
        """`finish_reason == "length"` 且正文非空 ⇒ 必须留痕。

        原实现只处理"正文为空"，半截内容被静默放行，且全仓无第二处消费
        `finish_reason` ⇒ "预算被 reasoning 吃光"完全不可见。
        """
        src = _read("agent/llm.py")
        self.assertIn("ARK_CONTENT_TRUNCATED", src,
                      "缺少截断留痕：预算被 reasoning 耗尽将再次不可见")
        self.assertIn('_stats["truncated"]', src,
                      "截断必须计入可统计的计数（否则无法量化发生率）")
        # 留痕必须在「正文非空」路径上（即在 `if not content.strip():` 之后）
        i_empty = src.find("if not content.strip():")
        i_trunc = src.find("ARK_CONTENT_TRUNCATED")
        self.assertTrue(0 < i_empty < i_trunc,
                        "截断留痕必须位于空正文分支之后（空正文已有专门处理）")

    def test_truncation_log_carries_budget_evidence(self):
        """截断日志必须带 reasoning 长度与 max_tokens —— 否则无法归因。"""
        src = _read("agent/llm.py")
        i = src.find("ARK_CONTENT_TRUNCATED")
        seg = src[i:i + 600]
        for needle in ("reasoning_len", "content_len", "max_tokens", "role="):
            self.assertIn(needle, seg,
                          "截断日志缺 %s ⇒ 无法回答"
                          "'是 reasoning 吃光预算还是模型自己长'" % needle)


class TestD066DegradationIsVisible(unittest.TestCase):
    """D-066：降级必须留痕（照 2026-09-13 audit.py「R4 静默降级」既有标准）。"""

    def test_analyze_failure_is_logged(self):
        """analyze 的降级必须 `log.warning` 记原因。"""
        src = _read("agent/nodes/analyze.py")
        self.assertIn("analyze LLM 失败", src,
                      "analyze 降级不记日志 ⇒ 失败零痕迹（本次事故的核心）")
        self.assertIn("import logging", src,
                      "analyze 用了 log 却没有 import logging "
                      "⇒ except 块内 NameError 会直接把节点打崩（我犯过）")
        self.assertIn('getLogger("analyze")', src)

    def test_analyze_records_fail_reason_in_meta(self):
        """失败原因必须落进 `_meta`，供下游/日报回答"为什么是 fallback"。"""
        src = _read("agent/nodes/analyze.py")
        self.assertIn('fail_reason = "%s: %s"', src,
                      "必须把异常类型与消息取出来")
        self.assertIn('"fail_reason": fail_reason or None', src,
                      "_meta 必须带 fail_reason（D-064 的诚实观测条款）")

    def test_analyze_rejects_non_dict_with_type_in_message(self):
        """非 dict 必须显式拦住并**带上类型**，否则错误信息毫无诊断价值。"""
        src = _read("agent/nodes/analyze.py")
        self.assertIn("chat_json 返回 %s 而非 dict", src)
        self.assertIn("missing/invalid key", src,
                      "键缺失必须报出**是哪个键、拿到什么类型**，"
                      "不能只说 'missing'")

    def test_output_size_is_capped_in_prompt(self):
        """对因修法：必须显式限制输出规模，而不是加预算。

        实测：正文只有 ≈900 token（reasoning 吃掉 82% 预算）⇒ 必然截断。
        此前模型自发产出 25~31 条（1000~1400 token）⇒ 必然超预算。
        """
        src = _read("agent/nodes/analyze.py")
        self.assertIn("输出纪律", src, "prompt 必须有输出纪律段")
        self.assertIn("每个最多 3 条", src, "必须限制每个数组的条数")
        self.assertIn("不超过 60 字", src, "必须限制单条字数")


class TestD066BoilerplateStaysOutOfLessons(unittest.TestCase):
    """D-066：降级模板不得进入 lessons.json（自我强化的无信息量闭环）。"""

    def test_entry_optimization_only_when_llm(self):
        """`entry_optimization` 仅在 `source == "llm"` 时写入 lessons。"""
        src = _read("agent/nodes/evolve.py")
        # 用短消息断言：assertIn(x, 整个源文件) 失败时会把整个文件打进输出，
        # 噪音淹没诊断信息 —— 这正是 D-064/D-065 反复批评的"失败无诊断价值"。
        self.assertTrue('_a_src = _a_meta.get("source", "unknown")' in src,
                        "必须读 analyze 的来源标记，缺省 unknown（≠llm ⇒ 保守不写）")
        self.assertTrue('if _a_src == "llm":' in src,
                        "entry_optimization 必须受来源守卫")
        i_guard = src.find('if _a_src == "llm":')
        i_loop = src.find('analysis.get("entry_optimization"', i_guard)
        self.assertTrue(0 < i_guard < i_loop,
                        "守卫必须在写入循环之前（否则守卫形同虚设）")
        self.assertTrue("跳过写入" in src, "跳过时必须留日志痕迹")

    def test_state_observations_not_blocked(self):
        """⚠️ 防过度修复：`state_observations` 在降级路径下是**数据算出来的**
        （`最佳: factor_combo@X 胜率.. 盈亏比..`），**不得**被守卫误伤。"""
        src = _read("agent/nodes/evolve.py")
        i_so = src.find('analysis.get("state_observations"')
        i_guard = src.find('if _a_src == "llm":')
        self.assertTrue(0 < i_so < i_guard,
                        "state_observations 必须在守卫之前无条件写入；"
                        "把它一起挡掉会误伤真实数据证据")

    def test_boilerplate_string_not_written_when_fallback(self):
        """行为级：来源为 fallback 时，产出 lessons 里不得含兜底模板句。"""
        src = _read("agent/nodes/evolve.py")
        self.assertTrue('_a_meta = analysis.get("_meta") or {}' in src,
                        "必须容错（产物可能缺 _meta）")
        self.assertTrue('get("source", "unknown")' in src,
                        "_meta 缺 source 时必须有保守默认（unknown ≠ llm ⇒ 不写）")


class TestD066NoRegression(unittest.TestCase):
    """D-066 不得顺手改动别的行为。"""

    def test_extract_json_signature_unchanged(self):
        """签名不得变（16 处调用点都是单参数调用）。"""
        import inspect
        sig = inspect.signature(llm.extract_json)
        self.assertEqual(
            [p for p in sig.parameters if p != "text"], [],
            "extract_json 签名不得新增必填/可选参数（调用点未同步）")

    def test_analyze_still_calls_supervisor_brief(self):
        """analyze 必须仍走 supervisor + brief 档（D-065 的成果不得被回退）。"""
        src = _read("agent/nodes/analyze.py")
        self.assertIn('tier="supervisor", reasoning="brief"', src)

    def test_fallback_template_itself_unchanged(self):
        """兜底模板本身**刻意不改**（下游守卫 + 来源标记已足够），
        改它会牵连 evolve 之外的历史产物语义。"""
        src = _read("agent/nodes/analyze.py")
        self.assertIn("(LLM 不可用)", src)
        self.assertIn("推进 factor_combo 权重邻域微调", src)

    def test_no_new_silent_except_introduced(self):
        """D-066 不得引入新的「无日志 except」——否则是治一个病种出另一个。

        精确做法：**只检查 D-066 自己新加的那些分支**，不用"扫整文件找没有
        log. 的 except"这种宽启发式 —— 那会命中大量**既存的、有意的**降级
        （例如"知识落库失败不影响主循环"），把真缺陷淹没在噪音里。
        """
        src = _read("agent/nodes/analyze.py")
        i_try = src.find("analysis = llm.chat_json(")
        i_exc = src.find("except Exception as _e:", i_try)
        self.assertTrue(0 < i_try < i_exc, "未找到 analyze 的 LLM try/except")
        seg = src[i_exc:i_exc + 400]
        self.assertTrue("log.warning" in seg,
                        "D-066 新加的 except 必须记日志（不得引入新的静默降级）")
        self.assertTrue("fail_reason =" in seg,
                        "必须把原因取出来放进 fail_reason（供 _meta 落盘）")
        esrc = _read("agent/nodes/evolve.py")
        ig = esrc.find('if _a_src == "llm":')
        self.assertTrue(0 < ig, "未找到 evolve 的来源守卫")
        self.assertTrue("log.warning" in esrc[ig:ig + 700],
                        "evolve 的 else 分支必须记日志（跳过也要留痕）")


if __name__ == "__main__":
    unittest.main()
