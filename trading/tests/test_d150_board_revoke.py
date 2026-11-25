# -*- coding: utf-8 -*-
"""D-150：board_request.revoke + is_approved 认撤回；L5 撤回后 dsr_pass 回到 p<=0.05。

零写入真实运行目录（所有路径重定向 tmp）、零外发（DSH_TEST_MODE + _notify 打桩）。
"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
os.environ.setdefault("DSH_TEST_MODE", "1")
os.environ.setdefault("RELAX_STATE_PATH",
                      os.path.join(tempfile.mkdtemp(prefix="d150_env_"), "relax_state.json"))

import relax_ladder as R  # noqa: E402

BR = R._board  # 与 relax_ladder 判定用的是同一个模块实例

_ENV = ("DSH_STATE_DIR", "DSH_BOARD_ORDERS_FILE", "RELAX_STATE_PATH", "DSR_LEDGER_DIR")


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d150_")
        self._old = {k: os.environ.get(k) for k in _ENV}
        os.environ["DSH_STATE_DIR"] = self.tmp
        os.environ["DSH_BOARD_ORDERS_FILE"] = os.path.join(self.tmp, "ceo_orders.json")
        os.environ["RELAX_STATE_PATH"] = os.path.join(self.tmp, "relax_state.json")
        os.environ["DSR_LEDGER_DIR"] = os.path.join(self.tmp, "ledger")
        self._old_audit = R.AUDIT_FILE
        R.AUDIT_FILE = os.path.join(self.tmp, "audit.json")
        self._old_notify = BR._notify
        BR._notify = lambda text: False          # 零外发
        R.clear_cache()

    def tearDown(self):
        BR._notify = self._old_notify
        R.AUDIT_FILE = self._old_audit
        for k, v in self._old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        R.clear_cache()

    def _approve(self, item="LADDER_5"):
        r = BR.submit(item, "p<=0.05", "p99", "测试用申请")
        self.assertTrue(BR.approve(r["id"]))
        self.assertTrue(BR.is_approved(item))
        return r["id"]


class TestRevoke(_Base):
    def test_revoke_by_item_makes_is_approved_false(self):
        rid = self._approve()
        self.assertTrue(BR.revoke("LADDER_5", by="operator", note="D-150 test"))
        self.assertFalse(BR.is_approved("LADDER_5"))
        v = [x for x in BR._load()["requests"] if x["id"] == rid][0]
        self.assertEqual(v["status"], "revoked")
        self.assertEqual(v["revoked_by"], "operator")
        self.assertEqual(v["note"], "D-150 test")
        self.assertTrue(v.get("revoked_at"))
        self.assertTrue(v.get("approved_at"), "旧批准字段必须保留留痕")
        d = BR.digest()
        self.assertEqual(d["n_revoked"], 1)
        self.assertIn("LADDER_5", d["revoked_items"])
        self.assertEqual(BR.pending(), [])
        raw = json.load(open(os.environ["DSH_BOARD_ORDERS_FILE"], encoding="utf-8"))
        self.assertEqual([r["status"] for r in raw if r["id"] == rid], ["board_revoked"])

    def test_revoke_by_id(self):
        rid = self._approve()
        self.assertTrue(BR.revoke(rid))
        self.assertFalse(BR.is_approved("LADDER_5"))

    def test_revoke_missing_returns_false(self):
        self.assertFalse(BR.revoke("NO_SUCH_ID"))
        self.assertFalse(BR.revoke("LADDER_5"))       # 无 approved 记录
        self._approve()
        self.assertTrue(BR.revoke("LADDER_5"))
        self.assertFalse(BR.revoke("LADDER_5"))       # 已撤回不重复撤

    def test_revoke_does_not_touch_pending(self):
        BR.submit("LADDER_5", "a", "b", "仅 pending")
        self.assertFalse(BR.revoke("LADDER_5"))
        self.assertEqual(len(BR.pending()), 1)


class TestLadder5FallsBack(_Base):
    def _level5(self):
        with open(os.environ["RELAX_STATE_PATH"], "w", encoding="utf-8") as f:
            json.dump({"level": 5}, f)
        R.clear_cache()

    def test_level5_after_revoke_uses_pvalue(self):
        self._approve()
        self.assertTrue(BR.revoke("LADDER_5"))
        self._level5()
        self.assertFalse(R._ladder5_approved())
        for pv in (0.0, 0.04, 0.05, 0.0501, 0.06, 0.99):
            self.assertEqual(R.dsr_pass(99.0, {"dsr_pvalue": pv}), pv <= 0.05,
                             "撤回后 p=%r 必须按 level 0 判" % pv)
        self.assertFalse(R.dsr_pass(99.0, {}), "dsr_pvalue 缺失 ⇒ 否决")


class TestZeroRealWrites(_Base):
    def test_store_paths_are_sandboxed(self):
        self.assertTrue(str(BR._orders_path()).startswith(self.tmp))
        self.assertTrue(R.state_path().startswith(self.tmp))


if __name__ == "__main__":
    unittest.main()
