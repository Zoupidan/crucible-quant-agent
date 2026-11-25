"""信号插件沙箱（D-012，2026-08-24）：LLM 自创策略结构的受信任通道。

第一性原理：一个信号 = 纯函数（历史数据 → 每根 bar 的仓位 {-1,0,+1}）。
签名双约定（D-015）：def signal(closes, highs, lows, volumes, p) 经典五参；
def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p) 七参追加
主动买卖流量能流（仅 Binance 合约源数据集有，引擎缺列时诚实报错绝不喂零）。
安全只由三件事定义，全部在此强制，不信任任何提案：
  ① 能碰什么 —— 受限执行：禁 import/文件/网络/反射，内建白名单注入；
  ② 看不看未来 —— 因果双算门：同一段数据"截尾算一遍、全量算一遍"，重叠段必须
     逐 bar 一致。任何依赖全序列统计（均值/归一/分位）的未来函数在此无处遁形
     （该检验在对抗审计 L2-4 上验证过：因果信号 100% 一致，泄漏信号必不一致）；
  ③ 多快 —— 性能预算：纯 Python 信号在置换检验里要被调 200 次，超预算直接拒，
     保护验证栈吞吐。
下游（出场/滑点/锁定集/养蛊漏斗）对信号一视同仁，零改动。
"""
import ast
import bisect
import inspect
import json
import math
import os
import re
import time

import config
from state import now_iso

SAFE_BUILTINS = {
    "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict,
    "divmod": divmod, "enumerate": enumerate, "float": float, "int": int,
    "len": len, "list": list, "max": max, "min": min, "pow": pow,
    "range": range, "reversed": reversed, "round": round, "set": set,
    "sorted": sorted, "sum": sum, "tuple": tuple, "zip": zip,
    "True": True, "False": False, "None": None,
    "Exception": Exception, "ValueError": ValueError, "ZeroDivisionError": ZeroDivisionError,
}
_BANNED_NAMES = {"eval", "exec", "open", "compile", "input", "globals", "locals",
                 "vars", "getattr", "setattr", "delattr", "breakpoint",
                 "__import__", "__builtins__", "__subclasses__"}
NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,30}$")
PERF_BUDGET_S_PER_100K = 3.0   # 置换检验会调信号 ~200 次，超此预算拒绝注册

# ---- 前视索引静态审查（2026-09-11 c1122 事故后新增，P0 硬门禁）----
# 事故复盘：taker_exhaustion_climax_v1 读取 closes[i+1]，回测引擎按 sig[i]→open[i+1]
# 撮合，等于开盘前已知该 bar 必涨 0.3%，造出 WR 98.5%/PF 493.98 的假象；因果化后
# WR 骤降至 43.7%、PF 0.89。原有 causality_check 截尾双算门对该类泄漏**结构性失明**：
# `closes[i+1]` 只在 `if curr_ratio > climax_mult` 嵌套内层求值，截尾后最后一根 bar
# 未触发该前置条件时 i+1 永不求值 → 截尾段与全量段完全一致 → 门误判 1.0 放行。
# 因此必须在语法树层做确定性硬拦截，不依赖行情是否恰好触发。
_INPUT_ARRAYS = frozenset(("closes", "highs", "lows", "volumes", "taker_delta", "cvd_norm", "aux"))
_OUTPUT_ARRAYS = frozenset(("out",))


def _loop_vars(tree):
    """收集全部 `for v in range(...)` 绑定的循环变量（不再硬编码 i）。

    2026-09-11 修正：原实现只认字面量 `i`，因此 `for j in range(...): closes[j+1]`
    这类**换个循环变量名就能绕过**的写法完全逃逸。已实测确认该缺口。

    2026-09-13 审计 P1-7 补盲（三类确定性逃逸写法）：
      ① `for i, v in enumerate(closes)` —— Tuple 解包目标不入册 ⇒ i 不受污点监控；
      ② `while i < n: ... i += 1` —— while 循环计数器完全不经 ast.For；
      ③ `x = x + 1` / `i += 1` 自增游标（while 体常见）。
    修正口径偏保守（可能过染，fail-closed 方向）：Tuple 目标全部入册；
    while 体/全树的 AugAssign 目标与自引用 Assign（x = x+1）视为游标变量。
    """
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.For):
            if isinstance(node.target, ast.Name):
                names.add(node.target.id)
            elif isinstance(node.target, ast.Tuple):
                for el in node.target.elts:
                    if isinstance(el, ast.Name):
                        names.add(el.id)
        # while 循环体内的自增游标（i += 1 / i = i + 1）
        if isinstance(node, ast.While):
            for sub in ast.walk(node):
                if isinstance(sub, ast.AugAssign) and isinstance(sub.target, ast.Name):
                    names.add(sub.target.id)
                elif isinstance(sub, ast.Assign) and len(sub.targets) == 1 \
                        and isinstance(sub.targets[0], ast.Name) \
                        and isinstance(sub.value, ast.BinOp) and isinstance(sub.value.op, ast.Add):
                    a, b = sub.value.left, sub.value.right
                    if isinstance(a, ast.Name) and a.id == sub.targets[0].id:
                        names.add(sub.targets[0].id)
                    elif isinstance(b, ast.Name) and b.id == sub.targets[0].id:
                        names.add(sub.targets[0].id)
    return names


def _pos_num(e):
    """返回 e 的正数值常量，否则 None。"""
    if isinstance(e, ast.Constant) and isinstance(e.value, (int, float)) \
            and not isinstance(e.value, bool) and e.value > 0:
        return e.value
    return None


def _taint_map(tree, loop_vars, aliases):
    """污点传播：记录"必然是循环变量 + 正偏移"的变量名（含偏移洗白）。

    例：`nxt = i + 1` → nxt 记为偏移变量，后续 `closes[nxt]` 同样命中。
    原实现只看字面量 `i+1`，`nxt=i+1; closes[nxt]` 可完整逃逸（已实测确认）。
    """
    offsets = set()
    changed = True
    while changed:               # 迭代到不动点，覆盖链式赋值 a=b+1; c=a+1
        changed = False
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            if not (len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)):
                continue
            tname = node.targets[0].id
            v = node.value
            if isinstance(v, ast.BinOp) and isinstance(v.op, ast.Add):
                sides = (v.left, v.right)
                is_off = False
                for a, b in (sides, sides[::-1]):
                    if isinstance(a, ast.Name) and (a.id in loop_vars or a.id in offsets):
                        if _pos_num(b) is not None or (isinstance(b, ast.Name) and b.id in offsets):
                            is_off = True
                if is_off and tname not in offsets:
                    offsets.add(tname)
                    changed = True
    return offsets


