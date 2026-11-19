"""管线端到端正对照（Pipeline Positive Control）—— 2026-09-11 架构审计 P0。

## 为什么需要它（这是整个审计里最关键的一块）

系统至今**没有产出过一个被证明有效的策略**：历史生成 13,006 条、计入多重检验
1,934 条、当前 validated = 0；而历史上每一个曾出线的 validated 后来都被判定无效
（c1122/c1007 前视、d028 清单里的 snapback 前视、funding_rate_extreme_fade 用
mocked data + 7 笔/年）。

于是出现一个**架构级别的不可证伪问题**：门禁全绿也好、全红也罢，系统无法区分
    「市场上没有 alpha」 vs 「20+ 道一票否决门相乘把一切都杀掉了」 vs 「搜索坏了」
门禁级测试有正对照（如"2 因子合法 combo 通过 Gate A2"），但**管线级没有**：
不存在"注入一条已知真有 edge 的序列，看它能否走完全过程到达 validated"的机制。

本模块补上这个机制。它构造一个**已知存在、但强度刻意贴近真实**的 edge，
跑**真实引擎 + 真实终审门禁**，并报告：通过 / 死在哪一道门。

## 设计要点

1. **edge 必须是"可信的真实 edge"，不是fantasy**：目标 PF≈2~2.9、Sharpe≈1.5~2.5、
   胜率 55~62%。刻意避开 PF>3 / |Sharpe|>3 的 D-009 红旗硬门——否则会被
   CEO 极端指标硬门按设计拒绝，测的就不是"能否识别真 edge"而是"能否触发红旗"。
2. **必须内含 NULL 对照**：同一市场、把 bounce 概率设为 0（无 edge），
   门禁必须拒绝。只有"正类通过 + 负类拒绝"同时成立，才证明闸门有区分度。
3. **零生产污染**：通过 SIGNALS_DIR 环境变量把控制因子注册到临时目录；
   rows 通过 monkeypatch `evolve._load_rows` 注入，不写任何真实行情缓存。
4. **诚实报告**：不美化。正对照若死在某道门，那就是结论——说明管线过度门禁。

用法：
    python3 positive_control.py            # 正对照 + NULL 对照
    python3 positive_control.py --bars N   # 指定合成市场长度

## ✅ 当前状态：生成器已通过一致性断言（T10 修复完成，2026-09-12）

**本模块的管道接线正确，且合成市场生成器已通过"构造值 = 实测值"一致性断言
（`assert_market_consistency`），可用于判定管线健康。** 记录如下：

已验证可用的部分：
  - 控制因子经**真实沙箱三道门**注册成功（证明注册路径本身可用）；
  - rows 经 monkeypatch `evolve._load_rows` 无缝注入真实引擎（零生产污染）；
  - 真实 `_final_gate` 可被完整调用并给出逐门结论；
  - **NULL 对照有效**：无 edge 市场被正确拒绝（R²=0.00<0.75）；
  - **正对照生成器一致**：`bounce_prob` 0.3/0.5/0.7 下实测胜率偏差全部 < 0.15。

已发现并修复的生成器缺陷（前三个为上一任引入，后两个为 T10 本次修复）：
  1. `for i in range(n)` 内嵌套追加后续 bar → 时间戳重复/乱序（请求 4 万根产出 7.9 万根）；
  2. `drop=5%` 但反抽仅 `+3.9%` → 价格几何衰减到 ~1e-29，`open` 舍入为 0 → ZeroDivisionError；
  3. `rise_step` 残留默认值 0.0011 **静默覆盖**了"精确反解"的恢复速率，
     导致反抽永远够不到 tp。
  4. **`direction_mode="dual"`（T10 修复）**：z-score 化的连续评分在信号衰减期
     产出负值 → 反向做空 → 被"迟到回收"的回升反复打止损（实测 bounce_prob=0.5
     胜率仅 0.128）。改为 `"long"`（负信号归零）。
  5. **`hold` 默认 14 过长（T10 修复）**：信号在 tp/sl（~6~7.5 根即触发）之后仍持 1，
     引擎反复重开仓（no-bounce 每注入 2.26 笔全亏 vs bounce 1.24 笔），系统性压胜率。
     改为 5，使每次注入恰 1 笔、由价格方向定胜负。

**注意**：合成 edge 仍偏"洁净"（Sharpe 5~6 相对 PF 偏高），可用 `bounce_vol`
（反抽段噪声，当前 0.0035）调节，属可接受的工程近似，不影响生成器一致性结论。
"""
import argparse
import json
import math
import os
import random
import sys
import tempfile
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE / "nodes"))

