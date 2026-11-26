"""D-154 factor_miner：静态检查 / shadow / on / 名额 / data_gaps / 开源吸收幂等 / lv6 接线。"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

_AG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent")
sys.path.insert(0, _AG)
sys.path.insert(0, os.path.join(_AG, "nodes"))

import factor_miner as fm  # noqa: E402

GOOD = '''
def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p, aux=None):
    n = len(closes)
    lb = int(p.get('lookback', 20))
    out = [0] * n
    for i in range(lb, n):
        r = closes[i] / closes[i - lb] - 1.0
        if r > 0.04:
            out[i] = -1
        elif r < -0.04:
            out[i] = 1
    return out
'''
SCHEMA = [{"name": "lookback", "low": 5, "high": 60, "default": 20}]


class _Env(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.sig = os.path.join(self.tmp, "signals")
        os.makedirs(self.sig)
        with open(os.path.join(self.sig, "registry.json"), "w", encoding="utf-8") as f:
            json.dump({}, f)
        self.evo = os.path.join(self.tmp, "evo")
        self.kn = os.path.join(self.tmp, "kn")
        os.makedirs(os.path.join(self.kn, "entries"))
        fm.EVO_DIR, fm.KNOWLEDGE_DIR = self.evo, self.kn
        self._env = mock.patch.dict(os.environ, {"SIGNALS_DIR": self.sig, "FACTOR_MINER_MODE": "shadow",
                                                 "FACTOR_MINER_OSS_MODE": "shadow",
                                                 "MINER_DAILY_N": "3"})
        self._env.start()

    def tearDown(self):
        self._env.stop()
        fm.EVO_DIR = fm.KNOWLEDGE_DIR = None

    def reg(self, sub=""):
        p = os.path.join(self.sig, sub, "registry.json")
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except OSError:
            return {}

    def card(self, name, **kw):
        c = {"name": name, "idea": "动量反转 " + name, "formula": "ret(%s)" % name}
        c.update(kw)
        with open(os.path.join(self.kn, "entries", name + ".json"), "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False)


class TestStatic(unittest.TestCase):
    def test_rejects_dangerous(self):
        bad = {
            "import os": "import os\n" + GOOD,
            "open": GOOD.replace("n = len(closes)", "n = len(closes); open('x')"),
            "dunder": GOOD.replace("n = len(closes)", "n = closes.__class__"),
            "aux oi": GOOD.replace("n = len(closes)", "n = len(closes); z = aux.get('oi')"),
            "url": GOOD.replace("n = len(closes)", "n = len(closes); u = 'http://x'"),
            "forbidden path": GOOD.replace("n = len(closes)", "n = len(closes); u = 'llm.py'"),
            "from import": "from math import log\n" + GOOD,
            "eval": GOOD.replace("n = len(closes)", "n = eval('1')"),
        }
        for k, code in bad.items():
            ok, why = fm.static_check(code)
            self.assertFalse(ok, k)
        self.assertTrue(fm.static_check(GOOD)[0])


class TestModes(_Env):
    def test_shadow_not_in_pool(self):
        r = fm.validate_and_register("fm_mom_rev", GOOD, SCHEMA, {"gate": "factor_miner"})
        self.assertEqual(r["outcome"], "shadow_pass", r)
        self.assertEqual(self.reg(), {})
        self.assertIn("fm_mom_rev_v1", self.reg(fm.SHADOW_SUBDIR))
        self.assertEqual(fm.recent_factors(), [])

    def test_on_registers(self):
        with mock.patch.dict(os.environ, {"FACTOR_MINER_MODE": "on"}):
            self.card("mom_rev_x")
            r = fm.mine_llm(llm_fn=lambda c: {"name": "mom_rev", "code": GOOD, "param_schema": SCHEMA})
            self.assertEqual(r["registered"], ["fm_mom_rev_v1"], r)
            self.assertIn("fm_mom_rev_v1", self.reg())
            self.assertEqual(fm.recent_factors(), ["fm_mom_rev_v1"])

    def test_off_noop(self):
        with mock.patch.dict(os.environ, {"FACTOR_MINER_MODE": "off", "FACTOR_MINER_OSS_MODE": "off"}):
            self.assertEqual(fm.tick({}), "miner=off")
            self.assertFalse(os.path.exists(os.path.join(self.evo, "miner_day.json")))

    def test_lookahead_rejected_by_register(self):
        leak = GOOD.replace("r = closes[i] / closes[i - lb] - 1.0",
                            "r = (closes[i + 1] if i + 1 < n else closes[i]) / closes[i] - 1.0")
        r = fm.validate_and_register("fm_leak", leak, SCHEMA, {})
        self.assertEqual(r["outcome"], "rejected")


class TestQuotaAndGaps(_Env):
    def test_quota_exhausted(self):
        for i in range(5):
            self.card("c%d" % i)
        calls = []

        def bad(card):
            calls.append(1)
            raise ValueError("garbage")
        r = fm.mine_llm(llm_fn=bad)
        self.assertEqual(len(calls), 3)
        self.assertEqual(fm.quota_left(), 0)
        r2 = fm.mine_llm(llm_fn=bad)
        self.assertEqual(r2["attempted"], 0)
        self.assertEqual(len(calls), 3)
        # 不触碰 D-060 日闸文件
        self.assertFalse(any("self_improve" in f for f in os.listdir(self.evo)))

    def test_data_gap_no_llm(self):
        self.card("oi_div", data_needed=["open_interest"])
        llm = mock.Mock()
        r = fm.mine_llm(llm_fn=llm)
        llm.assert_not_called()
        self.assertEqual(r["data_gaps"], 1)
        with open(os.path.join(self.evo, "data_gaps.json"), encoding="utf-8") as f:
            gaps = json.load(f)
        self.assertEqual(gaps["open_interest"]["count"], 1)
        self.assertEqual(fm.quota_left(), 3)


class TestOSS(_Env):
    def test_absorb_idempotent_and_no_quota(self):
        r1 = fm.absorb_oss()
        passed = sum(v["passed"] for v in r1["by_lib"].values())
        self.assertGreaterEqual(passed, 20)
        self.assertGreaterEqual(r1["by_lib"]["crypto"]["failed"].get("data_gap", 0), 4)
        self.assertEqual(self.reg(), {})          # shadow 不入主池
        self.assertEqual(fm.quota_left(), 3)      # 不占 LLM 名额
        r2 = fm.absorb_oss()
        self.assertEqual(sum(v["tried"] for v in r2["by_lib"].values()), 0)
        with mock.patch.dict(os.environ, {"FACTOR_MINER_OSS_MODE": "on"}):
            r3 = fm.absorb_oss()
            n = len(self.reg())
            self.assertEqual(n, len(r3["registered"]))
            fm.absorb_oss()
            self.assertEqual(len(self.reg()), n)  # 幂等：不重复注册


class TestGraphWiring(_Env):
    def test_off_does_not_import(self):
        import graph
        with mock.patch.dict(os.environ, {"FACTOR_MINER_MODE": "off", "FACTOR_MINER_OSS_MODE": "off"}), \
                mock.patch.object(fm, "tick") as t:
            self.assertEqual(graph.factor_miner_tick({}, "ladder=terminal(lv6:x)"), "")
            t.assert_not_called()

    def test_lv6_priority_and_daily_digest(self):
        import graph
        with mock.patch.object(fm, "tick", return_value="miner[shadow]=idle") as t, \
                mock.patch.object(graph.log, "warning") as w:
            graph.factor_miner_tick({}, "ladder=terminal(lv6:搜索空间无解)")
            graph.factor_miner_tick({}, "ladder=terminal(lv6:搜索空间无解)")
            self.assertEqual(t.call_count, 2)
            self.assertTrue(all(c.kwargs.get("terminal") for c in t.call_args_list))
            self.assertEqual(sum(1 for c in w.call_args_list if "每日摘要" in str(c)), 1)
            graph.factor_miner_tick({}, "ladder=lv3")
            self.assertFalse(t.call_args.kwargs.get("terminal"))

    def test_terminal_runs_llm_each_round_until_quota(self):
        self.card("aa1")
        self.card("aa2")
        seen = []
        fm.tick({}, terminal=False, llm_fn=lambda c: seen.append(1) or {"name": "x", "code": "bad"})
        n1 = len(seen)
        fm.tick({}, terminal=False, llm_fn=lambda c: seen.append(1) or {"name": "x", "code": "bad"})
        self.assertEqual(len(seen), n1)  # 非终态每日一次
        fm.tick({}, terminal=True, llm_fn=lambda c: seen.append(1) or {"name": "x", "code": "bad"})
        self.assertLessEqual(len(seen), 3)


class TestBtcLeadLagEvalSymbol(unittest.TestCase):
    def test_cross_asset_uses_non_btc_symbol(self):
        from nodes import learn
        self.assertIn("btc_lead_lag", learn.CROSS_ASSET_STRUCTURAL)
        self.assertNotEqual(learn.CROSS_ASSET_EVAL_SYMBOL, "BTCUSDT")
        calls = []
        with mock.patch.object(learn, "refresh_selection_surface",
                               side_effect=lambda names, **kw: calls.append((list(names), kw.get("symbol"))) or {"added": 0}), \
                mock.patch.object(learn, "_available_structural_factors", return_value=["btc_lead_lag", "funding_crowding"]), \
                mock.patch.object(learn, "read_json", return_value={"active_factors": [], learn._SKIP_KEY: []}), \
                mock.patch("signal_sandbox.load_registry", return_value={}):
            learn.digest_selection_surface(limit=1, include_structural=True)
        self.assertIn((["btc_lead_lag"], learn.CROSS_ASSET_EVAL_SYMBOL), calls)
        self.assertIn((["funding_crowding"], None), calls)


if __name__ == "__main__":
    unittest.main()
