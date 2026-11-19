"""self_improve 执行器鲁棒性 + CEO 订单重放语义（2026-09-13 修复防线）。

背景（真机证据）：12/35 条 CEO 订单被标 failed 且永不重试，根因是
`_agent_edit_via_llm` 里 `llm.chat_json` 遇模型非 JSON 输出直接 raise——
单轮可恢复故障被当成执行器死亡，连带把全部 pending 订单无差别打死。

锁定的契约：
1. 工具环对 LLM 异常**轮内反馈重试**，连续 3 次失败才 fail-fast；
2. `ceo_controls.mark_order_failed` 记录 attempts；`pending_orders()`
   重放 failed+attempts<2 恰好一次，attempts>=2 永久排除；
3. 历史无 attempts 字段的 failed 记录视为已尝试 1 次（补一次机会）。
"""
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import ceo_controls          # noqa: E402
import nodes.self_improve as si  # noqa: E402
import llm                   # noqa: E402


class TestToolLoopResilience(unittest.TestCase):
    def _run_loop(self, side_effects):
        """以给定 LLM 行为序列跑一轮工具环，返回 (结果, 是否抛错)。

        2026-09-14：执行器出口由 llm.chat_json 改为 si._chat_tool_json（底层 llm.chat，
        自带容错解析），故此处打 llm.chat。序列元素语义：
          BaseException  → 返回非 JSON 文本（模拟解析失败，触发失败计数）
          dict           → 返回其 JSON 文本（模拟正常工具指令）
        """
        it = iter(side_effects)

        def _side(messages, **kw):
            item = next(it)
            if isinstance(item, BaseException):
                return "这不是 JSON"
            if isinstance(item, dict):
                return json.dumps(item, ensure_ascii=False)
            return str(item)

        with mock.patch.object(llm, "chat", side_effect=_side), \
             mock.patch.object(si, "_tool_ls", return_value="[]"), \
             mock.patch.object(si, "_apply_edits", return_value=(["nodes/x.py"], [])):
            try:
                out = si._agent_edit_via_llm("测试上下文")
                return out, None
            except Exception as e:  # noqa: BLE001
                return None, e

    def test_01_transient_json_error_recovers(self):
        """前两次 chat_json 抛 ValueError（非 JSON），第三次给出 finish → 正常收尾。"""
        seq = [
            ValueError("no valid JSON in model output"),
            ValueError("no valid JSON in model output"),
            {"tool": "finish"},
        ]
        out, err = self._run_loop(seq)
        self.assertIsNone(err, f"偶发非 JSON 输出不得杀死整轮执行: {err}")
        self.assertIn("未改动", out)

    def test_02_three_consecutive_failures_fail_fast(self):
        """连续 3 次 LLM 失败 = 真实通道故障 → fail-fast 上抛。"""
        seq = [ValueError("no valid JSON in model output")] * 3
        out, err = self._run_loop(seq)
        self.assertIsNone(out)
        self.assertIsInstance(err, RuntimeError)
        self.assertIn("连续3次失败", str(err))

    def test_03_recovery_resets_consecutive_counter(self):
        """失败-成功-失败-成功交替不触发 fail-fast（计数器必须可重置）。"""
        err_case = ValueError("no valid JSON in model output")
        seq = [err_case, {"tool": "finish"}, err_case, {"tool": "finish"},
               err_case, {"tool": "finish"}]
        out, err = self._run_loop(seq)
        self.assertIsNone(err)


class TestOrderReplaySemantics(unittest.TestCase):
    def setUp(self):
        self._orders = []
        p_lo = mock.patch.object(ceo_controls, "load_orders",
                                 side_effect=lambda: list(self._orders))
        p_so = mock.patch.object(ceo_controls, "save_orders",
                                 side_effect=lambda orders: self._orders.__setitem__(
                                     slice(None), list(orders)))
        for p in (p_lo, p_so):
            p.start()
            self.addCleanup(p.stop)

    def _save(self, orders):
        self._orders[:] = orders

    def test_04_failed_order_with_attempts_lt2_is_requeued(self):
        self._save([{"id": "o1", "task": "t", "status": "failed",
                     "attempts": 1, "note": "x"}])
        pend = ceo_controls.pending_orders()
        self.assertEqual([o["id"] for o in pend], ["o1"], "attempts=1 的 failed 必须重放一次")

    def test_05_failed_order_with_attempts_ge2_is_terminal(self):
        self._save([{"id": "o1", "task": "t", "status": "failed", "attempts": 2}])
        self.assertEqual(ceo_controls.pending_orders(), [], "attempts>=2 不得再重放")

    def test_06_legacy_failed_without_attempts_gets_one_more_shot(self):
        self._save([{"id": "o1", "task": "t", "status": "failed", "note": "旧记录"}])
        pend = ceo_controls.pending_orders()
        self.assertEqual([o["id"] for o in pend], ["o1"],
                         "历史 failed（无 attempts）视为已尝试 1 次，补一次机会")

    def test_07_mark_failed_increments_attempts(self):
        orders = [{"id": "o1", "task": "t", "status": "pending"}]
        self._save(orders)
        ceo_controls.mark_order_failed("o1", cycle=5, note="第一轮失败")
        self.assertEqual(orders[0]["status"], "failed")
        self.assertEqual(orders[0]["attempts"], 1)
        # 重放后再失败 → attempts=2，终态
        ceo_controls.mark_order_failed("o1", cycle=6, note="第二轮失败")
        self.assertEqual(orders[0]["attempts"], 2)
        self.assertEqual(ceo_controls.pending_orders(), [])

    def test_08_mark_failed_on_requeued_failed_record_also_matches(self):
        orders = [{"id": "o1", "task": "t", "status": "failed", "attempts": 1}]
        self._save(orders)
        ceo_controls.mark_order_failed("o1", cycle=6, note="重放也失败")
        self.assertEqual(orders[0]["attempts"], 2)
        self.assertEqual(ceo_controls.pending_orders(), [])


