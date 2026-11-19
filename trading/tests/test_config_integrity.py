"""config 完整性回归测试（D-018 附带修复机制化 + D-020 批复①锁死）。

背景：2026-08-25 早间 D-015 部署曾丢失 config.RED_FLAG_METRICS（audit 连败 21 次）；
同日发现 D-014 批复①的 RISK_RULE["mdd_retire"] 键同样随基线漂移丢失——
evolve._drift_retire 的 MDD 退役分支 KeyError 被 except 吞掉而静默失效。
本文件把"配置引用机械化核查 + 关键决策键存在性 + 语义去重"全部锁死，
任何基线漂移在 CI/自测阶段即失败，不再依赖生产环境炸出来。

用例：
- test_config_attr_references_exist   全代码库 config.<ATTR> 引用逐一存在（D-018 机械化核查）
- test_risk_rule_keys_complete        RISK_RULE 含 max_trade_loss/consec_stop_breaker/mdd_retire
- test_red_flag_metrics_present       RED_FLAG_METRICS 存在且阈值为正（D-009 审查层红旗）
- test_templates_freeze_consistency   TEMPLATES 与 FROZEN_TEMPLATES 不相交且可解析（D-019/D-020）
- test_no_semantic_duplicate_specs    spec_key 忽略 rationale 与浮点尾差，双通道重复必坍缩（D-020①）
- test_normalize_blocks_frozen_genes  冻结基因顶层/combo 内层均被 _normalize 拒绝（D-019/D-020 补漏）
"""
import ast
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "agent")
for p in (AGENT, os.path.join(AGENT, "nodes")):
    if p not in sys.path:
        sys.path.insert(0, p)

import config     # noqa: E402  干净环境导入，BASE 指向仓库真值

# ==============================================================================
# 环境隔离纪律（2026-09-12 重写：消除**全部 import 期副作用**）
# ==============================================================================
# 历史缺陷：本模块原先在 **模块级** 改写 TRADING_HOME，靠 tearDownModule 还原。
# 该写法在 `unittest discover` 下是错的 —— discover() 会 **预先 import 全部
# test_*.py**，模块级改写因此在任何测试执行前即生效，而 tearDownModule 只在
# 本模块 suite 跑完时才触发，期间污染全局 config 派生路径。
# 现改为：模块级只做无害的 import 与真值快照，隔离动作收敛进 setUpModule。
_CONFIG_DERIVED = (
    "BASE", "D_KNOWLEDGE", "D_KNOWLEDGE_ENTRIES", "D_STRATEGIES", "D_BACKTESTS",
    "D_EVOLUTION", "D_DATA", "D_STATE", "D_LOGS", "D_OCWORK", "D_SIGNALS_CUSTOM",
    "D_DELIVER", "ALL_DIRS",
)
_CONFIG_SNAPSHOT = {k: getattr(config, k) for k in _CONFIG_DERIVED if hasattr(config, k)}
_REAL_SIGNALS_DIR = _CONFIG_SNAPSHOT["D_SIGNALS_CUSTOM"]

_ORIG_HOME = None
_ORIG_SIG = None
_TMP = None


def setUpModule():
    """本模块执行时才开始隔离运行区（零 import 期副作用）。"""
    global _ORIG_HOME, _ORIG_SIG, _TMP
    _ORIG_HOME = os.environ.get("TRADING_HOME")
    _ORIG_SIG = os.environ.get("SIGNALS_DIR")
    _TMP = tempfile.mkdtemp(prefix="cfgtest_")
    os.environ["TRADING_HOME"] = _TMP
    # 因子库目录必须钉在**仓库真实** signals_custom：本模块把 TRADING_HOME 隔离到
    # 临时目录以避免污染运行区（正确），但 config.D_SIGNALS_CUSTOM 随之指向空目录，
    # 会使 factor_exists 全线判假、strategy._normalize 误杀合法组合——本模块的
    # TestFrozenGeneBlocks 正向对照用例（依赖 alpha101_006_v1 等真实因子）将假失败。
    # 用 SIGNALS_DIR 显式指向真实库 = 与生产同构：运行区隔离，因子库可读。
    os.environ["SIGNALS_DIR"] = str(_REAL_SIGNALS_DIR)


