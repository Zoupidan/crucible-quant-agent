#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-143 tests: modern swing exits (breakeven_r, ignore_signal_exit, max_hold_bars),
params normalization, strategy steering/briefs/structural pool, and challenge mid-funnel.
"""
import datetime as dt
import json
import os
import socket
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "agent"
for _p in (str(AGENT), str(AGENT / "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import backtest_lib as B  # noqa: E402
import config  # noqa: E402
import factor_combo  # noqa: E402
import nodes.challenge as challenge  # noqa: E402
import nodes.strategy as strategy  # noqa: E402
import params  # noqa: E402
import population  # noqa: E402


def _block_real_sockets(*args, **kwargs):
    raise AssertionError("Real network socket access is forbidden in unit tests")


def _mk_rows(ohlc_list, tf_minutes=60):
    base = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
    rows = []
    for i, (o, h, l, c) in enumerate(ohlc_list):
        rows.append({
            "ts": (base + dt.timedelta(minutes=tf_minutes * i)).isoformat(),
            "open": float(o),
            "high": float(h),
            "low": float(l),
            "close": float(c),
            "volume": 1000.0,
        })
    return rows


class TestD143ModernExits(unittest.TestCase):
    def setUp(self):
        self._sock_p1 = mock.patch.object(socket, "create_connection", side_effect=_block_real_sockets)
        self._sock_p2 = mock.patch.object(socket.socket, "connect", side_effect=_block_real_sockets)
        self._sock_p1.start()
        self._sock_p2.start()
        self.addCleanup(self._sock_p1.stop)
        self.addCleanup(self._sock_p2.stop)
        B.clear_backtest_caches()

    def test_1_bit_for_bit_legacy_parity(self):
        """Omitting new exit keys vs passing 0 produces bit-for-bit identical results."""
        bars = []
        px = 100.0
        for i in range(40):
            drift = 0.4 if (i % 7 < 4) else -0.35
            o = px
            c = round(px + drift, 4)
            h = max(o, c) + 0.6
            l = min(o, c) - 0.6
            bars.append((o, h, l, c))
            px = c
        rows = _mk_rows(bars)
        sig = [0, 0] + [1 if (i % 9 < 5) else -1 for i in range(38)]

        res_legacy = B._simulate(rows, sig, sl_pct=0.02, tp_pct=0.06, trail_pct=0.03, hold_mode=True)
        res_explicit_zero = B._simulate(
            rows, sig, sl_pct=0.02, tp_pct=0.06, trail_pct=0.03, hold_mode=True,
            breakeven_r=0.0, ignore_signal_exit=0, max_hold_bars=0,
        )
        self.assertEqual(res_legacy[0], res_explicit_zero[0])
        self.assertEqual(res_legacy[1], res_explicit_zero[1])
        self.assertEqual(list(res_legacy[2]), list(res_explicit_zero[2]))
        self.assertEqual(res_legacy.trades_detail, res_explicit_zero.trades_detail)

        spec_base = {
            "template": "ema_cross",
            "symbol": "BTCUSDT",
            "tf": "1h",
            "params": {"fast": 5, "slow": 15, "sl": 0.02, "tp": 0.06},
        }
        spec_zero = {
            "template": "ema_cross",
            "symbol": "BTCUSDT",
            "tf": "1h",
            "params": {
                "fast": 5, "slow": 15, "sl": 0.02, "tp": 0.06,
                "breakeven_r": 0.0, "ignore_signal_exit": 0, "max_hold_bars": 0,
            },
        }
        # Need >= 30 bars for run_backtest warm/split
        long_bars = bars * 10
        long_rows = _mk_rows(long_bars)
        out_a = B.run_backtest(long_rows, spec_base, mode="full")
        B.clear_backtest_caches()
        out_b = B.run_backtest(long_rows, spec_zero, mode="full")
        self.assertEqual(out_a["sharpe"], out_b["sharpe"])
        self.assertEqual(out_a["expected_payoff_r"], out_b["expected_payoff_r"])
        self.assertEqual(out_a["total_return"], out_b["total_return"])
        self.assertEqual(out_a["trades_detail"], out_b["trades_detail"])

    def test_2_breakeven_strict_zero_lookahead_causality(self):
        """Bar t that both hits breakeven_r target AND dips below entry MUST NOT exit at breakeven on bar t;
        hitting target on bar t (remaining open) and dipping on bar t+1 DOES exit at breakeven on bar t+1.
        """
        # Entry at bar 3 (sig[2] = 1), entry_px = 100.0, sl = 0.02 (risk_dist = 2.0).
        # breakeven_r = 1.0 => target = 102.0; breakeven stop = 100.0 * 1.0005 = 100.05.
        # Bar 4: high=102.5 (>=102.0) AND low=99.0 (> 98.0 SL, < 100.05 BE)!
        # Strict causality: bar 4 must NOT trigger breakeven on bar 4; bar 4 arms BE for bar 5+.
        # Bar 5: opens at 100.5, dips to low=100.00 (<= 100.05) -> MUST exit at bar 5 as "breakeven".
        bars = [
            (100.0, 100.2, 99.8, 100.0),   # 0
            (100.0, 100.2, 99.8, 100.0),   # 1
            (100.0, 100.2, 99.8, 100.0),   # 2 -> sig[2]=1 enters bar 3 open=100.0
            (100.0, 100.5, 99.5, 100.0),   # 3 entry bar
            (100.0, 102.5, 99.0, 100.5),   # 4 spikes >=102.0 AND dips to 99.0 (must NOT exit BE on bar 4)
            (100.5, 100.6, 100.0, 100.1),  # 5 dips <= 100.05 -> exits BE on bar 5!
            (100.1, 100.3, 99.9, 100.0),   # 6
            (100.0, 100.2, 99.8, 100.0),   # 7
        ]
        rows = _mk_rows(bars)
        sig = [0, 0, 1, 0, 0, 0, 0, 0]
        res = B._simulate(
            rows, sig, sl_pct=0.02, tp_pct=0.10, hold_mode=True,
            breakeven_r=1.0,
        )
        td = res.trades_detail
        self.assertEqual(len(td), 1)
        self.assertEqual(td[0]["entry_bar"], 3)
        self.assertEqual(td[0]["exit_bar"], 5, "Must NOT trigger breakeven on same bar 4; must exit on bar 5")
        self.assertEqual(td[0]["exit_kind"], "breakeven")
        self.assertEqual(td[0]["exit_price"], round(100.0 * 1.0005, 6))

        # Verify short side causality too!
        short_bars = [
            (100.0, 100.2, 99.8, 100.0),   # 0
            (100.0, 100.2, 99.8, 100.0),   # 1
            (100.0, 100.2, 99.8, 100.0),   # 2 -> sig[2]=-1 enters bar 3 open=100.0
            (100.0, 100.5, 99.5, 100.0),   # 3 entry bar
            (100.0, 101.0, 97.5, 99.5),    # 4 drops <=98.0 (1R) AND spikes to 101.0 (<102.0 SL, >99.95 BE)
            (99.5, 100.0, 99.4, 99.9),     # 5 spikes >= 99.95 -> exits BE on bar 5
            (99.9, 100.1, 99.7, 100.0),    # 6
            (100.0, 100.2, 99.8, 100.0),   # 7
        ]
        res_s = B._simulate(
            _mk_rows(short_bars), [0, 0, -1, 0, 0, 0, 0, 0],
            sl_pct=0.02, tp_pct=0.10, hold_mode=True, breakeven_r=1.0,
        )
        td_s = res_s.trades_detail
        self.assertEqual(len(td_s), 1)
        self.assertEqual(td_s[0]["exit_bar"], 5)
        self.assertEqual(td_s[0]["exit_kind"], "breakeven")
        self.assertEqual(td_s[0]["exit_price"], round(100.0 * (1.0 - 0.0005), 6))

    def test_3_ignore_signal_exit(self):
        """When ignore_signal_exit=1, noisy reverse signals do not close position; TP governs exit."""
        bars = [
            (100.0, 100.2, 99.8, 100.0),  # 0
            (100.0, 100.2, 99.8, 100.0),  # 1
            (100.0, 100.2, 99.8, 100.0),  # 2 -> entry bar 3
            (100.0, 100.5, 99.8, 100.2),  # 3
            (100.2, 101.0, 99.9, 100.8),  # 4 noisy reverse sig[4] = -1
            (100.8, 101.5, 100.5, 101.2), # 5
            (101.2, 105.5, 101.0, 105.0), # 6 hits TP=105.0 (tp_pct=0.05)
            (105.0, 105.2, 104.8, 105.0), # 7
        ]
        rows = _mk_rows(bars)
        sig = [0, 0, 1, 0, -1, 0, 0, 0]

        # Legacy: reverse signal on sig[4] closes/flips at bar 5 open with exit_kind="signal"
        res_legacy = B._simulate(rows, sig, sl_pct=0.02, tp_pct=0.05, hold_mode=True, ignore_signal_exit=0)
        self.assertGreaterEqual(len(res_legacy.trades_detail), 1)
        self.assertEqual(res_legacy.trades_detail[0]["exit_bar"], 5)
        self.assertEqual(res_legacy.trades_detail[0]["exit_kind"], "signal")

        # Modern: ignore_signal_exit=1 ignores sig[4]=-1 and hits TP at bar 6
        res_mod = B._simulate(rows, sig, sl_pct=0.02, tp_pct=0.05, hold_mode=True, ignore_signal_exit=1)
        self.assertEqual(len(res_mod.trades_detail), 1)
        self.assertEqual(res_mod.trades_detail[0]["exit_bar"], 6)
        self.assertEqual(res_mod.trades_detail[0]["exit_kind"], "tp")

    def test_4_max_hold_bars_time_stop(self):
        """Position closes at exact max_hold_bars with reason 'time_stop' and conserves PnL."""
        bars = [(100.0 + i * 0.1, 100.3 + i * 0.1, 99.9 + i * 0.1, 100.1 + i * 0.1) for i in range(15)]
        rows = _mk_rows(bars)
        sig = [0, 0, 1] + [0] * 12  # enters at bar 3 (open[3] = 100.3)

        res = B._simulate(
            rows, sig, sl_pct=0.05, tp_pct=0.20, hold_mode=True,
            max_hold_bars=4,
        )
        td = res.trades_detail
        self.assertEqual(len(td), 1)
        self.assertEqual(td[0]["entry_bar"], 3)
        self.assertEqual(td[0]["exit_bar"], 7)
        self.assertEqual(td[0]["hold_bars"], 4)
        self.assertEqual(td[0]["exit_kind"], "time_stop")
        self.assertEqual(td[0]["exit_price"], round(rows[7]["open"], 6))
        ok, delta, _, _ = B.check_net_pnl_conservation(res[0], res[2])
        self.assertTrue(ok, f"PnL conservation failed: delta={delta}")


class TestD143ParamsAndFunnel(unittest.TestCase):
    def setUp(self):
        self._sock_p1 = mock.patch.object(socket, "create_connection", side_effect=_block_real_sockets)
        self._sock_p2 = mock.patch.object(socket.socket, "connect", side_effect=_block_real_sockets)
        self._sock_p1.start()
        self._sock_p2.start()
        self.addCleanup(self._sock_p1.stop)
        self.addCleanup(self._sock_p2.stop)
        strategy._BURNED_CACHE.update({
            "cycle": None, "sig": None, "disk_mtime_ns": None,
            "from_state": False, "factors": {}, "keys": set(),
        })
        strategy._EPOCH_CACHE.clear()
        strategy._STRATEGY_EPOCH_CACHE.clear()
        factor_combo.invalidate_known_cache()
        self.addCleanup(factor_combo.invalidate_known_cache)

    def test_5_params_normalize_omits_when_absent_and_clamps_when_present(self):
        base = {
            "factors": [{"name": "sma_cross", "weight": 0.5}, {"name": "momentum", "weight": 0.5}],
            "method": "weighted_score",
            "score_threshold": 0.6,
            "sl": 0.02,
            "tp": 0.06,
        }
        norm_omitted = params.normalize("factor_combo", base)
        for k in ("breakeven_r", "ignore_signal_exit", "max_hold_bars"):
            self.assertNotIn(k, norm_omitted)
        self.assertEqual(
            params.jsonable_key(norm_omitted),
            params.jsonable_key(params.normalize("factor_combo", dict(base))),
        )

        with_new = dict(base, breakeven_r=9.5, ignore_signal_exit=7, max_hold_bars=999)
        norm_clamped = params.normalize("factor_combo", with_new)
        self.assertEqual(norm_clamped["breakeven_r"], 3.0)
        self.assertEqual(norm_clamped["ignore_signal_exit"], 1)
        self.assertEqual(norm_clamped["max_hold_bars"], 168)

        # spec_key distinguishes each new exit key
        s0 = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h", "params": norm_omitted}
        s1 = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h",
              "params": params.normalize("factor_combo", dict(base, breakeven_r=1.2))}
        s2 = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h",
              "params": params.normalize("factor_combo", dict(base, ignore_signal_exit=1))}
        s3 = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1h",
              "params": params.normalize("factor_combo", dict(base, max_hold_bars=72))}
        self.assertEqual(len({strategy.spec_key(s) for s in (s0, s1, s2, s3)}), 4)

    def test_6_strategy_steer_briefs_and_structural_pool(self):
        fake_eval = [{"factor": f"Synth_{i:02d}_v1", "ic": 0.05 - i * 0.001} for i in range(12)]
        fake_reg = {e["factor"]: {} for e in fake_eval}
        st = {"cycle": 220, "generation": 15, "locked_tested_regions": {}, "locked_region_nb_visits": {}}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            know_root = root / "knowledge"
            know_entries = know_root / "entries"
            strat_dir = root / "strategies"
            evo_dir = root / "evolution"
            state_dir = root / "state"
            for d in (know_root, know_entries, strat_dir, evo_dir, state_dir):
                d.mkdir(parents=True, exist_ok=True)
            briefs = [
                {"hypothesis": "Session open drift on 1h BTC", "factors": ["session_open_drift", "alpha101_012_v1"], "tf": "1h"},
                {"hypothesis": "Funding momentum squeeze", "factors": ["funding_momentum"], "tf": "4h"},
                {"hypothesis": "BTC lead lag spillover", "factors": ["btc_lead_lag"], "tf": "15m"},
                {"hypothesis": "Fourth brief ignored by top3 cap", "tf": "5m"},
            ]
            (know_root / "research_briefs.json").write_text(json.dumps(briefs), encoding="utf-8")

            captured_prompts = []

            def _fake_chat(msgs, **kw):
                captured_prompts.append(msgs[0]["content"])
                return "[]"

            with ExitStack() as stack:
                for p in (
                    mock.patch.object(config, "D_KNOWLEDGE", know_root),
                    mock.patch.object(config, "D_KNOWLEDGE_ENTRIES", know_entries),
                    mock.patch.object(config, "D_STRATEGIES", strat_dir),
                    mock.patch.object(config, "D_EVOLUTION", evo_dir),
                    mock.patch.object(config, "D_STATE", state_dir),
                    mock.patch.object(config, "D_DATA", root / "missing_data"),
                    mock.patch.object(strategy, "D_KNOWLEDGE", know_root),
                    mock.patch.object(strategy, "D_KNOWLEDGE_ENTRIES", know_entries),
                    mock.patch.object(strategy, "D_STRATEGIES", strat_dir),
                    mock.patch.object(strategy, "D_EVOLUTION", evo_dir),
                    mock.patch("config.WORKER_PIPELINE_ENABLED", False),
                    mock.patch("config.UNIVERSE_MODE", "FIXED"),
                    mock.patch("config.UNIVERSE_FIXED", ["BTCUSDT"]),
                    mock.patch("llm.chat", side_effect=_fake_chat),
                    mock.patch.object(strategy, "_eval_active_entries", return_value=fake_eval),
                    mock.patch("signal_sandbox.load_registry", return_value=fake_reg),
                    mock.patch("signal_sandbox.quarantined_names", return_value=set()),
                    mock.patch("ceo_controls.is_paused", return_value=False),
                    mock.patch("ceo_controls.get_factor_priority", return_value=[]),
                    mock.patch("ceo_controls.paused_digest", return_value=""),
                    mock.patch("ceo_controls.notes_digest", return_value=""),
                    mock.patch("template_breaker.is_banned", return_value=False),
                    mock.patch.object(factor_combo, "factor_exists", return_value=True),
                    mock.patch.object(strategy, "_filter_structurally_degenerate", side_effect=lambda sp, **kw: sp),
                ):
                    stack.enter_context(p)

                steered = strategy._steer_consensus_15m(
                    st, max_specs=18,
                    tfs=strategy._STEER_MULTITF_SCHEDULE,
                    templates=strategy._STEER_TEMPLATE_SCHEDULE,
                )
                modern = [s for s in steered if s["params"].get("ignore_signal_exit") == 1]
                self.assertGreaterEqual(len(modern), 6)
                for s in modern:
                    p = s["params"]
                    self.assertIn(p.get("breakeven_r"), (1.0, 1.2, 1.5))
                    self.assertEqual(p.get("max_hold_bars"), strategy._MAX_HOLD_BY_TF[s["tf"]])
                    self.assertIsNotNone(strategy._normalize(s))

                # Structural pool never crashes even when data/funding CSV dir is missing
                pool = strategy._candidate_factor_pool()
                for sf in ("funding_crowding", "funding_momentum", "session_open_drift", "btc_lead_lag"):
                    self.assertIn(sf, pool)

                strategy.run(st, "ctx")
                self.assertEqual(len(captured_prompts), 1)
                prompt_text = captured_prompts[0]
                self.assertIn("Session open drift on 1h BTC", prompt_text)
                self.assertIn("Funding momentum squeeze", prompt_text)
                self.assertIn("BTC lead lag spillover", prompt_text)
                self.assertNotIn("Fourth brief ignored by top3 cap", prompt_text)

    def test_7_challenge_select_candidates_and_sep_variants(self):
        # 6 short-history candidates with higher IS metrics + 4 full-history candidates
        ok = []
        for i in range(6):
            ok.append({
                "symbol": f"SHORT{i}USDT", "tf": "1h",
                "n_bars": 2000,  # < 4000 1h bars -> short history
                "is_profit_factor": 3.0 - i * 0.1, "is_win_rate": 0.55,
                "is_excess_sharpe": 2.0, "is_trades_per_year": 300,
                "is_avg_win": 0.06, "is_avg_loss": -0.02,
            })
        for i, (sym, tf) in enumerate([
            ("BTCUSDT", "1h"), ("ETHUSDT", "4h"), ("SOLUSDT", "1h"), ("BTCUSDT", "4h"),
        ]):
            ok.append({
                "symbol": sym, "tf": tf,
                "n_bars": 12000,  # full history
                "is_profit_factor": 1.8 - i * 0.05, "is_win_rate": 0.45,
                "is_excess_sharpe": 0.8, "is_trades_per_year": 300,
                "is_avg_win": 0.05, "is_avg_loss": -0.02,
            })
        with mock.patch.object(population, "fitness", side_effect=lambda r: float(r["is_profit_factor"])):
            picked = challenge._select_challenge_candidates(ok, limit=6, max_short_history=2)
        self.assertEqual(len(picked), 6)
        short_picked = [r for r in picked if challenge._is_short_history(r)]
        full_picked = [r for r in picked if not challenge._is_short_history(r)]
        self.assertLessEqual(len(short_picked), 2)
        self.assertEqual(len(full_picked), 4)

        # Separation-aware variants emit modern exit variants within <= 14 budget
        spec = {
            "template": "factor_combo",
            "symbol": "BTCUSDT",
            "tf": "4h",
            "params": {
                "factors": [{"name": "a", "weight": 0.5}, {"name": "b", "weight": 0.5}],
                "sl_atr": 2.0, "tp_atr": 6.0, "trail_atr": 2.5,
            },
        }
        sep = {"delta_mfe": 0.01, "delta_mae": -0.001, "n_win": 100, "n_total": 500}
        variants = challenge._separation_aware_variants("factor_combo", spec, sep)
        self.assertLessEqual(len(variants), 14)
        mod = [v for v in variants if v["params"].get("ignore_signal_exit") == 1]
        self.assertEqual(len(mod), 2)
        self.assertEqual(mod[0]["params"].get("breakeven_r"), 1.0)
        self.assertEqual(mod[1]["params"].get("breakeven_r"), 1.5)
        self.assertEqual(mod[1]["params"].get("max_hold_bars"), 36)
        for v in mod:
            # Must inherit ATR cleanly without mixing fixed sl/tp/trail
            self.assertNotIn("sl", v["params"])
            self.assertNotIn("tp", v["params"])


if __name__ == "__main__":
    unittest.main()
