"""独立只读评估器（第三块地基）——判「改好了还是改坏了」，且判不了就说 UNKNOWN。

## 为什么需要它（实测依据，不是设想）

现行系统的验证只有 `py_compile` + 禁区哈希 ⇒ **它只证明"没写坏语法"，不证明"变好"**。
实测 14 天自改 200 轮：194 noop、仅 3 次真实改动 —— 因为**没有任何环节能分辨方向**。

而现行"评估器"给出的信号本身已被证伪：38,676 条试次净 Sharpe **-1.17**、
毛利 **-0.88**、买入持有 **+0.61**；门禁 DSR 门槛 6.93/5.61 vs 历史最好 3.85
⇒ **门槛结构性不可达**。⇒ 继续优化"评 alpha"这件事没有意义：
**alpha 已被证伪，评它只会把噪声放大成信号。**

因此本模块**不评 alpha**（不预测收益、不引入任何期望收益/概率模型的阈值），
只评五个**客观可验证**的维度：

| 维度 | 问的问题 | 判据（可执行，全部写在代码里） |
|---|---|---|
| V1 前视 | 产物的信号逻辑读不读未来 bar？ | **扰动法**：把信号窗口之后的行情替换成另一种排序，重算信号；窗口内信号变了 ⇒ 读未来 ⇒ FAIL |
| V2 成本真实性 | 结论是否依赖"低成本"这个不可交付的前提？ | 1.6 bps/边（项目口径）与 9.0 bps/边（压力口径）各算一次，**结论符号翻转** ⇒ FAIL |
| V3 数据完整度 | 回测窗口的行情缺不缺？ | 缺失率 > 2% 或存在 ≥24h 连续缺口 ⇒ FAIL |
| V4 可复现性 | 同一输入跑两次，关键指标逐位相同吗？ | 任一关键指标**逐位不同** ⇒ FAIL |
| V5 分布稳定性 | 收益是否只由 1~2 个标的（或时段）贡献？ | 正贡献样本 ≤ 2 个（且样本数 ≥ 3、总收益为正）⇒ FAIL |

**总判定（写死，不许事后调）**：
- 任一维度 FAIL ⇒ 总 `FAIL`
- 全部 PASS ⇒ 总 `PASS`
- 有 UNKNOWN 但无 FAIL ⇒ 总 `UNKNOWN` —— **不是 PASS**

## UNKNOWN 的语义（本模块最重要的一条）

`UNKNOWN` 的意思是「**我没有拿到能判这一维的数据**」，它**不等于**通过，也**不等于**
失败。这是刻意的：本项目反复付出代价的失效模式是「没测到」被报成「测了没问题」
（例：analyze 100% 兜底靠手工普查才被发现；`p=1-F(x)^N` 退化成一个常数 0.6321
却连续几天被当成证据引用）。所以：

- 缺字段 ⇒ UNKNOWN（**绝不**默认 PASS）
- 数据为空 / 行数不足 ⇒ UNKNOWN
- 产物自带信号代码不可执行 ⇒ UNKNOWN
- 只有一条 arm 能出证据时，其余 arm 缺数据不影响该 arm 的判定，但**证据里写明缺哪几路**

凭什么说"模板 spec 也能判"？V2/V3/V5 判的是**策略与数据的结构性质**
（成本敏感性、数据缺口、贡献集中度），这些可以从 spec + 行情**独立重算**；
而 V1 判的是**产物自己的代码路径**，spec 里没有代码 ⇒ 只能 UNKNOWN。
这条差异是刻意的，见 V1 的 docstring。

## 三条设计约束（违反即打回）

1. **只读**：不写任何运行态文件、不改任何被测对象。唯一的文件操作是**读**
   （读产物 JSON、读 `plugin_path` 的源码、读 `config.py` 源码做口径核对）。
   源码文本由 `tests/test_independent_eval.py` 的只读锁钉死。
2. **不 import 生成/策略模块**（`strategy` / `challenge` / `optimize` / `factor_*` /
   `regime_eval`），**也不 import `backtest_lib`** —— 后者是被评估的引擎本身，
   import 它等于用同一个 bug 去检查这个 bug（`climax` 事故就是这样漏的）。
   本模块的信号发生器与撮合器是**独立实现**，只在语义上与项目口径对齐。
   机械锁：`tests/test_independent_eval.py::test_module_is_independent`（AST + 源码文本）。
3. **不许变成第二个 DSR**：不得引入任何**拟合出来的阈值**当判据。本模块用到的
   每一个数都在下表里，且**没有一个是拟合出来的**：

| 常数 | 值 | 出处（不是拟合） |
|---|---|---|
| `FEE_BPS_BASE` | 1.6 | `config.FEE_BPS`（项目口径，宪法铁律 4） |
| `FEE_BPS_STRESS` | 9.0 | `1.6*2.5 + 5.0`（`config.COST_STRESS_MULT`/`SLIP_STRESS_BPS` 的算术结果） |
| `MISSING_RATE_MAX` | 0.02 | 任务书给定（2%） |
| `GAP_MAX_S` | 86400 | 任务书给定（24h） |
| `MAX_POSITIVE_SAMPLES` | 2 | 任务书原文「只有 1~2 个标的贡献全部收益 ⇒ FAIL」 |
| `MIN_SAMPLES` | 3 | **样本下限**（2 个样本谈不上"离散度"），不是判据阈值 |
| `PERTURB_CUT_FRACS` | 0.25~0.85 五个 | **扰动切点**（只决定在哪切"过去/未来"，不参与判定） |
| `MIN_RETS` | 30 | **样本下限**（不足 30 根 bar 的收益率序列不报 Sharpe），不是判据阈值 |
| `SUBPROCESS_TIMEOUT_S` | 60 | 进程超时，防挂死 |

**没有**任何"最优 Sharpe""合理夏普下限""显著性水平"之类的量 —— 那正是 DSR 的病。

## 用法

```python
from independent_eval import evaluate
res = evaluate(json.load(open("artifact.json")), data_dir="/home/ubuntu/trading/data")
res["verdict"]           # PASS / FAIL / UNKNOWN
res["dimensions"]["V1_lookahead"]["status"]    # PASS / FAIL / UNKNOWN
res["dimensions"]["V1_lookahead"]["evidence"]  # 判据的证据，逐项可查
```

CLI：`scripts/run_independent_eval.py`（一条命令出表 + JSON，`--strict` 下 UNKNOWN 也非 0）。

## 已知盲区（写在这里，不要读过就当没有）

1. **V1 只对"自带可执行信号"的产物有判别力**。模板 spec 里没有代码，
   本模块只能用**自己的**因果实现复算 —— 那永远 PASS，是自证，没有信息量。
   所以模板 spec 的 V1 **报 UNKNOWN**，不报 PASS（见 V1 docstring）。
2. **独立实现与引擎的语义差**：`rsi_reversion` 用 Wilder 平滑、`bollinger_breakout`
   用总体标准差……与 `backtest_lib` 的实现在**边界**上可能不同。V2 因此只判
   「符号是否翻转」这一结构性质，不判绝对值，且在证据里标 `basis=independent_reimplementation`。
3. **V5 的"标的"来自产物自报**。产物若只给一个聚合结果，本模块只能把单标的分成
   三段时段来判离散度 —— 那测的是"时间集中度"，不是"标的集中度"，证据里写明。

## 为什么 V1 **不能**复用 `agent/audit_lookahead.py`（2026-11-02 核对结论：不可复用）

AGENTS.md §1.3 要求「写新东西之前先查项目里有什么」。V1 的扰动检测与
`audit_lookahead` 的 T2（信号滞后）/ T3（截断独立性）确实同类，但**它不可复用**，
理由逐条可核：

1. **没有调用入口，导入即全部执行**：T1~T9 是**模块体的语句**（`audit_lookahead.py:40`
   起），对外暴露的函数只有 `check` / `mkrows` / `_scan_plugin_lookahead` 三个
   **本身不是判据**的辅助件 ⇒ `import audit_lookahead` 就等于跑完全部检查。
2. **要求 cwd = 仓库根**：`:15` 是 `sys.path.insert(0, ".")`，`:104` 读绝对路径
   `/home/ubuntu/trading/data/stocks/1d/...` ⇒ 从别的 cwd 导入会 `ModuleNotFoundError`
   或拿不到数据。
3. **失败即杀宿主进程**：`:157` 的 `sys.exit(1)` 在**模块层**执行 ⇒ 任何 import 它的
   调用方会被直接退出（本模块是只读评估器，不能接受这种副作用）。
4. **不接受被评估对象**：判据绑死在固定夹具（`sma_cross` + 一份真实数据）上，
   没有 `spec / artifact / 信号函数` 入参。V1 必须跑**产物自己的**信号代码；
   用固定夹具测出来的只是我们自己的实现（自证，零信息量）。
5. **改不了**：它在 20 个禁区文件里（`config.FORBIDDEN_FILES`），加可调用入口要走
   `guard.grant()`，并把一个「只读一次性审计脚本」变成被库调用的模块。

⇒ 保留本模块的独立实现（判据仍是**逐位相等**，无容差、无阈值），把差异写在这里
而不是留在口头。机械锁 `tests/test_independent_eval_v1_reuse_note.py` 同时钉死本节
与 `audit_lookahead` 的「模块体即执行」结构：若将来它变成可导入库，那条测试会红，
提示来更新本节 —— 不让说明悄悄过期。
"""
import ast
import csv
import json
import math
import os
import re
import subprocess
import sys

