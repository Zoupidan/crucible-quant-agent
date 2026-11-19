# -*- coding: utf-8 -*-
"""选择面窗口契约（Window Honesty）机械锁回归防线 —— P1 治本护栏。

背景（为什么必须有这个文件）
--------------------------------------------------------------------------
P1（选择-验证集污染 / select-on-validation）是一处已修复的严重缺陷：
`agent/population.py::fitness`（搜索目标函数）历史上读取 **full 窗**字段
（profit_factor / win_rate / excess_sharpe / max_drawdown / avg_win / avg_loss）
与 **OOS 派生**字段（cost_oos_ratio、exit_review、oos_sharpe）。而 full 物理上
= IS + OOS 合并，其中 OOS 段正是终审门禁具名宣称的留出集。
⇒ 终审用来判"过拟合"的 OOS 窗口，正是搜索阶段已经优化过的窗口。

修复方式：`agent/backtest_lib.py` 以 `FIELD_WINDOW` 为单一真源导出 IS 窗字段
（`is_` 前缀），`population.fitness` 及其全部乘子改为**只读 window=="is" 字段**
（`SELECTION_READABLE_FIELDS`）。

本文件把该契约从"注释里的约定"升级为"可执行的断言"——`backtest_lib.py` 与
`population.py` 头部都声称"由 tests/test_selection_window_honesty.py 机械锁死"，
本文件即兑现该承诺。此后任何人改 `fitness` 时误用 full/OOS 字段，CI 立即失败，
P1 不会静默回归。

设计原则
--------------------------------------------------------------------------
· 纯 Python 标准库（D-006 铁律）：unittest / json / os / ast / inspect；禁 numpy/pandas。
· 只读生产代码，绝不修改生产代码、绝不 mock 掉核心路径（除非生产代码本身依赖外部 IO）。
· 断言"真实执行"：测试 2 真的调用 fitness 并比较数值，而非只做静态字符串扫描。

三组测试
--------------------------------------------------------------------------
  1. 字段真源一致性（静态契约）—— SELECTION_READABLE_FIELDS 必须恰等于
     FIELD_WINDOW 中 window=="is" 的集合，且每个成员都以 is_ 开头。
  2. fitness 只读 IS 字段（行为契约，核心）—— 把一切非 is_ 字段设成荒谬值后
     fitness 必须逐位不变；改一个 is_ 字段后 fitness 必须变化。
  3. 机械扫描（防未来泄漏）—— AST 解析 population.py 中 fitness 及其整条调用链，
     提取被 m.get(...) 读取的字段常量，断言全部落在选择面白名单内。
"""
import ast
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "trading" / "agent"
if not AGENT.exists():
    AGENT = ROOT / "agent"

sys.path.insert(0, str(AGENT))
sys.path.insert(0, str(AGENT / "nodes"))

import backtest_lib  # noqa: E402
import population  # noqa: E402

POP_PY = AGENT / "population.py"

# ---------------------------------------------------------------------------
# 白名单例外：允许出现非 is_ token 的**结构性 / 搜索引擎变量**，不含任何金融指标。
#
# 这些 key 不参与"窗口归属"——它们刻画的是候选的"长什么样"（搜索拓扑、
# 年龄、样本量护栏输入），而非"在哪个时间窗上表现如何"，因此不适用 IS/OOS 区分。
# 任何**金融指标**字段名（sharpe/win_rate/profit_factor/...）一律不得在此列。
# ---------------------------------------------------------------------------
ALLOWED_NON_IS_KEYS = frozenset({
    "novelty",   # 生态位新颖度分数（由 compute_novelty_scores 产出，与时间无关）
    "g_age",     # 代数年龄（新生态 Novelty Shield 用），时间轴是"演化轮次"不是市场窗口
    "tf",        # 时间粒度字符串（如 "1d"），是 spec 拓扑属性
    "params",    # 策略参数 dict，是 spec 拓扑属性
    # 2026-09-12 新增：`_region_novelty_keep` 需要构造 spec 以计算生态位键
    # （params.niche_key_of 需要 template/symbol/tf/params）。
    # 二者是 **spec 身份字段**，不是指标 —— 它们不含任何窗口化的表现数值，
    # 在结构上**不可能**携带 IS/full/OOS/locked 的表现信息，
    # 故不构成 select-on-validation 污染。
    # ⚠️ 注意：本白名单的语义是"非指标的搜索引擎变量"，不是"可以随便读的字段"；
    #    任何**指标类**字段混入都必须视为 P1 回归。
    "template",  # 模板名，spec 拓扑属性
    "symbol",    # 标的，spec 拓扑属性
})

