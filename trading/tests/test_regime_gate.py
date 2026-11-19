# -*- coding: utf-8 -*-
"""D9 判据：门禁消费条件内评估侧车（`agent/nodes/evolve_gate.py`，**禁区文件**）。

被测行为（本文件断言的全部内容）：
  1. 有可用侧车标签时，**只有「样本内 E」**被判据换成 `inner_E`（条件内期望）。
     **TPY 判据不变**：仍读 `result.trades_per_year`（全笔数/全窗）——`inner_tpy_norm`
     是**纯观测字段**，出现在侧车与 `[REGIME-GATE]` 日志里，**不参与任何否决**
     （M6：`docs/delivery/裁定修正_TPY归一作废.md`；原裁定 4 的"TPY 归一"基于
     一个错读的字段，整体作废）。Payoff 仍用**全样本**（门禁 4b 一字未改）。
     **OOS E 照旧否决**（返工 M1）；全样本 E **只观测、不否决**但必须落日志（M1）。
  2. **fail-open**：无侧车 / 侧车损坏 / 形状不对 / 该候选无标签 / 字段缺失 /
     标签 status 非 ok / 标签冲突 / `inner_n` 地板以下 ⇒ 回到**旧口径**
     （`_final_gate` 走原代码路径），且 `log.warning` 可见
     （同一 cycle 同一原因仅一条，避免刷屏）。
  3. 每个候选一行
     `[REGIME-GATE] key=… gate=… inner_n=… inner_E=… inner_tpy_norm=… 判定=… 原因=…`；
     legacy 候选的判定显式是 `LEGACY`（**不得**读成 PASS）。
  4. 旧→新对照：**同一份候选**，无侧车时被旧口径拒（OOS E / 全样本 E / 全窗 TPY），
     有侧车且条件内 E 过线时放行——这就是 D9 的行为差异，也是"无侧车不得改变行为"的反证。
  5. **返工 M1~M5**（`docs/delivery/裁定_D9返工.md`，上一版被对抗审查判 BLOCK 后重写）：
     · M1：OOS E 在 regime 模式下**照旧否决**（旧用例把"取消 OOS E"钉成 must-pass，
       已按裁定重写：候选必须**先过 OOS E**；另加一条 must-fail 证明 inner_E 高不能
       抵掉 OOS E 不达标）；
     · M2：`inner_n < 30` ⇒ 不参与条件内判定（`warn inner_n_too_small` + legacy）；
     · M3：**已作废**（M6）——成本压力轨回到只读全窗 `trades_per_year`；
     · M4：侧车 `cycle` / `classifier` / 条目 `status` 必须齐全且相符，缺任一 ⇒ legacy；
     · M5：审查员复现的作弊输入（**2 笔 / 条件内 3 天 / TPY 243**）做成回归用例，
       断言它**必须被拒**——拒因是 `inner_n_too_small`（其后由旧口径全窗 TPY 拒），
       **不是** TPY 归一。
  6. **M6（本版）**：删除 `inner_tpy_norm` 判据后必须有两条正面反证——
     (a) `inner_E` 达标 + `inner_n>=30` + `trades_per_year>=120` ⇒ **必须放行**；
     (b) `inner_tpy_norm` 极小（5.0）而 `trades_per_year` 达标 ⇒ **不得因此被拒**。
     另有一条把新口径钉死：regime 模式下 `trades_per_year<120` **仍然必须拒**。

**测试只读**：侧车写在 `tempfile.mkdtemp()`，绝不碰真实 `backtests/`；
`_final_gate` 的重依赖（取数 / DSR / 置换 / 时间外推 / 锁定集 / 台账写入 /
CEO 风控覆盖）全部 mock，测试不联网、不写运行态目录。

判定口径的来源（不是本文件发明的）：`docs/delivery/裁定_条件内评估_v2.md`
裁定 4 + 新 DoD D9 行；阈值仍由 `config.VALIDATE_RULE` 单一真源提供
（`min_expectancy_r=0.20` / `min_trades_per_year=120` / `payoff_ratio_floor=1.50`，
UPGRADE_v5.0_SPEC §2.3.1 授权：原 2.0），
**本补丁未改任何阈值常数**（`inner_n` 地板 30 取 writer 自己的 `specificity_ok`
样本地板，不是新发明的数，见 `evolve_gate.REGIME_MIN_INNER_N` 的注释）。
"""
import contextlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TRADING = os.path.dirname(HERE)
for _p in (os.path.join(TRADING, "agent"), os.path.join(TRADING, "agent", "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import backtest_lib  # noqa: E402
import ceo_controls  # noqa: E402
import combo_structure  # noqa: E402
import evolve_gate  # noqa: E402
import regime_eval  # noqa: E402
import template_breaker  # noqa: E402
import trials_ledger  # noqa: E402

CYCLE = 990001

#: 裁定 3 的侧车条目（10 个必需字段，逐字照抄裁定书）+ `status`。
#: **返工 M4 起 `status` 是必需的**：审查员用 `{"items":[{"key":<base>,"inner_E":999,
#: "inner_tpy_norm":999}]}`（无 cycle / 无 classifier / 无 status）就把旧口径下死在
#: OOS E 的候选洗成 PASS、**0 条 warning**（R_D9_审查 §4 用例 A）⇒ 缺省不再等于合规。
#: `inner_n=58` 是真实 writer 形状（基线 43~58 笔），且 >= M2 地板 30。
ITEM = {
    "key": None,
    "gate": "trend_up",
    "inner_n": 58,
    "outer_n": 785,
    "inner_pf": 2.60,
    "outer_pf": 0.84,
    "inner_E": 0.942,
    "inner_tpy": 534.1,
    "inner_tpy_norm": 534.1,
    "specificity_ok": True,
    "status": "ok",
}


def _reset_warn():
    """清 fail-open 告警去重状态（模块级、按 cycle 自动重置；测试之间必须隔离）。"""
    evolve_gate._REGIME_WARN["cycle"] = object()
    evolve_gate._REGIME_WARN["done"] = set()
    # 侧车身份留痕（M4 推荐半侧）也是"每 cycle 每 sha1 一条"，同样要隔离，
    # 否则第二个用例起 INFO 行被去重吞掉 ⇒ 判据变瞎。
    evolve_gate._REGIME_SIDECAR_ID["cycle"] = object()
    evolve_gate._REGIME_SIDECAR_ID["sha1"] = None


def _cand(**over):
    """一条"带生产口径完整指标"的候选：旧口径下 E/TPY/Payoff 全部过线。

    这样任何失败都只可能来自被测的 D9 逻辑或"被条件内口径取代的那一条"，
    不会与其它门禁纠缠（测试即规格：每条断言只钉一个变量）。
    """
    r = {
        "template": "factor_combo",
        "symbol": "XRPUSDT",
        "tf": "4h",
        "params": {"state_gate": "trend_up",
                   "factors": [{"name": "f_trend_1"}, {"name": "f_vol_2"}]},
        "trades": 110,
        "trades_per_year": 200.0,
        # D-129（门禁 4d）：董事会 F2「年化换手 ≥ 250」真的执法（v5.0 §2.3.1：
        # F2 由 D-129 期的 300 锚定到 250）。
        # 本夹具此前**没有携带**这条度量证据（`turnover_yr` 在回测产物里叫
        # `trades_per_year`，见 `evolve_gate._floor_view`），于是门禁 4d 按
        # 「UNKNOWN 一票否决」把它挡下。补的是**缺失的证据**，不是放宽判据：
        # 400 与「200 单/年 × 2 = 400 换手」同源，且不改动任何断言。
        "turnover_yr": 400.0,
        "win_rate": 0.55,
        "payoff_ratio": 2.50,
        "is_sharpe": 1.20,
        "sharpe": 1.20,
        "years": 1.0,
        "equity_r2": 0.90,
        "recovery_factor": 2.0,
        "cpcv_ratio": 0.80,
        "oos_sharpe": 1.20,
        "oos_win_rate": 0.55,
        "oos_payoff_ratio": 2.50,
        "oos_trades": 20,
        "return_skewness": 0.0,
        "return_kurtosis": 3.0,
        "excess_sharpe": 0.10,
        "pos_slope_ratio": 0.90,
        "worst_trade": -0.01,
        "max_consec_stops": 2,
        "perm_p": 0.01,
        "wf_pos_ratio": 0.90,
        "avg_win": 0.05,
        "avg_loss": -0.02,
    }
    r.update(over)
    return r


def _state(**over):
    st = {"cycle": CYCLE, "tested_count": 100, "locked_tested": {},
          "locked_tested_regions": {}, "locked_region_nb_visits": {}}
    st.update(over)
    return st


def _base_key(r):
    """门禁侧 key 与侧车 base key 同源：population.key_of（= trials_ledger.key_of，D-053）。"""
    return evolve_gate.population.key_of({
        "template": r["template"], "symbol": r["symbol"],
        "tf": r["tf"], "params": r["params"]})


@contextlib.contextmanager
def _stub_gate_deps(cost_result=None):
    """把 `_final_gate` 的重依赖全部替换成确定性桩（唯一目的是隔离被测逻辑）。

    `cost_result`：成本压力轨（O-004）的桩返回值。**判据必须能观测到
    `cost_sensitivity` 是否被调用**（M6 之后触发量只有全窗 TPY，故用
    `assert_called_once` / `assert_not_called` 钉触发面）。
    """
    dsr_diag = {"n_trials": 2500, "n_from_ledger": 2500, "n_from_tested_count": 0,
                "n_floor": 2500, "var_trials": 0.5, "var_measured": 0.5,
                "var_source": "test", "var_floor": 0.5,
                "var_floored_to_floor": False, "n_retained": 2500, "n_pruned": 0,
                "expected_max_sr": 2.0}
    _cost = {"flips_negative": False, "oos_base": 0.10, "oos_stress": 0.05,
             "stress_fee_bps": 9.0}
    if cost_result is not None:
        _cost = cost_result
    with mock.patch.object(evolve_gate, "_load_rows",
                           return_value=([{"close": 1.0}] * 60, "")):
        with mock.patch.object(combo_structure, "structural_credibility",
                               return_value={"k_eff": 1.0, "credibility": 0.6,
                                             "n": 2, "tags": [], "reasons": []}):
            with mock.patch.object(trials_ledger, "derive_dsr_inputs",
                                   return_value=(2500, 0.5, dsr_diag)):
                with mock.patch.object(trials_ledger, "record_discard",
                                       return_value=None):
                    with mock.patch.object(template_breaker, "record_rejection",
                                           return_value=None):
                        with mock.patch.object(ceo_controls, "risk_rule",
                                               return_value={}):
                            with mock.patch.object(
                                    backtest_lib, "deflated_sharpe_ratio",
                                    return_value={"dsr_pvalue": 0.01,
                                                  "deflated_sharpe": 1.0,
                                                  "expected_max_sr": 2.0}):
                                with mock.patch.object(
                                        backtest_lib, "permutation_pvalue",
                                        return_value=0.01):
                                    with mock.patch.object(
                                            backtest_lib, "walk_forward",
                                            return_value=[{"ret": 0.01}] * 4):
                                        with mock.patch.object(
                                                backtest_lib, "run_backtest",
                                                return_value={"sharpe": 1.0,
                                                              "total_return": 0.1}):
                                            with mock.patch.object(
                                                    backtest_lib,
                                                    "cost_sensitivity",
                                                    return_value=_cost) as _cs:
                                                yield _cs


class _SidecarCase(unittest.TestCase):
    """侧车落在临时目录（只读纪律：绝不碰真实 backtests/）。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="d9_regime_gate_")
        self._orig_dbt = evolve_gate.D_BACKTESTS
        evolve_gate.D_BACKTESTS = self.tmp
        _reset_warn()

    def tearDown(self):
        evolve_gate.D_BACKTESTS = self._orig_dbt
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _sidecar_path(self, cycle=CYCLE):
        return os.path.join(self.tmp, "c%03d" % int(cycle),
                            evolve_gate.REGIME_SIDECAR_NAME)

    def _write(self, items, cycle=CYCLE, raw=None, payload=None):
        """落一份侧车。`raw` / `payload` 用于构造"键缺失/形状不对"的侧车（M4 判据）。"""
        d = os.path.join(self.tmp, "c%03d" % int(cycle))
        os.makedirs(d, exist_ok=True)
        path = self._sidecar_path(cycle)
        with open(path, "w", encoding="utf-8") as fh:
            if raw is not None:
                fh.write(raw)
            elif payload is not None:
                json.dump(payload, fh, ensure_ascii=False)
            else:
                json.dump({"cycle": cycle, "classifier": "factor_combo",
                           "items": items}, fh, ensure_ascii=False)
        return path

    def _item(self, key_suffix="#3", **over):
        """侧车条目：key 用**真 writer** 的 `regime_eval.candidate_key` 生成。

        不手抄 `{template}@{symbol}@{tf}:{params}#idx` —— 判据（门禁）与夹具（侧车）
        必须由**同一份键实现**推导，否则键格式一漂移，测试会绿着放行而生产永远
        `label_missing`（本项目 D-071 的老病：两处手抄、各自漂移）。
        """
        it = dict(ITEM)
        it.update(over)
        idx = None if key_suffix in ("", "#-") else int(str(key_suffix).lstrip("#"))
        it["key"] = regime_eval.candidate_key(_cand(), idx)
        return it

    def _decide(self, r=None, key=None, **over):
        r = _cand() if r is None else r
        key = _base_key(r) if key is None else key
        return evolve_gate._regime_gate_decision(_state(), r, key)


class TestRegimeDecision(_SidecarCase):
    """`_regime_gate_decision` 单元判据：判定 + fail-open + 日志可见性。"""

    # ---------------- fail-open（无侧车 / 无标签 / 损坏 / 缺字段） ----------------

    def test_sidecar_missing_legacy_and_warning(self):
        d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertIsNone(d["pass_"])
        self.assertEqual(d["reason"], "sidecar_missing")

    def test_sidecar_missing_warning_is_visible(self):
        with self.assertLogs("evolve", level="WARNING") as cm:
            self._decide()
        self.assertTrue(any("fail-open reason=sidecar_missing" in m for m in cm.output),
                        cm.output)

    def test_sidecar_corrupt_legacy_and_warning(self):
        self._write(None, raw="{not json")
        with self.assertLogs("evolve", level="WARNING") as cm:
            d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "sidecar_corrupt")
        self.assertTrue(any("fail-open reason=sidecar_corrupt" in m for m in cm.output))

    def test_sidecar_bad_shape_legacy(self):
        self._write(None, raw=json.dumps([1, 2, 3]))
        d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "sidecar_bad_shape")

    def test_label_missing_legacy(self):
        # 侧车有标签，但不是这个候选（key 不匹配）⇒ 无 label ⇒ 旧口径
        self._write([self._item()])
        other = _cand(symbol="ZECUSDT")
        d = self._decide(r=other)
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "label_missing")

    def test_field_missing_inner_e_legacy(self):
        it = self._item(inner_E=None)
        self._write([it])
        d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "field_missing")

    def test_inner_tpy_norm_missing_is_observation_only(self):
        """M6：`inner_tpy_norm` 缺失**不得**降级 legacy——它只是观测字段。

        返工 M2/M3 版把它与 `inner_E` 一起当"必需字段"（缺 ⇒ `field_missing` ⇒ 旧口径），
        那等于让一个**不参与判定**的字段通过"有无"改变判决结果 ⇒ 与 M6 的
        "不参与任何否决"直接冲突。正确行为：判定照常（regime + PASS），日志显示 `-`。
        """
        it = self._item()
        it.pop("inner_tpy_norm")
        self._write([it])
        d = self._decide()
        self.assertEqual(d["mode"], "regime")
        self.assertTrue(d["pass_"], d)
        self.assertIn("inner_tpy_norm=-", d["line"])

    def test_non_numeric_field_legacy(self):
        # 返工：审查员指出旧版只断言 `mode` 不断言 `reason`（弱断言）——这里补上
        # `reason`，否则实现若把"非数值"误分类成 `sidecar_corrupt` 也照样绿。
        self._write([self._item(inner_E="not-a-number")])
        d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "field_missing")

    def test_nan_field_legacy(self):
        # NaN 是"读不到"的一种，必须 fail-open，不得当成 0/不合格
        # （`status` / `inner_n` 必须给全：M4/M2 起缺它们会先触发各自的 fail-open，
        #  那样这条用例就测不到 NaN 了——判据必须钉它自己声称的那个变量。）
        raw = ('{"cycle": %d, "classifier": "factor_combo", "items": ['
               '{"key": %s, "gate": "trend_up", "status": "ok", "inner_n": 58, '
               '"inner_E": NaN, "inner_tpy_norm": 600.0}]}'
               % (CYCLE, json.dumps(self._item_key())))
        self._write(None, raw=raw)
        d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "field_missing")

    def _item_key(self):
        return self._item()["key"]

    def test_status_not_ok_legacy(self):
        self._write([self._item(status="insufficient", note="候选零成交")])
        d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "label_status=insufficient")

    # ---------------- 返工 M4：侧车三键（cycle / classifier / status）必须齐全 ----------------
    # 返工前这三个键都是"缺省即放行"：审查员用最小侧车
    # `{"items":[{"key":<base>,"inner_E":999,"inner_tpy_norm":999}]}` 就把候选洗成 PASS，
    # **0 条 warning**（R_D9_审查 §4 用例 A）。

    def test_missing_cycle_legacy_and_warning(self):
        # 最小侧车：只有 items（审查员用例 A 的形状）
        self._write(None, payload={"items": [self._item()]})
        with self.assertLogs("evolve", level="WARNING") as cm:
            d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "cycle_missing")
        self.assertTrue(any("fail-open reason=cycle_missing" in m for m in cm.output),
                        cm.output)

    def test_missing_classifier_legacy_and_warning(self):
        self._write(None, payload={"cycle": CYCLE, "items": [self._item()]})
        with self.assertLogs("evolve", level="WARNING") as cm:
            d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "classifier_missing")
        self.assertTrue(any("fail-open reason=classifier_missing" in m
                            for m in cm.output), cm.output)

    def test_missing_item_status_legacy_and_warning(self):
        it = self._item()
        it.pop("status")
        self._write([it])
        with self.assertLogs("evolve", level="WARNING") as cm:
            d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "status_missing")
        self.assertTrue(any("fail-open reason=status_missing" in m for m in cm.output),
                        cm.output)

    def test_non_integer_cycle_legacy(self):
        # 返工前：cycle 不可解析 ⇒ `_payload_cyc=None` ⇒ 跳过校验照常消费（=放行）
        self._write(None, payload={"cycle": "not-a-cycle",
                                   "classifier": "factor_combo",
                                   "items": [self._item()]})
        d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "cycle_invalid")

    # ---------------- 返工 M2：`inner_n` 地板 30 ----------------

    def test_inner_n_below_floor_legacy_and_warning(self):
        # 地板是**独立**判据（M6 起理由 = `inner_E` 在 2 笔上是噪声，与 TPY 无关）：
        # 这里 `inner_E`/`inner_tpy_norm` 都设在过线一侧，拒它只能靠 `inner_n` 地板。
        self._write([self._item(inner_n=2, inner_E=1.5, inner_tpy_norm=120.0)])
        with self.assertLogs("evolve", level="WARNING") as cm:
            d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "inner_n_too_small")
        self.assertTrue(any("fail-open reason=inner_n_too_small" in m for m in cm.output),
                        cm.output)
        # 判定行必须**在一行里**能看出样本量是 2（M2 的可见性要求）
        self.assertIn("inner_n=2", d["line"])
        self.assertIn("判定=LEGACY", d["line"])

    def test_inner_n_missing_legacy(self):
        it = self._item()
        it.pop("inner_n")
        self._write([it])
        d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "inner_n_too_small")

    def test_inner_n_at_floor_30_is_regime(self):
        # 地板是 >=：30 笔 / 120 单/年 ⇒ 条件内停留 0.25 年 ⇒ 必须参与条件内判定
        self._write([self._item(inner_n=30, inner_E=0.942, inner_tpy_norm=120.0)])
        d = self._decide()
        self.assertEqual(d["mode"], "regime")
        self.assertTrue(d["pass_"], d)
        self.assertIn("inner_n=30", d["line"])

    # ---------------- 返工 M4 推荐半侧：侧车身份（sha1_16）落日志 ----------------

    def test_sidecar_identity_sha1_logged(self):
        import hashlib
        path = self._write([self._item()])
        with open(path, "rb") as fh:
            sha1_16 = hashlib.sha1(fh.read()).hexdigest()[:16]
        with self.assertLogs("evolve", level="INFO") as cm:
            self._decide()
        lines = [m for m in cm.output if "[REGIME-GATE] sidecar" in m]
        self.assertEqual(len(lines), 1, cm.output)
        self.assertIn("sha1_16=%s" % sha1_16, lines[0])
        self.assertIn("classifier=factor_combo", lines[0])

    def test_duplicate_base_keys_disagree_legacy(self):
        a = self._item("#1", inner_E=0.5)
        b = self._item("#2", inner_E=0.1)
        self._write([a, b])
        d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "label_ambiguous")

    def test_no_cycle_legacy_and_warning(self):
        r = _cand()
        with self.assertLogs("evolve", level="WARNING") as cm:
            d = evolve_gate._regime_gate_decision({"cycle": None}, r, _base_key(r))
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "no_cycle")
        self.assertTrue(any("fail-open reason=no_cycle" in m for m in cm.output))

    def test_internal_error_fails_open(self):
        with mock.patch.object(evolve_gate, "_regime_sidecar_items",
                               side_effect=RuntimeError("boom")):
            d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "internal_error")

    def test_warn_dedup_same_cycle_one_warning(self):
        with self.assertLogs("evolve", level="WARNING") as cm:
            self._decide()
            self._decide()
        self.assertEqual(sum("fail-open" in m for m in cm.output), 1, cm.output)

    # ---------------- must-pass / must-fail（条件内口径本身） ----------------

    def test_must_pass_inner_metrics(self):
        self._write([self._item(inner_E=0.942, inner_tpy_norm=534.1)])
        d = self._decide()
        self.assertEqual(d["mode"], "regime")
        self.assertTrue(d["pass_"])
        self.assertTrue(d["pass_e"])
        # M6：TPY 归一已作废 ⇒ 分项判据**不存在**（不是 True 也不是 False，而是 None）
        self.assertIsNone(d["pass_tpy"])
        self.assertEqual(d["inner_tpy_norm"], 534.1)   # 仍作为观测值可取

    def test_must_fail_inner_e_only(self):
        # 条件内 E 不达标 ⇒ 拒（TPY 与它无关，本用例不给 TPY 任何作用空间）
        self._write([self._item(inner_E=0.19, inner_tpy_norm=534.1)])
        d = self._decide()
        self.assertEqual(d["mode"], "regime")
        self.assertFalse(d["pass_"])
        self.assertFalse(d["pass_e"])
        self.assertIn("inner_E", d["reason"])

    def test_boundary_equal_thresholds_pass(self):
        # E 的判据是 >=（与旧口径一致），等于阈值必须过
        self._write([self._item(inner_E=0.20, inner_tpy_norm=120.0)])
        d = self._decide()
        self.assertTrue(d["pass_"], d)

    def test_uses_inner_tpy_norm_not_inner_tpy(self):
        """M6 改写：**两个 TPY 字段都不再参与判定**，只作观测。

        返工版这条断言"`inner_tpy_norm` 过线 ⇒ 放行"，隐含"它可以拒人"；M6 之后
        它连过线都不需要：这里把 `inner_tpy`=13.2、`inner_tpy_norm`=5.0（都远低于
        120）而 `inner_E` 达标 ⇒ **必须放行**，且日志里仍能看到那个 5.0。
        """
        self._write([self._item(inner_E=0.942, inner_tpy=13.2,
                                inner_tpy_norm=5.0)])
        d = self._decide()
        self.assertEqual(d["mode"], "regime")
        self.assertTrue(d["pass_"], d)
        self.assertIn("inner_tpy_norm=5.0000", d["line"])
        self.assertIsNone(d["pass_tpy"])

    def test_specificity_ok_is_diagnostic_not_new_veto(self):
        # D9 裁定只改 E/TPY 两个口径；`specificity_ok` 是诊断字段，本补丁**不**新增
        # 硬否决（新增判据须独立裁定）。这条把"现状"钉死，防未来悄悄加门。
        self._write([self._item(specificity_ok=False)])
        d = self._decide()
        self.assertEqual(d["mode"], "regime")
        self.assertTrue(d["pass_"])

    def test_classifier_not_factor_combo_legacy(self):
        # 裁定 1：`state_labels`（ER0.35）是诊断口径，明令不得作为判据 ⇒ fail-open
        raw = json.dumps({"cycle": CYCLE, "classifier": "state_labels",
                          "items": [self._item()]}, ensure_ascii=False)
        self._write(None, raw=raw)
        with self.assertLogs("evolve", level="WARNING") as cm:
            d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "classifier_mismatch")
        self.assertTrue(any("fail-open reason=classifier_mismatch" in m
                            for m in cm.output))

    def test_payload_cycle_mismatch_legacy(self):
        # 顶层 `cycle` 与当前轮不符 = 读到了别轮次的侧车（拷贝/残留）⇒ 不得错用
        self._write([self._item()], cycle=CYCLE)
        p = os.path.join(self.tmp, "c%03d" % CYCLE, evolve_gate.REGIME_SIDECAR_NAME)
        payload = json.load(open(p, encoding="utf-8"))
        payload["cycle"] = CYCLE - 1
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
        d = self._decide()
        self.assertEqual(d["mode"], "legacy")
        self.assertEqual(d["reason"], "cycle_mismatch")

    def test_small_cycle_uses_backtest_zero_padded_dir(self):
        # 目录名必须与 backtest.py:111 的 `c{cycle:03d}` 逐字相同。
        # 抄成 `c%s` 会在 cycle<1000 时永远读不到侧车（本次写错过一次，故钉死）。
        self._write([self._item()], cycle=7)
        r = _cand()
        d = evolve_gate._regime_gate_decision({"cycle": 7}, r, _base_key(r))
        self.assertEqual(d["mode"], "regime")

    def test_duplicate_base_keys_agree_used(self):
        self._write([self._item("#1", inner_E=0.5, inner_tpy_norm=300.0),
                     self._item("#2", inner_E=0.5, inner_tpy_norm=300.0)])
        d = self._decide()
        self.assertEqual(d["mode"], "regime")
        self.assertTrue(d["pass_"])

    def test_exact_key_without_index_suffix_matches(self):
        # 也接受不带 `#idx` 的 key（更宽松的上游 writer 不会因此失效）
        it = self._item()
        it["key"] = _base_key(_cand())
        self._write([it])
        self.assertEqual(self._decide()["mode"], "regime")

    # ---------------- 日志行（逐条） ----------------

    def test_log_line_fields_for_regime_pass(self):
        self._write([self._item()])
        with self.assertLogs("evolve", level="INFO") as cm:
            self._decide()
        lines = [m for m in cm.output if "[REGIME-GATE]" in m and "判定=" in m]
        self.assertEqual(len(lines), 1, cm.output)
        line = lines[0]
        for token in ("key=", "gate=trend_up", "inner_E=0.9420",
                      "inner_tpy_norm=534.1000", "判定=PASS", "原因="):
            self.assertIn(token, line)

    def test_log_line_legacy_is_not_pass(self):
        with self.assertLogs("evolve", level="INFO") as cm:
            self._decide()
        lines = [m for m in cm.output if "[REGIME-GATE]" in m and "判定=" in m]
        self.assertEqual(len(lines), 1, cm.output)
        self.assertIn("判定=LEGACY", lines[0])
        self.assertNotIn("判定=PASS", lines[0])

    def test_log_line_fail_uses_warning(self):
        self._write([self._item(inner_E=0.1)])
        with self.assertLogs("evolve", level="WARNING") as cm:
            self._decide()
        self.assertTrue(any("判定=FAIL" in m for m in cm.output), cm.output)


class TestFinalGateWiring(_SidecarCase):
    """`_final_gate` 接线判据（旧→新对照就写在这里）。"""

    def test_must_pass_conditional_candidate_is_released(self):
        """must-pass（**返工 M5 重写**）：候选**先过 OOS E**，再由 `inner_E` 取代样本内 E。

        返工前这条写的是 `_cand(win_rate=0.30, oos_win_rate=0.30)`——OOS E 也不达标，
        却断言"放行"，等于把"取消 OOS E"钉成规格（R_D9_审查 §5 第 1 条，B1）。
        现按裁定 M1：OOS E **照旧否决**，故本用例把 OOS 侧改成达标（0.55/2.5 ⇒ OOS E
        =+0.925R），只让**全样本 E**不达标（0.30/2.5 ⇒ +0.05R < 0.20R）——
        这才是"条件内 E 取代**样本内** E"的正确形状。
        """
        r = _cand(win_rate=0.30)          # 全样本 E = +0.05R < 0.20R
        self.assertEqual(r["oos_win_rate"], 0.55)   # OOS E = +0.925R 达标（M1）
        self._write([self._item(inner_E=0.942, inner_tpy_norm=534.1)])
        with _stub_gate_deps():
            info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNotNone(info, why)
        self.assertEqual(why, "pass")

    def test_full_sample_e_observed_not_vetoed_in_regime(self):
        """M1：全样本 E 不达标**不否决**，但必须作为观测字段落日志（可与 inner_E 对比）。"""
        r = _cand(win_rate=0.30)          # 全样本 E = +0.05R
        self._write([self._item(inner_E=0.942, inner_tpy_norm=534.1)])
        with self.assertLogs("evolve", level="INFO") as cm:
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNotNone(info, why)
        obs = [m for m in cm.output if "观测全样本E" in m]
        self.assertEqual(len(obs), 1, cm.output)
        self.assertIn("full_E=+0.0500R", obs[0])
        self.assertIn("inner_E=0.9420", obs[0])
        # 观测行不得被误读成判定行（判定行是每个候选一行、含 `判定=`）
        self.assertNotIn("判定=", obs[0])

    def test_must_fail_oos_e_below_gate_despite_inner_e(self):
        """must-fail（M1/M5 #4）：**OOS E 不达标必须拒**，不得因 inner_E 高而放行。

        这是返工前那条 must-pass 的**反向钉死**：OOS E=+0.05R，inner_E=0.942R。
        """
        r = _cand(oos_win_rate=0.30)      # OOS E = 0.30*2.5-0.70 = +0.05R
        self._write([self._item(inner_E=0.942, inner_tpy_norm=534.1)])
        with self.assertLogs("evolve", level="WARNING"):
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertTrue(why.startswith("OOS数学期望不足"), why)
        self.assertIn("E=+0.05R", why)

    def test_no_sidecar_same_candidate_rejected_by_legacy_oos_e(self):
        """must-fail：无侧车 ⇒ 回到旧口径（同一候选在 OOS E 处被拒，行为未变）。"""
        r = _cand(win_rate=0.30, oos_win_rate=0.30)
        with self.assertLogs("evolve", level="WARNING"):
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertTrue(why.startswith("OOS数学期望不足"), why)

    def test_must_pass_inner_e_with_tpy_gate_satisfied(self):
        """must-pass（M6 新增 #1）：`inner_E` 达标 + `inner_n>=30` + `trades_per_year>=120`
        ⇒ **必须放行**，证明"TPY 归一"不再起作用（返工版会因 `inner_tpy_norm` 成为硬门
        而在这条上转红，M6 之后它已不是判据）。

        候选的其余指标全部过线（`_cand()` 默认值），故唯一可能拒它的就是被删掉的
        条件内 TPY 判据。
        """
        r = _cand(trades_per_year=200.0)
        self._write([self._item(inner_n=58, inner_E=0.942, inner_tpy_norm=534.1)])
        with _stub_gate_deps():
            info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNotNone(info, why)
        self.assertEqual(why, "pass")

    def test_small_inner_tpy_norm_does_not_reject_when_tpy_ok(self):
        """must-pass（M6 新增 #2）：`inner_tpy_norm` 极小（5.0）但 `trades_per_year` 达标
        ⇒ **不得因此被拒**。

        这是"删掉判据"的**反向证据**：只要还有任何一条代码路径消费 `inner_tpy_norm`，
        5.0 < 120 就会把这条候选打掉（返工版正是如此）。日志里仍须能看到 5.0——它是
        观测字段，删的是**判据**不是**可见性**。
        """
        r = _cand(trades_per_year=120.0)
        self._write([self._item(inner_n=58, inner_E=0.942, inner_tpy_norm=5.0)])
        with self.assertLogs("evolve", level="INFO") as cm:
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNotNone(info, why)
        self.assertEqual(why, "pass")
        self.assertNotIn("频次", why)
        lines = [m for m in cm.output if "[REGIME-GATE] key=" in m and "判定=" in m]
        self.assertEqual(len(lines), 1, cm.output)
        self.assertIn("判定=PASS", lines[0])
        self.assertIn("inner_tpy_norm=5.0000", lines[0])

    def test_regime_mode_tpy_still_enforced_by_full_window(self):
        """M6 口径钉死：有侧车时频次判据**仍是全窗 `trades_per_year`** ⇒ 不达标必须拒。

        与上面两条互补：删的是 `inner_tpy_norm` 判据，**不是** TPY 判据本身。
        返工版在这里加了 `_rg["mode"] != "regime"` 守卫（全窗 TPY 段被跳过），
        M6 已移除该守卫。
        """
        r = _cand(trades_per_year=50.0)          # 全窗 TPY 不达标
        self._write([self._item(inner_n=58, inner_E=0.942, inner_tpy_norm=534.1)])
        with self.assertLogs("evolve", level="WARNING"):
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertIn("年化交易频次不足(TPY=50.0", why)
        self.assertNotIn("条件内年化频次不足", why)   # 那条判据已删除

    def test_must_fail_conditional_e_below_gate(self):
        r = _cand()
        self._write([self._item(inner_E=0.05, inner_tpy_norm=534.1)])
        with _stub_gate_deps():
            info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertIn("条件内数学期望不足", why)

    def test_payoff_gate_still_full_sample(self):
        """Payoff 不变（全样本）：条件内标签再好，全样本实绩赔率 <1.50（v5.0 §2.3.1 地板）仍被 4b 拒。

        侧车故意给 `inner_pf=5.0`——若门禁偷用条件内 PF 就会放行，这条会转红。
        `oos_win_rate=0.65` 是 M1 的连带修正：OOS E 现在**照旧否决**（0.65×1.0−0.35
        = +0.30R 达标），否则本用例会先死在 OOS E 而测不到 4b（判据只能钉一个变量）。
        """
        r = _cand(payoff_ratio=1.0, oos_trades=5, oos_payoff_ratio=1.0,
                  oos_win_rate=0.65)
        self._write([self._item(inner_E=0.942, inner_tpy_norm=534.1, inner_pf=5.0)])
        with _stub_gate_deps():
            info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertIn("盈亏比塌陷", why)

    def test_legacy_tpy_still_enforced_without_sidecar(self):
        r = _cand(trades_per_year=50.0)
        with self.assertLogs("evolve", level="WARNING"):
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertIn("年化交易频次不足(TPY=50.0", why)

    def test_legacy_full_e_still_enforced_without_sidecar(self):
        # OOS E 用高值（不先触发 OOS 门），全样本 E = 0.30*2.5-0.70 = +0.05R < 0.20
        r = _cand(win_rate=0.30, oos_win_rate=0.55)
        with self.assertLogs("evolve", level="WARNING"):
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertIn("全样本数学期望不足", why)

    def test_regime_label_does_not_disable_other_gates(self):
        # D9/M6 只改「样本内 E」：其余门禁在条件内模式下照常执法。
        # 探针门选择说明（UPGRADE_v5.0_SPEC §2.3.1）：原探针门是 R2（equity_r2=0.50 <
        # 旧地板 0.75），但 v5.0 §2.3.1 把三项"净值形态"地板（equity_r2/pos_slope/
        # recovery_factor）统一授权置 0.0（门禁代码保留、阈值归零 ⇒ 数学上恒真），
        # R2 不再能拒任何候选。本用例改用 v5.0 **未改动**的 CPCV 地板（cpcv_floor=0.60，
        # 见 VALIDATE_RULE）作探针：cpcv_ratio=0.50 < 0.60 ⇒ 必须在门禁 3 被拒。
        # 不变量原样保留：regime 标签不得让 E 门之外的任何其他门静默失效。
        r = _cand(cpcv_ratio=0.50)
        self._write([self._item()])
        with _stub_gate_deps():
            info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertIn("CPCV样本外效率不足", why)

    # ---------------- 返工 M2 / M5：小样本、小分母必须被拒 ----------------

    def test_must_fail_inner_n_2_small_sample(self):
        """must-fail（M5 #1）：`inner_n=2` ⇒ 不参与条件内判定 ⇒ 回旧口径 ⇒ 拒。"""
        r = _cand(trades_per_year=0.62)
        self._write([self._item(inner_n=2, inner_E=1.5, inner_tpy_norm=120.0)])
        with self.assertLogs("evolve", level="WARNING") as cm:
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertTrue(any("fail-open reason=inner_n_too_small" in m for m in cm.output),
                        cm.output)
        self.assertIn("年化交易频次不足", why)
        self.assertIn("TPY=0.6", why)

    def test_must_fail_dwell_3_days_small_denominator(self):
        """must-fail（M5 #2）：条件内只停留 **3 天**、2 笔 ⇒ 小分母把 TPY 放大到 243/年。

        这里先把放大算出来再断言：`inner_tpy_norm = inner_n / 条件内年数`
        = 2 / (3/365.25) ≈ 243.3。**M6 之后这个 243.3 连判据都不是**（TPY 归一作废），
        拒它靠的是 `inner_n` 地板——即"2 笔上的 `inner_E` 是噪声"这条统计底线；
        降级 legacy 后由旧口径全窗 TPY（0.62 < 120）兜住。
        """
        dwell_years = 3.0 / 365.25
        tpy_norm = 2.0 / dwell_years
        self.assertAlmostEqual(tpy_norm, 243.3, delta=0.2)
        self.assertGreaterEqual(tpy_norm, 120.0)
        r = _cand(trades_per_year=0.62)
        self._write([self._item(inner_n=2, inner_E=1.5,
                                inner_tpy_norm=round(tpy_norm, 1))])
        with self.assertLogs("evolve", level="WARNING"):
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertIn("年化交易频次不足", why)

    def test_regression_cheat_input_2_trades_3_days_tpy243_must_reject(self):
        """回归（M5 末条，M6 复核）：**审查员复现的那个作弊输入必须被拒**。

        输入形状 = R_D9_审查 §7 的 S2（由**未改动的真实 writer** 端到端产出，不是手写）：
        `status=ok / inner_n=2 / inner_E=1.5 / inner_tpy_norm=243.3`，全窗 TPY 仅 0.62。
        返工前：`判定=PASS` ⇒ 放行（B2）。**M6 之后拒因不是 TPY 归一，而是 `inner_n` 地板**：
          · 判定行可见且是 `判定=LEGACY 原因=inner_n_too_small`（不是 PASS）；
          · 判定行里的 `inner_tpy_norm=-`（该路径未解析它；无论解析与否它都不再是判据）；
          · `_final_gate` 实际拒绝（由旧口径全窗 TPY 0.62 < 120 拒）。
        """
        r = _cand(trades_per_year=0.62)
        self._write([self._item(inner_n=2, inner_E=1.5, inner_tpy_norm=243.3)])
        # 判定行（LEGACY）走 INFO、fail-open 告警走 WARNING ⇒ 这里按 INFO 收
        with self.assertLogs("evolve", level="INFO") as cm:
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info, "作弊输入被放行了：%r" % (info,))
        lines = [m for m in cm.output if "[REGIME-GATE] key=" in m and "判定=" in m]
        self.assertEqual(len(lines), 1, cm.output)
        self.assertIn("判定=LEGACY", lines[0])
        self.assertIn("原因=inner_n_too_small", lines[0])
        self.assertIn("inner_n=2", lines[0])
        self.assertIn("inner_tpy_norm=-", lines[0])
        self.assertIn("年化交易频次不足", why)
        self.assertIn("TPY=0.6", why)

    # ---------------- 返工 M4 / M5：侧车三键缺失必须被拒（不得洗白） ----------------

    def test_must_fail_sidecar_missing_cycle(self):
        """must-fail（M5 #3a）：侧车缺 `cycle` ⇒ legacy ⇒ 旧口径拒（不得被洗白成 PASS）。"""
        r = _cand(oos_win_rate=0.30)      # 旧口径死在 OOS E
        self._write(None, payload={"classifier": "factor_combo",
                                   "items": [self._item()]})
        with self.assertLogs("evolve", level="WARNING") as cm:
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertTrue(why.startswith("OOS数学期望不足"), why)
        self.assertTrue(any("reason=cycle_missing" in m for m in cm.output), cm.output)

    def test_must_fail_sidecar_missing_classifier(self):
        """must-fail（M5 #3b）：侧车缺 `classifier` ⇒ legacy ⇒ 旧口径拒。"""
        r = _cand(oos_win_rate=0.30)
        self._write(None, payload={"cycle": CYCLE, "items": [self._item()]})
        with self.assertLogs("evolve", level="WARNING") as cm:
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertTrue(why.startswith("OOS数学期望不足"), why)
        self.assertTrue(any("reason=classifier_missing" in m for m in cm.output),
                        cm.output)

    def test_must_fail_item_missing_status(self):
        """must-fail（M4）：条目缺 `status`（审查员用例 A 的最小格式）⇒ legacy ⇒ 拒。"""
        r = _cand(oos_win_rate=0.30)
        it = self._item()
        it.pop("status")
        self._write([it])
        with self.assertLogs("evolve", level="WARNING") as cm:
            with _stub_gate_deps():
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertTrue(why.startswith("OOS数学期望不足"), why)
        self.assertTrue(any("reason=status_missing" in m for m in cm.output), cm.output)

    # ---------------- M6：成本压力轨回到"只读全窗 TPY"（M3 已作废） ----------------

    def test_cost_stress_triggered_in_regime_mode_by_full_tpy(self):
        """M6：regime 模式下成本压力轨仍由**全窗 `trades_per_year`** 触发。

        返工 M3 曾把触发量改成 `inner_tpy_norm`（第二触发条件）。M6 撤回后，本条用
        "全窗 200 > 60"触发，并断言 `cost_sensitivity` **确实被调用**——
        这样"regime 模式不得让安全轨静默失效"这一点仍有判据（删的是第二触发量，
        不是整条安全轨）。
        """
        r = _cand(trades_per_year=200.0)
        self._write([self._item(inner_E=0.942, inner_tpy_norm=534.1)])
        with _stub_gate_deps(cost_result={"flips_negative": True, "oos_base": 0.10,
                                          "oos_stress": -0.02,
                                          "stress_fee_bps": 9.0}) as cs:
            info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertIn("成本压力OOS转负", why)
        cs.assert_called_once()

    def test_small_inner_tpy_norm_does_not_trigger_cost_stress(self):
        """M6 反向：`inner_tpy_norm` 再大**也不得**触发成本压力轨（它已不是门禁口径）。

        D-138 下 `min_trades_per_year=52`，取 `trades_per_year=60.0`：过频次门(60>=52)，
        且恰好不 > 60 ⇒ 若代码里还留着 M3 的第二触发量（regime 且 `inner_tpy_norm=534.1 > 60`），
        `cost_sensitivity` 会被调用 ⇒ 本用例转红。
        """
        r = _cand(trades_per_year=60.0)   # 过 52 频次门，但恰好不 > 60（不触发成本轨）
        self._write([self._item(inner_E=0.942, inner_tpy_norm=534.1)])
        with _stub_gate_deps() as cs:
            info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNotNone(info, f"TPY=60.0 应通过频次门(52)且不触发成本压力轨: {why}")
        cs.assert_not_called()                    # 成本轨**没有**被 inner_tpy_norm 触发

    def test_cost_stress_legacy_trigger_unchanged(self):
        """对照（M3 只加不减）：无侧车、全窗 TPY=200 ⇒ 旧触发量照旧触发成本压力轨。"""
        r = _cand(trades_per_year=200.0)
        with self.assertLogs("evolve", level="WARNING"):
            with _stub_gate_deps(cost_result={"flips_negative": True, "oos_base": 0.10,
                                              "oos_stress": -0.02,
                                              "stress_fee_bps": 9.0}):
                info, why = evolve_gate._final_gate(_state(), r)
        self.assertIsNone(info)
        self.assertIn("成本压力OOS转负", why)

    def test_every_candidate_gets_a_regime_gate_line(self):
        r = _cand()
        self._write([self._item()])
        with self.assertLogs("evolve", level="INFO") as cm:
            with _stub_gate_deps():
                evolve_gate._final_gate(_state(), r)
        lines = [m for m in cm.output if "[REGIME-GATE]" in m and "判定=" in m]
        self.assertEqual(len(lines), 1, cm.output)
        self.assertIn("判定=PASS", lines[0])


class TestContractLocks(unittest.TestCase):
    """判据与实现之间不得各自手抄（D-071 家族：判据与实现不一致是本项目最大隐性缺陷源）。

    门禁里的两个"约定值"都在 `regime_eval`（writer 侧）有真源。门禁**不 import** 该
    模块（不把门禁绑在 writer 的可导入性上），改用这两条锁钉死"两处必须逐字相同"：
    真源一改，这里先红，迫使两边一起改。
    """

    def test_sidecar_classifier_matches_writer(self):
        self.assertEqual(evolve_gate.REGIME_SIDECAR_CLASSIFIER,
                         regime_eval.PRIMARY_CLASSIFIER)

    def test_inner_n_floor_matches_writer_specificity_floor(self):
        """M2 的地板必须等于 writer 自己的 `specificity_ok` 样本地板（不是新发明的数）。

        D-129 起这条锁拆成**两条**（拆的理由：地板从"两处各写一个 30"变成
        "一处 `relax_ladder.effective()`,level 0 == 30"）：
          ① **level 0 的值**仍被钉死：`regime_eval.MIN_INNER_N == 30` 且
             == `evolve_gate.REGIME_MIN_INNER_N`（两个常量都降级为"基线常量"）；
          ② **判定处必须委托**：`regime_eval._evaluate` 用 `effective_inner_n_floor()`
             而不是字面量 —— 否则放宽阶梯推进后侧车与门禁会用两把不同的尺子。
        """
        import inspect
        self.assertEqual(regime_eval.MIN_INNER_N, 30)
        self.assertEqual(evolve_gate.REGIME_MIN_INNER_N, 30)
        self.assertEqual(regime_eval.MIN_INNER_N, evolve_gate.REGIME_MIN_INNER_N)
        src = inspect.getsource(regime_eval._evaluate)
        self.assertIn("effective_inner_n_floor()", src,
                      "判定处必须委托生效地板（D-129 单一真源）")


if __name__ == "__main__":
    unittest.main()