VERSION = "1.0.0"
SCHEMA = "independent_eval/v1"

# ---------------------------------------------------------------------------
# 判据常数（全部有出处，见模块 docstring 的常数表；**没有一个是拟合出来的**）
# ---------------------------------------------------------------------------
FEE_BPS_BASE = 1.6              # config.FEE_BPS：项目口径 bps/边
FEE_BPS_STRESS = 9.0            # 1.6*2.5 + 5.0 = 4.0 + 5.0（config 压力口径的算术结果）
MISSING_RATE_MAX = 0.02         # 任务书：>2% 缺失 ⇒ FAIL
GAP_MAX_S = 86400               # 任务书：≥24h 连续缺口 ⇒ FAIL
MAX_POSITIVE_SAMPLES = 2        # 任务书：只有 1~2 个标的贡献全部收益 ⇒ FAIL
MIN_SAMPLES = 3                 # 样本下限（不是判据阈值）：2 个样本谈不上离散度
#: 扰动切点（**不是判据阈值**：只决定"在哪里切过去/未来"，不参与任何比较）。
#: 单切点会漏：1 步前视只污染切点**那一根**，而那一根完全可能恰好同号（实测踩过 ——
#: 探针里那个 `rows[i+1]` 前视插件在单切点下被判成 PASS）。故取 5 个切点 ×
#: 4 种扰动 + 截断 = 25 个独立检查，每个检查都是**逐位相等**判据，无容差。
PERTURB_CUT_FRACS = (0.25, 0.40, 0.55, 0.70, 0.85)
#: 扰动变体。**两个锯齿相位是判据灵敏度所必需的**：`zigzag_*` 让切点后第 1 根
#: bar 相对"过去段末根收盘"一个**必定向上**、一个**必定向下** —— 于是对任何
#: "下一根比这根高吗"式的 1 步前视，**两个相位里必有一个与原判读相反**，
#: 命中是确定性的、不靠巧合。单相位会漏（实测踩过：上升趋势夹具上三种扰动全 0 命中）。
PERTURB_MODES = ("reverse", "sort_by_close", "zigzag_up", "zigzag_down")
MIN_RETS = 30                   # 样本下限（不是判据阈值）：<30 根 bar 不报 Sharpe
SUBPROCESS_TIMEOUT_S = 60

PASS = "PASS"
FAIL = "FAIL"
UNKNOWN = "UNKNOWN"

#: V4 比较用的"关键指标"白名单。**只比这些键**，且要求至少命中一个，
#: 否则 UNKNOWN（缺字段不得读成"一致"）。
METRIC_KEYS = (
    "sharpe", "total_return", "max_drawdown", "trades", "win_rate",
    "profit_factor", "sortino", "calmar", "excess_sharpe", "bh_sharpe",
)

#: 周期 → 秒的映射**刻意不建**：步长一律由时间戳差分现算（`_ppy` / `_completeness_one`），
#: 避免"tf 字符串 → 隐含粒度"这种第二份口径（本项目的键名/口径漂移已多次咬人）。

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))

THRESHOLDS = {
    "fee_bps_base_per_edge": FEE_BPS_BASE,
    "fee_bps_stress_per_edge": FEE_BPS_STRESS,
    "missing_rate_max": MISSING_RATE_MAX,
    "gap_max_seconds": GAP_MAX_S,
    "max_positive_samples": MAX_POSITIVE_SAMPLES,
    "min_samples": MIN_SAMPLES,
    "perturb_cut_fracs": list(PERTURB_CUT_FRACS),
    "perturb_modes": list(PERTURB_MODES),
    "min_rets": MIN_RETS,
    "fitted_thresholds": 0,   # 自报：本模块不含任何拟合阈值（机械锁见测试文件）
}


# ===========================================================================
# 公开入口
# ===========================================================================
def evaluate(artifact, *, data_dir=None):
    """对产物跑五维评估，返回 `{verdict, dimensions, fail_reasons, unknown_reasons, meta}`。

    `artifact`：回测结果 dict / 策略 spec / 脚本产出的 JSON（dict 或 JSON 路径）。
    按可用字段自适应：**缺什么就报 UNKNOWN，绝不默认通过**。

    `data_dir`：行情根目录（`.../data`）。给了才允许**读**盘取行情；不给就只用产物
    内嵌的行情（`rows`/`bars`/`symbols`）。默认不给 —— 保持 `evaluate` 纯函数、
    可被测试钉死，CLI 侧才默认指向项目 `data/`。

    **本函数不写任何文件、不含时钟**：同一产物两次调用返回**逐字节相同**的 dict
    （因此本模块自己的输出就满足 V4 —— 它不能一边要求产物可复现、一边自己不可复现）。
    """
    ctx = _Ctx(artifact, data_dir)
    dims = {
        "V1_lookahead": _v1_lookahead(ctx),
        "V2_cost": _v2_cost(ctx),
        "V3_completeness": _v3_completeness(ctx),
        "V4_reproducibility": _v4_reproducibility(ctx),
        "V5_stability": _v5_stability(ctx),
    }
    verdict = _overall(dims)
    return {
        "schema": SCHEMA,
        "version": VERSION,
        "verdict": verdict,
        "dimensions": dims,
        # 汇总两列，方便 CLI / 消费方**不用**解析 evidence 就能说清"为什么"
        "fail_reasons": [
            f"{k}: {v['reason']}" for k, v in dims.items() if v["status"] == FAIL
        ],
        "unknown_reasons": [
            f"{k}: {v['reason']}" for k, v in dims.items() if v["status"] == UNKNOWN
        ],
        "meta": {
            "artifact_kind": ctx.kind,
            "primary_symbol": ctx.primary_symbol,
            "tf": ctx.tf,
            "n_rows": len(ctx.rows or []),
            "symbols": ctx.symbols,
            "has_signal_code": bool(ctx.signal_code),
            "cost_basis": {
                "base_bps_per_edge": FEE_BPS_BASE,
                "stress_bps_per_edge": FEE_BPS_STRESS,
                "derivation": "1.6（config.FEE_BPS） / 1.6*2.5+5.0=9.0（config 压力口径）",
                "project_source_check": _project_cost_source_check(),
            },
            "thresholds": dict(THRESHOLDS),
            # 取数过程的"发生了什么"必须可见：`data_dir` 取不到是**常态**（不是缺陷），
            # 但不能因此静默 —— 见 V3 的 UNKNOWN 理由。
            "notes": list(ctx.notes),
            "clock_free": True,
            "read_only": True,
        },
    }


def replay_digest(artifact, *, data_dir=None):
    """用**独立实现**按两个成本口径重算产物，返回可逐位比较的指标 dict。

    V4 的跨进程可复现性判据要用它：**子进程两次运行、哈希种子不同**、
    比较 stdout 的逐字节是否相同 —— 这能抓出「浮点聚合依赖 dict/set 迭代序」
    一类真实的不可复现缺陷，而不是"纯函数跑两遍当然一样"的同义反复。

    不可复算时返回 `{"replayable": False, "reason": ...}`（**不是**返回一致）。
    """
    ctx = _Ctx(artifact, data_dir)
    fn, sig_name, why = ctx.signal_fn()
    if fn is None:
        return {"replayable": False, "reason": why, "schema": SCHEMA, "version": VERSION}
    rows = ctx.rows
    if not rows or len(rows) < (MIN_RETS + 2):
        return {"replayable": False, "reason": "行情行数不足（%d）" % len(rows or []),
                "schema": SCHEMA, "version": VERSION}
    sig, why = _call_signal(fn, rows, ctx.params)
    if sig is None:
        return {"replayable": False, "reason": why, "schema": SCHEMA, "version": VERSION}
    return {
        "replayable": True,
        "schema": SCHEMA,
        "version": VERSION,
        "signal": sig_name,
        "symbol": ctx.primary_symbol,
        "n_rows": len(rows),
        "base": _run(rows, sig, FEE_BPS_BASE),
        "stress": _run(rows, sig, FEE_BPS_STRESS),
    }