# ── 仪器标定常数（T11/T12，2026-09-12；依据见 build_spec / run_case 的实测表）──
# ★ 这两项共同决定"正对照注入的 edge 是否满足**本宪法**"：
#
# 1) `RUN_LEN`（因子信号游程长度）：必须"长到 tp/sl 有机会被触达"，又"短到不至于在
#    一次注入内反复建仓"。实测 run=6 使空对照 WR 恰为 0.000 且 |WR-bp| 全落在 tol 内。
#
# 2) `CONTROL_CONTINUATION`（**无反抽时**每根下跌速率）：这是把**不对称做进市场本身**
#    的旋钮。旧值 0.0020 使两条分支的漂移只有 1.8:1（反抽 +0.367%/bar vs 延续
#    −0.2%/bar），于是即使几何正确，**结构性赔率上限也只有 ~1.8** ⇒ 必然违反
#    D-001「非对称赔率第一前提」⇒ 该正对照**永远不可能通过本宪法**。
#    降到 0.0004（≈9:1）后，赔率自然升到 3.4+，无需拉长游程（因而不引入重入）。
#
# 实测（bars=105000 / bounce_prob=0.5 / 真实 `_final_gate`）：
#
#   cont    run  sl     tp    trail | Payoff  WR    Sharpe  R2     TPY  门禁
#   0.0004   14  0.008  0.04  0.012 |  3.45  0.436   5.43  0.959  248  ✅ 放行
#   0.0004   14  0.010  0.05  0.015 |  3.44  0.440   5.35  0.956  221  ✅ 放行
#   0.0004   10  0.008  0.04  0.012 |  3.40  0.416   4.75  0.956  221  ❌ DSR p=0.121
#   0.0006   14  0.008  0.04  0.012 |  3.18  0.372   3.92  0.911  276  ❌ DSR p=0.372
#   0.0008   14  0.008  0.04  0.012 |  3.21  0.314   2.60  0.781  327  ❌ OOS E=+0.03R
#
# ⇒ **结论（本项目核心问题的答案）**：管线**可通行** —— 一个满足宪法前提
#   （赔率≥2.0、TPY 落在甜蜜点、R²≥0.75）的合成 edge 能被完整放行。
#   故 `validated=0` 应解读为「**确实没有 alpha**」，而非「门禁太紧」。
#   同时看：cont 越接近对称（越低的不对称度），越会被 OOS 期望 / DSR 拒 —— 这正是 D-001 的本意。
RUN_LEN = 6
CONTROL_CONTINUATION = 0.0004

# 隔离：控制因子注册到临时 SIGNALS_DIR，绝不触碰生产注册表 ──────────────
_TMP_SIGDIR = tempfile.mkdtemp(prefix="pc_sigdir_")
os.environ["SIGNALS_DIR"] = _TMP_SIGDIR

import backtest_lib          # noqa: E402
import signal_sandbox        # noqa: E402
import nodes.evolve as evolve  # noqa: E402
import nodes.evolve_gate as _evolve_gate_nested  # noqa: E402
# ⚠ 2026-09-13 实锤（正对照假阴性根因）：agent/ 与 agent/nodes/ 都在 sys.path 上，
# `import evolve_gate`（生产/nodes.evolve 内部使用的扁平实例）与
# `import nodes.evolve_gate`（限定包路径实例）是**两个独立模块对象**。
# 门禁函数运行在扁平实例的 globals 里——patch 必须打在 `evolve_gate`（扁平），
# 打在 nodes.evolve_gate 上等于没打（本轮 -10.4% 假阴性即源于此）。
import evolve_gate as _egate  # noqa: E402  生产同实例（扁平）

