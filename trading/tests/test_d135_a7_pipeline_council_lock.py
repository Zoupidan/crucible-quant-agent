#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D-135 / UPGRADE v5.0 验收锁 A7 —— 流水线纯 ATR 化 + council 门禁死因锚（终审怀疑 #6）。

## 锁什么（对应返工令怀疑 #6 的哪个点）

审计原话（怀疑 #6）：支柱四零单测锁 + A1 主场景 trades 断言对 v4 假绿 —— 这直接导致
「`_mechanic_harden` 硬塞 `trail_act=0.018` 架空 1R 缓冲」的缺陷畅通无阻。本文件把
R1/R2 刚落地的三块新契约钉成机械判据：

  a. `worker_pipeline._mechanic_harden` 缺省 combo：输出含 ATR 三键
     （sl_atr=1.5 / tp_atr=4.5 / trail_atr=2.0，= `_ATR_DEFAULTS`）且**不含
     `trail_act`** —— 这是怀疑 #2（= #6 的具体缺陷路径）的回归锁：静态预填
     trail_act 一旦复辟（架空 backtest_lib 的动态 1R 缓冲，VPS c15034/c15046
     实证畸形混血 params），本锁当场红。
  b. 上游**显式**给出的 trail_act / ATR 键 ⇒ 原样透传（`_EXIT_OPTIONAL_KEYS`
     白名单语义：已设值绝不覆写、绝不二次合成）。
  c. `PIPELINE_TELEMETRY` 四键（AlphaMiner / ComboArchitect / PayoffActuary /
     RedVerifier）逐字存在；Step3/4 确定性引擎 `llm_calls==0`、`elapsed_ms>0`、
     status=="deterministic_ok"；RedVerifier 含 `atr_exits` / `intercepted_lookahead`。
  d. optimize / challenge 各 4 个 ATR 原型：变体出场键集**恰等**原型键集（无固定
     sl/tp/trail/trail_act 残留；atr_trail_runner 无 tp/tp_atr ——「上不封顶靠 ATR
     追踪奔跑」语义）。
  e. `council._gate_death_header`：① Top 死因（含计数/族数/最近时间）注入主席预审 /
     挑战官 / 合规官 / 终审**四份** prompt 头部；② 空数据 / 读不到时显式披露
     （不抛异常、不伪造 Top-N）。

## 判据必须自证能变红（本仓库方法论 §9 #6 / D-071：判据与 docstring 不一致是最大隐性缺陷）

每条锁写成模块级判负函数 `_lock_*_failures()`：判据不过 ⇒ 返回缺陷清单（非空）；
测试只做 `assertEqual(fails, [])`。判负函数与测试断言**同源** ⇒ 变异自证（外部在
%TEMP% monkeypatch 复刻缺陷行为再跑同一判负函数）能直接证明锁不是空转绿：
  · 变异 A（对应 a）：给 `_mechanic_harden` 结果注入 trail_act=0.018 ⇒ 判负函数必须非空；
  · 变异 D（对应 d）：把固定 tp 塞回 challenge 的 atr_trail_runner 原型变体 ⇒ 必须非空。
其余变红路径：
  · c：若有人把 Step3/4 改回 LLM 调用，`llm_calls==0` 与 `deterministic_ok` 当场红；
    若遥测四键任一改名/丢失，四键逐字存在当场红。Step3/4 零 LLM 另有**独立计数桩**
    （恰 2 次调用 + 无精算/红队指纹）双保险，不依赖遥测自报（终审对抗 #3 诚实注记：
    fake_ark 对调用静默应答，"响亮失败"仅 e 锁的 `llm._post_to` 桩成立）。
  · d：先断言「4 个原型确实各找到恰 1 条」（找不到 = 判据空转，先红在前提）；
    challenge 侧另有对照：非 ATR 变体确实保留固定 tp（证明键集判据不是恒真）。
  · e：空数据场景断言「Top- 不在头部」+ 披露语句在 ⇒ 伪造或静默都会红；
    四席 prompt 用席位身份文本证明抓到的是四份不同 prompt，而非同一份数了四遍。

## mock 范式来源（不发明新桩形）
  · c 组沿用 tests/test_worker_pipeline.py 的桩位思路（LLM 边界打桩、流水线其余环节
    跑真实代码），桩点下沉到 `llm._chat_ark`（`_call_worker` 的唯一 LLM 汇聚，真实
    `_call_worker` 得以运行 ⇒ AlphaMiner/ComboArchitect 的 llm_ok 遥测是真实代码写的，
    不是测试代写）；遥测落盘隔离沿用 tests/test_d046_governance_fixes.py::
    TestD046TelemetrySuccessVisible 的 config.D_EVOLUTION 临时目录法。
  · e 组沿用同文件 TestD046CouncilCycle 的 mock.patch("state.load", ...) 法。
  · d 组零桩：直接调生产函数（optimize._factor_combo_neighborhood /
    challenge._grid_variants），判据量的是真实输出。