class TestSelfImproveNoopHonesty(unittest.TestCase):
    def test_09_zero_change_run_does_not_mark_orders_done(self):
        """零改动轮（模型判无改进/轮次耗尽）不得把订单标 done——防伪造完成。

        以源码级断言锁定：`_mark_orders("done")` 必须位于 `if changed:` 分支内。
        """
        import inspect
        src = inspect.getsource(si.run)
        idx_mark = src.index('_mark_orders("done"')
        idx_if = src.rindex("if changed:", 0, idx_mark)
        between = src[idx_if:idx_mark]
        self.assertIn("changed", between)
        # 且不存在 if changed: 之外的 done 标记
        self.assertEqual(src.count('_mark_orders("done"'), 1)


class TestExecutorPromptMatchesConstitution(unittest.TestCase):
    """执行器 prompt 必须与 config 机械绑定（2026-09-13 事故护栏）。

    事故：prompt 第 2 条写死 "只允许 5m/15m/1h/4h 周期"，与宪法 D-001 及
    config.CRYPTO_TFS（含 1m）冲突。执行器据这条**错误指令**改了
    nodes/strategy.py 的 tf 白名单删掉 1m（bc10b2d），使代码内部自相矛盾。
    根因不是模型编造，而是 prompt 自身写了假约束 —— 故必须锁死 prompt↔config 同步。
    """

    def _capture(self):
        """捕获执行器对 LLM 的调用参数（2026-09-14：出口已由 llm.chat_json 改为
        _chat_tool_json → 底层走 llm.chat，故此处打 llm.chat）。"""
        captured = {"calls": []}

        def _fake(messages, **kw):
            captured["calls"].append(kw)
            captured.setdefault("first", messages[0]["content"])
            return "这不是 JSON"          # 触发解析失败 → 走失败/降级计数

        with mock.patch.object(llm, "chat", side_effect=_fake):
            with self.assertRaises(RuntimeError):
                si._agent_edit_via_llm("探针上下文")
        return captured

    def test_10_prompt_tf_set_rendered_from_config(self):
        import config
        cap = self._capture()
        rendered = "/".join(config.CRYPTO_TFS)
        self.assertIn(rendered, cap["first"],
                      "prompt 的周期集合必须由 config.CRYPTO_TFS 渲染，不得写死")
        # ★2026-09-18 D-052：1m 已由裁定退出 CRYPTO_TFS，故此处**不再断言"必须含 1m"**。
        # 本测试要锁的是**不变量**——prompt 的周期集合必须由 config 渲染、不得写死；
        # 周期集合的**具体成员属 CEO/治理裁定权**（D-001 目标画像/D-028 准入阶梯下的取舍），
        # 测试不得预设结论，否则会把一次治理裁定误判成代码缺陷。
        self.assertTrue(config.CRYPTO_TFS, "CRYPTO_TFS 不得为空")
        self.assertEqual(len(set(config.CRYPTO_TFS)), len(config.CRYPTO_TFS),
                         "CRYPTO_TFS 不得含重复项（渲染成 'a/b/a' 会产生歧义）")

    def test_11_prompt_locks_single_source_and_forbids_drift(self):
        """锁死的是**不变量**（单一真源 + 禁止单方面改一处），而不是 1m 的去留。

        1m 是否保留属 CEO 裁定权，prompt 不得预设结论；但它必须禁止"只改校验层一处
        而让 config 与生成层漂移"——这正是 2026-09-13 事故的成因。
        """
        cap = self._capture()
        text = cap["first"]
        self.assertIn("单一真源", text, "prompt 必须点明周期集合的单一真源")
        self.assertIn("漂移", text, "prompt 必须显式禁止配置/校验层漂移")
        self.assertIn("CEO 裁定", text, "增删周期集合须先取得 CEO 裁定")
        self.assertNotIn("不得擅自收窄", text, "不得预设 1m 去留（那是 CEO 裁定权）")

    def test_12_json_budget_raised_and_bounded_light_fallback(self):
        """预算必须够推理档写完正文；连续 3 次失败后降级轻量档**最多一次**再 fail-fast。"""
        cap = self._capture()
        calls = cap["calls"]
        self.assertGreaterEqual(calls[0].get("max_tokens", 0), 8000,
                                "推理档 reasoning 实测达 4.9k~21k 字，3000 必然截断")
        self.assertFalse(calls[0].get("light", False), "首轮必须用 supervisor 推理档")
        # 前 3 次失败 → 第 4 次起降级；降级后仍失败则第 6 次后抛错（有界：共 6 次）
        self.assertEqual(len(calls), 6, "降级只允许一次，且仍 fail-fast")
        self.assertTrue(calls[3].get("light", False), "第 4 次必须已降级为轻量档")
        self.assertTrue(calls[5].get("light", False))