def _is_future_expr(e, loop_vars, offsets, allow_plus_one=False):
    """下标/边界表达式是否指向未来（相对某个循环游标）。

    allow_plus_one：切片**上界**专用。切片上界是排他的，`closes[i-lb:i+1]` 恰好
    包含当前 bar（i）而不含更晚数据，属合法因果写法；若把 i+1 一律判为未来，
    会误杀大量正常的"含当前 bar"窗口（实测 corpus 中出现频率很高）。
    """
    if isinstance(e, ast.Name):
        return e.id in offsets                      # nxt=i+1; closes[nxt]
    num = _pos_num(e)
    if num is not None:
        return True                                 # closes[i + 1]
    if isinstance(e, ast.BinOp) and isinstance(e.op, ast.Add):
        for a, b in ((e.left, e.right), (e.right, e.left)):
            if isinstance(a, ast.Name) and (a.id in loop_vars or a.id in offsets):
                bn = _pos_num(b)
                if bn is not None:
                    if allow_plus_one and bn == 1:
                        continue                    # 排他上界 i+1：含当前 bar，合法
                    return True
                if isinstance(b, ast.Name) and (b.id in offsets or b.id in loop_vars):
                    return True                     # closes[i + k]（k 为循环变量）
    return False


def _slice_is_future(node, loop_vars, offsets):
    """切片是否可能触及未来。

    - `closes[i:]`  （upper 缺省 = 到序列末尾）→ 未来，必须拦
    - `closes[i+1:]` / `closes[i+k:]`           → 未来
    - `closes[i-lb:i]`   upper==bar            → 合法（不含当前 bar 之后）
    - `closes[i-lb:i+1]` upper==bar+1          → 合法（含当前 bar）
    注意：ast.Slice 的字段名是 lower/upper/step（不是 start/stop）。
    """
    if node.step is not None and _is_future_expr(node.step, loop_vars, offsets):
        return True
    if node.upper is None:
        return True                                  # 开放上界：直接读到序列末尾
    if _is_future_expr(node.upper, loop_vars, offsets, allow_plus_one=True):
        return True
    if node.lower is not None and _is_future_expr(node.lower, loop_vars, offsets):
        return True
    return False


def _is_aux_expr(node, aux_aliases):
    """Return True if AST node evaluates to the `aux` dict (or an alias of it)."""
    if isinstance(node, ast.Name):
        return node.id in aux_aliases
    if isinstance(node, ast.BoolOp):
        return any(_is_aux_expr(v, aux_aliases) for v in node.values)
    if isinstance(node, ast.IfExp):
        return _is_aux_expr(node.body, aux_aliases) or _is_aux_expr(node.orelse, aux_aliases)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "dict":
        return any(_is_aux_expr(a, aux_aliases) for a in node.args)
    return False


def _is_aux_series_expr(node, aux_aliases, array_aliases, loop_vars=None, offsets=None):
    """Return True if AST node evaluates to a time-series extracted from `aux`."""
    if isinstance(node, ast.Subscript):
        if _is_aux_expr(node.value, aux_aliases) and not isinstance(node.slice, ast.Slice):
            return True
        if isinstance(node.slice, ast.Slice) and loop_vars is not None and offsets is not None:
            if _slice_is_future(node.slice, loop_vars, offsets):
                if (isinstance(node.value, ast.Name) and node.value.id in array_aliases) \
                        or _is_aux_series_expr(node.value, aux_aliases, array_aliases, loop_vars, offsets):
                    return True
        return False
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        if node.func.attr == "get" and _is_aux_expr(node.func.value, aux_aliases):
            return True
        if node.func.attr == "copy" and not node.args and not node.keywords:
            if (isinstance(node.func.value, ast.Name) and node.func.value.id in array_aliases) \
                    or _is_aux_series_expr(node.func.value, aux_aliases, array_aliases, loop_vars, offsets):
                return True
        return False
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
            and node.func.id in ("list", "tuple") and len(node.args) == 1:
        arg0 = node.args[0]
        return (isinstance(arg0, ast.Name) and arg0.id in array_aliases) \
            or _is_aux_series_expr(arg0, aux_aliases, array_aliases, loop_vars, offsets)
    if isinstance(node, ast.BoolOp):
        return any(
            (isinstance(v, ast.Name) and v.id in array_aliases)
            or _is_aux_series_expr(v, aux_aliases, array_aliases, loop_vars, offsets)
            for v in node.values
        )
    if isinstance(node, ast.IfExp):
        for br in (node.body, node.orelse):
            if (isinstance(br, ast.Name) and br.id in array_aliases) \
                    or _is_aux_series_expr(br, aux_aliases, array_aliases, loop_vars, offsets):
                return True
    return False