纯 Python 3.11 标准库 + 被测模块；全内存/临时目录；零网络、零 LLM、零运行时目录写入。
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for _p in (AGENT, os.path.join(AGENT, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config                     # noqa: E402
import worker_pipeline as wp      # noqa: E402
import council                    # noqa: E402
import nodes.optimize as optimize  # noqa: E402
import nodes.challenge as challenge  # noqa: E402
import nodes.strategy as strategy   # noqa: E402

# ── 期望值台账（锁的本质就是钉住期望值，与 test_knowledge.py 的 expected_hashes 同性质）──
#: a/b 的期望：`worker_pipeline._ATR_DEFAULTS`（R2 落地的缺省注入三元组）。
ATR_DEFAULTS_EXPECTED = {"sl_atr": 1.5, "tp_atr": 4.5, "trail_atr": 2.0}
#: d 的期望：四个 ATR 原型（唯一真源 = optimize.py / challenge.py 的生成循环字面量；
#: 两边任一漂移，d 组立即红 —— 这是锁，不是第二份真源）。
ATR_PROTOTYPES = (
    ("atr_asym_standard", {"sl_atr": 1.5, "tp_atr": 4.5}),
    ("atr_trail_runner", {"sl_atr": 1.5, "trail_atr": 2.0}),
    ("atr_tight_convex", {"sl_atr": 1.0, "tp_atr": 3.5, "trail_atr": 1.2}),
    ("atr_wide_swing", {"sl_atr": 2.0, "tp_atr": 6.0}),
)
#: 变体出场键全集（= 生成侧清除循环遍历的键，optimize.py:219 / challenge.py:231）。
_EXIT_KEY_UNIVERSE = ("sl", "tp", "trail", "trail_act", "sl_atr", "tp_atr", "trail_atr")
#: c 的期望：四键逐字（worker_pipeline 陷阱 #9：遥测键名不变）。
PIPELINE_STEPS = ("AlphaMiner", "ComboArchitect", "PayoffActuary", "RedVerifier")


# ---------------------------------------------------------------------------
# 通用材料
# ---------------------------------------------------------------------------

def _factors2():
    return [
        {"name": "squeeze_breakout_trigger_v1", "weight": 0.6, "direction": 1},
        {"name": "delta_thrust_breakout_v1", "weight": 0.4, "direction": 1},
    ]


def _default_combo_prop():
    """缺省 combo：上游 ComboArchitect 典型产出 —— **无任何出场键**（sl/tp/trail/ATR 全缺）。"""
    return {
        "template": "factor_combo",
        "symbol": "BTCUSDT",
        "tf": "15m",
        "params": {
            "factors": _factors2(),
            "score_threshold": 0.65,
            "state_gate": "vol_expand",
        },
        "rationale": "A7 lock default combo",
    }


def _base_params_with_fixed_exits():
    """d 组底座：带固定出场键（含 trail_act）的候选 params —— 清除循环只有在这种底座上
    才被真实行使（若底座没有固定键，「无残留」判据空转）。"""
    return {
        "factors": [
            {"name": "momentum", "weight": 0.6, "direction": 1},
            {"name": "ema_cross", "weight": 0.4, "direction": 1},
        ],
        "method": "weighted_score",
        "score_threshold": 0.65,
        "state_gate": "vol_expand",
        "sl": 0.018,
        "tp": 0.054,
        "trail": 0.018,
        "trail_act": 0.005,
    }


# ---------------------------------------------------------------------------
# 判负函数（判据本体；测试与 %TEMP% 变异自证共用同一份实现）
# ---------------------------------------------------------------------------

def lock_a_default_combo_failures():
    """锁 a（怀疑 #6/#2 的直接缺陷路径）：缺省 combo 加固后 ATR 三键齐、无 trail_act。

    D-136：同时锁死固定三键不再出现（N2）—— ATR 三键启用时写固定 sl/tp/trail
    就是「两套出场坐标系并存」（backtest_lib:1406-1408 里 ATR>0 无条件覆盖固定键）。

    变红路径：缺省注入消失（_ATR_DEFAULTS 回退）⇒ 三键缺失项非空；静态预填 trail_act
    复辟 ⇒ trail_act 项非空。%TEMP% 变异 A 注入 trail_act=0.018 必须判负。
    """
    out = wp._mechanic_harden(_default_combo_prop())
    if not isinstance(out, dict):
        return ["_mechanic_harden 返回非 dict（加固层塌了）: %r" % (out,)]
    p = out.get("params") or {}
    fails = []
    for k, v in ATR_DEFAULTS_EXPECTED.items():
        if p.get(k) != v:
            fails.append("缺省 combo 未注入 %s=%s（实测 %r）——缺省注入契约丢失" % (k, v, p.get(k)))
    if "trail_act" in p:
        fails.append("缺省 combo 输出含 trail_act=%r —— 静态预填复辟：架空 backtest_lib"
                     " 动态 1R 缓冲（怀疑 #2 直接点名的缺陷，VPS c15034/c15046 实证）"
                     % (p.get("trail_act"),))
    for _fk in ("sl", "tp", "trail"):
        if _fk in p:
            fails.append("缺省 combo 输出含固定 %s=%r —— 两套出场坐标系并存"
                         "（D-136 N2：ATR 启用时严禁写固定 sl/tp/trail）" % (_fk, p.get(_fk)))
    return fails


def lock_a2_partial_atr_failures():
    """锁 a2（终审对抗 #3 高危旁路）：部分 ATR 键输入 ⇒ 加固后三键齐、无 trail_act。

    怀疑 #2 的同族旁路：上游只给 sl_atr（LLM 部分幻觉）时，全有全无守卫曾整段跳过
    ⇒ 产出 {sl_atr}+固定 tp/trail 混血。判负谓词与 a 键同源（ATR 三元组逐键查），
    本锁补的是**输入形状**：sl_atr-only / sl_atr+tp_atr / trail_atr-only 三种部分键
    都必须被补齐成三元组。变异自证：把生产守卫改回全有全无（或删守卫）⇒ 本判负
    函数对 sl_atr-only 输入报「未注入 tp_atr/trail_atr」⇒ 红。
     D-136：同时锁死固定三键不再出现（N2）—— 逐键补齐不得让固定 sl/tp/trail 陪葬。
    """
    fails = []
    for partial in ({"sl_atr": 1.5},
                    {"sl_atr": 1.5, "tp_atr": 4.5},
                    {"trail_atr": 2.0}):
        raw = _default_combo_prop()
        raw["params"].update(dict(partial))
        out = wp._mechanic_harden(raw)
        if not isinstance(out, dict):
            fails.append("部分键输入 %s ⇒ _mechanic_harden 返回非 dict" % (partial,))
            continue
        p = out.get("params") or {}
        for k, v in ATR_DEFAULTS_EXPECTED.items():
            want = partial.get(k, v)          # 上游已设值保留，缺的补默认
            if p.get(k) != want:
                fails.append("部分键输入 %s ⇒ %s=%r（期望 %r）——逐键补齐缺失/透传破坏"
                             % (partial, k, p.get(k), want))
        if "trail_act" in p:
            fails.append("部分键输入 %s ⇒ 输出含 trail_act=%r——静态预填经旁路复辟"
                         % (partial, p.get("trail_act")))
        for _fk in ("sl", "tp", "trail"):
            if _fk in p:
                fails.append("部分键输入 %s ⇒ 输出含固定 %s=%r——两套出场坐标系并存"
                             "（D-136 N2）" % (partial, _fk, p.get(_fk)))
    return fails


def lock_b_explicit_passthrough_failures():
    """锁 b：上游显式给出的 trail_act / ATR 三键一律原样透传（白名单语义：已设值绝不覆写）。

    变红路径：透传丢失（被 _ATR_DEFAULTS 或二次合成覆写）⇒ 对应项非空。
    """
    raw = _default_combo_prop()
    raw["params"].update({"sl_atr": 2.0, "tp_atr": 5.0, "trail_atr": 2.5,
                          "trail_act": 0.012})
    out = wp._mechanic_harden(raw)
    if not isinstance(out, dict):
        return ["_mechanic_harden 返回非 dict: %r" % (out,)]
    p = out.get("params") or {}
    fails = []
    for k, v in (("sl_atr", 2.0), ("tp_atr", 5.0), ("trail_atr", 2.5),
                 ("trail_act", 0.012)):
        if p.get(k) != v:
            fails.append("上游显式 %s=%s 未原样透传（实测 %r）——白名单保留语义丢失"
                         % (k, v, p.get(k)))
    return fails


def _pipeline_telemetry_failures(telemetry, props):
    """锁 c 判据本体：四键逐字 + Step3/4 确定性口径 + RedVerifier 拦截计数键。

    变红路径：Step3/4 改回 LLM（llm_calls!=0 / status 非 deterministic_ok）、
    遥测键改名或丢失、RedVerifier 拦截计数键丢失、加固产物混入 trail_act。
    """
    fails = []
    for step in PIPELINE_STEPS:
        if step not in telemetry:
            fails.append("PIPELINE_TELEMETRY 缺键 %r（四键契约：陷阱 #9 逐字保留）" % step)
    if fails:
        return fails
    pa = telemetry["PayoffActuary"]
    rv = telemetry["RedVerifier"]
    for name, m in (("PayoffActuary", pa), ("RedVerifier", rv)):
        if m.get("status") != "deterministic_ok":
            fails.append("%s status=%r != deterministic_ok（Step3/4 必须是确定性引擎）"
                         % (name, m.get("status")))
        if m.get("llm_calls") != 0:
            fails.append("%s llm_calls=%r != 0（确定性引擎零 LLM 往返被破坏）"
                         % (name, m.get("llm_calls")))
        if not (isinstance(m.get("elapsed_ms"), (int, float))
                and m.get("elapsed_ms") > 0):
            fails.append("%s elapsed_ms=%r 必须 >0（确定性耗时必须如实记录）"
                         % (name, m.get("elapsed_ms")))
    for key in ("atr_exits", "intercepted_lookahead"):
        if key not in rv:
            fails.append("RedVerifier 遥测缺键 %r（拦截计数必须可见）" % key)
    for i, prop in enumerate(props or []):
        p = (prop or {}).get("params") or {}
        if "trail_act" in p:
            fails.append("流水线放行 prop[%d] params 含 trail_act=%r（静态预填复辟）"
                         % (i, p.get("trail_act")))
        for k, v in ATR_DEFAULTS_EXPECTED.items():
            if p.get(k) != v:
                fails.append("流水线放行 prop[%d] params 缺 %s=%s（实测 %r）"
                             % (i, k, v, p.get(k)))
    return fails


def _params_of(variant):
    """两侧变体形状归一：challenge 产出 spec dict（params 在 "params" 键下），
    optimize 产出**裸 params dict**（无 "params" 键）——按形状取，不猜。"""
    if not isinstance(variant, dict):
        return {}
    return variant.get("params") or variant


def _atr_variant_failures(chal_variants, opt_variants):
    """锁 d 判据本体：两侧 4 原型出场键集恰等原型键集，无固定键残留。

    变红路径：固定 tp/sl/trail/trail_act 塞回任何 ATR 变体（畸形混血复辟）⇒ 键集不等；
    atr_trail_runner 混入 tp/tp_atr ⇒ 上不封顶语义破坏；原型丢失/重复 ⇒ 前提项非空。
    """
    fails = []
    # —— challenge 侧：rationale 前缀识别（生成侧自己标注的身份）——
    chal_atr = [v for v in (chal_variants or [])
                if isinstance(v, dict) and str(v.get("rationale", "")).startswith("ATR原型")]
    if len(chal_atr) != len(ATR_PROTOTYPES):
        fails.append("challenge ATR 原型 %d 条 != %d（判据空转防护：找不到原型先红）"
                     % (len(chal_atr), len(ATR_PROTOTYPES)))
    # 对照（防判据恒真）：非 ATR 变体确实保留固定 tp —— 证明键集判据区分得出两类。
    chal_nonatr_with_tp = [v for v in (chal_variants or [])
                           if isinstance(v, dict)
                           and not str(v.get("rationale", "")).startswith("ATR原型")
                           and "tp" in _params_of(v)]
    if not chal_nonatr_with_tp:
        fails.append("challenge 对照失真：非 ATR 变体一个含 tp 的都没有（底座缺固定键，"
                     "「无残留」判据空转）")
    # —— optimize 侧：sl_atr 存在识别（原型是唯一引入 sl_atr 的变体）——
    opt_atr = [v for v in (opt_variants or [])
               if isinstance(v, dict) and "sl_atr" in v]
    if len(opt_atr) != len(ATR_PROTOTYPES):
        fails.append("optimize ATR 原型 %d 条 != %d（判据空转防护）"
                     % (len(opt_atr), len(ATR_PROTOTYPES)))

    for side, pool, hit_of in (
        ("challenge", chal_atr,
         lambda v, name: str(v.get("rationale", "")).startswith("ATR原型" + name + "@")),
        ("optimize", opt_atr,
         lambda v, name: {k: v[k] for k in _EXIT_KEY_UNIVERSE if k in v} == dict(_proto_map[name])),
    ):
        for name, proto in ATR_PROTOTYPES:
            hits = [v for v in pool if hit_of(v, name)]
            if not hits:
                fails.append("%s 未找到原型 %s（判据空转防护：先红在这里）" % (side, name))
                continue
            if len(hits) > 1:
                fails.append("%s 原型 %s 命中 %d 条（应恰 1）" % (side, name, len(hits)))
                continue
            p = _params_of(hits[0])
            got = {k: p[k] for k in _EXIT_KEY_UNIVERSE if k in p}
            if set(got) != set(proto):
                fails.append("%s %s 变体出场键集 %s != 原型 %s（固定键残留或 ATR 键缺失）"
                             % (side, name, sorted(got), sorted(proto)))
            for k, v in proto.items():
                if p.get(k) != v:
                    fails.append("%s %s.%s=%r != 原型 %r" % (side, name, k, p.get(k), v))
            if name == "atr_trail_runner" and ("tp" in p or "tp_atr" in p):
                fails.append("%s atr_trail_runner 混入 tp/tp_atr（「上不封顶靠 ATR 追踪奔跑」"
                             "语义被破坏）" % side)
            if "trail_act" in p:
                fails.append("%s %s 变体含 trail_act=%r（静态 1R 缓冲短路复辟）"
                             % (side, name, p.get("trail_act")))
    return fails


# `_proto_map` 供 optimize 侧按 ATR 子集反查原型名（四原型键值对互不相同，反查唯一）。
_proto_map = {name: proto for name, proto in ATR_PROTOTYPES}


def lock_d_failures():
    """锁 d 入口：调真实生成函数取两侧变体，喂给 `_atr_variant_failures`。"""
    base = _base_params_with_fixed_exits()
    opt_variants = optimize._factor_combo_neighborhood(base)
    spec = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m",
            "params": dict(base)}
    r = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m",
         "params": dict(base)}
    chal_variants = challenge._grid_variants(spec, r)
    return _atr_variant_failures(chal_variants, opt_variants)


