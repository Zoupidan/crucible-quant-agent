"""D-154c：开源吸收独立开关 / 假设 factors 必填 / data_gap 复活 / 空台账防饥饿。"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1] / "agent"
for p in (ROOT, ROOT / "nodes"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import factor_miner as fm  # noqa: E402
import hypothesis_registry as hr  # noqa: E402

POOL = ["funding_crowding", "funding_momentum", "session_open_drift", "btc_lead_lag",
        "q158_std20_v1", "a101_012_v1", "cs_taker_imb_v1"]
FRESH = ["q158_std20_v1", "cs_taker_imb_v1"]


def _exists(n):
    return n in POOL


class _Reg(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = Path(self.tmp) / "hypothesis_registry.json"
        self.p1 = mock.patch.object(hr, "available_factors", return_value=list(POOL))
        self.p2 = mock.patch.object(hr, "recent_pool_factors", return_value=list(FRESH))
        self.p3 = mock.patch.object(hr, "factor_exists", side_effect=_exists)
        for p in (self.p1, self.p2, self.p3):
            p.start()

    def tearDown(self):
        for p in (self.p1, self.p2, self.p3):
            p.stop()

    def write(self, entries):
        self.path.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")

    def reg(self):
        return hr.load_registry(path=self.path)


class TestOssMode(unittest.TestCase):
    def test_default_on_and_independent(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("FACTOR_MINER_OSS_MODE", None)
            os.environ.pop("FACTOR_MINER_MODE", None)
            self.assertEqual(fm.oss_mode(), "on")
            self.assertEqual(fm.mode(), "shadow")
        with mock.patch.dict(os.environ, {"FACTOR_MINER_OSS_MODE": "bogus"}):
            self.assertEqual(fm.oss_mode(), "shadow")

    def test_recent_factors_channel_split(self):
        led = [{"channel": "oss", "outcome": "registered", "mode": "on", "key": "q158_std20_v1", "ts": 9e12},
               {"channel": "llm", "outcome": "registered", "mode": "on", "key": "fm_x_v1", "ts": 9e12}]
        with mock.patch.object(fm, "_ledger", return_value=led):
            with mock.patch.dict(os.environ, {"FACTOR_MINER_OSS_MODE": "on", "FACTOR_MINER_MODE": "shadow"}):
                self.assertEqual(fm.recent_factors(), ["q158_std20_v1"])
            with mock.patch.dict(os.environ, {"FACTOR_MINER_OSS_MODE": "off", "FACTOR_MINER_MODE": "off"}):
                self.assertEqual(fm.recent_factors(), [])

    def test_oss_on_registers_idempotent_while_llm_shadow(self):
        tmp = tempfile.mkdtemp()
        sig = os.path.join(tmp, "signals")
        os.makedirs(sig)
        with open(os.path.join(sig, "registry.json"), "w", encoding="utf-8") as f:
            json.dump({}, f)
        fm.EVO_DIR, fm.KNOWLEDGE_DIR = os.path.join(tmp, "evo"), os.path.join(tmp, "kn")
        try:
            with mock.patch.dict(os.environ, {"SIGNALS_DIR": sig, "FACTOR_MINER_MODE": "shadow",
                                              "FACTOR_MINER_OSS_MODE": "on"}):
                r = fm.absorb_oss()
                with open(os.path.join(sig, "registry.json"), encoding="utf-8") as f:
                    n = len(json.load(f))
                self.assertGreaterEqual(n, 20)
                self.assertEqual(n, len(r["registered"]))
                self.assertEqual(set(fm.recent_factors()), set(r["registered"]))
                fm.absorb_oss(force=True)   # 已在池按名跳过
                with open(os.path.join(sig, "registry.json"), encoding="utf-8") as f:
                    self.assertEqual(len(json.load(f)), n)
        finally:
            fm.EVO_DIR = fm.KNOWLEDGE_DIR = None


class TestFactorFill(_Reg):
    def test_pick_uses_pool_and_prefers_fresh(self):
        facs = hr.pick_factors_for({"topic": "波动率扩张", "mechanism": "volatility regime"}, [],
                                   exists_fn=_exists)
        self.assertTrue(facs)
        self.assertTrue(all(f in POOL for f in facs))
        self.assertEqual(facs[0], "q158_std20_v1")

    def test_invalid_own_factors_dropped(self):
        facs = hr.pick_factors_for({"topic": "x", "factors": ["ghost_factor", "funding_crowding"],
                                    "mechanism": "资金费拥挤"}, [], exists_fn=_exists)
        self.assertNotIn("ghost_factor", facs)
        self.assertIn("funding_crowding", facs)

    def test_cooled_factor_excluded(self):
        reg = [{"id": "h%d" % i, "status": "falsified", "factors": ["funding_crowding"]} for i in range(5)]
        facs = hr.pick_factors_for({"topic": "资金费"}, reg, exists_fn=_exists)
        self.assertNotIn("funding_crowding", facs)
        self.assertIn("禁用", hr.prompt_factor_block(reg))

    def test_ingest_fills_factors_and_cold_quota(self):
        wh = Path(self.tmp) / "wh.json"
        wh.write_text(json.dumps([{"topic": "资金费拥挤反转%d" % i, "mechanism": "funding crowding"}
                                  for i in range(4)] + ["纯文本无机制"], ensure_ascii=False), encoding="utf-8")
        hr.ingest_from_sources(cycle=1, research_briefs_path=Path(self.tmp) / "nb.json",
                               worker_hypotheses_path=wh, audit_path=Path(self.tmp) / "na.json", path=self.path)
        reg = self.reg()
        prop = [e for e in reg if e["status"] == "proposed"]
        self.assertTrue(prop)
        for e in prop:
            self.assertTrue(e["factors"])
            self.assertTrue(all(f in POOL for f in e["factors"]), e)
        _, total = hr.factor_usage_counts([])
        cold = [e for e in prop if any(f in FRESH for f in e["factors"]) or
                any(f not in ("funding_crowding", "funding_momentum") for f in e["factors"])]
        self.assertGreaterEqual(len(cold) / len(prop), 0.30)
        for e in reg:
            if e["status"] == "data_gap":
                self.assertEqual(e["factors"], [])

    def test_audit_bottleneck_gets_factors(self):
        ap = Path(self.tmp) / "audit.json"
        ap.write_text(json.dumps([{"action": "reject", "why": "盈亏比塌陷(1.1)"}] * 4, ensure_ascii=False),
                      encoding="utf-8")
        hr.ingest_from_sources(cycle=2, research_briefs_path=Path(self.tmp) / "nb.json",
                               worker_hypotheses_path=Path(self.tmp) / "nw.json", audit_path=ap, path=self.path)
        e = [x for x in self.reg() if x["source"] == "audit_bottleneck"][0]
        self.assertTrue(e["factors"])
        self.assertTrue(all(f in POOL for f in e["factors"]))


class TestReviveAndStarvation(_Reg):
    def test_revive_limit_and_factors(self):
        self.write([{"id": "hyp_g%d" % i, "topic": "波动率%d" % i, "mechanism": "volatility",
                     "status": "data_gap", "factors": [],
                     "falsified_reason": "data_gap:no_valid_factor_combo"} for i in range(6)]
                   + [{"id": "hyp_oi", "topic": "oi", "status": "data_gap",
                       "falsified_reason": "data_gap:zero_activation×3"}])
        out = hr.revive_data_gaps(cycle=5, limit=4, path=self.path, exists_fn=_exists)
        self.assertEqual(len(out), 4)
        reg = {e["id"]: e for e in self.reg()}
        for hid in out:
            self.assertEqual(reg[hid]["status"], "proposed")
            self.assertTrue(all(f in POOL for f in reg[hid]["factors"]))
        self.assertEqual(reg["hyp_oi"]["status"], "data_gap")
        with mock.patch.dict(os.environ, {"HYP_DATA_GAP_REVIVE_N": "1"}):
            self.assertEqual(len(hr.revive_data_gaps(cycle=6, path=self.path, exists_fn=_exists)), 1)

    def test_starvation_seeds_two(self):
        self.write([{"id": "hyp_f", "topic": "old", "status": "falsified", "factors": ["funding_crowding"]}])
        made = hr.seed_starvation(cycle=3, path=self.path, exists_fn=_exists)
        self.assertGreaterEqual(len(made), 2)
        reg = {e["id"]: e for e in self.reg()}
        tfs = {reg[h]["target_tfs"][0] for h in made}
        self.assertGreaterEqual(len(tfs), 2)
        self.assertTrue(any(reg[h]["gate"] == "trend_up" for h in made))
        self.assertTrue(all(reg[h]["factors"][0] in FRESH or reg[h]["factors"][0] in POOL for h in made))
        self.assertEqual(hr.seed_starvation(cycle=4, path=self.path, exists_fn=_exists), [])  # 非空不再生成

    def test_directed_spec_single_factor_gate(self):
        import strategy
        self.write([{"id": "hyp_s1", "topic": "饥饿兜底", "status": "proposed",
                     "factors": ["funding_crowding"], "gate": "trend_up", "target_tfs": ["1h"]}])
        with mock.patch.object(strategy, "_factor_exists", side_effect=_exists), \
                mock.patch.object(hr, "register_directed_spec"):
            specs = strategy._directed_hypothesis_specs(cycle=7, registry_path=self.path)
        self.assertEqual(len(specs), 1)
        self.assertEqual(specs[0]["params"].get("state_gate"), "trend_up")
        self.assertEqual(self.reg()[0]["status"], "testing")


if __name__ == "__main__":
    unittest.main()
