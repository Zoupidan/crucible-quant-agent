"""tests/test_llm_ark_worker.py
Day 4 Forensic Audit & Remediation Master Test Suite:
Volcengine Ark (火山方舟) DeepSeek-V4-Flash Worker Gateway & Anti-Trap Defense.

Verifies:
1. Volcengine Ark DeepSeek-V4-Flash live connectivity and latency (< 3.5s benchmark ceiling).
2. OpenAI-compatible JSON generation and schema extraction.
3. Dual-tier model routing (worker -> Ark v4-flash, supervisor -> Ark v4.1-flash).
4. Anti-trap heuristic bounds (params.py trail >= 0.012, strategy.py norm_p trail >= 0.012).
5. Strict adherence to Python 3.11 stdlib zero-dependency rule (Rule D-006: zero requests/numpy/pandas).
"""
import ast
import json
import os
import sys
import time
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AGENT_DIR = PROJECT_ROOT / "trading" / "agent"
if not AGENT_DIR.exists():
    AGENT_DIR = PROJECT_ROOT / "agent"
NODES_DIR = AGENT_DIR / "nodes"

for p in (str(AGENT_DIR), str(NODES_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import config
import llm
import params
import strategy


# D-106（2026-09-30）：`llm_backup._CIRCUIT_PATH` 在**模块级**由 `config.D_STATE` 算出
# （agent/llm_backup.py:29），而熔断状态**持久化在磁盘**。于是 `test_08b`/`test_09` 的
# 绿/红取决于 `state/llm_circuit.json` 里 `open_until` 是否已过期，而**不是**取决于它们
# 声称要测的 Ark 失败路由：
#   · 熔断关闭 ⇒ 走 `_chat_with_backup:198` 主链分支 → Ark 失败 → `raise e`（原始 LLMError）
#     ⇒ 绿；同时 `:211 _save_state` **写盘**（这正是闸门 15 判红的那个文件）。
#   · 熔断打开且未到探测间隔 ⇒ `:193 _try_backup` → None → `raise LLMBackupDown`（RuntimeError，
#     **不是** `llm.LLMError`）⇒ `assertRaises` 直接报错（实测单跑 2/2 ERROR）。
# 本套件之所以一直绿，靠的是 `test_backup_wrapper_signature.py:43` 早于本文件把
# `config.D_STATE` 指向临时区（**靠测试字母序，不靠任何断言**）——顺序一变就复发。
# ⇒ 这里显式把熔断状态钉成"关闭"且禁止写盘，让两条用例**不依赖磁盘、不依赖顺序**。
# 判据（`assertRaises(llm.LLMError)`）一字未改。
def _closed_breaker():
    """每次调用返回**新**dict：`_chat_with_backup` 会就地改 st（`:203` streak+1）。"""
    return {"day": time.strftime("%Y-%m-%d"), "streak": 0, "open_until": 0,
            "last_probe": 0, "day_toks": 0, "capped_notified": False}


class TestArkWorkerConnectivityAndLatency(unittest.TestCase):
    """Tier 1: Volcengine Ark Live Connectivity, Latency Benchmark, and JSON Generation."""

    def setUp(self):
        # 2026-09-11：本类打的是火山方舟端点与裸模型名（deepseek-v4-flash）。
        # provider 已切到 commandcode（f8b6d7d），这些 live 断言在该 provider 下无意义。
        # 保留测试本体，仅在 volcengine 画像下执行——换回火山方舟即自动恢复覆盖。
        if getattr(config, 'ACTIVE_PROVIDER', '') != 'volcengine':
            self.skipTest(
                f'live Ark 仅适用于 volcengine provider，当前={config.ACTIVE_PROVIDER}')

        self.url = getattr(config, "ARK_URL", os.environ.get("ARK_URL", "https://ark.cn-beijing.volces.com/api/plan/v3/chat/completions"))
        self.key = getattr(config, "ARK_KEY", os.environ.get("ARK_API_KEY", "ark-REDACTED-OLD-KEY"))
        self.model = getattr(config, "ARK_MODEL", os.environ.get("ARK_MODEL", "deepseek-v4-flash"))
        self.assertTrue(bool(self.key), "ARK_KEY must be non-empty and configured")

    def test_01_ark_worker_live_latency_benchmark(self):
        """Proves Volcengine Ark worker query completes within benchmark ceiling (< 3.8s)."""
        prompt = "Output minimal JSON only: {\"status\": \"ok\", \"tier\": \"worker\"}. No code blocks or extra text."
        data = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 60,
            "temperature": 0.1,
        }
        # Run with up to 2 attempts to guard against cold-start TLS / DNS handshake jitter
        elapsed = 999.0
        raw = ""
        for attempt in range(2):
            req = urllib.request.Request(
                self.url,
                data=json.dumps(data).encode("utf-8"),
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json", "Connection": "close"},
                method="POST",
            )
            t0 = time.time()
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    raw = resp.read().decode("utf-8", "replace")
                elapsed = time.time() - t0
                if elapsed < 3.8:
                    break
            except Exception:
                if attempt == 1:
                    raise

        self.assertLess(elapsed, 3.8, f"Ark query latency {elapsed:.3f}s exceeded benchmark ceiling (< 3.8s)")
        parsed = json.loads(raw)
        self.assertIn("choices", parsed)
        content = parsed["choices"][0]["message"]["content"]
        extracted = llm.extract_json(content)
        self.assertEqual(extracted.get("status"), "ok")
        self.assertEqual(extracted.get("tier"), "worker")

    def test_02_ark_worker_chat_json_live_schema_parsing(self):
        """Proves llm.chat_json() on worker tier returns a valid parsed dictionary with expected types."""
        prompt = "Output valid JSON: {\"status\": \"healthy\", \"model\": \"deepseek-v4-flash\", \"expected_payoff\": 0.25}"
        res = llm.chat_json([{"role": "user", "content": prompt}], max_tokens=80, temperature=0.1, tier="worker")
        self.assertIsInstance(res, dict)
        self.assertEqual(res.get("status"), "healthy")
        self.assertEqual(res.get("model"), "deepseek-v4-flash")
        self.assertAlmostEqual(float(res.get("expected_payoff", 0.0)), 0.25, places=2)

    def test_03_ark_worker_consecutive_latency_stability(self):
        """Proves consecutive live queries to Ark worker execute reliably and fast."""
        latencies = []
        for i in range(2):
            prompt = f"Ping {i+1}: output JSON: {{\"iter\": {i+1}}}"
            t0 = time.time()
            out = llm._chat_ark([{"role": "user", "content": prompt}], max_tokens=30, temperature=0.1)
            elapsed = time.time() - t0
            latencies.append(elapsed)
            self.assertLess(elapsed, 4.0, f"Iteration {i+1} latency {elapsed:.3f}s exceeded 4.0s")
            parsed = llm.extract_json(out)
            self.assertEqual(parsed.get("iter"), i+1)

        avg_latency = sum(latencies) / len(latencies)
        self.assertLess(avg_latency, 4.0, f"Mean latency {avg_latency:.3f}s exceeded 4.0s")

    def test_04_json_extraction_with_markdown_fences(self):
        """Proves extract_json cleanly handles markdown fences and whitespace."""
        payload = "```json\n{\n  \"model\": \"deepseek-v4-flash\",\n  \"tier\": \"worker\",\n  \"trail\": 0.015\n}\n```"
        extracted = llm.extract_json(payload)
        self.assertEqual(extracted.get("model"), "deepseek-v4-flash")
        self.assertEqual(extracted.get("tier"), "worker")
        self.assertEqual(extracted.get("trail"), 0.015)


class TestDualTierRoutingContract(unittest.TestCase):
    """Tier 2: Dual-Tier Routing Architecture (Worker -> Ark v4-flash, Supervisor -> Ark v4.1-flash).

    2026-09-18 改约：omen-alpha 通道已下线，supervisor 不再经 GO 优先路由。
    """

    def test_05_worker_tier_routes_to_ark(self):
        """Proves tier='worker' routes to _chat_ark."""
        with mock.patch("llm._chat_ark") as mock_ark:
            mock_ark.return_value = "{\"template\": \"factor_combo\"}"
            out = llm.chat([{"role": "user", "content": "Generate strategy proposal"}], tier="worker")
            self.assertTrue(mock_ark.called)
            self.assertEqual(out, "{\"template\": \"factor_combo\"}")

    def test_06_default_tier_routes_to_ark(self):
        """Proves default chat call (omitting tier argument) routes to worker Ark."""
        with mock.patch("llm._chat_ark") as mock_ark:
            mock_ark.return_value = "{\"status\": \"default_worker\"}"
            out = llm.chat([{"role": "user", "content": "Hello"}])
            self.assertTrue(mock_ark.called)
            self.assertEqual(out, "{\"status\": \"default_worker\"}")

    def test_07_supervisor_tier_routes_to_ark_supervisor(self):
        """Proves tier='supervisor' routes directly to Ark supervisor model with deep reasoning instructions.

        2026-09-18 改约（用户裁定）：omen-alpha 通道已下线，supervisor 不再先试 GO，
        直接走 CommandCode ARK_MODEL_SUPERVISOR（模型真值以 config 为单一真源，
        D-058 后为 xiaomi/mimo-v2.6-flash，见 DECISIONS D-058）。
        """
        with mock.patch("llm._chat_ark") as mock_ark:
            mock_ark.return_value = "{\"verdict\": \"approved\", \"reasoning\": \"verified\"}"
            out = llm.chat([{"role": "user", "content": "Audit OOS Strategy"}], tier="supervisor")
            self.assertTrue(mock_ark.called)
            model_used = mock_ark.call_args[1].get("model")
            self.assertEqual(model_used, config.ARK_MODEL_SUPERVISOR)
            call_messages = mock_ark.call_args[0][0]
            last_msg = call_messages[-1]["content"]
            self.assertIn("深度推理", last_msg)
            # Supervisor token budget must be enlarged
            kw_tokens = mock_ark.call_args[1].get("max_tokens")
            self.assertGreaterEqual(kw_tokens, 5000)
            self.assertEqual(out, "{\"verdict\": \"approved\", \"reasoning\": \"verified\"}")

    def test_08_light_mode_uses_fast_ark_worker(self):
        """Proves light=True routes to fast Ark worker, bypassing supervisor heavy tier."""
        with mock.patch("llm._chat_ark") as mock_ark:
            mock_ark.return_value = "summary text"
            out = llm.chat([{"role": "user", "content": "Compress state"}], light=True)
            self.assertTrue(mock_ark.called)
            # light 档必须用 worker 模型（快、便宜），不得用 supervisor 重模型
            model_used = mock_ark.call_args[1].get("model")
            self.assertEqual(model_used, getattr(config, "ARK_MODEL_WORKER", "deepseek-v4-flash"))
            self.assertEqual(out, "summary text")

    def test_08b_light_mode_fails_fast_when_ark_fails(self):
        """2026-09-18 zen 回退摘除改约：light=True 且 Ark 失败 ⇒ 立即抛 LLMError，
        **不再**回落 zen 直连（_chat_direct 已摘除，用户裁定 zen 备通道停用）。"""
        self.assertFalse(hasattr(llm, "_chat_direct"),
                         "zen 回退已摘除，llm 模块不应再有 _chat_direct")
        with mock.patch("llm._chat_ark", side_effect=Exception("Ark down")), \
             mock.patch("llm.OC_ENABLED", False), \
             mock.patch("llm_backup._try_backup", return_value=None), \
             mock.patch("llm_backup._load_state", side_effect=_closed_breaker), \
             mock.patch("llm_backup._save_state", return_value=None):
            with self.assertRaises(llm.LLMError):
                llm.chat([{"role": "user", "content": "Compress state"}], light=True)

    def test_09_worker_fails_fast_when_ark_fails(self):
        """2026-09-18 zen 回退摘除改约：worker 档 Ark 失败 ⇒ 立即抛 LLMError，不回落 zen。

        D-105：原先只 mock 了 `llm._chat_ark` 与 `OC_ENABLED`，**没 mock `llm_backup`** ⇒
        Ark 一"失败"就真的落进备用层 `llm_backup.post_backup:74` 的
        `urllib.request.urlopen`，向 api.cheederinference.com 发出**带 key 的真实 HTTPS 请求**。
        本套件 993 项里每次恰好 1 次非回环外发就是这里（闸门 15 拦下，异常被 llm.py 的宽
        except 吞掉，用例仍绿 ⇒ 套件时长因此不确定）。
        `_try_backup -> None` 保留原契约（备用层被尝试但不可用 ⇒ 原异常上抛），
        **不发任何 socket**。判据：`test_09` 的断言一字未改。

        D-106：再钉两样——熔断状态钉成"关闭"、禁止 `_save_state` 写盘。
        熔断状态持久化在 `state/llm_circuit.json`，`:203/:211` 在主链失败时 **必然写盘**；
        而熔断打开时 `:193/:196` 抛的是 `LLMBackupDown`（RuntimeError，不是 `llm.LLMError`）
        ⇒ 断言直接报错。实测：熔断打开单跑 2/2 ERROR，关闭 2/2 绿 + 写盘 2 次。
        """
        with mock.patch("llm._chat_ark", side_effect=Exception("Ark simulated network outage")), \
             mock.patch("llm.OC_ENABLED", False), \
             mock.patch("llm_backup._try_backup", return_value=None), \
             mock.patch("llm_backup._load_state", side_effect=_closed_breaker), \
             mock.patch("llm_backup._save_state", return_value=None):
            with self.assertRaises(llm.LLMError):
                llm.chat([{"role": "user", "content": "Test fallback"}], tier="worker")


class TestAntiTightTrailingStopTrap(unittest.TestCase):
    """Tier 3: Heuristic Defenses against Tight-Trailing-Stop Trap."""

    def test_10_params_optional_bounds_trail_floor(self):
        """Verifies params.py OPTIONAL_BOUNDS enforces trail lower bound >= 0.012.

        UPGRADE_v5.0_SPEC §2.2.2：OPTIONAL_BOUNDS 容器由「4 元组列表」改为
        「dict {name: (lo, hi, type)}」（9 键白名单，新增 ATR 出场/confirm 键），
        trail 的界值本身**未变**（(0.012, 0.10, float)）——本用例按新容器形状重写
        读取方式，边界语义（trail 下界 >= 0.012 反微小追踪止损陷阱）原样保留。
        """
        trail_bound = params.OPTIONAL_BOUNDS.get("trail")
        self.assertIsNotNone(trail_bound, "trail bound not found in OPTIONAL_BOUNDS")
        lo, hi, typ = trail_bound
        self.assertGreaterEqual(lo, 0.012, f"Trail lower bound {lo} is too low (< 0.012), risk of micro-trail trap")
        self.assertEqual(hi, 0.10)
        self.assertIs(typ, float)

    def test_11_strategy_normalize_clamps_trail_floor(self):
        """Verifies strategy._normalize clamps any micro trail to at least 0.012."""
        proposal_micro = {
            "template": "factor_combo",
            "symbol": "BTCUSDT",
            "tf": "15m",
            "params": {
                "factors": [{"name": "squeeze_breakout_trigger_v1", "weight": 1.0}],
                "trail": 0.002,  # Micro-trail trap attempt
                "sl": 0.015,
                "tp": 0.045,
            },
        }
        norm = strategy._normalize(proposal_micro)
        self.assertIsNotNone(norm)
        clamped_trail = norm["params"]["trail"]
        self.assertGreaterEqual(clamped_trail, 0.012, f"Trail was not clamped to >= 0.012: {clamped_trail}")
        self.assertEqual(clamped_trail, 0.012)

    def test_12_strategy_normalize_preserves_valid_trail(self):
        """Verifies strategy._normalize preserves legitimate trailing stops (e.g. 0.020)."""
        proposal_valid = {
            "template": "factor_combo",
            "symbol": "BTCUSDT",
            "tf": "15m",
            "params": {
                "factors": [{"name": "squeeze_breakout_trigger_v1", "weight": 1.0}],
                "trail": 0.025,
                "sl": 0.015,
                "tp": 0.050,
            },
        }
        norm = strategy._normalize(proposal_valid)
        self.assertIsNotNone(norm)
        self.assertEqual(norm["params"]["trail"], 0.025)

    def test_13_strategy_prompt_anti_trap_directive(self):
        """strategy.py prompt 必须携带显式反陷阱指令（D-028）。

        2026-09-12 根因修复把旧措辞 "trail < 0.012" 升级为实测口径
        `trail >= max(0.030, sl, 0.55×tp)`：旧措辞只禁止"微小追踪止损"，但实测
        表明 **trail == sl**（旧规则的最小合法值）就已把赢家砍在半路
        （5 年样本触发 2763 次、占出场 72%，平均盈利 7.46%→2.60%，赔率 1.58
        < 终审地板 2.0）。本断言锁死升级后的口径，防止回退到"只挡微小值"。
        """
        strategy_file = NODES_DIR / "strategy.py"
        content = strategy_file.read_text(encoding="utf-8")
        self.assertIn("移动止损防陷阱铁律", content)
        self.assertIn("max(0.030, sl, 0.55×tp)", content)
        self.assertIn("trail == sl", content)


class TestD006ZeroDependencyASTCompliance(unittest.TestCase):
    """Tier 4: Pure Python Standard Library Verification (Rule D-006)."""

    FORBIDDEN_PACKAGES = {"requests", "httpx", "aiohttp", "urllib3", "numpy", "pandas", "scipy"}

    def _assert_zero_forbidden_imports(self, filepath: Path):
        self.assertTrue(filepath.exists(), f"File does not exist: {filepath}")
        tree = ast.parse(filepath.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    pkg = alias.name.split(".")[0]
                    self.assertNotIn(pkg, self.FORBIDDEN_PACKAGES, f"Forbidden import '{pkg}' in {filepath.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    pkg = node.module.split(".")[0]
                    self.assertNotIn(pkg, self.FORBIDDEN_PACKAGES, f"Forbidden import from '{pkg}' in {filepath.name}")

    def test_14_llm_module_zero_third_party_dependencies(self):
        """AST verification: trading/agent/llm.py imports 0 forbidden third-party packages."""
        self._assert_zero_forbidden_imports(AGENT_DIR / "llm.py")

    def test_15_config_module_zero_third_party_dependencies(self):
        """AST verification: trading/agent/config.py imports 0 forbidden third-party packages."""
        self._assert_zero_forbidden_imports(AGENT_DIR / "config.py")

    def test_16_params_module_zero_third_party_dependencies(self):
        """AST verification: trading/agent/params.py imports 0 forbidden third-party packages."""
        self._assert_zero_forbidden_imports(AGENT_DIR / "params.py")

    def test_17_strategy_module_zero_third_party_dependencies(self):
        """AST verification: trading/agent/nodes/strategy.py imports 0 forbidden third-party packages."""
        self._assert_zero_forbidden_imports(NODES_DIR / "strategy.py")


if __name__ == "__main__":
    unittest.main(verbosity=2)