def future_index_violations(tree):
    """前视索引违规清单（污点分析版，2026-09-11 重写；D-143 扩展 aux 字典与派生序列）。

    修复原实现的四个实测逃逸缺口：
      ① 循环变量被硬编码为 `i` → 现在接受任意循环变量（`for j in ...: closes[j+1]`）；
      ② 偏移洗白 `nxt = i + 1; closes[nxt]` → 现在做污点传播（迭代到不动点）；
      ③ 数组改名 `x = closes; x[i+1]`       → 现在跟踪输入数组别名（含 aux 及其派生序列）；
      ④ 开放切片 `max(closes[i:])`          → 现在校验切片上界，缺省上界视为未来。

    只针对引擎注入的输入数组与其别名、aux 派生序列、以及输出数组 out。局部前缀和累加器
    （`pv[i+1] = pv[i] + v[i]`：写目标不在拦截集合内、读下标偏移为 0）不受影响。
    """
    loop_vars = _loop_vars(tree)
    # 输入数组与 aux 别名传播
    aux_aliases = {"aux"}
    aliases = set(_INPUT_ARRAYS) | set(_OUTPUT_ARRAYS)
    offsets = _taint_map(tree, loop_vars, aliases)
    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and _is_aux_expr(node.value, aux_aliases):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        if t.id not in aux_aliases:
                            aux_aliases.add(t.id)
                            changed = True
                        if t.id not in aliases:
                            aliases.add(t.id)
                            changed = True
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Name) \
                    and node.value.id in aliases:
                for t in node.targets:
                    if isinstance(t, ast.Name) and t.id not in aliases:
                        aliases.add(t.id)
                        changed = True
            # 元组解包别名：a, b = closes, highs 或 a, b = aux["funding"], aux.get("btc_ret")
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Tuple):
                has_tainted = any(
                    (isinstance(e, ast.Name) and e.id in aliases)
                    or _is_aux_series_expr(e, aux_aliases, aliases, loop_vars, offsets)
                    for e in node.value.elts
                )
                if has_tainted:
                    for t in node.targets:
                        if isinstance(t, ast.Tuple):
                            for el in t.elts:
                                if isinstance(el, ast.Name) and el.id not in aliases:
                                    aliases.add(el.id)
                                    changed = True
            # 拷贝/派生别名：x = list(closes) / closes.copy() / closes[:] / f = aux["funding"] / b = aux.get("btc_ret")
            if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                    and isinstance(node.targets[0], ast.Name) \
                    and node.targets[0].id not in aliases:
                v = node.value
                tainted = False
                if _is_aux_series_expr(v, aux_aliases, aliases, loop_vars, offsets):
                    tainted = True
                elif isinstance(v, ast.Call) and isinstance(v.func, ast.Name) \
                        and v.func.id in ("list", "tuple") and len(v.args) == 1 \
                        and isinstance(v.args[0], ast.Name) and v.args[0].id in aliases:
                    tainted = True
                elif isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) \
                        and v.func.attr == "copy" and isinstance(v.func.value, ast.Name) \
                        and v.func.value.id in aliases and not v.args and not v.keywords:
                    tainted = True
                elif isinstance(v, ast.Subscript) and isinstance(v.value, ast.Name) \
                        and v.value.id in aliases:
                    sl = v.slice
                    if not isinstance(sl, ast.Slice):
                        pass  # 单下标标量拷贝 x = closes[k]：非数组别名
                    elif _slice_is_future(sl, loop_vars, offsets):
                        tainted = True  # 无上界/未来上界拷贝 ⇒ 与原数组同危险
                if tainted:
                    aliases.add(node.targets[0].id)
                    changed = True

    bad = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Subscript):
            continue
        base_label = None
        if isinstance(node.value, ast.Name) and node.value.id in aliases:
            base_label = node.value.id
        elif _is_aux_series_expr(node.value, aux_aliases, aliases, loop_vars, offsets):
            base_label = ast.unparse(node.value)
        if base_label is None:
            continue
        sl = node.slice
        if isinstance(sl, ast.Slice):
            if _slice_is_future(sl, loop_vars, offsets):
                bad.append(f"{base_label}[{ast.unparse(sl)}]")
        elif _is_future_expr(sl, loop_vars, offsets):
            bad.append(f"{base_label}[{ast.unparse(sl)}]")
    return sorted(set(bad))


def signals_dir():
    d = os.environ.get("SIGNALS_DIR") or str(config.D_SIGNALS_CUSTOM)
    os.makedirs(d, exist_ok=True)
    return d


# ---------------- ① 受限编译 ----------------

def _ast_check(code):
    """语法树静态审查：禁 import / 禁危险内建 / 禁反射与双下划线属性。"""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return False, f"语法错误: {e}"
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return False, "禁止 import（代码必须自包含，仅可用内建白名单与 math）"
        if isinstance(node, ast.Name) and node.id in _BANNED_NAMES:
            return False, f"禁止使用 {node.id}"
        if isinstance(node, ast.Attribute) and "__" in node.attr:
            return False, f"禁止反射属性 .{node.attr}"
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and any(k in node.value for k in ("__import__", "eval(", "exec(")):
            return False, "字符串内嵌动态执行痕迹"
    # ④ 前视索引硬拦截（P0）：读/写未来 bar 一律拒绝注册
    viol = future_index_violations(tree)
    if viol:
        return False, (f"未来函数硬拦截：信号在 bar i 上引用了未来数据 {', '.join(viol[:4])}"
                       "（引擎只允许使用截至当前 bar 的数据；"
                       "如需确认形态请顺延到已闭合 bar，例如用 i-1 放量 + i 收盘确认）")
    return True, ""


def compile_signal(code):
    """受限命名空间内编译，返回 signal 函数；任何违规抛 ValueError。"""
    ok, why = _ast_check(code)
    if not ok:
        raise ValueError(why)
    ns = {"__builtins__": SAFE_BUILTINS, "math": math}
    try:
        exec(compile(code, "<signal>", "exec"), ns)  # noqa: S102 —— 沙箱内受限执行
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"执行失败: {type(e).__name__}: {e}")
    fn = ns.get("signal")
    if not callable(fn):
        raise ValueError("缺少 signal 函数定义")
    return fn


def validate_output(sig, n):
    """输出契约：长度恰为 bar 数，值 ∈ {-1,0,+1}。"""
    if not isinstance(sig, (list, tuple)):
        return False, "返回值必须是 list/tuple"
    if len(sig) != n:
        return False, f"长度 {len(sig)} != bar 数 {n}"
    for x in sig:
        if int(x) not in (-1, 0, 1):
            return False, f"非法仓位值 {x!r}（只允许 -1/0/1）"
    return True, ""


# ---------------- ② 因果双算门 ----------------

class _LCG:
    """受限环境外的确定性随机（math/random 不进沙箱，测试数据在外面生成）。"""

    def __init__(self, seed):
        self.s = seed & 0x7FFFFFFF

    def __call__(self):
        self.s = (self.s * 48271) % 0x7FFFFFFF
        return self.s / 0x7FFFFFFF


def _synthetic(n=1500, seed=42):
    """确定性合成行情+主动买卖流（波动聚类随机游走）：统计性质在前后缀间必然不同，
    任何全序列统计泄漏都会被双算检验放大成不一致。"""
    rng = _LCG(seed)
    closes, vol = [], 100.0
    regime = 0.01
    for i in range(n):
        if i % 200 == 0:
            regime = 0.004 + rng() * 0.03
        vol *= (1.0 + (rng() - 0.5) * regime)
        closes.append(round(vol, 6))
    highs = [round(c * (1.0 + 0.003 + rng() * 0.008), 6) for c in closes]
    lows = [round(c * (1.0 - 0.003 - rng() * 0.008), 6) for c in closes]
    volumes = [1000.0 + rng() * 5000.0 for _ in closes]
    deltas, cvdns = _flow_series(closes, volumes)
    return closes, highs, lows, volumes, deltas, cvdns