# ===========================================================================
# 产物归一化（自适应字段 → 统一上下文）
# ===========================================================================
class _Ctx(object):
    """产物归一化结果。只做读操作；字段缺失一律记 None，不编默认值。"""

    def __init__(self, artifact, data_dir):
        self.data_dir = data_dir
        self.artifact = _load_artifact(artifact)
        a = self.artifact if isinstance(self.artifact, dict) else {}
        self.kind = _kind_of(a)
        self.notes = []

        # ---- spec ----
        spec = a.get("spec") or a.get("strategy") or a.get("spec_dict")
        if not isinstance(spec, dict):
            spec = None
        # 结果 dict 里可能嵌了 spec（tools 产出的常见形状）
        for k in ("result", "backtest", "metrics"):
            v = a.get(k)
            if isinstance(v, dict) and isinstance(v.get("spec"), dict) and spec is None:
                spec = v["spec"]
        self.spec = spec
        self.tf = str((spec or {}).get("tf") or a.get("tf") or "") or None
        self.primary_symbol = str(
            (spec or {}).get("symbol") or a.get("symbol") or ""
        ) or None

        # ---- 行情 ----
        self.series = _series_of(a, self.primary_symbol)   # {symbol: rows}
        if not self.series and self.data_dir and self.primary_symbol and self.tf:
            rows, note = _load_bars(self.data_dir, self.primary_symbol, self.tf)
            if rows:
                self.series = {self.primary_symbol: rows}
                self.notes.append("行情来自 data_dir: %s" % note)
            else:
                self.notes.append("data_dir 取数失败: %s" % note)
        self.symbols = sorted(self.series.keys())
        if self.primary_symbol and self.primary_symbol in self.series:
            self.primary = self.primary_symbol
        else:
            self.primary = self.symbols[0] if self.symbols else None
        self.rows = self.series.get(self.primary) if self.primary else None

        # ---- 产物自报指标 ----
        self.metrics = _metrics_of(a)

        # ---- 可复现性证据（声明式跑次）----
        self.runs = _runs_of(a)

        # ---- 分布证据（跨标的 / 跨时段）----
        self.by_symbol = _by_symbol_of(a)
        self.segments = _segments_of(a)

        # ---- 成本声明 ----
        self.declared_fee_bps = _num(a.get("fee_bps", a.get("cost_bps")))
        self.cost_model = str(a.get("cost_model") or "").strip().lower() or None
        self.gross_return = _num(
            a.get("gross_total_return", a.get("total_return_gross", a.get("gross_return")))
        )
        self.stress_declared = {
            "sharpe": _num(a.get("stress_sharpe", a.get("cost_stress_sharpe"))),
            "total_return": _num(
                a.get("stress_total_return", a.get("cost_stress_total_return"))
            ),
        }

        # ---- 产物自带的信号代码（V1 唯一有判别力的输入）----
        self.signal_code, self.signal_code_src = _signal_code_of(a)
        self.params = dict((spec or {}).get("params") or {})

    def signal_fn(self):
        """返回 (callable | None, 名字, 不可用原因)。"""
        if self.signal_code:
            try:
                return _compile_plugin(self.signal_code), "artifact_plugin", None
            except Exception as e:                      # noqa: BLE001 - 原因要原样上报
                return None, None, "产物信号代码不可执行（%s: %s）" % (type(e).__name__, e)
        if self.spec:
            name = str((self.spec or {}).get("template") or "")
            fn = _template_signal(name)
            if fn is None:
                return None, None, (
                    "模板 %r 未由本模块独立实现（不得借用被测引擎）" % name
                )
            return fn, "independent:" + name, None
        return None, None, "产物既无信号代码也无 spec → 无法重算"


def _load_artifact(artifact):
    """dict 直接用；JSON 路径则**只读**打开解析。"""
    if isinstance(artifact, dict):
        return artifact
    if isinstance(artifact, (str, bytes, os.PathLike)):
        p = os.fspath(artifact)
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    raise TypeError("artifact 必须是 dict 或 JSON 路径，收到 %r" % type(artifact))


def _kind_of(a):
    if not a:
        return "empty"
    if isinstance(a.get("by_symbol") or a.get("per_symbol"), dict):
        return "result_with_breakdown"
    if isinstance(a.get("spec") or a.get("strategy"), dict):
        return "spec"
    if any(isinstance(a.get(k), dict) for k in ("result", "backtest", "metrics")):
        return "nested_result"
    if _metrics_of(a):
        return "result"
    return "unknown"


def _metrics_of(a):
    """产物自报的核心指标。优先 `metrics`/`result`/`backtest` 子块，再退回顶层。"""
    for k in ("metrics", "result", "backtest"):
        v = a.get(k)
        if isinstance(v, dict) and _canon_metrics(v):
            return v
    return a if _canon_metrics(a) else None


def _canon_metrics(d):
    """取 METRIC_KEYS 里真实存在的键（float 保留到 repr 精度，供逐位比较）。"""
    if not isinstance(d, dict):
        return {}
    out = {}
    for k in METRIC_KEYS:
        if k in d and d[k] is not None and not isinstance(d[k], bool):
            v = _num(d[k])
            if v is not None:
                out[k] = repr(float(v))
    return out


def _runs_of(a):
    """声明式"同一输入跑两次"的证据：`runs` / `repro.runs` / `reproducibility.runs`。"""
    cand = a.get("runs")
    if cand is None:
        for k in ("repro", "reproducibility", "repro_check"):
            v = a.get(k)
            if isinstance(v, dict):
                cand = v.get("runs") or v.get("metrics")
                if cand is not None:
                    break
    if isinstance(cand, list):
        return [c for c in cand if isinstance(c, dict)]
    return []


def _by_symbol_of(a):
    for k in ("by_symbol", "per_symbol", "symbol_results", "symbols_metrics"):
        v = a.get(k)
        if isinstance(v, dict) and v:
            out = {}
            for s, m in v.items():
                out[str(s)] = _contribution(m)
            return out
    return {}


def _segments_of(a):
    for k in ("segments", "folds", "windows", "periods"):
        v = a.get(k)
        if isinstance(v, list) and v:
            out = {}
            for i, m in enumerate(v):
                c = _contribution(m)
                if c is not None:
                    out["seg%d" % i] = c
            if out:
                return out
    return {}


def _contribution(m):
    """一条"贡献"读数：数字直接收；dict 取 net/total_return/pnl/sharpe 里第一个有的。"""
    if isinstance(m, bool):
        return None
    if isinstance(m, (int, float)):
        return float(m)
    if isinstance(m, dict):
        for k in ("net_total_return", "total_return", "net_return", "return", "pnl", "sharpe"):
            v = _num(m.get(k))
            if v is not None:
                return v
    return None


def _series_of(a, primary_symbol):
    """把产物里的行情统一成 `{symbol: [row, ...]}`。"""
    out = {}
    one = a.get("rows") or a.get("bars") or a.get("ohlcv") or a.get("candles")
    if isinstance(one, dict) and "rows" in one:
        one = one["rows"]
    if isinstance(one, list) and one:
        out[str(primary_symbol or a.get("symbol") or "UNKNOWN")] = _norm_rows(one)
    multi = a.get("symbols") or a.get("series")
    if isinstance(multi, dict):
        for s, v in multi.items():
            if isinstance(v, dict):
                v = v.get("rows") or v.get("bars")
            if isinstance(v, list) and v:
                out[str(s)] = _norm_rows(v)
    return {k: v for k, v in out.items() if v}


def _norm_rows(rows):
    """行归一化：只保留 OHLCV+ts，数值转 float；坏行丢弃（丢弃数会体现在 V3 缺失率里）。"""
    out = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        c = _num(r.get("close"))
        if c is None:
            continue
        o = _num(r.get("open"))
        row = {
            "ts": r.get("ts", r.get("time", r.get("timestamp"))),
            "open": o if o is not None else c,
            "close": c,
            "high": _num(r.get("high")) or max(o if o is not None else c, c),
            "low": _num(r.get("low")) or min(o if o is not None else c, c),
            "volume": _num(r.get("volume")) or 0.0,
        }
        out.append(row)
    return out


def _signal_code_of(a):
    """产物自带的信号源码：`plugin_code` 字符串 / `plugin_path` 路径（**只读**读入）。"""
    code = a.get("plugin_code") or a.get("signal_code")
    if isinstance(code, str) and code.strip():
        return code, "plugin_code"
    p = a.get("plugin_path")
    if isinstance(p, str) and p:
        path = p
        if not os.path.isabs(path):
            path = os.path.join(AGENT_DIR, path)
        try:
            with open(path, encoding="utf-8") as f:
                return f.read(), path
        except OSError as e:
            return None, "plugin_path 读取失败: %s" % e
    return None, None


def _num(v):
    """宽松数值：bool 不算数（True 不是 1），字符串数字可接受，其余 None。"""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        f = float(v)
        return f if math.isfinite(f) else None
    if isinstance(v, str):
        try:
            f = float(v.strip())
        except (TypeError, ValueError):
            return None
        return f if math.isfinite(f) else None
    return None


# ===========================================================================
# 行情取数（只读）
# ===========================================================================
def _load_bars(data_dir, symbol, tf):
    """从 data_dir 只读取行情。返回 (rows|None, 说明)。

    候选路径按项目实际布局（`data/crypto_perp/{tf}/{symbol}.csv`、
    `data/stocks/{tf}/{symbol}.csv`）优先，其余为兼容变体。
    """
    if not data_dir or not symbol or not tf:
        return None, "缺 data_dir/symbol/tf"
    cands = [
        os.path.join(data_dir, "crypto_perp", tf, symbol + ".csv"),
        os.path.join(data_dir, "stocks", tf, symbol + ".csv"),
        os.path.join(data_dir, tf, symbol + ".csv"),
        os.path.join(data_dir, "%s_%s.csv" % (symbol, tf)),
        os.path.join(data_dir, "crypto_perp", tf, symbol + ".json"),
        os.path.join(data_dir, "stocks", tf, symbol + ".json"),
    ]
    for p in cands:
        if not os.path.isfile(p):
            continue
        try:
            if p.endswith(".json"):
                with open(p, encoding="utf-8") as f:
                    obj = json.load(f)
                raw = obj.get("rows") if isinstance(obj, dict) else obj
                rows = _norm_rows(raw or [])
            else:
                with open(p, encoding="utf-8", newline="") as f:
                    rows = _norm_rows(list(csv.DictReader(f)))
        except (OSError, ValueError) as e:
            return None, "%s 解析失败: %s" % (p, e)
        if rows:
            return rows, p
        return None, "%s 为空" % p
    return None, "未找到 %s %s 的行情文件（找过 %d 个路径）" % (symbol, tf, len(cands))