# ---------------------------------------------------------------------------
# d2（N1 反向净化）：从 ATR 底座出发的固定百分比变体不得残留 ATR 键
# ---------------------------------------------------------------------------

_ATR_KEYS = ("sl_atr", "tp_atr", "trail_atr")
_FIXED_KEYS = ("sl", "tp", "trail")


def _pure_atr_base_params():
    """纯 ATR 底座（N1 的真实输入形状：只有 ATR 三键，无任何固定出场键）。"""
    return {
        "factors": [
            {"name": "momentum", "weight": 0.6, "direction": 1},
            {"name": "ema_cross", "weight": 0.4, "direction": 1},
        ],
        "method": "weighted_score",
        "score_threshold": 0.65,
        "state_gate": "vol_expand",
        "sl_atr": 1.5, "tp_atr": 4.5, "trail_atr": 2.0,
    }


def lock_d2_failures():
    """锁 d2（N1 反向净化）：ATR 底座出发的**固定百分比**变体绝不残留 ATR 键；
    孤岛探测扰动 ATR 键而非叠出混血。判据自带空转防护（先断言确实生成了固定变体）。

    射程（刻意收窄，理由实测）：challenge 的「入场确认」变体是**继承底座出场坐标**的
    passthrough（它自己不写任何出场键），不属「固定百分比分支」⇒ 不在本判据内；
    其 passthrough 性质由下面的专门断言钉住（底座 ATR 值必须原样带到变体里），
    故收窄不是开洞：任何把坐标系**改掉**的入场确认变体都会红。
    """
    base = _pure_atr_base_params()
    fails = []
    opt = optimize._factor_combo_neighborhood(base)
    opt_fixed = [v for v in opt if any(k in v for k in _FIXED_KEYS)]
    if not opt_fixed:
        fails.append("optimize 从纯 ATR 底座出发未生成任何固定百分比变体（判据空转）")
    for v in opt_fixed:
        for k in _ATR_KEYS:
            if k in v:
                fails.append("optimize 固定微调变体残留 %s=%r（撮合层 ATR 覆盖 ⇒ 网格空转）"
                             % (k, v.get(k)))
    probes = [v for v in opt if v.get("_island_probe_mult") is not None]
    if len(probes) != 2:
        fails.append("optimize 孤岛探测 %d 条 != 2（判据空转防护）" % len(probes))
    for v in probes:
        for k in _FIXED_KEYS:
            if k in v:
                fails.append("optimize 孤岛探测（ATR 底座）混入固定 %s=%r" % (k, v.get(k)))
        mult = float(v.get("_island_probe_mult") or 0)
        for k, base_v in (("sl_atr", 1.5), ("tp_atr", 4.5), ("trail_atr", 2.0)):
            want = round(base_v * mult, 4)
            if abs(float(v.get(k) or 0) - want) > 1e-9:
                fails.append("optimize 孤岛探测 %s=%r != ±15%% 期望 %r"
                             % (k, v.get(k), want))
    # challenge：纯 ATR 底座 + 混合底座两条路径
    spec = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m",
            "params": _pure_atr_base_params()}
    chal_pure = challenge._grid_variants(spec, spec)
    if not any(str(v.get("rationale", "")).startswith("ATR原型") for v in chal_pure):
        fails.append("challenge 纯 ATR 底座未生成 ATR 原型（判据空转防护）")
    for v in chal_pure:
        p = v.get("params") or {}
        if any(k in p for k in _FIXED_KEYS):
            fails.append("challenge 纯 ATR 底座变体（%s）混入固定出场键 —— 无固定键可继承"
                         "却写出了固定键" % (v.get("rationale"),))
    mixed_params = _pure_atr_base_params()
    mixed_params.update({"sl": 0.018, "tp": 0.054, "trail": 0.018})
    mspec = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "15m",
             "params": dict(mixed_params)}
    chal_mixed = challenge._grid_variants(mspec, mspec)
    passthrough = [v for v in chal_mixed
                   if str(v.get("rationale", "")).startswith("入场确认")]
    if not passthrough:
        fails.append("challenge 混合底座未生成入场确认变体（passthrough 断言空转）")
    for v in passthrough:
        p = v.get("params") or {}
        for k in _ATR_KEYS:
            if p.get(k) != mixed_params.get(k):
                fails.append("challenge 入场确认变体（passthrough）的出场坐标系被动过："
                             "%s=%r（底座 %r）—— 加确认不得改出场"
                             % (k, p.get(k), mixed_params.get(k)))
    fixed_mixed = [v for v in chal_mixed
                   if any(k in (v.get("params") or {}) for k in _FIXED_KEYS)
                   and not str(v.get("rationale", "")).startswith("ATR原型")
                   and not str(v.get("rationale", "")).startswith("入场确认")]
    if not fixed_mixed:
        fails.append("challenge 混合底座未生成固定百分比变体（判据空转）")
    for v in fixed_mixed:
        p = v.get("params") or {}
        for k in _ATR_KEYS:
            if k in p:
                fails.append("challenge 固定变体（%s）残留 %s=%r"
                             % (v.get("rationale"), k, p.get(k)))
    # 混血底座（历史遗留 spec）：§6 探针自身不得产出混血 —— 它探测的是 ATR 坐标，
    # 必须清掉继承来的固定三键（否则探针自己就是一条 ATR∧Fixed 并存 spec）。
    opt_mixed = optimize._factor_combo_neighborhood(dict(mixed_params))
    mprobes = [v for v in opt_mixed if v.get("_island_probe_mult") is not None]
    if len(mprobes) != 2:
        fails.append("optimize 混血底座孤岛探测 %d 条 != 2（判据空转防护）" % len(mprobes))
    for v in mprobes:
        for k in _FIXED_KEYS:
            if k in v:
                fails.append("optimize 混血底座的孤岛探测残留固定 %s=%r（探针自造混血）"
                             % (k, v.get(k)))
    # 反问应答通道（ΔMFE/ΔMAE 驱动的固定坐标分支）
    sep = {"delta_mfe": 0.01, "delta_mae": -0.01, "n_win": 100, "n_total": 500}
    sep_v = challenge._separation_aware_variants("factor_combo", spec, sep)
    fixed_sep = [v for v in sep_v if any(k in (v.get("params") or {}) for k in _FIXED_KEYS)]
    if not fixed_sep:
        fails.append("challenge 分离度变体一条固定坐标变体都没有（判据空转）")
    for v in fixed_sep:
        p = v.get("params") or {}
        for k in _ATR_KEYS:
            if k in p:
                fails.append("challenge 分离度变体残留 %s=%r（反问应答通道混血）"
                             % (k, p.get(k)))
    # 分离度路径：A/B 分支必须在上面这条 sep 里被行使（C 会被 12 条预算截掉，
    # 故它改用下面第二条 sep 单独行使 —— 只有被行使的分支才谈得上「清了 ATR 键」）。
    for _tag, _why in (("放宽TP", "策略A ΔMFE"), ("收紧SL", "策略B ΔMAE")):
        if not any(_tag in str(v.get("rationale", "")) for v in sep_v):
            fails.append("challenge 分离度 %s 分支未产出（该分支清 ATR 未被行使）" % _why)
    # ΔMAE 浅（-0.001 > -0.002 ⇒ 策略B 不触发）⇒ 策略C 进入前 12 条
    sep_c = {"delta_mfe": 0.01, "delta_mae": -0.001, "n_win": 100, "n_total": 500}
    sep_cv = challenge._separation_aware_variants("factor_combo", spec, sep_c)
    hit_c = [v for v in sep_cv if "拉大盈亏比" in str(v.get("rationale", ""))]
    if not hit_c:
        fails.append("challenge 分离度 策略C 分支未产出（该分支清 ATR 未被行使）")
    for v in hit_c:
        p = v.get("params") or {}
        for k in _ATR_KEYS:
            if k in p:
                fails.append("challenge 策略C 变体残留 %s=%r（拉大盈亏比混血）"
                             % (k, p.get(k)))
    return fails


