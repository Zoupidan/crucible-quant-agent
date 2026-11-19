# -*- coding: utf-8 -*-
"""D-074 机械锁：推理强度必须**按角色配置**，且 config 表是唯一真源。

用户指令（2026-09-28）：「全换，根据角色不同配置不同的思考强度」。

此前 llm.py 只有两个默认值：worker/搜索/brief 硬编码 `"low"`，其余一律 `None`。
那不是"按角色配置"。D-074 引入 `config.ROLE_REASONING_EFFORT` 并让
`_chat_ark` 在**入口**按 `role` 解析 —— 放入口是因为 `council.py`（禁区）
直接调 `_chat_ark(..., role="council")` 且不传 effort，只改调用点它拿不到配置。

本文件锁住：
  ① 角色表存在、取值合法、**各角色不全相同**（全相同 = 又退回单一默认值）；
  ② 验收层（supervisor）与决策层（council/ceo_review）必须**严于**执行层（worker）；
  ③ `llm.py` 里不得再有**裸**的 `reasoning_effort="low"`（D-065 安全网那一处豁免）；
  ④ 未在表中的角色返回 None（不注入字段）—— 保证 D-065 的降推理重试对未知角色仍生效。
"""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import config  # noqa: E402

#: 端点实测这 5 档都返回 200（2026-09-28 真机探针，五档各一次）
ALLOWED = {"low", "medium", "high", "xhigh", "max"}
#: 分层：执行层 < 验收层 < 决策层
EXEC_ROLES = ["worker", "light", "search"]
ACCEPT_ROLES = ["supervisor", "challenger", "compliance"]
DECIDE_ROLES = ["council", "ceo_review"]
RANK = {"low": 1, "medium": 2, "high": 3, "xhigh": 4, "max": 5}


class TestRoleReasoningEffortMap(unittest.TestCase):

    def test_map_exists_and_covers_every_role(self):
        m = config.ROLE_REASONING_EFFORT
        for r in EXEC_ROLES + ACCEPT_ROLES + DECIDE_ROLES:
            self.assertIn(r, m, "角色表缺 %s ⇒ 它会退回端点默认（不限推理）" % r)

    def test_all_values_allowed(self):
        for r, v in config.ROLE_REASONING_EFFORT.items():
            self.assertIn(v, ALLOWED, "角色 %s 的 effort=%r 不在端点实测可用集合 %s"
                          % (r, v, sorted(ALLOWED)))

    def test_not_all_roles_identical(self):
        """**全相同 = 又退回了单一默认值** —— 那正是 D-073 之前的状态。"""
        vals = {config.ROLE_REASONING_EFFORT[r]
                for r in EXEC_ROLES + ACCEPT_ROLES + DECIDE_ROLES}
        self.assertGreater(len(vals), 1,
                           "所有角色 effort 相同（%s）⇒ 不构成『按角色配置』"
                           % sorted(vals))

    def test_acceptance_layer_stricter_than_execution(self):
        for a in ACCEPT_ROLES + DECIDE_ROLES:
            for e in EXEC_ROLES:
                self.assertGreater(
                    RANK[config.ROLE_REASONING_EFFORT[a]],
                    RANK[config.ROLE_REASONING_EFFORT[e]],
                    "角色 %s(%s) 必须严于 %s(%s)"
                    % (a, config.ROLE_REASONING_EFFORT[a],
                       e, config.ROLE_REASONING_EFFORT[e]))

    def test_decision_layer_is_strictest(self):
        """council / ceo_review 是全系统推理代价最高的决策点，必须不低于验收层。"""
        floor = min(RANK[config.ROLE_REASONING_EFFORT[r]] for r in ACCEPT_ROLES)
        for d in DECIDE_ROLES:
            self.assertGreaterEqual(RANK[config.ROLE_REASONING_EFFORT[d]], floor,
                                    "决策角色 %s 低于验收层下限" % d)

    def test_role_effort_accessor(self):
        self.assertEqual(config.role_effort("worker"),
                         config.ROLE_REASONING_EFFORT["worker"])
        self.assertIsNone(config.role_effort(None),
                          "未给角色必须返回 None（不注入字段）")
        self.assertIsNone(config.role_effort(""),
                          "空角色名必须返回 None")
        self.assertIsNone(config.role_effort("no_such_role"),
                          "未登记角色必须返回 None，让 D-065 降推理重试仍能兜底")

    def test_unknown_value_falls_back_and_does_not_leak(self):
        """拼错的档位**不得透传**（端点对未知值行为未验证）⇒ 回落 low。"""
        old = dict(config.ROLE_REASONING_EFFORT)
        try:
            config.ROLE_REASONING_EFFORT["worker"] = "ultra-high-typo"
            self.assertEqual(config.role_effort("worker"), "low",
                             "非法档位必须回落 low，不得原样发给端点")
        finally:
            config.ROLE_REASONING_EFFORT.clear()
            config.ROLE_REASONING_EFFORT.update(old)

    def test_env_overridable(self):
        """必须能用 env 调档而不必改码（运维要求）。"""
        src = open(os.path.join(AGENT, "config.py"), encoding="utf-8").read()
        n = src.count("REASONING_EFFORT_")
        self.assertGreaterEqual(n, 8,
                                "角色档位应可逐角色 env 覆盖（实测 %d 处）" % n)


class TestNoBareLowLeftInLLM(unittest.TestCase):
    """llm.py 不得再有**裸**的 `reasoning_effort="low"`（D-065 安全网除外）。"""

    def test_bare_low_only_in_ds065_safetynet(self):
        with open(os.path.join(AGENT, "llm.py"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        bare = [(i, l) for i, l in enumerate(lines, 1)
                if re.search(r'reasoning_effort="low"', l)
                and not l.lstrip().startswith("#")]
        self.assertLessEqual(
            len(bare), 1,
            "llm.py 仍有 %d 处裸 reasoning_effort=\"low\"（%s）⇒ 角色表说了不算，"
            "改配置不生效" % (len(bare), [i for i, _ in bare]))
        for i, l in bare:
            self.assertIn("_length_retried", lines[i - 2] + lines[i - 1] + l,
                          "L%d 的裸 low 不在 D-065 安全网位置，必须查清" % i)

    def test_worker_and_search_use_role_table(self):
        with open(os.path.join(AGENT, "llm.py"), encoding="utf-8") as f:
            src = f.read()
        for r in ("worker", "search", "supervisor"):
            self.assertIn('config.role_effort("%s")' % r, src,
                          "%s 通道未改为按角色查表" % r)

    def test_chat_ark_resolves_at_entry(self):
        """必须在 `_chat_ark` **入口**按 role 解析，否则 council.py（禁区、
        直接调 `_chat_ark` 且不传 effort）拿不到配置。"""
        with open(os.path.join(AGENT, "llm.py"), encoding="utf-8") as f:
            src = f.read()
        i = src.find("def _chat_ark(")
        self.assertGreater(i, 0)
        body = src[i:i + 6000]
        self.assertIn("config.role_effort(role)", body,
                      "_chat_ark 入口未按 role 解析 effort ⇒ 禁区文件 "
                      "(council.py) 的直接调用拿不到角色配置")


if __name__ == "__main__":
    unittest.main(verbosity=2)
