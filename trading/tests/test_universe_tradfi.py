"""TradFi + Crypto unified universe unit tests (pure mock, 0 network)."""
import csv
import importlib.util
import json
import os
import sys
import tempfile
import unittest
import urllib.parse
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, SCRIPTS):
    if p not in sys.path:
        sys.path.insert(0, p)

import universe  # noqa: E402


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fetch_mod = _load("fetch_universe_1d", "fetch_universe_1d.py")
refresh_mod = _load("universe_1d_refresh", "universe_1d_refresh.py")
build_mod = _load("build_universe_schedule", "build_universe_schedule.py")
probe_mod = _load("_universe_probe", "_universe_probe.py")

UTC = timezone.utc
DAY_MS = 86_400_000


def _ms(datestr):
    return int(datetime.strptime(datestr, "%Y-%m-%d").replace(tzinfo=UTC).timestamp() * 1000)


def _bar(datestr, close=10.0, vol=100.0, quote_vol=None, tb=None):
    qv = (close * vol) if quote_vol is None else quote_vol
    t_buy = (vol / 2.0) if tb is None else tb
    return [
        _ms(datestr),
        str(close),
        str(close * 1.05),
        str(close * 0.95),
        str(close),
        str(vol),
        _ms(datestr) + DAY_MS - 1,
        str(qv),
        42,
        str(t_buy),
        str(qv / 2.0),
        "0",
    ]


class _Resp:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _make_opener(exchange_info, klines_by_sym):
    def opener(req, timeout=None):
        parsed = urllib.parse.urlparse(req.full_url)
        if parsed.path.endswith("/exchangeInfo"):
            return _Resp(exchange_info)
        q = urllib.parse.parse_qs(parsed.query)
        sym = q["symbol"][0]
        start = int(q["startTime"][0])
        got = [b for b in klines_by_sym.get(sym, []) if b[0] >= start]
        return _Resp(got[:1500])

    return opener


class TestTradFiEligibilityAndFilters(unittest.TestCase):

    def test_01_perpetual_and_tradfi_inclusion_and_contract_filter(self):
        now_ms = _ms("2026-11-20")
        horizon = datetime(2026, 7, 23, tzinfo=UTC)  # 120d before 2026-11-20
        info = {
            "symbols": [
                {"symbol": "BTCUSDT", "baseAsset": "BTC", "quoteAsset": "USDT",
                 "contractType": "PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2020-01-01")},
                {"symbol": "SOXLUSDT", "baseAsset": "SOXL", "quoteAsset": "USDT",
                 "contractType": "TRADIFI_PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2026-05-15")},  # ~189d
                {"symbol": "NVDAUSDT", "baseAsset": "NVDA", "quoteAsset": "USDT",
                 "contractType": "TRADIFI_PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2026-03-25")},  # ~240d
                {"symbol": "BTCUSDT_261225", "baseAsset": "BTC", "quoteAsset": "USDT",
                 "contractType": "CURRENT_QUARTER", "status": "TRADING",
                 "onboardDate": _ms("2026-01-01")},
                {"symbol": "ETHUSDC", "baseAsset": "ETH", "quoteAsset": "USDC",
                 "contractType": "PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2024-01-01")},
                {"symbol": "LUNAUSDT", "baseAsset": "LUNA", "quoteAsset": "USDT",
                 "contractType": "PERPETUAL", "status": "SETTLING",
                 "onboardDate": _ms("2021-01-01")},
            ]
        }
        pool, status = fetch_mod.eligible_pool(horizon, info=info)
        self.assertEqual(pool, ["BTCUSDT", "LUNAUSDT", "NVDAUSDT", "SOXLUSDT"])
        self.assertEqual(status["SOXLUSDT"], "TRADING")

        # refresh_mod.eligible_symbols keeps only live TRADING contracts
        live = refresh_mod.eligible_symbols(now_ms, min_age_days=120, info=info)
        self.assertEqual(sorted(live.keys()), ["BTCUSDT", "NVDAUSDT", "SOXLUSDT"])

        # _universe_probe.filter_exchange_symbols includes PERPETUAL + TRADIFI_PERPETUAL
        probe_meta = probe_mod.filter_exchange_symbols(info["symbols"])
        self.assertIn("SOXLUSDT", probe_meta)
        self.assertIn("BTCUSDT", probe_meta)
        self.assertNotIn("BTCUSDT_261225", probe_meta)
        self.assertNotIn("ETHUSDC", probe_meta)

    def test_02_stablecoin_base_assets_excluded(self):
        now_ms = _ms("2026-11-20")
        horizon = datetime(2026, 7, 23, tzinfo=UTC)
        stables = [
            "USDC", "FDUSD", "USDE", "TUSD", "USDP", "DAI", "BUSD",
            "EUR", "AEUR", "USTC", "USD1", "BFUSD", "PYUSD", "RLUSD",
        ]
        syms = [
            {"symbol": f"{b}USDT", "baseAsset": b, "quoteAsset": "USDT",
             "contractType": "PERPETUAL", "status": "TRADING",
             "onboardDate": _ms("2023-01-01")}
            for b in stables
        ]
        syms.append({
            "symbol": "XAUUSDT", "baseAsset": "XAU", "quoteAsset": "USDT",
            "contractType": "TRADIFI_PERPETUAL", "status": "TRADING",
            "onboardDate": _ms("2025-12-01"),
        })
        info = {"symbols": syms}

        pool, _ = fetch_mod.eligible_pool(horizon, info=info)
        self.assertEqual(pool, ["XAUUSDT"])

        live = refresh_mod.eligible_symbols(now_ms, min_age_days=120, info=info)
        self.assertEqual(list(live.keys()), ["XAUUSDT"])

        probe_meta = probe_mod.filter_exchange_symbols(syms)
        self.assertEqual(list(probe_meta.keys()), ["XAUUSDT"])

    def test_03_min_age_days_120_filtering(self):
        now_ms = _ms("2026-11-20")
        info = {
            "symbols": [
                {"symbol": "ANTUSDT", "baseAsset": "ANT", "quoteAsset": "USDT",
                 "contractType": "TRADIFI_PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2026-11-15")},  # 5 days
                {"symbol": "EDGE119USDT", "baseAsset": "EDGE119", "quoteAsset": "USDT",
                 "contractType": "PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2026-07-24")},  # 119 days
                {"symbol": "EDGE120USDT", "baseAsset": "EDGE120", "quoteAsset": "USDT",
                 "contractType": "PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2026-07-23")},  # 120 days
                {"symbol": "SKHYNIXUSDT", "baseAsset": "SKHYNIX", "quoteAsset": "USDT",
                 "contractType": "TRADIFI_PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2026-06-02")},  # 171 days
            ]
        }
        live_120 = refresh_mod.eligible_symbols(now_ms, min_age_days=120, info=info)
        self.assertEqual(sorted(live_120.keys()), ["EDGE120USDT", "SKHYNIXUSDT"])

        live_180 = refresh_mod.eligible_symbols(now_ms, min_age_days=180, info=info)
        self.assertEqual(live_180, {})

        horizon_120 = datetime(2026, 11, 20, tzinfo=UTC) - timedelta(days=120)
        pool_120, _ = fetch_mod.eligible_pool(horizon_120, info=info)
        self.assertEqual(pool_120, ["EDGE120USDT", "SKHYNIXUSDT"])


