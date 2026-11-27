"""`agent/universe.py` 契约测试（2026-09-18，U1）。

被测对象是"标的宇宙单一真源"。它当前处于 FIXED 模式、值为 ["BTCUSDT"]，
即与放开交易对之前**逐处行为一致**；本测试锁死两件事：

  A. **行为保持**：FIXED 模式下所有对外接口与放开前等价（含"宇宙为空时必须抛错、
     不得用 BTCUSDT 兜底"）。
  B. **PIT 判据真的能拒绝**（本仓纪律：不能复现已知失败的检查不是探针）：
     · 缺失 schedule → 抛错，**且不得静默返回单标的**；
     · 损坏 schedule → 抛错；
     · **前视 schedule（as_of > t0）→ 抛错**，而同一 schedule 把 as_of 收敛到 t0 后必须通过
       ⇒ 这条"前视探针"有正控也有反控，不是恒绿断言。

时间一律用固定字面量，不依赖"现在"，避免测试随时间腐烂。
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import config      # noqa: E402
import universe    # noqa: E402


def _bucket(t0, t1, syms, as_of=None):
    """测试用桶。as_of 默认取 t0 ⇒ 满足前视不变量 as_of <= t0。"""
    return {"t0": t0, "t1": t1, "as_of": as_of if as_of is not None else t0,
            "symbols": list(syms)}


def _two_bucket_sched():
    return {
        "generated_at": "2021-01-01T00:00:00Z",
        "source": "test-fixture",
        "buckets": [
            _bucket("2021-01-01T00:00:00Z", "2021-02-01T00:00:00Z", ["BTCUSDT", "ETHUSDT"]),
            _bucket("2021-02-01T00:00:00Z", "2021-03-01T00:00:00Z", ["BTCUSDT", "SOLUSDT"]),
        ],
    }


class _Sandbox(unittest.TestCase):
    """把 universe 指向临时 schedule，并在收尾恢复配置。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uni_test_")
        self.path = os.path.join(self.tmp, "universe_schedule.json")
        self._p = []
        for attr, val in (("UNIVERSE_MODE", "FIXED"),
                          ("UNIVERSE_FIXED", ["BTCUSDT"]),
                          ("UNIVERSE_SCHEDULE", self.path)):
            self._p.append(mock.patch.object(config, attr, val))
        # D-157：生产 agent.env 设 SEARCH_HISTORY_WEIGHT_MODE=on；本契约测试锁的是轮转本身，须隔离。
        self._p.append(mock.patch.dict(os.environ, {"SEARCH_HISTORY_WEIGHT_MODE": "off"}))
        # 生产 state/relax_ladder 处于 level>0 时 effective(universe_n/universe_cycle_budget)
        # 会偏离 config 基线（实测生产目录 test_18/21/22/25 失败）；指向不存在的临时状态 ⇒ level=0。
        self._p.append(mock.patch.dict(os.environ, {
            "RELAX_STATE_PATH": os.path.join(self.tmp, "relax_state_absent.json")}))
        for p in self._p:
            p.start()
        universe.reload()
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        for p in self._p:
            p.stop()
        universe.reload()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_sched(self, obj):
        with open(self.path, "w", encoding="utf-8") as f:
            if isinstance(obj, str):
                f.write(obj)
            else:
                json.dump(obj, f)
        universe.reload()


# ==================================================================== A 行为保持

