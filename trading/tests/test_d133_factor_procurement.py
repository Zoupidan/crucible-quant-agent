# -*- coding: utf-8 -*-
"""D-133 契约锁：因子进货 = 业务线，由 CEO 决定；入池后必须进选择面。

背景（2026-11-07 验收方裁定）：
  · 因子生产 = 进货（业务），归 CEO 管；D-060 日闸只管"自愈层改自己代码"；
  · 判定权在 CEO：机械规则只出"账面依据"（proposal），不得替 CEO 下单；
  · 只写 registry 不进 `factor_eval.active_factors` = 永远不会被选中（孤儿模块）。
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nodes.learn as learn  # noqa: E402
import signal_sandbox as sb  # noqa: E402

GOOD_CODE = """def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p.get('lookback',20)); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg=sum(volumes[i-lb:i])/lb
        if volumes[i] > avg*2 and closes[i] > closes[i-1]:
            out[i]=1
        elif volumes[i] > avg*2 and closes[i] < closes[i-1]:
            out[i]=-1
    return out
"""

LOOKAHEAD_CODE = """def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    out=[0]*len(closes)
    for i in range(len(closes)-1):
        if closes[i+1] > closes[i]:
            out[i]=1
    return out
"""

BAD_RETURN_CODE = """def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    return [2]*len(closes)
"""


class _Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d133_")
        self.sigdir = os.path.join(self.tmp, "signals_custom")
        self.evo = os.path.join(self.tmp, "evolution")
        os.makedirs(self.sigdir)
        os.makedirs(self.evo)
        self._old = (learn.SIGNALS_DIR, learn.PROCUREMENT_FILE, learn.IMPLEMENT_QUEUE,
                     learn.D_EVOLUTION, sb.signals_dir)
        learn.SIGNALS_DIR = Path(self.sigdir)
        learn.PROCUREMENT_FILE = Path(os.path.join(self.evo, "procurement.json"))
        learn.IMPLEMENT_QUEUE = Path(os.path.join(self.evo, "implement_queue.json"))
        learn.D_EVOLUTION = Path(self.evo)
        sb.signals_dir = lambda: self.sigdir

    def tearDown(self):
        (learn.SIGNALS_DIR, learn.PROCUREMENT_FILE, learn.IMPLEMENT_QUEUE,
         learn.D_EVOLUTION, sb.signals_dir) = self._old
        for root, _dirs, files in os.walk(self.tmp, topdown=False):
            for f in files:
                os.remove(os.path.join(root, f))
            os.rmdir(root)


class TestRegister(_Tmp):
    def test_good_code_enters_pool(self):
        ok, why = learn.try_register_factor({
            "name": "good_v1", "code": GOOD_CODE, "params": [{"name": "lookback", "default": 20}],
            "market_state": "trend", "invalidation": "range", "idea": "vol breakout", "cycle": 7})
        self.assertTrue(ok, why)
        self.assertTrue(os.path.exists(os.path.join(self.sigdir, "good_v1.py")))
        reg = sb.load_registry()
        self.assertIn("good_v1", reg)
        self.assertEqual(reg["good_v1"]["gate"], "learn_forge")

    def test_lookahead_rejected(self):
        ok, _why = learn.try_register_factor({"name": "bad_v1", "code": LOOKAHEAD_CODE, "params": []})
        self.assertFalse(ok, "前视代码必须被拒")
        self.assertFalse(os.path.exists(os.path.join(self.sigdir, "bad_v1.py")))

    def test_bad_return_rejected(self):
        ok, _why = learn.try_register_factor({"name": "bad_v2", "code": BAD_RETURN_CODE, "params": []})
        self.assertFalse(ok, "非法仓位值必须被拒")

    def test_missing_code_rejected(self):
        ok, _why = learn.try_register_factor({"name": "no_code", "params": []})
        self.assertFalse(ok)


class TestInventory(_Tmp):
    def test_inventory_counts_pool(self):
        sb._save_registry({"a_v1": {"file": "a_v1.py"}, "b_v1": {"file": "b_v1.py"}})
        Path(os.path.join(self.sigdir, "a_v1.py")).write_text("x=1\n", encoding="utf-8")
        inv = learn.pool_inventory()
        self.assertEqual(inv["pool_total"], 2)
        self.assertEqual(inv["new_30d"], 1)
        self.assertEqual(inv["queue_pending"], 0)

    def test_proposal_is_advisory_only(self):
        sb._save_registry({})
        inv = learn.pool_inventory()
        prop = learn.procurement_proposal(inv)
        self.assertTrue(prop["need_hint"])
        self.assertFalse(learn.PROCUREMENT_FILE.exists(), "机械规则不得替 CEO 下单")

    def test_proposal_healthy(self):
        sb._save_registry({"a_v1": {"file": "a_v1.py"}})
        inv = learn.pool_inventory()
        inv.update({"new_30d": 5, "usage_ratio": 0.2})
        self.assertFalse(learn.procurement_proposal(inv)["need_hint"])


class TestCeoDecision(_Tmp):
    def test_need_true_opens_order(self):
        rec = learn.apply_ceo_procurement(
            {"procurement": {"need": True, "want": 3, "families": ["订单流"],
                             "reason": "近30天无新增，复用率97.6%"}}, cycle=10)
        self.assertEqual(rec["status"], "pending")
        self.assertEqual(rec["source"], "ceo_review")
        self.assertEqual(rec["want"], 3)
        self.assertTrue(learn.PROCUREMENT_FILE.exists())

    def test_need_false_is_idle(self):
        rec = learn.apply_ceo_procurement(
            {"procurement": {"need": False, "want": 5, "reason": "库存充足"}}, cycle=11)
        self.assertEqual(rec["status"], "idle")
        self.assertEqual(rec["want"], 0, "不进货时 want 必须归零")

    def test_missing_field_unanswered(self):
        rec = learn.apply_ceo_procurement({"assessment": "x", "bugs": []}, cycle=12)
        self.assertEqual(rec["status"], "unanswered")
        self.assertFalse(rec["need"])

    def test_topic_follows_ceo_order(self):
        learn.apply_ceo_procurement(
            {"procurement": {"need": True, "want": 2, "families": ["波动率"],
                             "reason": "补库存"}}, cycle=13)
        old_recent = learn._recent_topics
        try:
            learn._recent_topics = lambda limit=10: ["清算残局多因子组合"]
            topic = learn._pick_topic({"cycle": 14})
        finally:
            learn._recent_topics = old_recent
        self.assertIn("CEO 采购单", topic)
        self.assertIn("波动率", topic)

    def test_topic_ignores_mechanical_proposal(self):
        learn.PROCUREMENT_FILE.write_text(json.dumps(
            {"status": "pending", "need": True, "source": "mechanical"}, ensure_ascii=False),
            encoding="utf-8")
        old_recent = learn._recent_topics
        old_chat = learn.llm.chat_json
        try:
            learn._recent_topics = lambda limit=10: []
            learn.llm.chat_json = lambda *a, **k: {"topic": "资金费率基差"}
            topic = learn._pick_topic({"cycle": 14})
        finally:
            learn._recent_topics = old_recent
            learn.llm.chat_json = old_chat
        self.assertNotIn("CEO 采购单", topic, "非 CEO 单不得触发进货")


class TestSelectionSurface(_Tmp):
    def _mock_fe(self, ic=0.05, max_active=2, threshold=0.02):
        import factor_eval as fe
        self._old_fe = (fe.evaluate_registry_factors, fe.ACTIVE_IC_THRESHOLD, fe.ACTIVE_MAX_FACTORS)
        fe.evaluate_registry_factors = lambda rows, tf="15m", factors=None, **k: [
            {"factor": "%s@%s" % (n, tf), "tf": tf, "ok": True, "ic": ic} for n in (factors or [])]
        fe.ACTIVE_IC_THRESHOLD = threshold
        fe.ACTIVE_MAX_FACTORS = max_active
        return fe

    def tearDown(self):
        fe = getattr(self, "_fe", None)
        if fe is not None:
            (fe.evaluate_registry_factors, fe.ACTIVE_IC_THRESHOLD,
             fe.ACTIVE_MAX_FACTORS) = self._old_fe
        super().tearDown()

    def test_new_factor_enters_selection_surface(self):
        self._fe = self._mock_fe(ic=0.05, max_active=5)
        import data
        old_bars = data.get_bars
        data.get_bars = lambda sym, tf, window=None: ([{"close": 1.0}] * 200, "")
        try:
            res = learn.refresh_selection_surface(["new_v1"], tf="15m")
        finally:
            data.get_bars = old_bars
        self.assertEqual(res["added"], 1)
        rep = json.loads((Path(self.evo) / "factor_eval.json").read_text(encoding="utf-8"))
        self.assertEqual([x["factor"] for x in rep["active_factors"]], ["new_v1@15m"])

    def test_weak_ic_not_added(self):
        self._fe = self._mock_fe(ic=0.001, threshold=0.02)
        import data
        old_bars = data.get_bars
        data.get_bars = lambda sym, tf, window=None: ([{"close": 1.0}] * 200, "")
        try:
            res = learn.refresh_selection_surface(["weak_v1"], tf="15m")
        finally:
            data.get_bars = old_bars
        self.assertEqual(res["added"], 0)

    def test_cap_respected(self):
        self._fe = self._mock_fe(ic=0.05, max_active=2)
        import data
        old_bars = data.get_bars
        data.get_bars = lambda sym, tf, window=None: ([{"close": 1.0}] * 200, "")
        p = Path(self.evo) / "factor_eval.json"
        p.write_text(json.dumps({"active_factors": [
            {"factor": "old1@15m", "ic": 0.9}, {"factor": "old2@15m", "ic": 0.8}]}), encoding="utf-8")
        try:
            res = learn.refresh_selection_surface(["n1", "n2", "n3"], tf="15m")
        finally:
            data.get_bars = old_bars
        rep = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(len(rep["active_factors"]), 2, "不得超过 ACTIVE_MAX_FACTORS")
        self.assertEqual(res.get("added"), 0, "过线但被 cap 挤掉的不算新增")
        self.assertEqual(res.get("weak"), [], "过 IC 门限的不得被误记为弱者")

    def test_capped_passers_not_memoized_as_weak(self):
        """过线但被 max_active 挤掉 ⇒ 不得进 skipped_weak（否则永久不再重评）。"""
        self._fe = self._mock_fe(ic=0.05, max_active=2)
        import data
        old_bars = data.get_bars
        data.get_bars = lambda sym, tf, window=None: ([{"close": 1.0}] * 200, "")
        try:
            sb._save_registry({"good_a": {"file": "good_a.py"}})
            (Path(self.evo) / "factor_eval.json").write_text(json.dumps({"active_factors": [
                {"factor": "old1@15m", "ic": 0.9}, {"factor": "old2@15m", "ic": 0.8}]}), encoding="utf-8")
            res = learn.digest_selection_surface(limit=1)
        finally:
            data.get_bars = old_bars
        rep = json.loads((Path(self.evo) / "factor_eval.json").read_text(encoding="utf-8"))
        self.assertNotIn("good_a", rep.get("skipped_weak", []))
        self.assertEqual(res["skipped"], 0)

    def test_digest_moves_pool_into_surface(self):
        self._fe = self._mock_fe(ic=0.05, max_active=25)
        import data
        old_bars = data.get_bars
        data.get_bars = lambda sym, tf, window=None: ([{"close": 1.0}] * 200, "")
        try:
            sb._save_registry({"n1": {"file": "n1.py"}, "n2": {"file": "n2.py"}})
            res = learn.digest_selection_surface(limit=2)
        finally:
            data.get_bars = old_bars
        self.assertEqual(res["added"], 2)
        rep = json.loads((Path(self.evo) / "factor_eval.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rep["active_factors"]), 2)

    def test_digest_skips_weak_and_memoizes(self):
        self._fe = self._mock_fe(ic=0.001, threshold=0.02)
        import data
        old_bars = data.get_bars
        data.get_bars = lambda sym, tf, window=None: ([{"close": 1.0}] * 200, "")
        try:
            sb._save_registry({"weak_v1": {"file": "weak_v1.py"}})
            res = learn.digest_selection_surface(limit=1)
            again = learn.digest_selection_surface(limit=1)
        finally:
            data.get_bars = old_bars
        self.assertEqual(res["added"], 0)
        self.assertEqual(res["skipped"], 1)
        rep = json.loads((Path(self.evo) / "factor_eval.json").read_text(encoding="utf-8"))
        self.assertIn("weak_v1", rep.get("skipped_weak", []))
        self.assertEqual(again["candidates"], 0, "未达标因子不得每轮重复评估")


if __name__ == "__main__":
    unittest.main()
