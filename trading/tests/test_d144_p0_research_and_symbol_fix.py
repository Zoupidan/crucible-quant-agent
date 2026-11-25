#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-144 P0 unit tests: strategy symbol/tf wiring in _filter_structurally_degenerate & real arXiv + market research."""
import json
import logging
import socket
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

TESTS_DIR = Path(__file__).resolve().parent
TRADING_DIR = TESTS_DIR.parent
AGENT_DIR = TRADING_DIR / "agent"
NODES_DIR = AGENT_DIR / "nodes"
for _p in (str(AGENT_DIR), str(NODES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config  # noqa: E402
import data as data_mod  # noqa: E402
import factor_combo  # noqa: E402
import nodes.learn as learn  # noqa: E402
import nodes.strategy as strategy  # noqa: E402


def _block_real_sockets(*args, **kwargs):
    raise AssertionError("Real network socket access is forbidden in unit tests")


def _make_bars(n: int = 80, base: float = 100.0):
    rows = []
    for i in range(n):
        c = base + (i % 7) * 0.5
        rows.append({
            "ts": f"2026-01-01T{i % 24:02d}:00:00Z",
            "open": c,
            "high": c * 1.01,
            "low": c * 0.99,
            "close": c,
            "volume": 1000.0 + (i % 5) * 100.0,
        })
    return rows


SAMPLE_ARXIV_ATOM_XML = (
    b'<?xml version="1.0" encoding="UTF-8"?>\n'
    b'<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">\n'
    b'  <entry>\n'
    b'    <id>http://arxiv.org/abs/2511.01234v1</id>\n'
    b'    <published>2025-11-20T18:00:00Z</published>\n'
    b'    <title>  Funding Rate Crowding\n    in Crypto Perpetuals  </title>\n'
    b'    <summary>  We analyze perpetual futures funding rate dispersion and cross-exchange arbitrage.\n'
    + (b"X" * 350)
    + b'</summary>\n'
    b'    <arxiv:primary_category term="q-fin.TR" scheme="http://arxiv.org/schemas/atom"/>\n'
    b'    <category term="q-fin.TR" scheme="http://arxiv.org/schemas/atom"/>\n'
    b'  </entry>\n'
    b'  <entry>\n'
    b'    <id>http://arxiv.org/abs/2511.05678v2</id>\n'
    b'    <published>2025-11-19T12:30:00Z</published>\n'
    b'    <title>Cross-Asset Lead-Lag Dynamics</title>\n'
    b'    <summary>Intraday spillover from BTC perpetuals to altcoin and equity perpetuals.</summary>\n'
    b'    <category term="q-fin.PM" scheme="http://arxiv.org/schemas/atom"/>\n'
    b'  </entry>\n'
    b'</feed>\n'
)


class _DummyResp:
    def __init__(self, payload: bytes):
        self._payload = payload

    def read(self) -> bytes:
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _SocketBlockMixin:
    def _block_sockets(self):
        p1 = mock.patch.object(socket, "create_connection", side_effect=_block_real_sockets)
        p2 = mock.patch.object(socket.socket, "connect", side_effect=_block_real_sockets)
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)


class TestStrategyDegenerateFilterSymbolWiring(unittest.TestCase, _SocketBlockMixin):
    def setUp(self):
        self._block_sockets()

    def test_passes_symbol_and_tf_and_routes_btc_lead_lag_to_spec_symbol(self):
        calls = []
        bar_calls = []

        def fake_get_bars(sym, tf, window=None):
            bar_calls.append((sym, tf))
            return _make_bars(80, base=200.0 if sym == "ETHUSDT" else 100.0), ""

        def fake_compute_factor_series(f_spec, rows, closes, highs, lows, volumes, **kw):
            name = f_spec["name"]
            p = dict(f_spec.get("params") or {})
            calls.append((name, p, len(rows)))
            if not p.get("_symbol"):
                raise ValueError(f"{name} 拿不到标的：params._symbol 为空")
            # Emit distinct active signals so specs are not flagged as degenerate
            if name == "funding_crowding":
                return [1 if i % 3 == 0 else 0 for i in range(len(rows))]
            return [1 if i % 4 == 0 else (-1 if i % 4 == 2 else 0) for i in range(len(rows))]

        specs = [
            {
                "template": "factor_consensus",
                "symbol": "ETHUSDT",
                "tf": "1h",
                "params": {
                    "factors": [
                        {"name": "funding_crowding", "weight": 1.0, "direction": 1},
                        {"name": "btc_lead_lag", "weight": 1.0, "direction": 1},
                    ]
                },
            }
        ]

        with mock.patch.object(data_mod, "get_bars", side_effect=fake_get_bars), \
             mock.patch.object(factor_combo, "compute_factor_series", side_effect=fake_compute_factor_series):
            with self.assertNoLogs("strategy", level=logging.WARNING):
                kept = strategy._filter_structurally_degenerate(specs, min_co=5)

        self.assertEqual(len(kept), 1)
        self.assertIn(("BTCUSDT", "1h"), bar_calls)
        self.assertIn(("ETHUSDT", "1h"), bar_calls)

        by_name = {name: params for name, params, _n in calls}
        self.assertEqual(by_name["funding_crowding"], {"_symbol": "BTCUSDT", "_tf": "1h"})
        self.assertEqual(by_name["btc_lead_lag"], {"_symbol": "ETHUSDT", "_tf": "1h"})


class TestArxivAndResearchBriefs(unittest.TestCase, _SocketBlockMixin):
    def setUp(self):
        self._block_sockets()
        self._tmp = tempfile.TemporaryDirectory(prefix="d144_p0_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.evo = self.root / "evolution"
        self.know = self.root / "knowledge"
        self.evo.mkdir(parents=True, exist_ok=True)
        self.know.mkdir(parents=True, exist_ok=True)
        for p in (
            mock.patch.object(config, "D_EVOLUTION", self.evo),
            mock.patch.object(config, "D_KNOWLEDGE", self.know),
            mock.patch.object(learn, "D_EVOLUTION", self.evo),
            mock.patch.object(learn, "D_KNOWLEDGE", self.know),
            mock.patch.object(learn, "RESEARCH_BRIEFS_FILE", self.know / "research_briefs.json"),
            mock.patch.object(learn, "WORKER_HYPOTHESES_FILE", self.evo / "worker_hypotheses.json"),
        ):
            p.start()
            self.addCleanup(p.stop)

    def test_fetch_arxiv_quant_papers_parses_atom_xml_and_handles_failures(self):
        seen_reqs = []

        def fake_urlopen(req, timeout=15):
            seen_reqs.append((req.full_url, req.get_header("User-agent"), timeout))
            return _DummyResp(SAMPLE_ARXIV_ATOM_XML)

        with mock.patch.object(learn.urllib.request, "urlopen", side_effect=fake_urlopen):
            papers = learn.fetch_arxiv_quant_papers(max_results=5, timeout=15)

        self.assertEqual(len(seen_reqs), 1)
        self.assertIn("https://export.arxiv.org/api/query?", seen_reqs[0][0])
        self.assertIn("q-fin.TR", seen_reqs[0][0])
        self.assertIn("q-fin.PM", seen_reqs[0][0])
        self.assertIn("q-fin.ST", seen_reqs[0][0])
        self.assertEqual(seen_reqs[0][1], "curl/8.0")

        self.assertEqual(len(papers), 2)
        self.assertEqual(papers[0]["arxiv_id"], "2511.01234v1")
        self.assertEqual(papers[0]["title"], "Funding Rate Crowding in Crypto Perpetuals")
        self.assertEqual(papers[0]["published"], "2025-11-20T18:00:00Z")
        self.assertEqual(papers[0]["category"], "q-fin.TR")
        self.assertLessEqual(len(papers[0]["summary"]), 320)
        self.assertNotIn("\n", papers[0]["summary"])

        self.assertEqual(papers[1]["arxiv_id"], "2511.05678v2")
        self.assertEqual(papers[1]["category"], "q-fin.PM")

        # Network/socket block failure must log warning visibly and return []
        with self.assertLogs("learn", level="WARNING") as cm1:
            empty_sock = learn.fetch_arxiv_quant_papers()
        self.assertEqual(empty_sock, [])
        self.assertTrue(any("arXiv 拉取失败" in m for m in cm1.output))

        # URLError / ParseError must also log warning and return []
        with mock.patch.object(learn.urllib.request, "urlopen", side_effect=urllib.error.URLError("offline")), \
             self.assertLogs("learn", level="WARNING") as cm2:
            empty_url = learn.fetch_arxiv_quant_papers()
        self.assertEqual(empty_url, [])
        self.assertTrue(any("arXiv 拉取失败" in m for m in cm2.output))

    def test_refresh_research_briefs_injects_arxiv_and_market_snapshot(self):
        prompts = []

        def fake_urlopen(req, timeout=15):
            return _DummyResp(SAMPLE_ARXIV_ATOM_XML)

        def fake_market_metrics(symbol="BTCUSDT"):
            return {
                "symbol": symbol,
                "price": 94500.5,
                "price_change_24h": 2.35,
                "funding_rate": 0.00042,
            }

        def fake_chat_search(messages, max_tokens=1200, temperature=0.2):
            prompts.append(messages[0]["content"])
            return json.dumps({
                "briefs": [
                    {
                        "topic": "Funding Rate Crowding Reversal",
                        "hypothesis": "Extreme positive perp funding reverts when dispersion spikes.",
                        "data_needed": ["funding", "closes"],
                        "target_tfs": ["15m", "1h"],
                        "exit_hint": "ATR 2.0R trailing",
                    }
                ]
            })

        with mock.patch.object(learn.urllib.request, "urlopen", side_effect=fake_urlopen), \
             mock.patch.object(learn.llm, "fetch_live_market_metrics", side_effect=fake_market_metrics), \
             mock.patch.object(learn.llm, "chat_search", side_effect=fake_chat_search):
            res = learn.refresh_research_briefs({"cycle": 100})

        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["added"], 1)
        self.assertEqual(len(prompts), 1)
        prompt_text = prompts[0]
        self.assertIn("[arXiv 最新量化文献]", prompt_text)
        self.assertIn("2511.01234v1", prompt_text)
        self.assertIn("Funding Rate Crowding in Crypto Perpetuals", prompt_text)
        self.assertIn("[实时永续微结构]", prompt_text)
        self.assertIn("94500.5", prompt_text)
        self.assertIn("0.00042", prompt_text)

        saved = json.loads((self.know / "research_briefs.json").read_text(encoding="utf-8"))
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["paper_refs"], ["2511.01234v1", "2511.05678v2"])
        self.assertEqual(saved[0]["external_fetch_status"], "arxiv_ok")
        for req_key in ("topic", "hypothesis", "data_needed", "target_tfs", "exit_hint", "at", "source"):
            self.assertIn(req_key, saved[0])

    def test_refresh_research_briefs_records_empty_fallback_when_arxiv_fails(self):
        prompts = []

        def fake_chat_search(messages, max_tokens=1200, temperature=0.2):
            prompts.append(messages[0]["content"])
            return json.dumps({
                "briefs": [
                    {
                        "topic": "Session Open Drift Fallback",
                        "hypothesis": "Equity perp UTC open drift holds across 1h bars.",
                        "data_needed": ["utc_hour", "closes"],
                        "target_tfs": ["1h"],
                        "exit_hint": "Session close",
                    }
                ]
            })

        with mock.patch.object(learn.llm, "chat_search", side_effect=fake_chat_search), \
             self.assertLogs("learn", level="WARNING"):
            res = learn.refresh_research_briefs({"cycle": 101})

        self.assertEqual(res["status"], "ok")
        self.assertNotIn("[arXiv 最新量化文献]", prompts[0])
        self.assertNotIn("[实时永续微结构]", prompts[0])
        saved = json.loads((self.know / "research_briefs.json").read_text(encoding="utf-8"))
        self.assertEqual(saved[0]["paper_refs"], [])
        self.assertEqual(saved[0]["external_fetch_status"], "arxiv_empty_fallback")


if __name__ == "__main__":
    unittest.main()