def _flow_series(closes, volumes, seed=20260824):
    """确定性主动买卖流：δ_i 与当根涨跌弱相关（只用截至当根信息），cvdn 为
    滚动288根 净流入/总成交量 ∈[-1,1]（与引擎 backtest_lib.cvd_features 同式同窗）。
    只依赖传入数组 → 截尾/全量调用共享同一前缀，因果双算门可用。"""
    rng = _LCG(seed)
    n = len(closes)
    deltas = []
    for i in range(n):
        drift = (closes[i] / closes[i - 1] - 1.0) if i else 0.0
        bias = max(-0.3, min(0.3, drift * 25.0)) + (rng() - 0.5) * 0.2
        deltas.append((volumes[i] or 0.0) * bias)
    pv = [0.0] * (n + 1)
    pd = [0.0] * (n + 1)
    for i in range(n):
        pv[i + 1] = pv[i] + (volumes[i] or 0.0)
        pd[i + 1] = pd[i] + deltas[i]
    w = 288
    cvdn = []
    for i in range(n):
        j = max(0, i + 1 - w)
        vv = pv[i + 1] - pv[j]
        cvdn.append((pd[i + 1] - pd[j]) / vv if vv > 0 else 0.0)
    return deltas, cvdn


def _arity(fn):
    return fn.__code__.co_argcount + len(fn.__defaults__ or ())


def _pos_arity(fn):
    """Count positional parameters without double-counting parameters with defaults."""
    try:
        sig = inspect.signature(fn)
        pos = sum(
            1 for p in sig.parameters.values()
            if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        )
        if any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in sig.parameters.values()):
            return max(pos, 8)
        return pos
    except (TypeError, ValueError):
        return getattr(getattr(fn, "__code__", None), "co_argcount", 5)


def _accepts_aux(fn):
    """Return True if signal function accepts an 8th `aux` parameter."""
    try:
        sig = inspect.signature(fn)
        if "aux" in sig.parameters:
            return True
        if any(p.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
               for p in sig.parameters.values()):
            return True
        return _pos_arity(fn) >= 8
    except (TypeError, ValueError):
        return getattr(getattr(fn, "__code__", None), "co_argcount", 0) >= 8


def _synthetic_aux(n, seed=20261125):
    """Deterministic strictly causal synthetic `aux` arrays for sandbox gates."""
    rng = _LCG(seed)
    funding = []
    utc_hour = []
    btc_ret = []
    rate = 0.0001
    for i in range(n):
        if i % 8 == 0:
            rate = max(-0.003, min(0.003, rate * 0.7 + (rng() - 0.5) * 0.0012))
        funding.append(round(rate, 8))
        utc_hour.append(float(i % 24))
        btc_ret.append(round((rng() - 0.5) * 0.02, 8) if i > 0 else 0.0)
    return {"funding": funding, "utc_hour": utc_hour, "btc_ret": btc_ret}


def build_aux_arrays(rows, symbol=None, tf=None, _btc_rows=None):
    """Build strictly causal auxiliary series aligned 1:1 to `rows`.

    Returns {"funding": [...], "utc_hour": [...], "btc_ret": [...]}.
    Inside `aux`, missing external funding/BTC data gracefully falls back to 0.0
    (zero-network; strictly causal <= bar_ts alignment).
    """
    n = len(rows or ())
    if not n:
        return {"funding": [], "utc_hour": [], "btc_ret": []}

    sym = str(symbol or "").strip().upper()
    utc_hour = [0.0] * n
    funding = [0.0] * n
    btc_ret = [0.0] * n

    try:
        import factor_combo as fc
    except Exception:  # noqa: BLE001
        return {"funding": funding, "utc_hour": utc_hour, "btc_ret": btc_ret}

    epochs = [None] * n
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            continue
        ts_val = r.get("ts")
        h = fc._utc_hour_of(ts_val)
        if h is not None:
            utc_hour[i] = float(h)
        epochs[i] = fc._epoch_of(ts_val)

    # 1. Causal funding rate (8h lagged if loaded from funding CSV, or pre-aligned row column)
    f_series = fc._load_funding_series(sym) if sym else []
    if f_series:
        fts = [t for t, _ in f_series]
        frates = [v for _, v in f_series]
        span = fc._FUNDING_PERIOD_S
        for i in range(n):
            t_i = epochs[i]
            if t_i is None:
                continue
            j = bisect.bisect_right(fts, t_i - span) - 1
            if j >= 0:
                funding[i] = float(frates[j])
    else:
        for i, r in enumerate(rows):
            if isinstance(r, dict) and r.get("funding_rate") not in (None, ""):
                try:
                    funding[i] = float(r["funding_rate"])
                except (TypeError, ValueError):
                    pass

    # 2. Causal BTC 1-bar return aligned at btc_ts <= bar_ts
    tf_str = str(tf or "").strip().lower()
    valid_tfs = {name for name, _ in fc._TF_SECONDS}
    use_tf = tf_str if tf_str in valid_tfs else fc._infer_tf_from_rows(rows, default="1h")
    btc_series = fc._parse_btc_rows(_btc_rows) if _btc_rows is not None else fc._load_btc_series(use_tf)
    if btc_series:
        bts = [t for t, _ in btc_series]
        bcl = [c for _, c in btc_series]
        tf_sec = dict(fc._TF_SECONDS).get(use_tf, 3600)
        max_stale_s = max(tf_sec * 4, 3600)
        for i in range(n):
            t_i = epochs[i]
            if t_i is None:
                continue
            k = bisect.bisect_right(bts, t_i) - 1
            if k >= 1 and bcl[k - 1] > 0 and (t_i - bts[k]) <= max_stale_s:
                btc_ret[i] = bcl[k] / bcl[k - 1] - 1.0
    elif sym == "BTCUSDT":
        for i in range(1, n):
            try:
                c0 = float(rows[i - 1].get("close", 0.0))
                c1 = float(rows[i].get("close", 0.0))
                if c0 > 0:
                    btc_ret[i] = c1 / c0 - 1.0
            except (AttributeError, TypeError, ValueError):
                pass

    return {"funding": funding, "utc_hour": utc_hour, "btc_ret": btc_ret}


