"""推理/正文分离回归测试（2026-09-11 c1122 复盘新增）。

锁定的缺陷：`llm._chat_ark` 曾把模型的 `reasoning` **冒充** `content` 返回：
    if not content.strip() and (reasoning_content or reasoning):
        content = reasoning_content or reasoning

该单行导致三处并发事故（均已实测）：
  1. 08:02 日报把模型思维链原文广播到 Telegram（用户直接看到"我们需要回答用户…"）；
  2. Worker 的 JSON 解析拿到 12000+ 字推理 → "no valid JSON" → **静默回落硬编码默认值**，
     即 4-Worker 生成层长期空转（每轮白烧一次调用）；
  3. 终审裁决解析拿到推理 → 无裁决词 → 曾按 fail-open 放行（c1122 的放行机制之一）。

为什么必须用**桩响应**而不是打真实 API：这些模型是内联思维链模型，推理长度方差极大
（实测同一 prompt 推理 4802 ~ 11725 字），真实调用无法稳定复现"content 空 + reasoning 满"
这一分支。桩响应是唯一确定性的验证手段。

运行：python -m unittest tests.test_llm_reasoning_separation
"""
import io
import json
import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_TRADING = os.path.dirname(_HERE)
_AGENT = os.path.join(_TRADING, "agent")
for p in (_AGENT, os.path.join(_AGENT, "nodes"), _TRADING, _HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import llm  # noqa: E402

REASONING_TEXT = ("我们需要回答用户。用户要求作为香港高频/CTA量化基金主席CEO，"
                  "向董事会做过去24小时工作日报。作为最终回答，应该只输出日报正文。")


class _FakeResp:
    def __init__(self, payload):
        self.status = 200
        self._body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._body

    def getheader(self, *_a):
        return None


class _FakeConn:
    """按顺序返回预置响应；记录收到的请求体，便于断言重试预算。"""

    def __init__(self, payloads):
        self._payloads = list(payloads)
        self.requests = []

    def request(self, method, path, body=None, headers=None):
        self.requests.append(json.loads(body.decode("utf-8")))

    def getresponse(self):
        return _FakeResp(self._payloads.pop(0))

    def close(self):
        pass


def _payload(content, reasoning, finish):
    return {
        "choices": [{"message": {"role": "assistant", "content": content,
                                 "reasoning": reasoning}, "finish_reason": finish}],
        "usage": {"prompt_tokens": 100, "completion_tokens": 200, "total_tokens": 300},
    }


class TestReasoningNeverSubstitutesContent(unittest.TestCase):

    def setUp(self):
        self._orig = llm._acquire_ark_conn
        # 避免真实 token 记账副作用
        self._orig_rec = getattr(llm, "_record_direct_tokens", None)
        llm._record_direct_tokens = lambda *a, **k: None

    def tearDown(self):
        llm._acquire_ark_conn = self._orig
        if self._orig_rec is not None:
            llm._record_direct_tokens = self._orig_rec

    def _install(self, payloads):
        conn = _FakeConn(payloads)
        llm._acquire_ark_conn = lambda *a, **k: conn
        return conn

    def test_content_empty_with_reasoning_raises_not_leaks(self):
        """核心断言：content 空 + 有 reasoning → 必须报错，绝不返回推理。"""
        self._install([
            _payload("", REASONING_TEXT, "length"),   # 首次：预算被推理吃光
            _payload("", REASONING_TEXT, "length"),   # 放大预算重试后仍然没有正文
        ])
        with self.assertRaises(Exception) as cm:
            llm._chat_ark([{"role": "user", "content": "x"}], max_tokens=500,
                          temperature=0.2, model="deepseek/deepseek-v4-flash", timeout=30)
        msg = str(cm.exception)
        self.assertNotIn(REASONING_TEXT, msg, "异常信息里不应回灌推理原文")
        self.assertIn("无正文", msg)
        self.assertIn("c1122", msg)

    def test_length_truncation_first_retry_drops_reasoning(self):
        """D-065：**首次重试必须"对因"——同预算 + 降推理**，而不是放大预算。

        这条测试**替换**了原 `test_length_truncation_retries_with_larger_budget`
        —— 后者的 docstring（"必须用更大预算重试"）**把 D-065 修掉的缺陷固化成了
        契约**，与 D-064 里 `test_daily_report` 读不存在的 `reason` 键是同一型病：
        **测试在保护 bug**。

        真实端点实测（2026-09-27，各 3 次，同 prompt 同 5000 预算）：
          未限推理 + 追加"展开完整推理过程" ⇒ p50 28.0s，且会把模型推入长推理
            （实测 reasoning=14280 字 / finish=length / 空正文）
          不追加该指令                        ⇒ p50 12.5s，0 空正文
          low + 不追加                        ⇒ p50  9.3s，0 空正文
        而 `reasoning_effort="low"` **不是保证只是建议**（实测 low 仍 14280 字）。
        ⇒ 放大预算治不了因；且在 180s 超时下放大到 15000 token **物理上生成不完**
        （实测吞吐 9~48 tok/s），只会把"截断失败"变成"超时失败"。
        """
        conn = self._install([
            _payload("", REASONING_TEXT, "length"),        # 首次耗尽
            _payload('{"combos":[{"a":1}]}', REASONING_TEXT, "stop"),  # 降推理后成功
        ])
        out = llm._chat_ark([{"role": "user", "content": "x"}], max_tokens=500,
                            temperature=0.2, model="deepseek/deepseek-v4-flash",
                            timeout=30, role="supervisor")
        self.assertEqual(out, '{"combos":[{"a":1}]}')
        self.assertEqual(len(conn.requests), 2, "应恰好重试一次")
        first, second = conn.requests

        # ── D-074 后的真实行为 ────────────────────────────────────────────
        # 本测试原先断言「首次请求**不得**带 reasoning_effort」。D-074 起
        # `_chat_ark` 在**入口**按 role 解析档位（config.ROLE_REASONING_EFFORT），
        # role=supervisor ⇒ 首次即 `high`，重试降 `low`。
        # 该断言是对 D-065 不变式的**一次过时编码**：「首次无推理」只是该不变式在
        # D-074 之前的一种实现；真正要锁的是「**重试相对首次必须是降**」。
        # （2026-09-29 实测：这条在 HEAD 就已红 ⇒ D-074 遗留回归，当时没抓到。）
        self.assertEqual(
            first.get("reasoning_effort"), "high",
            "D-074：首次请求应带 role=supervisor 的档位 high"
            "（若此处无档位，说明入口按 role 解析被回退）")
        self.assertEqual(second.get("reasoning_effort"), "low",
                         "首次重试必须降推理（D-065 对因）")
        # ★反向断言：真正的不变式是「**降**」，不是「某个具体值」。
        #   若重试沿用 high（不对因），此断言必须转红 —— 它才是这条测试的鉴别力所在。
        _order = {"low": 0, "medium": 1, "high": 2, "xhigh": 3, "max": 4}
        self.assertLess(
            _order.get(second.get("reasoning_effort"), -1),
            _order.get(first.get("reasoning_effort"), -1),
            "重试的推理档必须**严格低于**首次（对因降推理），而不是碰巧等于某个值")
        self.assertEqual(
            second["max_tokens"], first["max_tokens"],
            "首次重试必须沿用原预算 —— 放大预算治不了因，且在超时下不可能完成")
        self.assertNotIn(REASONING_TEXT, out, "返回值绝不能含推理")

    def test_length_truncation_raises_budget_and_timeout_together(self):
        """D-065：已限推理仍烧穿 ⇒ 确系预算不足，此时**加预算必须同步加超时**。

        原实现只加预算、沿用旧超时 ⇒ 重试必然超时（15000 token 需 375~500s
        而超时 180s）。本测试锁死"两者同步"这条不变式。
        用 `max_tokens=1000`（无 3000 地板的模型名）使放大在硬上限内**可负担**。
        """
        conn = self._install([
            _payload("", REASONING_TEXT, "length"),        # 已 low 仍耗尽
            _payload('{"combos":[{"a":1}]}', REASONING_TEXT, "stop"),
        ])
        out = llm._chat_ark([{"role": "user", "content": "x"}], max_tokens=1000,
                            temperature=0.2, model="deepseek/deepseek-v4-flash",
                            timeout=30, reasoning_effort="low", role="supervisor")
        self.assertEqual(out, '{"combos":[{"a":1}]}')
        self.assertEqual(len(conn.requests), 2, "应恰好重试一次")
        self.assertGreater(conn.requests[1]["max_tokens"],
                           conn.requests[0]["max_tokens"],
                           "已限推理仍耗尽且可负担 ⇒ 必须放大预算")
        self.assertEqual(conn.requests[1].get("reasoning_effort"), "low",
                         "重试不得放大推理档")

    def test_length_truncation_gives_up_when_budget_cannot_grow(self):
        """D-065：若在超时内**无法**放大预算 ⇒ 不做无望重试，直接交上层降级。

        无望重试 = 必然超时 = 白等一个超时窗口（实测 analyze 节点曾单次
        1252.6s 后 fallback）。宁可快速失败，让上层走既有降级语义。
        `max_tokens=5000`（supervisor 实际档位）已超过硬上限 300s 在 12 tok/s
        下能负担的 3420 ⇒ 放大空间不存在。
        """
        self._install([_payload("", REASONING_TEXT, "length")] * 2)
        with self.assertRaises(llm.LLMError) as ctx:
            llm._chat_ark([{"role": "user", "content": "x"}], max_tokens=5000,
                          temperature=0.2, model="deepseek/deepseek-v4-flash",
                          timeout=30, reasoning_effort="low", role="supervisor")
        msg = str(ctx.exception)
        self.assertIn("无可负担的放大空间", msg)
        self.assertIn("cap", msg)

    def test_normal_content_passthrough(self):
        """对照：content 正常时原样返回，且不做多余重试。"""
        conn = self._install([_payload('{"ok":true}', REASONING_TEXT, "stop")])
        out = llm._chat_ark([{"role": "user", "content": "x"}], max_tokens=500,
                            temperature=0.2, model="deepseek/deepseek-v4-flash", timeout=30)
        self.assertEqual(out, '{"ok":true}')
        self.assertEqual(len(conn.requests), 1)

    def test_no_substitution_code_remains(self):
        """源码级铁律：不得再出现把 reasoning 赋给 content 的**语句**。

        用 AST 而非字符串匹配——否则本文件/llm.py 里说明该缺陷的**注释**
        （例如 "content = reasoning_content or reasoning"）会把断言误判为失败。
        只看真正的赋值语句，注释天然被忽略。
        """
        import ast
        src = io.open(os.path.join(_AGENT, "llm.py"), encoding="utf-8").read()
        tree = ast.parse(src)
        offenders = []
        reasoning_names = {"reasoning", "reasoning_content"}
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if "content" not in targets:
                continue
            v = node.value
            # 目标形态： content = <reasoning> / reasoning_content
            names = {n.id for n in ast.walk(v) if isinstance(n, ast.Name)}
            if names & reasoning_names:
                # 允许 content = msg.get("content") or "" 这类（不含 reasoning）
                # 也不允许 content = reasoning or x 形式
                offenders.append((node.lineno, ast.unparse(node)))
        self.assertEqual(offenders, [],
                         f"仍有把推理冒充正文的赋值语句: {offenders}")


class TestReasoningFieldIsReadSeparately(unittest.TestCase):
    """确保代码确实读取了 reasoning 字段（用于诊断），而非彻底无视它。"""

    def test_reasoning_extracted_for_diagnostics(self):
        import ast
        src = io.open(os.path.join(_AGENT, "llm.py"), encoding="utf-8").read()
        self.assertIn("reasoning", src, "应保留对 reasoning 的读取以免诊断失明")
        tree = ast.parse(src)
        found = any(
            isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "reasoning" for t in n.targets)
            for n in ast.walk(tree))
        self.assertTrue(found, "未找到 reasoning 的提取语句")


if __name__ == "__main__":
    unittest.main()
