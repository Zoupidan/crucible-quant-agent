#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-146 P1-1b: delivered entry.py vs backtest_lib._simulate per-trade reconciliation.

Finding: the delivered package contains NO per-trade simulation (only compute() /
evaluate_exit()). This test therefore drives entry.py bar-by-bar with a minimal
harness (next-open fills, the decision's sl_pct/tp_pct as intrabar stops) and
reconciles against backtest_lib._simulate on the same synthetic bars.
Structural gaps are asserted explicitly (pass = gap confirmed); the full trade-by-trade
reconcile is expectedFailure and prints the first divergence.
"""
import math
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_d145_p1_deliver_and_structures as d145  # noqa: E402
from test_d145_p1_deliver_and_structures import deliver, fc, population  # noqa: E402
import backtest_lib as bl  # noqa: E402

FAMILIES = ("factor_combo", "factor_consensus", "factor_rank")
EXIT_CASES = {
    "atr": {"breakeven_r": 0.0, "ignore_signal_exit": 0, "max_hold_bars": 0},
    "breakeven": {"breakeven_r": 0.3, "ignore_signal_exit": 1, "max_hold_bars": 0, "tp_atr": 30.0},
    "ignore_sig": {"breakeven_r": 0.0, "ignore_signal_exit": 1, "max_hold_bars": 0},
    "max_hold": {"breakeven_r": 0.0, "ignore_signal_exit": 1, "max_hold_bars": 3, "sl_atr": 30.0, "tp_atr": 30.0},
}


def _research_trades(bars, p, tpl):
    closes = [b["close"] for b in bars]
    rp = dict(p, direction_mode="long", _signal_mode="pulse")
    sig = fc.compute_signals(bars, closes, rp, family=tpl)
    ctx = bl._dataset_ctx(bars, crypto=True)
    sim = bl._simulate(bars, sig, fee_bps=bl.FEE_BPS, slippage_bps=0.0, hold_mode=True,
                       atr_arr=ctx["atr14"], sl_atr=p.get("sl_atr"), tp_atr=p.get("tp_atr"),
                       dataset_ctx=ctx, breakeven_r=p["breakeven_r"],
                       ignore_signal_exit=p["ignore_signal_exit"], max_hold_bars=p["max_hold_bars"],
                       funding_rate_8h=0.0)
    return [(t["entry_bar"], t["exit_bar"], t["direction"], round(t["net_pnl"], 6))
            for t in sim[2].trades_detail]


def _delivered_trades(inst, bars, p, warm):
    """Bar-by-bar harness: signal on close i -> fill at open i+1; stops intrabar."""
    opens = [b["open"] for b in bars]
    out, pos = [], None
    f = bl.FEE_BPS * 1e-4
    for i in range(warm, len(bars) - 1):
        hist = {"1h": bars[: i + 1]}
        if pos is None:
            d = inst.compute(hist, bars[i]["close"], p)
            if d.action == "LONG":
                pos = {"eb": i + 1, "px": opens[i + 1], "sl": d.sl_pct, "tp": d.tp_pct}
            continue
        if i < pos["eb"]:
            continue
        b, px, xpx = bars[i], pos["px"], None
        if pos["sl"] and b["low"] <= px * (1 - pos["sl"]):
            xpx, xb = min(b["open"], px * (1 - pos["sl"])), i
        elif pos["tp"] and b["high"] >= px * (1 + pos["tp"]):
            xpx, xb = max(b["open"], px * (1 + pos["tp"])), i
        else:
            ex, _ = inst.evaluate_exit({"entry_price": px}, b["close"], hist,
                                       (i + 1 - pos["eb"]) * 3600, p)
            if ex:
                xpx, xb = opens[i + 1], i + 1
        if xpx is not None:
            out.append((pos["eb"], xb, 1, round(xpx / px - 1 - 2 * f, 6)))  # unlevered
            pos = None
    return out


def _BARS():
    return d145._make_bars(400, drift_fn=lambda i: 0.012 * math.sin(i / 5.0) + 0.0008)


class TestD146DeliverPnlReconcile(d145.TestD145MultifactorDelivery):
    # do not re-run inherited d145 tests
    test_1_refuses_missing_stamp_banned_and_unknown_factors = None
    test_2_package_all_three_families_and_exact_signal_parity = None
    test_3_schema_non_scalar_types_and_snapshot_unknown_and_backfill = None

    def _pkg(self, tpl, extra):
        e = self._entry(tpl, extra_params=extra)
        outdir = deliver.package(e, state=self._stamp(e))
        self.assertIsNotNone(outdir)
        src = (outdir / "entry.py").read_text(encoding="utf-8")
        mod = types.ModuleType(f"_d146_{tpl}")
        exec(compile(src, str(outdir / "entry.py"), "exec"), mod.__dict__)  # noqa: S102
        return e, src, mod.StrategyEntry()

    def test_1_package_has_simulate_and_manifest_template(self):
        for tpl in FAMILIES:
            e, src, inst = self._pkg(tpl, None)
            self.assertTrue(callable(getattr(inst, "simulate", None)))
            outdir = deliver.D_DELIVER / deliver._id_of(e["spec"]) / "v1"
            m = __import__("json").loads((outdir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m.get("template"), tpl)

    def test_2_live_decision_atr_and_leverage_match_engine(self):
        bars = _BARS()
        for tpl in FAMILIES:
            e, _, inst = self._pkg(tpl, None)
            p = dict(e["spec"]["params"])
            ctx = bl._dataset_ctx(bars, crypto=True)
            i = 80
            px = bars[i]["open"]
            rel = min(max(ctx["atr14"][i - 1] / px, 0.002), 0.15)
            sl, tp, _, lev = inst._risk(bars[:i], px, p)
            self.assertAlmostEqual(sl, round(1.5 * rel, 6), places=9)
            self.assertAlmostEqual(tp, round(3.0 * rel, 6), places=9)
            self.assertAlmostEqual(lev, round(min(100.0, max(0.1, 0.025 / sl)), 6), places=9)

    def test_3_live_sig_matches_engine_pulse(self):
        bars = _BARS()
        closes = [b["close"] for b in bars]
        for tpl in FAMILIES:
            e, _, inst = self._pkg(tpl, None)
            p = dict(e["spec"]["params"])
            r_sig = fc.compute_signals(bars, closes, dict(p, direction_mode="long", _signal_mode="pulse"), family=tpl)
            self.assertEqual(inst._sig(closes, bars, p), r_sig)

    def test_4_reconcile_trade_by_trade(self):
        bars = _BARS()
        seen_be = False
        for tpl in FAMILIES:
            for case, ex in EXIT_CASES.items():
                with self.subTest(tpl=tpl, case=case):
                    e, _, inst = self._pkg(tpl, dict(ex, direction_mode="long"))
                    p = dict(e["spec"]["params"])
                    d = inst.simulate(bars)
                    spec = dict(e["spec"], params=dict(p, direction_mode="long"))
                    r = bl.run_backtest(bars, spec, mode="full")["trades_detail"]
                    self.assertGreater(len(r), 0)
                    key = lambda t: (t["entry_bar"], t["exit_bar"], t["direction"], t["exit_kind"],
                                     t["net_pnl"], t["fee"], t["leverage"])
                    self.assertEqual([key(t) for t in d], [key(t) for t in r])
                    kinds = {t["exit_kind"] for t in r}
                    if case == "breakeven" and "breakeven" in kinds:
                        seen_be = True
                    if case == "max_hold":
                        self.assertIn("time_stop", kinds)
        self.assertTrue(seen_be, "breakeven scenario never triggered the BE line")

    def test_5_live_breakeven_exit(self):
        bars = _BARS()
        e, _, inst = self._pkg("factor_combo", {"breakeven_r": 0.5, "ignore_signal_exit": 1})
        p = dict(e["spec"]["params"])
        entry = bars[70]["close"]
        hist = bars[:70] + [dict(b) for b in bars[70:75]]
        hist[72]["high"] = entry * 1.2
        ok, why = inst.evaluate_exit({"entry_price": entry, "sl_pct": 0.01}, entry * 1.0001,
                                     {"1h": hist}, 5 * 3600, p)
        self.assertTrue(ok)
        self.assertIn("breakeven", why)

if __name__ == "__main__":
    unittest.main(verbosity=2)