def tearDownModule():
    if _ORIG_HOME is None:
        os.environ.pop("TRADING_HOME", None)
    else:
        os.environ["TRADING_HOME"] = _ORIG_HOME
    if _ORIG_SIG is None:
        os.environ.pop("SIGNALS_DIR", None)
    else:
        os.environ["SIGNALS_DIR"] = _ORIG_SIG
    for k, v in _CONFIG_SNAPSHOT.items():
        setattr(config, k, v)
    try:
        import factor_combo
        factor_combo.invalidate_known_cache()
    except Exception:  # noqa: BLE001
        pass
    if _TMP:
        shutil.rmtree(_TMP, ignore_errors=True)


import params     # noqa: E402
import signal_sandbox  # noqa: E402
import strategy   # noqa: E402


class TestConfigAttrReferences(unittest.TestCase):
    """D-018：对全代码库 config 属性引用做机械化核查，防部署丢块再犯。"""

    def test_config_attr_references_exist(self):
        """D-018：机械核查全代码库对 config 属性的引用，防部署丢块再犯。

        ── 2026-09-12 修正：先把**字符串与注释剥掉**，再跑原有正则 ──
        旧实现对**原文**跑 `\\bconfig\\.(\\w+)`，于是**字符串/注释里**的 `config.py`
        会被解析成属性 `py`，报出"引用了不存在的 config 属性 → 基线漂移"的**假红**
        （实测：`instrument_registry.py` 的依赖表写了 `"agent/config.py"` 即触发）。

        与"提到 ≠ 调用"同源的教训：**属性引用必须是代码，不能是文本。**

        实现取舍（重要）：曾试过改用 AST（`Attribute(value=Name('config'))`），
        但它引入**变量遮蔽**假红 —— 代码里若有局部变量也叫 `config`
        （如 `config = {...}; config.CONTROLS_FILE`），AST 会当成真引用。
        故保留正则语义（与原测试一致、无遮蔽问题），只用 `tokenize` 剥掉
        STRING / COMMENT 两类记号 —— 精确修掉文本假红，且不改动原有判别范围。
        """
        import io
        import tokenize

        def _code_only(src: str) -> str:
            """把**字符串与注释**所占的字符区间替换为空格，其余原样保留。

            为什么按位置打码而不是重新拼接 token：
            重新拼接会破坏相邻性 —— 实测把 token 用空格连起来会得到
            `config . FOO`，于是正则 `config\\.` 一处都匹配不到（扫到 0 处引用，
            触发"几乎没扫到引用"的自检）。**按位置打码保持版式逐字节不变**，
            正则语义与原测试完全一致。
            """
            try:
                toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
            except (tokenize.TokenError, IndentationError, SyntaxError):
                return src
            buf = [list(ln) for ln in src.splitlines(keepends=True)]
            for t in toks:
                if t.type not in (tokenize.STRING, tokenize.COMMENT):
                    continue
                (sr, sc), (er, ec) = t.start, t.end
                for r in range(sr, er + 1):
                    if r - 1 >= len(buf):
                        break
                    line = buf[r - 1]
                    a = sc if r == sr else 0
                    b = ec if r == er else len(line)
                    for i in range(a, min(b, len(line))):
                        if line[i] not in "\n\r":
                            line[i] = " "
            return "".join("".join(ln) for ln in buf)

        pat = re.compile(r"\bconfig\.([A-Za-z_][A-Za-z0-9_]*)")
        imp = re.compile(r"^from config import (.+?)$", re.M)
        names = set()
        n_refs = 0
        for root in (AGENT, os.path.join(AGENT, "nodes")):
            for f in sorted(os.listdir(root)):
                if not f.endswith(".py"):
                    continue
                path = os.path.join(root, f)
                try:
                    with open(path, encoding="utf-8") as fh:
                        raw = fh.read()
                except OSError:
                    continue
                code = _code_only(raw)
                found = pat.findall(code)
                n_refs += len(found)
                names.update(found)
                m = imp.search(code)
                if m:
                    block = m.group(1)
                    block = block.split("(")[0]
                    for part in block.split(","):
                        part = part.strip()
                        if part.isidentifier():
                            names.add(part)
        self.assertGreater(len(names), 10, "config 引用扫描异常：几乎没扫到引用？")
        missing = sorted(n for n in names if not hasattr(config, n))
        self.assertEqual(missing, [],
                         f"代码引用了不存在的 config 属性（基线漂移）：{missing}"
                         f"（共扫描 {n_refs} 处引用 / {len(names)} 个唯一属性）")