# ---------------------------------------------------------------------------
# a / b：_mechanic_harden 纯 ATR 化
# ---------------------------------------------------------------------------

class TestA7MechanicHardenATRLock(unittest.TestCase):
    """a + b：加固点缺省注入与显式透传（怀疑 #6 的直接缺陷路径）。"""

    def test_lock_a_default_combo_atr_trio_no_trail_act(self):
        """锁 a：缺省 combo ⇒ ATR 三键注入、无 trail_act。

        判据自证能变红：%TEMP% 变异 A 给 `_mechanic_harden` 结果注入 trail_act=0.018
        （复刻静态预填缺陷）再跑同一判负函数 `lock_a_default_combo_failures` ⇒ 必须判负；
        本测试与变异共用同一判负函数 ⇒ 变异红 ⇒ 本测试有独立变红能力。
        """
        self.assertEqual(lock_a_default_combo_failures(), [])

    def test_lock_a2_partial_atr_keys_topped_up(self):
        """锁 a2（终审对抗 #3 高危旁路）：部分 ATR 键输入 ⇒ 三键补齐、无 trail_act。

        判据自证能变红：把生产守卫改回全有全无（`if not sl_atr and not tp_atr`）或
        整段删除 ⇒ sl_atr-only 输入的 tp_atr/trail_atr 缺失项非空 ⇒ 红（判负函数
        `lock_a2_partial_atr_failures` 与本测试同源）。
        """
        self.assertEqual(lock_a2_partial_atr_failures(), [])

    def test_lock_b_explicit_upstream_keys_passthrough(self):
        """锁 b：上游显式 trail_act=0.012 与 ATR 键原样透传。

        判据自证能变红：判负函数对「透传被覆写/丢失」逐键报缺陷；若有人把白名单保留
        改成缺省覆写（如无条件 update(_ATR_DEFAULTS)），显式值 2.0/5.0/2.5/0.012
        与期望逐项不符 ⇒ 非空 ⇒ 红。
        """
        self.assertEqual(lock_b_explicit_passthrough_failures(), [])


