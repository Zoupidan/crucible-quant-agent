# -*- coding: utf-8 -*-
"""D-065 LLM 推理档位 / 预算-超时配比 的机械锁。

**为什么需要这份测试**（事故链 2026-09-27 生产实测）：
`llm.py` 的预算耗尽重试是 `bigger = min(max(max_tokens*3, max_tokens+4000), 16000)`
⇒ supervisor 档算出 **15000**，而**超时仍是原来的 180s**。该模型实测吞吐 9~48 tok/s
（p50≈30）⇒ 15000 token 需 **375~500s**，**物理上在 180s 内生成不完**
⇒ 重试必然超时，把"截断失败"换成"超时失败"，并把单轮墙钟拉长
（实测 analyze 节点单次 1252.6s 后 fallback → 拖累整轮）。

更本质的是**对错了因**：预算是症状，"要求了无限推理"才是病因。实测同一 prompt
同一 5000 预算：带"展开完整推理过程"指令 p50=28.0s，不带 p50=12.5s（快 2.2 倍），
输出质量无差别；且 `reasoning_effort="low"` **不是保证只是建议**（实测 low 仍出现
reasoning=14280 字 / finish=length / 空正文，与生产日志逐字复现）。

本文件把三条不变式钉死，任何回退立即红：
  ① **重试先对因**：未限推理时必须**同预算降推理**重试，而不是加预算；
  ② **预算与超时同步**：确需加预算时，超时必须同步放大，且受硬上限约束
     （否则一个节点能把整轮管线拖死）；
  ③ **推理档显式化**：`reasoning` 必须是显式参数（默认 deep 保既有行为），
     结构化产出的调用点必须标 brief；"展开完整推理过程"只允许出现在 deep 分支。
另含**防过度修复**锁：worker 的 3000 预算地板是承重的（实测降到 200 ⇒ 2/2 空正文），
不得以"worker 不需要高强度思考"为由把预算降下来——可降的是**超时**，不是预算。
"""
import io
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import config  # noqa: E402
import llm  # noqa: E402


def _read(rel):
    p = os.path.join(AGENT, rel)
    if not os.path.exists(p):
        return ""
    with io.open(p, encoding="utf-8", errors="ignore") as f:
        return f.read()


def _code_only(rel):
    """归一化后的真代码（`ast.unparse`）：去注释、格式归一，便于可靠匹配。

    为什么不用 tokenize 拼接：那样会把 `max(max_tokens, 3000)` 拆成
    `max ( max_tokens , 3000 )` 跨行，子串不再连续 ⇒ **锁自己会误报**。
    `ast.unparse` 产出等价但规范化的源码，且语法错误会直接抛（由 py_compile 兜底）。
    """
    import ast
    p = os.path.join(AGENT, rel)
    if not os.path.exists(p):
        return ""
    with io.open(p, encoding="utf-8", errors="ignore") as f:
        src = f.read()
    try:
        return ast.unparse(ast.parse(src))
    except SyntaxError:
        return src