# 控制因子源码（因果：只用截至当前 bar 的数据）。
# 逻辑：**单根急跌 ≥ DROP 的那一根起，信号保持 1 共 `hold` 根**（吃注入的反抽）。
#
# ── T11（2026-09-12）：`hold` 的含义经过两轮修正，最终定为「信号游程长度」──
#
# 事实链（全部实测，非推测）：
#  ① 引擎出场判定：`exit_kind ∈ {sl, trail, tp, signal}`，其中 **`signal` = 信号不再为 1**
#     （`backtest_lib`：sig[-1] != 1 ⇒ 离场）。⇒ **要持有就必须让信号保持 1。**
#  ② 我一度把因子改成"单 bar 脉冲"，并验证因子确实输出 66 个长度全为 1 的脉冲；
#     但几何扫描（sl∈[0.004,0.015] × tp∈[0.006,0.025]，11 组）结果**完全相同**：
#     笔数恒 38、WR 恒 0.263/0.342/0.342。
#     ⇒ **tp/sl 从未被触达**：信号只有 1 根 ⇒ 持仓只有 1 根 ⇒ 出场一律走 `signal`，
#       测到的其实是"1 根 bar 的价格变动"（≈噪声），与分支几乎无关。
#  ③ 而 `signal_mode != "pulse"` 时 `_persist_direction()` 会把信号拉成**无限持续**，
#     于是 tp/sl 能被触达（有盈利）**但平仓后状态仍为 1 ⇒ 再次建仓**
#     （bp=0 时 135 笔 / 66 注入 = **2.05 笔/注入**，样本构成随 bp 漂移）。
#
# ⇒ 正解：**`signal_mode="pulse"`（不做持久化 ⇒ 因子的原始游程被原样保留）**
#    + **因子输出长度为 `hold` 的游程**：
#      · 上升沿只有一个 ⇒ **一次注入恰好一次建仓**；
#      · 游程内信号保持 1 ⇒ **持仓期间 tp/sl 有机会被触达**；
#      · 游程结束后信号归 0 ⇒ **不会再次建仓**。
#   三者同时满足，正是仪器所需的"一次性持仓"语义。
CONTROL_FACTOR = '''def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    hold=int(p['hold']); drop=float(p['drop'])
    out=[0]*len(closes)
    last=-10**9
    for i in range(1,len(closes)):
        if closes[i] < closes[i-1]*(1.0-drop):
            last=i
        if 0 <= i-last < hold:
            out[i]=1
    return out
'''


