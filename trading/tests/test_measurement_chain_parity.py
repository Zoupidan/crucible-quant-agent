"""tests/test_measurement_chain_parity.py — D-129-C 测量链回归（**无数据依赖**）。

为什么存在
----------
`scripts/verify_measurement_chain.py` 是在真 CSV 上做的一次性复算；本文件把它钉成
可重跑的机械锁：用**小型合成 K 线**（不读 data/、不联网）验证三件事：

  1. 独立撮合器的**已知答案**（手算 = 独立实现）：单一多头建仓/平仓的费用与收益守恒；
  2. `backtest_lib.run_backtest()` 与独立实现在合成数据上**逐位一致**
     （总收益/Sharpe/MaxDD/PF/胜率/交易数 + 逐笔成交价）；
  3. 判据**能失败**：把费用归零或把执行滞后错一位，比对必须转 BLOCK
     （否则「PASS」只是测了一个永远不会红的东西 —— D-115「装了但没上膛」）。

判据与 `verify_measurement_chain.py` 同源（直接调用它的 `judge()`），不另写一份，
避免 D-071「两套判据」复发。

v5.0 升级（D-135 / F1 测量链平价组，2026-11-13）
------------------------------------------------
引擎 `_simulate` 的状态转移在 v5.0 重写为**有状态持仓状态机**（SPEC
`UPGRADE_v5.0_SPEC.md` §2.1.2：`locked_dir` 同向重入锁 + `hold_mode` 分支），
并新增**建仓时刻锁定的 ATR 出场几何**（SPEC §2.2.1：`atr_arr[i-1]` 零前视、
`rel_atr` 钳位 [0.002,0.15]、`trail_act` 1R 缓冲 `max(active_sl_pct,0.008)`、
恒定风险 R 杠杆）。旧镜 `verify_measurement_chain.simulate` 固化的是 v4 语义
（退出后次根 K 线**无条件重入** + 固定百分比出场 + 无 ATR 几何）——对本模块
10 条红负全责，定性 (B)（镜旧、引擎合规）：引擎 backtest_lib.py:1378-1421 与
SPEC 伪代码逐字一致，信号层 0 差异（探针 `scripts/_d135_f1_probe.py` 实测
680 bar 信号逐位相等），第一个分歧点 = trade#1：引擎 SL 平仓后锁同向、直到
原始脉冲归零重发才再入场（trade (6,7,-1,'sl') → 下一笔 (32,34,1,'sl')），
v4 镜在次根盲入 (8,9,-1,'sl')。

处置：**v5.0 独立重实现**的撮合镜 `_simulate_v5` + `_indep_atr14`（连同 `_opt_pct`）
已上收进 `verify_measurement_chain.py` 本体（终审 #4：消除「测试 v5 / 脚本 v4」
双轨分裂——判据只能有一份实现，D-090；v4 旧镜已删，史实在 git）。本测试经
`V._simulate_v5` 直接消费脚本内的**同一份**镜（不 import 引擎内部函数——镜的
价值在独立复算）；判据/窗口/信号层同样复用 `verify_measurement_chain`（单一
真源，避免 D-071）。
对抗强度只增不减：原有全部 case（已知答案手算对照 / 逐字段平价 / 逐笔成交价 /
t+1 开盘执行 / 锁定段隔离 / years 口径 / 因子合成层 / 成本三分支 / trades 窗口口径）
与扰动注入全保留，且扰动测试新增「不扰动对照必须 PASS」前置断言；另增 ATR 出场
几何平价锁（test_atr_exit_geometry_identical，钉 SPEC §2.2.1）。

跑法：`cd trading && py -3.11 -m unittest tests/test_measurement_chain_parity.py -v`
"""
import json
import math
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
_CANDS = (PROJECT_ROOT / "trading" / "agent", PROJECT_ROOT / "agent")
AGENT_DIR = next((c for c in _CANDS if c.is_dir()), _CANDS[0])
sys.path.insert(0, str(AGENT_DIR))
sys.path.insert(0, str(AGENT_DIR.parent))
sys.path.insert(0, str(PROJECT_ROOT / "trading" / "scripts"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import backtest_lib as B            # noqa: E402
import config                       # noqa: E402
import verify_measurement_chain as V  # noqa: E402


# ---------------------------------------------------------------------------
# 合成 K 线（确定性：正弦 + 缓慢漂移，无随机种子依赖）
# ---------------------------------------------------------------------------
def make_rows(n=800, tf_minutes=5, start_epoch=1700000000):
    """生成 n 根确定性 OHLCV（dict 形态与 data._load_cache_tail 一致：值是字符串）。"""
    import datetime as dt
    rows = []
    px = 100.0
    for i in range(n):
        # 确定性的方向变化：多段正弦叠加，保证 RSI 在超买/超卖区间来回
        ret = 0.006 * math.sin(i / 7.0) + 0.003 * math.sin(i / 23.0) + 0.0004
        o = px
        c = px * (1.0 + ret)
        hi = max(o, c) * 1.004
        lo = min(o, c) * 0.996
        ts = dt.datetime.fromtimestamp(start_epoch + i * tf_minutes * 60,
                                       dt.timezone.utc).isoformat()
        rows.append({"ts": ts, "open": f"{o:.6f}", "high": f"{hi:.6f}",
                     "low": f"{lo:.6f}", "close": f"{c:.6f}",
                     "volume": "1000.0", "taker_buy": "500.0"})
        px = c
    return rows


def spec_rsi(tf="5m"):
    return {"template": "rsi_reversion", "symbol": "BTCUSDT", "tf": tf,
            "params": {"period": 5, "oversold": 40.0, "overbought": 60.0,
                       "exit_level": 50.0, "direction_mode": "dual",
                       "sl": 0.01, "tp": 0.02, "trail": 0.008, "trail_act": 0.005}}


def make_rows_fast(n=600, tf_minutes=5, start_epoch=1700000000):
    """扰动注入专用 K 线：快振荡版 make_rows（主振荡 sin(i/3)，周期 ≈19 bar）。

    为什么需要它（D-135/F1 实测）：v5.0 §2.1.2 的 `locked_dir` 消灭了「止损后次根
    盲目重入」，同一 fixture 的合法换手从 ~245 笔降到 ~30 笔 ⇒ 费用扰动的信号
    （Δ总收益 ≈ 笔数 × 单笔费载）从 v4 时代的 ~10% 缩到 ~0.8%，**低于 judge 事前
    定死的 0.01 阈值**——扰动测不出不是判据变严，是 fixture 的扰动功率不足。
    本 fixture 用更快的脉冲簇节奏（≈2.3× 簇数）+ 更紧止损（sl=0.005 ⇒ 杠杆 5，
    单笔费载 ×2）把零费扰动的 Δ总收益抬到 ≈1.8% ≥ 阈值的 1.8 倍，
    且 ΔSharpe ≈0.17 ≥ 阈值的 3.4 倍（两个独立信号都过线，不靠 0/0 放大噪声）。
    """
    import datetime as dt
    rows = []
    px = 100.0
    for i in range(n):
        ret = 0.006 * math.sin(i / 3.0) + 0.003 * math.sin(i / 11.0) + 0.0004
        o = px
        c = px * (1.0 + ret)
        hi = max(o, c) * 1.004
        lo = min(o, c) * 0.996
        ts = dt.datetime.fromtimestamp(start_epoch + i * tf_minutes * 60,
                                       dt.timezone.utc).isoformat()
        rows.append({"ts": ts, "open": f"{o:.6f}", "high": f"{hi:.6f}",
                     "low": f"{lo:.6f}", "close": f"{c:.6f}",
                     "volume": "1000.0", "taker_buy": "500.0"})
        px = c
    return rows


def spec_perturb(tf="5m"):
    """扰动注入专用 spec：快振荡 fixture 配紧止损（杠杆 5，费载放大）。"""
    return {"template": "rsi_reversion", "symbol": "BTCUSDT", "tf": tf,
            "params": {"period": 5, "oversold": 40.0, "overbought": 60.0,
                       "exit_level": 50.0, "direction_mode": "dual",
                       "sl": 0.005, "tp": 0.01, "trail": 0.004, "trail_act": 0.002}}


# ---------------------------------------------------------------------------
# v5.0 独立撮合镜（`_simulate_v5` / `_indep_atr14` / `_opt_pct`）已上收至
# verify_measurement_chain.py——终审 #4「单一实现」（D-090）：本测试经 `V.`
# 引用消费脚本内的**同一份**镜，本地副本已删除（v4/v5 两代史实在 git）。
# ---------------------------------------------------------------------------
def run_pair(rows, spec, mode="search", fee_kwargs=None):
    """返回 (engine_out, indep_metrics, sim, tcmp, verdict, reasons, deltas)。"""
    tf = spec["tf"]
    cut = int(len(rows) * (1.0 - V.IND_LOCKED_FRACTION))
    rows_used = rows[:cut] if mode == "search" else list(rows)
    closes = [float(r["close"]) for r in rows_used]
    fee, slip = V.resolve_cost(tf)
    kw = {"fee_bps": fee, "slip_bps": slip, "funding_rate_8h": V.IND_FUNDING_FALLBACK_8H}
    kw.update(fee_kwargs or {})
    p = spec["params"]
    sig = V.indep_signal(spec["template"], closes, p)
    # v5.0 镜（SPEC §2.1.2/§2.2.1）：ATR 系数与固定百分比同喂（引擎两侧参数
    # 派生同口径 run_backtest）；rsi_reversion 非多因子族 ⇒ 不注入 pulse，
    # hold_mode=False（SPEC §2.1.2 只对 MULTIFACTOR_TEMPLATES 注入）。
    sim = V._simulate_v5(rows_used, sig,
                         sl_pct=V._opt_pct(p, "sl"), tp_pct=V._opt_pct(p, "tp"),
                         trail_pct=V._opt_pct(p, "trail"), trail_act=V._opt_pct(p, "trail_act"),
                         sl_atr=V._opt_pct(p, "sl_atr"), tp_atr=V._opt_pct(p, "tp_atr"),
                         trail_atr=V._opt_pct(p, "trail_atr"),
                         atr_arr=V._indep_atr14(rows_used),
                         hold_mode=False, **kw)
    ind = V.final_metrics(rows_used, sim, mode)
    eng = B.run_backtest(rows, spec, mode=mode)
    tcmp = V.compare_trades(eng.get("trades_detail") or [], sim["detail"])
    verdict, reasons, deltas = V.judge(eng, ind, tcmp)
    return eng, ind, sim, tcmp, verdict, reasons, deltas


class TestKnownAnswer(unittest.TestCase):
    """已知答案对照：手算结果必须与独立实现逐位相同（判据的判据）。"""

    def test_constant_long_single_entry_equity(self):
        o = [100.0, 100.0, 110.0, 121.0, 132.0]
        rows = [{"ts": f"2026-01-01T00:0{i}:00+00:00", "open": str(o[i]),
                 "high": str(o[i]), "low": str(o[i]), "close": str(o[i]),
                 "volume": "1", "taker_buy": "0.5"} for i in range(5)]
        c = (V.IND_FEE_BPS + 2.5) * 1e-4        # 单边 1.6 + 滑点 2.5 bps
        # 手算：i=1 建仓付一次成本，此后 1x 多头逐柱乘 open-to-open 收益
        expect = (1.0 + (o[2] / o[1] - 1.0) - c) * (o[3] / o[2]) * (o[4] / o[3])
        # v5.0 镜（SPEC §2.1.2/§2.2.1，唯一实现 V._simulate_v5）：
        # 恒多头无退出几何 ⇒ 状态机不得改动此路径
        sim = V._simulate_v5(rows, [1, 1, 1, 1, 1], fee_bps=V.IND_FEE_BPS, slip_bps=2.5,
                             funding_rate_8h=0.0)
        self.assertAlmostEqual(sim["eq"][-1], expect, places=12)
        self.assertEqual(len(sim["trades"]), 0, "恒多头不产生平仓交易")

    def test_round_trip_pnl_matches_hand_calc(self):
        o = [100.0, 100.0, 110.0, 121.0, 133.1]
        rows = [{"ts": f"2026-01-01T00:0{i}:00+00:00", "open": str(o[i]),
                 "high": str(o[i]), "low": str(o[i]), "close": str(o[i]),
                 "volume": "1", "taker_buy": "0.5"} for i in range(5)]
        c = (V.IND_FEE_BPS + 2.5) * 1e-4
        sig = [1, 0, 0, 0, 0]                   # 在 open[1] 建仓，open[2] 平仓
        # v5.0 镜（唯一实现 V._simulate_v5）：信号退出（target=0 平仓）与重入锁无交集
        sim = V._simulate_v5(rows, sig, fee_bps=V.IND_FEE_BPS, slip_bps=2.5,
                             funding_rate_8h=0.0)
        pnl = sim["detail"][0]["pnl"]
        self.assertAlmostEqual(pnl, (o[2] / o[1] - 1.0) - 2.0 * c, places=9)
        # 权益：建仓柱 (open2/open1 - c)，平仓柱再乘 (1 - c)
        self.assertAlmostEqual(sim["eq"][-1],
                               (1.0 + (o[2] / o[1] - 1.0) - c) * (1.0 - c), places=12)


class TestEngineParity(unittest.TestCase):
    """引擎 vs 独立：逐字段 + 逐笔成交价。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = make_rows()
        cls.spec = spec_rsi()
        cls.eng, cls.ind, cls.sim, cls.tcmp, cls.verdict, cls.reasons, cls.deltas = \
            run_pair(cls.rows, cls.spec)

    def test_verdict_pass_on_synthetic(self):
        self.assertEqual(self.verdict, "PASS", self.reasons)
        self.assertGreater(self.tcmp["n_engine"], 5, "合成数据必须产生足够多交易才有判别力")

    def test_all_metric_fields_identical(self):
        for k in ("total_return", "sharpe", "max_drawdown", "profit_factor",
                  "win_rate", "trades", "payoff_ratio", "years", "ppy"):
            with self.subTest(field=k):
                e, i = float(self.eng[k]), float(self.ind[k])
                if k == "sharpe" and max(abs(e), abs(i)) > 50:
                    # 退化口径（D-130 记）：本 fixture 的 RSI spec 是**爆仓路径**
                    # （total_return→−1，权益方差趋 0）⇒ Sharpe 是 0/0 型放大值，
                    # 绝对差 0.005 在 |Sharpe|>100 上等价于相对 4e-5（纯浮点累加顺序）。
                    # 对这种病态量比**相对误差**，比绝对 9 位小数更有意义；
                    # 非退化量（收益/回撤/胜率/交易数/成交价）仍按绝对 9 位严格比。
                    self.assertLess(abs(e - i) / max(1.0, abs(i)), 1e-4,
                                    f"{k} 相对误差超限: eng={e} ind={i}")
                else:
                    self.assertAlmostEqual(e, i, places=9)

    def test_per_trade_prices_identical(self):
        self.assertEqual(self.tcmp["n_engine"], self.tcmp["n_indep"])
        self.assertEqual(self.tcmp["price_mismatch"], 0)
        self.assertEqual(self.tcmp["bar_mismatch"], 0)
        self.assertEqual(self.tcmp["exit_kind_mismatch"], 0)
        self.assertLessEqual(self.tcmp["max_abs_price_delta"], 1e-9)

    def test_atr_exit_geometry_identical(self):
        """v5.0 §2.2.1 锁：ATR 动态出场几何 + trail_act 1R 缓冲必须与独立镜逐位一致。

        sl_atr/tp_atr/trail_atr 全配且**不给** trail_act ⇒ 引擎与镜都应走
        `active_trail_act = max(active_sl_pct, 0.008)` 缓冲分支 + 恒定风险杠杆。
        若引擎把 ATR 参数静默丢回固定百分比（params 白名单旧病复发）或退回
        v4 的 trail_act=0.0 首根锁喉，镜的 ATR 路径就会与之分叉 ⇒ 这里转红。
        """
        rows = make_rows(800)
        spec = spec_rsi()
        spec["params"] = {**spec["params"], "sl_atr": 1.5, "tp_atr": 4.5,
                          "trail_atr": 2.0}
        spec["params"].pop("trail_act", None)
        eng, ind, sim, tcmp, verdict, reasons, _ = run_pair(rows, spec)
        self.assertGreater(tcmp["n_engine"], 5, "ATR 路径必须产出足够多交易才有判别力")
        self.assertEqual(tcmp["n_engine"], tcmp["n_indep"])
        self.assertEqual(tcmp["price_mismatch"], 0)
        self.assertEqual(tcmp["bar_mismatch"], 0)
        self.assertEqual(tcmp["exit_kind_mismatch"], 0)
        self.assertLessEqual(tcmp["max_abs_price_delta"], 1e-9)
        self.assertEqual(verdict, "PASS", reasons)
        for k in ("total_return", "sharpe", "max_drawdown", "profit_factor",
                  "win_rate", "trades", "payoff_ratio"):
            with self.subTest(field=k):
                self.assertAlmostEqual(float(eng[k]), float(ind[k]), places=9)

    def test_execution_is_t_plus_1_open(self):
        """成交价必须等于「信号 bar 的下一根开盘价」，且入场 bar 永不等于信号 bar。"""
        opens = [float(r["open"]) for r in self.rows]
        cut = int(len(self.rows) * (1.0 - V.IND_LOCKED_FRACTION))
        for tr in self.sim["detail"]:
            with self.subTest(entry_bar=tr["entry_bar"]):
                self.assertEqual(tr["entry_price"], round(opens[tr["entry_bar"]], 6))
                self.assertGreaterEqual(tr["entry_bar"], 1)
                self.assertLess(tr["entry_bar"], cut)

    def test_locked_segment_absent_from_search(self):
        cut = int(len(self.rows) * (1.0 - V.IND_LOCKED_FRACTION))
        for tr in self.sim["detail"]:
            self.assertLess(tr["exit_bar"], cut)
        # 引擎侧：search 的净值序列长度必须正好来自 85% 行（len(eq) = 行数 - 1）
        self.assertEqual(self.ind["_window"]["n_eq"], cut - 1)


class TestJudgeCanFail(unittest.TestCase):
    """判据自检：注入扰动必须转 BLOCK（否则 PASS 没有信息量）。

    两个测试都是「对照 + 扰动」成对跑：同 fixture 同 spec 的**不扰动**镜必须 PASS
    （证明镜与引擎在该 fixture 上平价——否则 BLOCK 可能只是「镜坏了」而非
    「判据抓住了扰动」），**扰动**镜必须 BLOCK。
    扰动注入一律打在 v5.0 镜 `V._simulate_v5` 上（镜=被测对象本体，唯一实现）。
    """

    @classmethod
    def setUpClass(cls):
        # 扰动 fixture：make_rows_fast + spec_perturb（选型理由见 make_rows_fast
        # docstring——v5.0 锁消灭盲目重入后，原慢振荡 fixture 的零费扰动信号
        # Δ总收益≈0.008 已低于 judge 阈值 0.01，测不出=判据瞎）。
        cls.rows = make_rows_fast(600)
        cls.spec = spec_perturb()
        cut = int(len(cls.rows) * (1.0 - V.IND_LOCKED_FRACTION))
        cls.rows_used = cls.rows[:cut]
        cls.closes = [float(r["close"]) for r in cls.rows_used]
        cls.p = cls.spec["params"]
        cls.sig = V.indep_signal(cls.spec["template"], cls.closes, cls.p)
        cls.fee, cls.slip = V.resolve_cost("5m")
        cls.eng = B.run_backtest(cls.rows, cls.spec, mode="search")

    def _run_mirror(self, sig, *, fee_bps):
        sim = V._simulate_v5(self.rows_used, sig, fee_bps=fee_bps, slip_bps=self.slip,
                           funding_rate_8h=V.IND_FUNDING_FALLBACK_8H,
                           sl_pct=self.p["sl"], tp_pct=self.p["tp"],
                           trail_pct=self.p["trail"], trail_act=self.p["trail_act"])
        ind = V.final_metrics(self.rows_used, sim, "search")
        tcmp = V.compare_trades(self.eng.get("trades_detail") or [], sim["detail"])
        verdict, reasons, _ = V.judge(self.eng, ind, tcmp)
        return verdict, reasons, tcmp

    def test_zero_fee_is_detected(self):
        # 对照：不扰动必须 PASS（镜没坏，BLOCK 才归因于扰动本身）
        v_ctl, r_ctl, t_ctl = self._run_mirror(self.sig, fee_bps=self.fee)
        self.assertEqual(v_ctl, "PASS", r_ctl)
        self.assertGreater(t_ctl["n_engine"], 5, "对照 fixture 必须有足够交易才有判别力")
        # 扰动：费用归零必须被抓
        verdict, reasons, _ = self._run_mirror(self.sig, fee_bps=0.0)
        self.assertEqual(verdict, "BLOCK")
        self.assertTrue(any("Sharpe" in r or "收益" in r for r in reasons), reasons)

    def test_off_by_one_execution_is_detected(self):
        # 对照：不扰动必须 PASS
        v_ctl, r_ctl, _ = self._run_mirror(self.sig, fee_bps=self.fee)
        self.assertEqual(v_ctl, "PASS", r_ctl)
        # 扰动：成交滞后错一位（模拟「当根收盘成交」）必须被抓
        lagged = [0] + self.sig[:-1]
        verdict, _reasons, tcmp = self._run_mirror(lagged, fee_bps=self.fee)
        self.assertEqual(verdict, "BLOCK")
        self.assertGreater(tcmp["price_mismatch"] + tcmp["bar_mismatch"], 0)


class TestConstantsAndYears(unittest.TestCase):
    """常量单一真源 + years 与实得行数的关系（防止口径静默漂移）。"""

    def test_independent_constants_match_config(self):
        self.assertEqual(V.IND_FEE_BPS, config.FEE_BPS)
        self.assertEqual(V.IND_LOCKED_FRACTION, config.LOCKED_FRACTION)
        self.assertEqual(V.IND_OOS_FRACTION, config.OOS_FRACTION)
        self.assertEqual(V.IND_SLIP_BPS_BY_TF, config.SLIPPAGE_BPS_BY_TF)
        self.assertEqual(V.IND_SLIP_BPS_DEFAULT, config.SLIPPAGE_BPS_DEFAULT)

    def test_years_is_derived_from_actual_rows(self):
        rows = make_rows(600)
        eng = B.run_backtest(rows, spec_rsi(), mode="search")
        cut = int(len(rows) * (1.0 - V.IND_LOCKED_FRACTION))
        n_eq = cut - 1
        ppy = eng["ppy"]
        warm = min(n_eq // 3, max(210, int(ppy)))
        self.assertEqual(eng["years"], round((n_eq - warm) / ppy, 2))

    def test_window_cap_is_not_a_quota(self):
        """行数 < window_rows 时 years 按实得行数缩，不按 cap 虚增（铁律 §75）。"""
        rows = make_rows(600)
        self.assertLess(len(rows), config.window_rows("5m"))
        cut = int(len(rows) * (1.0 - V.IND_LOCKED_FRACTION))
        ind = V.final_metrics(rows[:cut],
                              V._simulate_v5(rows[:cut], [0] * cut),
                              "search")
        self.assertLess(ind["years"], 1.0)


class TestFactorSynthesisLayer(unittest.TestCase):
    """D-129-C 追加：因子合成层（纯函数 + 逻辑）独立复算。

    判据 max|Δ| ≤ 1e-9；信号为离散值，必须逐 bar 相等。
    """

    def test_rolling_zscore_and_l1_match_engine(self):
        import factor_combo as FC
        for case in V.FACTOR_CASES:
            with self.subTest(case=case["name"]):
                ze = [FC.rolling_zscore(s, window=case["z_window"]) for s in case["matrix"]]
                zi = [V.indep_rolling_zscore(s, window=case["z_window"]) for s in case["matrix"]]
                for a, b in zip(ze, zi):
                    for x, y in zip(a, b):
                        self.assertLessEqual(abs(x - y), 1e-9)
                we = FC._l1_normalize(case["weights"], len(case["weights"]))
                wi = V.indep_l1_normalize(case["weights"], len(case["weights"]))
                for x, y in zip(we, wi):
                    self.assertLessEqual(abs(x - y), 1e-9)

    def test_synthesize_scores_and_signals_match_engine(self):
        import factor_combo as FC
        for case in V.FACTOR_CASES:
            with self.subTest(case=case["name"]):
                se, sge = FC.synthesize_continuous_score(
                    case["matrix"], case["weights"], case["directions"],
                    threshold=case["threshold"], z_window=case["z_window"])
                si, sgi = V.indep_synthesize_continuous_score(
                    case["matrix"], case["weights"], case["directions"],
                    threshold=case["threshold"], z_window=case["z_window"])
                for x, y in zip(se, si):
                    self.assertLessEqual(abs(x - y), 1e-9)
                self.assertEqual(sge, sgi, "因子合成信号必须逐 bar 相等")

    def test_threshold_uses_unrounded_score(self):
        """θ 边界：用未取整分数判定（0.49995 不得越线；round 后它等于 0.5）。"""
        import factor_combo as FC
        scores = [0.5, -0.5, 0.49995, -0.49995, 0.0]
        self.assertEqual(FC._signals_from_scores(scores, 0.5), [1, -1, 0, 0, 0])
        self.assertEqual(V.indep_signals_from_scores(scores, 0.5), [1, -1, 0, 0, 0])

    def test_persist_direction_matches_engine(self):
        import factor_combo as FC
        pulses = [0, 1, 0, 0, -1, 0, 0, 0, 1, 0]
        self.assertEqual(FC._persist_direction(pulses), V.indep_persist_direction(pulses))

    def test_logic_identical_on_engine_raw_scores(self):
        """决定性判据：把**引擎自己的 raw 分数**喂进独立的阈值/持仓逻辑，必须 0 不等。

        这分离了"逻辑差"与"浮点表示差"——两者混在一起会把 1 根刀口 tie 误读成逻辑 bug。
        """
        import factor_combo as FC
        case = V.FACTOR_CASES[0]
        ze = [FC.rolling_zscore(s, window=case["z_window"]) for s in case["matrix"]]
        nw = V.indep_l1_normalize(case["weights"], len(case["weights"]))
        nd = V.indep_directions(case["directions"])
        raw = [sum(nw[i] * nd[i] * ze[i][t] for i in range(len(nw)))
               for t in range(len(case["matrix"][0]))]
        _, eng = FC.synthesize_continuous_score(
            case["matrix"], case["weights"], case["directions"],
            threshold=case["threshold"], z_window=case["z_window"])
        mine = V.indep_signals_from_scores(raw, case["threshold"])
        self.assertEqual(mine, eng)


class TestCostBranches(unittest.TestCase):
    """D-129-C 追加：cost_stress / adaptive_slippage / slippage_recheck 三条分支。"""

    def test_cost_stress_fee_multiplier_and_adaptive(self):
        """cost_stress ⇒ fee ×2.5 真的进账（4.0 bps/边），且滑点被抬过 base。

        刻意**不比总指标**：cost_stress 会连带触发 TPY>60 的真冲击复算，总指标是重算结果，
        与"只改费率"的独立模拟不可比（那条路径由 test_slippage_recheck_parameters 覆盖）。
        这里钉的是费率乘子本身。
        """
        rows = make_rows(600)
        spec = spec_rsi()
        eng = B.run_backtest(rows, spec, mode="search", cost_stress=True)
        detail = eng.get("trades_detail") or []
        self.assertGreater(len(detail), 0)
        fee, slip = V.resolve_cost("5m")
        lifted = False
        for tr in detail:
            lev = tr["leverage"] or 1.0
            # 逐笔手续费（进口+出口）= 2 × lev × fee_bps × 1e-4
            self.assertAlmostEqual(tr["fee"], 2.0 * lev * fee * 2.5 * 1e-4, places=12)
            if tr["slippage"] > 2.0 * lev * slip * 1e-4 + 1e-15:
                lifted = True
        self.assertTrue(lifted, "cost_stress 必须抬升滑点（自适应或真冲击），否则分支没生效")

    def test_adaptive_slippage_is_bounded(self):
        rows = make_rows(400)
        fee, slip = V.resolve_cost("5m")
        rsi = spec_rsi()
        closes = [float(r["close"]) for r in rows]
        sig = V.indep_signal("rsi_reversion", closes, rsi["params"])
        sim = V._simulate_v5(rows, sig, fee_bps=fee, slip_bps=slip, funding_rate_8h=0.0,
                             adaptive_slippage=True)
        self.assertGreater(len(sim["detail"]), 0)
        for tr in sim["detail"]:
            lev = tr["leverage"] or 1.0
            self.assertGreaterEqual(tr["slippage"], 0.0)
            self.assertLessEqual(tr["slippage"], 2 * lev * 50e-4 + 1e-12)

    def test_slippage_recheck_parameters(self):
        """TPY>60 时必须触发真冲击复算，且 true_shock 与独立公式一致。"""
        rows = make_rows(600)
        spec = spec_rsi()
        eng = B.run_backtest(rows, spec, mode="search", adaptive_slippage=True)
        rc = eng.get("slippage_recheck") or {}
        cut = int(len(rows) * (1.0 - V.IND_LOCKED_FRACTION))
        rows_used = rows[:cut]
        closes = [float(r["close"]) for r in rows_used]
        p = spec["params"]
        sig = V.indep_signal(spec["template"], closes, p)
        fee, slip = V.resolve_cost("5m")
        # 第一遍（自适应）探针必须在 v5.0 镜上做：引擎 recheck 的 tpy_probe 来自
        # 引擎自己的第一遍模拟交易数——镜若是 v4 语义（次根盲入）笔数就不可比
        first = V._simulate_v5(rows_used, sig, fee_bps=fee, slip_bps=slip,
                             funding_rate_8h=V.IND_FUNDING_FALLBACK_8H,
                             sl_pct=p["sl"], tp_pct=p["tp"],
                             trail_pct=p["trail"], trail_act=p["trail_act"],
                             adaptive_slippage=True)
        ppy = V.infer_ppy(rows_used)
        n_eq = len(first["eq"])
        warm = min(n_eq // 3, max(210, int(ppy)))
        tpy = len(first["trades"]) / max((n_eq - warm) / ppy, 1e-9)
        max_sd = 0.0
        for j in range(20, len(closes)):
            sd = math.sqrt(sum((closes[k] / closes[k - 1] - 1.0) ** 2
                               for k in range(j - 19, j + 1)) / 20.0)
            max_sd = max(max_sd, sd)
        true_shock = max(0.25 * max_sd * 1e4, slip)
        self.assertEqual(bool(rc.get("triggered")), tpy > 60.0)
        if rc.get("triggered"):
            self.assertAlmostEqual(float(rc["tpy"]), round(tpy, 1), places=9)
            self.assertAlmostEqual(float(rc["true_shock_bps"]), round(true_shock, 2), places=9)


class TestTradesScope(unittest.TestCase):
    """口径锁：`out["trades"]` 是 full 窗口内平仓笔数，**不是** len(trades_detail)。

    下游 F1/F2/F3、台账、cost_curve 一律读窗口口径（见报告 §10）。本测试用引擎自身输出
    把这条口径钉死——一旦有人把窗口过滤去掉，这里就红。
    """

    def test_trades_is_window_scoped_not_detail_length(self):
        rows = make_rows(900)
        eng = B.run_backtest(rows, spec_rsi(), mode="search")
        detail = eng.get("trades_detail") or []
        cut = int(len(rows) * (1.0 - V.IND_LOCKED_FRACTION))
        n_eq = cut - 1
        ppy = eng["ppy"]
        warm = min(n_eq // 3, max(210, int(ppy)))
        window_count = sum(1 for d in detail if warm <= d["exit_bar"] < n_eq)
        self.assertGreater(len(detail), window_count, "warmup 段必须存在平仓交易才有判别力")
        self.assertEqual(eng["trades"], window_count)
        self.assertNotEqual(eng["trades"], len(detail))


if __name__ == "__main__":
    unittest.main(verbosity=2)
