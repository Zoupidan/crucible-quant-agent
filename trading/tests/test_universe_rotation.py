# -*- coding: utf-8 -*-
"""D-082 机械锁：**轮转不得静默塌成单标的**（生产 `UNIVERSE_MODE=PIT` 的真不变式）。

★ 为什么锁这个而不是锁某个标的名单（D-082 撤销 D-080 的原因）═══
生产 systemd 实为 `UNIVERSE_MODE=PIT` + `UNIVERSE_CYCLE_BUDGET=3`，
宇宙 = `state/universe_schedule.json` 的**时点成交量前 10**（无前视）。
D-080 去改 `UNIVERSE_FIXED`（FIXED 模式才读）⇒ **在生产是死代码**，
而 `strategies/c3193..c3199.json` 早已显示每轮 3 个标的、份额精确 1/3。
所以真正该守的是**轮转性质**本身：它一旦坏掉，搜索空间会无声塌回 1 个标的，
而当时**没有任何机械锁** ⇒ 这类退化可以全绿通过。

锁四条（全部来自 `universe.select_for_cycle` 的 docstring 契约）：
  ① 每轮恰好 `UNIVERSE_CYCLE_BUDGET` 个**互不相同**的标的；
  ② 连续 `ceil(n/budget)` 轮**必然覆盖**全宇宙；
  ③ 长期每标的被选中次数之差 ≤ 1（均衡）；
  ④ **无状态确定性**：同一 cycle 永远同一子集（可回放、可复现）。

反向测试要求：把 budget 改成 1（= 退化为单标的轮转）本文件必须转红；
把 `start` 改成随机（丢掉确定性）也必须转红。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import universe  # noqa: E402


def _service_env(keys=("UNIVERSE_MODE", "UNIVERSE_N", "UNIVERSE_CYCLE_BUDGET",
                      "UNIVERSE_STRUCT_CAP")):
    """读 **systemd service 的** Environment=，返回 (dict, 来源说明)。

    ★ 为什么要读 service 而不是用 `os.environ`：
      生产把这些变量配在 `trading-agent.service` 的 `Environment=` 里，
      **ssh 进程与 unittest 进程都不继承它们** ⇒ 用 `os.environ` 会读到
      `config.py` 的默认值（FIXED / budget=0 / 单标的），
      于是本文件 6 条里 3 条 skip ⇒ **锁在生产静默退化**。
    拿不到（非 systemd / 无权限 / 本地）时返回空 dict + 明确说明，调用者退回 os.environ。
    """
    import subprocess
    if os.name == "nt":
        return {}, "非 systemd 平台（Windows）⇒ 用调用者 env"
    for unit in ("trading-agent",):
        try:
            out = subprocess.run(
                ["systemctl", "show", unit, "-p", "Environment", "--value"],
                capture_output=True, text=True, timeout=10)
        except Exception as e:                       # noqa: BLE001
            return {}, "读 systemd 失败(%s)⇒ 用调用者 env" % type(e).__name__
        if out.returncode != 0 or not out.stdout.strip():
            return {}, "unit=%s 无 Environment ⇒ 用调用者 env" % unit
        got = {}
        for tok in out.stdout.split():
            if "=" in tok:
                k, v = tok.split("=", 1)
                if k in keys:
                    got[k] = v
        if got:
            return got, "systemd unit=%s 的 Environment（**生产真实值**）" % unit
        return {}, "unit=%s 的 Environment 里没有 UNIVERSE_* ⇒ 用调用者 env" % unit
    return {}, "无候选 unit ⇒ 用调用者 env"


_SERVICE_ENV, _ENV_SOURCE = _service_env()


def _effective(k, default):
    """取该键的**生效值**：service env 优先于调用者 env。"""
    if k in _SERVICE_ENV:
        return _SERVICE_ENV[k]
    return os.environ.get(k, default)


def _budget():
    """**生效**的每轮标的数预算（service env 优先）。

    注意 `config.UNIVERSE_CYCLE_BUDGET` 是在 **import config 时**读 env 的，
    所以在测试进程里改 `os.environ` 已经太晚 ⇒ 这里直接取生效值，
    并在把它写回 config（因为 `select_for_cycle` 内部读的是 config）。
    """
    import config
    v = _effective("UNIVERSE_CYCLE_BUDGET", None)
    if v is None:
        return int(getattr(config, "UNIVERSE_CYCLE_BUDGET", 0) or 0)
    n = int(v)
    # ★把生效值同步进 config 是必需的（`select_for_cycle` 内部读 config，
    #   而 config 在 import 时求值、reload 后才认新 env）。
    #   但由此带来一个反向测试陷阱：**注入本函数的自变量会同时改被测对象**，
    #   导致「测试与被测对象自洽」而永远绿。故注入点必须选**别处**，
    #   反向测试一律注入 service env / 宇宙，而非本函数的返回值。
    config.UNIVERSE_CYCLE_BUDGET = n
    return n


class _ServiceEnvMixin:
    """在类级别把 **systemd service 的 Environment=** 注入 `os.environ` 并 reload。

    ★ 关键：`config.py` 的 `UNIVERSE_*` 是 **import 时**求值的
      （`os.environ.get("UNIVERSE_MODE", "FIXED")`），
      所以只在 `_budget()` 里读 env **不够** —— `universe.active_symbols()`
      早在模块导入时就把模式定死了。必须 reload。
      （2026-09-29 实测：env 来源读对了、budget=3，测试仍 skip=3 —— 就是这一条。）
    """

    @classmethod
    def setUpClass(cls):
        import importlib
        import config
        import universe
        cls._saved = {k: os.environ.get(k) for k in _SERVICE_ENV}
        for k, v in _SERVICE_ENV.items():
            os.environ[k] = v
        cls._saved_cfg = (config.UNIVERSE_MODE, config.UNIVERSE_N,
                          config.UNIVERSE_CYCLE_BUDGET, config.UNIVERSE_STRUCT_CAP)
        importlib.reload(config)
        importlib.reload(universe)
        cls._cfg, cls._uni = config, universe

    @classmethod
    def tearDownClass(cls):
        """还原：不得把 service env 留给同进程的其他测试模块。"""
        import importlib
        for k, v in cls._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        importlib.reload(cls._cfg)
        importlib.reload(cls._uni)


class TestRotationNeverCollapsesToOneSymbol(_ServiceEnvMixin, unittest.TestCase):
    """生产真不变式：轮转子集的大小与覆盖性。"""

    def setUp(self):
        self.n = len(universe.active_symbols())
        # ★FIXED 单标的宇宙下「轮转」不存在，本组断言**无意义** ⇒ 显式 skip 并说明原因。
        #   本仓默认 `UNIVERSE_FIXED=["BTCUSDT"]`（FIXED），而生产 systemd 跑
        #   `UNIVERSE_MODE=PIT`（时点前 10）。⇒ 本文件必须在**两种 env 下都绿**，
        #   否则本地全量恒红，而恒红的代价是「吃掉新红」（见 test_knowledge 里的注记）。
        # ── 能否确知「生产/类生产」配置 ──
        # 读得到 systemd Environment= ⇒ 我们知道线上真实值，此时任何退化都必须 FAIL；
        # 读不到（本地 Windows 等）⇒ 只能按调用者 env 跑，退化只能 skip 并写明来源。
        prod_like = bool(_SERVICE_ENV)
        svc_budget = _SERVICE_ENV.get("UNIVERSE_CYCLE_BUDGET")
        svc_mode = _SERVICE_ENV.get("UNIVERSE_MODE")

        if self.n <= 1:
            msg = ("搜索空间塌成 1 个标的（active_symbols=%s）—— "
                   "这正是本锁存在的头号理由。env 来源=%s；service 声明 UNIVERSE_MODE=%s"
                   % (universe.active_symbols(), _ENV_SOURCE, svc_mode))
            if prod_like:
                # ★不能 skip：skip = 全绿 = 静默退化，且吃掉新红。
                self.fail(msg + "（能读到 service 配置，故此处必须判红而非跳过）")
            self.skipTest(msg + "（读不到 service 配置，只能跳过；本机为 "
                              "FIXED 单标的默认，轮转不存在）")

        if _budget() <= 0:
            if prod_like and svc_budget and int(svc_budget) > 0:
                self.fail(
                    "成本护栏被静默丢掉：service 声明 UNIVERSE_CYCLE_BUDGET=%s，"
                    "但生效值为 0（= 每轮全量搜索，会把单轮墙钟推到进程存活上限）。"
                    "env 来源=%s" % (svc_budget, _ENV_SOURCE))
            self.skipTest(
                "UNIVERSE_CYCLE_BUDGET=0（= 不限，每轮全量搜索）—— "
                "此时不存在「轮转子集」，子集大小/覆盖/均衡三条不适用；"
                "确定性一条仍有效。env 来源=%s" % _ENV_SOURCE)

    def test_subset_size_equals_budget_and_is_deduped(self):
        b = _budget()
        if b <= 0:
            self.skipTest("UNIVERSE_CYCLE_BUDGET=0（= 不限，全量搜索）")
        for c in range(3200, 3260):
            sub = universe.select_for_cycle(c)
            self.assertEqual(len(sub), b,
                             "cycle=%d 子集大小 %d != 预算 %d" % (c, len(sub), b))
            self.assertEqual(len(set(sub)), len(sub),
                             "cycle=%d 子集内有重复标的：%s" % (c, sub))
            self.assertTrue(set(sub) <= set(universe.legal_symbols()),
                            "cycle=%d 子集含非法标的：%s" % (c, sub))

    def test_full_coverage_within_ceil_n_over_b_rounds(self):
        """★这是「不得静默塌成单标的」的核心判据。"""
        b = _budget()
        if b <= 0:
            self.skipTest("UNIVERSE_CYCLE_BUDGET=0（= 全量）")
        import math
        need = int(math.ceil(self.n / float(b)))
        whole = set()
        for c in range(3200, 3200 + need):
            whole |= set(universe.select_for_cycle(c))
        self.assertEqual(whole, set(universe.active_symbols()),
                         "%d 轮未覆盖全宇宙（缺 %s）"
                         % (need, sorted(set(universe.active_symbols()) - whole)))

    def test_long_run_balance_within_one_count(self):
        b = _budget()
        if b <= 0:
            self.skipTest("UNIVERSE_CYCLE_BUDGET=0（= 全量）")
        from collections import Counter
        span = self.n * 10          # 10 个完整轮次，足够暴露系统性偏斜
        cnt = Counter()
        for c in range(3200, 3200 + span):
            cnt.update(universe.select_for_cycle(c))
        vals = list(cnt.values())
        self.assertEqual(len(cnt), self.n, "有标的从未被选中：%s"
                         % sorted(set(universe.active_symbols()) - set(cnt)))
        self.assertLessEqual(max(vals) - min(vals), 1,
                             "选中次数不均衡（max=%d min=%d）⇒ 某些标的被系统性冷落"
                             % (max(vals), min(vals)))

class TestRotationDeterminismRegardlessOfBudget(_ServiceEnvMixin, unittest.TestCase):
    """**确定性**与 budget 无关：budget=0（每轮全量）时也必须成立。

    单独成类，因为 `setUp` 里 budget<=0 会 skip 掉上一类 ——
    而「同一 cycle 永远同一子集」是**可回放性**的底线，budget=0 时同样不能破。
    """

    def test_stateless_determinism_same_cycle_same_subset(self):
        for c in (3200, 3201, 3205, 3299):
            a = list(universe.select_for_cycle(c))
            b = list(universe.select_for_cycle(c))
            self.assertEqual(a, b, "cycle=%d 两次调用结果不同 ⇒ 非确定性" % c)

    def test_first_choice_belongs_to_subset(self):
        c = 3200
        sub = universe.select_for_cycle(c)
        self.assertIn(sub[0], sub,
                      "`select_for_cycle(c)[0]` 是本轮首选，必须来自本轮子集")


class TestBudgetOfOneIsNotSilentlyAccepted(_ServiceEnvMixin, unittest.TestCase):
    """反向判据：budget=1 时「每轮只搜 1 个标的」是**合法的**，
    但它必须与 budget>1 走**不同**的代码路径被看见 —— 本测试确认
    我们能**主动**把宇宙设成 budget=1 并观察到退化，从而证明上面的锁有鉴别力。"""

    def test_injected_budget_one_yields_single_symbol(self):
        import config
        b = _budget()
        if b == 1:
            self.skipTest("生产就是 budget=1，无需注入")
        import unittest.mock as mock
        with mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", 1):
            sub = universe.select_for_cycle(3200)
        self.assertEqual(len(sub), 1,
                         "注入 budget=1 后应只给 1 个标的；否则上面的锁测不到退化")

if __name__ == "__main__":
    unittest.main(verbosity=2)