# ============================================================================
# 运行时读取护栏（Runtime Read-Guard）—— 2026-09-11 新增，前视检测的第二层
# ============================================================================
# 为什么必须有这一层（实测结论）：
#   截尾双算门与"未来扰动探针"对**off-by-one 前向读取**都是结构性失明的。
#   探针每命中一个点，只买到**一根 bar** 的灵敏度（扰动点 ip 只能暴露 i==ip 处的
#   `closes[i+1]`）；而泄漏因子通常只有极少数 bar 触发条件分支，探针命中率极低，
#   实测对 c1122 原件返回 match=1.0 放行。
#
# 本护栏是**数据无关、分支无关**的：它不推测、不采样，而是直接让"读取未来"这件事
# 在运行期抛错。只要违规读取真的被执行过一次就会炸——短路求值藏不住它。
#
# 关键设计：**只有最外层循环游标可以推进 bar**。否则 `for j in range(i, i+3): closes[j]`
# 这类内层循环会把 bar 抬到 i+2，反而给未来读取发许可证。
class FutureAccessError(ValueError):
    """读取了超过当前 bar 的数据（前视）。"""


class _BarCursor:
    __slots__ = ("bar", "depth")

    def __init__(self):
        self.bar = -1      # -1 = 尚未进入任何循环
        self.depth = 0


class _GuardedRange:
    """range 代理：最外层循环推进游标；内层循环不推进（防"内层合法化未来"）。"""

    __slots__ = ("_r", "_c")

    def __init__(self, rng, cursor):
        self._r = rng
        self._c = cursor

    def __iter__(self):
        c = self._c
        c.depth += 1
        outermost = (c.depth == 1)
        try:
            if outermost:
                c.bar = -1                      # 每个顶层循环重新建立基准
                for v in self._r:
                    if isinstance(v, int) and not isinstance(v, bool) and v > c.bar:
                        c.bar = v
                    yield v
            else:
                yield from self._r
        finally:
            c.depth -= 1

    def __len__(self):
        return len(self._r)

    def __getitem__(self, k):
        return self._r[k]

    def __reversed__(self):
        return reversed(self._r)

    def __contains__(self, x):
        return x in self._r


class _GuardedSeq:
    """只读序列代理：拒绝读取晚于当前 bar 的位置与切片。"""

    __slots__ = ("_d", "_c", "_name")

    def __init__(self, data, cursor, name):
        self._d = data
        self._c = cursor
        self._name = name

    def __len__(self):
        return len(self._d)

    def __getitem__(self, k):
        bar = self._c.bar
        n = len(self._d)
        if isinstance(k, slice):
            if bar >= 0:
                # 必须先用 .indices(n) 规范化：python 以 None 表示缺省、允许负数，
                # 直接取 k.upper 会在 None 时比较出错，负数下界也会被漏判。
                lo, up, _st = k.indices(n)
                if up > bar + 1:
                    raise FutureAccessError(
                        f"{self._name}[{k.start}:{k.stop}]: 切片上界 {up} 越过当前 bar {bar}")
                if lo > bar:
                    raise FutureAccessError(
                        f"{self._name}[{k.start}:{k.stop}]: 切片下界 {lo} 越过当前 bar {bar}")
            return self._d[k]
        i = k
        if isinstance(i, int) and not isinstance(i, bool) and bar >= 0:
            j = i + n if i < 0 else i
            if j > bar:
                raise FutureAccessError(
                    f"{self._name}: [{i}] reads bar {j} while the current bar is {bar}")
        return self._d[i]

    def __iter__(self):
        end = len(self._d) if self._c.bar < 0 else min(len(self._d), self._c.bar + 1)
        for i in range(end):
            yield self._d[i]


def runtime_guard_check(code, closes, highs, lows, volumes, taker_delta, cvd_norm,
                        params=None, aux=None):
    """在读取护栏下试跑信号函数，返回 (ok: bool, detail: str)。

    合规信号返回 (True, "")；任何前视读取返回 (False, 具体位置与原因)。

    关键实现细节（否则护栏会被"提前崩溃"骗过）：
      - **补全缺省参数**：泄漏分支常位于 `if <param> > ...:` 之后。若参数缺失，
        函数会在读到未来之前先抛 KeyError，护栏就此"跳过"，前视被掩盖。
        因此这里先用一套宽松默认值把 param_schema 之外可能用到的键补齐。
      - **多段试跑**：单一全序列运行可能在触发泄漏前就因边界条件返回。
        改为按前缀长度扫描（从短到长），任一段抛 FutureAccessError 即判定命中。
      - 非前视异常（除零/键缺失等）视为"该段未触发"，继续下一段，不误报。
    """
    try:
        ns = {"__builtins__": dict(SAFE_BUILTINS), "math": math}
        cursor = _BarCursor()
        ns["__builtins__"]["range"] = lambda *a: _GuardedRange(range(*a), cursor)
        exec(compile(code, "<guard>", "exec"), ns)  # noqa: S102 —— 受限命名空间
        fn = ns.get("signal")
        if not callable(fn):
            return True, "跳过: 无 signal 函数"
    except Exception as e:  # noqa: BLE001
        return True, f"跳过: 编译失败 {type(e).__name__}: {e}"

    n = len(closes)
    # 宽松参数集：覆盖常见 schema 字段名，避免 KeyError 抢先掩盖前视。
    base = {"lookback": 30, "window": 20, "cvd_thr": 0.03, "cvd_thresh": 0.03,
            "lb": 20, "w": 20, "k": 3, "n": 20, "period": 14, "length": 20,
            "climax_mult": 3.0, "reversal_ratio": 0.3, "threshold": 0.5,
            "thr": 0.03, "mult": 2.0, "ratio": 0.5, "recovery_bars": 3,
            "spike_mult": 3.0, "atr_mult": 2.0, "abs_thresh": 0.3, "cvd_lb": 12}
    base.update(params or {})
    p = base

    wants_aux = _accepts_aux(fn)
    wants_flow = wants_aux or (_pos_arity(fn) >= 7)
    aux_src = aux if (wants_aux and isinstance(aux, dict)) else (_synthetic_aux(n) if wants_aux else None)

    # 多段前缀试跑：越短越早触发边界，也越能分离"提前 return"与真实泄漏
    lengths = [n, int(n * 0.9), int(n * 0.7), int(n * 0.5), int(n * 0.3), min(200, n)]
    for L in lengths:
        if L < 3:
            continue
        cursor.bar = -1
        cursor.depth = 0
        args = (_GuardedSeq(closes[:L], cursor, "closes"),
                _GuardedSeq(highs[:L], cursor, "highs"),
                _GuardedSeq(lows[:L], cursor, "lows"),
                _GuardedSeq(volumes[:L], cursor, "volumes"),
                _GuardedSeq(taker_delta[:L], cursor, "taker_delta"),
                _GuardedSeq(cvd_norm[:L], cursor, "cvd_norm"))
        try:
            if wants_aux:
                guarded_aux = {
                    k: _GuardedSeq(v[:L], cursor, f"aux[{k}]")
                    for k, v in aux_src.items()
                }
                fn(*args, dict(p), guarded_aux)
            elif wants_flow:
                fn(*args, dict(p))
            else:
                fn(args[0], args[1], args[2], args[3], dict(p))
        except FutureAccessError as e:
            return False, str(e)
        except Exception:  # noqa: BLE001 —— 非前视崩溃，换下一段继续找
            continue
    return True, ""


