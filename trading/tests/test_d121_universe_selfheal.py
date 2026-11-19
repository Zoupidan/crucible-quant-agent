"""D-121：宇宙自愈链缺的那一半 —— 数据刷新 + 结构性覆盖空洞（2026-10-01）。

## 事故（本文件要钉住的性质）

生产引擎自 2026-10-01T00:00Z 起**产不出任何候选**，且**自愈路径结构上不可能成功**：

1. `scripts/build_universe_schedule.py` 是 `data/universe_1d/1d/*.csv` 的纯函数消费方，
   全仓**没有任何代码写这份数据**（`manifest.generated_at=2026-09-18T08:35:53`，
   107 个 CSV 的末 bar 全是 `2026-09-18`）⇒ 每个 cycle 重算出同一个末桶；
2. 末桶 `t1 = next_month(t0)`，而 `t0` 只取到**数据末月** ⇒ 覆盖范围恒止于
   「数据末月的下一个月 1 日 00:00Z」⇒ **只刷数据也不够**，当天照样过不了墙。

⇒ 两个缺陷必须**同时**修（`test_08` / `test_09` 是这一对的双向对照：
只做其中一个，另一个必红）。任何一个单独修都救不了今天。

## 判据纪律

- 每个负控必须能复现**已知失败**（不能复现已知失败的检查不是探针）。
- 时间用**固定字面量**，不依赖「现在」。
- 取数**全程注入假 fetcher**，不碰网络、不碰生产数据目录。
- 修法要钉的是**性质**（`bucket_at(now)` 有桶可取），不是**实现形状**。
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
if AGENT not in sys.path:
    sys.path.insert(0, AGENT)

import config      # noqa: E402
import universe    # noqa: E402
import universe_regen  # noqa: E402

# P-06 纪律：脚本路径解析复用运行时的同一实现，不自写布局表达式。
_REFRESH_PATH = universe_regen._refresh_script_path()
if _REFRESH_PATH is None:
    raise RuntimeError(
        "找不到 universe_1d_refresh.py（契约同 universe_regen._refresh_script_path()）")
_spec = importlib.util.spec_from_file_location("universe_1d_refresh", _REFRESH_PATH)
ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ref)

_GEN_PATH = universe_regen._script_path()
_spec2 = importlib.util.spec_from_file_location("build_universe_schedule", _GEN_PATH)
gen = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(gen)

UTC = timezone.utc
DAY_MS = 86_400_000
HEADER = "ts,open,high,low,close,volume,taker_buy"


def _ms(datestr):
    return int(datetime.strptime(datestr, "%Y-%m-%d")
               .replace(tzinfo=UTC).timestamp() * 1000)


def _iso(ms):
    return datetime.fromtimestamp(ms / 1000.0, tz=UTC).strftime("%Y-%m-%d")


def _bar(datestr, close=1.0, vol=1000.0, tb=None):
    """一根 bar，字段序同 Binance /fapi/v1/klines。"""
    o = int(round(close))
    return [_ms(datestr), str(close), str(close * 1.1), str(close * 0.9), str(close),
            str(vol), _ms(datestr) + DAY_MS - 1, str(close * vol), 7,
            str(vol / 2.0 if tb is None else tb), str(close * vol / 2.0), "0"]


class _Resp(object):
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _opener(bars_by_sym, calls=None, raise_418=()):
    def opener(req, timeout=None):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(req.full_url).query)
        sym = q["symbol"][0]
        start = int(q["startTime"][0])
        if calls is not None:
            calls.append((sym, start))
        if sym in raise_418:
            raise urllib.error.HTTPError(req.full_url, 418, "IP auto-banned",
                                         {}, None)
        got = [b for b in bars_by_sym.get(sym, []) if b[0] >= start]
        return _Resp(got[:1500])
    return opener


def _write_csv(path, rows):
    """rows = [(date, close, volume), ...]"""
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write(HEADER + "\n")
        for d, c, v in rows:
            f.write("%s,%s,%s,%s,%s,%s,%s\n"
                    % (d, c, c, c, c, v, v / 2.0))


def _read_csv(path):
    with open(path, encoding="utf-8") as f:
        f.readline()
        return [ln.strip() for ln in f if ln.strip()]


def _daily(start, end, close=1.0, vol=1000.0):
    out, d = [], start
    while d <= end:
        out.append((d.isoformat(), close, vol))
        d += timedelta(days=1)
    return out


# =====================================================================
# A. 刷新器本身
# =====================================================================

class TestRefreshUpsert(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "universe_1d")
        os.makedirs(os.path.join(self.root, "1d"))
        self.d1 = os.path.join(self.root, "1d")

    def tearDown(self):
        self.tmp.cleanup()

    def _seed(self, name, rows):
        p = os.path.join(self.d1, name)
        _write_csv(p, rows)
        return p

    def test_01_replaces_unclosed_tail_and_appends(self):
        """★核心性质：**从最后一根 bar 起重取并覆盖**（含未收盘的半截快照）。

        事故数据集里 `2026-09-18` 那根就是没收盘就落盘的（`manifest.generated_at`
        08:35Z < 该 bar 收盘 09-19T00:00Z，量只有邻日的 1/3）。只往后追加新日期
        的话，这份 3 倍低估的 turnover 会**永久留在**排名输入里。
        """
        p = self._seed("AAAUSDT.csv", _daily(date(2026, 9, 14), date(2026, 9, 18)))
        before = _read_csv(p)
        true_tail = _bar("2026-09-18", close=2.0, vol=9_000_000_000)   # 收盘后的真值
        newer = [_bar(_iso(_ms("2026-09-19") + i * DAY_MS), close=2.0, vol=1000)
                 for i in range(3)]
        info = ref.refresh_symbol(p, _ms("2026-09-22"), opener=_opener(
            {"AAAUSDT": [true_tail] + newer}))
        after = _read_csv(p)

        self.assertEqual(info["replaced"], 1, "09-18 应被判为替换（值变了）")
        self.assertEqual(info["appended"], 3)
        self.assertIn("2026-09-18,2.0,2.2,1.8,2.0,9000000000,4500000000.0", after)
        # 历史行必须**逐字保留**（不在重取范围里的日期不许被重写）
        self.assertEqual(after[:4], before[:4],
                         "09-14~09-17 的历史行必须逐字不变")

    def test_02_drops_unclosed_bar(self):
        """当日未收盘的 bar 一律不落库（否则又是一份半截快照，重演 09-18）。"""
        p = self._seed("AAAUSDT.csv", _daily(date(2026, 9, 14), date(2026, 9, 18)))
        today = _bar("2026-09-22", close=5.0, vol=777)
        ref.refresh_symbol(p, _ms("2026-09-22") + 12 * 3600_000, opener=_opener(
            {"AAAUSDT": [today]}))
        after = _read_csv(p)
        self.assertNotIn("2026-09-22", [ln.split(",")[0] for ln in after],
                         "未收盘 bar 不得落库")

    def test_03_pool_not_expanded(self):
        """只刷新**已存在**的标的：绝不新增/删除 CSV（换池 = 换基准）。"""
        self._seed("AAAUSDT.csv", _daily(date(2026, 9, 1), date(2026, 9, 18)))
        self._seed("BBBUSDT.csv", _daily(date(2026, 9, 1), date(2026, 9, 18)))
        before = sorted(os.listdir(self.d1))
        bars = {"AAAUSDT": [_bar("2026-09-19")], "BBBUSDT": [_bar("2026-09-19")],
                "NEWUSDT": [_bar("2026-09-19")]}
        ref.refresh_all(self.root, "1d", _ms("2026-09-20"), opener=_opener(bars))
        self.assertEqual(sorted(os.listdir(self.d1)), before,
                         "刷新不得改变标的集合")

    def test_04_418_aborts_and_touches_nothing(self):
        """418 = IP 封禁 ⇒ 立即中止，且**不落任何盘**（不能写成半套数据）。"""
        p = self._seed("AAAUSDT.csv", _daily(date(2026, 9, 1), date(2026, 9, 18)))
        before = _read_csv(p)
        with self.assertRaises(ref.RefreshError):
            ref.get_klines("AAAUSDT", _ms("2026-09-01"), _ms("2026-09-20"),
                           opener=_opener({}, raise_418=("AAAUSDT",)))
        ok, failed = ref.refresh_all(
            self.root, "1d", _ms("2026-09-20"),
            opener=_opener({"AAAUSDT": [_bar("2026-09-19")]}, raise_418=("AAAUSDT",)))
        self.assertEqual(ok, [])
        self.assertEqual(len(failed), 1)
        self.assertIn("418", failed[0]["error"])
        self.assertEqual(_read_csv(p), before, "418 后文件必须逐字不变")

    def test_05_failure_is_disclosed_not_silent(self):
        """一个标的失败不许牵连其余；但失败必须**落进 manifest**（显式披露）。"""
        self._seed("AAAUSDT.csv", _daily(date(2026, 9, 1), date(2026, 9, 18)))
        self._seed("BBBUSDT.csv", _daily(date(2026, 9, 1), date(2026, 9, 18)))

        def half(req, timeout=None):
            if "BBB" in req.full_url:
                raise urllib.error.HTTPError(req.full_url, 500, "boom", {}, None)
            return _Resp([_bar("2026-09-19")])

        ok, failed = ref.refresh_all(self.root, "1d", _ms("2026-09-20"), opener=half)
        self.assertEqual([i["symbol"] for i in ok], ["AAAUSDT"])
        self.assertEqual([f["symbol"] for f in failed], ["BBBUSDT"])
        mpath = ref.update_manifest(self.root, ok, failed, "2026-09-20T00:00:00+00:00")
        with open(mpath, encoding="utf-8") as f:
            man = json.load(f)
        self.assertEqual(man["ok"], 1)
        self.assertEqual([f["symbol"] for f in man["failed"]], ["BBBUSDT"],
                         "失败必须进产物，不能只停在返回值里")
        self.assertEqual(man["symbols"]["AAAUSDT"]["last"], "2026-09-19")

    def test_06_no_tmp_residue(self):
        """原子落位：写完目录里不许留 .tmp（半截文件比没有更危险）。"""
        p = self._seed("AAAUSDT.csv", _daily(date(2026, 9, 1), date(2026, 9, 18)))
        ref.refresh_symbol(p, _ms("2026-09-20"), opener=_opener(
            {"AAAUSDT": [_bar("2026-09-19")]}))
        self.assertEqual([n for n in os.listdir(self.d1) if ".tmp" in n], [])


# =====================================================================
# B. 结构性覆盖空洞（生成器侧）
# =====================================================================

class TestExtraRebalance(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d1 = os.path.join(self.tmp.name, "1d")
        os.makedirs(self.d1)
        self.addCleanup(self.tmp.cleanup)

    def _seed(self, start, end, syms=("AAAUSDT", "BBBUSDT")):
        rows = _daily(start, end, close=2.0, vol=5_000_000.0)
        for s in syms:
            _write_csv(os.path.join(self.d1, s + ".csv"), rows)

    def _build(self, months=60):
        return gen.build(self.tmp.name, "1d", 30, 1, months, 0.9, source="d121-test")

    def test_07_extra_rebalance_extends_coverage(self):
        """数据刷到 2026-09-30 ⇒ 末桶 t1 必须越过 2026-11-01。

        数据末月 = 2026-09 ⇒ 原实现 t_list 止于 2026-09-01，末桶 t1 = 2026-10-01
        （正是今天已过的墙）。追加一个再平衡日后，t0=2026-10-01 的桶由
        [2026-09-01, 2026-10-01) 的数据构造，t1 = 2026-11-01。
        """
        self._seed(date(2026, 6, 1), date(2026, 9, 30))
        sched = self._build()
        self.assertEqual(sched["coverage"][-1], "2026-10",
                         "coverage 末月应越过数据末月（2026-09）")
        self.assertEqual(sched["buckets"][-1]["t0"][:10], "2026-10-01")
        self.assertEqual(sched["buckets"][-1]["t1"][:10], "2026-11-01")
        self.assertEqual(sched.get("coverage_gap") or {}, {},
                         "数据充足时不应有覆盖空洞")

    def test_08_bucket_at_now_resolves_end_to_end(self):
        """★本轮真正要买的性质：`universe.bucket_at(now)` 取得到桶。

        走完整消费链：build → validate_schedule → bucket_at。
        修前：now=2026-10-05 落在末桶 t1(2026-10-01) 之后 ⇒ 抛 UniverseError（物理停产）。
        """
        self._seed(date(2026, 6, 1), date(2026, 9, 30))
        sched = self._build()
        gen.selfcheck(sched, "1d")        # 判据没被放宽：新桶同样过自检
        norm = universe.validate_schedule(sched)
        b = universe.bucket_at(datetime(2026, 10, 5, tzinfo=UTC), sched=norm)
        self.assertEqual(b["t0"][:10], "2026-10-01")
        self.assertTrue(b["symbols"])

    def test_09_gap_is_disclosed_not_silent(self):
        """当月数据还不够（月初）⇒ 追加桶构造不出来 ⇒ 原因**落进产物**。

        不许悄悄少一个月：那正是本次事故的形态（表面上「重新生成成功」）。
        """
        self._seed(date(2026, 6, 1), date(2026, 10, 5))
        sched = self._build()
        gap = sched.get("coverage_gap")
        self.assertTrue(gap, "构造不出追加桶时 coverage_gap 不得为空/缺字段")
        self.assertIn("2026-11", gap, "空洞必须点名是哪个月")
        self.assertTrue(str(gap["2026-11"]).strip())
        # 披露的同时，覆盖范围仍要能到本月
        self.assertEqual(sched["buckets"][-1]["t1"][:10], "2026-11-01")

    def test_10_no_lookahead_on_the_extra_bucket(self):
        """追加桶**不得**引入前视：`max_bar_ts + 1d <= t0` 且 `as_of <= t0`。"""
        self._seed(date(2026, 6, 1), date(2026, 9, 30))
        sched = self._build()
        last = sched["buckets"][-1]
        t0 = universe.parse_ts(last["t0"])
        self.assertLessEqual(universe.parse_ts(last["as_of"]), t0, "软前视")
        self.assertLessEqual(universe.parse_ts(last["max_bar_ts"])
                             + timedelta(days=1), t0, "硬前视")

    def test_11_extra_bucket_is_not_invented(self):
        """负控：数据不够时**绝不能**把 t1 往后编一个桶出来。

        反向证明 test_08 的通过不是「t1 被拉长」换来的。
        """
        self._seed(date(2026, 6, 1), date(2026, 9, 20))   # 窗口内只有 20 天 < 27
        sched = self._build()
        last = sched["buckets"][-1]
        self.assertEqual(last["t0"][:10], "2026-09-01",
                         "数据不够时连 10-01 那个桶都不该有（末桶 t1 停在 10-01）")
        self.assertIn("2026-10", sched["coverage_gap"])
        norm = universe.validate_schedule(sched)
        with self.assertRaises(universe.UniverseError):
            universe.bucket_at(datetime(2026, 10, 5, tzinfo=UTC), sched=norm)


# =====================================================================
# C. 接线：闸门 7 必须「先刷数据、再重排程」
# =====================================================================

class _Proc(object):
    returncode = 0
    stdout = "ok"
    stderr = ""


class TestRegenWiring(unittest.TestCase):

    def _capture(self, ok_refresh=True, bucket_ok=True):
        calls = []

        def fake_run(cmd, **kw):
            calls.append(list(cmd))
            return _Proc()
        old = universe_regen.subprocess.run
        universe_regen.subprocess.run = fake_run
        self.addCleanup(lambda: setattr(universe_regen.subprocess, "run", old))
        # 消费侧：默认「取到桶」即过；bucket_ok=False 时构造「刷完仍然不够」的真实结局
        old_b, old_rl, old_ce = (universe.bucket_at, universe.reload,
                                 universe_regen.coverage_end)
        if bucket_ok:
            universe.bucket_at = lambda *a, **k: {"t0": "x"}
        else:
            def _raise(*a, **k):
                raise universe.UniverseError("时刻 x 超出宇宙排程覆盖范围（末桶到 y）")
            universe.bucket_at = _raise
        universe.reload = lambda: None
        universe_regen.coverage_end = lambda: universe.now_utc()
        self.addCleanup(lambda: (setattr(universe, "bucket_at", old_b),
                                 setattr(universe, "reload", old_rl),
                                 setattr(universe_regen, "coverage_end", old_ce)))
        if not ok_refresh:
            def bad_run(cmd, **kw):
                calls.append(list(cmd))
                p = _Proc()
                # 只让**刷新器**失败；生成器照常成功 —— 否则测的就不是本用例的路径
                if os.path.basename(str(cmd[1])).endswith("universe_1d_refresh.py"):
                    p.returncode = 1
                    p.stderr = "418 IP banned"
                return p
            universe_regen.subprocess.run = bad_run
        return calls

    def test_12_refresh_runs_before_build(self):
        """顺序是硬约束：排程是数据的纯函数，反过来就是空转。"""
        calls = self._capture()
        universe_regen._regenerate(universe.now_utc())
        names = [os.path.basename(c[1]) for c in calls if len(c) > 1]
        self.assertIn(ref.__file__.rsplit(os.sep, 1)[-1], names)
        self.assertIn("build_universe_schedule.py", names)
        self.assertLess(names.index("universe_1d_refresh.py"),
                        names.index("build_universe_schedule.py"),
                        "数据刷新必须排在重排程之前")
        for c in calls:
            if c[1].endswith("universe_1d_refresh.py"):
                self.assertIn(str(os.path.join(config.D_DATA, "universe_1d")),
                              " ".join(c), "刷新器必须指向同一份数据根")

    def test_13_refresh_failure_degrades_loudly_but_not_fatally(self):
        """刷新坏了**不许**让闸门彻底停摆；但必须显式降级并把原因带进失败原因。"""
        calls = self._capture(ok_refresh=False, bucket_ok=False)
        old_fail = universe_regen._fail
        universe_regen._fail = lambda msg: (_ for _ in ()).throw(
            universe_regen.RegenError(msg))
        self.addCleanup(lambda: setattr(universe_regen, "_fail", old_fail))
        with self.assertRaises(universe_regen.RegenError) as ctx:
            universe_regen._regenerate(universe.now_utc())
        names = [os.path.basename(c[1]) for c in calls if len(c) > 1]
        self.assertIn("build_universe_schedule.py", names,
                      "刷新失败后仍应尝试重排程（可能只差最后一个桶）")
        self.assertIn("数据刷新", str(ctx.exception),
                      "失败原因必须带上数据刷新这一环的状态")


if __name__ == "__main__":
    unittest.main()