# `realized_payoff` 的**参数 schema**：它是被门禁 node（challenge/evolve/optimize）
# 与搜索面（_expectancy_factor）共用的**纯函数**，字段名与窗口无关 —— 调用方决定
# 传 IS 还是 full/OOS 的数值进来。故其函数体内的裸键（payoff_ratio / avg_win /
# avg_loss / profit_factor / win_rate）是"形参名"，不是对 fitness 顶层 metrics 的读取。
#
# 但**参数名一致不等于口径安全**：真正的防线是"链内调用点必须传 is_ 派生值"，
# 由 test_realized_payoff_called_with_is_derived_dict 结构断言保证。
# 参考：agent/population.py:299（fitness 链）传 is_* 映射；
#       门禁 node 调用点传 full/OOS，属门禁而非搜索面，不在本测试范围。
_HELPER_PARAM_SCHEMA = frozenset({
    "payoff_ratio", "avg_win", "avg_loss", "profit_factor", "win_rate",
})

# `is_exit_review` 是**嵌套结构**（dict），其内部子键不是顶层窗口字段。
# agent/population.py::_exit_keep 读取的 kinds/n/sl/trail/sl_reversal_rate/
# trail_reversal_rate 属于该嵌套载荷的 schema，窗口归属由 `is_exit_review`
# 这一顶层字段本身决定（=is）。
_NESTED_PAYLOAD_KEYS = frozenset({
    "n", "kinds", "sl", "trail", "sl_reversal_rate", "trail_reversal_rate",
})

# 配置读键（来自 VALIDATE_RULE / RISK_RULE 等，不是候选指标字段）。
_CONFIG_KEYS = frozenset({
    "min_expectancy_r", "payoff_ratio_target", "mdd_retire",
})

# 锚点/常数变量名误入扫描结果的过滤（仅当接收者是函数参数 m 时才计入指标读取，
# 见 _collect_param_get_keys —— 这里作为双保险列出）。
_NON_METRIC_KEYS = ALLOWED_NON_IS_KEYS | _HELPER_PARAM_SCHEMA | \
    _NESTED_PAYLOAD_KEYS | _CONFIG_KEYS

