# -*- coding: utf-8 -*-
"""template_breaker fail-open 负控（2026-09-18，验收方回信 #19 授权修复的守卫测试）。

## 它守的是什么

`_read()` 旧实现把「文件缺失」与「文件损坏」混为一谈，损坏时返回空熔断集
⇒ 已熔断模板**静默重回生成菜单**（沉默即放行，与 M1 同类病）。

本文件三个负控（缺一 = 没修）：
  1. test_missing_file_is_legal_and_quiet      —— 缺失合法（首装），不炸、banned=∅；
  2. test_corrupt_file_fails_closed_and_alerts —— 损坏必须 fail-closed（全部内置
     模板按已熔断处理）**且告警可见**（notify.alert_error 被调用）；
  3. test_banned_list_is_discriminative        —— 正常文件下熔断集**有鉴别力**：
     被 ban 的模板被拒、未被 ban 的模板放行（防"全禁恒绿"的自证）。
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import config              # noqa: E402
import notify              # noqa: E402
import template_breaker    # noqa: E402


class TestTemplateBreakerFailClosed(unittest.TestCase):
    def _patch_file(self, content=None, missing=False):
        """把 REJECTION_FILE 指到自造临时文件（hermetic，自清理）。"""
        td = tempfile.TemporaryDirectory(prefix="tb_failopen_")
        self.addCleanup(td.cleanup)
        p = Path(td.name) / "template_rejection.json"
        if not missing:
            if content is None:
                content = {"banned": ["sma_cross"], "rejections": {}}
            p.write_text(
                content if isinstance(content, str) else json.dumps(content),
                encoding="utf-8")
        return mock.patch.object(template_breaker, "REJECTION_FILE", p)

    def setUp(self):
        # 损坏告警的每进程一次标志必须复位，否则第 2 个用例会因第一个已告警而假绿
        self._orig_flag = template_breaker._CORRUPT_ALERTED
        template_breaker._CORRUPT_ALERTED = False
        self.addCleanup(
            lambda: setattr(template_breaker, "_CORRUPT_ALERTED", self._orig_flag))

    def test_missing_file_is_legal_and_quiet(self):
        """负控①：文件不存在 = 首装合法态 —— 不许炸，熔断集为空。"""
        with self._patch_file(missing=True):
            self.assertEqual(template_breaker.banned_templates(), set())
            self.assertFalse(template_breaker.is_banned("sma_cross"))

    def test_corrupt_file_fails_closed_and_alerts(self):
        """负控②：文件损坏 ⇒ fail-closed（全部内置模板按已熔断）+ 告警可见。

        它能拒绝什么：损坏态下任何内置模板都无法被生成面当作"可用"——
        闸门宁可全禁也不静默放宽。
        """
        with self._patch_file(content="{ 这不是合法 JSON !!!"), \
             mock.patch.object(notify, "alert_error", return_value=True) as mal:
            banned = template_breaker.banned_templates()
            self.assertEqual(banned, set(config.TEMPLATES),
                             "损坏态必须 fail-closed（=全部内置模板），不许返回空集")
            for tpl in config.TEMPLATES:
                self.assertTrue(template_breaker.is_banned(tpl),
                                "%s 在损坏态必须被拒（fail-closed）" % tpl)
            self.assertTrue(mal.called, "损坏态必须有可见告警（notify.alert_error）")

    def test_banned_list_is_discriminative(self):
        """负控③：正常文件下熔断集有鉴别力 —— ban 的拒、没 ban 的放。

        它能拒绝什么：防止实现退化成"恒全禁/恒全放"的自证（那样负控②必绿但闸门失义）。
        """
        with self._patch_file(content={"banned": ["sma_cross"], "rejections": {}}):
            self.assertTrue(template_breaker.is_banned("sma_cross"))
            unbanned = next(t for t in config.TEMPLATES if t != "sma_cross")
            self.assertFalse(template_breaker.is_banned(unbanned),
                             "未被熔断的内置模板 %s 必须放行" % unbanned)

    # ---- 以下 ④⑤ 为 P-01 形状畸形负控（验收方 #26 补1 派发，2026-09-18）----

    def test_p01_banned_string_is_not_silently_widened(self):
        """负控④（P-01）：{"banned": "rsi_reversion"} —— banned 键非 list。

        旧行为（实测）：set("rsi_reversion") 退化成字符集 {'_','e','i',…}，
        真被熔断的模板不在集里 ⇒ 真·静默放宽。新语义：按 corrupt ⇒ fail-closed。
        """
        with self._patch_file(content={"banned": "rsi_reversion", "rejections": {}}), \
             mock.patch.object(notify, "alert_error", return_value=True) as mal:
            banned = template_breaker.banned_templates()
            self.assertEqual(banned, set(config.TEMPLATES),
                             "banned 非 list 必须按 corrupt fail-closed，不许退化成字符集")
            self.assertTrue(mal.called, "形状畸形必须有可见告警")

    def test_p01_null_and_list_shapes_fail_closed_not_crash(self):
        """负控⑤（P-01）：文件内容为 null / [] —— 非 dict 形状。

        旧行为（实测）：AttributeError 崩溃（null/[]）——响亮但会打死热路径。
        新语义：按 corrupt ⇒ fail-closed + 告警，绝不炸、绝不放宽。
        """
        for shape in ("null", "[]"):
            # 告警是"每进程一次"（_CORRUPT_ALERTED，生产正确语义）——
            # 每个 shape 需独立复位才能各自断言"告警可见"
            template_breaker._CORRUPT_ALERTED = False
            with self.subTest(shape=shape), \
                 self._patch_file(content=shape), \
                 mock.patch.object(notify, "alert_error", return_value=True) as mal:
                banned = template_breaker.banned_templates()
                self.assertEqual(banned, set(config.TEMPLATES),
                                 "非 dict 形状 %r 必须 fail-closed" % shape)
                self.assertTrue(mal.called, "形状畸形 %r 必须有可见告警" % shape)


if __name__ == "__main__":
    unittest.main()