def _call(fn, closes, highs, lows, volumes, p, deltas=None, cvdns=None, aux=None):
    """按签名约定调用：5 参 OHLCV；7 参追加 (taker_delta, cvd_norm)；8 参追加 aux。"""
    if _accepts_aux(fn):
        if deltas is None or cvdns is None:
            deltas, cvdns = _flow_series(closes, volumes)
        if aux is None:
            aux = _synthetic_aux(len(closes))
        return fn(closes, highs, lows, volumes, deltas, cvdns, p, aux)
    if _pos_arity(fn) >= 7:
        if deltas is None or cvdns is None:
            deltas, cvdns = _flow_series(closes, volumes)
        return fn(closes, highs, lows, volumes, deltas, cvdns, p)
    return fn(closes, highs, lows, volumes, p)


def run_signal(fn_or_name, closes, highs, lows, volumes, p,
               deltas=None, cvdns=None, aux=None, rows=None, symbol=None, tf=None):
    """Invoke a sandbox signal (callable or registered template name) safely."""
    fn = load_signal(fn_or_name) if isinstance(fn_or_name, str) else fn_or_name
    if _accepts_aux(fn) and aux is None and rows is not None:
        aux = build_aux_arrays(rows, symbol=symbol, tf=tf)
    return _call(fn, closes, highs, lows, volumes, p, deltas=deltas, cvdns=cvdns, aux=aux)


def evaluate_signal(fn_or_name, rows, p, symbol=None, tf=None):
    """Evaluate a sandbox signal directly on OHLCV `rows`, wiring flow and causal `aux`."""
    fn = load_signal(fn_or_name) if isinstance(fn_or_name, str) else fn_or_name
    closes = [float(r["close"]) for r in rows]
    highs = [float(r["high"]) for r in rows]
    lows = [float(r["low"]) for r in rows]
    volumes = [float(r.get("volume") or 0.0) for r in rows]
    deltas = cvdns = None
    if _pos_arity(fn) >= 7 or _accepts_aux(fn):
        try:
            import backtest_lib
            deltas, cvdns = backtest_lib.cvd_features_cached(rows)
        except Exception:  # noqa: BLE001
            deltas, cvdns = None, None
        if deltas is None or cvdns is None:
            deltas, cvdns = _flow_series(closes, volumes)
    aux = build_aux_arrays(rows, symbol=symbol, tf=tf) if _accepts_aux(fn) else None
    return _call(fn, closes, highs, lows, volumes, p, deltas=deltas, cvdns=cvdns, aux=aux)