# 明显属于"金融指标"的字段名片段 —— 用于在机械扫描里做"反向断言"：
# 即使某个字段侥幸混进白名单例外，只要它像指标名也一律拦截。
_METRIC_LIKE = re.compile(
    r"sharpe|sortino|drawdown|win_rate|profit_factor|payoff|avg_win|avg_loss|"
    r"total_return|expectancy|skew|kurtosis|r2|k_ratio|k_smooth|m_tail|"
    r"recovery|excess|degradation|regime|eq_?r2",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# 工具：解析函数源码 → 收集"被读取的字段名字符串常量"
# ---------------------------------------------------------------------------
def _string_literals(node):
    """返回 AST 子树中出现过的全部字符串字面量常量值。"""
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            out.add(n.value)
    return out


def _collect_fitness_chain_source():
    """收集 fitness 及其**全部辅助函数**的源码。

    通过静态调用图（函数体内出现的 Name 引用）从 population.fitness 出发做
    传递闭包，这样未来给 fitness 挂新乘子时，新函数会被自动纳入扫描。
    """
    src = POP_PY.read_text(encoding="utf-8")
    tree = ast.parse(src)
    module_funcs = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            module_funcs[node.name] = node

    def callees(fn_node):
        names = set()
        for n in ast.walk(fn_node):
            if isinstance(n, ast.Name):
                names.add(n.id)
        return names

    start = module_funcs.get("fitness")
    if start is None:
        raise AssertionError("population.py 中找不到 fitness 函数定义")

    seen = set()
    stack = ["fitness"]
    sources = []
    while stack:
        name = stack.pop()
        if name in seen or name not in module_funcs:
            continue
        seen.add(name)
        node = module_funcs[name]
        sources.append(ast.get_source_segment(src, node) or "")
        for callee in sorted(callees(node)):
            if callee != name:
                stack.append(callee)
    return src, module_funcs, seen, "\n".join(sources)


def _function_params(node):
    """返回函数定义的形参名集合（posonly + args + kwonly + vararg/kwarg）。"""
    a = node.args
    names = set()
    for group in (a.posonlyargs, a.args, a.kwonlyargs):
        for p in group:
            names.add(p.arg)
    if a.vararg:
        names.add(a.vararg.arg)
    if a.kwarg:
        names.add(a.kwarg.arg)
    return names


def _collect_param_get_keys(module_funcs, func_names):
    """收集**对函数自身形参**做字段读取的键名 —— 这才是真正的"指标读取"。

    只统计形如 `<param>.get("literal")` / `<param>["literal"]`，其中 `<param>`
    是该函数签名里的参数名（如 fitness(m) 的 m、realized_payoff(m) 的 m）。

    这样可自动排除：
      · `er.get("kinds")`  —— 接收者是局部变量 er（嵌套载荷），非函数形参
      · `VALIDATE_RULE.get("min_expectancy_r")` —— 接收者是模块常量
      · `d.get("x")`（遍历 dict list）—— 局部 var
    返回 {读取键: {来源函数名}}。
    """
    hits = {}
    for name in func_names:
        node = module_funcs.get(name)
        if node is None:
            continue
        # realized_payoff 的形参 m 由调用方**专门构造**（见其调用点），
        # 其内部键是参数 schema 而非候选 metrics 顶层字段；调用点的 IS 来源
        # 由 test_realized_payoff_called_with_is_derived_dict 单独断言。
        if name == "realized_payoff":
            continue
        params = _function_params(node)
        for n in ast.walk(node):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                    and n.func.attr == "get" and n.args:
                recv = n.func.value
                if isinstance(recv, ast.Name) and recv.id in params:
                    a0 = n.args[0]
                    if isinstance(a0, ast.Constant) and isinstance(a0.value, str):
                        hits.setdefault(a0.value, set()).add(name)
            elif isinstance(n, ast.Subscript) \
                    and isinstance(n.value, ast.Name) and n.value.id in params \
                    and isinstance(n.slice, ast.Constant) \
                    and isinstance(n.slice.value, str):
                hits.setdefault(n.slice.value, set()).add(name)
    return hits


def _collect_all_get_keys(module_funcs, func_names):
    """收集链内**全部**字符串键读取（含局部变量/嵌套/配置），用于 OOS 反向扫描。"""
    keys = set()
    for name in func_names:
        node = module_funcs.get(name)
        if node is None:
            continue
        for n in ast.walk(node):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and n.func.attr == "get" and n.args):
                a0 = n.args[0]
                if isinstance(a0, ast.Constant) and isinstance(a0.value, str):
                    keys.add(a0.value)
            elif (isinstance(n, ast.Subscript)
                  and isinstance(n.slice, ast.Constant)
                  and isinstance(n.slice.value, str)):
                keys.add(n.slice.value)
    return keys


def _collect_realized_payoff_calls(module_funcs, func_names):
    """收集 fitness 链内对 realized_payoff(...) 的调用，返回其第一个实参 AST 节点。

    用于断言：搜索面调用 realized_payoff 时传的是 **is_ 派生值**的临时 dict，
    而非裸 metrics 或 full/OOS 字段。
    """
    calls = []
    for name in func_names:
        node = module_funcs.get(name)
        if node is None:
            continue
        for n in ast.walk(node):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                    and n.func.id == "realized_payoff" and n.args:
                calls.append((name, n.args[0]))
    return calls