class TestD065ReasoningPolicy(unittest.TestCase):
    """D-065：推理档位与预算/超时配比。"""

    # ---------------- 不变式 ① 重试先对因 ----------------
    def test_retry_drops_reasoning_before_raising_budget(self):
        """未限推理时，重试必须**同预算 + reasoning_effort=low**，不得直接加预算。"""
        src = _read("llm.py")
        self.assertIn("ARK_REASONING_ATE_BUDGET", src)
        # 关键结构：`if not reasoning_effort:` 分支里出现 `reasoning_effort="low"`
        m = re.search(r"if not reasoning_effort:(.*?)\n\s{12}bigger\s*=",
                      src, re.S)
        self.assertIsNotNone(m, "未找到「未限推理 ⇒ 降推理重试」分支")
        branch = m.group(1)
        self.assertIn('reasoning_effort="low"', branch,
                      "降推理重试分支必须传 reasoning_effort=low")
        self.assertNotIn("max_tokens=bigger", branch,
                         "降推理重试分支不得同时加预算（那是 symptom-fix）")
        self.assertIn("max_tokens=max_tokens", branch,
                      "降推理重试必须沿用原预算")

    # ---------------- 不变式 ② 预算与超时同步 ----------------
    def test_budget_raise_must_raise_timeout_within_cap(self):
        """加预算时超时必须**同步放大**且不超硬上限；预算本身按硬上限可负担量定。"""
        code = _code_only("llm.py")
        self.assertIn("LLM_TOKENS_PER_SEC_FLOOR", code)
        self.assertIn("LLM_TIMEOUT_HARD_CAP_S", code)
        self.assertIn(
            "timeout=new_timeout", code,
            "加预算重试必须传 new_timeout —— 否则重试仍是必然超时（D-065 根因）")
        self.assertIn("need_s", code, "必须把预算换算成所需秒数")
        # new_timeout = min(max(当前, 所需), 硬上限)：既同步放大、又不越界、也不缩小
        self.assertIn(
            "new_timeout = min(max(int(timeout or 0), need_s), LLM_TIMEOUT_HARD_CAP_S)",
            code,
            "超时必须 min(max(当前, 所需), 硬上限) —— 放大但不越界、且绝不缩小于原值")
        # 预算上限由硬上限推导，且放大空间不足时放弃（不做无望重试）
        self.assertIn("if bigger <= max_tokens", code,
                      "预算无法在硬上限内放大时必须放弃重试（否则白等一个超时窗口）")
        self.assertIn("bigger = _affordable_budget(max_tokens, timeout)", code,
                      "加预算量必须由 _affordable_budget 按超时可负担量推导")
        self.assertIn("LLM_TIMEOUT_HARD_CAP_S", llm.__dict__,
                      "硬上限必须是模块级可测符号")

    def test_affordable_budget_never_exceeds_hard_cap(self):
        """不变式②的可执行形式：任何预算 × 吞吐下界 + 余量 ≤ 硬上限。"""
        cap = llm.LLM_TIMEOUT_HARD_CAP_S
        floor = llm.LLM_TOKENS_PER_SEC_FLOOR
        slack = llm.LLM_TIMEOUT_SLACK_S
        for cur in (30, 200, 500, 1000, 3000, 5000, 8000, 12000, 16000):
            got = llm._affordable_budget(cur, timeout=180)
            self.assertLessEqual(
                got / floor + slack, cap,
                "cur=%d ⇒ afford=%d 超出硬上限可负担量" % (cur, got))
            self.assertLessEqual(got, 16000)
            if got > cur:
                # 确实放大了 ⇒ 对应所需超时必须仍在硬上限内
                need = got / floor + slack
                self.assertLessEqual(need, cap,
                                     "cur=%d 放大到 %d 需要 %.0fs > 硬上限 %ds"
                                     % (cur, got, need, cap))
        # 硬上限内无法放大时必须返回 ≤ cur（调用方据此放弃）
        self.assertLessEqual(llm._affordable_budget(16000, timeout=180), 16000)
        # 与调用时的 timeout 无关（首版把它当上限 ⇒ 永远无法放大，这是真 bug）
        self.assertEqual(
            llm._affordable_budget(1000, timeout=5),
            llm._affordable_budget(1000, timeout=300),
            "可负担预算不得以调用时 timeout 为上限（否则等于禁止自己放大预算）")


    def test_timeout_floor_is_conservative(self):
        """吞吐下界必须是保守值（按最坏吞吐保证预算可行，而非按均值）。"""
        self.assertGreater(llm.LLM_TOKENS_PER_SEC_FLOOR, 0)
        self.assertLessEqual(
            llm.LLM_TOKENS_PER_SEC_FLOOR, 20,
            "吞吐下界取 20 tok/s 以上 = 按均值而非最坏吞吐保证，会重演'预算够但超时'")
        self.assertGreater(llm.LLM_TIMEOUT_SLACK_S, 0)
        self.assertGreater(llm.LLM_TIMEOUT_HARD_CAP_S, 0)
        # 硬上限必须小于「不加约束时」的无望重试时长
        self.assertLess(
            llm.LLM_TIMEOUT_HARD_CAP_S,
            16000 / llm.LLM_TOKENS_PER_SEC_FLOOR,
            "硬上限必须真的能拦住 16000 token 的无望重试")

    # ---------------- 不变式 ③ 档位显式化 ----------------
    def test_reasoning_is_explicit_param_defaulting_deep(self):
        """`reasoning` 必须是显式参数且默认 deep（保持既有行为与 test_07 契约）。"""
        import inspect
        sig = inspect.signature(llm.chat)
        self.assertIn("reasoning", sig.parameters,
                      "chat() 缺 reasoning 参数（档位不可显式 = 会退回按 tier 猜）")
        self.assertEqual(sig.parameters["reasoning"].default, "deep",
                         "reasoning 默认必须是 deep（否则既有 deep 调用点行为被静默改变）")
        sig2 = inspect.signature(llm.chat_json)
        self.assertIn("reasoning", sig2.parameters,
                      "chat_json() 缺 reasoning 透传（结构化调用点无法降档）")

    def test_deep_instruction_only_in_deep_branch(self):
        """「展开完整推理过程」必须是 deep 分支的**else 分支**（结构断言）。"""
        src = _read("llm.py")
        self.assertIn("if brief else", src,
                      "两条互斥指令必须由 reasoning 档二选一")
        self.assertIn("展开完整的推理过程", src, "deep 档指令必须保留（既有行为）")
        self.assertIn("无需展开完整推理过程", src, "brief 档指令缺失")
        code = _code_only("llm.py")
        self.assertIn("if brief else", code, "归一化代码里该分支结构丢失")
        # brief 指令在 if 侧、deep 指令在 else 侧：unparse 后两段文本在同一表达式里，
        # 且 deep 段必须出现在 `if brief else` **之后**。
        i_brief = code.find("请基于证据直接给出结论")
        i_else = code.find("if brief else")
        i_deep = code.find("请先深度推理")
        self.assertTrue(
            i_brief != -1 and i_else != -1 and i_deep != -1
            and i_brief < i_else < i_deep,
            "两条指令的相对位置不对：brief 应在 if 侧、deep 应在 else 侧"
            "（实测 %d/%d/%d）" % (i_brief, i_else, i_deep))
        # ── D-074（2026-09-28）此处契约被**显式取代**，取代的理由必须留在原地 ──
        # 旧断言：`_sup_effort = 'low' if brief else None`
        #   含义是「brief 档限推理 low、deep 档不传」。D-065 当初这么定是对的——
        #   当时全部 11 角色跑同一个模型，只有两个取值可用（`low` / 不限），
        #   `brief` 恰好是"结构化产出"这一类任务的代理指标。
        # D-074 起因：用户指令「全换 space-bunny-free，并根据角色不同配置不同的思考强度」。
        #   探针实测 space-bunny-free 有 5 档可用枚举（low/medium/high/xhigh/max，
        #   五档各一次全部 200 且梯度真实：low 125 reasoning 字 … max 241 字），
        #   **"只有两档"这个前提已不成立**，而 supervisor 是**验收层**
        #   （analyze/audit/evolve_review/evolve_pop/daily_report —— 判据错了整条链白跑），
        #   继续跟着 `brief` 跑在 low 上是错的。
        # 取代后的契约：**推理强度按角色表取，brief 只管提示词**。
        #   D-065 自己的注释就写过「角色重要性与任务形态是两件事，正交，混为一谈就会出错」
        #   ——D-074 是把那句话兑现，不是推翻它。
        # 仍然必须成立（下面两条）：① `brief`/`deep` 的**提示词二选一**完好（见上方同测试）；
        #   ② 推理档**不再**由 brief 决定，而是查 `ROLE_REASONING_EFFORT`。
        # 注意：`_code_only()` 做过 `ast.unparse` 归一化，字符串字面量是**单引号**
        #   （写双引号断言会假红——本次即栽在这，看起来像"没改到"）。
        self.assertIn(
            "_sup_effort = config.role_effort('supervisor')", code,
            "supervisor 的推理强度必须按角色表取（D-074）；"
            "若退回 `_sup_effort = 'low' if brief else None`，"
            "验收层会长期跑在 low 上，即 D-073 之前的状态")
        self.assertNotIn(
            "_sup_effort = 'low' if brief else None", code,
            "旧的 brief→low 耦合已被 D-074 取代，不该复活"
            "（角色重要性与任务形态正交，混为一谈会让验收层与决策层同档）")
        # 角色表本身：supervisor 不得低于 worker（这是 D-074 的分档不变量，
        # 完整版断言在 tests/test_d074_role_reasoning.py）
        import config as _cfg
        rank = {"low": 1, "medium": 2, "high": 3, "xhigh": 4, "max": 5}
        self.assertGreater(
            rank[_cfg.ROLE_REASONING_EFFORT["supervisor"]],
            rank[_cfg.ROLE_REASONING_EFFORT["worker"]],
            "supervisor（验收层）必须严于 worker（执行层）")

    def test_structured_call_sites_marked_brief(self):
        """产出被结构化约束的调用点必须标 brief；辩论/深审/改码必须保持 deep。"""
        brief_sites = {
            "nodes/analyze.py": "读指标做结构化抽取",
            "nodes/audit.py": "产出固定 JSON 字段",
            "nodes/evolve_review.py": "终审裁决（输出 ACCEPT/REJECT + 依据）",
            "nodes/evolve_pop.py": "对已知原因做分类",
            "daily_report.py": "300~500 字散文",
        }
        for rel, why in brief_sites.items():
            src = _read(rel)
            self.assertIn('reasoning="brief"', src,
                          "%s 应标 reasoning=brief（%s）" % (rel, why))
        # 反向：真需要展开论证的不得被降档
        for rel in ("council.py", "ceo_review.py", "council_distill.py"):
            src = _read(rel)
            self.assertNotIn(
                'reasoning="brief"', src,
                "%s 是需要权衡展开论证的任务，不得降为 brief" % rel)
        si = _read("nodes/self_improve.py")
        self.assertNotIn('reasoning="brief"', si,
                         "self_improve 改码需要真实推理，不得降档")

    def test_chat_ark_role_default_is_no_opinion(self):
        """`_chat_ark` 的 `role` 默认必须是 **None（不表态）**，不得为任何具体角色。

        事故（本次自己踩到）：默认值曾是 `"supervisor"`，而 `worker_pipeline.py:64`
        **直接调 `_chat_ark`（不经 `chat()`）** ⇒ 4 个 Worker 角色在 `ARK_OK` 里被记成
        `role=supervisor`。而 `role=` 正是 D-065 新建的**按角色可观测面** ——
        观测面一旦被默认值污染，就无法用它验证 D-065 的效果（本次即被误导过一次）。

        **原则：观测参数的默认值必须"无意见"，宁可缺数据也不可造错数据。**
        """
        import inspect
        sig = inspect.signature(llm._chat_ark)
        self.assertIn("role", sig.parameters, "_chat_ark 缺 role 参数")
        self.assertIsNone(
            sig.parameters["role"].default,
            "_chat_ark 的 role 默认必须是 None（不表态）；具体角色一律由调用方显式声明")
        self.assertIsNone(
            llm._role_timeout(None),
            "role=None 必须返回 None（交给模型名兜底分支），不得回退到某角色")

    def test_external_direct_chat_ark_callers_tag_role(self):
        """凡**不经 `chat()` 直接调 `_chat_ark`** 的外部调用点，必须显式声明 role。

        否则它们的耗时会被归到错误的角色上（见上条事故），按角色实测就失去意义。
        """
        import ast
        offenders = []
        for rel in ("worker_pipeline.py", "council.py", "ceo_review.py",
                    "council_distill.py", "notify.py"):
            path = os.path.join(AGENT, rel)
            if not os.path.exists(path):
                continue
            with io.open(path, encoding="utf-8", errors="ignore") as f:
                src = f.read()
            try:
                tree = ast.parse(src)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                f_ = node.func
                name = getattr(f_, "attr", None)
                if name != "_chat_ark":
                    continue
                kw = {k.arg for k in node.keywords if k.arg}
                if "role" not in kw:
                    offenders.append("%s:%d" % (rel, node.lineno))
        self.assertEqual(
            offenders, [],
            "直接调 _chat_ark 却未声明 role 的调用点（会污染按角色可观测面）: %s"
            % offenders)

    # ---------------- 按角色超时 ----------------
    def test_timeout_is_by_role_not_model_name(self):
        """超时必须按角色取；模型名分支只作兜底。"""
        self.assertIn("_ROLE_TIMEOUT_KEY", llm.__dict__)
        keys = llm._ROLE_TIMEOUT_KEY
        for role in ("worker", "supervisor"):
            self.assertIn(role, keys, "角色 %s 未登记超时" % role)
        # 每个登记的 config 常量都必须真实存在（否则静默落 fallback）
        for role, key in keys.items():
            self.assertTrue(
                hasattr(config, key),
                "config 缺 %s（角色 %s 的超时将静默失效）" % (key, role))
        self.assertEqual(
            llm._role_timeout("worker"), config.ARK_TIMEOUT_WORKER,
            "worker 超时未取 ARK_TIMEOUT_WORKER（D-059 后它曾是死配置）")
        self.assertEqual(
            llm._role_timeout("supervisor"), config.ARK_TIMEOUT_SUPERVISOR)
        self.assertIsNone(llm._role_timeout("no-such-role"),
                          "未登记角色应返回 None（交给模型名兜底分支）")

    def test_worker_timeout_is_tighter_than_supervisor(self):
        """worker 必须比 supervisor 更紧（失败要快，上层有降级语义可接）。"""
        self.assertLess(
            config.ARK_TIMEOUT_WORKER, config.ARK_TIMEOUT_SUPERVISOR,
            "worker 超时应小于 supervisor —— 否则 D-065 的按角色分档等于没做")

    def test_council_timeout_not_silently_shrunk(self):
        """council 超时**不得被静默砍到 supervisor 以下**（辩论是最大推理负载）。

        `ARK_TIMEOUT_COUNCIL` 曾是死常量（llm.py 从未引用），council 实际走模型名
        兜底拿 180s。D-065 给 council 标 `role="council"` 让它成为真源，默认值取
        **180 = 与改前实际生效值一致**（零行为变化）。若有人日后想"顺手收紧"到 90，
        本锁会红并要求先给出 `role=council` 的实测样本 —— **不许盲砍最重的路径**。
        """
        self.assertEqual(
            llm._role_timeout("council"), config.ARK_TIMEOUT_COUNCIL)
        self.assertGreaterEqual(
            config.ARK_TIMEOUT_COUNCIL, config.ARK_TIMEOUT_SUPERVISOR,
            "council 是全系统最大的推理负载（辩论 prompt），超时不得低于 supervisor；"
            "收紧前须先有 role=council 的实测样本（≥30）")
        # council 必须真的声明了角色（否则该常量仍是死配置，锁会自我欺骗）
        src = _read("council.py")
        self.assertEqual(
            src.count('role="council"'), 4,
            "council 的 4 处直接 _chat_ark 调用必须都声明 role=council")

    def test_ark_ok_log_carries_role(self):
        """ARK_OK 日志必须带 role（补数据缺口：单模型下无法归因谁慢）。"""
        src = _read("llm.py")
        m = re.search(r'_log\(f?"ARK_OK[^)]*\)', src, re.S)
        self.assertIsNotNone(m, "未找到 ARK_OK 日志")
        self.assertIn("role=", m.group(0),
                      "ARK_OK 日志缺 role= ⇒ 无法按角色实测延迟，D-065 的分档不可验证")

    # ---------------- 防过度修复 ----------------
    def test_worker_budget_floor_must_stay(self):
        """worker 的 3000 预算地板是**承重**的，不得以"降推理"为由降预算。

        实测（2026-09-27 真实端点各 2 次）：worker 预算降到 200 ⇒ **2/2 空正文**
        （reasoning 580~617 字吃掉全部预算，finish=length）；1000 ⇒ 3/3 正常。
        且 `reasoning_effort="low"` 不是保证只是建议（实测 low 仍 reasoning=14280 字）。
        ⇒ **可降的是超时，不是预算。**
        """
        code = _code_only("llm.py")
        self.assertIn("max(max_tokens, 3000)", code,
                      "mimo 的 3000 预算地板被移除 —— 实测降到 200 会 2/2 产不出正文")
        # 且必须仍带 mimo 关键词
        src = _read("llm.py")
        m = re.search(r'if model and any\(k in model\.lower\(\).*?max_tokens = max\(max_tokens, 3000\)',
                      src, re.S)
        self.assertIsNotNone(m, "未找到预算地板")
        self.assertIn('"mimo"', m.group(0),
                      "预算地板的关键词列表丢了 mimo（生产唯一模型）")

    def test_retry_still_single_shot(self):
        """重试仍只允许一次（不得因本改动变成循环重试放大成本）。"""
        code = _code_only("llm.py")
        n = code.count("_length_retried=True")
        self.assertGreaterEqual(n, 2, "重试未传 _length_retried=True（会无限重试）")
        self.assertIn("not _length_retried", code,
                      "缺少 _length_retried 守卫")


if __name__ == "__main__":
    unittest.main()