def _probe_indices(closes, deltas, n, max_probes=12):
    """挑选最可能触发条件型前视的探针点：|taker_delta| 局部异常点 + 均匀采样。

    条件型泄漏（如 `if 放量: if closes[i+1] > ...`）只在放量 bar 上才求值未来，
    因此探针必须优先落在极端主动流 bar 上，否则扰动全落在静默 bar 上抓不到。"""
    idxs = set()
    if deltas:
        m = len(deltas)
        w = max(20, m // 50)
        scored = []
        for i in range(w, m):
            avg = sum(abs(x) for x in deltas[i - w:i]) / w
            if avg > 0:
                scored.append((abs(deltas[i]) / avg, i))
        scored.sort(reverse=True)
        for _, i in scored[:max_probes]:
            if 1 <= i < n - 1:
                idxs.add(i)
    for f in (0.25, 0.4, 0.55, 0.7, 0.85):
        j = int(n * f)
        if 1 <= j < n - 1:
            idxs.add(j)
    return sorted(idxs)


def causality_check(fn, closes, highs, lows, volumes, p, deltas=None, cvdns=None, aux=None):
    """因果双算门（多点截尾 + 未来扰动探针）。

    ① 多点截尾双算：单点截尾会被条件短路绕过——`closes[i+1]` 只在嵌套内层求值，
       截尾后最后一根 bar 未触发前置条件时 i+1 永不求值，截尾段与全量段完全一致，
       门误判 1.0 放行（c1122 事故根因）。改为多个切点各算一遍，重叠段逐 bar 一致。
    ② 未来扰动探针：把探针点之后所有 bar 替换成极端值后重算，探针点及其之前的
       信号必须一字不变；若依赖未来则必然改变。该探针对条件型泄漏同样有效，
       且不依赖行情恰好触发（探针优先落在极端主动流 bar 上）。
    """
    n = len(closes)
    wants_aux = _accepts_aux(fn)
    if wants_aux and aux is None:
        aux = _synthetic_aux(n)
    sig_full = list(_call(fn, closes, highs, lows, volumes, p, deltas, cvdns, aux=aux))
    ok, why = validate_output(sig_full, n)
    if not ok:
        return {"match": 0.0, "checked_bars": 0, "reason": why}

    k = max(200, n // 20)
    cuts = sorted({n - k, int(n * 0.3), int(n * 0.5), int(n * 0.7), int(n * 0.9)})
    cuts = [c for c in cuts if 1 <= c < n]
    worst, checked = 1.0, 0
    for c in cuts:
        aux_pre = {ak: av[:c] for ak, av in aux.items()} if aux is not None else None
        try:
            sig_pre = list(_call(fn, closes[:c], highs[:c], lows[:c], volumes[:c], p,
                                 deltas[:c] if deltas else None,
                                 cvdns[:c] if cvdns else None,
                                 aux=aux_pre))
        except Exception as e:  # noqa: BLE001 —— 截尾即越界，本身就是未来函数铁证
            return {"match": 0.0, "checked_bars": checked,
                    "reason": f"截尾@{c}执行失败(越界读未来): {type(e).__name__}: {e}"}
        ok, why = validate_output(sig_pre, c)
        if not ok:
            return {"match": 0.0, "checked_bars": checked, "reason": f"截尾段@{c}{why}"}
        same = sum(1 for i in range(c) if int(sig_pre[i]) == int(sig_full[i]))
        worst = min(worst, same / c)
        checked += c

    for ip in _probe_indices(closes, deltas, n):
        tail = n - ip - 1
        if tail <= 0:
            continue
        base_v = max(volumes[:ip + 1] or [1.0]) or 1.0
        c2 = list(closes[:ip + 1]) + [closes[ip] * 50.0] * tail
        h2 = list(highs[:ip + 1]) + [highs[ip] * 50.0] * tail
        l2 = list(lows[:ip + 1]) + [max(lows[ip] * 0.02, 1e-9)] * tail
        v2 = list(volumes[:ip + 1]) + [base_v * 50.0] * tail
        d2 = cv2 = aux2 = None
        if deltas is not None:
            amp = max((abs(x) for x in deltas[:ip + 1]), default=1.0) * 50.0
            d2 = list(deltas[:ip + 1]) + [amp] * tail
        if cvdns is not None:
            cv2 = list(cvdns[:ip + 1]) + [1.0] * tail
        if aux is not None:
            aux2 = {}
            for ak, av in aux.items():
                if ak == "utc_hour":
                    aux2[ak] = list(av[:ip + 1]) + [float((ip + 12 + j) % 24) for j in range(tail)]
                elif ak == "btc_ret":
                    aux2[ak] = list(av[:ip + 1]) + [0.08 if j % 2 == 0 else -0.08 for j in range(tail)]
                else:
                    aux2[ak] = list(av[:ip + 1]) + [0.01] * tail
        try:
            sig_alt = list(_call(fn, c2, h2, l2, v2, p, d2, cv2, aux=aux2))
        except Exception:  # noqa: BLE001 —— 扰动段不可算则跳过该探针
            continue
        ok, why = validate_output(sig_alt, n)
        if not ok:
            return {"match": 0.0, "checked_bars": checked, "reason": f"未来扰动段{why}"}
        checked += ip + 1
        diff = sum(1 for i in range(ip + 1) if int(sig_alt[i]) != int(sig_full[i]))
        if diff:
            # 注意：checked_bars 必须累计**全部已核验的 bar**（截尾段 + 探针段），
            # 不能只报当前探针前缀——否则下游"核验量是否充分"的断言会被误导
            # （tests/test_red_team_factor_adversarial.py::payload_6a 断言 >1000）。
            return {"match": round(max(0.0, 1.0 - diff / (ip + 1)), 4),
                    "checked_bars": checked,
                    "reason": f"未来扰动探针@{ip} 改写了过去 {diff} 根 bar 的信号（依赖未来数据）"}
    return {"match": worst, "checked_bars": checked, "reason": ""}


def perf_check(fn, n_bars=20000, params_dict=None):
    """性能预算：按 2 万根实测外推 10 万根耗时（用 schema 默认参数真实调用）。"""
    closes, highs, lows, volumes, deltas, cvdns = _synthetic(n_bars, seed=7)
    aux = _synthetic_aux(n_bars, seed=11) if _accepts_aux(fn) else None
    p = dict(params_dict or {})
    t0 = time.time()
    try:
        sig = _call(fn, closes, highs, lows, volumes, p, deltas, cvdns, aux=aux)
        validate_output(sig, n_bars)
    except Exception as e:  # noqa: BLE001
        return {"s_per_100k": 999.0, "reason": f"性能测试失败: {e}"}
    dt = time.time() - t0
    return {"s_per_100k": round(dt * 100000 / n_bars, 3), "reason": ""}


# ---------------- ③ 注册表 ----------------

def _registry_path():
    return os.path.join(signals_dir(), "registry.json")


def load_registry():
    try:
        with open(_registry_path(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save_registry(reg):
    tmp = _registry_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _registry_path())


def known(template):
    return template in load_registry()


def schema_bounds(template):
    """自定义信号的参数 schema → params.BOUNDS 同构列表 [(name,lo,hi,is_int)]。"""
    entry = load_registry().get(template) or {}
    out = []
    for p in entry.get("params") or []:
        try:
            out.append((p["name"], float(p["low"]), float(p["high"]), bool(p.get("is_int", True))))
        except (KeyError, TypeError, ValueError):
            continue
    return out


_REAL_SAMPLE_CACHE = {}

# 隔离区子目录名（与 governance.QUARANTINE_SUBDIR、scripts/quarantine_lookahead.py 保持一致）
QUARANTINE_SUBDIR = "_quarantined_lookahead"

def default_real_sample(symbol="BTCUSDT", tf="5m", n=1200):
    """尽力取一段真实行情收盘价，用于在真实数据上复算因果门。

    背景：register() 的 real_match 分支一直存在但**从不执行**——所有调用方都没传
    sample_closes，registry.json 里 872 条记录 real_match 全为 None，等于"真实数据
    因果复核"这层保险从未生效。此处提供进程内缓存的兜底取样，让既有调用方零改动
    受益；取不到数据则诚实返回 None（不伪造）。
    """
    key = f"{symbol}@{tf}"
    if key in _REAL_SAMPLE_CACHE:
        return _REAL_SAMPLE_CACHE[key]
    out = None
    try:
        import config as _cfg
        import csv as _csv
        path = os.path.join(str(getattr(_cfg, "D_DATA")), "crypto_perp", tf, f"{symbol}.csv")
        if os.path.exists(path):
            closes = []
            with open(path, encoding="utf-8") as fh:
                for row in _csv.DictReader(fh):
                    c = row.get("close")
                    if c not in (None, ""):
                        closes.append(float(c))
                    if len(closes) >= n:
                        break
            out = closes if len(closes) > 600 else None
    except Exception:  # noqa: BLE001 —— 取不到就当没有，绝不影响注册主流程
        out = None
    _REAL_SAMPLE_CACHE[key] = out
    return out


def quarantined_names():
    """已隔离因子的名字集合（被隔离 == 永久禁用，任何引用都必须硬否决）。

    2026-09-11 补漏：先前只把因子移出 registry.json，但**选择面**（factor_eval.json
    的 active_factors、factors.json 台账、ceo_controls.factor_paused）未同步清理，
    导致 `taker_exhaustion_snapback_v1_v1` 仍被 `_candidate_factor_pool()` 选中并
    组合进新策略——隔离形同虚设（该缺口由 tests/test_owner_channel 实测暴露）。
    """
    names = set()
    try:
        qdir = os.path.join(signals_dir(), QUARANTINE_SUBDIR)
        if os.path.isdir(qdir):
            for fn in os.listdir(qdir):
                if fn.endswith(".py"):
                    names.add(fn[:-3])
    except Exception:  # noqa: BLE001
        pass
    try:
        import json as _json
        import config as _cfg
        led = os.path.join(str(getattr(_cfg, "D_EVOLUTION")), "governance_ledger.json")
        if os.path.exists(led):
            with open(led, encoding="utf-8") as fh:
                for rec in _json.load(fh) or []:
                    if str(rec.get("action", "")).startswith("quarantine"):
                        for n in (rec.get("target") or []):
                            names.add(str(n).split("@")[0])
    except Exception:  # noqa: BLE001
        pass
    return names


def register(name, code, param_schema, meta=None, sample_closes=None):
    """提案 → 三道门（受限编译/因果双算/性能预算）→ 版本化落盘注册表。

    sample_closes 可选：提供真实收盘价序列时因果门在真实数据上再跑一遍。"""
    meta = meta or {}
    if not NAME_RE.match(name or ""):
        return None, f"信号名非法({name!r})：小写字母开头，3~31 位 [a-z0-9_]"
    for p in param_schema or []:
        if not isinstance(p, dict) or not p.get("name") \
                or float(p.get("low", 0)) >= float(p.get("high", 1)):
            return None, f"参数 schema 非法: {p!r}（需 name/low/high，且 low<high）"
        # P2：cvd_norm 实测 p99≈0.06，阈值 >0.10 的默认值必致 0 交易
        if p.get("name") in ("cvd_thr", "cvd_thresh", "cvd_th") \
                and float(p.get("default", 0) or 0) > 0.10:
            return None, (f"{p['name']} 默认值 {p.get('default')} 超过 cvd_norm 实测 p99≈0.06，"
                          "必然 0 交易；请取 0.02~0.06（2026-08-27 P2 监管指令）")
    try:
        fn = compile_signal(code)
    except ValueError as e:
        return None, str(e)

    closes, highs, lows, volumes, deltas, cvdns = _synthetic()
    defaults = {p["name"]: p.get("default", p["low"]) for p in param_schema}

    # ① 静态 AST 污点分析（注册硬门）：确定性、与行情无关。
    try:
        viol = future_index_violations(ast.parse(code))
    except SyntaxError:
        viol = []
    if viol:
        return None, (f"前视硬拦截(静态)：信号引用了未来数据 {', '.join(viol[:4])}"
                      "（引擎只允许使用截至当前 bar 的数据；如需确认形态请顺延到"
                      "已闭合 bar，例如用 i-1 放量 + i 收盘确认）")

    # ② 运行时读取护栏：与分支/数据无关，任何实际执行的未来读取立即暴露。
    aux_syn = _synthetic_aux(len(closes)) if _accepts_aux(fn) else None
    ok_g, detail_g = runtime_guard_check(code, closes, highs, lows, volumes,
                                         deltas, cvdns, defaults, aux=aux_syn)
    if not ok_g:
        return None, f"前视硬拦截(运行时护栏)：{detail_g}"

    # ③ 双算门（截尾 + 扰动探针）：只用于兜住"全序列统计"类泄漏。
    #    已知局限：对 off-by-one 前向读取灵敏度极低（每探针仅 1 根 bar），
    #    故它**不是**主要防线，①②才是。
    gate = causality_check(fn, closes, highs, lows, volumes, defaults, deltas, cvdns, aux=aux_syn)
    if gate["match"] < 1.0:
        return None, f"因果门未过(一致率{gate['match']:.1%})：信号依赖了未来数据 {gate.get('reason','')}"
    # 真实数据因果门：调用方未显式提供时，兜底取一段真实收盘价复算（c1122 事故后接线，
    # 此前 real_match 恒为 None = 该层保险从未生效）。
    if not sample_closes:
        sample_closes = default_real_sample()
    if sample_closes and len(sample_closes) > 600:
        s2 = [float(c) for c in sample_closes]
        h2 = [c * 1.001 for c in s2]
        l2 = [c * 0.999 for c in s2]
        v2 = [1000.0] * len(s2)
        d2, c2 = _flow_series(s2, v2)
        a2 = _synthetic_aux(len(s2), seed=19) if _accepts_aux(fn) else None
        gate2 = causality_check(fn, s2, h2, l2, v2, defaults, d2, c2, aux=a2)
        if gate2["match"] < 1.0:
            return None, (f"真实数据因果门未过(一致率{gate2['match']:.1%})："
                          f"信号依赖了未来数据 {gate2.get('reason','')}")
        gate = {**gate, "real_match": gate2["match"]}
    perf = perf_check(fn, params_dict=defaults)
    if perf["s_per_100k"] > PERF_BUDGET_S_PER_100K:
        return None, (f"性能超预算({perf['s_per_100k']}s/10万根 > "
                      f"{PERF_BUDGET_S_PER_100K}s)：请改用增量/滑动计算，勿逐 bar 重扫全史")

    reg = load_registry()
    version = 1 + max([int(k.rsplit("_v", 1)[1]) for k in reg
                       if k.startswith(name + "_v") and k.rsplit("_v", 1)[1].isdigit()] or [0])
    key = f"{name}_v{version}"
    fname = key + ".py"
    with open(os.path.join(signals_dir(), fname), "w", encoding="utf-8") as f:
        f.write(code)
    sig_args = 8 if _accepts_aux(fn) else (7 if _pos_arity(fn) >= 7 else 5)
    reg[key] = {"file": fname, "params": param_schema,
                "sig_args": sig_args,
                "market_state": str(meta.get("market_state", "未标注")),
                "invalidation": str(meta.get("invalidation", "未标注")),
                "rationale": str(meta.get("rationale", ""))[:300],
                "cycle": meta.get("cycle"), "at": now_iso(),
                "gate": {"causality_match": gate["match"], "checked_bars": gate["checked_bars"],
                         "real_match": gate.get("real_match"), "s_per_100k": perf["s_per_100k"]}}
    _save_registry(reg)
    _CACHE.pop(key, None)
    return reg[key], key


_CACHE = {}


def load_signal(template):
    """按注册表加载已注册信号（进程内缓存；未知模板抛 KeyError 保持引擎原语义）。"""
    if template in _CACHE:
        return _CACHE[template]
    entry = load_registry().get(template)
    if not entry:
        raise KeyError(f"未知信号模板: {template}")
    path = os.path.join(signals_dir(), entry["file"])
    with open(path, encoding="utf-8") as f:
        fn = compile_signal(f.read())
    _CACHE[template] = fn
    return fn