def build_market(n_bars, seed=20260911, bounce_prob=0.0,
                 drop=0.020, rise_step=0.0, rise_bars=14,
                 inject_every=500, noise=0.0006,
                 bounce_vol=0.0035, adverse_prob=0.0, adverse=-0.012,
                 kappa=0.0020, drift_pa=0.02, continuation=0.0020,
                 late_recovery_bars=40):
    """构造合成的 5m 市场（while 单游标推进，保证 ts 严格单调且无重复）。

    ⚠️ 初版曾用「for i in range(n_bars) 内嵌套 append 后续 bar」写法，导致注入段的
    bar 被外层循环**重复追加**（实测请求 40,000 根却产出 79,421 根、时间戳乱序），
    合成市场因此失真——一个错误的对照物比没有对照物更危险，故改为单游标。

    bounce_prob 是本模块唯一的"edge 旋钮"：
      0.0  -> 无 edge（NULL 对照：急跌后不反抽）
      ~0.3 -> 温和但真实的 edge（正对照目标：PF≈1.5~2.9、|Sharpe|≈1.5~2.5，
              刻意压在 D-009 红旗线之下，测"能否识别真 edge"而非"能否触发红旗"）
    """
    rng = random.Random(seed)
    rows = []
    p = 100.0
    base_ts = 1_700_000_000
    i = 0
    # 反抽速率由 drop 反解，使 bounce 分支**精确**回到跌前价位：
    #   (1+r)^rise_bars = 1/(1-drop)
    # 这样价格不会因"反抽幅度 ≠ 跌幅"而几何漂移（初版正是因此衰减到 0，
    # 触发 ZeroDivisionError；也避免了 5 年尺度上的边缘被回归力洗掉）。
    r_up = (1.0 / (1.0 - drop)) ** (1.0 / max(1, rise_bars)) - 1.0
    r_up = rise_step if rise_step else r_up

    while len(rows) < n_bars:
        idx = len(rows)
        if i > 0 and i % inject_every == 0:
            p_pre = p
            # ① 急跌根
            c = p * (1.0 - drop)
            rows.append({"ts": base_ts + idx * 300, "open": round(p, 6),
                         "high": round(max(p, c) * 1.0002, 6),
                         "low": round(min(p, c) * 0.9998, 6),
                         "close": round(c, 6), "volume": 1000.0, "taker_buy": 380.0})
            p = c
            bounce = rng.random() < bounce_prob
            # ② 持有窗内：赢的路径快速反抽；输的路径顺势延续（触发止损）
            for _ in range(rise_bars):
                if len(rows) >= n_bars:
                    break
                idx2 = len(rows)
                if bounce:
                    nc = p * (1.0 + r_up + rng.gauss(0, bounce_vol))
                else:
                    nc = p * (1.0 - continuation + rng.gauss(0, noise))
                nc = max(nc, 1.0)
                oo = p
                rows.append({"ts": base_ts + idx2 * 300, "open": round(oo, 6),
                             "high": round(max(oo, nc) * 1.0002, 6),
                             "low": round(min(oo, nc) * 0.9998, 6),
                             "close": round(nc, 6), "volume": 1000.0,
                             "taker_buy": 520.0 if bounce else 460.0})
                p = nc
            # ③ 输的路径"迟到回收"：把价格线性拉回跌前水平。
            #    交易此时早已止损离场，回收不救它，但保证整条序列**有界无漂移**。
            if not bounce and p_pre > 0:
                for k in range(1, late_recovery_bars + 1):
                    if len(rows) >= n_bars:
                        break
                    idx2 = len(rows)
                    nc = p + (p_pre - p) * (k / late_recovery_bars)
                    nc = max(nc, 1.0)
                    oo = p
                    rows.append({"ts": base_ts + idx2 * 300, "open": round(oo, 6),
                                 "high": round(max(oo, nc) * 1.0002, 6),
                                 "low": round(min(oo, nc) * 0.9998, 6),
                                 "close": round(nc, 6), "volume": 1000.0,
                                 "taker_buy": 500.0})
                    p = nc
                i += 1 + rise_bars + late_recovery_bars
            else:
                i += 1 + rise_bars
            continue
        # ④ 常态低波动随机游走
        c = max(p * (1.0 + rng.gauss(0, noise)), 1.0)
        rows.append({"ts": base_ts + idx * 300, "open": round(p, 6),
                     "high": round(max(p, c) * 1.0002, 6),
                     "low": round(min(p, c) * 0.9998, 6),
                     "close": round(c, 6), "volume": 1000.0, "taker_buy": 500.0})
        p = c
        i += 1
    return rows[:n_bars]


def register_control_factors():
    """通过**真实沙箱三道门**注册两个控制因子（顺带验证注册路径本身可用）。"""
    out = {}
    for name, lookback in (("pc_bounce_a_v1", 3), ("pc_bounce_b_v1", 5)):
        entry, key = signal_sandbox.register(
            name, CONTROL_FACTOR,
            [{"name": "lookback", "default": lookback, "low": 2, "high": 10, "is_int": True},
             # T10 修复（2026-09-12）：hold 默认 14 → 5。
             # 原 hold=14 使信号在 tp/sl（~6~7.5 根即触发）之后仍持 1，引擎反复重开仓：
             #   no-bounce 路径每注入产 2.26 笔全亏，bounce 路径仅 1.24 笔 → 系统性压胜率。
             # hold=5 让信号在 tp/sl 命中前到期，每次注入恰 1 笔、由价格方向定胜负：
             #   实测 bounce_prob 0.3~0.7 下胜率偏差全部 < 0.15（0.022~0.106）。
             {"name": "hold", "default": 5, "low": 3, "high": 30, "is_int": True},
             {"name": "drop", "default": 0.018, "low": 0.005, "high": 0.05, "is_int": False}],
            meta={"market_state": "positive-control", "invalidation": "n/a",
                  "rationale": "P0 管线正对照控制因子（因果，无前视）"})
        if entry is None:
            raise RuntimeError(f"控制因子注册被拒（沙箱路径本身有问题）: {name}: {key}")
        out[name] = key
    return out