def _reported_fitness_kwargs():
    """源码扫描：fitness 调用链中直接出现的带引号字段名，用于人工可读的违规清单。"""
    _, _, func_names, chain_src = _collect_fitness_chain_source()
    return func_names, chain_src


# ---------------------------------------------------------------------------
# 合成条目：自包含、无需任何外部数据文件
# ---------------------------------------------------------------------------
def _healthy_is_metrics():
    """构造一个 IS 证据完整、各乘子均"有证据"的 metrics dict。

    字段名严格取自 backtest_lib.SELECTION_READABLE_FIELDS（真源），保证与契约同步。
    数值选取使各乘子都处于非中性区间（≠1.0），这样"改一个 is_ 字段"必然改变结果。
    """
    m = {
        "is_profit_factor": 1.8,          # core phi 项
        "is_win_rate": 0.55,              # core wr 项 + expectancy
        "is_excess_sharpe": 0.6,          # core exc 项
        "is_trades_per_year": 140.0,      # _freq_penalty
        "is_trades": 300.0,               # _sample_penalty
        "is_max_drawdown": 0.18,          # _dd_keep
        "is_payoff_ratio": 2.2,           # _payoff_keep / _expectancy_factor
        "is_avg_win": 3.0,                # _payoff_keep / _expectancy_factor
        "is_avg_loss": 1.0,               # _payoff_keep / _expectancy_factor
        "is_net_expected_payoff": 0.35,   # _expectancy_factor
        "cost_is_ratio": 0.8,             # _cost_keep
        "is_k_smooth": 1.05,              # _smooth_keep
        "is_k_regime": 1.02,              # _regime_keep
    }
    return m


def _make_entry():
    """优先用 population.entry() 构造真实形态条目；entry 不可用时退化为纯 metrics。

    返回 (metrics, entry_or_None)。entry() 依赖 config/state 等模块，若本地
    环境缺失这些依赖，测试 2 仍可对纯 metrics dict 执行 —— 因为 fitness(m)
    的入参就是 metrics，entry() 只是外层封装。
    """
    metrics = _healthy_is_metrics()
    try:
        entry = population.entry(
            {"template": "factor_combo", "symbol": "BTCUSDT", "tf": "1d",
             "params": {"x": 1}},
            dict(metrics),
        )
        return metrics, entry
    except Exception:
        return metrics, None


