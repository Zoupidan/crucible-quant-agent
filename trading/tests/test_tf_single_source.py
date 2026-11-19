"""周期单一真源回归（2026-09-14；2026-09-18 按 D-052 修订）。

锁定契约：
1. _normalize 接受的周期集合 == config.CRYPTO_TFS（单一真源，2026-09-13 立为不变量，
   见 nodes/self_improve.py 执行器协议第 2 条）。
2. 不在真源内的周期 → **整条提案拒绝**（return None），绝不改写成别的周期继续跑。
   与 _normalize 内 template_breaker.is_banned 分支的「防残缺组合洗白」同一原则。
3. 空白归一允许（LLM 会吐 " 15m "）；**大小写折叠禁止**（'1M' 与 '1m' 是不同周期，
   折叠等于又一次静默改写）。

事故背景：d8d548e（self_improve cycle 1505）依据执行器 prompt 中一句与 config 冲突的
指令，把 _normalize 的周期白名单由 ("1m","5m","15m","1h","4h") 缩为
("5m","15m","1h","4h")，并把越界值**静默改写**为 "15m"。后果：LLM 提议的是 1m 假设、
拿回的是 15m 的成绩单，搜索假设与被执行对象解耦、反馈回路被污染；digest 遥测还会把
「该结构连续被拒 N 次」记在一个从未真跑过的周期上。
prompt 侧已于 2026-09-13 改为由 config 渲染（防复发），但代码侧那一行长期未改
（git log d8d548e..HEAD -- agent/nodes/strategy.py 为空），CEO 的 c1587 复查工单
亦因 self_improve RuntimeError 死在 attempts=2 终态。

★2026-09-18 修订（D-052）：上面的教训是「**不得静默收窄**」，不是「1m 必须存在」。
本日 1m 退出 CRYPTO_TFS 是**有授权、有实测依据、记录在案的治理裁定**（D-052：
1m 在 100,000 行窗口下搜索段 0.11 年/锁定段 0.03 年，结构性无法通过 D-028 Tier-1；
达 Tier-1 需 525,600 行即峰值 423MB，逼近 MemoryMax=1200M）。
故 test_02 由「1m 必须在真源内」改为「**收窄必须留宪**」——把守卫从**值锁定**
升级为**证据锁定**：允许治理，禁止静默漂移。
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

import config                     # noqa: E402
import strategy                   # noqa: E402
import factor_combo               # noqa: E402
import ceo_controls               # noqa: E402
import template_breaker           # noqa: E402


def _usable_factor():
    """取一个在册、未停用、未熔断的因子，避免用被拦因子掩盖周期判定。"""
    reg = os.path.join(AGENT, "signals_custom", "registry.json")
    with open(reg, encoding="utf-8") as fh:
        names = list(json.load(fh))
    for n in names:
        if (factor_combo.factor_exists(n)
                and not ceo_controls.is_paused(n)
                and not template_breaker.is_banned(n)):
            return n
    raise AssertionError("无可用因子（全部在册因子被停用或熔断），本测试前提不成立")


def _proposal(tf):
    return {"template": "factor_combo", "symbol": "BTCUSDT", "tf": tf,
            "params": {"factors": [{"name": _usable_factor(), "weight": 1.0}],
                       "method": "weighted_score", "score_threshold": 0.5}}


class TestTfSingleSource(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(strategy, "_burned_regions", return_value=({}, set()))
        p.start()
        self.addCleanup(p.stop)

    def test_01_config_set_all_accepted_verbatim(self):
        """真源内每个周期都必须原样通过（不得被改写成别的周期）。"""
        for tf in config.CRYPTO_TFS:
            with self.subTest(tf=tf):
                r = strategy._normalize(_proposal(tf))
                self.assertIsNotNone(r, f"真源内周期 {tf} 被拒绝，真源与实现不一致")
                self.assertEqual(r["tf"], tf,
                                 f"{tf} 被静默改写为 {r['tf']}（假设-执行解耦）")

    def test_02_tf_set_narrowing_requires_constitutional_record(self):
        """周期集合相对历史全集收窄时，必须在 DECISIONS.md 留宪。

        守的是**不变量**（不得静默收窄），不是某个周期的去留——
        这正是 d8d548e 事故的成因，也是 2026-09-18 D-052 裁定后本条改写的理由。
        """
        historical = ["1m", "5m", "15m", "1h", "4h"]
        missing = [t for t in historical if t not in config.CRYPTO_TFS]
        if missing:
            dec_path = os.path.join(ROOT, "DECISIONS.md")
            with open(dec_path, encoding="utf-8") as fh:
                dec = fh.read()
            self.assertIn(
                "D-052", dec,
                f"CRYPTO_TFS 相对历史全集缺 {missing}，但 DECISIONS.md 中无 D-052 裁定——"
                "收窄必须先留宪（静默收窄正是 d8d548e 事故的成因）")
        # 无论集合如何变化，真源内每个周期都必须原样通过（不得被改写）
        for tf in config.CRYPTO_TFS:
            with self.subTest(tf=tf):
                r = strategy._normalize(_proposal(tf))
                self.assertIsNotNone(r, f"真源内周期 {tf} 被拒绝")
                self.assertEqual(r["tf"], tf, f"{tf} 被静默改写为 {r['tf']}")

    def test_03_out_of_set_rejected_never_rewritten(self):
        """越界周期必须整条拒绝，绝不能改写后继续跑。"""
        for tf in ("7m", "1d", "1D", "30s", "12h", ""):
            with self.subTest(tf=tf):
                self.assertIsNone(
                    strategy._normalize(_proposal(tf)),
                    f"越界周期 {tf!r} 未被拒绝——存在静默改写风险")

    def test_04_no_case_folding(self):
        """'1M' 不得被折叠成 '1m'（那本身就是静默改写）。"""
        self.assertIsNone(strategy._normalize(_proposal("1M")))
        self.assertIsNone(strategy._normalize(_proposal("15M")))

    def test_05_whitespace_normalized(self):
        """空白填充可归一；否则 LLM 偶发空格会整条烧掉候选。

        样例从 CRYPTO_TFS 取（不硬编码具体周期），否则一次治理裁定会让本条假失败。
        """
        base, other = config.CRYPTO_TFS[0], config.CRYPTO_TFS[-1]
        for raw in (f" {base} ", f"{base}\n", f"\t{base}", f"{other} "):
            with self.subTest(raw=raw):
                r = strategy._normalize(_proposal(raw))
                self.assertIsNotNone(r, f"空白变体 {raw!r} 被拒绝（应归一后通过）")
                self.assertEqual(r["tf"], raw.strip())


if __name__ == "__main__":
    unittest.main(verbosity=2)