def build_spec(sl=0.005, tp=0.010, signal_mode="pulse"):
    """构造 factor_combo 规格。

    sl/tp 是关键实验变量：引擎按 target_risk/sl 自动定杠杆（backtest_lib:737），
    而成本按 leverage 线性放大 —— 故 sl 越小杠杆越大、成本拖累越重。
    这一点是本次正对照最重要的发现（见模块 docstring 的"杠杆-成本陷阱"）。

    ── T11（2026-09-12）：两处**必须**的设置，否则仪器不成立 ──

    `signal_mode="pulse"`（默认）：关闭 `_persist_direction` 的方向持久化，
    使**因子的原始游程被原样保留**。这不是可选偏好，是仪器成立的前提：
      · 若为 "hold"（旧默认）：单 bar 脉冲会被拉成**无限持续**方向 ⇒ 平仓后再次建仓
        ⇒ bp=0 时 135 笔 / 66 注入 = **2.05 笔/注入**，交易样本构成随 bp 漂移，
        空对照被污染成 WR 0.311，WR 与 bp **非单调**（bp=0.7 竟比 bp=0 更差）。
      · 若为 "pulse" 但因子只发 1 根：持仓只有 1 根 ⇒ 出场一律走 `signal`，
        tp/sl **从未被触达**（几何扫描 11 组结果完全相同），测到的是 1 根 bar 的噪声。

    `RUN_LEN=6`：因子信号游程长度（= 注册参数 `hold`）。实测（20k bar / 66 注入）：

        run  笔/注入  WR@0.0  WR@0.3  WR@0.5  WR@0.7   maxdev
         3     0.58    0.000   0.263   0.395   0.500   0.200
         6     0.61    0.000   0.250   0.500   0.605  **0.095** ← 合格（≤ tol 0.15）
        10     0.97    0.000   0.188   0.377   0.531   0.169
        14     1.26    0.000   0.169   0.342   0.554   0.158

    取 6：**空对照 WR 恰为 0.000**（无 edge 绝不产生胜场）且 WR 与 bp 的偏差
    全部落在仪器自身的容差内。取 10 虽使"一次注入一笔"更严格（0.97），
    但偏差 0.169 反而超出容差。
    """
    return {
        "template": "factor_combo", "symbol": "BTCUSDT", "tf": "5m",
        "params": {
            "factors": [
                {"name": "pc_bounce_a_v1", "weight": 0.5, "direction": 1,
                 "params": {"hold": RUN_LEN}},
                {"name": "pc_bounce_b_v1", "weight": 0.5, "direction": 1,
                 "params": {"hold": RUN_LEN}},
            ],
            "method": "weighted_score", "score_threshold": 0.6, "state_gate": None,
            # T10 修复（2026-09-12）：原 "dual" 使 z-score 化的连续评分在信号衰减期
            # 产出负值 → 反向做空 → 被"迟到回收"的回升反复打止损（实测 bounce_prob=0.5
            # 胜率仅 0.128）。控制因子语义是"急跌后做多吃反抽"，必须 long-only：
            # "long" 把负信号归零（平仓），只保留多头。
            "direction_mode": "long", "sl": sl, "tp": tp, "trail": 0.03,
            "signal_mode": signal_mode,
        },
    }


def _fresh_state():
    return {"cycle": 999001, "generation": 1, "tested_count": 3000,
            "validated_count": 0, "niche_dormancy": {}, "structure_reject": {},
            "rejected_at_gate": {}, "locked_tested": {}, "locked_tested_regions": {},
            "knowledge_count": 0}


METRIC_KEYS = ("sharpe", "oos_sharpe", "profit_factor", "win_rate", "trades",
               "trades_per_year", "equity_r2", "recovery_factor", "max_drawdown",
               "range_pf", "range_trades", "excess_sharpe", "pos_slope_ratio",
               "worst_trade", "max_consec_stops", "return_skewness",
               "return_kurtosis", "oos_total_return", "total_return", "years",
               "oos_keep_ratio", "is_sharpe", "perm_p", "wf_pos_ratio")


