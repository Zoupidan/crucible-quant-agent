# -*- coding: utf-8 -*-
"""交付出口硬门的回归防线（2026-09-12 地基审计 F-A / F-B）。

## 为什么需要这个文件

地基审计发现交付通道存在两个**互相掩盖**的缺陷：

**F-A 出口按构造关闭**：`_SIG_SOURCES` 的 8 个模板与现行宪法完全错配 ——
4 个属 `FROZEN_TEMPLATES`、2 个被 `template_breaker` 熔断、2 个因
`strategy._normalize` 只放行 `factor_combo` 而永不可能晋升；而**唯一可出线**的
`factor_combo` 偏偏不在白名单。故 `package()` 对任何真实策略都返回 None。

**F-B 侧门**：`nodes/evolve.py::_inplace_versioning`（每 20 世代触发）原地改写
validated 条目的 spec/key/metrics 后**直接调用 `deliver.package`**，
全程不经过 `_final_gate` 的 30 道门、锁定集一次性规则、近邻去重与 supervisor 验收。

两者互相掩盖：侧门因 `package()` 不支持 `factor_combo` 而哑火；
一旦放开交付支持，侧门立即变成活体旁路。故本轮在**出口**加门禁凭据校验
（任何调用方，包括禁区文件内的调用，都无法绕过）。

纯 Python 3.11 标准库。
"""
import os
import sys
import json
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
import deliver             # noqa: E402
import notify              # noqa: E402
import params              # noqa: E402
import population          # noqa: E402
import template_breaker    # noqa: E402

_LEDGER_TMP = None
_LEDGER_ENV_PREV = None


def setUpModule():
    global _LEDGER_TMP, _LEDGER_ENV_PREV
    _LEDGER_TMP = tempfile.TemporaryDirectory(prefix="dsr_ledger_isolated_")
    _LEDGER_ENV_PREV = os.environ.get("DSR_LEDGER_DIR")
    os.environ["DSR_LEDGER_DIR"] = _LEDGER_TMP.name


def tearDownModule():
    global _LEDGER_TMP, _LEDGER_ENV_PREV
    if _LEDGER_ENV_PREV is None:
        os.environ.pop("DSR_LEDGER_DIR", None)
    else:
        os.environ["DSR_LEDGER_DIR"] = _LEDGER_ENV_PREV
    if _LEDGER_TMP is not None:
        _LEDGER_TMP.cleanup()
        _LEDGER_TMP = None


_METRICS = {"profit_factor": 1.8, "win_rate": 0.45, "avg_win": 0.05,
            "avg_loss": -0.02, "trades": 300, "trades_per_year": 180,
            "avg_hold_days": 2.0, "sharpe": 1.5, "oos_sharpe": 0.9,
            "oos_total_return": 0.3, "max_drawdown": -0.3, "is_sharpe": 1.6,
            "perm_p": 0.03, "excess_sharpe": 0.6, "bh_sharpe": 0.9,
            "flips_negative": False, "exit_review": {}}


def _entry(tpl, status="validated", params_raw=None):
    spec = {"template": tpl, "symbol": "BTCUSDT", "tf": "15m",
            "params": params_raw if params_raw is not None else params.normalize(tpl, {})}
    return population.entry(spec, dict(_METRICS), status=status, cycle=1)


def _stamp(entry, sharpe=0.8, ret=0.25):
    """构造"锁定集终判通过"的 state 记账。"""
    return {"locked_tested": {population.key_of(entry["spec"]): {
        "locked_sharpe": sharpe, "locked_return": ret}}}


class TestWhitelistIsStale(unittest.TestCase):
    """把 F-A 的事实**钉在测试里**：白名单与宪法错配是已知状态，不是意外。

    这条测试的作用不是"通过"，而是：一旦有人真的为 factor_combo 实现了打包，
    或清理了冻结/熔断家族，本测试会失败并强制其同步更新这里的事实陈述与
    §F-A 的处置动作。
    """

    def test_whitelist_still_lacks_the_only_promotable_template(self):
        self.assertNotIn(
            "factor_combo", deliver._SIG_SOURCES,
            "factor_combo 已进入交付白名单 —— 请同步：确认 F-B（_inplace_versioning "
            "旁路）已关闭、更新 docs/FOUNDATION_AUDIT_2026-09-12.md 的 F-A 状态，"
            "并补 factor_combo 打包的同构性（isomorphism）测试后再删除本断言")

    def test_whitelist_still_contains_frozen_families(self):
        """白名单与 FROZEN_TEMPLATES 的交集（配置常量，跨环境一致）。"""
        dead = set(deliver._SIG_SOURCES) & set(config.FROZEN_TEMPLATES)
        self.assertEqual(
            dead, {"sma_cross", "ema_cross", "momentum", "bollinger_breakout"},
            "交付白名单里的冻结家族已变化 —— 请同步更新 "
            "docs/FOUNDATION_AUDIT_2026-09-12.md 的 F-A 事实陈述")

    def test_every_dead_whitelisted_template_is_refused(self):
        """⚠️ 环境无关写法：**不得**把熔断名单写死。

        实测教训（2026-09-12）：本地镜像与线上生产的
        `evolution/template_rejection.json` 内容不同 ——
        本地 banned = {liquidity_grab, rsi_reversion}（rsi count=886/last_cyc=100），
        线上 banned = {rsi_reversion}（count=107/last_cyc=527）。
        把 `liquidity_grab` 写进断言会让本套测试**本地绿、线上红**。
        故此处只断言"规则成立"，遍历本环境真实的名单。
        """
        banned = set(template_breaker.banned_templates())
        for tpl in sorted(deliver._SIG_SOURCES):
            if tpl in config.FROZEN_TEMPLATES or tpl in banned:
                self.assertIsNotNone(
                    deliver._dead_family_reason({"template": tpl, "params": {}}),
                    "%s 属冻结或本环境熔断家族，必须被拒交付" % tpl)


