# -*- coding: utf-8 -*-
"""D-072 机械锁：把「llm_backup 包装器签名与 llm.chat 完全一致」从承诺变成断言。

缘起：`llm_backup._chat_with_backup` 的 docstring 两次撒谎，两次都造成生产故障：
  · D-060（2026-09-24）：`llm.chat` 增 `model=`，壳未同步 ⇒ TypeError ×3，
    连烧两日 D-060 日闸（cycle 21:50 / 2466 两次 self_improve_exec_fail）。
  · D-072（2026-09-28）：`llm.chat` 增 `reasoning=`，壳仍未同步
    ⇒ `logs/agent.log` 550 次 `unexpected keyword argument 'reasoning'`
    （首 09-27 12:45:02，末 09-28 16:30:11，仍在每轮发生），每次白烧一次 LLM 调用。

根因不是"漏改一个参数"，而是**没有任何东西核对那句 docstring**。
本文件提供那个东西：任何一方给 `llm.chat` 加工参而忘了同步壳（或反过来），
本文件立即红。

**本文件必须在 monkey-patch 生效的环境下才断言真实形态** ——
`llm.chat` 会被 `llm.chat = _chat_with_backup` 覆盖，
所以断言对象是 `llm_backup._orig_chat`（打补丁前抓下来的原函数），
它才是"原函数"的真身。
"""
import inspect
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for _p in (AGENT, os.path.join(AGENT, "nodes")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# ⚠️ **必须在 import llm / llm_backup 之前**把状态目录重定向到临时区。
# `llm_backup.py:29` 在**模块级**算出 `_CIRCUIT_PATH = D_STATE/llm_circuit.json`，
# 且 import 过程本身就会落盘（`[llm_backup] D-017 备用LLM通道已挂载` 那行附近）。
# 本文件是**全套件第一个 `import llm_backup` 的测试** ⇒ 不重定向就会写生产真
# `state/llm_circuit.json`，被闸门 15（`test_zz_no_writes_to_runtime_dirs`）当场抓住：
#   实测我加上本文件后 807→813 tests，该闸门由绿转红，点名 `state\llm_circuit.json`。
# **不弱化闸门，改测试的重定向** —— 闸门是对的，是我引入了副作用。
_SANDBOX_STATE = tempfile.mkdtemp(prefix="d072_state_")
import config  # noqa: E402

config.D_STATE = _SANDBOX_STATE          # 必须在 llm / llm_backup 之前
try:
    import llm        # noqa: E402
    import llm_backup  # noqa: E402
finally:
    pass


def tearDownModule():
    shutil.rmtree(_SANDBOX_STATE, ignore_errors=True)


def params_of(fn):
    """参数名集合（不含 *args/**kwargs 哨兵）。"""
    return {p.name for p in inspect.signature(fn).parameters.values()
            if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)}


class TestBackupWrapperSignatureMatchesOriginal(unittest.TestCase):

    def test_wrapper_accepts_exactly_the_original_params(self):
        """**核心锁**：壳的参数名集合必须与原函数**逐一相等**（多一个少一个都红）。"""
        orig = params_of(llm_backup._orig_chat)
        wrap = params_of(llm_backup._chat_with_backup)
        self.assertEqual(
            wrap, orig,
            "llm_backup._chat_with_backup 的参数与原函数不一致：\n"
            "  壳多出: %s\n  壳缺少: %s\n"
            "  （这正是 D-060 model= 与 D-072 reasoning= 两次故障的形状）"
            % (sorted(wrap - orig), sorted(orig - wrap)))

    def test_reasoning_is_accepted_and_defaulted(self):
        """D-072 的直接回归锁。"""
        self.assertIn("reasoning", params_of(llm_backup._chat_with_backup))
        sig = inspect.signature(llm_backup._chat_with_backup)
        self.assertIn("reasoning", sig.parameters)
        self.assertEqual(sig.parameters["reasoning"].default, "deep",
                         "reasoning 默认值必须与 llm.chat 一致（当前 llm.chat 默认 'deep'）")

    def test_every_orig_chat_call_forwards_reasoning(self):
        """壳内**每一处** `_orig_chat(...)` 都必须转发 `reasoning=`。

        只加参数不加转发 = 静默丢约束（铁律 14），同样算失败。

        用 **AST** 判定，不用字符串计数 —— 第一版用 `src.count()`，
        把 docstring 里提到的 `reasoning=` 也数了进去（4 vs 6 的假失败），
        那正是本项目反复吃的亏：用字符串匹配代替结构判定。
        """
        import ast
        tree = ast.parse(inspect.getsource(llm_backup._chat_with_backup))
        calls = [n for n in ast.walk(tree)
                 if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name)
                 and n.func.id == "_orig_chat"]
        self.assertGreaterEqual(len(calls), 4,
                                "预期至少 4 处 _orig_chat 调用（见函数体）")
        missing = [c.lineno for c in calls
                   if not any(kw.arg == "reasoning" for kw in c.keywords)]
        self.assertEqual(missing, [],
                         "第 %s 行的 _orig_chat 调用未转发 reasoning= "
                         "⇒ 静默丢预算约束（铁律 14）" % missing)

    def test_backup_path_logs_reasoning_loss(self):
        """降级必须可见：备用链兑现不了 `reasoning` 时必须**记日志**（铁律 14）。"""
        self.assertIn("BACKUP_REASONING_UNSUPPORTED",
                      inspect.getsource(llm_backup._try_backup))

    def test_wrapper_docstring_does_not_claim_bare_identity(self):
        """防复发：docstring 提到"签名一致"时，必须同时引用机械锁。

        否则"承诺"又会退化成"没人核对的承诺"。
        """
        doc = llm_backup._chat_with_backup.__doc__ or ""
        if "签名与原函数完全一致" in doc:
            self.assertIn("test_backup_wrapper_signature", doc,
                          "docstring 声称签名一致，却没指向核对它的机械锁")

    def test_original_still_accepts_reasoning(self):
        """兜底：若哪天 D-065 的 reasoning 被撤掉，本锁会提醒同步改这里。"""
        self.assertIn("reasoning", params_of(llm_backup._orig_chat),
                      "原函数 llm.chat 已无 reasoning= —— 壳与机械锁需同步复核")


if __name__ == "__main__":
    unittest.main(verbosity=2)
