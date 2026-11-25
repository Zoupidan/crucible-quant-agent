#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-146: oi_price_divergence / basis_mean_reversion 降级可见性 + 根因回归。

根因：旧实现 covered < 0.5*n ⇒ 整体全 0。OI 仅 ~30 天而回测窗口数年 ⇒ 覆盖段内真实信号也被抹零。
"""
import datetime as dt
import logging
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

import factor_combo as fc  # noqa: E402


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M+00:00")


def _bars(n, step_h, t0):
    # 线上真实格式：ts 为 ISO 字符串，价格为字符串
    return [{"ts": _iso(t0 + dt.timedelta(hours=step_h * i)),
             "close": "%.1f" % (75000.0 + 37.0 * ((i * 7) % 11) + 5.0 * i)}
            for i in range(n)]


class D146FlowFactorVisibility(unittest.TestCase):
    def setUp(self):
        p1 = mock.patch.object(socket, "create_connection", side_effect=AssertionError("no network"))
        p1.start()
        self.addCleanup(p1.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p2 = mock.patch.object(fc, "_flow_dir", return_value=str(Path(self.tmp.name) / "flow"))
        p3 = mock.patch.object(fc, "_basis_dir", return_value=str(Path(self.tmp.name) / "basis" / "4h"))
        p2.start(); p3.start()
        self.addCleanup(p2.stop); self.addCleanup(p3.stop)
        for c in (fc._FLOW_SERIES_CACHE, fc._BASIS_SERIES_CACHE, fc._FLOW_DEGRADED_WARNED):
            c.clear()
        self.t0 = dt.datetime(2026, 10, 1, 0, 0, tzinfo=dt.timezone.utc)

    def test_missing_symbol_raises(self):
        bars = _bars(20, 1, self.t0)
        closes = [b["close"] for b in bars]
        with self.assertRaises(ValueError):
            fc.oi_price_divergence(closes, {"_tf": "1h"}, rows=bars)
        with self.assertRaises(ValueError):
            fc.basis_mean_reversion(closes, {"_tf": "4h"}, rows=bars)

    def test_symbol_without_data_warns_once_and_zero(self):
        bars = _bars(30, 1, self.t0)
        closes = [b["close"] for b in bars]
        with self.assertLogs("factor_combo", level="WARNING") as cm:
            out = fc.oi_price_divergence(closes, {"_symbol": "NODATAUSDT", "_tf": "1h"}, rows=bars)
            fc.oi_price_divergence(closes, {"_symbol": "NODATAUSDT", "_tf": "1h"}, rows=bars)
            out_b = fc.basis_mean_reversion(closes, {"_symbol": "NODATAUSDT", "_tf": "4h"}, rows=bars)
        self.assertEqual(out, [0.0] * 30)
        self.assertEqual(out_b, [0.0] * 30)
        msgs = [m for m in cm.output if "[FACTOR-DEGRADED]" in m]
        self.assertEqual(len([m for m in msgs if "oi_price_divergence" in m]), 1)  # 去重
        self.assertEqual(len([m for m in msgs if "basis_mean_reversion" in m]), 1)
        self.assertTrue(all("NODATAUSDT" in m for m in msgs))

    def test_real_format_partial_coverage_has_signal(self):
        # 400 根 1h bar，OI 只覆盖最后 100 根（< 50%，旧实现会全 0）
        n, cov_start = 400, 300
        bars = _bars(n, 1, self.t0)
        closes = [b["close"] for b in bars]
        oi_rows = [{"ts": bars[i]["ts"], "oi": "%.3f" % (96602.274 + 13.0 * ((i * 5) % 9)),
                    "oi_value": "7777793797.95"} for i in range(cov_start, n)]
        with self.assertLogs("factor_combo", level="WARNING") as cm:
            out = fc.oi_price_divergence(closes, {"_symbol": "BTCUSDT", "_oi_rows": oi_rows, "lookback": 6},
                                         rows=bars)
        self.assertTrue(any("[FACTOR-DEGRADED]" in m for m in cm.output))
        self.assertEqual(out[:cov_start], [0.0] * cov_start)
        self.assertGreater(sum(1 for v in out[cov_start:] if v != 0.0), 50)
        # 因果：变更覆盖段尾部之后的 OI 不影响之前
        cut = 350
        oi_mut = [dict(r) for r in oi_rows]
        for r in oi_mut[cut - cov_start + 1:]:
            r["oi"] = "1.0"
        fc._FLOW_DEGRADED_WARNED.clear()
        with self.assertLogs("factor_combo", level="WARNING"):
            out_mut = fc.oi_price_divergence(closes, {"_symbol": "BTCUSDT", "_oi_rows": oi_mut, "lookback": 6},
                                             rows=bars)
        self.assertEqual(out[:cut + 1], out_mut[:cut + 1])

        cov = fc.flow_factor_coverage("oi_price_divergence", bars,
                                      {"_symbol": "BTCUSDT", "_oi_rows": oi_rows, "lookback": 6})
        self.assertAlmostEqual(cov, sum(1 for v in out if v != 0.0) / n)
        self.assertTrue(0.0 < cov < 0.25)

    def test_basis_real_format_csv_partial_coverage(self):
        n, cov_start = 120, 80
        bars = _bars(n, 4, self.t0)
        closes = [b["close"] for b in bars]
        d = Path(self.tmp.name) / "basis" / "4h"
        d.mkdir(parents=True)
        with open(d / "ETHUSDT.csv", "w", encoding="utf-8", newline="") as fh:
            fh.write("ts,basis_pct\n")
            for i in range(cov_start, n):
                fh.write("%s,%.5f\n" % (bars[i]["ts"], 0.03 + 0.01 * ((i * 3) % 7)))
        with self.assertLogs("factor_combo", level="WARNING"):
            out = fc.basis_mean_reversion(closes, {"_symbol": "ETHUSDT", "_tf": "4h", "lookback": 8}, rows=bars)
        self.assertEqual(out[:cov_start], [0.0] * cov_start)
        self.assertGreater(sum(1 for v in out[cov_start:] if v != 0.0), 20)

    def test_coverage_unknown_factor(self):
        with self.assertRaises(ValueError):
            fc.flow_factor_coverage("nope", [], {})


if __name__ == "__main__":
    unittest.main()