class TestDeliveryHardGates(unittest.TestCase):
    """出口两道硬门：家族健康 + 门禁凭据。"""

    def test_non_validated_still_skipped(self):
        self.assertIsNone(deliver.package(_entry("iceberg_detection", status="candidate")))

    def test_refuses_frozen_family(self):
        """FROZEN_TEMPLATES 的家族不得交付（旧白名单里 4/8 是冻结家族）。"""
        for tpl in ("sma_cross", "ema_cross", "momentum", "bollinger_breakout"):
            self.assertIn(tpl, config.FROZEN_TEMPLATES)
            why = deliver._dead_family_reason({"template": tpl, "params": {}})
            self.assertIsNotNone(why, "%s 属冻结家族，必须被拒" % tpl)

    def _seeded_rejection_file(self, banned):
        """hermetic（2026-09-18）：自造临时 template_rejection.json（自清理）。

        2026-09-18 清理后本地无 evolution/ 运行态目录（C 类不镜像），旧写法读
        真实路径必空集而恒红；改自造前置，语义不变（禁 skipIf —— 验收方 #17 裁定）。
        """
        td = tempfile.TemporaryDirectory(prefix="deliver_gate_")
        self.addCleanup(td.cleanup)
        p = Path(td.name) / "template_rejection.json"
        p.write_text(json.dumps({"banned": list(banned), "rejections": {}}),
                     encoding="utf-8")
        return mock.patch.object(template_breaker, "REJECTION_FILE", p)

    def test_refuses_banned_family(self):
        """熔断家族不得交付：自造熔断名单（含一个非冻结模板，验证运行时熔断语义）。"""
        with self._seeded_rejection_file(["sma_cross", "rsi_reversion"]):
            banned = sorted(template_breaker.banned_templates())
            self.assertTrue(
                banned,
                "熔断集合为空 —— 本用例失去判别力（种子文件未被读取？）")
            for tpl in banned:
                self.assertIsNotNone(
                    deliver._dead_family_reason({"template": tpl, "params": {}}),
                    "%s 已被运行时熔断，必须被拒交付" % tpl)

    def test_refuses_banned_factor_inside_combo(self):
        """组合内的熔断因子必须连坐被拒（hermetic：自造含 iceberg 的熔断名单）。"""
        spec = {"template": "factor_combo",
                "params": {"factors": [{"name": "rsi_reversion", "weight": 1.0},
                                       {"name": "iceberg_detection", "weight": 1.0}]}}
        with self._seeded_rejection_file(["iceberg_detection"]):
            self.assertIsNotNone(deliver._dead_family_reason(spec),
                                 "组合含已熔断因子，必须被拒交付")

    def test_corrupt_rejection_file_still_refuses_banned_family(self):
        """★ 负控（2026-09-18 fail-closed 修复）：熔断源文件损坏时闸门不得放宽。

        它能拒绝什么：损坏态下 banned_templates() 必须覆盖全部内置模板 ⇒
        任何已熔断/未熔断模板都无法借"文件坏了"溜过交付门。

        通知隔离（#31 二，2026-09-18）：损坏态会走 fail-closed 告警分支 ——
        该分支历史上真发了 Telegram（用户实收 6 条误报）。此处以 spy 假 notifier
        隔离真实出口，**同时用 spy 断言分支确实被走到**（隔离不吞语义：
        fail-closed + 告警可见两个性质都保留）。
        """
        td = tempfile.TemporaryDirectory(prefix="deliver_gate_corrupt_")
        self.addCleanup(td.cleanup)
        p = Path(td.name) / "template_rejection.json"
        p.write_text("{ 这不是合法 JSON !!!", encoding="utf-8")
        with mock.patch.object(template_breaker, "REJECTION_FILE", p), \
             mock.patch.object(template_breaker, "_CORRUPT_ALERTED", False), \
             mock.patch.object(notify, "alert_error", return_value=True) as mal:
            banned = template_breaker.banned_templates()
            self.assertEqual(banned, set(config.TEMPLATES),
                             "损坏态必须 fail-closed，不许静默放宽为空集")
            self.assertTrue(
                mal.called,
                "损坏态 fail-closed 告警分支未被走到 —— 语义被隔离误伤？")
            self.assertIsNotNone(
                deliver._dead_family_reason({"template": "iceberg_detection",
                                             "params": {}}),
                "损坏态下内置模板必须仍被交付门拒绝")

    def test_healthy_family_passes(self):
        for tpl in ("iceberg_detection", "orderflow_imbalance"):
            if tpl in deliver._SIG_SOURCES:
                self.assertIsNone(deliver._dead_family_reason({"template": tpl, "params": {}}))

    def test_gate_stamp_absent_is_rejected(self):
        """★ F-B 的核心防线：无锁定集记账 = 未经终审链 = 拒绝交付。

        `_inplace_versioning` 会把 validated 条目的 key 改成**新 key**，
        而新 key 没有任何锁定集记账 ⇒ 被本门拦截。
        """
        e = _entry("iceberg_detection")
        why = deliver._gate_stamp_reason(e, population.key_of(e["spec"]), state={})
        self.assertIsNotNone(why)
        self.assertIn("锁定集终判", why)

    def test_gate_stamp_failed_verdict_is_rejected(self):
        """锁定集**失败**记账与通过记账同形状，必须靠门限反推区分。"""
        e = _entry("iceberg_detection")
        k = population.key_of(e["spec"])
        for ls, lr in ((-0.3, 0.2), (0.5, 0.0), (0.5, -0.1)):
            st = {"locked_tested": {k: {"locked_sharpe": ls, "locked_return": lr}}}
            self.assertIsNotNone(deliver._gate_stamp_reason(e, k, state=st),
                                 "S=%s r=%s 未过门限，必须被拒" % (ls, lr))

    def test_gate_stamp_passed_verdict_is_accepted(self):
        e = _entry("iceberg_detection")
        k = population.key_of(e["spec"])
        self.assertIsNone(deliver._gate_stamp_reason(e, k, state=_stamp(e)))

    def test_inplace_upgrade_new_key_has_no_stamp(self):
        """模拟 _inplace_versioning：spec 参数变了 → key 变了 → 原记账不再适用。"""
        e = _entry("iceberg_detection")
        st = _stamp(e)
        old_key = population.key_of(e["spec"])
        self.assertIsNone(deliver._gate_stamp_reason(e, old_key, state=st))
        # 在位升级：改了参数（例如出场几何），key 随之变化
        e2 = _entry("iceberg_detection",
                    params_raw=dict(params.normalize("iceberg_detection", {}), tp=0.09))
        new_key = population.key_of(e2["spec"])
        self.assertNotEqual(new_key, old_key, "参数变化应产生新 key")
        self.assertIsNotNone(
            deliver._gate_stamp_reason(e2, new_key, state=st),
            "在位升级后的新 key 无锁定集记账 —— 必须拒绝交付（F-B 防线）")

    def test_package_end_to_end_refusals(self):
        """端到端：冻结家族 / 无凭据 一律拒绝；健康家族 + 通过凭据 才放行。"""
        # 冻结家族（即便有凭据也拒）
        e_frozen = _entry("ema_cross")
        self.assertIsNone(deliver.package(e_frozen, state=_stamp(e_frozen)))
        # 健康家族但无凭据
        e_nostamp = _entry("iceberg_detection")
        self.assertIsNone(deliver.package(e_nostamp, state={}))
        # 非白名单模板
        e_combo = _entry("factor_combo", params_raw={"factors": [
            {"name": "iceberg_detection", "weight": 1.0},
            {"name": "orderflow_imbalance", "weight": 1.0}], "sl": 0.018, "tp": 0.096})
        self.assertIsNone(deliver.package(e_combo, state=_stamp(e_combo)))

    def test_backfill_does_not_report_false_success(self):
        """旧实现把 package(...)→None 的条目录进 done，谎报"补产出成功"。"""
        e = _entry("iceberg_detection")           # 无凭据 → 必被拒
        done, failed = deliver.backfill([e], state={})
        self.assertEqual(done, [], "被拒的条目不得到 done")
        self.assertEqual(len(failed), 1, "被拒的条目必须进 failed 并带原因")


if __name__ == "__main__":
    unittest.main()
