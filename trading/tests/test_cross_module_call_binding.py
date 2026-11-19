"""跨模块调用签名绑定回归（2026-09-13 事故护栏）。

背景（真实事故）：commit e4c0b46 在 `nodes/evolve.py:459-460` 调用了
``_prune_files(..., suffix=".json")``，而 `nodes/evolve_pop.py:187` 的定义是
``_prune_files(base, keep, pattern=...)``——调用点与定义从未碰面。该异常抛在
`evolve.run()` 函数体顶层，导致 evolve 节点每轮必崩、`cycle` 永久停摆，
且 `tests/test_cleanup_pruning.py` 只直接调 helper（用正确的 `pattern=`），
从不执行 `evolve.run()`，因此测试全绿而生产全崩。

本测试用**纯 AST**（不 import 任何业务模块，避免副作用）扫描
`agent/*.py` 与 `agent/nodes/*.py` 的全部跨模块调用，把"实参无法绑定到形参"
的调用找出来。任何一处不匹配 = 一行必然抛 TypeError 的死代码。

覆盖三类真实错误：
  ① 传了定义里不存在的关键字参数（本次事故）；
  ② 位置实参多于形参容量（且无 *args）；
  ③ 有默认值的必填 keyword-only 形参未被传入。

保守策略：含 `*args`/`**kwargs` 展开的调用、跨作用域同名歧义的导入一律跳过，
只报"确定会炸"的调用（宁可漏报不误报）。
"""
import ast
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
NODES = os.path.join(AGENT, "nodes")


def _iter_sources():
    for base in (AGENT, NODES):
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if name.endswith(".py"):
                yield os.path.join(base, name)


def _module_index():
    """模块名 → 文件路径（agent/ 与 agent/nodes/ 均在 sys.path 上，故按 basename 索引）。"""
    idx = {}
    for path in _iter_sources():
        idx.setdefault(os.path.basename(path)[:-3], path)
    return idx


def _toplevel_defs(path):
    """模块顶层 def 的形参画像。返回 {name: (positional_names, has_vararg, kwonly_required, has_kwarg)}。"""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    out = {}
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        a = node.args
        positional = [x.arg for x in list(a.posonlyargs) + list(a.args)]
        # D134：关键字实参的合法集合 = 位置形参 ∪ **keyword-only 形参**。
        # 旧实现只把 positional 当合法集，导致 `f(..., *, source)` 这类合法调用被误报
        # “unexpected keyword argument”（与本文档“实参无法绑定到形参”相反）。
        kwonly_all = [x.arg for x in a.kwonlyargs]
        kwonly_required = [x.arg for x, d in zip(a.kwonlyargs, a.kw_defaults) if d is None]
        out[node.name] = (positional, a.vararg is not None, kwonly_required,
                          a.kwarg is not None, kwonly_all)
    return out


def _import_map(tree):
    """收集模块内全部 import。同名指向不同目标时记为 None（歧义 → 跳过）。"""
    mapping = {}

    def _bind(local, target):
        if local in mapping and mapping[local] != target:
            mapping[local] = None  # 歧义
        else:
            mapping[local] = target

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level:  # 相对导入不参与
                continue
            mod = node.module
            for alias in node.names:
                if mod:
                    _bind(alias.asname or alias.name, (mod, alias.name))
        elif isinstance(node, ast.Import):
            for alias in node.names:
                _bind(alias.asname or alias.name.split(".")[0], (alias.name, None))
    return mapping


def scan_violations():
    mod_index = _module_index()
    defs_cache = {}
    violations = []
    for path in _iter_sources():
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        tree = ast.parse(src, filename=path)
        imp = _import_map(tree)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            if any(isinstance(a, ast.Starred) for a in node.args):
                continue
            if any(k.arg is None for k in node.keywords):
                continue  # **kwargs 展开
            callee = None
            if isinstance(node.func, ast.Name):
                callee = imp.get(node.func.id)
            elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                alias = imp.get(node.func.value.id)
                if alias and alias[1] is None:
                    callee = (alias[0], node.func.attr)
            if not callee:
                continue
            mod, func = callee
            if not func or mod not in mod_index:
                continue
            if mod not in defs_cache:
                try:
                    defs_cache[mod] = _toplevel_defs(mod_index[mod])
                except SyntaxError:
                    defs_cache[mod] = {}
            sig = defs_cache[mod].get(func)
            if not sig:
                continue  # 非顶层 def（方法/闭包/重导出）→ 不判
            positional, has_vararg, kwonly_required, has_kwarg, kwonly_all = sig
            n_pos = len(node.args)
            kw_names = [k.arg for k in node.keywords]
            problems = []
            if not has_kwarg:
                for name in kw_names:
                    if name not in positional and name not in kwonly_all:
                        problems.append(f"unexpected keyword argument '{name}'")
            if not has_vararg and n_pos > len(positional) and not has_kwarg:
                problems.append(
                    f"too many positional arguments (given {n_pos}, accepts {len(positional)})")
            for name in kwonly_required:
                if name not in kw_names and not has_kwarg:
                    problems.append(f"missing required keyword-only argument '{name}'")
            if problems:
                rel = os.path.relpath(path, ROOT).replace("\\", "/")
                violations.append(f"{rel}:{node.lineno} -> {mod}.{func}(): " + "; ".join(problems))
    return violations


class TestCrossModuleCallBinding(unittest.TestCase):
    def test_all_cross_module_calls_bind(self):
        violations = scan_violations()
        self.assertEqual(
            [], violations,
            "存在无法绑定到形参的跨模块调用（运行到该行必然 TypeError）：\n  "
            + "\n  ".join(violations))

    def test_scanner_actually_resolves_calls(self):
        """自检：扫描器必须真的解析到调用（否则上面的绿是假绿）。

        以本仓库已知存在的一处跨模块调用为锚点，确认扫描器有检出能力。
        """
        self.assertGreater(len(_module_index()), 20, "模块索引过小，扫描器可能失效")
        probe = os.path.join(NODES, "evolve.py")
        self.assertTrue(os.path.isfile(probe), "锚点文件缺失")
        with open(probe, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        imp = _import_map(tree)
        self.assertEqual(
            imp.get("_prune_files"), ("evolve_pop", "_prune_files"),
            "evolve.py 的 function-level `from evolve_pop import _prune_files` 未被解析")
        self.assertEqual(
            imp.get("_prune_dirs"), ("evolve_pop", "_prune_dirs"),
            "evolve.py 的 `_prune_dirs` 未被解析")
        # 反向自检：构造一次肯定违规的调用，扫描器必须报出来（防"永远返回空"的假绿）
        bad = ast.parse("from evolve_pop import _prune_files\n"
                        "_prune_files(1, 2, suffix='.json')\n")
        found = []
        imp_bad = _import_map(bad)
        for node in ast.walk(bad):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                callee = imp_bad.get(node.func.id)
                if callee:
                    sig = _toplevel_defs(os.path.join(NODES, "evolve_pop.py"))
                    positional, has_vararg, _kwonly, has_kwarg, kwonly_all = sig[callee[1]]
                    for k in node.keywords:
                        if not has_kwarg and k.arg not in positional and k.arg not in kwonly_all:
                            found.append(k.arg)
        self.assertEqual(found, ["suffix"], "扫描器对确定性违规调用失效")


if __name__ == "__main__":
    unittest.main()