# ---------------------------------------------------------------------------
# 测试 1：字段真源一致性（静态契约）
# ---------------------------------------------------------------------------
class TestFieldSourceOfTruth(unittest.TestCase):
    """backtest_lib 的窗口真源必须自洽，且 IS 集合恰等于选择面可读集合。"""

    def test_constants_exist(self):
        for name in ("FIELD_WINDOW", "SELECTION_READABLE_FIELDS",
                     "IS_FIELD_NAMES", "SELECTION_FORBIDDEN_FIELDS"):
            self.assertTrue(
                hasattr(backtest_lib, name),
                f"backtest_lib 缺少契约常量 {name}（窗口真源被删除或改名）",
            )

    def test_field_window_is_is_oos_full_locked_agnostic(self):
        # 每个字段的窗口归属只能是这 5 种；出现未知值即真源被污染。
        allowed = {"is", "full", "oos", "locked", "agnostic"}
        bad = {f: w for f, w in backtest_lib.FIELD_WINDOW.items() if w not in allowed}
        self.assertEqual(bad, {}, f"FIELD_WINDOW 出现未知窗口归属: {bad}")

    def test_selection_readable_equals_is_field_names(self):
        # 二者语义必须相同（都是 window=="is" 派生）；若出现分歧说明有人手改了其一。
        self.assertEqual(
            backtest_lib.SELECTION_READABLE_FIELDS,
            backtest_lib.IS_FIELD_NAMES,
            "SELECTION_READABLE_FIELDS 与 IS_FIELD_NAMES 必须相等（同一真源派生）",
        )

    def test_selection_readable_is_exactly_is_window(self):
        expected = frozenset(
            f for f, w in backtest_lib.FIELD_WINDOW.items() if w == "is")
        self.assertEqual(
            backtest_lib.SELECTION_READABLE_FIELDS, expected,
            "SELECTION_READABLE_FIELDS 必须恰为 FIELD_WINDOW 中 window=='is' 的字段集",
        )

    def test_selection_readable_all_is_prefixed(self):
        """IS 可读字段必须以 is_ 为语义标记。

        合法命名有三族（均显式标注 IS，只是位置不同）：
          · 前缀族：is_sharpe / is_win_rate / ...
          · 基准/派生族：bh_is_sharpe、bh_is_total_return、
            cost_is_ratio（IS 口径成本比）
          · 后缀族：flips_negative_is（IS 翻负标记）
        统一判据 = "含 'is_' 子串 或 以 '_is' 结尾"。
        这既锁死"必须显式标注 IS"，又不误杀合法变体。真正的安全性由
        test_selection_readable_is_exactly_is_window（窗口归属）与测试 2/3
        的行为+机械扫描共同保证。
        """
        bad = sorted(f for f in backtest_lib.SELECTION_READABLE_FIELDS
                     if "is_" not in f and not f.endswith("_is"))
        self.assertEqual(
            bad, [],
            f"选择面可读字段必须显式标注 IS（P1 契约核心），违规: {bad}",
        )

    def test_forbidden_is_disjoint_from_readable(self):
        inter = (backtest_lib.SELECTION_READABLE_FIELDS
                 & backtest_lib.SELECTION_FORBIDDEN_FIELDS)
        self.assertEqual(inter, frozenset(),
                         f"IS 可读集与 full/oos/locked 禁读集必须互斥，交集: {inter}")

    def test_forbidden_equals_full_oos_locked(self):
        expected = frozenset(
            f for f, w in backtest_lib.FIELD_WINDOW.items()
            if w in ("full", "oos", "locked"))
        self.assertEqual(backtest_lib.SELECTION_FORBIDDEN_FIELDS, expected,
                         "SELECTION_FORBIDDEN_FIELDS 必须恰为 full/oos/locked 字段集")