def _project_cost_source_check():
    """核对 `config.py` 里的成本常数是否仍等于本模块的口径（**只读文本，不 import**）。

    为什么不用 import：本模块的独立性要求不依赖被测仓库的任何模块；但成本口径一旦
    漂移，本模块的 V2 就在用旧尺子量新世界 —— 所以留一个"看得见的不一致"。
    这个核对**只进证据，不参与判定**（读不到就如实写读不到，不掩盖）。
    """
    p = os.path.join(AGENT_DIR, "config.py")
    try:
        with open(p, encoding="utf-8", errors="ignore") as f:
            src = f.read()
    except OSError as e:
        return {"checked": False, "why": "config.py 读取失败: %s" % e}
    hits = {}
    for name, pat in (
        ("FEE_BPS", r"^FEE_BPS\s*=\s*([-\d.eE+]+)"),
        ("COST_STRESS_MULT", r"^COST_STRESS_MULT\s*=\s*([-\d.eE+]+)"),
        ("SLIP_STRESS_BPS", r"^SLIP_STRESS_BPS\s*=\s*([-\d.eE+]+)"),
    ):
        m = re.search(pat, src, re.M)
        hits[name] = _num(m.group(1)) if m else None
    fee, mult, slip = hits["FEE_BPS"], hits["COST_STRESS_MULT"], hits["SLIP_STRESS_BPS"]
    if fee is None or mult is None or slip is None:
        return {"checked": False, "why": "config.py 中未解析出全部成本常数", "parsed": hits}
    stress = fee * mult + slip
    return {
        "checked": True,
        "parsed": hits,
        "config_stress_bps": round(stress, 6),
        "matches_base": abs(fee - FEE_BPS_BASE) < 1e-9,
        "matches_stress": abs(stress - FEE_BPS_STRESS) < 1e-9,
    }


# ===========================================================================
# 独立撮合器（**不 import backtest_lib**）
# ===========================================================================
def _run(rows, sig, cost_bps_per_edge):
    """独立撮合：`sig[i]` 在 close[i] 观测 → 持有到 close[i+1]，按换手计成本。

    语义声明（与项目口径对齐，但实现独立）：
    - 收益：`pos[i-1] * (close[i]/close[i-1] - 1)`，`pos` 由 `sig[i-1]` 决定；
    - 成本：`|pos[i-1] - pos[i-2]| * cost_bps/1e4`（**每边**，换手 1 个边收一次）；
    - 全窗口复利累计，**不剔除预热段**（空仓段收益恰为 0，不影响总收益符号；
      这样 V2 的符号判据不受"预热段怎么切"这种人为选择影响）。

    **不四舍五入**：V4 要逐位比较，舍入会把真实的末位差异抹掉（等于自己把判据弄瞎）。
    """
    n = min(len(rows), len(sig))
    if n < 2:
        return {"n_bars": n, "total_return": None, "sharpe": None, "trades": 0,
                "max_drawdown": None, "reason": "行数不足"}
    closes = [float(rows[i]["close"]) for i in range(n)]
    cost = float(cost_bps_per_edge) / 10000.0
    rets = []
    eq = [1.0]
    trades = 0
    pos_prev = 0.0
    for i in range(1, n):
        pos = 1.0 if float(sig[i - 1]) else 0.0
        turn = abs(pos - pos_prev)
        if turn > 0:
            trades += 1
        prev_c = closes[i - 1]
        gross = pos * (closes[i] / prev_c - 1.0) if prev_c else 0.0
        r = gross - turn * cost
        rets.append(r)
        eq.append(eq[-1] * (1.0 + r))
        pos_prev = pos
    total = eq[-1] - 1.0
    peak = eq[0]
    mdd = 0.0
    for v in eq:
        if v > peak:
            peak = v
        dd = 1.0 - (v / peak) if peak else 0.0
        if dd > mdd:
            mdd = dd
    return {
        "n_bars": n,
        "total_return": total,
        "sharpe": _sharpe(rets, rows, n),
        "trades": trades,
        "max_drawdown": mdd,
    }


def _sharpe(rets, rows, n):
    """收益序列年化 Sharpe。样本不足或方差为 0 ⇒ None / 0.0（**不造 +inf**）。"""
    if len(rets) < MIN_RETS:
        return None
    mean = math.fsum(rets) / len(rets)
    var = math.fsum((r - mean) ** 2 for r in rets) / (len(rets) - 1)
    if var <= 0:
        return 0.0
    ppy = _ppy(rows[:n])
    return mean / math.sqrt(var) * math.sqrt(ppy)


