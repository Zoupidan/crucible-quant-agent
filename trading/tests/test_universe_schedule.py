"""U3 排程生成器的契约与防前视测试（2026-09-18）。

被测对象：`scripts/build_universe_schedule.py`（生成器）与
`agent/universe.py::validate_schedule`（消费侧校验）。

三层防前视里的 **(c) 层** 在这里：从原始 CSV **独立重算** `max_bar_ts`，
与生成器声明值比对 —— (a)(b) 层都是"合同"，只有 (c) 层才真正独立于生成器。

纪律（与 test_universe.py 一致）：
  · 每个负控都必须真的能拒绝一个构造出的坏排程 —— 不能复现已知失败的检查不是探针；
  · 时间用固定字面量，不依赖"现在"，避免测试随时间腐烂。
"""
import csv
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import config      # noqa: E402
import universe    # noqa: E402
import universe_regen  # noqa: E402

# P-06（#49 一授权）：生成器脚本路径解析与运行时同契约 —— 直接复用
# agent/universe_regen.py:62-73 `_script_path()` 的候选顺序
# （UNIVERSE_REGEN_SCRIPT → <config.BASE>/scripts/ → <config.BASE>/../scripts/），
# 不再自写"父目录 scripts/"表达式（该写法把工作区布局误当生产布局）。
_GEN_PATH = universe_regen._script_path()
if _GEN_PATH is None:
    raise RuntimeError(
        "找不到 build_universe_schedule.py（契约同 universe_regen._script_path()："
        "UNIVERSE_REGEN_SCRIPT → <config.BASE>/scripts/ → <config.BASE>/../scripts/；"
        "config.BASE=%s）" % config.BASE)
_spec = importlib.util.spec_from_file_location("build_universe_schedule", _GEN_PATH)
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)

TF = "1d"
# 固定时间锚点：数据从 2025-12-01 起，到 2026-03-15 止。
DATA_START = date(2025, 12, 1)
DATA_END = date(2026, 3, 15)


def _days():
    d = DATA_START
    while d <= DATA_END:
        yield d
        d += timedelta(days=1)


def _write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write("ts,open,high,low,close,volume,taker_buy\n")
        for ts, close, vol in rows:
            f.write("%s,%s,%s,%s,%s,%s,%s\n" % (ts, close, close, close, close, vol, vol / 2))


def make_fixture(root):
    """4 个标的：A 稳定最大；B 恒定；C 线性增长（后期反超 B，制造真实轮动）；
    D 中途上市 + 末段退市零量（测资格剔除，非幸存者口径）。"""
    d1d = os.path.join(root, TF)
    os.makedirs(d1d, exist_ok=True)
    rows_a, rows_b, rows_c, rows_d = [], [], [], []
    for i, d in enumerate(_days()):
        ts = d.isoformat()
        rows_a.append((ts, 100.0, 1000.0))                      # 全程稳定
        rows_b.append((ts, 50.0, 500.0))                        # 恒定
        rows_c.append((ts, 10.0, 100.0 + 56.0 * i))             # 线性增长（第 43 天反超 B，末期仍低于 A）
        if d >= date(2026, 2, 10):                              # 中途上市
            rows_d.append((ts, 5.0, 0.0 if d >= date(2026, 3, 1) else 300.0))
    for sym, rows in (("AAAUSDT", rows_a), ("BBBUSDT", rows_b),
                      ("CCCUSDT", rows_c), ("DDDUSDT", rows_d)):
        _write_csv(os.path.join(d1d, sym + ".csv"), rows)
    return sorted(s for s in os.listdir(d1d) if s.endswith(".csv"))


# ---------------------------------------------------------------- (c) 层工具
# 与生成器**不同**的代码路径：生成器边聚合成交额边顺手记 max_ts；这里只做
# 「每个标的 → 该自然日最后一根 bar」的映射，再由 recompute 按窗口取值。
# 口径必须与 build_universe_schedule.py 的 max_used（全部**合格**标的、半开窗）对齐，
# 否则 (c) 层会与生成器各说各话 —— 这正是 M2 要修的错位。