# ---------------------------------------------------------------------------
# 测试 2：fitness 只读 IS 字段（行为契约 —— 核心）
# ---------------------------------------------------------------------------
class TestFitnessReadsOnlyIS(unittest.TestCase):
    """真实执行 fitness，验证非 is_ 字段对结果零影响、is_ 字段有影响。"""

    def setUp(self):
        self.metrics, self.entry = _make_entry()
        self.base = population.fitness(dict(self.metrics))

    def test_baseline_is_finite_and_nonzero(self):
        # 若基线就是 0.0/非数，后面的"相等"断言会退化为平凡真，失去意义。
        self.assertIsInstance(self.base, (int, float))
        self.assertNotEqual(self.base, 0.0,
                            "基线 fitness=0，测试失能（合成条目证据不足）")

    def test_full_and_oos_fields_have_zero_effect(self):
        """把**所有**非 is_ 前缀的金融指标设成荒谬值，fitness 必须逐位不变。"""
        poisoned = dict(self.metrics)
        # 显式列出所有 full / OOS 指标污染项（含 entry 会持久化的那些）
        poisoned.update({
            "profit_factor": 9.0,
            "win_rate": 0.99,
            "payoff_ratio": 9.0,
            "net_expected_payoff": 9.0,
            "avg_win": 99.0,
            "avg_loss": -99.0,
            "sharpe": 99.0,
            "sortino": 99.0,
            "total_return": 99.0,
            "max_drawdown": -0.99,
            "excess_sharpe": 99.0,
            "bh_sharpe": 99.0,
            "trades": 999999,
            "trades_per_year": 999999,
            "avg_hold_days": 999,
            "k_regime": 99.0,
            "k_smooth": 99.0,
            "equity_r2": 0.999,
            "pos_slope_ratio": 0.999,
            "range_pf": 9.0,
            "range_trades": 999,
            "bull_pf": 9.0,
            "bull_trades": 999,
            "bear_pf": 9.0,
            "bear_trades": 999,
            "exit_review": {"n": 999, "kinds": {"sl": 999},
                            "sl_reversal_rate": 0.99},
            "oos_sharpe": 99.0,
            "oos_total_return": 99.0,
            "oos_win_rate": 0.99,
            "oos_profit_factor": 9.0,
            "oos_payoff_ratio": 9.0,
            "oos_max_drawdown": -0.99,
            "degradation": -9.0,
            "cost_oos_ratio": 9.0,
            "flips_negative": True,
            "perm_p": 0.0,
            "worst_trade": -99.0,
            "max_consec_stops": 999,
        })
        after = population.fitness(poisoned)
        self.assertEqual(
            after, self.base,
            f"fitness 读取了 full/OOS 字段！base={self.base} poisoned={after} "
            "（P1 选择-验证集污染回归）",
        )

    def test_full_and_oos_fields_have_zero_effect_via_entry(self):
        """经 entry() 持久化路径再走一遍：entry 产出的 metrics 只应含 is_ 证据参与 fitness。"""
        if self.entry is None:
            self.skipTest("entry() 在当前环境不可用（依赖缺失），已由纯 metrics 用例覆盖")
        persisted = dict(self.entry.get("metrics") or {})
        # 合成条目 entry 后，把持久化 metrics 里的 full/OOS 字段改荒谬
        poison_map = {"profit_factor": 9.0, "win_rate": 0.99, "max_drawdown": -0.99,
                      "sharpe": 99.0, "excess_sharpe": 99.0, "trades": 999999}
        for k, v in poison_map.items():
            if k in persisted:
                persisted[k] = v
        self.assertEqual(population.fitness(persisted), self.base,
                         "经 entry 持久化的 full/OOS 字段污染了 fitness")

    def test_is_field_change_changes_fitness(self):
        """改动任一 is_ 字段，fitness 必须变化（证明 is_ 字段确实是被读的）。"""
        for field, new_val in (("is_profit_factor", 4.5),
                               ("is_win_rate", 0.40),
                               ("is_excess_sharpe", 2.0)):
            with self.subTest(field=field):
                mutated = dict(self.metrics)
                mutated[field] = new_val
                self.assertNotEqual(
                    population.fitness(mutated), self.base,
                    f"{field} 改变后 fitness 未变 —— 该 IS 字段未被 fitness 读取（契约失效）",
                )

    def test_is_field_removal_changes_or_zeroes_fitness(self):
        """删除关键 is_ 证据（is_profit_factor）后 fitness 必须变化。"""
        mutated = dict(self.metrics)
        mutated.pop("is_profit_factor", None)
        self.assertNotEqual(population.fitness(mutated), self.base)


