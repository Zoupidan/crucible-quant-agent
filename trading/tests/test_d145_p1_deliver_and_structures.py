#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-145 Wave 1 unit tests:
1. Unblocked multi-factor delivery (`factor_combo`, `factor_rank`, `factor_consensus`)
   with gate-stamp enforcement, factors_snapshot.json, and exact signal parity.
2. Three strictly causal high-order factors (`pair_spread_zscore`, `oi_price_divergence`,
   `basis_mean_reversion`) with accuracy, future-mutation causality, and fallback checks.
3. Opt-in `event_gate` (`funding_extreme`, `session_open`, `pair_divergence`, `vol_breakout`)
   causality and legacy key-preservation checks.
"""
import csv
import datetime as dt
import json
import math
import socket
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "agent"
for _p in (str(AGENT), str(AGENT / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config  # noqa: E402
import deliver  # noqa: E402
import factor_combo as fc  # noqa: E402
import params  # noqa: E402
import population  # noqa: E402
import signal_sandbox as sb  # noqa: E402
import template_breaker  # noqa: E402


def _block_real_sockets(*args, **kwargs):
    raise AssertionError("Real network socket access is forbidden in unit tests")


def _iso(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M+00:00")


def _stub_bnk():
    if "backend.strategies._contract" in sys.modules:
        return
    backend = types.ModuleType("backend")
    strategies = types.ModuleType("backend.strategies")
    contract = types.ModuleType("backend.strategies._contract")

    class BaseStrategyEntry:
        pass

    class StrategyDecision:
        def __init__(self, **kw):
            self.__dict__.update(kw)

    contract.BaseStrategyEntry = BaseStrategyEntry
    contract.StrategyDecision = StrategyDecision
    strategies._contract = contract
    backend.strategies = strategies
    sys.modules["backend"] = backend
    sys.modules["backend.strategies"] = strategies
    sys.modules["backend.strategies._contract"] = contract


class _SocketGuardMixin:
    def _enable_socket_guard(self):
        p1 = mock.patch.object(socket, "create_connection", side_effect=_block_real_sockets)
        p2 = mock.patch.object(socket.socket, "connect", side_effect=_block_real_sockets)
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)


def _make_bars(n=90, start=None, base_px=100.0, step_hours=1, drift_fn=None):
    t0 = start or dt.datetime(2026, 3, 1, 0, 0, tzinfo=dt.timezone.utc)
    bars = []
    px = base_px
    for i in range(n):
        t = t0 + dt.timedelta(hours=step_hours * i)
        ret = drift_fn(i) if drift_fn else (0.004 * math.sin(i / 4.0) + 0.0005)
        px = round(max(1.0, px * (1.0 + ret)), 6)
        bars.append({
            "ts": _iso(t),
            "open": round(px * 0.999, 6),
            "high": round(px * 1.005, 6),
            "low": round(px * 0.995, 6),
            "close": px,
            "volume": 1000.0 + i * 15.0,
            "taker_buy": 520.0 + (i % 5) * 30.0,
        })
    return bars


_METRICS = {
    "profit_factor": 1.9, "win_rate": 0.48, "avg_win": 0.05,
    "avg_loss": -0.02, "trades": 240, "trades_per_year": 160,
    "avg_hold_days": 1.8, "sharpe": 1.6, "oos_sharpe": 1.1,
    "oos_total_return": 0.35, "max_drawdown": -0.22, "is_sharpe": 1.7,
    "perm_p": 0.02, "excess_sharpe": 0.7, "bh_sharpe": 0.9,
    "flips_negative": False, "exit_review": {},
}


class TestD145MultifactorDelivery(unittest.TestCase, _SocketGuardMixin):
    def setUp(self):
        self._enable_socket_guard()
        _stub_bnk()
        self.tmp = tempfile.TemporaryDirectory(prefix="d145_deliver_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.deliver_dir = self.root / "deliver"
        self.sig_dir = self.root / "signals_custom"
        self.sig_dir.mkdir(parents=True, exist_ok=True)
        self.rej_file = self.root / "template_rejection.json"
        self.rej_file.write_text(json.dumps({"banned": [], "rejections": {}}), encoding="utf-8")

        # Register a clean custom signal in temporary signals_custom
        (self.sig_dir / "custom_mom_v1.py").write_text(
            "def signal(closes, highs, lows, volumes, p):\n"
            "    lb = int(p.get('lookback', 5))\n"
            "    return [1 if i >= lb and closes[i] > closes[i - lb] else (-1 if i >= lb and closes[i] < closes[i - lb] else 0) for i in range(len(closes))]\n",
            encoding="utf-8",
        )
        reg = {
            "custom_mom_v1": {
                "file": "custom_mom_v1.py",
                "params": [{"name": "lookback", "default": 5, "low": 2, "high": 30, "is_int": True}],
                "sig_args": 5,
            }
        }
        (self.sig_dir / "registry.json").write_text(json.dumps(reg), encoding="utf-8")

        for patcher in (
            mock.patch.object(deliver, "D_DELIVER", self.deliver_dir),
            mock.patch.object(config, "D_DELIVER", self.deliver_dir),
            mock.patch.object(sb, "signals_dir", return_value=str(self.sig_dir)),
            mock.patch.object(template_breaker, "REJECTION_FILE", self.rej_file),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

        sb._CACHE.clear()
        fc.clear_factor_caches()
        fc.invalidate_known_cache()
        self.addCleanup(sb._CACHE.clear)
        self.addCleanup(fc.clear_factor_caches)
        self.addCleanup(fc.invalidate_known_cache)

    def _entry(self, tpl, extra_params=None, factors=None):
        p = {
            "factors": factors or [
                {"name": "sma_cross", "weight": 0.6, "direction": 1, "params": {"fast": 5, "slow": 18}},
                {"name": "custom_mom_v1", "weight": 0.4, "direction": 1, "params": {"lookback": 6}},
            ],
            "method": "weighted_score",
            "score_threshold": 0.4,
            "z_window": 20,
            "state_gate": None,
            "direction_mode": "dual",
            "sl_atr": 1.5,
            "tp_atr": 3.0,
            "breakeven_r": 1.0,
            "ignore_signal_exit": 0,
            "max_hold_bars": 48,
        }
        if tpl == "factor_consensus":
            p["consensus_q"] = 0.75
        if extra_params:
            p.update(extra_params)
        spec = {"template": tpl, "symbol": "ETHUSDT", "tf": "1h", "params": p}
        return population.entry(spec, dict(_METRICS), status="validated", cycle=42)

    def _stamp(self, entry, sharpe=0.9, ret=0.25):
        return {"locked_tested": {population.key_of(entry["spec"]): {
            "locked_sharpe": sharpe, "locked_return": ret}}}

    def test_1_refuses_missing_stamp_banned_and_unknown_factors(self):
        for tpl in ("factor_combo", "factor_rank", "factor_consensus"):
            e = self._entry(tpl)
            self.assertIsNone(deliver.package(e, state={}), f"{tpl} without stamp must be refused")
            self.assertIsNone(
                deliver.package(e, state=self._stamp(e, sharpe=-0.1, ret=0.1)),
                f"{tpl} with failing stamp must be refused",
            )

        # Banned factor inside combo
        self.rej_file.write_text(json.dumps({"banned": ["sma_cross"], "rejections": {}}), encoding="utf-8")
        e_banned = self._entry("factor_combo")
        self.assertIsNone(deliver.package(e_banned, state=self._stamp(e_banned)))

        # Unknown / unloaded factor
        self.rej_file.write_text(json.dumps({"banned": [], "rejections": {}}), encoding="utf-8")
        e_unknown = self._entry(
            "factor_combo",
            factors=[
                {"name": "nonexistent_factor_xyz", "weight": 0.5, "direction": 1},
                {"name": "sma_cross", "weight": 0.5, "direction": 1},
            ],
        )
        self.assertIsNone(deliver.package(e_unknown, state=self._stamp(e_unknown)))

    def test_2_package_all_three_families_and_exact_signal_parity(self):
        bars = _make_bars(140)
        closes = [b["close"] for b in bars]

        for tpl in ("factor_combo", "factor_rank", "factor_consensus"):
            with self.subTest(tpl=tpl):
                e = self._entry(tpl, extra_params={"event_gate": "session_open"})
                st = self._stamp(e)
                outdir = deliver.package(e, state=st)
                self.assertIsNotNone(outdir)
                self.assertTrue((outdir / "manifest.json").is_file())
                self.assertTrue((outdir / "entry.py").is_file())
                self.assertTrue((outdir / "factors_snapshot.json").is_file())

                manifest = json.loads((outdir / "manifest.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["version"], "v1")
                self.assertEqual(manifest["research_key"], population.key_of(e["spec"]))
                self.assertEqual(manifest["param_schema"]["factors"]["type"], "array")
                self.assertIn("session_open", manifest["description"])
                self.assertIn("ATR止损", manifest["description"])

                snap = json.loads((outdir / "factors_snapshot.json").read_text(encoding="utf-8"))
                kinds = {f["name"]: f for f in snap["factors"]}
                self.assertEqual(kinds["sma_cross"]["kind"], "builtin")
                self.assertEqual(kinds["custom_mom_v1"]["kind"], "custom")
                self.assertEqual(kinds["custom_mom_v1"]["file"], "custom_mom_v1.py")
                self.assertEqual(kinds["custom_mom_v1"]["sig_args"], 5)
                self.assertIn("def signal(", kinds["custom_mom_v1"]["source_code"])

                src = (outdir / "entry.py").read_text(encoding="utf-8")
                self.assertNotIn("\r", src)
                mod = types.ModuleType(f"_delivered_{tpl}")
                exec(compile(src, str(outdir / "entry.py"), "exec"), mod.__dict__)  # noqa: S102
                inst = mod.StrategyEntry()
                self.assertEqual(inst.VERSION, "v1")
                self.assertEqual(inst.TEMPLATE, tpl)
                self.assertGreaterEqual(inst.WARM, 60)
                self.assertEqual(inst.RESEARCH_KEY, population.key_of(e["spec"]))

                # Bit-for-bit parity with factor_combo.compute_signals(..., direction_mode="long")
                p = dict(e["spec"]["params"])
                d_sig = inst._sig(closes, bars, p)
                r_sig = fc.compute_signals(bars, closes, dict(p, direction_mode="long", _signal_mode="pulse"), family=tpl)  # D-146
                self.assertEqual(d_sig, r_sig)

                # Test compute() and evaluate_exit()
                hold_dec = inst.compute({"1h": bars[:10]}, closes[9], p)
                self.assertEqual(hold_dec.action, "HOLD")

                with mock.patch.object(inst, "_sig", return_value=[0] * (len(bars) - 1) + [1]):
                    long_dec = inst.compute({"1h": bars}, closes[-1], p)
                    self.assertEqual(long_dec.action, "LONG")
                    self.assertIsNotNone(long_dec.sl_pct)
                    self.assertIsNotNone(long_dec.tp_pct)

                with mock.patch.object(inst, "_sig", return_value=[1] * (len(bars) - 1) + [-1]):  # D-146 hold: reverse pulse exits
                    should_exit, reason = inst.evaluate_exit(
                        {"entry_price": closes[-2]}, closes[-1], {"1h": bars}, 3600, p
                    )
                    self.assertTrue(should_exit)
                    self.assertIn("signal exit", reason)

                    # ignore_signal_exit suppresses signal exit
                    no_exit, _ = inst.evaluate_exit(
                        {"entry_price": closes[-2]}, closes[-1], {"1h": bars}, 3600,
                        dict(p, ignore_signal_exit=1),
                    )
                    self.assertFalse(no_exit)

                    # max_hold_bars triggers exit even if ignore_signal_exit=1
                    mh_exit, mh_reason = inst.evaluate_exit(
                        {"entry_price": closes[-2]}, closes[-1], {"1h": bars}, 48 * 3600,
                        dict(p, ignore_signal_exit=1),
                    )
                    self.assertTrue(mh_exit)
                    self.assertIn("max_hold_bars", mh_reason)

    def test_3_schema_non_scalar_types_and_snapshot_unknown_and_backfill(self):
        schema = deliver._param_schema("factor_combo", {
            "factors": [{"name": "sma_cross"}],
            "risk_filters": {"max_dd": 0.2},
            "flag": True,
            "z_window": 20,
            "score_threshold": 0.5,
            "state_gate": "trend_up",
        })
        self.assertEqual(schema["factors"]["type"], "array")
        self.assertEqual(schema["risk_filters"]["type"], "object")
        self.assertEqual(schema["flag"]["type"], "boolean")
        self.assertEqual(schema["z_window"]["type"], "integer")
        self.assertEqual(schema["score_threshold"]["type"], "number")
        self.assertEqual(schema["state_gate"]["type"], "string")

        snap = deliver._collect_multifactor_snapshot({
            "template": "factor_combo", "symbol": "ETHUSDT", "tf": "1h",
            "params": {"factors": [{"name": "totally_unknown_factor"}]},
        })
        self.assertEqual(snap["factors"][0]["kind"], "unknown")

        e = self._entry("factor_rank")
        done, failed = deliver.backfill([e], state=self._stamp(e))
        self.assertEqual(done, [e["key"]])
        self.assertEqual(failed, [])


class TestD145HighOrderFactorsAndEventGate(unittest.TestCase, _SocketGuardMixin):
    def setUp(self):
        self._enable_socket_guard()
        self.tmp = tempfile.TemporaryDirectory(prefix="d145_factors_")
        self.addCleanup(self.tmp.cleanup)
        self.data_dir = Path(self.tmp.name) / "data"
        (self.data_dir / "crypto_perp" / "1h").mkdir(parents=True, exist_ok=True)
        (self.data_dir / "flow" / "oi" / "1h").mkdir(parents=True, exist_ok=True)
        (self.data_dir / "basis" / "4h").mkdir(parents=True, exist_ok=True)
        (self.data_dir / "funding").mkdir(parents=True, exist_ok=True)
        p_data = mock.patch.object(config, "D_DATA", self.data_dir)
        p_data.start()
        self.addCleanup(p_data.stop)

        fc.clear_factor_caches()
        fc._FUNDING_CACHE.clear()
        fc.invalidate_known_cache()
        self.addCleanup(fc.clear_factor_caches)
        self.addCleanup(fc._FUNDING_CACHE.clear)
        self.addCleanup(fc.invalidate_known_cache)

    def test_1_registration_and_bounds(self):
        for name in ("pair_spread_zscore", "oi_price_divergence", "basis_mean_reversion"):
            self.assertIn(name, params.BOUNDS)
            self.assertIn(name, params.COMBO_COMPONENTS)
            self.assertIn(name, fc._BUILTIN_FACTORS)
            self.assertIsNotNone(fc.get_factor_fn(name))
            self.assertIn(name, fc.known_factor_names())
            self.assertIn(name, fc.available_factors())
        self.assertEqual(params.BOUNDS["pair_spread_zscore"], [("lookback", 12, 96, True)])
        self.assertEqual(params.BOUNDS["oi_price_divergence"], [("lookback", 4, 48, True)])
        self.assertEqual(params.BOUNDS["basis_mean_reversion"], [("lookback", 6, 48, True)])

    def test_2_pair_spread_zscore_accuracy_causality_and_fallback(self):
        t0 = dt.datetime(2026, 3, 1, 0, 0, tzinfo=dt.timezone.utc)
        btc_bars = _make_bars(60, start=t0, base_px=50000.0, drift_fn=lambda i: 0.002)
        eth_bars = _make_bars(
            60, start=t0, base_px=2500.0,
            drift_fn=lambda i: 0.002 + (0.025 if i == 30 else -0.005 * math.sin(i / 3.0)),
        )
        # Write BTCUSDT.csv for disk loading verification
        with open(self.data_dir / "crypto_perp" / "1h" / "BTCUSDT.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["ts", "open", "high", "low", "close", "volume"])
            w.writeheader()
            for b in btc_bars:
                w.writerow({k: b[k] for k in ("ts", "open", "high", "low", "close", "volume")})

        eth_closes = [b["close"] for b in eth_bars]
        out_disk = fc.pair_spread_zscore(
            eth_closes, {"_symbol": "ETHUSDT", "_tf": "1h", "lookback": 12}, rows=eth_bars
        )
        self.assertEqual(len(out_disk), 60)
        self.assertTrue(any(abs(x) > 1e-6 for x in out_disk))

        # Manual rolling z-score check at bar 30
        spreads = [math.log(eth_bars[j]["close"] / btc_bars[j]["close"]) for j in range(19, 31)]
        m = sum(spreads) / 12.0
        sd = math.sqrt(sum((x - m) ** 2 for x in spreads) / 12.0)
        self.assertAlmostEqual(out_disk[30], (spreads[-1] - m) / sd, places=8)

        # Future mutation causality invariance
        cut = 28
        eth_mut = [dict(b) for b in eth_bars]
        btc_mut = [dict(b) for b in btc_bars]
        eth_closes_mut = list(eth_closes)
        for j in range(cut + 1, 60):
            eth_closes_mut[j] = eth_closes[j] * 2.5
            eth_mut[j]["close"] = eth_closes_mut[j]
            btc_mut[j]["close"] = btc_bars[j]["close"] * 0.4
        out_inj = fc.pair_spread_zscore(
            eth_closes, {"_symbol": "ETHUSDT", "_ref_rows": btc_bars, "lookback": 12}, rows=eth_bars
        )
        out_mut = fc.pair_spread_zscore(
            eth_closes_mut, {"_symbol": "ETHUSDT", "_ref_rows": btc_mut, "lookback": 12}, rows=eth_mut
        )
        self.assertEqual(out_inj[:cut + 1], out_mut[:cut + 1])
        self.assertNotEqual(out_inj[cut + 1:], out_mut[cut + 1:])

        # Fallbacks: sym == ref_sym, missing CSV, coverage < 80%
        self.assertEqual(
            fc.pair_spread_zscore([b["close"] for b in btc_bars], {"_symbol": "BTCUSDT", "_tf": "1h"}, rows=btc_bars),
            [0.0] * 60,
        )
        self.assertEqual(
            fc.pair_spread_zscore(eth_closes, {"_symbol": "SOLUSDT", "_tf": "1h"}, rows=eth_bars),
            [0.0] * 60,
        )
        self.assertEqual(
            fc.pair_spread_zscore(eth_closes, {"_symbol": "ETHUSDT", "_ref_rows": btc_bars[:10]}, rows=eth_bars),
            [0.0] * 60,
        )

    def test_3_oi_price_divergence_accuracy_causality_and_fallback(self):
        t0 = dt.datetime(2026, 3, 1, 0, 0, tzinfo=dt.timezone.utc)
        bars = _make_bars(48, start=t0, base_px=100.0)
        closes = [b["close"] for b in bars]
        oi_rows = [
            {"ts": b["ts"], "oi": round(10000.0 * (1.0 + 0.005 * ((i % 6) - 2) + 0.003 * i), 4)}
            for i, b in enumerate(bars)
        ]
        with open(self.data_dir / "flow" / "oi" / "1h" / "ETHUSDT.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["ts", "oi"])
            w.writeheader()
            w.writerows(oi_rows)

        out = fc.oi_price_divergence(closes, {"_symbol": "ETHUSDT", "_tf": "1h", "lookback": 6}, rows=bars)
        self.assertEqual(len(out), 48)
        expected_20 = (closes[20] / closes[14] - 1.0) - (oi_rows[20]["oi"] / oi_rows[14]["oi"] - 1.0)
        self.assertAlmostEqual(out[20], expected_20, places=9)

        # Future mutation causality invariance
        cut = 22
        bars_mut = [dict(b) for b in bars]
        closes_mut = list(closes)
        oi_mut = [dict(r) for r in oi_rows]
        for j in range(cut + 1, 48):
            closes_mut[j] = closes[j] * 1.8
            bars_mut[j]["close"] = closes_mut[j]
            oi_mut[j]["oi"] = oi_rows[j]["oi"] * 0.5
        out_inj = fc.oi_price_divergence(closes, {"_symbol": "ETHUSDT", "_oi_rows": oi_rows, "lookback": 6}, rows=bars)
        out_mut = fc.oi_price_divergence(closes_mut, {"_symbol": "ETHUSDT", "_oi_rows": oi_mut, "lookback": 6}, rows=bars_mut)
        self.assertEqual(out_inj[:cut + 1], out_mut[:cut + 1])
        self.assertNotEqual(out_inj[cut + 1:], out_mut[cut + 1:])

        # Missing / low coverage fallback -> [0.0]*n
        self.assertEqual(
            fc.oi_price_divergence(closes, {"_symbol": "MISSINGUSDT", "_tf": "1h"}, rows=bars),
            [0.0] * 48,
        )
        self.assertEqual(
            fc.oi_price_divergence(closes, {"_symbol": "ETHUSDT", "_oi_rows": oi_rows[:5]}, rows=bars),
            [0.0] * 48,
        )

    def test_4_basis_mean_reversion_accuracy_causality_and_fallback(self):
        t0 = dt.datetime(2026, 3, 1, 0, 0, tzinfo=dt.timezone.utc)
        bars = _make_bars(32, start=t0, base_px=100.0, step_hours=4)
        closes = [b["close"] for b in bars]
        basis_rows = [
            {"ts": b["ts"], "basis_pct": round(0.05 * math.sin(i / 2.5) + (0.4 if i == 20 else 0.0), 6)}
            for i, b in enumerate(bars)
        ]
        with open(self.data_dir / "basis" / "4h" / "ETHUSDT.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["ts", "basis_pct"])
            w.writeheader()
            w.writerows(basis_rows)

        out = fc.basis_mean_reversion(closes, {"_symbol": "ETHUSDT", "_tf": "4h", "lookback": 8}, rows=bars)
        self.assertEqual(len(out), 32)
        win = [basis_rows[j]["basis_pct"] for j in range(13, 21)]
        m = sum(win) / 8.0
        sd = math.sqrt(sum((x - m) ** 2 for x in win) / 8.0)
        self.assertAlmostEqual(out[20], (win[-1] - m) / sd, places=8)

        # Future mutation causality invariance
        cut = 18
        basis_mut = [dict(r) for r in basis_rows]
        for j in range(cut + 1, 32):
            basis_mut[j]["basis_pct"] = basis_rows[j]["basis_pct"] + 2.5
        out_inj = fc.basis_mean_reversion(closes, {"_symbol": "ETHUSDT", "_basis_rows": basis_rows, "lookback": 8}, rows=bars)
        out_mut = fc.basis_mean_reversion(closes, {"_symbol": "ETHUSDT", "_basis_rows": basis_mut, "lookback": 8}, rows=bars)
        self.assertEqual(out_inj[:cut + 1], out_mut[:cut + 1])
        self.assertNotEqual(out_inj[cut + 1:], out_mut[cut + 1:])

        # Missing / low coverage fallback -> [0.0]*n
        self.assertEqual(
            fc.basis_mean_reversion(closes, {"_symbol": "MISSINGUSDT", "_tf": "4h"}, rows=bars),
            [0.0] * 32,
        )
        self.assertEqual(
            fc.basis_mean_reversion(closes, {"_symbol": "ETHUSDT", "_basis_rows": basis_rows[:4]}, rows=bars),
            [0.0] * 32,
        )

    def test_5_event_gate_normalization_legacy_preservation_and_causality(self):
        base_factors = [
            {"name": "sma_cross", "weight": 0.5, "direction": 1, "params": {"fast": 5, "slow": 15}},
            {"name": "momentum", "weight": 0.5, "direction": 1, "params": {"lookback": 8, "threshold": 0.01}},
        ]
        n_legacy = params.normalize("factor_combo", {"factors": base_factors})
        self.assertNotIn("event_gate", n_legacy)
        n_none = params.normalize("factor_combo", {"factors": base_factors, "event_gate": None})
        self.assertNotIn("event_gate", n_none)
        n_bad = params.normalize("factor_combo", {"factors": base_factors, "event_gate": "bogus_gate"})
        self.assertNotIn("event_gate", n_bad)
        self.assertEqual(params.jsonable_key(n_legacy), params.jsonable_key(n_none))

        n_sess = params.normalize("factor_combo", {"factors": base_factors, "event_gate": "session_open"})
        self.assertEqual(n_sess["event_gate"], "session_open")
        muts = params.mutate("factor_combo", n_sess, rng=__import__("random").Random(7), n=5)
        self.assertTrue(all(m.get("event_gate") == "session_open" for m in muts))

        # Test all 4 event gates on compute_signals
        t0 = dt.datetime(2026, 3, 1, 0, 0, tzinfo=dt.timezone.utc)
        bars = _make_bars(80, start=t0, base_px=100.0, step_hours=1)
        closes = [b["close"] for b in bars]
        # Make bar 45 a huge vol breakout bar
        bars[45]["high"] = bars[44]["close"] * 1.15
        bars[45]["low"] = bars[44]["close"] * 0.85

        # Reference BTC bars for pair_divergence gate
        btc_bars = _make_bars(80, start=t0, base_px=50000.0, step_hours=1, drift_fn=lambda i: 0.001)
        # Funding CSV for funding_extreme gate
        f_start = t0 - dt.timedelta(hours=8 * 20)
        with open(self.data_dir / "funding" / "ETHUSDT.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["ts", "funding_rate"])
            w.writeheader()
            for i in range(60):
                ft = f_start + dt.timedelta(hours=8 * i)
                rate = 0.0001 if i != 28 else 0.003
                w.writerow({"ts": _iso(ft), "funding_rate": f"{rate:.6f}"})

        # 1) session_open
        sig_sess = fc.compute_signals(bars, closes, {
            "factors": base_factors, "score_threshold": 0.1, "event_gate": "session_open",
        })
        for i, b in enumerate(bars):
            hr = dt.datetime.fromisoformat(b["ts"]).hour
            if hr not in (0, 1, 7, 8, 13, 14):
                self.assertEqual(sig_sess[i], 0)

        # 2) vol_breakout (causal check + bar 45 allowed)
        sig_vb = fc.compute_signals(bars, closes, {
            "factors": base_factors, "score_threshold": 0.1, "event_gate": "vol_breakout",
        })
        bars_mut = [dict(b) for b in bars]
        closes_mut = list(closes)
        for j in range(50, 80):
            closes_mut[j] = closes[j] * 1.9
            bars_mut[j]["close"] = closes_mut[j]
            bars_mut[j]["high"] = closes_mut[j] * 1.2
            bars_mut[j]["low"] = closes_mut[j] * 0.8
        sig_vb_mut = fc.compute_signals(bars_mut, closes_mut, {
            "factors": base_factors, "score_threshold": 0.1, "event_gate": "vol_breakout",
        })
        self.assertEqual(sig_vb[:50], sig_vb_mut[:50])

        # 3) pair_divergence (only bars with |pair_spread_zscore| >= 1.5 allowed)
        p_pd = {
            "_symbol": "ETHUSDT", "_tf": "1h", "_ref_rows": btc_bars,
            "factors": base_factors, "score_threshold": 0.1, "event_gate": "pair_divergence",
        }
        sig_pd = fc.compute_signals(bars, closes, p_pd)
        z_pd = fc.pair_spread_zscore(closes, p_pd, bars)
        for i, zv in enumerate(z_pd):
            if abs(zv) < 1.5:
                self.assertEqual(sig_pd[i], 0)

        # 4) funding_extreme (causal + masks non-extreme bars)
        sig_fe = fc.compute_signals(bars, closes, {
            "_symbol": "ETHUSDT", "_tf": "1h",
            "factors": base_factors, "score_threshold": 0.1, "event_gate": "funding_extreme",
        })
        self.assertEqual(len(sig_fe), len(bars))
        # Early bars before spike have constant 0.0001 < 0.0005 and <= p85 -> must be 0
        self.assertTrue(all(v == 0 for v in sig_fe[:20]))


if __name__ == "__main__":
    unittest.main()