def _ppy(rows):
    """年化因子：由时间戳**中位差分**现算；推不出才回退日频。"""
    d = _steps(rows)
    if d:
        steps = sorted(v for v in d if v > 0)
        if steps:
            step = steps[len(steps) // 2]
            return 365.25 * 86400.0 / step
    return 365.25  # 连时间戳都没有 ⇒ 按日频；调用方在证据里说明


def _steps(rows):
    ts = [_ts(r) for r in rows]
    if any(t is None for t in ts):
        return None
    return [b - a for a, b in zip(ts, ts[1:])]


def _ts(row):
    """时间戳 → epoch 秒。支持 epoch 秒/毫秒与 ISO 串（无时区按 UTC）。"""
    v = row.get("ts") if isinstance(row, dict) else None
    if v is None:
        return None
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        f = float(v)
        if not math.isfinite(f):
            return None
        return f / 1000.0 if f > 1e11 else f
    if isinstance(v, str):
        s = v.strip()
        if not s:
            return None
        try:
            f = float(s)
            return f / 1000.0 if f > 1e11 else f
        except ValueError:
            pass
        return _iso_to_epoch(s)
    return None


def _iso_to_epoch(s):
    """ISO8601 → epoch 秒（不引 datetime：本模块的依赖面刻意保持最小）。"""
    m = re.match(
        r"^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d{1,6}))?)?)?"
        r"(Z|[+-]\d{2}:?\d{2})?$",
        s,
    )
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    hh = int(m.group(4) or 0)
    mm = int(m.group(5) or 0)
    ss = int(m.group(6) or 0)
    frac = float("0." + m.group(7)) if m.group(7) else 0.0
    days = _days_from_civil(y, mo, d)
    epoch = days * 86400 + hh * 3600 + mm * 60 + ss + frac
    off = m.group(8)
    if off and off != "Z":
        sign = 1 if off[0] == "+" else -1
        body = off[1:].replace(":", "")
        epoch -= sign * (int(body[:2]) * 3600 + int(body[2:]) * 60)
    return epoch


def _days_from_civil(y, m, d):
    """Howard Hinnant 的 days_from_civil（无 datetime 依赖，纯整数，可复现）。"""
    y -= 1 if m <= 2 else 0
    era = (y if y >= 0 else y - 399) // 400
    yoe = y - era * 400
    doy = (153 * (m + (-3 if m > 2 else 9)) + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


# ===========================================================================
# 信号发生器（独立实现；**只实现能凭 OHLCV 忠实复现的模板**）
# ===========================================================================
def _template_signal(name):
    n = (name or "").strip().lower()
    return {
        "sma_cross": _sig_sma_cross,
        "ema_cross": _sig_ema_cross,
        "momentum": _sig_momentum,
        "bollinger_breakout": _sig_bollinger,
        "rsi_reversion": _sig_rsi,
        "donchian_breakout": _sig_donchian,
    }.get(n)


def _closes(rows):
    return [float(r["close"]) for r in rows]


def _p_int(p, names, dflt):
    for k in names:
        v = _num((p or {}).get(k))
        if v is not None:
            return int(v)
    return dflt


def _p_float(p, names, dflt):
    for k in names:
        v = _num((p or {}).get(k))
        if v is not None:
            return float(v)
    return dflt


def _sig_sma_cross(rows, p):
    fast = _p_int(p, ("fast", "fast_n", "short"), 10)
    slow = _p_int(p, ("slow", "slow_n", "long"), 30)
    if fast < 1 or slow <= fast:
        raise ValueError("sma_cross 参数非法 fast=%s slow=%s" % (fast, slow))
    c = _closes(rows)
    n = len(c)
    out = [0.0] * n
    sf = ss = 0.0
    for i in range(n):
        sf += c[i]
        ss += c[i]
        if i >= fast:
            sf -= c[i - fast]
        if i >= slow:
            ss -= c[i - slow]
        if i + 1 >= slow:
            out[i] = 1.0 if (sf / fast) > (ss / slow) else 0.0
    return out


def _sig_ema_cross(rows, p):
    fast = _p_int(p, ("fast", "fast_n", "short"), 12)
    slow = _p_int(p, ("slow", "slow_n", "long"), 26)
    if fast < 1 or slow <= fast:
        raise ValueError("ema_cross 参数非法 fast=%s slow=%s" % (fast, slow))
    c = _closes(rows)
    n = len(c)
    out = [0.0] * n
    kf, ks = 2.0 / (fast + 1.0), 2.0 / (slow + 1.0)
    ef = es = None
    for i in range(n):
        ef = c[i] if ef is None else ef + kf * (c[i] - ef)
        es = c[i] if es is None else es + ks * (c[i] - es)
        if i + 1 >= slow:
            out[i] = 1.0 if ef > es else 0.0
    return out


def _sig_momentum(rows, p):
    k = _p_int(p, ("lookback", "n", "period", "momentum"), 10)
    if k < 1:
        raise ValueError("momentum 参数非法 lookback=%s" % k)
    c = _closes(rows)
    n = len(c)
    out = [0.0] * n
    for i in range(k, n):
        out[i] = 1.0 if c[i] > c[i - k] else 0.0
    return out


def _sig_bollinger(rows, p):
    nn = _p_int(p, ("n", "period", "lookback"), 20)
    kk = _p_float(p, ("k", "std", "num_std"), 2.0)
    if nn < 2:
        raise ValueError("bollinger_breakout 参数非法 n=%s" % nn)
    c = _closes(rows)
    n = len(c)
    out = [0.0] * n
    for i in range(nn - 1, n):
        win = c[i - nn + 1:i + 1]
        m = math.fsum(win) / nn
        var = math.fsum((x - m) ** 2 for x in win) / nn
        sd = math.sqrt(var)
        out[i] = 1.0 if c[i] > m + kk * sd else 0.0
    return out


def _sig_rsi(rows, p):
    """Wilder 平滑 RSI；`rsi < oversold` 持多，回到 `exit` 之上离场（因果，仅用过去）。"""
    nn = _p_int(p, ("n", "period", "rsi_n"), 14)
    lo = _p_float(p, ("oversold", "lo", "low"), 30.0)
    hi = _p_float(p, ("exit", "overbought", "hi", "high"), 55.0)
    if nn < 2:
        raise ValueError("rsi_reversion 参数非法 n=%s" % nn)
    c = _closes(rows)
    n = len(c)
    out = [0.0] * n
    gain = loss = 0.0
    rsi = None
    pos = 0.0
    for i in range(1, n):
        ch = c[i] - c[i - 1]
        g = ch if ch > 0 else 0.0
        l = -ch if ch < 0 else 0.0
        if i <= nn:
            gain += g / nn
            loss += l / nn
        else:
            gain = (gain * (nn - 1) + g) / nn
            loss = (loss * (nn - 1) + l) / nn
        if i >= nn:
            rsi = 100.0 if loss == 0 else 100.0 - 100.0 / (1.0 + gain / loss)
            if pos == 0.0 and rsi < lo:
                pos = 1.0
            elif pos == 1.0 and rsi > hi:
                pos = 0.0
            out[i] = pos
    return out


def _sig_donchian(rows, p):
    nn = _p_int(p, ("n", "period", "lookback"), 20)
    if nn < 2:
        raise ValueError("donchian_breakout 参数非法 n=%s" % nn)
    c = _closes(rows)
    n = len(c)
    out = [0.0] * n
    pos = 0.0
    for i in range(nn, n):
        hi = max(c[i - nn:i])      # **不含当前 bar**：突破定义用前 nn 根
        pos = 1.0 if c[i] > hi else pos
        out[i] = pos
    return out


#: 插件沙箱允许的内建名（**只读信任边界**：产物代码拿不到 open/import/eval，
#: 因此「执行产物信号」这件事不会破只读约束，也不会顺带改被测对象）
_ALLOWED_BUILTINS = {
    "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict,
    "enumerate": enumerate, "float": float, "int": int, "len": len,
    "list": list, "max": max, "min": min, "range": range, "round": round,
    "sorted": sorted, "sum": sum, "tuple": tuple, "zip": zip,
}


def _compile_plugin(src):
    """把产物自带的信号源码编译成 `signal(rows, params) -> list`。

    V1 的扰动法**必须**跑产物自己的逻辑，否则测的是我们的实现（自证，零信息量）。
    因此这里允许 exec，但把内建名裁到只读白名单：无 open / import / exec / __import__。
    """
    ns = {"__builtins__": dict(_ALLOWED_BUILTINS), "__name__": "artifact_plugin"}
    exec(compile(src, "<artifact-plugin>", "exec"), ns)      # noqa: S102 - 显式信任边界
    fn = ns.get("signal")
    if not callable(fn):
        raise ValueError("未定义 signal(rows, params)")
    return fn


def _call_signal(fn, rows, params):
    """调信号函数（模板与插件同一签名 `fn(rows, params)`）并校验形状。

    返回 `(list|None, 原因)`。所有失败都**不吞**：原因原样进证据
    （本项目最大的隐性缺陷来源就是静默降级：看起来跑通了，其实返回了空/常量）。

    兼容单参插件（`signal(rows)`）：只在双参调用抛 TypeError 时退一次，
    两次都失败则把**两次**的原因一起报出来，不做归因猜测。
    """
    try:
        out = fn(rows, params or {})
    except TypeError as e2:
        try:
            out = fn(rows)
        except Exception as e1:                 # noqa: BLE001 - 原因要原样上报
            return None, "信号函数抛错（双参: %s: %s / 单参: %s: %s）" % (
                type(e2).__name__, e2, type(e1).__name__, e1)
    except Exception as e:                      # noqa: BLE001 - 原因要原样上报
        return None, "信号函数抛错（%s: %s）" % (type(e).__name__, e)
    if out is None:
        return None, "信号函数返回 None"
    try:
        vals = [float(x) for x in out]
    except (TypeError, ValueError) as e:
        return None, "信号值不可转 float（%s）" % e
    if len(vals) != len(rows):
        return None, "信号长度 %d ≠ 行情长度 %d" % (len(vals), len(rows))
    return vals, None


# ===========================================================================
# V1 前视检测（扰动法）
# ===========================================================================
def _v1_lookahead(ctx):
    """V1：把"信号窗口之后"的行情换成另一种排序，重算信号。

    **做法（扰动法）**：
    1. 取 5 个切点 `cut = floor(n*f)`，`f ∈ {0.25,0.40,0.55,0.70,0.85}`：
       `[0, cut]` 当"过去"，`(cut, n)` 当"未来"；
    2. 对每个切点做 4 种扰动，只动未来段的**价格路径**（倒序 / 按收盘升序 /
       ±60% 极端锯齿的两个相位），但**把原时间戳按序贴回去** —— 时间戳仍单调，
       避免"插件看到时间倒灌就返回全零"造成的**假阳性**；
    3. 再加一条 `truncate` arm：直接把未来段砍掉重算（抓"带边界守卫的越界读取"：
       序列一截断，它要么抛错、要么退化成 0，与完整序列的结果不同）；
    4. 全部用**产物自己的信号函数**重算，比较 `sig[:cut+1]` 是否**逐位相同**：
       只要有一根不同 ⇒ 该 bar 读了未来 ⇒ FAIL；
    5. 每次比对同时把"过去段"的收益各算一遍（这是任务要求的"重算收益"）：
       信号一致则两者逐位相同；不一致则收益必然发散，一并写进证据。

    为什么这里能真 FAIL：因果信号在 `i <= cut` 只依赖 `rows[0..i]`，
    未来段怎么排都不影响它 —— 所以"变了"就是**读未来的直接证据**，不是统计推断。
    判据是**逐位相等**：没有容差、没有置信度、没有阈值。

    为什么要 5 个切点 × 4 种扰动：**单切点会漏，单相位也会漏**。1 步前视只污染切点
    **那一根**信号，而那一根完全可能恰好同号 —— 本项目实测踩过两次：`rows[i+1]`
    前视插件在单切点（cut=0.7）下被判 **PASS**；改成 5 切点后，在上升趋势夹具上
    单相位锯齿**仍然 0 命中**（原始判读与扰动后同号）。故补上 `zigzag_down` 相位：
    两个相位把该 bar 的判读强制成一个上一个下，**必有一侧与原判读相反**。
    现为 5 切点 × 4 扰动 + 5 次截断 = 25 个独立检查，任一命中即 FAIL。
    这是把"判据灵敏度"补上，**不是**放宽或收紧阈值（判据仍是逐位相等）。

    **为什么模板 spec 会报 UNKNOWN**：spec 里没有代码，本模块只能用**自己的**
    因果实现复算（`independent:*`）—— 那永远 PASS，是自证，零信息量。
    自证不能当 PASS（铁律：UNKNOWN ≠ PASS，而"结构上不可能 FAIL 的 PASS"更糟）。
    所以模板 spec 的 V1 一律 UNKNOWN，并把原因写清楚。这是刻意的取舍：
    **要拿到 V1 的 PASS，产物必须自带可执行信号（`plugin_code` / `plugin_path`）。**
    """
    base = {"discriminating": False}
    fn, sig_name, why = ctx.signal_fn()
    if fn is None:
        return _dim(UNKNOWN, "无法取得产物自己的信号逻辑：%s" % why, dict(base, arm="none"))

    rows = ctx.rows
    if not rows or len(rows) < 40:
        return _dim(UNKNOWN, "行情行数不足（%d），扰动法需要可切分的序列" % len(rows or []),
                    dict(base, arm="none"))

    sig, why = _call_signal(fn, rows, ctx.params)
    if sig is None:
        return _dim(UNKNOWN, "信号不可用：%s" % why, dict(base, arm="none"))

    # --- 确定性预检：信号函数自己两次跑不一致 ⇒ 扰动法的差异无法归因，只能 UNKNOWN ---
    sig2, _ = _call_signal(fn, rows, ctx.params)
    if sig2 is None or sig2 != sig:
        return _dim(UNKNOWN,
                    "信号函数对同一输入两次运行结果不同 ⇒ 扰动法差异不可归因（同时是 V4 的证据）",
                    dict(base, arm="nondeterministic"))

    # 模板 spec：只复核了我们自己的实现，无判别力 ⇒ UNKNOWN（不得报 PASS）
    if sig_name != "artifact_plugin":
        return _dim(
            UNKNOWN,
            "产物未自带可执行信号（仅有 template=%r）；扰动只能复核本模块的独立实现，"
            "结构上不可能 FAIL ⇒ 无判别力，按 UNKNOWN 报（不是 PASS）"
            % str((ctx.spec or {}).get("template")),
            dict(base, arm="self_reimplementation_only", signal=sig_name),
        )

    n = len(rows)
    cuts = sorted({int(math.floor(n * f)) for f in PERTURB_CUT_FRACS})
    cuts = [c for c in cuts if (c + 1) >= 10 and (n - (c + 1)) >= 5]
    if not cuts:
        return _dim(UNKNOWN, "序列太短，切不出可用的切点（n=%d）" % n, dict(base, arm="none"))

    checks = []
    for cut in cuts:
        head = cut + 1
        head_sig = sig[:head]
        pnl_orig = _run(rows[:head], head_sig, FEE_BPS_BASE).get("total_return")
        # --- arm "truncate"：直接砍掉未来段再算一遍（抓"看未来"的另一种写法：
        #     有边界守卫的越界读取，在序列被截断后会退化成 0/N）---
        tsig, terr = _call_signal(fn, rows[:head], ctx.params)
        t_mis = None
        t_first = None
        if tsig is not None:
            tdiffs = [i for i in range(head) if float(tsig[i]) != float(head_sig[i])]
            t_mis = len(tdiffs)
            t_first = tdiffs[0] if tdiffs else None
        checks.append({"cut": cut, "mode": "truncate", "head_bars": head,
                       "mismatch_count": t_mis, "first_mismatch_idx": t_first,
                       "error": terr, "pnl_head_orig": pnl_orig})
        # --- arm 扰动：只改未来段价格路径，时间戳保持单调（防假阳性）---
        for mode in PERTURB_MODES:
            prows = _perturb(rows, cut, mode)
            psig, why2 = _call_signal(fn, prows, ctx.params)
            if psig is None:
                checks.append({"cut": cut, "mode": mode, "head_bars": head,
                               "mismatch_count": None, "error": why2})
                continue
            diffs = [i for i in range(head) if float(psig[i]) != float(head_sig[i])]
            pnl_pert = _run(rows[:head], psig[:head], FEE_BPS_BASE).get("total_return")
            checks.append({
                "cut": cut, "mode": mode, "head_bars": head,
                "mismatch_count": len(diffs),
                "first_mismatch_idx": (diffs[0] if diffs else None),
                "pnl_head_orig": pnl_orig, "pnl_head_perturbed": pnl_pert,
                "pnl_head_delta": (None if (pnl_orig is None or pnl_pert is None)
                                   else pnl_pert - pnl_orig),
                "error": None,
            })

    ran = [c for c in checks if c.get("mismatch_count") is not None]
    bad = [c for c in ran if c["mismatch_count"] > 0]
    ev = dict(base, discriminating=True, arm="perturbation+truncate",
              signal=sig_name, cuts=cuts, n_checks=len(checks), n_ran=len(ran),
              checks=checks)
    if bad:
        v = bad[0]
        pnl_txt = ""
        if v.get("pnl_head_orig") is not None and v.get("pnl_head_perturbed") is not None:
            pnl_txt = "，过去段收益 %.6f→%.6f" % (v["pnl_head_orig"], v["pnl_head_perturbed"])
        return _dim(
            FAIL,
            "改变/截断切点之后的未来行情后，切点之前的信号发生变化"
            "（cut=%d/%d mode=%s：%d 根不同，首个 idx=%s%s）⇒ 该信号读了未来 bar"
            % (v["cut"], n, v["mode"], v["mismatch_count"],
               v.get("first_mismatch_idx"), pnl_txt),
            ev,
        )
    if not ran:
        return _dim(UNKNOWN, "全部 %d 个检查都未能执行：%s"
                    % (len(checks), checks[0].get("error") if checks else "无"),
                    dict(ev, discriminating=False))
    return _dim(PASS,
                "%d 个切点 × %d 种扰动 + 截断共 %d 个检查下，切点之前的信号全逐位相同（因果）"
                % (len(cuts), len(PERTURB_MODES), len(ran)), ev)


def _perturb(rows, cut, mode):
    """只改未来段的价格路径，**保留时间戳单调性**（防假阳性，见 V1 docstring）。

    四种变体（都是确定性变换，不用 random —— 本模块必须自己可复现）：
    - `reverse`：未来段倒序（相邻关系全变）；
    - `sort_by_close`：未来段按收盘价升序（趋势结构全毁）；
    - `zigzag_up` / `zigzag_down`：未来段改成以"过去段末根收盘"为基准的 ±60% 锯齿，
      **两个相位**（首根先上 / 首根先下）。两个相位合起来保证：任何"看下一根（或
      更深几根）再决定这一根"的前视，必有一个相位把该 bar 的判读翻过来
      ⇒ 命中是确定性的，不靠巧合。
    """
    head = [dict(r) for r in rows[:cut + 1]]
    tail = [dict(r) for r in rows[cut + 1:]]
    if not tail:
        return head
    ts = [r.get("ts") for r in tail]
    if mode == "reverse":
        ordered = [dict(r) for r in reversed(tail)]
        for r, t in zip(ordered, ts):
            r["ts"] = t
        return head + ordered
    if mode == "sort_by_close":
        ordered = [dict(r) for r in sorted(tail, key=lambda r: float(r["close"]))]
        for r, t in zip(ordered, ts):
            r["ts"] = t
        return head + ordered
    if mode in ("zigzag_up", "zigzag_down"):
        base_px = float(head[-1]["close"]) if head else float(tail[0]["close"])
        up_first = (mode == "zigzag_up")
        out = []
        prev = base_px
        for j, r in enumerate(tail):
            high = (j % 2 == 0) == up_first
            c = base_px * (1.6 if high else 0.6)
            out.append({"ts": r.get("ts"), "open": prev, "close": c,
                        "high": max(prev, c), "low": min(prev, c),
                        "volume": r.get("volume", 0.0)})
            prev = c
        return head + out
    return head + [dict(r) for r in tail]


# ===========================================================================
# V2 成本真实性
# ===========================================================================
def _v2_cost(ctx):
    """V2：项目口径（1.6 bps/边）与压力口径（9.0 bps/边）各算一次，**符号翻转 ⇒ FAIL**。

    判据只看**总收益的符号**，不看 Sharpe 大小、不看阈值高低 —— 因为问的问题是
    「这个结论是不是靠"低成本"这个不可交付的前提撑着的」，那是**符号问题**，
    不是"Sharpe 够不够大"的问题（后者就是 DSR 的病）。

    三道 arm，按"证据强度"排：
    1. **零成本声明**（直接证据）：`fee_bps<=0` / `cost_model in {none,gross,zero}` /
       `gross_total_return == total_return` 且 `trades>0` ⇒ FAIL；
    2. **独立复算**：用 spec/插件重算两个口径 ⇒ 比较符号；
    3. **产物自报压力结果**：`stress_sharpe` / `stress_total_return` 存在 ⇒ 比较符号；
    4. 都没有 ⇒ UNKNOWN（**不是 PASS**）。
    """
    # ---- arm 1：零成本声明（这是 FAIL 的直接证据，优先于任何重算）----
    zero_why = None
    if ctx.declared_fee_bps is not None and ctx.declared_fee_bps <= 0:
        zero_why = "产物声明 fee_bps=%s（未扣费）" % ctx.declared_fee_bps
    elif ctx.cost_model in ("none", "gross", "zero", "no_cost", "unadjusted"):
        zero_why = "产物声明 cost_model=%r（未扣费口径）" % ctx.cost_model
    elif (ctx.gross_return is not None and ctx.metrics
          and _num((ctx.metrics or {}).get("total_return")) is not None
          and _num(ctx.metrics.get("total_return")) == ctx.gross_return
          and (_num((ctx.metrics or {}).get("trades")) or 0) > 0):
        zero_why = ("产物毛利与净利完全相同（%s）且 trades>0 ⇒ 成本未落地"
                    % ctx.gross_return)
    if zero_why:
        return _dim(FAIL, "结论建立在零成本假设上：%s ⇒ 不可交付" % zero_why,
                    {"arm": "zero_cost_declared", "declared_fee_bps": ctx.declared_fee_bps,
                     "cost_model": ctx.cost_model, "discriminating": True})

    # ---- arm 2：独立复算两个口径 ----
    fn, sig_name, why2 = ctx.signal_fn()
    replay = None
    if fn is not None and ctx.rows and len(ctx.rows) >= (MIN_RETS + 2):
        sig, why = _call_signal(fn, ctx.rows, ctx.params)
        if sig is not None:
            base = _run(ctx.rows, sig, FEE_BPS_BASE)
            stress = _run(ctx.rows, sig, FEE_BPS_STRESS)
            if base.get("trades", 0) > 0:
                replay = {"base": base, "stress": stress, "signal": sig_name}
    if replay:
        b, s = replay["base"], replay["stress"]
        bt, st = b.get("total_return"), s.get("total_return")
        if bt is None or st is None:
            return _dim(UNKNOWN, "复算未产出总收益", {"arm": "replay", "replay": replay})
        ev = {"arm": "replay", "basis": "independent_reimplementation",
              "symbol": ctx.primary, "base_bps": FEE_BPS_BASE,
              "stress_bps": FEE_BPS_STRESS,
              "base_total_return": bt, "stress_total_return": st,
              "base_sharpe": b.get("sharpe"), "stress_sharpe": s.get("sharpe"),
              "trades": b.get("trades"), "signal": replay["signal"],
              "discriminating": True}
        if bt > 0.0 and st <= 0.0:
            return _dim(FAIL,
                        "总收益在成本口径上符号翻转：%.6f（1.6bps）→ %.6f（9.0bps）"
                        " ⇒ 依赖低成本假设" % (bt, st), ev)
        if bt > 0.0:
            return _dim(PASS, "两个成本口径下总收益同号（%.6f → %.6f）" % (bt, st), ev)
        return _dim(PASS,
                    "项目口径下总收益已非正（%.6f）⇒ 不依赖低成本假设" % bt, ev)

    # ---- arm 3：产物自报的压力口径 ----
    sd = ctx.stress_declared or {}
    m = ctx.metrics or {}
    if sd.get("total_return") is not None or sd.get("sharpe") is not None:
        b = _num(m.get("total_return"))
        s = sd.get("total_return")
        if b is not None and s is not None:
            ev = {"arm": "declared_stress", "base_total_return": b,
                  "stress_total_return": s, "discriminating": True}
            if b > 0.0 and s <= 0.0:
                return _dim(FAIL, "自报压力口径下总收益翻转：%.6f → %.6f" % (b, s), ev)
            return _dim(PASS, "自报压力口径下总收益同号（%.6f → %.6f）" % (b, s), ev)
        bs, ss = _num(m.get("sharpe")), sd.get("sharpe")
        if bs is not None and ss is not None:
            ev = {"arm": "declared_stress", "base_sharpe": bs, "stress_sharpe": ss,
                  "discriminating": True}
            if bs > 0.0 and ss <= 0.0:
                return _dim(FAIL, "自报压力口径下 Sharpe 翻转：%.4f → %.4f" % (bs, ss), ev)
            return _dim(PASS, "自报压力口径下 Sharpe 同号（%.4f → %.4f）" % (bs, ss), ev)

    # ---- arm 4：什么都没有 ⇒ UNKNOWN ----
    why = why2
    if fn is not None and replay is None:
        why = "复算窗口内没有仓位变化（trades=0）⇒ 无法判成本敏感性"
    if ctx.rows and fn is None:
        why = "既不能复算（%s）也没有自报压力口径" % why
    return _dim(UNKNOWN,
                "拿不到成本口径证据：%s ⇒ 不判（不是通过）" % why,
                {"arm": "none", "discriminating": False,
                 "declared_fee_bps": ctx.declared_fee_bps,
                 "stress_declared": sd})


# ===========================================================================
# V3 数据完整度
# ===========================================================================
def _v3_completeness(ctx):
    """V3：回测窗口内的缺失率 > 2% 或存在 ≥24h 连续缺口 ⇒ FAIL。

    「缺失」的口径（写死，不按心情改）：
    - 步长 `step` = 相邻时间戳差分的**中位数**（不引 config、不按 tf 猜）；
    - 应有 bar 数 = `floor((t_last - t_first)/step) + 1`（按真实跨度算）；
    - 缺失率 = `(应有 - 实有)/应有`（先去重同 ts 的重复行，重复数单列，不算缺失）；
    - 缺口 = `相邻差 - step`，**最大缺口 ≥ 24h ⇒ FAIL**（1d 周期上"掉一整天"
      就是 86400s 缺口，正是任务书要抓的形态）。

    **股票不套这条**：股票有周末/节假日，固定 step 的缺失率与 24h 缺口都不成立
    ⇒ 非 `*USDT` 标的直接 UNKNOWN（并写明原因），**不许把日历缺口当数据缺失**。
    """
    if not ctx.series:
        return _dim(UNKNOWN, "没有行情数据（产物未内嵌 rows，data_dir 也取不到）",
                    {"arm": "none"})
    per = {}
    for sym in sorted(ctx.series):
        rows = ctx.series[sym]
        if not _is_crypto(sym):
            per[sym] = {"status": UNKNOWN,
                        "why": "非 USDT 标的：交易日历缺口不可用固定 step 判"}
            continue
        per[sym] = _completeness_one(rows, ctx.tf, sym)
    sts = [v.get("status") for v in per.values()]
    ev = {"arm": "timestamps", "per_symbol": per,
          "discriminating": any(s in (PASS, FAIL) for s in sts)}
    if FAIL in sts:
        s = next(k for k in per if per[k].get("status") == FAIL)
        v = per[s]
        return _dim(FAIL, "%s：%s" % (s, v.get("why")), ev)
    if all(s == UNKNOWN for s in sts):
        return _dim(UNKNOWN, "所有标的都无法判完整度：%s"
                    % "；".join("%s=%s" % (k, per[k].get("why")) for k in per),
                    ev)
    if UNKNOWN in sts:
        ok = [k for k in per if per[k].get("status") == PASS]
        return _dim(UNKNOWN,
                    "部分标的不可判（%s），已判的 %d 个通过 ⇒ 整体不判"
                    % ("、".join(k for k in per if per[k].get("status") == UNKNOWN), len(ok)),
                    ev)
    return _dim(PASS, "全部 %d 个标的：缺失率 ≤ %.1f%% 且无 ≥24h 缺口"
                % (len(per), MISSING_RATE_MAX * 100), ev)


def _completeness_one(rows, tf, sym):
    if len(rows) < 3:
        return {"status": UNKNOWN, "why": "行数不足（%d）" % len(rows)}
    steps = _steps(rows)
    if steps is None:
        return {"status": UNKNOWN, "why": "缺时间戳（ts），无法算缺失率"}
    pos = sorted(v for v in steps if v > 0)
    if not pos:
        return {"status": UNKNOWN, "why": "时间戳无有效步长"}
    step = pos[len(pos) // 2]
    ts = [_ts(r) for r in rows]
    span = ts[-1] - ts[0]
    expected = int(round(span / step)) + 1 if step else len(rows)
    uniq = len(set(ts))
    dup = len(ts) - uniq
    missing = max(0, expected - uniq)
    rate = (float(missing) / expected) if expected else 0.0
    max_gap = max(steps) - step
    base = {
        "n_rows": len(rows), "n_unique_ts": uniq, "duplicates": dup,
        "step_seconds": step, "expected_bars": expected, "missing_bars": missing,
        "missing_rate": round(rate, 6), "max_gap_seconds": max_gap,
        "tf": tf,
    }
    if rate > MISSING_RATE_MAX:
        return dict(base, status=FAIL,
                    why="缺失率 %.2f%% > %.1f%%（缺 %d/%d 根）"
                        % (rate * 100, MISSING_RATE_MAX * 100, missing, expected))
    if max_gap >= GAP_MAX_S:
        return dict(base, status=FAIL,
                    why="存在 ≥24h 连续缺口（最大 %.1fh，step=%ss）"
                        % (max_gap / 3600.0, step))
    return dict(base, status=PASS)


def _is_crypto(sym):
    s = str(sym or "").upper()
    return s.endswith("USDT")


# ===========================================================================
# V4 可复现性
# ===========================================================================
def _v4_reproducibility(ctx):
    """V4：同一输入跑两次，关键指标是否**逐位相同**。不同 ⇒ FAIL。

    两条 arm：
    1. **声明式跑次**（`runs`/`repro.runs`）：取 `METRIC_KEYS` 白名单里至少一个键，
       按 `repr(float)` 逐位比较；**一个键都没命中 ⇒ UNKNOWN**（缺字段不是"一致"）；
    2. **跨进程复算**：两个子进程、**不同 `PYTHONHASHSEED`** 各跑一次
       `replay_digest`，比较 stdout **逐字节**。哈希种子不同是刻意的：
       「浮点聚合依赖 dict/set 迭代序」这类真实的不可复现缺陷只在种子变化时暴露
       （否则"纯函数跑两遍一样"是同义反复，测不出任何东西）。

    两条都没有 ⇒ UNKNOWN。
    """
    runs = ctx.runs
    if len(runs) >= 2:
        canon = [_canon_metrics(r) for r in runs]
        if any(not c for c in canon):
            missing = [i for i, c in enumerate(canon) if not c]
            return _dim(UNKNOWN,
                        "runs 里第 %s 次缺可比较的关键指标（%s 一个都没命中）"
                        % (missing, "/".join(METRIC_KEYS)),
                        {"arm": "declared_runs", "n": len(runs),
                         "usable_keys": all(c for c in canon)})
        first = canon[0]
        diffs = []
        for i, c in enumerate(canon[1:], start=1):
            for k in sorted(set(first) | set(c)):
                if first.get(k) != c.get(k):
                    diffs.append({"key": k, "run0": first.get(k), "run%d" % i: c.get(k)})
        ev = {"arm": "declared_runs", "n": len(runs), "keys": sorted(first),
              "diffs": diffs, "discriminating": True}
        if diffs:
            return _dim(FAIL, "%d 次跑次的关键指标不是逐位相同：%s"
                        % (len(runs), json.dumps(diffs[:3], ensure_ascii=False)), ev)
        return _dim(PASS, "%d 次跑次的 %d 个关键指标逐位相同"
                    % (len(runs), len(first)), ev)

    digest, how = _subprocess_digest_pair(ctx)
    if digest is None:
        return _dim(UNKNOWN,
                    "既没有 runs（同一输入两次的指标）也不能跨进程复算：%s" % how,
                    {"arm": "none", "discriminating": False})
    ev = dict(how, arm="subprocess", discriminating=True)
    if digest["same"]:
        return _dim(PASS, "两个进程（PYTHONHASHSEED=%s/%s）复算的指标逐字节相同"
                    % (digest["seed_a"], digest["seed_b"]), ev)
    ev["diff_hint"] = digest.get("hint")
    return _dim(FAIL, "同一产物在两个进程里复算结果不同（%s）" % digest.get("hint"), ev)


def _subprocess_digest_pair(ctx):
    """两个不同哈希种子的子进程各算一次 `replay_digest`，逐字节比较。"""
    art = ctx.artifact
    try:
        payload = json.dumps({"a": art, "d": ctx.data_dir}, sort_keys=True)
    except (TypeError, ValueError) as e:
        return None, "产物不可 JSON 序列化，无法交给子进程（%s）" % e
    try:
        out_a, err_a = _run_child(payload, "0")
        out_b, err_b = _run_child(payload, "12345")
    except Exception as e:                      # noqa: BLE001 - 原因要原样上报
        return None, "子进程不可用（%s: %s）" % (type(e).__name__, e)
    if out_a is None or out_b is None:
        return None, "子进程复算失败：%s / %s" % (err_a, err_b)
    try:
        parsed = json.loads(out_a)
    except ValueError:
        return None, "子进程输出不是 JSON：%r" % out_a[:200]
    if not parsed.get("replayable"):
        return None, "子进程报告不可复算：%s" % str(parsed.get("reason"))[:300]
    same = out_a == out_b
    hint = None
    if not same:
        hint = _first_diff_hint(out_a, out_b)
    return {"same": same, "seed_a": "0", "seed_b": "12345", "hint": hint,
            "bytes": len(out_a)}, {}


def _first_diff_hint(a, b):
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    lo = max(0, i - 60)
    return "首个差异字节 @%d：A=%r B=%r" % (i, a[lo:i + 40], b[lo:i + 40])


_CHILD_CODE = (
    "import json,sys\n"
    "sys.path.insert(0, %r)\n"
    "import independent_eval as E\n"
    "p=json.load(sys.stdin)\n"
    "print(json.dumps(E.replay_digest(p['a'], data_dir=p['d']), sort_keys=True))\n"
)


def _run_child(payload, hashseed):
    exe = sys.executable
    if not exe:
        raise OSError("sys.executable 为空")
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = str(hashseed)
    env["PYTHONPATH"] = AGENT_DIR + os.pathsep + env.get("PYTHONPATH", "")
    code = _CHILD_CODE % (AGENT_DIR,)
    p = subprocess.run(
        [exe, "-c", code],
        input=payload,
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT_S,
        env=env,
        cwd=AGENT_DIR,
    )
    if p.returncode != 0:
        return None, "exit=%d %s" % (p.returncode, (p.stderr or "").strip()[-300:])
    return (p.stdout or "").strip(), None


# ===========================================================================
# V5 分布稳定性
# ===========================================================================
def _v5_stability(ctx):
    """V5：收益是否只由 1~2 个样本（标的或时段）贡献 ⇒ FAIL（脆弱）。

    判据（任务书原文的形式化，**没有拟合阈值**）：
    - 样本 = 每个标的的贡献（`by_symbol`）或每个时段的贡献（`segments`/`folds`）；
    - 贡献读数：`net_total_return` / `total_return` / `pnl` / `sharpe` 第一个有的；
    - **总贡献 > 0 且 正贡献样本数 ≤ 2 ⇒ FAIL**（其余样本在补贴它 = 靠 1~2 个侥幸）；
    - 总贡献 ≤ 0 ⇒ 本维度 PASS（**不评 alpha**：亏钱的策略谈不上"收益集中"）；
    - 样本数 < 3 ⇒ UNKNOWN（2 个样本没有离散度可谈，不是"稳定"）。

    证据里同时给离散度（min/max/极差/正贡献占比），但**它不参与判定** ——
    离散度阈值需要一个"多大算大"的拟合数，那正是 DSR 式的病。
    """
    samples, src = None, None
    if ctx.by_symbol:
        samples, src = ctx.by_symbol, "declared_by_symbol"
    elif ctx.segments:
        samples, src = ctx.segments, "declared_segments"
    else:
        samples, src = _replay_samples(ctx)

    if not samples:
        return _dim(UNKNOWN,
                    "既无跨标的/跨时段贡献读数，也无法用行情分段复算 ⇒ 不判（不是通过）",
                    {"arm": src or "none", "discriminating": False})
    vals = {k: v for k, v in samples.items() if v is not None}
    if len(vals) < MIN_SAMPLES:
        return _dim(UNKNOWN,
                    "可用样本仅 %d 个（下限 %d）⇒ 没有离散度可谈，不判"
                    % (len(vals), MIN_SAMPLES),
                    {"arm": src, "n_samples": len(vals), "values": vals,
                     "discriminating": False})
    total = math.fsum(vals[k] for k in sorted(vals))
    pos = sorted(k for k in vals if vals[k] > 0.0)
    vals_sorted = sorted(vals.values())
    ev = {
        "arm": src,
        "n_samples": len(vals),
        "values": {k: round(vals[k], 6) for k in sorted(vals)},
        "positive_samples": pos,
        "n_positive": len(pos),
        "total_contribution": round(total, 6),
        "dispersion": {
            "min": vals_sorted[0], "max": vals_sorted[-1],
            "spread": vals_sorted[-1] - vals_sorted[0],
            "positive_share": round(float(len(pos)) / len(vals), 4),
        },
        "discriminating": True,
    }
    if total <= 0.0:
        return _dim(PASS,
                    "总贡献非正（%.6f）⇒ 无正收益可被少数样本集中；本维度不评 alpha"
                    % total, ev)
    if len(pos) <= MAX_POSITIVE_SAMPLES:
        return _dim(FAIL,
                    "总贡献为正（%.6f）但只有 %d/%d 个样本为正（%s）"
                    " ⇒ 收益集中在 ≤%d 个样本，脆弱"
                    % (total, len(pos), len(vals), "、".join(pos), MAX_POSITIVE_SAMPLES),
                    ev)
    return _dim(PASS,
                "%d/%d 个样本为正贡献，不存在 ≤%d 个样本撑起全部收益的情形"
                % (len(pos), len(vals), MAX_POSITIVE_SAMPLES), ev)


def _replay_samples(ctx):
    """没有显式分解时，用行情复算：多标的逐标的；单标的按时段切三段。"""
    fn, sig_name, why = ctx.signal_fn()
    if fn is None or not ctx.series:
        return None, None
    if len(ctx.series) >= MIN_SAMPLES:
        out = {}
        for sym in sorted(ctx.series):
            rows = ctx.series[sym]
            sig, _ = _call_signal(fn, rows, ctx.params)
            if sig is None:
                continue
            m = _run(rows, sig, FEE_BPS_BASE)
            if m.get("total_return") is not None:
                out[sym] = m["total_return"]
        return (out or None), "replay_by_symbol"
    rows = ctx.rows
    if not rows or len(rows) < 3 * MIN_RETS:
        return None, None
    out = {}
    step = len(rows) // MIN_SAMPLES
    for i in range(MIN_SAMPLES):
        seg = rows[i * step:(i + 1) * step if i < MIN_SAMPLES - 1 else len(rows)]
        if len(seg) < 2:
            continue
        sig, _ = _call_signal(fn, seg, ctx.params)
        if sig is None:
            continue
        m = _run(seg, sig, FEE_BPS_BASE)
        if m.get("total_return") is not None:
            out["seg%d" % i] = m["total_return"]
    return (out or None), "replay_by_segment"


# ===========================================================================
# 总判定与工具
# ===========================================================================
def _dim(status, reason, evidence):
    return {"status": status, "reason": reason, "evidence": evidence or {}}


def _overall(dims):
    """总判定规则（写死）：
    任一 FAIL ⇒ FAIL；全部 PASS ⇒ PASS；有 UNKNOWN 但无 FAIL ⇒ **UNKNOWN**（不是 PASS）。
    """
    sts = [d["status"] for d in dims.values()]
    if FAIL in sts:
        return FAIL
    if all(s == PASS for s in sts):
        return PASS
    return UNKNOWN


def _disp_width(s):
    """显示宽度：CJK / 全角字符占 2 列（否则中文表头会错位，读表的人第一眼就不信）。"""
    w = 0
    for ch in str(s):
        w += 2 if ("\u2e80" <= ch <= "\u9fff" or "\uff00" <= ch <= "\uffef") else 1
    return w


def _pad(s, width):
    s = str(s)
    return s + " " * max(0, width - _disp_width(s))


def format_table(result):
    """把结果渲染成一张表（CLI 用；纯函数，便于测试）。"""
    lines = []
    lines.append("=" * 78)
    lines.append("独立评估器（只读）  verdict=%s   schema=%s" % (result.get("verdict"), SCHEMA))
    lines.append("=" * 78)
    lines.append(_pad("维度", 22) + _pad("判定", 10) + "理由")
    lines.append("-" * 78)
    for k in ("V1_lookahead", "V2_cost", "V3_completeness",
              "V4_reproducibility", "V5_stability"):
        d = (result.get("dimensions") or {}).get(k) or {}
        lines.append(_pad(k, 22) + _pad(d.get("status"), 10) + str(d.get("reason")))
    if result.get("fail_reasons"):
        lines.append("-" * 78)
        lines.append("FAIL 汇总：")
        for r in result["fail_reasons"]:
            lines.append("  · " + r)
    if result.get("unknown_reasons"):
        lines.append("-" * 78)
        lines.append("UNKNOWN 汇总（**不等于通过**）：")
        for r in result["unknown_reasons"]:
            lines.append("  · " + r)
    return "\n".join(lines)