class TestDecisionKeys(unittest.TestCase):
    """宪法关键键存在性：丢失即测试红，不再等生产事故。"""

    def test_risk_rule_keys_complete(self):
        # D-016③ 灾难防护底线与 D-014 45% 代际日落线
        self.assertEqual(float(config.RISK_RULE["target_risk_pct"]), 0.025)
        self.assertEqual(float(config.RISK_RULE["max_trade_loss"]), 0.040)
        self.assertEqual(int(config.RISK_RULE["consec_stop_breaker"]), 10)
        self.assertEqual(float(config.RISK_RULE["mdd_retire"]), 0.45)
        self.assertTrue(config.RISK_RULE.get("cppi_cushion_enabled"))

    def test_leverage_config_keys_complete(self):
        # D-021 自由无控动态杠杆配置 (1-100x)
        self.assertTrue(hasattr(config, "LEVERAGE_CONFIG"))
        lc = config.LEVERAGE_CONFIG
        self.assertTrue(lc["unconstrained"])
        self.assertEqual(float(lc["min_leverage"]), 0.10)
        self.assertEqual(float(lc["max_leverage"]), 100.0)
        self.assertEqual(float(lc["target_risk_pct"]), 0.025)
        self.assertEqual(float(lc["max_portfolio_heat"]), 0.10)

    def test_red_flag_metrics_present(self):
        rf = getattr(config, "RED_FLAG_METRICS", None)
        self.assertIsInstance(rf, dict, "RED_FLAG_METRICS 丢失（D-018 同型基线漂移事故）")
        self.assertGreater(float(rf["sharpe_abs"]), 0)
        self.assertGreater(float(rf["profit_factor"]), 0)

    def test_forbidden_files_untouchable_list(self):
        # D-006 绝对禁区清单必须常驻 config
        for f in ("ocexec.py", "ocserver.py", "llm.py"):
            self.assertIn(f, config.FORBIDDEN_FILES)

    def test_templates_freeze_consistency(self):
        self.assertTrue(config.TEMPLATES, "TEMPLATES 为空：生成管线将全靠兜底")
        overlap = set(config.TEMPLATES) & set(config.FROZEN_TEMPLATES)
        self.assertEqual(overlap, set(), f"冻结家族仍在生成菜单: {overlap}")
        reg = signal_sandbox.load_registry()
        for t in config.TEMPLATES:
            ok = t in params.BOUNDS or t in reg or t == "rotation"
            self.assertTrue(ok, f"模板 {t} 既不在 params.BOUNDS 也不在插件注册表")


class TestNoSemanticDuplicateSpecs(unittest.TestCase):
    """D-020 批复①：(模板,标的,周期,规范化参数) 键去重，忽略 rationale/浮点尾差。"""

    def _base(self):
        return {"template": "rsi_reversion", "symbol": "BTCUSDT", "tf": "15m",
                "params": {"period": 31, "oversold": 25, "exit_level": 50}}

    def test_key_ignores_rationale_and_float_tail(self):
        s1 = dict(self._base(), rationale="穷举网格")
        s2 = dict(self._base(), rationale="濒危家族温室强制探索")
        self.assertEqual(strategy.spec_key(s1), strategy.spec_key(s2))
        s3 = dict(self._base())
        s3["params"] = dict(self._base()["params"], period=31.0000000000001)
        self.assertEqual(strategy.spec_key(s1), strategy.spec_key(s3))

    def test_dual_channel_duplicates_collapse(self):
        # 复现 c413 场景：网格与温室各自放行同一 spec → 终装前必须只剩一个
        grid_spec = dict(self._base(), rationale="穷举网格")
        greenhouse_spec = dict(self._base(), rationale="濒危家族温室强制探索")
        specs = [grid_spec, greenhouse_spec]
        seen, uniq = set(), []
        for s in specs:
            k = strategy.spec_key(s)
            if k not in seen:
                seen.add(k)
                uniq.append(s)
        self.assertEqual(len(uniq), 1)

    def test_different_params_not_collapsed(self):
        a = self._base()
        b = dict(self._base(), params={"period": 14, "oversold": 25, "exit_level": 50})
        self.assertNotEqual(strategy.spec_key(a), strategy.spec_key(b))


