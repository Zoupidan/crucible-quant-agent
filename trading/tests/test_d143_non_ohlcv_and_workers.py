#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-143 Wave 2 unit tests: non-OHLCV built-in factors, signal_sandbox aux support & AST security,
and worker_pipeline multi-TF/template/modern-exit/AlphaMiner unshackling.
"""
import ast
import csv
import datetime as dt
import json
import os
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "agent"
for _p in (str(AGENT), str(AGENT / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config  # noqa: E402
import factor_combo as fc  # noqa: E402
import params  # noqa: E402
import signal_sandbox as sb  # noqa: E402
import worker_pipeline as wp  # noqa: E402


def _block_real_sockets(*args, **kwargs):
    raise AssertionError("Real network socket access is forbidden in unit tests")


def _iso(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M+00:00")


class _SocketGuardMixin:
    def _enable_socket_guard(self):
        p1 = mock.patch.object(socket, "create_connection", side_effect=_block_real_sockets)
        p2 = mock.patch.object(socket.socket, "connect", side_effect=_block_real_sockets)
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)


class TestD143NonOhlcvFactors(unittest.TestCase, _SocketGuardMixin):
    def setUp(self):
        self._enable_socket_guard()
        self.tmp = tempfile.TemporaryDirectory(prefix="d143_factors_")
        self.addCleanup(self.tmp.cleanup)
        self.data_dir = Path(self.tmp.name) / "data"
        (self.data_dir / "funding").mkdir(parents=True, exist_ok=True)
        (self.data_dir / "crypto_perp" / "1h").mkdir(parents=True, exist_ok=True)
        self._p_data = mock.patch.object(config, "D_DATA", self.data_dir)
        self._p_data.start()
        self.addCleanup(self._p_data.stop)
        fc._FUNDING_CACHE.clear()
        fc.clear_factor_caches()
        fc.invalidate_known_cache()
        self.addCleanup(fc.clear_factor_caches)
        self.addCleanup(fc._FUNDING_CACHE.clear)
        self.addCleanup(fc.invalidate_known_cache)

    def _write_funding_csv(self, sym: str, start: dt.datetime, count: int, tamper_from=None):
        rows = []
        for i in range(count):
            t = start + dt.timedelta(hours=8 * i)
            rate = 0.0001 * ((i % 7) - 3) + 0.00005 * i
            if tamper_from is not None and t >= tamper_from:
                rate = 0.85
            rows.append({"ts": _iso(t), "funding_rate": f"{rate:.8f}"})
        p = self.data_dir / "funding" / f"{sym}.csv"
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["ts", "funding_rate"])
            w.writeheader()
            w.writerows(rows)
        fc._FUNDING_CACHE.clear()
        return rows

    def _make_hourly_bars(self, n: int = 72, start=None, base_px: float = 100.0):
        t0 = start or dt.datetime(2026, 2, 1, 0, 0, tzinfo=dt.timezone.utc)
        bars = []
        px = base_px
        for i in range(n):
            t = t0 + dt.timedelta(hours=i)
            px = round(px * (1.0 + 0.003 * ((i % 5) - 2) + 0.001), 6)
            bars.append({
                "ts": _iso(t),
                "open": px * 0.999,
                "high": px * 1.004,
                "low": px * 0.996,
                "close": px,
                "volume": 1000.0 + i * 10.0,
                "taker_buy": 520.0 + (i % 3) * 40.0,
            })
        return bars

    def test_1_registration_and_bounds(self):
        for name in ("funding_crowding", "funding_momentum", "session_open_drift", "btc_lead_lag"):
            self.assertIn(name, params.BOUNDS)
            self.assertIn(name, params.COMBO_COMPONENTS)
            self.assertIsNotNone(fc.get_factor_fn(name))
            self.assertIn(name, fc.available_factors())
            self.assertTrue(fc.factor_exists(name))
            self.assertEqual(fc._factor_needs(fc.get_factor_fn(name)), 2)

        self.assertEqual(params.BOUNDS["funding_momentum"],
                         [("fast_periods", 1, 6, True), ("slow_periods", 6, 30, True)])
        self.assertEqual(params.BOUNDS["session_open_drift"],
                         [("session_utc", 0, 23, True), ("window_hours", 1, 6, True), ("lookback", 3, 24, True)])
        self.assertEqual(params.BOUNDS["btc_lead_lag"],
                         [("lookback", 2, 24, True), ("lag_bars", 1, 6, True)])

    def test_2_funding_momentum_causality_and_fail_closed(self):
        t0 = dt.datetime(2026, 2, 1, 0, 0, tzinfo=dt.timezone.utc)
        f_start = t0 - dt.timedelta(hours=8 * 16)
        bars = self._make_hourly_bars(64, start=t0)
        closes = [b["close"] for b in bars]
        self._write_funding_csv("ETHUSDT", f_start, 30)

        out_base = fc.funding_momentum(
            closes, {"_symbol": "ETHUSDT", "fast_periods": 2, "slow_periods": 8}, rows=bars
        )
        self.assertEqual(len(out_base), len(bars))
        self.assertTrue(any(abs(x) > 1e-9 for x in out_base))

        # Tamper future settlements strictly after cut (bar 36)
        cut = 36
        cut_ts = t0 + dt.timedelta(hours=cut)
        self._write_funding_csv("ETHUSDT", f_start, 30, tamper_from=cut_ts + dt.timedelta(seconds=1))
        out_tampered = fc.funding_momentum(
            closes, {"_symbol": "ETHUSDT", "fast_periods": 2, "slow_periods": 8}, rows=bars
        )
        self.assertEqual(out_base[:cut + 1], out_tampered[:cut + 1])
        self.assertNotEqual(out_base[cut + 1:], out_tampered[cut + 1:])

        # Clamps fast_periods < slow_periods safely and handles <2 settlements gracefully
        self._write_funding_csv("SPARSE1", t0, 1)
        sparse_bars = self._make_hourly_bars(10, start=t0)
        out_one = fc.funding_momentum(
            [b["close"] for b in sparse_bars],
            {"_symbol": "SPARSE1", "fast_periods": 6, "slow_periods": 6},
            rows=sparse_bars,
        )
        self.assertEqual(out_one, [0.0] * 10)

        # Fail-closed when missing funding CSV or missing symbol or <90% coverage
        with self.assertRaises(ValueError):
            fc.funding_momentum(closes, {"_symbol": "MISSINGUSDT"}, rows=bars)
        with self.assertRaises(ValueError):
            fc.funding_momentum(closes, {}, rows=bars)
        old_bars = self._make_hourly_bars(20, start=t0 - dt.timedelta(days=40))
        with self.assertRaises(ValueError):
            fc.funding_momentum([b["close"] for b in old_bars], {"_symbol": "ETHUSDT"}, rows=old_bars)

    def test_3_session_open_drift_gating_wrap_and_causality(self):
        t0 = dt.datetime(2026, 2, 1, 0, 0, tzinfo=dt.timezone.utc)
        bars = self._make_hourly_bars(72, start=t0)
        closes = [b["close"] for b in bars]

        # Standard window [13, 16) UTC
        out_us = fc.session_open_drift(
            closes,
            {"_symbol": "NVDAUSDT", "session_utc": 13, "window_hours": 3, "lookback": 4},
            rows=bars,
        )
        self.assertEqual(len(out_us), 72)
        for i, b in enumerate(bars):
            hr = dt.datetime.fromisoformat(b["ts"]).hour
            if i < 4 or hr not in (13, 14, 15):
                self.assertEqual(out_us[i], 0.0, f"Bar {i} (hour={hr}) outside window must be 0.0")
            else:
                self.assertNotEqual(out_us[i], 0.0)

        # Midnight wrap-around [22, 02) UTC -> hours {22, 23, 0, 1}
        out_wrap = fc.session_open_drift(
            closes,
            {"_symbol": "XAGUSDT", "session_utc": 22, "window_hours": 4, "lookback": 4},
            rows=bars,
        )
        for i, b in enumerate(bars):
            hr = dt.datetime.fromisoformat(b["ts"]).hour
            if i < 4 or hr not in (22, 23, 0, 1):
                self.assertEqual(out_wrap[i], 0.0, f"Bar {i} (hour={hr}) outside wrap window must be 0.0")
            else:
                self.assertNotEqual(out_wrap[i], 0.0)

        # Future mutation invariance at cut=40
        cut = 40
        mut_bars = [dict(b) for b in bars]
        mut_closes = list(closes)
        for j in range(cut + 1, len(mut_bars)):
            mut_closes[j] = closes[j] * 2.5
            mut_bars[j]["close"] = mut_closes[j]
        out_mut = fc.session_open_drift(
            mut_closes,
            {"_symbol": "QQQUSDT", "session_utc": 13, "window_hours": 3, "lookback": 4},
            rows=mut_bars,
        )
        self.assertEqual(out_us[:cut + 1], out_mut[:cut + 1])
        self.assertNotEqual(out_us[cut + 1:], out_mut[cut + 1:])

    def test_4_btc_lead_lag_causality_and_fallbacks(self):
        t0 = dt.datetime(2026, 2, 1, 0, 0, tzinfo=dt.timezone.utc)
        btc_bars = []
        px = 50000.0
        for i in range(60):
            t = t0 + dt.timedelta(hours=i)
            px = round(px * (1.0 + 0.01 * ((i % 4) - 1)), 4)
            btc_bars.append({"ts": _iso(t), "open": px, "high": px * 1.01, "low": px * 0.99, "close": px, "volume": 5000.0})

        # Save BTCUSDT cache file to verify disk loading too
        btc_path = self.data_dir / "crypto_perp" / "1h" / "BTCUSDT.csv"
        with open(btc_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["ts", "open", "high", "low", "close", "volume"])
            w.writeheader()
            w.writerows(btc_bars)

        alt_bars = self._make_hourly_bars(60, start=t0, base_px=200.0)
        alt_closes = [b["close"] for b in alt_bars]
        out_disk = fc.btc_lead_lag(alt_closes, {"_symbol": "SOLUSDT", "_tf": "1h", "lookback": 4, "lag_bars": 2}, rows=alt_bars)
        self.assertEqual(len(out_disk), 60)
        self.assertTrue(any(abs(x) > 1e-9 for x in out_disk))

        # Exact manual check on bar 20 (lag_bars=2, lookback=4 -> btc[18]/btc[14] - alt[20]/alt[16])
        expected_20 = (btc_bars[18]["close"] / btc_bars[14]["close"] - 1.0) - (alt_closes[20] / alt_closes[16] - 1.0)
        self.assertAlmostEqual(out_disk[20], expected_20, places=10)

        # Future BTC + asset mutation after cut=30 leaves <= 30 bit-identical
        cut = 30
        btc_mut = [dict(r) for r in btc_bars]
        alt_mut = [dict(r) for r in alt_bars]
        alt_closes_mut = list(alt_closes)
        for j in range(cut + 1, 60):
            btc_mut[j]["close"] = btc_bars[j]["close"] * 3.0
            alt_closes_mut[j] = alt_closes[j] * 0.4
            alt_mut[j]["close"] = alt_closes_mut[j]
        out_base_inj = fc.btc_lead_lag(alt_closes, {"_symbol": "SOLUSDT", "_btc_rows": btc_bars, "lookback": 4, "lag_bars": 2}, rows=alt_bars)
        out_mut_inj = fc.btc_lead_lag(alt_closes_mut, {"_symbol": "SOLUSDT", "_btc_rows": btc_mut, "lookback": 4, "lag_bars": 2}, rows=alt_mut)
        self.assertEqual(out_base_inj[:cut + 1], out_mut_inj[:cut + 1])
        self.assertNotEqual(out_base_inj[cut + 1:], out_mut_inj[cut + 1:])

        # BTCUSDT itself returns zeros cleanly
        self.assertEqual(
            fc.btc_lead_lag([b["close"] for b in btc_bars], {"_symbol": "BTCUSDT", "_tf": "1h"}, rows=btc_bars),
            [0.0] * len(btc_bars),
        )
        # Missing BTC cache returns zeros cleanly
        btc_path.unlink()
        fc._BTC_SERIES_CACHE.clear()
        self.assertEqual(
            fc.btc_lead_lag(alt_closes, {"_symbol": "SOLUSDT", "_tf": "1h"}, rows=alt_bars),
            [0.0] * len(alt_bars),
        )
        # <80% coverage returns zeros cleanly
        self.assertEqual(
            fc.btc_lead_lag(alt_closes, {"_symbol": "SOLUSDT", "_btc_rows": btc_bars[:10]}, rows=alt_bars),
            [0.0] * len(alt_bars),
        )

        # End-to-end compute_signals forwards _symbol & _tf cleanly
        sig = fc.compute_signals(
            alt_bars,
            alt_closes,
            {
                "_symbol": "SOLUSDT",
                "_tf": "1h",
                "_btc_rows": btc_bars,
                "factors": [
                    {"name": "session_open_drift", "weight": 0.5, "direction": 1},
                    {"name": "btc_lead_lag", "weight": 0.5, "direction": 1},
                ],
                "score_threshold": 0.5,
                "signal_mode": "pulse",
            },
            family="factor_consensus",
        )
        self.assertEqual(len(sig), len(alt_bars))


class TestD143SignalSandboxAux(unittest.TestCase, _SocketGuardMixin):
    def setUp(self):
        self._enable_socket_guard()
        self.tmp = tempfile.TemporaryDirectory(prefix="d143_sb_")
        self.addCleanup(self.tmp.cleanup)
        self.sigdir = Path(self.tmp.name) / "signals_custom"
        self.sigdir.mkdir(parents=True, exist_ok=True)
        self._p_sig = mock.patch.object(sb, "signals_dir", return_value=str(self.sigdir))
        self._p_sig.start()
        self.addCleanup(self._p_sig.stop)
        sb._CACHE.clear()
        self.addCleanup(sb._CACHE.clear)

    def test_1_7arg_legacy_and_8arg_aux_signals(self):
        legacy_7 = (
            "def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):\n"
            "    thr = float(p.get('cvd_thr', 0.02))\n"
            "    out = [0] * len(closes)\n"
            "    for i in range(1, len(closes)):\n"
            "        if cvd_norm[i] > thr and closes[i] > closes[i - 1]:\n"
            "            out[i] = 1\n"
            "        elif cvd_norm[i] < -thr and closes[i] < closes[i - 1]:\n"
            "            out[i] = -1\n"
            "    return out\n"
        )
        schema_7 = [{"name": "cvd_thr", "default": 0.02, "low": 0.005, "high": 0.08, "is_int": False}]
        e7, k7 = sb.register("legacy_cvd_sig", legacy_7, schema_7)
        self.assertIsNotNone(e7, f"7-arg legacy register failed: {k7}")
        self.assertEqual(e7["sig_args"], 7)

        aux_8 = (
            "def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):\n"
            "    ax = aux or {}\n"
            "    f = ax.get('funding') or [0.0] * len(closes)\n"
            "    h = ax.get('utc_hour') or [0.0] * len(closes)\n"
            "    b = ax.get('btc_ret') or [0.0] * len(closes)\n"
            "    lb = int(p.get('lookback', 4))\n"
            "    out = [0] * len(closes)\n"
            "    for i in range(lb, len(closes)):\n"
            "        if h[i] >= 13 and f[i] < 0.001 and b[i] > 0.0 and closes[i] > closes[i - lb]:\n"
            "            out[i] = 1\n"
            "        elif h[i] >= 13 and f[i] > 0.001 and b[i] < 0.0:\n"
            "            out[i] = -1\n"
            "    return out\n"
        )
        schema_8 = [{"name": "lookback", "default": 4, "low": 2, "high": 20, "is_int": True}]
        e8, k8 = sb.register("aux_session_sig", aux_8, schema_8)
        self.assertIsNotNone(e8, f"8-arg aux register failed: {k8}")
        self.assertEqual(e8["sig_args"], 8)

        # Invoke both via run_signal and build_aux_arrays
        rows = []
        t0 = dt.datetime(2026, 2, 1, 0, 0, tzinfo=dt.timezone.utc)
        for i in range(50):
            c = 100.0 + i * 0.5
            rows.append({
                "ts": _iso(t0 + dt.timedelta(hours=i)),
                "open": c, "high": c * 1.01, "low": c * 0.99, "close": c,
                "volume": 1000.0, "funding_rate": -0.0002 if i % 2 == 0 else 0.0002,
            })
        aux = sb.build_aux_arrays(rows, symbol="BTCUSDT", tf="1h")
        self.assertEqual(set(aux.keys()), {"funding", "utc_hour", "btc_ret"})
        self.assertEqual(len(aux["funding"]), 50)
        self.assertEqual(aux["utc_hour"][14], 14.0)
        # Prefix truncation invariance on build_aux_arrays
        aux_pre = sb.build_aux_arrays(rows[:25], symbol="BTCUSDT", tf="1h")
        self.assertEqual(aux_pre["utc_hour"], aux["utc_hour"][:25])
        self.assertEqual(aux_pre["btc_ret"], aux["btc_ret"][:25])

        c_arr = [r["close"] for r in rows]
        h_arr = [r["high"] for r in rows]
        l_arr = [r["low"] for r in rows]
        v_arr = [r["volume"] for r in rows]
        out7 = sb.run_signal(k7, c_arr, h_arr, l_arr, v_arr, {"cvd_thr": 0.02})
        out8 = sb.run_signal(k8, c_arr, h_arr, l_arr, v_arr, {"lookback": 4}, rows=rows, symbol="BTCUSDT", tf="1h")
        self.assertEqual(len(out7), 50)
        self.assertEqual(len(out8), 50)

    def test_2_ast_and_dynamic_gates_reject_aux_lookahead(self):
        bad_payloads = [
            (
                "subscript_alias",
                "def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):\n"
                "    f = aux['funding']\n"
                "    out = [0] * len(closes)\n"
                "    for i in range(len(closes) - 1):\n"
                "        if f[i + 1] > 0:\n"
                "            out[i] = 1\n"
                "    return out\n",
            ),
            (
                "get_alias",
                "def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):\n"
                "    b = aux.get('btc_ret')\n"
                "    out = [0] * len(closes)\n"
                "    for i in range(len(closes) - 1):\n"
                "        if b[i + 1] > 0:\n"
                "            out[i] = 1\n"
                "    return out\n",
            ),
            (
                "direct_chained_slice",
                "def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):\n"
                "    out = [0] * len(closes)\n"
                "    for i in range(len(closes) - 1):\n"
                "        if max(aux['utc_hour'][i + 1:]) > 12:\n"
                "            out[i] = 1\n"
                "    return out\n",
            ),
            (
                "or_dict_alias",
                "def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):\n"
                "    ax = aux or {}\n"
                "    f = ax.get('funding') or []\n"
                "    out = [0] * len(closes)\n"
                "    for i in range(len(closes) - 1):\n"
                "        if f[i + 1] > 0:\n"
                "            out[i] = 1\n"
                "    return out\n",
            ),
        ]
        for label, code in bad_payloads:
            viol = sb.future_index_violations(ast.parse(code))
            self.assertTrue(viol, f"AST lookahead checker must reject {label}")
            entry, why = sb.register(f"bad_{label}", code, [])
            self.assertIsNone(entry, f"register must reject {label}")
            self.assertIn("未来函数", why)

        # Full-series aux global mean leak caught by dynamic causality_check
        global_leak = (
            "def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):\n"
            "    f = (aux or {}).get('funding') or [0.0] * len(closes)\n"
            "    avg_f = sum(f) / len(f)\n"
            "    out = [0] * len(closes)\n"
            "    for i in range(len(closes)):\n"
            "        out[i] = 1 if f[i] > avg_f else -1\n"
            "    return out\n"
        )
        entry_g, why_g = sb.register("bad_aux_global_mean", global_leak, [])
        self.assertIsNone(entry_g)
        self.assertIn("因果", why_g)


class TestD143WorkerPipelineUnshackling(unittest.TestCase, _SocketGuardMixin):
    def setUp(self):
        self._enable_socket_guard()
        self.tmp = tempfile.TemporaryDirectory(prefix="d143_wp_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.know = self.root / "knowledge"
        self.evo = self.root / "evolution"
        self.know.mkdir(parents=True, exist_ok=True)
        self.evo.mkdir(parents=True, exist_ok=True)
        self._patches = [
            mock.patch.object(config, "D_KNOWLEDGE", self.know),
            mock.patch.object(config, "D_EVOLUTION", self.evo),
        ]
        for p in self._patches:
            p.start()
            self.addCleanup(p.stop)
        wp.PIPELINE_TELEMETRY.clear()
        self.addCleanup(wp.PIPELINE_TELEMETRY.clear)

    def test_1_alphaminer_temperature_briefs_structural_catalog_and_hypotheses(self):
        briefs = [
            {
                "topic": "Funding Momentum Divergence",
                "hypothesis": "Fast minus slow 8h funding predicts perp unwinds",
                "data_needed": ["funding", "closes"],
                "target_tfs": ["1h", "4h"],
            }
        ]
        (self.know / "research_briefs.json").write_text(json.dumps(briefs), encoding="utf-8")

        seen_calls = []

        def fake_ark(messages, **kw):
            prompt = str((messages or [{}])[0].get("content") or "")
            seen_calls.append({"prompt": prompt, "temperature": kw.get("temperature")})
            if "多因子组合架构师" in prompt:
                return json.dumps({
                    "combos": [
                        {
                            "template": "factor_consensus",
                            "symbol": "BTCUSDT",
                            "tf": "4h",
                            "state_gate": "vol_expand",
                            "score_threshold": 0.65,
                            "sl_atr": 2.0,
                            "tp_atr": 6.0,
                            "trail_atr": 2.5,
                            "breakeven_r": 1.2,
                            "ignore_signal_exit": 1,
                            "max_hold_bars": 36,
                            "factors": [
                                {"name": "funding_momentum", "weight": 0.6, "direction": 1},
                                {"name": "session_open_drift", "weight": 0.4, "direction": 1},
                            ],
                            "rationale": "4h consensus with modern exits",
                        },
                        {
                            "template": "factor_rank",
                            "symbol": "BTCUSDT",
                            "tf": "1h",
                            "state_gate": "trend_up",
                            "score_threshold": 0.70,
                            "sl_atr": 1.5,
                            "tp_atr": 4.5,
                            "trail_atr": 2.0,
                            "breakeven_r": 9.0,  # clamped to 3.0 by params.normalize
                            "ignore_signal_exit": 1,
                            "max_hold_bars": 500,  # clamped to 168 by params.normalize
                            "factors": [
                                {"name": "btc_lead_lag", "weight": 0.5, "direction": 1},
                                {"name": "funding_crowding", "weight": 0.5, "direction": -1},
                            ],
                            "rationale": "1h rank with modern exits",
                        },
                    ]
                }, ensure_ascii=False)
            return json.dumps({
                "factors": [
                    {"name": "funding_momentum", "family": "funding", "idea": "funding diff", "suitable_state": "vol_expand"},
                    {"name": "session_open_drift", "family": "session", "idea": "utc open drift", "suitable_state": "trend_up"},
                    {"name": "btc_lead_lag", "family": "cross_asset", "idea": "btc spillover", "suitable_state": "vol_expand"},
                    {"name": "funding_crowding", "family": "funding", "idea": "crowding unwind", "suitable_state": "vol_expand"},
                ],
                "new_hypothesis": {
                    "name": "US_Equity_Open_Funding_Spillover",
                    "mechanism": "13-15 UTC TradFi perp drift amplified by negative funding momentum",
                    "data_source": "utc_hour+funding",
                    "target_tf": "1h",
                },
            }, ensure_ascii=False)

        with mock.patch("llm._chat_ark", side_effect=fake_ark), \
             mock.patch.object(fc, "resolve_factor_name", side_effect=lambda x: x):
            props = wp.run_worker_pipeline({"cycle": 410}, "DISTILL_MARK")

        self.assertEqual(len(seen_calls), 2)
        miner_call, arch_call = seen_calls[0], seen_calls[1]
        self.assertAlmostEqual(miner_call["temperature"], 0.45)
        self.assertAlmostEqual(arch_call["temperature"], 0.2)

        # AlphaMiner surfaces briefs + all 4 structural non-OHLCV factors
        self.assertIn("Funding Momentum Divergence", miner_call["prompt"])
        for sf in ("funding_crowding", "funding_momentum", "session_open_drift", "btc_lead_lag"):
            self.assertIn(sf, miner_call["prompt"])

        # ComboArchitect unlocks 4h / factor_consensus / factor_rank / modern exits
        self.assertIn("factor_consensus", arch_call["prompt"])
        self.assertIn("factor_rank", arch_call["prompt"])
        self.assertIn("4h", arch_call["prompt"])
        self.assertIn("breakeven_r", arch_call["prompt"])
        self.assertIn("ignore_signal_exit", arch_call["prompt"])
        self.assertIn("max_hold_bars", arch_call["prompt"])

        # Output proposals preserve template, tf, and clamped modern exits
        self.assertEqual(len(props), 2)
        p0, p1 = props[0], props[1]
        self.assertEqual(p0["template"], "factor_consensus")
        self.assertEqual(p0["tf"], "4h")
        self.assertEqual(p0["params"]["breakeven_r"], 1.2)
        self.assertEqual(p0["params"]["ignore_signal_exit"], 1)
        self.assertEqual(p0["params"]["max_hold_bars"], 36)
        self.assertEqual(p0["params"]["sl_atr"], 2.0)

        self.assertEqual(p1["template"], "factor_rank")
        self.assertEqual(p1["tf"], "1h")
        self.assertEqual(p1["params"]["breakeven_r"], 3.0)
        self.assertEqual(p1["params"]["ignore_signal_exit"], 1)
        self.assertEqual(p1["params"]["max_hold_bars"], 168)

        # worker_hypotheses.json persisted
        wh_path = self.evo / "worker_hypotheses.json"
        self.assertTrue(wh_path.exists())
        saved_hyps = json.loads(wh_path.read_text(encoding="utf-8"))
        self.assertEqual(len(saved_hyps), 1)
        self.assertEqual(saved_hyps[0]["name"], "US_Equity_Open_Funding_Spillover")
        self.assertEqual(saved_hyps[0]["target_tf"], "1h")

    def test_2_worker_hypotheses_dedupe_and_cap_30(self):
        for i in range(35):
            wp._persist_worker_hypothesis(
                {
                    "name": f"Hyp_{i:02d}",
                    "mechanism": f"Mechanism {i}",
                    "data_source": "funding",
                    "target_tf": "4h",
                },
                cycle=100 + i,
            )
        # Duplicate of Hyp_34 should deduplicate instead of growing
        wp._persist_worker_hypothesis(
            {
                "name": "Hyp_34",
                "mechanism": "Mechanism 34",
                "data_source": "funding",
                "target_tf": "4h",
            },
            cycle=199,
        )
        # Empty dict ignored
        self.assertFalse(wp._persist_worker_hypothesis({}, cycle=200))

        saved = json.loads((self.evo / "worker_hypotheses.json").read_text(encoding="utf-8"))
        self.assertEqual(len(saved), 30)
        self.assertEqual(saved[0]["name"], "Hyp_05")
        self.assertEqual(saved[-1]["name"], "Hyp_34")
        self.assertEqual(saved[-1]["cycle"], 199)


if __name__ == "__main__":
    unittest.main()