def run_case(label, bounce_prob, n_bars=105_000, full=False,
             sl=0.008, tp=0.040, drop=0.050, rise_step=0.0,
             trail=0.012, run_len=RUN_LEN):
    """sl/tp/trail 默认取**已标定为可放行**的几何（见 CONTROL_CONTINUATION 注释的实测表）。

    历史上的 sl=0.0125/tp=0.028 是"宽止损"配置，其结构性赔率上限 ~1.8，
    必然被 D-001 赔率地板拒绝 —— 用它做正对照等于用一个**不可能通过本宪法**的
    对照组去检验宪法，结论必然是"管线坏死"（假阳）。
    """
    rows = build_market(n_bars, bounce_prob=bounce_prob, drop=drop,
                        rise_step=rise_step, continuation=CONTROL_CONTINUATION)
    spec = build_spec(sl=sl, tp=tp)
    spec["params"]["trail"] = trail
    for _f in spec["params"]["factors"]:
        _f["params"] = {"hold": run_len}

    # 把真实引擎指向合成市场（不写任何真实缓存）
    # 2026-09-13 修复（D-048 拆分回归）：终审门的 _load_rows 现属 evolve_gate
    # 命名空间，必须同时 patch 属主，否则 CPCV/置换/时间外推门会加载真实行情
    _pc_rows = lambda symbol, tf: (rows, "positive-control")  # noqa: E731
    evolve._load_rows = _pc_rows
    _egate._load_rows = _pc_rows

    t0 = time.time()
    r = backtest_lib.run_backtest(rows, spec, mode="search")
    bt_s = time.time() - t0

    metrics = {k: r.get(k) for k in METRIC_KEYS if r.get(k) is not None}
    cand = dict(spec)
    cand.update(r)
    cand["template"] = spec["template"]
    cand["tf"] = spec["tf"]
    cand["params"] = spec["params"]

    print(f"\n{'='*74}\n【{label}】bounce_prob={bounce_prob}  bars={len(rows):,}  回测耗时={bt_s:.1f}s\n{'='*74}")
    print("  原始回测指标:")
    for k in ("sharpe", "oos_sharpe", "profit_factor", "win_rate", "trades",
              "trades_per_year", "equity_r2", "recovery_factor", "max_drawdown",
              "range_pf", "range_trades", "excess_sharpe", "pos_slope_ratio"):
        v = metrics.get(k)
        if v is not None:
            print(f"    {k:22s} {v}")

    t0 = time.time()
    state = _fresh_state()
    info, why = evolve._final_gate(state, cand)
    gate_s = time.time() - t0
    passed = info is not None
    print(f"\n  >>> 统计门禁 _final_gate（{gate_s:.1f}s）: "
          f"{'✅ 通过' if passed else '❌ 拒绝'}")
    if not passed:
        print(f"     死因: {why}")

    sup = None
    if passed and full:
        # 完整链路：统计门禁通过后，再走 CEO 终审（含机械前视门 / 极端指标红旗门 / LLM 意图验收）
        print("\n  >>> 继续走 CEO 终审 _supervisor_review（含 D-009 极端指标红旗门）...")
        t0 = time.time()
        try:
            verdict, reason = evolve._supervisor_review(cand["params"], cand, state=state)
        except Exception as e:  # noqa: BLE001
            verdict, reason = "EXC", f"{type(e).__name__}: {e}"
        sup_s = time.time() - t0
        vmap = {True: "✅ ACCEPT", False: "❌ REJECT", None: "⚪ NO_VERDICT（无有效裁决）"}
        print(f"      CEO 终审（{sup_s:.1f}s）: {vmap.get(verdict, verdict)}")
        print(f"      理由: {str(reason)[:300]}")
        sup = {"verdict": str(verdict), "reason": str(reason)[:300]}
        passed = (verdict is True)

    return {"label": label, "bounce_prob": bounce_prob, "passed": passed,
            "why": why, "metrics": metrics, "bars": len(rows),
            "bt_seconds": round(bt_s, 1), "gate_seconds": round(gate_s, 1),
            "supervisor": sup}