class TestFrozenGeneBlocks(unittest.TestCase):
    """D-019 冻结 + D-020 补漏：顶层与 combo 内层都不得携带死家族。"""

    def test_top_level_frozen_rejected(self):
        for t in ("sma_cross", "momentum", "bollinger_breakout", "ema_cross"):
            self.assertIsNone(
                strategy._normalize({"template": t, "symbol": "BTCUSDT",
                                     "tf": "15m", "params": {}}),
                f"冻结家族 {t} 竟被放行")

    def test_combo_inner_frozen_rejected(self):
        bad = {"template": "combo", "symbol": "BTCUSDT", "tf": "15m",
               "params": {"gate": {"template": "sma_cross", "params": {}},
                          "filter": {"template": "rsi_reversion", "params": {}}}}
        self.assertIsNone(strategy._normalize(bad))
        bad2 = {"template": "combo", "symbol": "BTCUSDT", "tf": "15m",
                "params": {"gate": {"template": "rsi_reversion", "params": {}},
                           "filter": {"template": "ema_cross", "params": {}}}}
        self.assertIsNone(strategy._normalize(bad2))

    def test_unknown_template_rejected_unless_registered(self):
        self.assertIsNone(strategy._normalize({"template": "no_such_signal",
                                               "symbol": "BTCUSDT", "tf": "15m",
                                               "params": {}}))

    def test_alive_template_still_accepted(self):
        """D-003 新契约（Worker B Phase2）：单因子模板出线通道已废除——
        "存活模板" 的唯一形态是 factor_combo（多因子组合中台），必须始终被
        _normalize 接受；active_templates() 中的单因子模板（无论是否熔断）
        一律不得作为独立 spec 出线。"""
        s = strategy._normalize({"template": "factor_combo", "symbol": "BTCUSDT",
                                 "tf": "15m",
                                 "params": {"factors": [
                                     {"name": "alpha101_006_v1", "weight": 0.5, "direction": 1},
                                     {"name": "cvd_absorption_reversal_v1", "weight": 0.5, "direction": 1}]}})
        self.assertIsNotNone(s)
        self.assertEqual(s["template"], "factor_combo")
        import template_breaker
        for alive in template_breaker.active_templates():
            self.assertIsNone(
                strategy._normalize({"template": alive, "symbol": "BTCUSDT",
                                     "tf": "15m", "params": {}}),
                f"单因子模板 {alive} 不应作为独立 spec 出线（D-003）")