class TestEchoJsonAndTolerantParse(unittest.TestCase):
    """自我条件化真因护栏（2026-09-14 实地诊断）。

    诊断结论（各 8 次真实调用）：
      A 臂 现状用 str(resp) 回灌（Python repr＝单引号）→ JSON 合规 2/8，
           序列 JSON→单引号→JSON→单引号×4（模型模仿自己的历史格式）
      C 臂 改为 json.dumps 回灌 → JSON 合规 7/8，残留 1 次为截断
    ⇒ 严格执行 json.loads 只是近因；真因是**执行器把单引号 dict 喂回给模型**。
    """

    def test_13_echo_is_json_not_python_repr(self):
        d = {"tool": "read", "file": "nodes/x.py", "start": 0, "end": 10}
        echoed = si._echo_json(d, 800)
        self.assertIn('"tool"', echoed, "回灌必须是 JSON（双引号键）")
        self.assertNotIn("'tool'", echoed, "回灌不得是 Python repr（单引号键）")
        self.assertEqual(d, json.loads(echoed), "回灌须可被 json.loads 还原")

    def test_14_no_python_repr_echo_left_in_executor(self):
        """源码级机械锁：执行器内不得再出现 str(resp) 形式的 assistant 回灌。"""
        import inspect
        src = inspect.getsource(si._agent_edit_via_llm)
        self.assertNotIn('"content": str(resp)', src,
                         "存在 Python repr 回灌 ⇒ 会再次把模型带成单引号输出")
        self.assertEqual(src.count("_echo_json(resp"), 3,
                         "三处回灌点（非 dict / edit 未生效 / 正常工具循环）都必须走 _echo_json")

    def test_15_tolerant_parse_accepts_single_quoted_dict(self):
        single = "{'tool': 'read', 'file': 'nodes/self_improve.py', 'start': 0, 'end': 200}"
        obj = si._tolerant_json(single)
        self.assertIsInstance(obj, dict, "单引号 dict 必须被容错接受（实测样本 100% 可解析）")
        self.assertEqual("read", obj["tool"])

    def test_16_tolerant_parse_still_prefers_strict_json(self):
        self.assertEqual({"tool": "finish"}, si._tolerant_json('{"tool": "finish"}'))
        self.assertEqual({"tool": "ls", "dir": "."},
                         si._tolerant_json('```json\n{"tool": "ls", "dir": "."}\n```'))
        self.assertEqual({"tool": "ls", "dir": "."},
                         si._tolerant_json('好的：\n{"tool": "ls", "dir": "."}'))

    def test_17_tolerant_parse_rejects_garbage(self):
        for bad in ("", "   ", "我不知道", "hello world", "[[[", "no json here"):
            self.assertIsNone(si._tolerant_json(bad), "非 dict/list 必须返回 None：%r" % bad)

    def test_18_single_quoted_reply_does_not_burn_retry_budget(self):
        """行为验证：模型回单引号 finish 时，应被当作正常工具轮次而非 LLM 失败。"""
        with mock.patch.object(llm, "chat", side_effect=lambda messages, **kw: "{'tool': 'finish'}"):
            out = si._agent_edit_via_llm("测试上下文")
        self.assertEqual("模型判断无安全改进点，未改动", out,
                         "单引号 finish 应正常收尾，而不是三次失败→降级→抛错")

    def test_19_recent_self_history_formats_handover_summary(self):
        """跨次交接摘要只保留近期行动/改动/回滚结果，不保留过期代码原文。"""
        sample = [
            {"action": "self_rollback", "cycle": 17300, "at": "2026-11-18 10:00:00",
             "why": "S2 指标退化", "changed": []},
            {"action": "self_applied", "cycle": 17350, "at": "2026-11-18 18:00:00",
             "changed": ["analyze.py"], "agent_report": "修复空值处理"},
        ]
        with mock.patch.object(si, "read_json", return_value=sample):
            txt = si._recent_self_history(limit=5)
        self.assertIn("[c17300|2026-11-18 10:00|self_rollback]", txt)
        self.assertIn("S2 指标退化", txt)
        self.assertIn("files=analyze.py", txt)


if __name__ == "__main__":
    unittest.main()