# ---------------------------------------------------------------------------
# c：PIPELINE_TELEMETRY 四键 + Step3/4 确定性口径
# ---------------------------------------------------------------------------

def _fake_ark_miner_json():
    return json.dumps({"factors": [
        {"name": "test_cvd_v1", "family": "orderflow", "idea": "cvd absorption"},
        {"name": "test_vol_v1", "family": "volatility", "idea": "squeeze expansion"},
    ]}, ensure_ascii=False)


def _fake_ark_architect_json():
    # 缺省 combo：无任何出场键 ⇒ Step3 补默认、Step4 注入 ATR 三键（与锁 a 同一条链）。
    return json.dumps({"combos": [
        {"symbol": "BTCUSDT", "tf": "15m", "state_gate": "vol_expand",
         "score_threshold": 0.65,
         "factors": [
             {"name": "test_cvd_v1", "weight": 0.6, "direction": 1},
             {"name": "test_vol_v1", "weight": 0.4, "direction": 1},
         ],
         "rationale": "A7 telemetry lock combo"},
        {"symbol": "BTCUSDT", "tf": "5m", "state_gate": "vol_expand",
         "score_threshold": 0.70,
         "factors": [
             {"name": "test_cvd_v1", "weight": 0.5, "direction": 1},
             {"name": "test_vol_v1", "weight": 0.5, "direction": 1},
         ],
         "rationale": "A7 telemetry lock combo 5m"},
    ]}, ensure_ascii=False)


