# -*- coding: utf-8 -*-
"""闸门 7 · 宇宙排程到期自检/按月重生成 的正反控测试（#29 三.3，2026-09-18）。

它能拒绝什么：
  1. 反控（物理墙真实性）：now 拨到末桶 t1 之后 ⇒ universe.bucket_at 必须抛
     UniverseError —— 证明"10-01 起定时停摆"的墙真实存在，不是纸面；
  2. 反控（自愈失败必须响亮）：生成器脚本失败/找不到 ⇒ notify.alert_error 被调 +
     RegenError 抛出 —— 绝不允许静默跳到下一轮；
  3. 正控（自愈有效）：now 拨进缓冲区 ⇒ 必须触发重生成，重生成后
     bucket_at(now) 能拿到桶（且 universe.reload 生效）；
  4. 等价性：未到期 ⇒ 零动作（不跑子进程、不告警）；
  5. 接线守卫：main.py 循环内必须真实调用 universe_regen.ensure_coverage()。

全部 hermetic：排程文件/生成器 stub 都在 TemporaryDirectory（闸门15 零写入）。

## ★2026-11-02：本模块曾把**真实 Telegram 告警**发出去（缺陷 A）

实测：2026-11-01 23:29 / 23:37，用户实收 3 条
「🚨 宇宙排程重生成失败（闸门7 自愈失效）…/universe_regen_test_*/nonexistent.json」。
根因**不是**某个用例漏 mock，而是告警链路没有测试隔离：
`test_missing_schedule_file_skips_quietly` 构造"排程缺失"场景，而 `config` 会读
`agent.env`（含 `UNIVERSE_MODE=PIT`）⇒ 走进 `_fail()` → `notify.alert_error()`
→ `send()` → 直连 Telegram。**单独跑本模块时不加载 `_gate15_guard`**（那是全量
套件 a00 才装的外发拦截网）⇒ 测试的失败路径真的发给了人。

现两层隔离，缺一不可：
1. `setUpModule` 置 `DSH_TEST_MODE=1`（notify 的显式开关 ⇒ 唯一出口 `_deliver()`
   换 null sink，**绝不触网**；生产不设该 env，行为不变）；
2. `setUp` 把 `config.D_STATE` 指到本用例的 temp 目录（告警节流记账不再写生产
   `state/alert_throttle.json`）。
机械锁：`test_alert_is_not_emitted_even_when_failure_path_is_hit` 断言真实外发计数
（`notify.delivery_stats()["external_calls"]`）在**事故路径**上增量为 0。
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
import universe            # noqa: E402
import universe_regen      # noqa: E402

# 与 agent/universe.py 对齐的最小月桶 fixture（无顶层 tf ⇒ 免 max_bar_ts 强检查）
END = "2026-10-01T00:00:00+00:00"
SCHEDULE = {
    "generated_at": "2026-09-18T00:00:00Z",
    "source": "test fixture",
    "buckets": [
        {"t0": "2026-08-01T00:00:00Z", "t1": "2026-09-01T00:00:00Z",
         "as_of": "2026-07-31T00:00:00Z", "symbols": ["BTCUSDT"]},
        {"t0": "2026-09-01T00:00:00Z", "t1": END,
         "as_of": "2026-08-31T00:00:00Z", "symbols": ["ETHUSDT"]},
    ],
}

STUB_OK = '''\
import json, sys
args = sys.argv[1:]
out = args[args.index("--out") + 1]
with open(out, encoding="utf-8") as f:
    sched = json.load(f)
from datetime import datetime, timedelta, timezone
last = sched["buckets"][-1]
t1 = datetime.fromisoformat(last["t1"].replace("Z", "+00:00"))
last["t1"] = (t1 + timedelta(days=60)).isoformat()
with open(out, "w", encoding="utf-8") as f:
    json.dump(sched, f, ensure_ascii=False)
'''
STUB_FAIL = "import sys; sys.exit(3)\n"

_TEST_MODE_PREV = None


def setUpModule():
    """本模块**单独跑**时也必须禁外发（全量套件由 a00 统一置位，这里是第二条网）。"""
    global _TEST_MODE_PREV
    _TEST_MODE_PREV = os.environ.get("DSH_TEST_MODE")
    os.environ["DSH_TEST_MODE"] = "1"


def tearDownModule():
    if _TEST_MODE_PREV is None:
        os.environ.pop("DSH_TEST_MODE", None)
    else:
        os.environ["DSH_TEST_MODE"] = _TEST_MODE_PREV


class TestUniverseRegen(unittest.TestCase):
    def setUp(self):
        self._orig_schedule = config.UNIVERSE_SCHEDULE
        # 告警节流记账不得写生产 state/（缺陷 A 的第二半：隔离=不出网 + 不写运行区）
        self._orig_d_state = getattr(config, "D_STATE", None)
        self._orig_notify_d_state = getattr(notify, "D_STATE", None)
        self._orig_env = {
            k: os.environ.get(k)
            for k in ("UNIVERSE_REGEN_SCRIPT", "UNIVERSE_REGEN_BUFFER_DAYS",
                      "UNIVERSE_REFRESH_SCRIPT")}
        self._orig_base = getattr(config, "BASE", None)
        universe.reload()

        td = tempfile.TemporaryDirectory(prefix="universe_regen_test_")
        self.addCleanup(td.cleanup)
        self.td = Path(td.name)
        # 告警节流状态（state/alert_throttle.json）必须落在本用例 temp 里：
        # 否则 `alert_error` 会写真实运行目录（闸门15 判红），并让后续用例读到脏节流。
        self._state_dir = self.td / "state"
        self._state_dir.mkdir(parents=True, exist_ok=True)
        config.D_STATE = self._state_dir
        notify.D_STATE = self._state_dir
        self.addCleanup(setattr, config, "D_STATE", self._orig_d_state)
        self.addCleanup(setattr, notify, "D_STATE", self._orig_notify_d_state)
        self.sched_path = self.td / "universe_schedule.json"
        self.sched_path.write_text(
            json.dumps(SCHEDULE, ensure_ascii=False), encoding="utf-8")
        config.UNIVERSE_SCHEDULE = str(self.sched_path)
        # ★D-122（2026-10-02）：**数据刷新器也必须打桩**，否则本模块会在单测里拉起
        # `universe_regen._refresh_data` → 真实 `universe_1d_refresh.py` 子进程，
        # 以 `config.D_DATA` 真路径作 `--data-root` ⇒ 真的联网刷一遍并改写
        # `data/universe_1d/manifest.json`。实测：全量套件跑完该文件
        # `generated_at=2026-10-02T00:45:31Z`（mtime 00:46:33），闸门 15 判它被改。
        # 即本文件 docstring 写的「全部 hermetic（闸门15 零写入）」**此前是假的**（D-071：
        # 判据与 docstring 不一致是本项目最大的隐性缺陷源）。
        # 本模块 9 条用例**没有一条**断言刷新器行为 ⇒ 打桩不削弱任何断言；
        # 刷新器自身的判据在 tests/test_d121_universe_selfheal.py（全程 temp）。
        self._install_refresher_stub()
        self.addCleanup(universe.reload)
        self.addCleanup(setattr, config, "UNIVERSE_SCHEDULE", self._orig_schedule)
        self.addCleanup(self._restore_env)
        if self._orig_base is not None:
            self.addCleanup(setattr, config, "BASE", self._orig_base)

    def _restore_env(self):
        for k, v in self._orig_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def _install_stub(self, body):
        stub = self.td / "stub_builder.py"
        stub.write_text(body, encoding="utf-8")
        os.environ["UNIVERSE_REGEN_SCRIPT"] = str(stub)

    def _install_refresher_stub(self):
        stub = self.td / "stub_refresher.py"
        stub.write_text("import sys\nprint('stub refresher')\nsys.exit(0)\n",
                        encoding="utf-8")
        os.environ["UNIVERSE_REFRESH_SCRIPT"] = str(stub)

    # ---- 闸门 15 零写入：刷新器必须是 temp 桩（钉死，别让后人把它删掉） ----
    def test_refresher_is_stubbed_not_the_real_one(self):
        p = universe_regen._refresh_script_path()
        self.assertIsNotNone(p, "刷新器路径必须能解析（否则等于没打桩）")
        self.assertTrue(str(p).startswith(str(self.td)),
                        "刷新器必须指向 temp 桩，实际=%s（指向真脚本 ⇒ 单测会联网"
                        "并改写 data/universe_1d/manifest.json）" % p)
        self.assertNotEqual(Path(p).name, universe_regen._REFRESHER_NAME,
                            "本模块绝不允许用真刷新器")

    # ---- 反控 1：物理墙真实存在（#29 三.3 反控原文） ----
    def test_wall_is_real_bucket_at_raises_after_end(self):
        with self.assertRaises(universe.UniverseError):
            universe.bucket_at("2026-10-01T00:00:01Z")

    # ---- 反控 2：自愈失败必须响亮（告警 + 抛错） ----
    def test_regen_failure_is_loud(self):
        self._install_stub(STUB_FAIL)
        with mock.patch.object(notify, "alert_error", return_value=True) as mal:
            with self.assertRaises(universe_regen.RegenError):
                universe_regen.ensure_coverage(now=universe.parse_ts(
                    "2026-09-29T00:00:00Z"))
            self.assertTrue(mal.called, "自愈失败必须告警（不许静默跳过）")
        # 失败后原排程必须原样保留（绝不写坏现场）
        with open(self.sched_path, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["buckets"][-1]["t1"], END)

    def test_missing_builder_is_loud(self):
        os.environ["UNIVERSE_REGEN_SCRIPT"] = str(self.td / "no_such_builder.py")
        with mock.patch.object(notify, "alert_error", return_value=True) as mal:
            with self.assertRaises(universe_regen.RegenError):
                universe_regen.ensure_coverage(now=universe.parse_ts(
                    "2026-09-29T00:00:00Z"))
            self.assertTrue(mal.called)

    # ---- 缺陷 A 机械锁（2026-11-02）：事故路径上真实外发计数必须为 0 ----
    def test_alert_is_not_emitted_even_when_failure_path_is_hit(self):
        """复现 2026-11-01 23:29 的事故路径：PIT + 排程缺失 ⇒ _fail ⇒ alert_error。

        断言三件事（缺一条都说明隔离没上膛）：
        ① notify 处于测试模式；
        ② 真实外发计数（`delivery_stats()["external_calls"]`）增量为 **0**；
        ③ 告警被 null sink 记账（`suppressed` 增加）——**不许静默消失**。
        注入红：把 `DSH_TEST_MODE` 从 env 里拿掉 ⇒ 会走 `_deliver_external`
        ⇒ 被下面两个"陷阱桩"（直连/桥一律 AssertionError）当场打红。
        """
        config.UNIVERSE_SCHEDULE = str(self.td / "nonexistent.json")
        self.assertTrue(notify.test_mode_active(),
                        "本模块必须处于测试模式（setUpModule 没生效？）")
        before = notify.delivery_stats()
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"):
            with mock.patch.object(notify, "_send_via_bridge",
                                   side_effect=AssertionError("测试模式不得走桥")):
                with mock.patch.object(notify, "_send_direct",
                                       side_effect=AssertionError("测试模式不得直连 Telegram")):
                    with self.assertRaises(universe_regen.RegenError):
                        universe_regen.ensure_coverage()
        after = notify.delivery_stats()
        self.assertEqual(after["external_calls"], before["external_calls"],
                         "测试模式下仍发生了真实外发（缺陷 A 复发，用户会再收到告警）")
        self.assertGreater(after["suppressed"], before["suppressed"],
                           "告警必须被 null sink 拦下并记账（不许静默消失）")

    # ---- 正控：进缓冲区 ⇒ 触发重生成，重生成后 bucket_at(now) 可用 ----
    def test_near_expiry_triggers_regen_and_reload(self):
        self._install_stub(STUB_OK)
        new_end = universe_regen.ensure_coverage(now=universe.parse_ts(
            "2026-09-29T00:00:00Z"))
        self.assertIsNotNone(new_end, "进缓冲区必须触发重生成")
        self.assertEqual(new_end.isoformat(), "2026-11-30T00:00:00+00:00")
        # universe.reload() 生效：新覆盖范围内取桶成功（含原墙外时刻）
        b = universe.bucket_at(universe.parse_ts("2026-10-15T00:00:00Z"))
        self.assertEqual(b["symbols"], ["ETHUSDT"])

    def test_expired_now_regenerated_successfully(self):
        self._install_stub(STUB_OK)
        universe_regen.ensure_coverage(now=universe.parse_ts(
            "2026-10-01T00:00:01Z"))
        universe.bucket_at(universe.parse_ts("2026-10-01T00:00:01Z"))  # 不抛即可

    # ---- 等价性：未到期 ⇒ 零动作 ----
    def test_before_threshold_is_noop(self):
        self._install_stub(STUB_FAIL)  # 若被调用必炸 ⇒ 证明零动作
        self.assertIsNone(universe_regen.ensure_coverage(now=universe.parse_ts(
            "2026-09-27T23:59:59Z")))

    def test_missing_schedule_file_skips_quietly(self):
        """FIXED 模式：缺排程文件 ⇒ 静默跳过（排程不是 FIXED 的燃料）。

        2026-11-02 修正：原用例没有 pin 模式 ⇒ 生产 `UNIVERSE_MODE=PIT` 时必红
        （实测 `RegenError: PIT 下宇宙排程缺失`）。这里显式 pin FIXED，
        把「跟着环境走」变成「钉死被测语义」。
        """
        config.UNIVERSE_SCHEDULE = str(self.td / "nonexistent.json")
        self._install_stub(STUB_FAIL)
        with mock.patch.object(config, "UNIVERSE_MODE", "FIXED"):
            self.assertIsNone(universe_regen.ensure_coverage())

    def test_missing_schedule_file_fails_loudly_under_pit(self):
        """PIT 模式：缺排程必须**响亮失败**，绝不静默跳过（#37二 反控3 / #40 二①）。

        与上一条配对存在：只 pin FIXED 会把 PIT 的不变量测丢。
        """
        config.UNIVERSE_SCHEDULE = str(self.td / "nonexistent.json")
        self._install_stub(STUB_FAIL)
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"):
            with self.assertRaises(universe_regen.RegenError):
                universe_regen.ensure_coverage()

    # ---- 接线守卫：主流程必须真实调用 ----
    def test_main_loop_wires_ensure_coverage(self):
        src = Path(AGENT, "main.py").read_text(encoding="utf-8")
        self.assertIn("universe_regen.ensure_coverage()", src,
                      "main.py 循环内必须调用 universe_regen.ensure_coverage() "
                      "（闸门7 接线被拆除？）")


if __name__ == "__main__":
    unittest.main()