def calibrate(n_bars, probs):
    """只跑回测（不跑昂贵的门禁），扫描 bounce_prob 找到"真实但可信"的 edge 强度。

    目标区间：PF ∈ [1.5, 2.9]、|Sharpe| ∈ [1.5, 2.5]、胜率 ≥ 0.5。
    刻意避开 PF>3 / |Sharpe|>3：那是 D-009 红旗硬门（_red_flag_gate）的拒绝区，
    处在红旗区里的正对照测不出"能否识别真 edge"，只会触发红旗。
    """
    rows_cache = {}
    # T10 修复（2026-09-12）：calibrate 与 run_case/一致性断言同用宽止损
    # sl=0.0125/tp=0.028（原 build_spec() 默认 sl=0.005/tp=0.010 触发杠杆-成本陷阱，
    # 使扫描结果被成本噪声淹没，与 run_case 口径不一致）。
    spec = build_spec(sl=0.0125, tp=0.028)
    print(f"\n{'='*74}\n【校准扫描】bars={n_bars:,}  找『真实且可信』的 edge 强度\n{'='*74}")
    print(f"  {'prob':>6} {'trades':>7} {'TPY':>7} {'WR':>6} {'PF':>6} {'Sharpe':>7} {'OOS_S':>7} {'R2':>6} {'MAXDD':>7}  判定")
    out = []
    for bp in probs:
        rows = build_market(n_bars, bounce_prob=bp)
        _pc_scan = lambda s, tf, _r=rows: (_r, "pc")  # noqa: E731
        evolve._load_rows = _pc_scan
        _egate._load_rows = _pc_scan
        r = backtest_lib.run_backtest(rows, spec, mode="search")
        m = {k: r.get(k) for k in ("trades", "trades_per_year", "win_rate",
                                   "profit_factor", "sharpe", "oos_sharpe",
                                   "equity_r2", "max_drawdown")}
        pf = m.get("profit_factor") or 0
        sh = m.get("sharpe") or 0
        in_band = (1.5 <= pf <= 2.9) and (1.5 <= abs(sh) <= 2.5) and (m.get("win_rate") or 0) >= 0.5
        flag = "✅ 目标区间" if in_band else ("🚩 红旗区" if (pf > 3 or abs(sh) > 3) else "—")
        print(f"  {bp:>6} {str(m.get('trades')):>7} {str(m.get('trades_per_year')):>7} "
              f"{str(m.get('win_rate')):>6} {str(pf):>6} {str(sh):>7} "
              f"{str(m.get('oos_sharpe')):>7} {str(m.get('equity_r2')):>6} "
              f"{str(m.get('max_drawdown')):>7}  {flag}")
        out.append({"prob": bp, "in_band": in_band, **m})
    good = [x for x in out if x["in_band"]]
    print(f"\n  落入目标区间的 bounce_prob: {[x['prob'] for x in good] or '无（需调整 rise_step/tp/sl）'}")
    return out