class TestBannedModels(unittest.TestCase):
    """D-053（2026-09-21）**收窄** D-025：禁令仅覆盖**裸模型名**。

    沿革：D-025（董事会 2026-08-26）判定 opencode/zen 时代裸名 `muse-spark-*` 全系禁用。
    2026-09-21 用户指令启用 commandcode 供给的**命名空间**模型
    `meta/muse-spark-1.3-contributor`（落宪 `DECISIONS.md` D-053）⇒ 判据收窄为
    「裸名以 `muse-spark` 开头即禁」，命名空间形式（含 `/`）放行。

    ⚠ **旧裸名禁令未废除**，仍机械执行；本条同时带红/绿**双向鉴别**断言，
    防"收窄"被后续误改成空判据（恒绿）。D-025 编号在宪法中查无原文（缺号），
    属既有治理缺陷，已在 D-053 登记为未闭合项。

    2026-09-22 **D-054**：主链模型更替为 `xiaomi/mimo-v2.6-flash`（命名空间形式，
    同样放行）；绑定断言原名 `test_d054_model_declared_in_commandcode_profile`
    （历经 D-057、D-058 两次更名，现名 `test_d058_…`，见下）。

    2026-09-23 **D-057**：主链全部 11 角色（含 challenger/compliance 两席）更替为
    `gpt-6-luna`；D-054 主链模型与 B-5 两席例外均被本条取代（用户逐字「全换」
    「两席也换，但是不能同一个对话……对话窗口不同」）；绑定断言原
    `test_d057_model_declared_in_commandcode_profile`（已随 D-058 再次更名，见下）。

    2026-09-23 晚 **D-058**：luna 撞订阅制模型月度点数闸门（端点 400）后改**双模型分工**
    ——主链 9 角色 + light + pool 首位 = `xiaomi/mimo-v2.6-flash`，
    challenger/compliance 对抗两席 + pool 末位 = `deepseek/deepseek-v4.1-flash`
    （B-5 模型级异源恢复，授权逐字「可以，授权」）；绑定断言见
    `test_d058_dual_model_declared_in_commandcode_profile`。

    2026-10-17 **D-126**：用户令「线上主力模型全部切换为 DeepSeek-Flash-V4.1 v4.1 flash」⇒
    `opencode_go` 画像 11 角色 + light 由 `mimo-v2.6-flash` 换为 `deepseek-v4.1-flash`
    （**端点真名=裸名**；commandcode 画像仍是命名空间名 `deepseek/deepseek-v4.1-flash`，
    两者不是同一个字符串），pool = `[deepseek-v4.1-flash, mimo-v2.6-flash]`
    （旧免费名 `mimo-v2.6-flash-free` 在 go 端点实测 400 已摘除）；绑定断言见
    `test_d126_opencode_go_profile_deepseek41`。**端点/凭据一字未动**（用户红线）。
    """

    BANNED_PREFIX = "muse-spark"
    # D-053/D-054/D-058 放行的命名空间模型（含 `/` ⇒ 非 zen 裸名族）
    NAMESPACED_ALLOWED = ("meta/muse-spark-1.3-contributor", "xiaomi/mimo-v2.6-flash",
                          "deepseek/deepseek-v4.1-flash")
    # D-058（2026-09-23 晚 授权逐字「可以，授权」）双模型分工现行真值：
    # 主链 = mimo（9 角色 + light + pool 首位）；对抗两席 = deepseek-v4.1（+ pool 末位）
    D058_MAIN = "xiaomi/mimo-v2.6-flash"
    D058_SEAT = "deepseek/deepseek-v4.1-flash"

    @classmethod
    def _is_banned(cls, model):
        s = str(model)
        if "/" in s:          # 命名空间化模型：非 zen 裸名族（D-053 放行）
            return False
        return s.startswith(cls.BANNED_PREFIX)

    def _pools(self):
        pools = {}
        for name in ("OC_MODEL_POOL", "MODEL_POOL", "LIGHT_MODELS"):
            pools[name] = getattr(config, name, []) or []
        for name, tier in (getattr(config, "MODEL_TIERS", {}) or {}).items():
            pools["MODEL_TIERS." + name] = tier or []
        return pools

    def test_no_banned_models_anywhere(self):
        for pool, models in self._pools().items():
            for m in models:
                self.assertFalse(self._is_banned(m),
                                 f"{pool} 含禁用裸名模型 {m}（D-025 / D-053）")

    def test_discrimination_legacy_bare_name_is_banned(self):
        """正控：旧裸名必须**仍**被判禁用——否则"收窄"收成了空判据。"""
        for m in ("muse-spark", "muse-spark-1.0", "muse-spark-1.3-contributor"):
            self.assertTrue(self._is_banned(m), f"裸名 {m} 应被禁（D-025 未被废除）")

    def test_discrimination_namespaced_model_is_allowed(self):
        """反控：D-053/D-054 放行的命名空间模型不得被误判为禁用。"""
        for m in self.NAMESPACED_ALLOWED:
            self.assertFalse(self._is_banned(m), f"{m} 应放行（D-053/D-054）")

    def test_d058_dual_model_declared_in_commandcode_profile(self):
        """绑定断言：D-058 双模型分工确实已落到 commandcode 画像（防只落宪不落码）。

        主链 9 角色 + light + pool 首位 = xiaomi/mimo-v2.6-flash；
        challenger/compliance 对抗两席 + pool 末位 = deepseek/deepseek-v4.1-flash
        （B-5 模型级异源对抗恢复，授权逐字「可以，授权」，见 DECISIONS D-058）。
        """
        prof = (getattr(config, "PROVIDER_PROFILES", {}) or {}).get("commandcode") or {}
        for role in ("worker", "supervisor", "search", "search_pro",
                     "miner", "architect", "actuary", "verifier", "light"):
            self.assertEqual(prof.get(role), self.D058_MAIN,
                             f"D-058：commandcode.{role} 应为 {self.D058_MAIN}")
        for role in ("challenger", "compliance"):
            self.assertEqual(prof.get(role), self.D058_SEAT,
                             f"D-058：commandcode.{role}（对抗席）应为 {self.D058_SEAT}")
        pool = prof.get("pool") or []
        self.assertEqual(pool[0] if pool else None, self.D058_MAIN,
                         "D-058：commandcode.pool 首位应为主链现行模型")
        self.assertIn(self.D058_SEAT, pool,
                      "D-058：commandcode.pool 应含 deepseek-v4.1（双模型互为兜底）")
        for m in (self.D058_MAIN, self.D058_SEAT):
            self.assertFalse(self._is_banned(m), f"{m} 应通过裸名鉴别（非 muse-spark 族）")
        # D-058 异源对抗锁：主席与对抗席不得同模型（回归单模型即红）
        self.assertNotEqual(prof.get("challenger"), prof.get("supervisor"),
                            "D-058：对抗席与主席应异模型（B-5 模型级异源）")
        # 副席停用绑定（维持 D-057 处置）：跨供应商副席失活，两席走画像角色
        self.assertEqual(getattr(config, "LLM_COUNCIL_SECONDARY", None) or {}, {},
                         "D-058：LLM_COUNCIL_SECONDARY 应置空（两席走画像角色）")

    def test_d126_opencode_go_profile_deepseek41(self):
        """绑定断言：D-126 主链画像确实已落码（防只落宪不落码）。

        D-126（2026-10-17 用户令「线上主力模型全部切换为 DeepSeek-Flash-V4.1 v4.1 flash」）：
        11 角色 = `deepseek-v4.1-flash`（**/zen/go/ 端点真名=裸名**，D-126 探针实测 200）；
        light 同主链模型（`llm.py` 的 light 主路径本就走 `ARK_MODEL_WORKER`，本键只作
        其失败后的池，旧免费名实测 400 "Model is unavailable" ⇒ 不得再作兜底）；
        pool = `[deepseek-v4.1-flash, mimo-v2.6-flash]`（同端点实测 200 的旧主链，真实兜底）。
        沿革：D-059（用户令「全部用mimo-v2.6-flash暂时不考虑4.1flash」）建立本画像，
        本条按新用户令只更替**模型名**，端点/凭据一字未动；断言名由此前身
        `test_d059_opencode_go_profile_declared` 更名而来（改名不改判据结构）。
        """
        prof = (getattr(config, "PROVIDER_PROFILES", {}) or {}).get("opencode_go") or {}
        self.assertTrue(prof, "D-126：PROVIDER_PROFILES 缺 opencode_go 画像")
        self.assertIn("opencode.ai", prof.get("url", ""), "D-126：url 应为 opencode go 端点")
        self.assertIn(config.LLM_KEY_ENV_CANONICAL, prof.get("key_envs") or [],
                      "D-126：凭据链应沿用（用户红线「不用换key」）")
        main_model, fallback = "deepseek-v4.1-flash", "mimo-v2.6-flash"
        for role in ("worker", "supervisor", "challenger", "compliance", "search",
                     "search_pro", "miner", "architect", "actuary", "verifier"):
            self.assertEqual(prof.get(role), main_model,
                             f"D-126：opencode_go.{role} 应为 {main_model}")
        self.assertEqual(prof.get("light"), main_model,
                         "D-126：opencode_go.light 应与主链同模型（旧免费名 go 端点 400）")
        pool = list(prof.get("pool") or [])
        self.assertEqual(pool[0] if pool else None, main_model,
                         "D-126：opencode_go.pool 首位应为主链模型")
        # D-130g（2026-11-03 用户令复核）：全部角色只允许 deepseek-v4.1-flash，
        # 兜底池也不得含 mimo —— 实测 worker 层 232/410 次调用打到 mimo 就是残留。
        self.assertNotIn(fallback, pool,
                         f"D-130g：opencode_go.pool 不得再含 {fallback}（宁可 fail-loud）")
        # 反向锁：go 端点实测**不认免费名**（400 Model is unavailable）⇒ 画像里不得再出现免费名
        for role in ("worker", "supervisor", "challenger", "compliance", "search",
                     "search_pro", "miner", "architect", "actuary", "verifier", "light"):
            self.assertNotIn("-free", str(prof.get(role)),
                             f"D-126：opencode_go.{role} 不得为免费名（go 端点实测 400）")
        for m in pool:
            self.assertNotIn("-free", str(m), "D-126：兜底池不得含免费名（go 端点实测 400）")
        self.assertTrue(prof.get("oc_enabled"), "D-059：免费 CLI 兜底开关维持原状（本轮不动）")
        if config.ACTIVE_PROVIDER == "opencode_go":
            # 活动画像校验（本地/异画像运行时 OC_MODEL_POOL 由画像覆盖逻辑清空，此属正常）
            self.assertEqual(list(getattr(config, "OC_MODEL_POOL", []) or []),
                             ["mimo-v2.6-flash-free"],
                             "D-059：OC_MODEL_POOL 是 CLI 专用池，本轮不随主链更替")
        self.assertEqual(getattr(config, "LLM_COUNCIL_SECONDARY", None) or {}, {},
                         "D-126：LLM_COUNCIL_SECONDARY 维持置空")
        for m in (main_model, fallback):
            self.assertFalse(self._is_banned(m), f"{m} 应通过裸名鉴别（非 muse-spark 族）")



if __name__ == "__main__":
    unittest.main()