class TestQuoteVolumeAndDynamicExpansion(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_04_quote_volume_ranking_with_fallback(self):
        d1d = os.path.join(self.tmp.name, "1d")
        os.makedirs(d1d, exist_ok=True)
        start = date(2026, 8, 1)
        end = date(2026, 10, 31)

        # SYM_QV: volume * close = 100 * 10 = 1,000, but true quote_volume = 50,000
        # SYM_LEGACY: legacy 7-col CSV, volume * close = 10,000
        # SYM_MIXED: 8-col header, older rows empty quote_volume (fallback 500),
        #            newer rows quote_volume=0 (fallback 500) -> total < SYM_LEGACY < SYM_QV
        p_qv = os.path.join(d1d, "QQQUSDT.csv")
        p_leg = os.path.join(d1d, "LEGUSDT.csv")
        p_mix = os.path.join(d1d, "MIXUSDT.csv")

        with open(p_qv, "w", newline="", encoding="utf-8") as f:
            f.write("ts,open,high,low,close,volume,taker_buy,quote_volume\n")
            d = start
            while d <= end:
                f.write(f"{d.isoformat()},10,10,10,10,100,50,50000\n")
                d += timedelta(days=1)

        with open(p_leg, "w", newline="", encoding="utf-8") as f:
            f.write("ts,open,high,low,close,volume,taker_buy\n")
            d = start
            while d <= end:
                f.write(f"{d.isoformat()},10,10,10,10,1000,500\n")
                d += timedelta(days=1)

        with open(p_mix, "w", newline="", encoding="utf-8") as f:
            f.write("ts,open,high,low,close,volume,taker_buy,quote_volume\n")
            d = start
            while d <= end:
                qv = "" if d.day % 2 == 0 else "0"
                f.write(f"{d.isoformat()},10,10,10,10,50,25,{qv}\n")
                d += timedelta(days=1)

        sched = build_mod.build(
            self.tmp.name, "1d", lookback_d=30, n_target=2,
            months=6, min_coverage=0.9, source="test-qv")
        build_mod.selfcheck(sched, "1d")
        norm = universe.validate_schedule(sched)
        last_b = norm["buckets"][-1]
        self.assertEqual(last_b["symbols"], ["QQQUSDT", "LEGUSDT"])
        self.assertEqual(last_b["rank"][0]["turnover"], 50000.0 * 30)
        self.assertEqual(last_b["rank"][1]["turnover"], 10000.0 * 30)

    def test_05_dynamic_pool_expansion_backfills_new_and_preserves_legacy(self):
        root = os.path.join(self.tmp.name, "universe_1d")
        d1d = os.path.join(root, "1d")
        os.makedirs(d1d, exist_ok=True)

        # Existing legacy 7-column symbol on disk
        with open(os.path.join(d1d, "BTCUSDT.csv"), "w", newline="", encoding="utf-8") as f:
            f.write("ts,open,high,low,close,volume,taker_buy\n")
            f.write("2026-11-17,90000,91000,89000,90500,100,50\n")
            f.write("2026-11-18,90500,92000,90000,91000,120,60\n")

        now_ms = _ms("2026-11-20") + 3600_000  # 2026-11-20 01:00 UTC -> 11-19 is closed, 11-20 is unclosed
        info = {
            "symbols": [
                {"symbol": "BTCUSDT", "baseAsset": "BTC", "quoteAsset": "USDT",
                 "contractType": "PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2020-01-01")},
                {"symbol": "SOXLUSDT", "baseAsset": "SOXL", "quoteAsset": "USDT",
                 "contractType": "TRADIFI_PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2026-05-15")},
                {"symbol": "ANTUSDT", "baseAsset": "ANT", "quoteAsset": "USDT",
                 "contractType": "TRADIFI_PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2026-11-15")},  # < 120d: must NOT be backfilled
                {"symbol": "USDCUSDT", "baseAsset": "USDC", "quoteAsset": "USDT",
                 "contractType": "PERPETUAL", "status": "TRADING",
                 "onboardDate": _ms("2023-01-01")},  # stablecoin: must NOT be backfilled
            ]
        }
        klines = {
            "BTCUSDT": [
                _bar("2026-11-18", close=91000.0, vol=130.0, quote_vol=11830000.0),
                _bar("2026-11-19", close=92000.0, vol=140.0, quote_vol=12880000.0),
                _bar("2026-11-20", close=93000.0, vol=10.0, quote_vol=930000.0),  # unclosed
            ],
            "SOXLUSDT": [
                _bar("2026-11-18", close=25.0, vol=1000.0, quote_vol=25500.0),
                _bar("2026-11-19", close=26.0, vol=2000.0, quote_vol=51800.0),
                _bar("2026-11-20", close=27.0, vol=500.0, quote_vol=13500.0),   # unclosed
            ],
        }
        opener = _make_opener(info, klines)
        ok, failed = refresh_mod.refresh_all(
            root, "1d", now_ms, sleep_s=0.0, opener=opener,
            expand=True, min_age_days=120, start_date="2026-11-17")

        self.assertEqual(failed, [])
        self.assertEqual(sorted(i["symbol"] for i in ok), ["BTCUSDT", "SOXLUSDT"])
        self.assertEqual(sorted(os.listdir(d1d)), ["BTCUSDT.csv", "SOXLUSDT.csv"])

        # Backfilled SOXLUSDT must have 8-col header with exact quote_volume & no unclosed bar
        with open(os.path.join(d1d, "SOXLUSDT.csv"), encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r["ts"] for r in rows], ["2026-11-18", "2026-11-19"])
        self.assertEqual(rows[0]["quote_volume"], "25500.0")
        self.assertEqual(rows[1]["quote_volume"], "51800.0")

        # Subsequent refresh on SOXLUSDT must preserve quote_volume column
        later_ms = _ms("2026-11-21") + 3600_000
        klines["SOXLUSDT"].append(
            _bar("2026-11-20", close=27.5, vol=3000.0, quote_vol=82100.0))
        ok2, failed2 = refresh_mod.refresh_all(
            root, "1d", later_ms, sleep_s=0.0, opener=opener,
            expand=True, min_age_days=120, start_date="2026-11-17")
        self.assertEqual(failed2, [])
        with open(os.path.join(d1d, "SOXLUSDT.csv"), encoding="utf-8", newline="") as f:
            rows2 = list(csv.DictReader(f))
        self.assertEqual([r["ts"] for r in rows2], ["2026-11-18", "2026-11-19", "2026-11-20"])
        self.assertEqual(rows2[2]["quote_volume"], "82100.0")


if __name__ == "__main__":
    unittest.main()