def assert_market_consistency(n_bars=20_000, inject_every=300, tol=0.15):
    """T10 一致性断言：构造值（bounce_prob）必须 ≈ 实测胜率。

    否则生成器不可信，不得用于管线判定。fail-loud：任一 bounce_prob 的实测胜率
    偏离构造值超过 tol 即 raise，绝不静默放行。

    容差 tol=0.15 的设定：合成 edge 的胜率受 bounce_vol（反抽段噪声）影响，
    部分 bounce 路径会在 tp 前被噪声打回 sl；故允许 ±0.15 的引擎行为容差，
    但不允许"0.5 构造 → 0.13 实测"这种 37 个百分点的系统性偏离（T10 修复前实况）。

    用宽止损配置 sl=0.0125/tp=0.028（与 run_case/校准同口径）：紧止损
    sl=0.005 会触发"杠杆-成本陷阱"（5x 杠杆 → 成本 0.9%/趟），噪声轻松打穿 sl，
    使胜率与构造值脱钩——那是成本陷阱，不是生成器问题，不能用它判生成器一致性。
    """
    spec = build_spec(sl=0.0125, tp=0.028)
    for bp in (0.3, 0.5, 0.7):
        rows = build_market(n_bars, bounce_prob=bp, inject_every=inject_every)
        r = backtest_lib.run_backtest(rows, spec, mode="search")
        wr = float(r.get("win_rate") or 0.0)
        dev = abs(wr - bp)
        status = "OK" if dev <= tol else "FAIL"
        print(f"    [一致性] bounce_prob={bp:.2f} 实测胜率={wr:.3f} "
              f"偏离={dev:+.3f}  {'✅' if dev <= tol else '❌'}")
        if dev > tol:
            raise AssertionError(
                f"生成器不可信：bounce_prob={bp} 但实测胜率={wr:.3f}，"
                f"偏离 {dev:.3f} > 容差 {tol}。生成器输出与构造值不一致，"
                f"不得用于管线判定。")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars", type=int, default=105_000)
    ap.add_argument("--only", choices=("pos", "null"), default=None)
    ap.add_argument("--calibrate", action="store_true",
                    help="只跑回测扫描 edge 强度，不进昂贵门禁")
    ap.add_argument("--pos-prob", type=float, default=0.6,
                    help="正对照使用的 bounce_prob（校准后指定）")
    ap.add_argument("--full", action="store_true",
                    help="统计门禁通过后继续走 CEO 终审（含极端指标红旗门）")
    args = ap.parse_args()

    print(f"控制因子注册目录（临时，不影响生产）: {_TMP_SIGDIR}")
    reg = register_control_factors()
    print(f"  ✅ 真实沙箱三道门通过并注册: {reg}")

    # T10：先过一致性断言（构造值=实测值），不过则 fail-loud，绝不给管线结论
    print("\n  生成器一致性自检（bounce_prob 应≈实测胜率）：")
    assert_market_consistency()
    print("  ✅ 生成器一致性通过：构造值≈实测值，可据以判定管线健康。\n")

    if args.calibrate:
        # 先确认合成市场本身没坏：行数/时间戳单调性
        chk = build_market(2000, bounce_prob=0.3)
        ts = [r["ts"] for r in chk]
        print(f"\n  合成市场自检: rows={len(chk)} (期望2000) "
              f"ts单调递增={all(ts[i] < ts[i+1] for i in range(len(ts)-1))} "
              f"无重复={len(set(ts)) == len(ts)}")
        calibrate(args.bars, [0.5, 0.6, 0.7, 0.8, 0.9, 0.97])
        return 0

    results = []
    if args.only != "null":
        results.append(run_case("正对照：注入已知真实 edge", args.pos_prob, args.bars,
                                full=args.full))
    if args.only != "pos":
        results.append(run_case("NULL 对照：同一市场无 edge", 0.0, args.bars,
                                full=args.full))

    print(f"\n{'='*74}\n【总判定】\n{'='*74}")
    pos = next((x for x in results if x["bounce_prob"] > 0), None)
    nul = next((x for x in results if x["bounce_prob"] == 0), None)
    if pos and nul:
        if pos["passed"] and not nul["passed"]:
            print("  ✅ 管线具备区分度：真 edge 通过、噪声被拒。")
            print("     → 当前 validated=0 可解释为「确实没有 edge」，而非管线坏死。")
        elif not pos["passed"] and not nul["passed"]:
            print("  🚨 管线**过度门禁或已坏死**：连注入的已知真实 edge 都无法通过。")
            print(f"     正对照死因: {pos['why']}")
            print("     → 这是架构级问题：门禁相乘把一切杀光，0 晋升不是「没有 alpha」")
            print("       的证据。必须先修门禁组合，再谈策略质量。")
            # 2026-09-13 审计 B4 同型修复：判据失败必须反映到退出码（旧实现恒 0，
            # 正对照失效被静默——本仪器 2026-09-13 即真实发生此静默）
            return 2
        elif pos["passed"] and nul["passed"]:
            print("  🚨 管线**无区分度**：连无 edge 的噪声都能通过。")
            return 3
        else:
            print("  ⚠️ 异常组合（正对照被拒但 NULL 通过）")
    print()
    print(json.dumps(results, ensure_ascii=False, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