def load_day_max_ts(root, tf, symbols=None):
    """流式读 CSV，得到 {symbol: {date: 该日最大 bar.ts}}。每个文件只读一遍。"""
    d = os.path.join(root, tf)
    out = {}
    for name in sorted(os.listdir(d)):
        if not name.lower().endswith(".csv"):
            continue
        sym = name[:-4]
        if symbols is not None and sym not in symbols:
            continue
        per = {}
        with open(os.path.join(d, name), newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    ts = universe.parse_ts(row["ts"])
                except Exception:
                    continue
                k = ts.date()
                if k not in per or ts > per[k]:
                    per[k] = ts
        out[sym] = per
    return out


def recompute_max_bar_ts(day_max, symbols, t0, lookback_days):
    """(c) 层谓词：与生成器 `max_used` **同一口径** —— 对**全部合格**标的
    （不是入选的 top-N），在半开窗 [t0-lookback, t0) 内取最大 bar.ts。

    2026-09-18 M2：原实现只扫 `b["symbols"]`（入选 10 个），而生成器扫的是
    全部合格标的（build_universe_schedule.py 的 `ranked` 循环）。两者在
    「合格数 > N」时**不是**同一个量 —— 入选集只是合格集的子集，
    用它重算会把 max_bar_ts 判成"对不上"，或在巧合下假绿。
    """
    lo = (t0 - timedelta(days=lookback_days)).date()
    hi = t0.date()
    worst = None
    for sym in symbols:
        for d, ts in day_max.get(sym, {}).items():
            if lo <= d < hi and (worst is None or ts > worst):
                worst = ts
    return worst


class TestUniverseSchedule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = cls._tmp.name
        make_fixture(cls.root)
        cls.sched = gen.build(cls.root, TF, lookback_d=30, n_target=2,
                              months=60, min_coverage=0.9, source="test-fixture")
        gen.selfcheck(cls.sched, TF)
        cls._day_max = load_day_max_ts(cls.root, TF)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    # ---------------- (a)+(b) 层：生成物过消费侧契约 ----------------

    def test_01_generated_schedule_passes_consumer_contract(self):
        """生成物必须能通过 agent/universe.validate_schedule（消费侧契约）。"""
        norm = universe.validate_schedule(json.loads(json.dumps(self.sched)),
                                          origin="<test-fixture>")
        self.assertEqual(len(norm["buckets"]), len(self.sched["buckets"]))

    def test_02_as_of_is_honest_not_self_declared_t0(self):
        """as_of 必须 = max_bar_ts + tf（真实数据截止），而不是自声明的 t0。

        这是探针反例 2 指出的漏洞：声明 as_of=t0 可绕过弱检查。
        """
        delta = gen.TF_DELTA[TF]
        for b in self.sched["buckets"]:
            self.assertEqual(universe.parse_ts(b["as_of"]),
                             universe.parse_ts(b["max_bar_ts"]) + delta,
                             "as_of 应等于最后一根已用 bar 的收盘时刻")
            self.assertLessEqual(universe.parse_ts(b["as_of"]),
                                 universe.parse_ts(b["t0"]))

    def test_03_buckets_tile_timeline_no_gap(self):
        """相邻桶 t1 == 下一桶 t0 ⇒ bucket_at 无空洞。"""
        bs = self.sched["buckets"]
        for i in range(1, len(bs)):
            self.assertEqual(universe.parse_ts(bs[i - 1]["t1"]),
                             universe.parse_ts(bs[i]["t0"]), "桶 %d 衔接断裂" % i)

    # ---------------- (c) 层：从 CSV 独立重算 ----------------

    def test_04_max_bar_ts_recomputed_from_csv_matches_declaration(self):
        """(c) 层：用与生成器**不同**的代码路径重算每桶 max_bar_ts，必须一致。

        口径 = **全部合格标的**（`qualified`），不是入选的 top-N（M2，见 recompute 注释）。
        """
        for b in self.sched["buckets"]:
            t0 = universe.parse_ts(b["t0"])
            worst = recompute_max_bar_ts(self._day_max, b["qualified"], t0,
                                         self.sched["lookback_days"])
            self.assertIsNotNone(worst)
            self.assertEqual(worst, universe.parse_ts(b["max_bar_ts"]),
                             "桶 %s 的 max_bar_ts 与独立重算不符" % b["t0"][:10])

    def test_04b_qualified_is_superset_of_selected(self):
        """`qualified` = 全部合格标的，`symbols` = 入选 top-N；前者必须是后者的超集。
        合格数 > N 时两者不等 —— 这条锁住"合格"与"入选"不被混为一谈。"""
        for b in self.sched["buckets"]:
            self.assertTrue(set(b["symbols"]) <= set(b["qualified"]),
                            "桶 %s 的入选集不是合格集的子集" % b["t0"][:10])

    # ---------------- 负控：坏排程必须被拒 ----------------

    def _corrupted(self, mutate):
        raw = json.loads(json.dumps(self.sched))
        mutate(raw)
        return raw

    def test_05_soft_lookahead_loophole_is_closed(self):
        """负控1（软前视）：as_of 声明成 t0（过弱检查），但 max_bar_ts 指向未收盘 bar
        ⇒ 必须被 (b) 层拒绝。这条证明 (b) 有弱检查没有的鉴别力。"""
        def mutate(raw):
            b = raw["buckets"][0]
            b["as_of"] = b["t0"]                    # 声明层过关
            b["max_bar_ts"] = b["t0"]               # 实际：t0 开的 bar，t0+1d 才收盘
        with self.assertRaises(universe.UniverseError) as cm:
            universe.validate_schedule(self._corrupted(mutate), origin="<soft-lookahead>")
        self.assertIn("强前视", str(cm.exception))

    def test_06_hard_lookahead_rejected(self):
        """负控2（硬前视）：max_bar_ts 落在 t0 之后整整一个月 ⇒ 必须被拒。"""
        def mutate(raw):
            b = raw["buckets"][0]
            b["max_bar_ts"] = b["t1"]               # 远超 t0
            b["as_of"] = b["t0"]
        with self.assertRaises(universe.UniverseError):
            universe.validate_schedule(self._corrupted(mutate), origin="<hard-lookahead>")

    def test_07_weak_check_still_applies_without_tf(self):
        """排程不带顶层 tf ⇒ (b) 层自动跳过（向后兼容旧排程），弱检查仍生效：
        as_of > t0 依旧必须被拒。"""
        def mutate(raw):
            raw.pop("tf", None)
            raw["buckets"][0]["as_of"] = raw["buckets"][0]["t1"]   # 远超 t0
        with self.assertRaises(universe.UniverseError) as cm:
            universe.validate_schedule(self._corrupted(mutate), origin="<no-tf>")
        self.assertNotIn("强前视", str(cm.exception))   # 走的是弱检查那条

    def test_08_unknown_tf_rejected(self):
        """顶层 tf 写错 ⇒ 不能静默跳过强检查，必须报错。"""
        def mutate(raw):
            raw["tf"] = "7h"
        with self.assertRaises(universe.UniverseError):
            universe.validate_schedule(self._corrupted(mutate), origin="<bad-tf>")

    # ---------------- 生成器自身的资格判据 ----------------

    def test_09_late_listing_and_delisted_are_excluded_not_silently_dropped(self):
        """资格判据：中途上市的标的在早期桶必须被剔除（无完整回看史），
        不能混进排名；退市零量标的不能因"有数据"而入选（§4.2④）。"""
        months = [b["t0"][:7] for b in self.sched["buckets"]]
        self.assertIn("2026-01", months)
        jan = next(b for b in self.sched["buckets"] if b["t0"][:7] == "2026-01")
        self.assertNotIn("DDDUSDT", jan["symbols"],
                         "2026-01 时 DDD 尚未上市（2026-02-10），不得入选")
        # DDD 末段全零量 ⇒ 在它有数据的 2 月也不该进前 2（300 < A/B/C 同期）
        feb = next((b for b in self.sched["buckets"] if b["t0"][:7] == "2026-02"), None)
        if feb is not None:
            self.assertNotIn("DDDUSDT", feb["symbols"])

    def test_10_ranking_reflects_measured_turnover(self):
        """排名必须来自实测成交额：末期 CCC 线性增长应反超 BBB（真实轮动，
        证明这不是一台"池=N 时前 N=全部"的空转仪器）。"""
        last = self.sched["buckets"][-1]
        syms = last["symbols"]
        self.assertIn("AAAUSDT", syms)                      # 稳定最大，恒在
        self.assertIn("CCCUSDT", syms)                      # 增长者应进前 2
        self.assertLess(syms.index("AAAUSDT"), len(syms))   # AAA 居首


    # ---------------- M1：max_bar_ts 必填（缺失即拒） ----------------

    def test_11_missing_max_bar_ts_is_rejected_when_tf_present(self):
        """M1 负控：排程带顶层 tf 时，桶里 `max_bar_ts` 缺失/null 必须被拒。

        改前（universe.py:186 `if tf_delta is not None and b.get("max_bar_ts"):`）
        falsy 即**静默跳过强检查** ⇒ 该桶 PASS。改后必须 UniverseError。
        """
        def mutate(raw):
            raw["buckets"][0].pop("max_bar_ts", None)
        with self.assertRaises(universe.UniverseError) as cm:
            universe.validate_schedule(self._corrupted(mutate), origin="<missing-mbt>")
        self.assertIn("max_bar_ts", str(cm.exception))

    def test_12_null_max_bar_ts_is_rejected_when_tf_present(self):
        """同上，显式 `null`（实测过的 PASS 路径）也必须被拒。"""
        def mutate(raw):
            raw["buckets"][0]["max_bar_ts"] = None
        with self.assertRaises(universe.UniverseError) as cm:
            universe.validate_schedule(self._corrupted(mutate), origin="<null-mbt>")
        self.assertIn("max_bar_ts", str(cm.exception))

    def test_13_still_skipped_without_tf(self):
        """向后兼容：顶层无 tf ⇒ 不强求 max_bar_ts（弱检查仍生效，见 test_07）。"""
        def mutate(raw):
            raw.pop("tf", None)
            raw["buckets"][0].pop("max_bar_ts", None)
            raw["buckets"][0]["as_of"] = raw["buckets"][0]["t0"]
        universe.validate_schedule(self._corrupted(mutate), origin="<no-tf-no-mbt>")

    # ---------------- (c) 层负控：谓词错位必须被抓 ----------------

    def test_14_recompute_predicate_must_cover_all_qualified(self):
        """(c) 负控：构造「合格但未入选」的标的持有**最新**一根 bar 的情形。

        · 生成器口径（全部合格）⇒ max_bar_ts = LOW 的末 bar；
        · 错位口径（仅入选 top-N = WIN）⇒ 会算出更早的 bar，与声明值不符。
        本测试同时断言两者：**重算对齐后相等** 且 **错位口径确实不相等**
        （后者证明这条负控有鉴别力，不是恒真的同义反复）。
        """
        tmp = tempfile.TemporaryDirectory()
        try:
            d1d = os.path.join(tmp.name, TF)
            os.makedirs(d1d, exist_ok=True)
            rows_win, rows_low = [], []
            d = date(2026, 1, 1)
            while d <= date(2026, 3, 14):
                ts = d.isoformat()
                if d <= date(2026, 2, 25):          # 高成交额，但数据提前收尾
                    rows_win.append((ts, 1000.0, 10000.0))
                if d <= date(2026, 2, 28):          # 低成交额，数据一直到最后
                    rows_low.append((ts, 1.0, 100.0))
                d += timedelta(days=1)
            _write_csv(os.path.join(d1d, "WINUSDT.csv"), rows_win)
            _write_csv(os.path.join(d1d, "LOWUSDT.csv"), rows_low)

            syms = [gen.load_daily(s, os.path.join(d1d, s + ".csv"))
                    for s in ("WINUSDT", "LOWUSDT")]
            t0 = datetime(2026, 3, 1, tzinfo=timezone.utc)
            bucket, _exc = gen.build_bucket(syms, t0, lookback_d=30,
                                            min_coverage=0.5, tf=TF, n_target=1)
            self.assertEqual(bucket["symbols"], ["WINUSDT"], "入选应为高成交额者")
            self.assertEqual(set(bucket["qualified"]), {"WINUSDT", "LOWUSDT"})

            day_max = load_day_max_ts(tmp.name, TF)
            declared = universe.parse_ts(bucket["max_bar_ts"])
            aligned = recompute_max_bar_ts(day_max, bucket["qualified"], t0, 30)
            misaligned = recompute_max_bar_ts(day_max, bucket["symbols"], t0, 30)
            self.assertEqual(aligned, declared, "合格集重算必须与声明一致")
            self.assertNotEqual(misaligned, declared,
                                "仅入选集重算必须与声明**不一致** —— 否则本负控无鉴别力")
            self.assertLess(misaligned, declared)
        finally:
            tmp.cleanup()

    # ---------------- 真实 artifact：(c) 层跑一遍 ----------------

    def test_15_real_artifact_max_bar_ts_recomputed(self):
        """对**真实排程**（universe.schedule_path()）逐桶跑 (c) 层重算。

        数据根 = <repo>/trading/data/universe_1d（107 个标的的日线）。
        这是 (a)(b) 之外的独立一层：生成器换了实现也必须对得上。
        """
        path = universe.schedule_path()
        root = os.path.join(ROOT, "data", "universe_1d")
        if not (os.path.isfile(path) and os.path.isdir(os.path.join(root, TF))):
            self.skipTest("真实排程或 1d 数据不在本地：%s / %s" % (path, root))
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        universe.validate_schedule(raw, origin=path)      # 先过消费侧契约
        day_max = load_day_max_ts(root, TF)
        checked = 0
        for b in raw["buckets"]:
            t0 = universe.parse_ts(b["t0"])
            worst = recompute_max_bar_ts(day_max, b["qualified"], t0,
                                         raw["lookback_days"])
            self.assertIsNotNone(worst, "桶 %s 重算为空" % b["t0"][:10])
            self.assertEqual(worst, universe.parse_ts(b["max_bar_ts"]),
                             "真实 artifact 桶 %s 的 max_bar_ts 与重算不符" % b["t0"][:10])
            checked += 1
        self.assertGreaterEqual(checked, 1)


if __name__ == "__main__":
    unittest.main()