# ---------------------------------------------------------------------------
# 测试 3：机械扫描（防止未来新增泄漏）
# ---------------------------------------------------------------------------
class TestFitnessMechanicalScan(unittest.TestCase):
    """AST 扫描 fitness 整条调用链，断言读取的字段名全在选择面白名单内。

    扫描口径（关键）：
      · **顶层指标读取** = 对函数自身形参 `m` 的 `m.get("literal")`。
        这才是"fitness 读了哪个指标字段"，是契约断言的对象。
      · 局部变量（er/d/r）与模块常量（VALIDATE_RULE...）上的键读取**不计入**，
        因为它们不是候选 metrics 的顶层字段。
      · `realized_payoff(...)` 是字段名无关的纯函数，其参数 schema 单列，
        由调用点结构断言（传 is_ 派生 dict）保证口径安全。
    """

    @classmethod
    def setUpClass(cls):
        _, cls.module_funcs, cls.func_names, cls.chain_src = \
            _collect_fitness_chain_source()
        # 顶层形参指标读取（核心断言对象）
        cls.param_get_hits = _collect_param_get_keys(cls.module_funcs, cls.func_names)
        cls.param_get_keys = set(cls.param_get_hits)
        # 链内全部键读取（用于 OOS 反向扫描，含嵌套/局部变量——更宽）
        cls.all_get_keys = _collect_all_get_keys(cls.module_funcs, cls.func_names)

    def test_fitness_chain_discovered(self):
        # 至少应包含 fitness 本身与已知核心乘子；链为空说明解析失败。
        for required in ("fitness", "_dd_keep", "_exit_keep", "_regime_keep",
                         "_smooth_keep", "_payoff_keep", "_cost_keep",
                         "_expectancy_factor", "_sample_penalty",
                         "_novelty_keep", "realized_payoff", "_freq_penalty"):
            self.assertIn(required, self.func_names,
                          f"fitness 调用链未覆盖 {required}（解析口径可能失效）")

    def test_no_oos_derived_field_read_in_chain(self):
        """链内绝不允许出现 oos_ / degradation / cost_oos_ / flips_negative 等纯 OOS 字段。

        用**全部**键读取（含局部变量）做更严的扫描：即便某个 OOS 键是通过
        中间变量读的，也应被捕获。
        """
        offenders = sorted(
            k for k in self.all_get_keys
            if k.startswith("oos_") or k.startswith("cost_oos_")
            or k in ("degradation", "flips_negative", "exit_review",
                     "cost_oos_ratio")
        )
        self.assertEqual(
            offenders, [],
            f"fitness 调用链读取了 OOS 派生字段: {offenders}（P1 反向污染回归）",
        )

    def test_no_full_window_metric_read_from_param(self):
        """形参 m 的顶层读取绝不允许命中 full/OOS 禁读字段。"""
        forbidden = backtest_lib.SELECTION_FORBIDDEN_FIELDS
        offenders = sorted(
            k for k in self.param_get_keys
            if k in forbidden and k not in ALLOWED_NON_IS_KEYS)
        self.assertEqual(
            offenders, [],
            f"fitness 读取了 full/OOS 禁读字段（顶层）: {offenders}（P1 回归）",
        )

    def test_all_param_read_keys_are_whitelisted(self):
        """核心断言：形参 m 读取的每个字段常量必须在选择面白名单 ∪ 结构性例外内。

        白名单 = backtest_lib.SELECTION_READABLE_FIELDS（真源）
                ∪ ALLOWED_NON_IS_KEYS（仅非指标的搜索引擎变量）
        """
        allowed = set(backtest_lib.SELECTION_READABLE_FIELDS) | set(ALLOWED_NON_IS_KEYS)
        offenders = sorted(k for k in self.param_get_keys if k not in allowed)
        self.assertEqual(
            offenders, [],
            f"fitness 读取了白名单外的字段: {offenders}\n"
            f"  来源函数: "
            f"{ {k: sorted(self.param_get_hits[k]) for k in offenders} }\n"
            f"  若这是新增的合法 IS 字段，应加入 backtest_lib.FIELD_WINDOW(window='is')；\n"
            f"  若是 full/OOS 字段，则 P1 已回归。",
        )

    def test_non_param_keys_are_not_metrics_that_bypass_contract(self):
        """非形参键读取只允许是：嵌套载荷 schema / 配置键 / 结构性 key。

        这条防止有人把指标读取藏进局部变量以绕过 test_all_param_read_keys_are_whitelisted。
        """
        allowed = set(backtest_lib.SELECTION_READABLE_FIELDS) | _NON_METRIC_KEYS
        # 从"全部键"里减去形参键，剩下的都是非顶层读取
        non_param = self.all_get_keys - self.param_get_keys
        offenders = sorted(
            k for k in non_param
            if k not in allowed and _METRIC_LIKE.search(k))
        self.assertEqual(
            offenders, [],
            f"链内非顶层读取中出现疑似指标名（可能绕过契约）: {offenders}",
        )

    def test_realized_payoff_called_with_is_derived_dict(self):
        """结构断言：fitness 链内对 realized_payoff 的调用，实参必须是
        以 is_ 字段为来源的**临时字典**，绝不能直接传裸 metrics `m` 或 full/OOS 字段。

        这是"参数 schema 无害化"的必要条件——只要调用点传的是 is_ 派生值，
        realized_payoff 内部的裸键就只是形参名，不构成 full/OOS 读取。
        """
        calls = _collect_realized_payoff_calls(self.module_funcs, self.func_names)
        self.assertTrue(calls, "fitness 链内未发现 realized_payoff 调用（解析失效）")
        for caller, arg in calls:
            self.assertIsInstance(
                arg, ast.Dict,
                f"{caller}() 对 realized_payoff 传的不是 dict 字面量: {ast.dump(arg)[:100]}\n"
                f"  若直接传裸 metrics，赔率降级链会读到 full/OOS 字段（P1 回归）。",
            )
            # 收集该 dict 的**值**表达式里的字典键名，断言来源为 is_
            value_keys = set()
            for v in arg.values:
                if (isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute)
                        and v.func.attr == "get" and v.args
                        and isinstance(v.args[0], ast.Constant)
                        and isinstance(v.args[0].value, str)):
                    value_keys.add(v.args[0].value)
                elif (isinstance(v, ast.Subscript)
                      and isinstance(v.slice, ast.Constant)
                      and isinstance(v.slice.value, str)):
                    value_keys.add(v.slice.value)
            # 至少有一个来源键带 is_ 标记，且不得出现完整 full/OOS 字段名
            self.assertTrue(
                any("is_" in k for k in value_keys),
                f"{caller}() 传给 realized_payoff 的 dict 无任何 is_ 来源键: "
                f"{sorted(value_keys)}（赔率口径未 IS 化）",
            )
            leaked = sorted(k for k in value_keys
                            if k in backtest_lib.SELECTION_FORBIDDEN_FIELDS)
            self.assertEqual(
                leaked, [],
                f"{caller}() 传给 realized_payoff 的 dict 含 full/OOS 字段: {leaked}",
            )

    def test_allowed_exceptions_are_not_metric_like(self):
        """反向断言：白名单例外不得是金融指标名 —— 防止有人把 profit_factor 塞进例外。"""
        bad = sorted(k for k in ALLOWED_NON_IS_KEYS if _METRIC_LIKE.search(k))
        self.assertEqual(bad, [], f"白名单例外中出现指标名（非法规避）: {bad}")

    def test_helper_schema_does_not_hide_top_level_reads(self):
        """反向断言：_HELPER_PARAM_SCHEMA 中的 full 指标名不得作为**形参 m 的顶层读取**
        出现在任何被扫描函数里（realized_payoff 已从形参读取统计中排除，因为它的
        入参由调用点专门构造；其调用点的 IS 来源见
        test_realized_payoff_called_with_is_derived_dict）。

        换言之：除 realized_payoff 的受控调用外，没有任何乘子直接读 m["profit_factor"]
        之类的 full 字段。
        """
        offenders = {}
        for k in _HELPER_PARAM_SCHEMA:
            srcs = self.param_get_hits.get(k, set())
            if srcs:
                offenders[k] = sorted(srcs)
        self.assertEqual(
            offenders, {},
            f"以下 full 指标名被作为顶层 metrics 字段直接读取: {offenders}（P1 回归）",
        )

    def test_read_keys_are_string_literals_only(self):
        """确认链内没有动态拼接键（如 f"is_{k}"）绕过静态扫描。

        若出现 f-string 形式的键读取，静态白名单会被绕过 —— 直接判失败。
        """
        for name in self.func_names:
            node = self.module_funcs.get(name)
            if node is None:
                continue
            for n in ast.walk(node):
                if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                        and n.func.attr == "get" and n.args):
                    a0 = n.args[0]
                    if isinstance(a0, ast.JoinedStr):
                        # f-string 键：不允许（绕过机械锁）
                        self.fail(
                            f"{name}() 中出现 f-string 动态键读取，绕过静态扫描："
                            f"{ast.dump(a0)[:120]}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