class TestA7PipelineTelemetryLock(unittest.TestCase):
    """c：流水线遥测四键逐字 + Step3/4 确定性引擎口径（llm_calls==0 / elapsed_ms>0 /
    RedVerifier 含 atr_exits、intercepted_lookahead）。

    桩法：LLM 边界（llm._chat_ark）打桩，`_call_worker` 跑真实代码 ⇒ Step1/2 的
    llm_ok 遥测由真实代码写入；遥测落盘隔离 = test_d046 的 D_EVOLUTION 临时目录法。
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="a7_telemetry_")
        self.addCleanup(self.tmp.cleanup)
        self._orig_evo = config.D_EVOLUTION
        config.D_EVOLUTION = Path(self.tmp.name)
        self.addCleanup(lambda: setattr(config, "D_EVOLUTION", self._orig_evo))
        wp.PIPELINE_TELEMETRY.clear()
        self.addCleanup(wp.PIPELINE_TELEMETRY.clear)

    def _run_pipeline(self):
        # D-135-RW（终审对抗 #3 诚实注记修正 + 独立计数）：llm_calls==0 是遥测自报
        # 口径，若有人在 Step3/4 加不经遥测的 LLM 调用，自报键全绿。故另设**独立
        # 计数桩**：本 fixture 下全流水线对 llm._chat_ark 的真实调用恰为 2 次
        # （Step1 miner + Step2 architect），且任何一次调用的 prompt 都不得带
        # 精算/红队指纹（Step3/4 零 LLM 的独立观测，不依赖遥测自报）。
        calls = {"n": 0, "prompts": []}

        def fake_ark(messages, **kw):
            calls["n"] += 1
            prompt = str((messages or [{}])[0].get("content") or "")
            calls["prompts"].append(prompt)
            if "多因子组合架构师" in prompt:
                return _fake_ark_architect_json()
            return _fake_ark_miner_json()

        state = {"cycle": 15000}
        with mock.patch("llm._chat_ark", side_effect=fake_ark):
            props = wp.run_worker_pipeline(state, "")
        self.assertEqual(
            calls["n"], 2,
            "llm._chat_ark 实际被调 %d 次（期望恰 2：Step1+Step2）——Step3/4 出现"
            "不经遥测的 LLM 调用（独立计数抓到，遥测自报不可信）\n指纹: %s"
            % (calls["n"], [p[:60] for p in calls["prompts"]]))
        for _p in calls["prompts"]:
            self.assertNotIn("精算", _p, "Step3（PayoffActuary）发起了 LLM 调用")
            self.assertNotIn("红队", _p, "Step4（RedVerifier）发起了 LLM 调用")
        return props

    def test_lock_c_telemetry_four_keys_deterministic(self):
        """锁 c：四键逐字存在；Step3/4 deterministic_ok / llm_calls==0 / elapsed_ms>0；
        RedVerifier 含 atr_exits、intercepted_lookahead。

        判据自证能变红：若 Step3/4 改回 LLM 往返，llm_calls 与 status 当场红；
        若遥测四键任一改名/丢失（陷阱 #9），四键逐字存在当场红。
        诚实边界（终审对抗 #3 指出的 D-071 族失实，已改）：本桩 fake_ark 对任何
        调用**静默应答**，"桩的响亮失败"只在 e 锁的 `llm._post_to` 上成立；Step3/4
        零 LLM 的独立观测由 `_run_pipeline` 的计数桩承担（恰 2 次调用 + 无精算/红队
        指纹），不依赖遥测自报。
        """
        props = self._run_pipeline()
        self.assertEqual(
            _pipeline_telemetry_failures(wp.PIPELINE_TELEMETRY, props), [])
        # 前提显式断言（防空转绿）：流水线确实放行了候选，且 RedVerifier 真的数到了 ATR 出场
        self.assertGreater(len(props), 0, "流水线零放行 ⇒ 本判据空转")
        rv = wp.PIPELINE_TELEMETRY["RedVerifier"]
        self.assertGreater(rv.get("atr_exits", 0), 0,
                           "atr_exits=0 ⇒ ATR 注入链在流水线级没被行使，判据空转")
        self.assertEqual(rv.get("intercepted_lookahead"), 0)

    def test_lock_c_red_verifier_lookahead_positive_interception(self):
        """锁 c 正例（终审对抗 #3 移交）：**走真实 AST 前视检查器**拦下坏提案。

        构造：临时 `signals_dir` 下放两枚源码——`lookahead_peek_v1.py` 读
        `closes[i + 1]`（真前视）、`clean_peek_v1.py` 无前视；把
        `signal_sandbox.signals_dir` 指到该临时目录、`load_registry` 打空（走文件名
        定位），其余全走真实代码（`future_index_violations` 是生产实现）。
        断言：坏提案被剔除、好提案放行、遥测 `intercepted_lookahead >= 1`、零 LLM。
        变红路径：把 `future_index_violations` 打桩成恒返回 [] ⇒ 坏提案被放行 ⇒ 红；
        或 `_step_red_verify` 不尊重返回值 / 不计 `la_hits` ⇒ 红。
        """
        bad_src = (
            "def lookahead_peek_v1(closes, highs, lows, opens, volumes, out, params):\n"
            "    n = len(closes)\n"
            "    for i in range(n - 1):\n"
            "        out[i] = 1.0 if closes[i + 1] > closes[i] else 0.0\n"
            "    return out\n"
        )
        good_src = (
            "def clean_peek_v1(closes, highs, lows, opens, volumes, out, params):\n"
            "    n = len(closes)\n"
            "    for i in range(n):\n"
            "        out[i] = 1.0 if closes[i] > opens[i] else 0.0\n"
            "    return out\n"
        )
        sdir = Path(self.tmp.name) / "signals"
        sdir.mkdir()
        (sdir / "lookahead_peek_v1.py").write_text(bad_src, encoding="utf-8")
        (sdir / "clean_peek_v1.py").write_text(good_src, encoding="utf-8")

        def _mk(name):
            prop = _default_combo_prop()
            prop["params"] = dict(prop["params"])
            prop["params"]["factors"] = [
                {"name": name, "weight": 0.5, "direction": 1},
                {"name": "clean_peek_v1", "weight": 0.5, "direction": 1},
            ]
            return prop

        import signal_sandbox as _sb
        with mock.patch.object(_sb, "signals_dir", return_value=str(sdir)), \
             mock.patch.object(_sb, "load_registry", return_value={}):
            out = wp._step_red_verify([_mk("lookahead_peek_v1"), _mk("clean_peek_v1")],
                                      {"cycle": 15000})
        names = [[f.get("name") for f in ((p.get("params") or {}).get("factors") or [])]
                 for p in out]
        self.assertEqual(len(out), 1,
                         "坏提案必须被剔除、好提案放行（实测放行 %r）" % (names,))
        self.assertNotIn("lookahead_peek_v1", names[0])
        rv = wp.PIPELINE_TELEMETRY.get("RedVerifier") or {}
        self.assertGreaterEqual(rv.get("intercepted_lookahead", 0), 1,
                                "遥测未记到前视拦截（intercepted_lookahead=%r）"
                                % (rv.get("intercepted_lookahead"),))
        self.assertEqual(rv.get("llm_calls"), 0)

    def test_lock_c_telemetry_persisted_isolated_from_runtime(self):
        """锁 c 附属：遥测落盘只进临时目录（零运行时目录写入），且逐事件带 cycle/step/ts。

        判据自证能变红：若有人删掉 D-046③ 的落盘（或把落盘指回运行时目录），
        临时目录里读不到 4 行 ⇒ 红；若运行时目录被写入，本仓库闸门 15 会红。
        """
        self._run_pipeline()
        rows = [json.loads(x) for x
                in (Path(self.tmp.name) / "worker_telemetry.jsonl")
                .read_text(encoding="utf-8").splitlines() if x.strip()]
        self.assertEqual(len(rows), 4, "四步各落 1 行遥测")
        self.assertEqual({r["step"] for r in rows}, set(PIPELINE_STEPS))
        for r in rows:
            self.assertEqual(r["cycle"], 15000)
            self.assertIn("ts", r)


# ---------------------------------------------------------------------------
# d：optimize / challenge 四个 ATR 原型纯 ATR 化
# ---------------------------------------------------------------------------

class TestA7ATRPrototypeVariantsLock(unittest.TestCase):
    """d：两侧生成器对带固定出场键的底座产出 4 个纯 ATR 原型变体。

    零桩：判据量的是 `optimize._factor_combo_neighborhood` /
    `challenge._grid_variants` 的真实输出。
    """

    def test_lock_d_atr_prototypes_pure_atr(self):
        """锁 d：4 原型出场键集恰等原型、无固定键残留、atr_trail_runner 无 tp/tp_atr。

        判据自证能变红：%TEMP% 变异 D 把固定 tp=0.054 塞回 challenge 的
        atr_trail_runner 变体（复刻 p.update 直接叠固定键的旧缺陷）再跑同一判负函数
        `_atr_variant_failures` ⇒ 键集不等 + tp/tp_atr 专项两条都判负；
        本测试与变异共用同一判负函数 ⇒ 变异红 ⇒ 本测试有独立变红能力。
        """
        self.assertEqual(lock_d_failures(), [])

    def test_lock_d_base_premise_has_fixed_keys(self):
        """前提显式断言：底座确实带 sl/tp/trail/trail_act（清除循环被真实行使）。

        判据自证能变红：若底座被改成不带固定键，「无残留」判据空转（清不清都干净）
        ⇒ 本前提当场红，先修判据材料再谈契约。
        """
        base = _base_params_with_fixed_exits()
        for k in ("sl", "tp", "trail", "trail_act"):
            self.assertIn(k, base, "底座缺 %s ⇒ 清除循环判据空转" % k)

    def test_lock_d2_pct_variants_strip_atr_keys_from_atr_base(self):
        """锁 d2（N1 反向净化）：从纯 ATR 底座出发的固定百分比变体不得残留 ATR 键；
        孤岛探测扰动 ATR 键而非叠出 ATR∧Fixed 混血。

        变红路径：把任一 `p.pop(_ak, None)`（optimize §5 三处 / §6 分支 /
        challenge #2 两处 / #3 / separation A|B|C）删掉 ⇒ 该分支当场报残留；
        把 §6 的 ATR 扰动退回固定口径 ⇒ 孤岛探测报「混入固定 sl/tp」。
        """
        self.assertEqual(lock_d2_failures(), [])

    def test_lock_f_four_timeframes_orthogonal_atr_coverage(self):
        """锁 f（N3-Plus）：tf × 出场坐标系必须严格正交 —— 四周期各自 ATR 与固定都 >0。

        旧缺陷（事故 2）：`i % 2` 与 `i % 4` 同相（gcd=2）⇒ 5m/1h 恒 0% ATR。
        `_grid_pool()` 每 tf 应为「预设数」条 ATR + 同样多条固定（预设数从
        `strategy._GRID_PRESETS` 这一真源推导，不写第二份数字 —— 工单原写的 3/3
        假设 3 条预设，实测 5 条 ⇒ 硬写 3 会把正确的 50/50 判成红，D-071）；
        `_synthesize_factor_combos(max_combos=8)` 每 tf 应恰 1 ATR + 1 固定。
        任一周期 ATR 数为 0 ⇒ 当场红。
        """
        def split(rows):
            atr = sum(1 for p in rows if any(p.get(k, 0) for k in _ATR_KEYS))
            return atr, len(rows) - atr, [
                p for p in rows
                if any(p.get(k, 0) for k in _ATR_KEYS) and any(k in p for k in _FIXED_KEYS)
            ]

        per_tf_want = len(strategy._GRID_PRESETS)
        grid = strategy._grid_pool()
        self.assertEqual(
            len(grid), per_tf_want * len(strategy.CRYPTO_TFS) * 2,
            "网格池条目数 %d != 预设数×周期数×阈值层(%d×%d×2) —— 池大小契约漂移"
            % (len(grid), per_tf_want, len(strategy.CRYPTO_TFS)))
        for tf in ("5m", "15m", "1h", "4h"):
            atr, fixed, mixed = split([p for _f, _sy, t, p in grid if t == tf])
            self.assertGreater(atr, 0, "_grid_pool %s ATR 数为 0 —— 事故 2 复辟" % tf)
            self.assertGreater(fixed, 0, "_grid_pool %s 固定百分比数为 0" % tf)
            self.assertEqual(mixed, [], "_grid_pool %s 出现 ATR∧Fixed 混血 %d 条"
                             % (tf, len(mixed)))
            self.assertEqual((atr, fixed), (per_tf_want, per_tf_want),
                             "_grid_pool %s 应为 %d ATR + %d 固定（实测 %d/%d）"
                             % (tf, per_tf_want, per_tf_want, atr, fixed))

        # `_synthesize_factor_combos` 的相位判据必须喂**确定性输入**：生产注册表 / D-062
        # 烧透面会让 `_normalize` 丢弃部分组合（真机三个轮次实测存活 4 / 5 / 7 条，本地同一
        # 代码 8 条 —— 相位没错，是存活条数随环境变）。相位与「注册表抽样 / 合格性过滤」
        # 正交，故桩掉这四路，只测相位。
        with mock.patch.object(strategy, "_candidate_pool_scored",
                               return_value=(["f_a", "f_b", "f_c"], {})), \
             mock.patch.object(strategy, "_known_failed_factor_sets", return_value=set()), \
             mock.patch.object(strategy, "_sample_tenure_weighted",
                               side_effect=lambda rng, cand, scores, k: list(cand[:k])), \
             mock.patch.object(strategy, "_normalize", side_effect=lambda s: s):
            specs = strategy._synthesize_factor_combos({"generation": 1, "cycle": 15200},
                                                       max_combos=8)
        self.assertEqual(len(specs), 8,
                         "确定性输入下 max_combos=8 未产出 8 条结构（实测 %d）—— 逐 tf 正交"
                         "无从判定" % len(specs))
        for tf in ("5m", "15m", "1h", "4h"):
            atr, fixed, mixed = split([(s.get("params") or {}) for s in specs
                                       if (s.get("tf") or "") == tf])
            self.assertGreater(atr, 0, "_synthesize %s ATR 数为 0 —— 事故 2 复辟" % tf)
            self.assertGreater(fixed, 0, "_synthesize %s 固定百分比数为 0" % tf)
            self.assertEqual(mixed, [], "_synthesize %s 出现 ATR∧Fixed 混血 %d 条"
                             % (tf, len(mixed)))
            self.assertEqual((atr, fixed), (1, 1),
                             "_synthesize %s 应为 1 ATR + 1 固定（实测 %d/%d）"
                             % (tf, atr, fixed))


# ---------------------------------------------------------------------------
# e：council._gate_death_header（Top5 死因锚 + 空数据显式披露）
# ---------------------------------------------------------------------------

def _fake_state_gate_deaths():
    """假运行态：3 条活跃死因（其中两条同 why 聚合出「涉及 2 个结构族」）+ 1 条已封存
    （必须被活跃口径排除）+ 1 条超窗（同样排除）+ rejected_at_gate 本轮 2 条。"""
    return {
        "cycle": 15000,
        "structure_reject": {
            "trend_downx5_momo": {"count": 12, "last_cyc": 14998,
                                  "last_why": "样本外夏普<0（OOS 衰减 41%）"},
            "vol_expand_momo_v2": {"count": 5, "last_cyc": 14999,
                                   "last_why": "样本外夏普<0（OOS 衰减 41%）"},
            "funding_crowding_v1": {"count": 7, "last_cyc": 15000,
                                    "last_why": "PF 跌破 1.0"},
            "iceberg_lo_v1": {"count": 3, "last_cyc": 14995,
                              "last_why": "|Sharpe|>3 红旗"},
            "dead_family_archived": {"count": 99, "last_cyc": 15000,
                                     "last_why": "已封存死族的拒因不应出现",
                                     "archived": True},
            "stale_family_out_of_window": {"count": 50, "last_cyc": 14000,
                                           "last_why": "超窗死族的拒因不应出现"},
        },
        "rejected_at_gate": {"fp_a": 15000, "fp_b": 15000, "fp_c": 14999},
    }


class TestA7CouncilGateDeathHeaderLock(unittest.TestCase):
    """e：`council._gate_death_header` 的注入结构与显式披露（UPGRADE v5.0 §2.4.2）。

    桩法：mock.patch("state.load", ...)（= test_d046 TestD046CouncilCycle 范式）。
    口径函数（stats.final_gate_rejections / active_stagnation）跑真实代码 ——
    判据量的是真实渲染，不桩口径层。
    """

    def _header(self, state, ctx=None):
        with mock.patch("state.load", return_value=state):
            return council._gate_death_header(ctx if ctx is not None else {"cycle": 15000})

    def test_lock_e_top_deaths_rendered_with_counts_families_recency(self):
        """锁 e①（渲染层）：Top-N 行含 拒因原文 / 累计计数 / 族数 / 最近时间；
        已封存与超窗死因被活跃口径排除（委托 stats 是真的）。

        判据自证能变红：聚合/排序/排除任何一环坏（如不排除墓碑、计数丢 count、
        ago 不算）⇒ 对应断言红；「Top-3」「累计拒绝 17 次」「涉及 2 个结构族」
        「本轮」「1 轮前」「5 轮前」都是逐字锚点。
        """
        hdr = self._header(_fake_state_gate_deaths())
        self.assertIn("【门禁死因锚定｜终审 evolve_gate", hdr)
        self.assertIn("Top-3 死因", hdr)                      # 4 活跃 − 2 同 why 聚合 = 3
        self.assertIn("累计拒绝 17 次", hdr)                   # 12 + 5 同 why 聚合
        self.assertIn("累计拒绝 7 次", hdr)
        self.assertIn("累计拒绝 3 次", hdr)
        self.assertIn("涉及 2 个结构族", hdr)                  # 同 why 两族聚合
        self.assertIn("涉及 1 个结构族", hdr)
        self.assertIn("1 轮前", hdr)                          # 最近时间（聚合取 min ago）
        self.assertIn("本轮", hdr)                            # ago==0 的专用措辞
        self.assertIn("5 轮前", hdr)
        self.assertIn("「样本外夏普<0（OOS 衰减 41%）」", hdr)  # 拒因为台账原文
        self.assertIn("「PF 跌破 1.0」", hdr)
        self.assertIn("「|Sharpe|>3 红旗」", hdr)
        # 活跃口径排除（stats 委托是真的，不是渲染层自己又造一份）
        self.assertNotIn("dead_family_archived", hdr)
        self.assertNotIn("已封存死族的拒因不应出现", hdr)
        self.assertNotIn("stale_family_out_of_window", hdr)
        self.assertNotIn("超窗死族的拒因不应出现", hdr)
        # 本轮终审拦截条数（rejected_at_gate 口径）
        self.assertIn("本轮终审拦截 2 条", hdr)

    def test_lock_e_header_injected_at_head_of_all_four_prompts(self):
        """锁 e①（注入层）：同一份死因锚出现在主席预审 / 挑战官 / 合规官 / 终审
        四份 prompt 的**头部**（startswith）。

        判据自证能变红：四席任一 prompt 丢了头部注入（或注入到中段）⇒ startswith 红；
        若 death_header 只算一次、四席共用的契约被破坏（各席口径漂移）⇒ 与再渲染的
        头部不一致 ⇒ 红。席位身份文本证明抓到的是四份不同 prompt，不是同一份数四遍。
        """
        captured = []

        def fake_ark(messages, **kw):
            content = str((messages or [{}])[0].get("content") or "")
            captured.append(content)
            if "最高裁决席（Lead CEO）" in content:      # 主席预审
                return json.dumps({"need_council": True, "verdict": "PIVOT",
                                   "debate_prompt": "A7 capture focus",
                                   "reason": "capture", "summary": ""}, ensure_ascii=False)
            return json.dumps({"critique": "c", "breakout_direction": "b",
                               "recommended_families": [], "risk_flags": [],
                               "redlines": [], "verdict_recommendation": "PIVOT",
                               "verdict": "PIVOT", "consensus_summary": "s",
                               "ceo_orders": [], "forbidden_structures": [],
                               "target_factors": []}, ensure_ascii=False)

        ctx = {"cycle": 15000, "note": "A7 four-seat capture"}
        with mock.patch("state.load", return_value=_fake_state_gate_deaths()), \
             mock.patch("llm._chat_ark", side_effect=fake_ark), \
             mock.patch("llm._post_to",
                        side_effect=AssertionError("沙箱内禁止第二供应商通道（llm._post_to）")), \
             mock.patch.object(council, "_secondary_seat", return_value=None), \
             mock.patch("council_distill.record_council_meeting"):
            res = council.chat_council("A7 capture topic", ctx, force_council=True)

        self.assertTrue(res.get("council_convened"), "会议没开成 ⇒ 抓取无效")
        self.assertEqual(len(captured), 4, "应捕获四席 prompt（预审/挑战/合规/终审）")
        with mock.patch("state.load", return_value=_fake_state_gate_deaths()):
            hdr = council._gate_death_header(ctx)
        identities = ("最高裁决席（Lead CEO）", "战略破局挑战官",
                      "宪法与风控合规官", "闭门委员会主席")
        for content, tag in zip(captured, identities):
            self.assertIn(tag, content, "席位身份缺失 ⇒ 抓到的不是预期的第 %s 席" % tag)
            self.assertTrue(content.startswith(hdr),
                            "%s 的 prompt 头部没有注入死因锚（怀疑 #6：现场不可见）\n"
                            "---- 头部应为 ----\n%s\n---- 实测 prompt 头 200 字 ----\n%s"
                            % (tag, hdr[:200], content[:200]))
            self.assertIn("【门禁死因锚定｜终审 evolve_gate", content)

    def test_lock_e_empty_state_discloses_and_does_not_fabricate(self):
        """锁 e②：窗口内确实没有死因 ⇒ 显式披露「近 N 轮无活跃终审拒因」+「拦截条数
        读不到」，且**不伪造** Top-N / 计数。

        判据自证能变红：若有人把空台账渲染成编造的 Top-1（或把「没有」说成数据在），
        「Top- in hdr」/「累计拒绝 in hdr」当场红。
        """
        hdr = self._header({})
        self.assertIn("近 24 轮无活跃终审拒因", hdr)
        self.assertIn("本轮终审拦截条数读不到", hdr)
        # 不伪造 Top-N 死因行：Top 行的专属格式是「N. 「why」｜累计拒绝 X 次｜…」；
        # 裁决纪律固定行里本来就有"Top-5 死因同族"字样，故不能用裸 "Top-" 当锚。
        self.assertNotIn("｜累计拒绝", hdr)
        self.assertNotIn("死因（按累计拒绝次数排序", hdr)
        self.assertIn("这是「窗口内没有」", hdr)  # D-117：没有 ≠ 读不到，必须分开说

    def test_lock_e_unreadable_state_discloses_without_raising(self):
        """锁 e②：运行态读不到 ⇒ 头部显式写「门禁死因统计不可读」，不抛异常、不伪造。

        判据自证能变红：若有人把「读不到」fail-closed（抛异常杀掉董事会）⇒
        assertRaises 语义下本测试红的形态是异常逃逸；若把读不到渲染成「没有拒因」
        而不披露 ⇒ 披露行断言红。
        """
        with mock.patch("state.load", side_effect=RuntimeError("boom")):
            hdr = council._gate_death_header({"cycle": 15000})   # 不得抛
        self.assertIn("门禁死因统计不可读", hdr)
        self.assertIn("运行态不可读（source=state.load）", hdr)
        self.assertIn("RuntimeError", hdr)
        # 不伪造 Top-N（锚点同上：Top 行专属格式，避开裁决纪律固定行里的字样）
        self.assertNotIn("｜累计拒绝", hdr)
        self.assertNotIn("死因（按累计拒绝次数排序", hdr)
        # context_data 非 dict（None）同样不得抛（生产调用方可能传空）
        with mock.patch("state.load", side_effect=RuntimeError("boom")):
            hdr2 = council._gate_death_header(None)
        self.assertIn("门禁死因统计不可读", hdr2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