class TestFixedModePreservesCurrentBehaviour(_Sandbox):

    def test_01_fixed_mode_is_current_behaviour(self):
        """放开前就是单标的 BTCUSDT；FIXED 模式必须逐项等价。"""
        self.assertEqual(universe.mode(), "FIXED")
        self.assertEqual(universe.active_symbols(), ["BTCUSDT"])
        self.assertEqual(universe.legal_symbols(), ["BTCUSDT"])
        self.assertEqual(universe.primary_symbol(), "BTCUSDT")
        d = universe.describe()
        self.assertEqual(d["mode"], "FIXED")
        self.assertEqual(d["n"], 1)
        self.assertIsNone(d["schedule"])

    def test_02_fixed_mode_ignores_schedule_entirely(self):
        """FIXED 模式不得读取 schedule —— 否则一个损坏的排程文件能弄死未启用 PIT 的系统。"""
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{ this is not json")
        universe.reload()
        self.assertEqual(universe.active_symbols(), ["BTCUSDT"])
        self.assertFalse(os.path.exists(self.path + ".nope"))

    def test_03_empty_universe_raises_and_never_falls_back_to_btc(self):
        """★关键：宇宙为空必须抛错，**不得**用 BTCUSDT 兜底。

        兜底会把"配置坏了"伪装成"正常运行的单标的系统"，正是本仓反复出现的
        静默腐烂病。反控：断言它不是返回 ['BTCUSDT']。
        """
        with mock.patch.object(config, "UNIVERSE_FIXED", []):
            self.assertEqual(universe.active_symbols(), [])
            self.assertEqual(universe.legal_symbols(), [])
            with self.assertRaises(universe.UniverseError):
                universe.primary_symbol()
            with self.assertRaises(universe.UniverseError):
                universe.expand({"template": "sma_cross"})

    def test_04_expand_yields_one_spec_per_symbol_without_mutating_input(self):
        src = {"template": "sma_cross", "tf": "15m"}
        out = universe.expand(src)
        self.assertEqual(out, [{"template": "sma_cross", "tf": "15m", "symbol": "BTCUSDT"}])
        self.assertNotIn("symbol", src, "expand() 不得修改入参 spec")

    def test_05_expand_first_element_equals_primary_symbol(self):
        """调用点常用 [0] 取默认，必须与 primary_symbol() 一致（放开后也不许错位）。"""
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"):
            self.write_sched(_two_bucket_sched())
            syms = universe.active_symbols("2021-01-15T00:00:00Z")
            self.assertEqual(syms, ["BTCUSDT", "ETHUSDT"])
            self.assertEqual(universe.expand({"t": 1}, at="2021-01-15T00:00:00Z")[0]["symbol"],
                             universe.primary_symbol("2021-01-15T00:00:00Z"))

    def test_06_retarget_rejects_non_dict(self):
        with self.assertRaises(universe.UniverseError):
            universe.retarget(["not", "a", "dict"], "BTCUSDT")

    def test_07_symbols_are_normalised(self):
        """大小写/空白差异不得造成"同一个标的两个 key"。"""
        self.assertEqual(universe.retarget({}, " btcusdt ")["symbol"], "BTCUSDT")
        with mock.patch.object(config, "UNIVERSE_FIXED", [" btcusdt ", "ETHUSDT", "ethusdt"]):
            self.assertEqual(universe.fixed_list(), ["BTCUSDT", "ETHUSDT"])


# ==================================================================== B PIT 判据

class TestPitBucketsAndLookahead(_Sandbox):

    def setUp(self):
        super().setUp()
        # ★必须先切成 PIT：active_symbols/legal_symbols 是**按模式分派**的，
        #   FIXED 下它们正确返回 UNIVERSE_FIXED 而完全不读排程。
        #   （本行是首轮测试失败暴露出来的 —— 那次失败反证了模式门有效。）
        self._pmode = mock.patch.object(config, "UNIVERSE_MODE", "PIT")
        self._pmode.start()
        self.addCleanup(self._pmode.stop)
        self.write_sched(_two_bucket_sched())

    def test_10_bucket_boundaries(self):
        """t0 含、t1 不含；跨桶必须在边界上精确切换。"""
        s = universe.load_schedule()
        self.assertEqual(universe.bucket_at("2021-01-01T00:00:00Z", s)["symbols"],
                         ["BTCUSDT", "ETHUSDT"])
        self.assertEqual(universe.bucket_at("2021-01-31T23:59:59Z", s)["symbols"],
                         ["BTCUSDT", "ETHUSDT"])
        self.assertEqual(universe.bucket_at("2021-02-01T00:00:00Z", s)["symbols"],
                         ["BTCUSDT", "SOLUSDT"])
        self.assertEqual(universe.bucket_at("2021-02-28T12:00:00Z", s)["symbols"],
                         ["BTCUSDT", "SOLUSDT"])

    def test_11_out_of_range_raises(self):
        """早于首桶、晚于末桶（排程过期）都必须抛错。"""
        with self.assertRaises(universe.UniverseError):
            universe.bucket_at("2020-12-31T23:59:59Z")
        with self.assertRaises(universe.UniverseError):
            universe.bucket_at("2021-03-01T00:00:00Z")

    def test_12_legal_is_union_active_is_pointintime(self):
        """准入问"是否曾属宇宙"，搜索问"此刻搜哪些" —— 混用会误杀历史桶标的。"""
        self.assertEqual(universe.legal_symbols(), ["BTCUSDT", "ETHUSDT", "SOLUSDT"])
        self.assertEqual(universe.active_symbols("2021-01-15T00:00:00Z"),
                         ["BTCUSDT", "ETHUSDT"])
        self.assertNotIn("SOLUSDT", universe.active_symbols("2021-01-15T00:00:00Z"))
        self.assertIn("SOLUSDT", universe.legal_symbols())

    def test_13_missing_schedule_raises_loudly_not_silently(self):
        """★★核心反控：PIT 模式 + 无 schedule ⇒ 必须抛错。

        绝不允许静默退回 ["BTCUSDT"]：那会让搜索空间悄悄塌缩回单标的而外表正常。
        反控断言两件事：① 抛 UniverseError；② 任何接口都不返回单标的列表。
        """
        os.remove(self.path)
        universe.reload()
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"):
            with self.assertRaises(universe.UniverseError):
                universe.active_symbols()
            with self.assertRaises(universe.UniverseError):
                universe.legal_symbols()
            with self.assertRaises(universe.UniverseError):
                universe.describe()

    def test_14_corrupt_schedule_raises(self):
        self.write_sched("{ not json at all")
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"):
            with self.assertRaises(universe.UniverseError):
                universe.load_schedule(force=True)

    def test_15_lookahead_schedule_is_rejected_positive_and_negative_control(self):
        """★★前视探针的正/反双控。

        反控（必须失败）：as_of 晚于 t0 ⇒ 排名用到了该桶生效之后的数据 ⇒ 抛错。
        正控（必须通过）：同一 schedule 仅把 as_of 收敛到 t0 ⇒ 必须通过。
        若正控也失败，说明探针在拒绝一切 schedule，不是有效探针。
        """
        bad = _two_bucket_sched()
        bad["buckets"][0]["as_of"] = "2021-01-20T00:00:00Z"   # t0=01-01，as_of 在其后
        with self.assertRaises(universe.UniverseError) as cm:
            universe.validate_schedule(bad)
        self.assertIn("前视违规", str(cm.exception))

        good = _two_bucket_sched()
        good["buckets"][0]["as_of"] = "2021-01-01T00:00:00Z"  # == t0，合法
        universe.validate_schedule(good)                       # 正控：不得抛错

        # 边界：as_of 恰等于 t0 合法；晚一秒非法
        edge = _two_bucket_sched()
        edge["buckets"][0]["as_of"] = "2021-01-01T00:00:01Z"
        with self.assertRaises(universe.UniverseError):
            universe.validate_schedule(edge)

    def test_16_structural_violations_rejected(self):
        cases = {
            "重叠桶": {"buckets": [_bucket("2021-01-01T00:00:00Z", "2021-02-15T00:00:00Z", ["BTCUSDT"]),
                                   _bucket("2021-02-01T00:00:00Z", "2021-03-01T00:00:00Z", ["ETHUSDT"])]},
            "空 symbols": {"buckets": [_bucket("2021-01-01T00:00:00Z", "2021-02-01T00:00:00Z", [])]},
            "t1 <= t0": {"buckets": [_bucket("2021-02-01T00:00:00Z", "2021-01-01T00:00:00Z", ["BTCUSDT"])]},
            "无 buckets": {"buckets": []},
            "缺 as_of": {"buckets": [{"t0": "2021-01-01T00:00:00Z", "t1": "2021-02-01T00:00:00Z",
                                      "symbols": ["BTCUSDT"]}]},
            "时间戳不可解析": {"buckets": [_bucket("not-a-date", "2021-02-01T00:00:00Z", ["BTCUSDT"])]},
        }
        for name, obj in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(universe.UniverseError):
                    universe.validate_schedule(obj)

    def test_17_unparseable_timestamp_surfaces_as_universe_error(self):
        """时间戳类型错误必须收敛成 UniverseError（而不是 ValueError/TypeError 逃逸）。"""
        with self.assertRaises(universe.UniverseError):
            universe.parse_ts("")
        with self.assertRaises(universe.UniverseError):
            universe.parse_ts("2021-13-45T99:99:99Z")

    def test_18_describe_reports_pit_provenance(self):
        """审计快照必须带来源与桶数，供报告引用。"""
        with mock.patch.object(config, "UNIVERSE_MODE", "PIT"):
            d = universe.describe("2021-01-15T00:00:00Z")
        self.assertEqual(d["mode"], "PIT")
        self.assertEqual(d["n"], 2)
        self.assertEqual(d["buckets"], 2)
        self.assertEqual(d["source"], "test-fixture")
        self.assertEqual(d["n_target"], 10)


# ============================================================ C 每轮预算与轮转

class TestCycleBudget(_Sandbox):
    """成本护栏（实测依据：单标的单轮 531~606s，UPTIME_LIMIT_MIN=110min）。"""

    FOUR = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]

    def _set(self, syms, budget=None):
        with mock.patch.object(config, "UNIVERSE_FIXED", list(syms)):
            if budget is not None:
                with mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", budget):
                    return universe.select_for_cycle
            return universe.select_for_cycle

    def test_20_default_budget_returns_whole_universe(self):
        """budget=0（默认）⇒ 每轮全量 ⇒ 与放开前行为一致。"""
        with mock.patch.object(config, "UNIVERSE_FIXED", self.FOUR), \
                mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", 0):
            self.assertEqual(universe.n_cycle_budget(), 0)
            for c in (0, 1, 7, 1908):
                self.assertEqual(universe.select_for_cycle(c), self.FOUR)

    def test_21_rotation_covers_whole_universe_within_ceil_cycles(self):
        """反控核心：budget<n 时必须靠轮转覆盖全部，不能永远只搜前几个。"""
        n, b = 4, 2
        with mock.patch.object(config, "UNIVERSE_FIXED", self.FOUR), \
                mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", b):
            seen = set()
            for c in range(0, -(-n // b)):
                got = universe.select_for_cycle(c)
                self.assertEqual(len(got), b, "每轮子集大小必须恰为预算")
                self.assertEqual(len(set(got)), b, "同一轮内不得重复标的")
                seen.update(got)
            self.assertEqual(seen, set(self.FOUR), "连续 ceil(n/b) 轮必须覆盖全部标的")

    def test_22_rotation_is_balanced(self):
        """长期轮转均衡：各标的被选中次数之差 ≤1（否则某些标的永远得不到搜索预算）。"""
        n, b, cycles = 5, 2, 20
        syms = self.FOUR + ["NEARUSDT"]
        with mock.patch.object(config, "UNIVERSE_FIXED", syms), \
                mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", b):
            cnt = {s: 0 for s in syms}
            for c in range(cycles):
                for s in universe.select_for_cycle(c):
                    cnt[s] += 1
            self.assertEqual(sum(cnt.values()), cycles * b)
            self.assertLessEqual(max(cnt.values()) - min(cnt.values()), 1, f"轮转不均: {cnt}")

    def test_23_rotation_is_deterministic(self):
        """同一 cycle 必须永远给同一子集（可复现、可回放、可对账）。"""
        with mock.patch.object(config, "UNIVERSE_FIXED", self.FOUR), \
                mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", 1):
            self.assertEqual(universe.select_for_cycle(1910), universe.select_for_cycle(1910))
            self.assertNotEqual(universe.select_for_cycle(0), universe.select_for_cycle(1))

    def test_24_budget_is_clamped_to_universe_size(self):
        with mock.patch.object(config, "UNIVERSE_FIXED", self.FOUR), \
                mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", 99):
            self.assertEqual(len(universe.select_for_cycle(0)), 4)

    def test_25_cycle_lead_is_not_the_stable_default(self):
        """`select_for_cycle(c)[0]`（随轮转）与 `primary_symbol()`（稳定）**不可互换**。

        前者的用途是"本轮搜谁"，后者的用途是 `spec.get("symbol", X)` 的兜底 ——
        兜底若是轮转值，同一条历史 spec 在不同轮次会解析出不同标的，不可复现。
        """
        with mock.patch.object(config, "UNIVERSE_FIXED", self.FOUR), \
                mock.patch.object(config, "UNIVERSE_CYCLE_BUDGET", 1):
            leads = {universe.select_for_cycle(c)[0] for c in range(4)}
            self.assertEqual(leads, set(self.FOUR), "budget=1 时轮转必须让每个标的都当过一次首选")
            self.assertEqual(universe.primary_symbol(), "BTCUSDT", "稳定兜底不得随轮次漂移")

    def test_26_empty_universe_raises(self):
        with mock.patch.object(config, "UNIVERSE_FIXED", []):
            with self.assertRaises(universe.UniverseError):
                universe.select_for_cycle(0)


if __name__ == "__main__":
    unittest.main()
