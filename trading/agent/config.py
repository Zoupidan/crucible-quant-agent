"""全局配置。纯标准库实现，无第三方依赖。"""
import os
from pathlib import Path

BASE = Path(os.environ.get("TRADING_HOME", Path(__file__).resolve().parent.parent))

# D-053（2026-09-21）凭证单一真源。顺序 = 权威性从高到低：
#   ① 系统 drop-in `/etc/trading-agent/llm-key.env`（600 root:root、不入库、不落明文）
#      —— 生产权威凭证文件；systemd 已把它注入进程 env，此处再读一次是为了让
#      **非 systemd 场景**（单元测试、CLI、脚本）也拿到同一份凭证，从而使
#      agent.env 不必再持有 key 副本（消除"一变量名、两份明文"的 D-053 未闭合项）。
#   ② agent.env（仓库内便利副本；本地开发机无 ①，故本地仍依赖它）
# 读取失败（含权限不足）一律静默跳过 —— 凭证缺失的错误由调用方显式判定，
# 绝不在配置加载期炸掉整个进程。setdefault 语义：已有 env（systemd 注入）不被覆盖。
_SYSTEM_ENV_FILES = [Path("/etc/trading-agent/llm-key.env")]

def _load_env_file():
    for p in _SYSTEM_ENV_FILES + [BASE / "agent.env", BASE.parent / "agent.env",
                                  Path("agent.env")]:
        if p.exists():
            try:
                with open(p, encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            k, v = line.split("=", 1)
                            os.environ.setdefault(k.strip(), v.strip())
            except OSError:
                pass

_load_env_file()

# ---- 目录 ----
D_KNOWLEDGE = BASE / "knowledge"
D_KNOWLEDGE_ENTRIES = D_KNOWLEDGE / "entries"
D_STRATEGIES = BASE / "strategies"
D_BACKTESTS = BASE / "backtests"
D_EVOLUTION = BASE / "evolution"
D_DATA = BASE / "data"
D_STATE = BASE / "state"
D_LOGS = BASE / "logs"
D_OCWORK = BASE / "ocwork"
D_SIGNALS_CUSTOM = BASE / "agent" / "signals_custom"   # D-012 LLM 自创信号插件（沙箱注册）
D_DELIVER = BASE / "策略产出"   # D-008 出线策略交付包（{id}/v1/）存放目录
ALL_DIRS = [D_KNOWLEDGE, D_KNOWLEDGE_ENTRIES, D_STRATEGIES, D_BACKTESTS,
            D_EVOLUTION, D_DATA, D_STATE, D_LOGS, D_OCWORK, D_DELIVER,
            D_SIGNALS_CUSTOM]

def ensure_dirs():
    for d in ALL_DIRS:
        d.mkdir(parents=True, exist_ok=True)

# ==============================================================================
# ★ LLM 单一真源（2026-09-21 用户指令：「所有 llm 模型/调用地址/key 统一到一个配置文件」）
# ------------------------------------------------------------------------------
# 纪律：本文件是 LLM 连接信息的**唯一声明点**。模型调用地址、凭证变量名、模型名
#      一律在此声明后由消费方（llm.py / council.py / llm_backup.py）取值，
#      **不得在任何其它模块内联 url 字面量或模型名**。
#      回归判据：`grep -rn "https\?://" agent/*.py | grep -v config.py` 中不得出现
#      LLM 端点（行情/通知等非 LLM 地址不在此列）。
# ==============================================================================
_LLM_SS = {
    # 遗留 zen 直连（已停用，仅留档；任何代码不得启用）
    "zen_url": "https://opencode.ai/zen/v1/chat/completions",
    "zen_models_url": "https://opencode.ai/zen/v1/models",
    # 备用链（D-017）——唯一声明点，llm_backup.py 只消费不定义
    "backup_url": "https://api.cheaperinference.com/v1/chat/completions",
    "backup_key_env": "BACKUP_API_KEY",
    "backup_model": "stealth/ox-alpha",
    # 闭门会议第二供应商席（council 异源对抗，禁止与主链同源）——唯一声明点
    "council_secondary_url": "https://api.deepseek.com/chat/completions",
    "council_secondary_key_env": "DEEPSEEK_API_KEY",
    "council_secondary_model": "deepseek-reasoner",
    "council_secondary_compliance_model": "deepseek-chat",
}
# 遗留名保留（已无启用路径，仅历史兼容）
ZEN_URL = _LLM_SS["zen_url"]
ZEN_MODELS_URL = _LLM_SS["zen_models_url"]

# ---- 凭证变量名单一真源 ----
# 统一规范名：任何提供商都**优先**读它；其后为各提供商的历史别名（取第一个非空）。
# 统一口径 = 换 key 只需改**一个变量名**，不必再分辨 COMMAND_CODE_API_KEY/ARK_API_KEY。
LLM_KEY_ENV_CANONICAL = "LLM_API_KEY"

# ---- opencode CLI 后端（主力通道：配额宽松 + 自带工具调用）----
# 2026-08-27 阵容变更：x-preview-f-free 免费期结束退役（401/目录移除）。
# 实测存活榜（2026-08-27 zen/v1 逐个调用 200）：mimo-v2.5-free / hy3-free /
# laguna-s-2.1-free / nemotron-3.5-lightning-free / big-pickle。
# 已死移除：x-preview-f-free(401)、deepseek-v4-flash-free(400)、muse-spark-*(D-025封禁)；
# nemotron-3-ultra-free 实测超时置尾观察。执行与审核层统一按董事会排名兜底。
OC_ENABLED = True          # 由下方画像覆盖（c1122 后：非 opencode 提供商自动关闭，见 _apply_provider_pools）
# 【D-025 禁用】muse-spark-* 全系：董事会 2026-08-26 判定质量不合格永久禁用，
# 任何池/分层/轻量池不得回填（tests/test_config_integrity.py::TestBannedModels 机械锁死）。
# D-059（2026-09-23）：免费池只留 mimo-v2.6-flash-free——用户裁定「免费池除了 mimo-v2.6
# 都不太行」；旧 6 名系 2026-08-27 存活榜，多数已死。CLI 免费路实测 PONG（探针 #7-E）。
OC_MODEL_POOL = ["mimo-v2.6-flash-free"]
OC_TIMEOUT_S = 180
OC_ROTATE_BUDGET_S = 300   # 模型轮换总预算
OC_WORKDIR = str(BASE / "ocwork")  # CLI agent 的专用工作目录

# ---- 以下三个池在下方由「活动提供商画像」重建（2026-09-11 c1122 后修复）----
# 事故：这三个池原先硬编码为 opencode/火山方舟时代的裸模型名，**不随提供商画像切换**。
# 切到 commandcode 后，ARK_MODEL_WORKER 等顶层模型名被正确解析为 "deepseek/deepseek-v4-flash"，
# 但 LIGHT_MODELS/MODEL_TIERS 仍是裸名 "deepseek-v4-flash" → 端点 400 unsupported_model；
# 且失败后的兜底池全是 opencode 免费模型名，在 commandcode 上必然再失败，白白烧掉重试预算。
# 现改为从 _profile 的 pool/light 派生，使"一键热插拔"对这三个池同样生效。
# 下列字面量仅作 volcengine 画像的默认值与最终兜底。
_LEGACY_MODEL_POOL = [
    "x-preview-f-free",
    "mimo-v2.5-free",
    "hy3-free",
    "nemotron-3-ultra-free",
    "nemotron-3.5-lightning-free",
    "big-pickle",
]
# 轻量模型（用于 State Summary 压缩等低价值调用，优先商业极速模型）
_LEGACY_LIGHT_MODELS = ["deepseek-v4-flash", "mimo-v2.5-free", "big-pickle", "hy3-free"]
# 分工制度：worker 干重活(便宜快)，supervisor 审查验收(强模型)
_LEGACY_MODEL_TIERS = {
    "worker": ["deepseek-v4-flash", "mimo-v2.5-free", "hy3-free", "laguna-s-2.1-free", "nemotron-3.5-lightning-free"],
    "supervisor": ["glm-5.3", "mimo-v2.5-free", "hy3-free", "laguna-s-2.1-free", "nemotron-3.5-lightning-free"],
}

# ==============================================================================
# 提供商画像配置 (LLM Provider Profiles) - 极速热插拔无感适配方案
# ==============================================================================
# 支持火山方舟 (volcengine) 与 DeepSeek 官方 (deepseek_official) 等提供商一键无缝适配。
# 解决多层模型（4-Worker、3-CEO 闭门会议、Supervisor、Search）在切换提供商时逐一修改硬编码的问题。
# 2026-09-21 用户指令统一模型（落宪 D-053）：命名空间模型，commandcode 供给。
# 2026-09-22 用户指令「线上llm全部更替为 xiaomi/mimo-v2.6-flash」（落宪 D-054）：
# 主链角色统一换用该命名空间模型；供应商/端点/凭证一字不变（用户裁定"只改模型名"）。
# 2026-09-23 用户指令「模型都换成gpt-6-luna」「全换，别问了」（落宪 D-057）：
#   commandcode 画像全部 11 角色（含 challenger/compliance 两席）更替为 gpt-6-luna——
#   三席同模型但保持三个独立调用窗口（用户逐字「不能同一个对话……对话窗口不同」）；
#   跨供应商副席运行期停用（LLM_COUNCIL_SECONDARY 置空，_secondary_seat 自动失活）；
#   D-017 备用链属另一供应商只授权单一模型名，不随本次更替。
#   端点/凭证仍一字不动（用户红线「不用换url，不用换key」）。探针实测 2026-09-23。
# 2026-09-23 晚 用户指令「目标两个模型，mimi2.6flahs&deepseek 4.1flash，你看下怎么安排」
#   → 方案呈报后授权「可以，授权」（落宪 D-058）：luna 撞 commandcode 订阅制
#   「每模型每月点数」闸门（16:39 起端点 400 insufficient credits，真机 6/6 拒；
#   mimo 与 v4.1 同 key 同端点各 200）⇒ 改**双模型分工**——
#   高频主链 9 角色 + light = mimo（量大、output 便宜 54%、无峰谷价、月度点数格最大）；
#   challenger/compliance 对抗两席 = deepseek-v4.1（模型级异源恢复 B-5 对抗、
#   各自独立调用窗口；量极小走峰谷价影响≈0；历史先例：deepseek_official 画像三席=4.1）；
#   跨供应商副席维持停用（两席改由画像角色实现；其原模型 id …expires-on-0910 已过期）。
#   端点/凭证仍一字不动。双模型探针 200 实测 2026-09-23 晚（v4.1 首测 1.63s）。
_MIMO = "xiaomi/mimo-v2.6-flash"
_DS41 = "deepseek/deepseek-v4.1-flash"

PROVIDER_PROFILES = {
    "volcengine": {
        "name": "火山方舟 (Volcengine Ark)",
        "url": "https://ark.cn-beijing.volces.com/api/plan/v3/chat/completions",
        "key_envs": [LLM_KEY_ENV_CANONICAL, "ARK_API_KEY", "VOLC_API_KEY"],
        "worker": "deepseek-v4-flash",
        "supervisor": "deepseek-v4-pro",
        "challenger": "kimi-k3",
        "compliance": "glm-5.3",
        "search": "doubao-seed-2.0-lite",
        "search_pro": "doubao-seed-2.0-pro",
        "miner": "deepseek-v4-flash",
        "architect": "deepseek-v4-flash",
        "actuary": "deepseek-v4-flash",
        "verifier": "deepseek-v4-flash",
        "light": "deepseek-v4-flash",
        "pool": list(_LEGACY_MODEL_POOL),
        "oc_enabled": True,
    },
    "deepseek_official": {
        "name": "DeepSeek 官方 API",
        "url": "https://api.deepseek.com/chat/completions",
        "key_envs": [LLM_KEY_ENV_CANONICAL, "DEEPSEEK_API_KEY", "ARK_API_KEY"],
        # Worker 层模型保持 flash 规格（使用 deepseek-chat 走 flash 极速非思考模式，1.2s直出不消耗多余推理token）
        "worker": "deepseek-chat",
        # 按照用户指示：CEO 层与闭门会议三席统一使用 4.1 深度推理模型
        "supervisor": "deepseek-v4.1-flash-expires-on-0910",
        "challenger": "deepseek-v4.1-flash-expires-on-0910",
        "compliance": "deepseek-v4.1-flash-expires-on-0910",
        # 宏观搜索在 DeepSeek 官方无内嵌联网时，直接走 flash 做纯推演
        "search": "deepseek-chat",
        "search_pro": "deepseek-chat",
        "miner": "deepseek-chat",
        "architect": "deepseek-chat",
        "actuary": "deepseek-chat",
        "verifier": "deepseek-chat",
        "light": "deepseek-chat",
        "pool": ["deepseek-chat", "deepseek-v4.1-flash-expires-on-0910"],
        "oc_enabled": False,
    },
    "commandcode": {
        "name": "CommandCode Provider API",
        "url": "https://api.commandcode.ai/provider/v1/chat/completions",
        "key_envs": [LLM_KEY_ENV_CANONICAL, "COMMAND_CODE_API_KEY", "COMMANDCODE_API_KEY", "ARK_API_KEY"],
        # 2026-09-23 晚 双模型分工（落宪 D-058，授权逐字「可以，授权」）：
        # 高频主链 9 角色 + light + pool 首位 = xiaomi/mimo-v2.6-flash；
        # challenger/compliance 对抗两席 + pool 末位 = deepseek/deepseek-v4.1-flash
        #   （模型级异源恢复 B-5 对抗，两席各自独立调用窗口）。
        # 沿革：D-053 统一命名空间模型 → D-054 mimo 主链 + B-5 两席 deepseek 例外 →
        # D-057 全量 gpt-6-luna（同模型独立窗口）→ luna 撞订阅制模型月度点数闸门
        # （2026-09-23 16:39 起 400 insufficient credits）→ D-058 双模型分工。
        # 跨供应商副席维持停用（LLM_COUNCIL_SECONDARY = {}，见该声明处）：两席已由
        #   本画像角色实现，副席原模型 id deepseek-v4.1-flash-expires-on-0910 已过期。
        # **供应商/端点/凭证不变**（用户红线「不用换url，不用换key」）。
        # ⚠ D-025 裸名禁令仍有效：`muse-spark` 裸名禁、命名空间形式（含 `/`）放行；
        #   机械锁 tests/test_config_integrity.py::TestBannedModels 保持红/绿双向鉴别。
        "worker": _MIMO,
        "supervisor": _MIMO,
        "challenger": _DS41,                        # D-058：对抗席=异模型（B-5 模型级恢复）
        "compliance": _DS41,                        # D-058：对抗席=异模型（B-5 模型级恢复）
        "search": _MIMO,
        "search_pro": _MIMO,
        "miner": _MIMO,
        "architect": _MIMO,
        "actuary": _MIMO,
        "verifier": _MIMO,
        # c1122 后：轮换池/轻量模型随画像走（此前硬编码裸名导致 400 unsupported_model）
        "light": _MIMO,
        "pool": [_MIMO, _DS41],
        "oc_enabled": False,   # 已迁至 CommandCode API，不再经 opencode serve/CLI 兜底
    },
    # ---- D-059（2026-09-23 深夜，用户令「切换opencode服务商」+「免费用不了就用付费」）----
    # 主链 = opencode go 付费端点直连 _chat_ark（探针 #2/#3/#9：200×6、并发 2×200、
    # reasoning_effort=low 合法）；go 端点唯一合法名 = 裸名 mimo-v2.6-flash（免费名不认）。
    # 兜底 = 免费 CLI（ocexec；auth.json 修复验 PONG，探针 #7-E）。serve 反代 403 FreeTier
    # 实证死路（探针 #7-D），链路摘除（用户令「客户端反代没用就直接删了」）。
    # D-058 commandcode 画像原样保留 = 一键回滚点（LLM_PROVIDER 翻回即用）。
    "opencode_go": {
        "name": "OpenCode Go 订阅 (deepseek-v4.1-flash 主链)",
        "url": "https://opencode.ai/zen/go/v1/chat/completions",
        "key_envs": [LLM_KEY_ENV_CANONICAL, "OPENCODE_API_KEY", "ARK_API_KEY"],
        # D-126（2026-10-17 用户令「线上主力模型全部切换为 DeepSeek-Flash-V4.1 v4.1 flash」）：
        # 11 角色全员换 deepseek-v4.1-flash——**端点上的真名是裸名**（命名空间名
        # `deepseek/deepseek-v4.1-flash` 属 commandcode 画像，写错端点即 400）。
        "worker": "deepseek-v4.1-flash",
        "supervisor": "deepseek-v4.1-flash",
        "challenger": "deepseek-v4.1-flash",
        "compliance": "deepseek-v4.1-flash",
        "search": "deepseek-v4.1-flash",
        "search_pro": "deepseek-v4.1-flash",
        "miner": "deepseek-v4.1-flash",
        "architect": "deepseek-v4.1-flash",
        "actuary": "deepseek-v4.1-flash",
        "verifier": "deepseek-v4.1-flash",
        "light": "deepseek-v4.1-flash",
        # D-130g（2026-11-03 用户令复核）：**全部角色只允许 deepseek-v4.1-flash**。
        # 原 pool 的兜底 mimo 已移除——它会绕过"统一模型"的指令（实测 worker 层 232/410
        # 次调用仍打到 mimo，就是 env 的 ARK_MODEL_WORKER 与这里的 pool 两处残留）。
        # 代价：deepseek 端点在故障/限流时没有备用模型，调用会直接失败（fail-loud），
        # 这是刻意的：宁可失败可见，也不要静默换成一个未被批准的模型。
        "pool": ["deepseek-v4.1-flash"],
        "oc_enabled": True,
    },
    # ---- D-073（2026-09-28，用户令「space-bunny-free 改用 zen 节点，
    #      url = https://opencode.ai/zen/v1/」）----------------------------
    # 与 `opencode_go` 的差别只有两处，但都很关键：
    #   ① 路径 `/zen/go/`（订阅制）→ `/zen/v1/`（按量/免费档）
    #   ② 模型 `mimo-v2.6-flash`（付费 $0.14/$0.28）→ `space-bunny-free`（**Free**）
    # 探针实测（2026-09-28 真机，四种 payload 各一次）：
    #   无 reasoning_effort      200  2.8s  content 86字  reasoning 383字
    #   reasoning_effort=low     200  2.1s  content 86字  reasoning  99字  ← 档位真生效
    #   reasoning_effort=high    200  2.9s  content 90字  reasoning 422字
    #   max_tokens=200           200  3.5s  content 91字  reasoning 378字
    #   ⇒ Zen **接受** `reasoning_effort` 且**可测地生效**（low 99 vs high 422 字），
    #     故 D-065 的推理档位机制可原样迁移；结构化 JSON 输出干净，`extract_json` 可解析。
    #   带 key 与匿名**均 200** ⇒ 沿用现有 LLM_API_KEY 即可，不新增凭据。
    #
    # ⚠ 2026-09-18 的 zen 摘除（llm.py 注释）**不是**因为这个端点不能用，而是
    #   ① 当时 `space-bunny-free` **这个模型还不存在**（用户原话「918 的否决是因为
    #   没有这个模型」）；② 旧实现走**匿名**（bearer=None），匿名付费档一律 401。
    #   现模型存在、且免费档匿名亦 200 ⇒ 两条前提都不成立了。
    #
    # ⚠ **CEO 对抗席的 v4.1flash 未能按指令落地**：该模型在所有可达路径上都不通 ——
    #   zen /zen/v1/        402 Insufficient account funds
    #   zen /zen/v1/ 匿名   401 Missing API key
    #   api.deepseek.com    402 Insufficient Balance（同端点连 deepseek-chat 也 402 ⇒ 该账户无余额）
    #   commandcode         401 Invalid Authorization（现有 key 不被该端点接受）
    #   ⇒ 11 角色（含 challenger/compliance 两席）统一用 `space-bunny-free`。
    #   **一旦 Zen 账户充值**，把下面两行改回 `_DS41` 即可（模型名带命名空间前缀
    #   时端点为 commandcode，不带前缀时为 zen —— 两者不是同一个东西，别混）。
    "zen_space_bunny": {
        "name": "OpenCode Zen /zen/v1/ (space-bunny-free 免费档)",
        "url": "https://opencode.ai/zen/v1/chat/completions",
        # 沿用 opencode_go 的凭据链：LLM_API_KEY 已在 agent.env 中且实测 200，
        # **不新增 key**（用户令「不用换key」）。
        "key_envs": [LLM_KEY_ENV_CANONICAL, "OPENCODE_API_KEY", "ARK_API_KEY"],
        "worker": "space-bunny-free",
        "supervisor": "space-bunny-free",
        # CEO 对抗两席：原计划 deepseek-v4.1-flash，实测 402 无余额 ⇒ 暂随主链。
        # 充值后改这两行 + "supervisor" 即可恢复异源对抗（D-058 的 B-5 语义）。
        "challenger": "space-bunny-free",
        "compliance": "space-bunny-free",
        "search": "space-bunny-free",
        "search_pro": "space-bunny-free",
        "miner": "space-bunny-free",
        "architect": "space-bunny-free",
        "actuary": "space-bunny-free",
        "verifier": "space-bunny-free",
        # 轻量档与轮换池：免费档**只有一个可用模型**，故不设异源兜底
        # （实测其余 11 个免费档全部 403 FreeTierError / 400 Model unavailable，
        #   详见 bug_fix_log D-073；把它们写进池里只会在故障时白烧重试预算）。
        "light": "space-bunny-free",
        "pool": ["space-bunny-free"],
        "oc_enabled": False,
    },
}

# ==============================================================================
# D-074：按角色的推理强度（reasoning_effort）—— 单一真源
# ==============================================================================
# 用户指令（2026-09-28）：「全换，根据角色不同配置不同的思考强度」。
#
# 此前 llm.py 只有两种取值：worker/搜索/brief 档硬编码 `"low"`，其余一律 `None`（不限）。
# 那不是"按角色配置"，是**两个默认值**。D-074 改成按角色查表。
#
# 取值依据（2026-09-28 真机探针，space-bunny-free，五档各一次，同 prompt 同 4000 预算）：
#   low 125 reasoning 字/2.3s │ medium 146/2.9s │ high 142/2.8s
#   xhigh 171/3.0s │ max 241/3.6s │ 不传 296/3.5s
#   ⇒ 6 种取值（含不传）**全部 200，无枚举报错**，且梯度真实存在。
#   逐档各 1 次样本，medium 与 high 的差距在噪声内 —— 档位**有效性**已证实，
#   **相邻档的收益差未量化**（不在此夸大）。
#
# 分档理由：
#   low    —— worker（4 个，高频、要快）/ light（摘要压缩）/ search（非 CEO 高频）。
#             D-065 已实测 low 对延迟与空正文都是必要的（3000 地板是承重的）。
#   high   —— supervisor（analyze/audit/evolve_review/evolve_pop/daily_report 这一层
#             是**验收**层，判据错了整条链就白跑）+ 对抗两席 challenger/compliance。
#   xhigh  —— council（CEO 闭门会议三席辩论）与 ceo_review：全系统推理代价最高的决策点。
ROLE_REASONING_EFFORT = {
    "worker": os.environ.get("REASONING_EFFORT_WORKER", "low"),
    # D-155a：档位分层（用户裁定）——代码生成/研究=high，组合/挖掘=medium，摘要/路由=low。
    #   worker_pipeline 的 AlphaMiner（因子挖掘）与 ComboArchitect（组合架构）独立成键。
    "alpha_miner": os.environ.get("REASONING_EFFORT_ALPHA_MINER", "medium"),
    "combo_architect": os.environ.get("REASONING_EFFORT_COMBO_ARCHITECT", "medium"),
    "light": os.environ.get("REASONING_EFFORT_LIGHT", "low"),
    "search": os.environ.get("REASONING_EFFORT_SEARCH", "low"),
    "supervisor": os.environ.get("REASONING_EFFORT_SUPERVISOR", "high"),
    "challenger": os.environ.get("REASONING_EFFORT_CHALLENGER", "high"),
    "compliance": os.environ.get("REASONING_EFFORT_COMPLIANCE", "high"),
    "council": os.environ.get("REASONING_EFFORT_COUNCIL", "xhigh"),
    "ceo_review": os.environ.get("REASONING_EFFORT_CEO_REVIEW", "xhigh"),
}

#: 允许的取值。探针实测这 5 档都返回 200；**不在表内的值一律丢弃并回落 low** ——
#: 端点对未知值的行为未验证（本次恰好全命中，不等于可以乱填）。
ROLE_REASONING_EFFORT_ALLOWED = ("low", "medium", "high", "xhigh", "max")


def role_effort(role):
    """按角色取 reasoning_effort。**三种情形必须分开，混为一谈就是本项目栽过的坑。**

    | 情形 | 返回 | 理由 |
    |---|---|---|
    | 角色已登记且取值合法 | 该取值 | 正常路径 |
    | 角色已登记但取值非法（env 拼错） | `"low"` | **不静默透传**——把拼错的档位发出去，等于把"配置写错了"变成一次线上 400；回落 low 仍是保守值，且会出现在 `ARK_OK … reasoning=low` 日志里可观测 |
    | 角色**未登记** / 空 | `None` | **不注入该字段** ⇒ D-065 的「预算烧穿 ⇒ 同预算降推理重试」安全网对该角色**仍然生效**。回落 low 会静默关掉这张网；而新角色出现时无人配过它，就该保留 D-074 之前的全部行为（端点默认 + 安全网），而不是静默换一套新策略 |

    ⚠ 第三行是 D-074 首版写错的：初版让「未登记角色」也回落 `low`，
      被 `tests/test_d074_role_reasoning.py::test_role_effort_accessor` 当场抓住 ——
      docstring 写的是"未知角色返回 None"，代码却返回 `low`，**判据与实现不一致**。
      这正是 AGENTS.md 点名的 D-071 类缺陷（docstring/判据与代码脱节），当场改，不留到以后。
    """
    if not role:
        return None
    if str(role) not in ROLE_REASONING_EFFORT:
        return None
    v = ROLE_REASONING_EFFORT.get(str(role))
    if v in ROLE_REASONING_EFFORT_ALLOWED:
        return v
    return "low"

def _detect_provider() -> str:
    explicit = os.environ.get("LLM_PROVIDER")
    if explicit and explicit in PROVIDER_PROFILES:
        return explicit
    raw_url = os.environ.get("ARK_URL", "")
    if "commandcode.ai" in raw_url:
        return "commandcode"
    ark_key = os.environ.get("ARK_API_KEY", "")
    if ark_key.startswith("user_") or os.environ.get("COMMAND_CODE_API_KEY"):
        return "commandcode"
    if "api.deepseek.com" in raw_url:
        return "deepseek_official"
    if os.environ.get("DEEPSEEK_API_KEY"):
        return "deepseek_official"
    if ark_key.startswith("sk-") and not ark_key.startswith("ark-"):
        return "deepseek_official"
    # D-059：opencode go 检测双保险（url 含 opencode.ai / key 前缀 oc_sk_），
    # 堵死 volcengine 死画像兜底残留（用户裁定「残留代码污染」）
    if "opencode.ai" in raw_url:
        return "opencode_go"
    for _k in (os.environ.get("LLM_API_KEY", ""),
               os.environ.get("OPENCODE_API_KEY", ""), ark_key):
        if _k.startswith("oc_sk_"):
            return "opencode_go"
    return "volcengine"

ACTIVE_PROVIDER = _detect_provider()
_profile = PROVIDER_PROFILES[ACTIVE_PROVIDER]

# ---- 提供商核心连接与凭据 ----
ARK_URL = os.environ.get("ARK_URL", _profile["url"])
ARK_KEY = ""
for env_name in _profile.get("key_envs", []):
    val = os.environ.get(env_name, "")
    if val:
        ARK_KEY = val
        break
if not ARK_KEY:
    ARK_KEY = os.environ.get("ARK_API_KEY", "")

# ---- 各层模型名称（动态自适应 Provider，同时支持单独环境变量覆盖） ----
ARK_MODEL_WORKER = os.environ.get("ARK_MODEL_WORKER", _profile["worker"])
# 三 CEO 闭门会议委员会配置：
ARK_MODEL_SUPERVISOR = os.environ.get("ARK_MODEL_SUPERVISOR", _profile["supervisor"])
ARK_MODEL_CHALLENGER = os.environ.get("ARK_MODEL_CHALLENGER", _profile["challenger"])
ARK_MODEL_COMPLIANCE = os.environ.get("ARK_MODEL_COMPLIANCE", _profile["compliance"])
ARK_MODEL_SEARCH = os.environ.get("ARK_MODEL_SEARCH", _profile["search"])
ARK_MODEL_SEARCH_PRO = os.environ.get("ARK_MODEL_SEARCH_PRO", _profile["search_pro"])
ARK_MODEL = ARK_MODEL_WORKER
ARK_TIMEOUT_S = 120
ARK_TIMEOUT_WORKER = int(os.environ.get("ARK_TIMEOUT_WORKER", "90"))
# D-059：supervisor 真实量级实测 117.8s（探针 #9-B，mimo go 深推理 fat 输入），120 太贴 ⇒ 180
ARK_TIMEOUT_SUPERVISOR = int(os.environ.get("ARK_TIMEOUT_SUPERVISOR", "180"))
# D-065：此前本常量从未被 llm.py 引用（**死常量**），而 council 的 4 处直接
# `_chat_ark` 调用未声明 role ⇒ 实际走模型名兜底分支拿到 180s。现 council 显式
# 标 `role="council"`，本常量成为真源；默认值取 **180** = 与改动前实际生效值
# **完全一致**（零行为变化），只是让配置说实话。收紧到 90 须按 `role=council`
# 的实测样本（≥30）后单独裁定 —— 辩论 prompt 是全系统最大的推理负载，不宜盲砍。
ARK_TIMEOUT_COUNCIL = int(os.environ.get("ARK_TIMEOUT_COUNCIL", "180"))
ARK_TIMEOUT_SEARCH = int(os.environ.get("ARK_TIMEOUT_SEARCH", "35"))
COUNCIL_ENABLED = os.environ.get("COUNCIL_ENABLED", "1") == "1"
COUNCIL_STAGNATION_THRESHOLD = int(os.environ.get("COUNCIL_STAGNATION_THRESHOLD", "5"))
COUNCIL_COOLDOWN_CYCLES = int(os.environ.get("COUNCIL_COOLDOWN_CYCLES", "6"))
COUNCIL_DAILY_BUDGET = int(os.environ.get("COUNCIL_DAILY_BUDGET", "2"))

# 4-Worker 敏捷量化研发流水线配置（动态自适应）
WORKER_PIPELINE_ENABLED = os.environ.get("WORKER_PIPELINE_ENABLED", "1") == "1"
ARK_MODEL_MINER = os.environ.get("ARK_MODEL_MINER", _profile["miner"])
ARK_MODEL_ARCHITECT = os.environ.get("ARK_MODEL_ARCHITECT", _profile["architect"])
ARK_MODEL_ACTUARY = os.environ.get("ARK_MODEL_ACTUARY", _profile["actuary"])
ARK_MODEL_VERIFIER = os.environ.get("ARK_MODEL_VERIFIER", _profile["verifier"])
WORKER_STEP_TIMEOUT = int(os.environ.get("WORKER_STEP_TIMEOUT", "35"))

# ==============================================================================
# 轮换池/轻量池/分层池：随活动画像重建（2026-09-11 c1122 后修复）
# ==============================================================================
# 事故根因：LIGHT_MODELS / MODEL_TIERS / MODEL_POOL 原为硬编码裸模型名（opencode/火山
# 方舟时代），不随 PROVIDER_PROFILES 切换。切到 commandcode 后顶层模型名已正确解析为
# "deepseek/deepseek-v4-flash"，但这三个池仍是 "deepseek-v4-flash"，导致
# `400 Model not supported on this endpoint`；且兜底池全为 opencode 免费模型名，在
# commandcode 上必然再失败，白白消耗重试预算与墙钟时间。
# 现全部由 _profile 的 light/pool 派生：换提供商只需改 LLM_PROVIDER，三层池自动跟随。
def _apply_provider_pools(profile, model_worker, model_supervisor):
    """按活动画像派生出轮换池 / 轻量池 / 分层池，并同步 opencode 通道开关。"""
    light = profile.get("light")
    pool = list(profile.get("pool") or [])
    # 顶层模型与画像可用模型合并去重（保持顺序、主力在前），确保兜底池里至少能命中端点支持的模型
    for m in (model_worker, model_supervisor):
        if m and m not in pool:
            pool.append(m)
    light_models = [light] if light else []
    for m in (model_worker,):
        if m and m not in light_models:
            light_models.append(m)
    tiers = {
        "worker": [model_worker] + [m for m in pool if m != model_worker],
        "supervisor": [model_supervisor] + [m for m in pool if m != model_supervisor],
    }
    return pool or list(_LEGACY_MODEL_POOL), light_models or list(_LEGACY_LIGHT_MODELS), \
        {k: (v or _LEGACY_MODEL_TIERS[k]) for k, v in tiers.items()}


OC_ENABLED = bool(_profile.get("oc_enabled", True))
MODEL_POOL, LIGHT_MODELS, MODEL_TIERS = _apply_provider_pools(
    _profile, ARK_MODEL_WORKER, ARK_MODEL_SUPERVISOR)
if not OC_ENABLED:
    OC_MODEL_POOL = []   # 已不经 opencode，池清空避免误用裸免费模型名

# ---- opencode Go 订阅（已停用/额度用尽，全量切换至火山方舟）----
# 2026-09-13 审计修正：旧注释"agent.env 提供 GO_API_KEY"失实——config 从不读该
# 环境变量，GO_KEY 恒为空串（死键），运维误以为改 env 可启用 GO 通道
# 2026-09-18 清理（用户裁定"不再优先考虑任何 zen 节点免费模型"）：omen-alpha 通道
# 下线时的遗漏已摘除——llm.py 的 supervisor GO 优先调用、FREE_ALL_FAIL 死分支、
# _chat_go/_attempt_go 函数及下方 GO_URL/GO_KEY/GO_MODEL_* 四项死配置全部删除。
# 仅保留 GO_FREE_QUARANTINE_S（zen 直连备通道的免费故障隔离窗口仍在引用）。
# 回滚：git revert 本提交。
GO_FREE_QUARANTINE_S = 3600
LLM_TIMEOUT_S = 180          # 单次尝试硬超时（看门狗线程强制，适配深度推理模型 omen-alpha）
LLM_TOTAL_BUDGET_S = 480     # 单次 chat() 调用总墙钟预算（8 分钟封顶）
LLM_TRIES_PER_MODEL = 2      # 单模型重试次数（限速严重，必须重试）
LLM_ROUNDS = 2               # 整池轮换圈数
# 指数双倍退避（免费模型多人拥挤时，退让效果远好于固定间隔；总预算仍由 LLM_TOTAL_BUDGET_S 封顶）
LLM_BACKOFF_BASE_S = 4.0      # 常规失败首退避：4s → 8s → 16s ...
LLM_BACKOFF_429_BASE_S = 15.0 # 限速首退避：15s → 30s → 60s ...
LLM_BACKOFF_CAP_S = 120.0     # 单次退避上限
LLM_BACKOFF_JITTER = 0.25     # 抖动比例（防同步惊群）

# ---- D-017 LLM 备用通道（董事会 2026-08-24 指令：opencode 链路严重劣化时的最后兜底）----
# 供应商只授权 stealth/ox-alpha 一个模型（推理型：max_tokens 太小会 reasoning 吃光预算 content=null）。
# key 从环境注入（agent.env 提供 BACKUP_API_KEY），代码零凭证。切换/重试策略见 llm_backup.py 模块头。
BACKUP_LLM = {
    "enabled": True,
    "url": _LLM_SS["backup_url"],          # ← 单一真源，勿就地写字面量
    "key_env": _LLM_SS["backup_key_env"],
    "model": _LLM_SS["backup_model"],
    "timeout_s": 120,          # 推理模型出字慢，单次尝试放宽
    "min_max_tokens": 4000,    # 推理额度保底，避免思考未完即截断
    "breaker_after": 2,        # 连续 N 次主链全败 → 熔断
    "cooldown_base_s": 60,     # 冷却基数，按连击指数×2
    "cooldown_cap_s": 900,     # 冷却封顶 15 分钟
    "probe_interval_s": 300,   # 熔断期主链探测间隔（半开→closed）
    "daily_token_cap": 300000, # 备用日 token 软上限（当前挂牌免费，护栏防政策变化）
}

# ---- 闭门会议第二供应商席（council 异源对抗）----
# 2026-09-21 统一：地址/模型/凭证变量名从 council.py:39 的内联字面量收归此处。
# 2026-09-23 D-057 停用：用户指令三席全换 gpt-6-luna（同模型、独立对话窗口），
#       跨供应商副席路由随之失活——council._secondary_seat() 对空表返回 None，
#       挑战官/合规官回落 llm._chat_ark 走 config.ARK_MODEL_CHALLENGER/COMPLIANCE。
# 2026-09-23 D-058 维持停用：双模型分工下对抗两席已由 commandcode 画像角色实现
#       （challenger/compliance = deepseek-v4.1，模型级异源 + 独立调用窗口），
#       本跨供应商副席无存在必要；且其原模型 id …expires-on-0910 已过期。
#       恢复 B-5 副席：取消注释还原下方原字典即可（数据仍在 _LLM_SS，
#       完整原件见 backups/gpt6luna_20260923/config.py.bak / tag pre-gpt6luna-20260923）。
LLM_COUNCIL_SECONDARY = {}
# LLM_COUNCIL_SECONDARY = {   # ← D-054 时原字典（D-057/D-058 停用；恢复时整体取消注释）
#     "url": _LLM_SS["council_secondary_url"],
#     "key_env": _LLM_SS["council_secondary_key_env"],
#     "model": _LLM_SS["council_secondary_model"],
#     "compliance_model": _LLM_SS["council_secondary_compliance_model"],
#     "skip_when_provider": "deepseek_official",   # 主链已是该提供商时不得复用（否则同源）
# }

# ---- 运行节奏 ----
UPTIME_LIMIT_MIN = 110       # 进程最长存活：超时主动退出，systemd 拉起全新进程（Worker 隔离/防内存膨胀）
CYCLE_SLEEP_S = int(os.environ.get("CYCLE_SLEEP", "5"))       # 两个完整循环之间休眠：5s 效率拉满
BACKTEST_TIMEOUT_S = 20 * 60  # 单批回测子进程硬超时

# ---- 行情（v4：只做合约永续，手续费0.016%，无回撤上限）----
STOCKS = []                                     # 只做合约，已移除美股
FOCUS_SYMBOLS = ["BTCUSDT"]                     # Board Directive 026 单交易对硬约束
# D-018 标的宇宙卫生：归零/退市死符号不得回流（LUNAUSDT/FTTUSDT/PEPEUSDT）；
# PEPE 必须使用合约口径 1000PEPEUSDT。CRYPTO 是数据/生态位宇宙，交易焦点由 FOCUS_SYMBOLS 锁定。
CRYPTO = ["BTCUSDT", "1000PEPEUSDT"]            # D-001 / D-026: 交易焦点专注 BTCUSDT 永续单一标的
TF_MINUTES = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "4h": 240, "1d": 1440}

# ★2026-09-18 裁定（宪法 D-052；授权：管理员"专业的事情你来定"）：1m 退出回测周期集。
# 依据全部为实测，四项独立成立：
#   ① 结构性不达标：D-028 Tier-1 是「最新 1 年」硬门禁。1m 覆盖 1 年需 525,600 行，
#      而现窗口 100,000 行的搜索段仅 0.11 年（≈40 天）、锁定段仅 0.03 年（≈11 天）
#      ⇒ 1m 在当前窗口下结构性地不可能通过 Tier-1，只能产出拒绝。
#   ② 内存不经济：1m 达 Tier-1 需 525,600 行，实测单次载入峰值 423MB（2 年 745MB）。
#      WORKER_MAX_PROCS = os.cpu_count() = 2 且 CRYPTO 有 2 个标的 ⇒ 两个 1m 分片可并发，
#      峰值逼近 MemoryMax=1200M（本机有 OOM 历史，OOMScoreAdjust=800）。
#   ③ 成本口径最差：SLIPPAGE_BPS_BY_TF["1m"]=4.0，为全周期最高（点差+逆向选择最重）。
#   ④ 性价比：D-001「日内敏捷」由 5m 承接——5m 只需把窗口补到 105,120 行即达 Tier-1
#      （实测 107MB / 2.6s），比 1m 达标路径便宜一个数量级。
# 保留物（不删）：data/crypto_perp/1m 缓存、TF_WINDOW_ROWS["1m"]、MIN_BARS_PER_TF["1m"]、
#   CRYPTO_STALE_TF["1m"]、TF_MINUTES["1m"] 全部保留。
# 回滚：把 "1m" 放回本列表即可（窗口侧已按新判据预置为 525,600），工程侧无需其他改动。
CRYPTO_TFS = ["5m", "15m", "1h", "4h"]       # 最高4h；1m 见上方 D-052 裁定，暂不参与回测

# ★2026-09-18 U 项（授权来源：用户目标轮次指令「交易对放开至（biance 成交量前10）…
#   自主完成并上线」；施工分期见 docs/施工总纲_2026-09-18.md）：
# 标的宇宙的**单一真源**。本块只是声明，取值逻辑全部在 agent/universe.py。
#
# 现状 = FIXED / ["BTCUSDT"] ⇒ 与放开前**逐处行为一致**（U1 只建真源、不改行为）。
#
# ⚠ 真锁不在本文件（实测）：FOCUS_SYMBOLS 全仓**零消费点**（唯一消费者
#   ceo_controls.is_symbol_allowed() 无人调用），CRYPTO 只是数据生态位。
#   真正卡住非 BTC 标的是三处独立机械锁，全在无 D-046 授权的禁区文件内：
#     nodes/evolve_pop.py:89   e["spec"]["symbol"] = "BTCUSDT"（主动改写）
#     population.py:710        if sym != "BTCUSDT" ...: continue（无条件清除）
#     nodes/evolve_gate.py:139 门禁复核重建 spec 丢掉原 symbol
#   详见施工总纲 §3.1。
#
# 放开路径：U2 把上述三处改为经 agent/universe.py 取值（FIXED 下行为不变）
#   → U3 生成点时排程 state/universe_schedule.json → U5 切 UNIVERSE_MODE="PIT"。
# 为什么是 PIT 而非"今日前10名单"：后者用锁定段末端信息选样 = 前视，见施工总纲 §4。
# 回滚：UNIVERSE_MODE="FIXED" 且 UNIVERSE_FIXED=["BTCUSDT"] 即为放开前行为。
#
# ⚠ 未闭合：本文件 :299 注释「Board Directive 026 单交易对硬约束」与宪法 D-026
#   （单调确定性出场与净值平滑度第一，无标的条款）**不是同一条**；真正那份指令是
#   docs/BOARD_DIRECTIVE_026_INTRA_WEEK_ASYMMETRIC_PAYOFF_PLAN.md。属"一个编号两套语义"，
#   须连宪法修订一起改，故**本轮不动**（见施工总纲 §6）。
UNIVERSE_MODE = os.environ.get("UNIVERSE_MODE", "FIXED")   # FIXED | PIT
# ── D-080（2026-09-28，用户令「开放标地」；授权：§1.2 全权 + 用户明示「随你」��────
# **预登记**：名单在**看到任何 OOS 之前**定死，依据是**广度（p90）**，不是 max。
#   max 排序会把 SOLUSDT 排第一（3.380），但它的 p90 只排第 4（0.831）
#   ⇒ 用 max 选就是赢者诅咒（2026-09-29 我本人栽过：拿全窗夏普当成绩报给用户）。
# 依据（trials_ledger 46157 行，现役周期）：
#   BTCUSDT 样本 10280 正比例 32.4% p90 1.247 │ DOGEUSDT 3911 31.7% **p90 1.433**
#   BNBUSDT 3923 25.8% p90 1.025 │ SOLUSDT 4003 24.6% p90 0.831 │ ZECUSDT 3905 21.8% p90 0.688
#   ⇒ **DOGE 的 p90 高于 BTC，而 BTC 样本量是它的 2.6 倍** ——
#     「BTC 竞争太激烈、搜得最多反而 p90 更低」得到量化支持。
# ⚠️ **本条不会解决 edge 问题**（不得据此期待）：
#   `expected_max_sr = σ·√(2·ln(N))`，扩到 5 标的 ⇒ 格子数约 20（原 8）⇒ **门槛更高**。
#   现有最好 5m 成绩 SOLUSDT 3.380，真实窗口（0.57 年）下 DSR 门槛 ≈ **8.0** ⇒ 差 2.4 倍。
#   本条改变的是**搜索空间与可检验性**（41 格 → 20 标的×周期格），不是"必然找到 edge"。
# 回滚：本行改回 ["BTCUSDT"] 即完全恢复（FIXED 模式是行为等价的开关）。
# ── D-082（2026-09-29，**撤销 D-080**）：生产 systemd 实为 `UNIVERSE_MODE=PIT`，
#   `active_symbols()` 走 `bucket_at(at)["symbols"]`，**根本不看本行** ⇒ D-080 放开的
#   5 标的名单在生产是**死代码**。且 `strategies/c3193..c3199.json`（早于该改动）已显示
#   系统按 `UNIVERSE_CYCLE_BUDGET=3` **轮转搜 10 个标的**、每标的份额精确 1/3
#   ⇒ 「换标的」诉求本已满足，且 PIT 时点前 10 **无前视**，优于按 p90 人为手挑 5 个。
#   留一个 PIT 下失效的名单危害是「**误导**」：回滚路径一旦切回 FIXED，
#   会静默拿到那份「预登记 p90 依据」的名单，而该依据在 PIT 架构下不适用。
#   真正的不变式（轮转不得塌成单标的）改由 `tests/test_universe_rotation.py` 机械锁守。
UNIVERSE_FIXED = ["BTCUSDT"]        # 仅 FIXED 模式生效；生产跑 PIT，本行是**回滚锚点**
UNIVERSE_N = 10                     # PIT 模式每再平衡日取成交额前 N（用户要求 = 10）
UNIVERSE_LOOKBACK_D = 30            # PIT 排名回看天数（成交额滚动窗）
UNIVERSE_REBALANCE = "monthly"      # PIT 再平衡频率
UNIVERSE_SCHEDULE = str(D_STATE / "universe_schedule.json")

# ★成本护栏（生产实测 2026-09-18，决定了"放开"**不能**做成单轮铺满 10 标的）：
#   单标的单轮墙钟 531~606s（cycle 1908=606 / 1909=531 / 1910=559，实测自 logs/agent.log）；
#   UPTIME_LIMIT_MIN=110，main.py:241 在存活超 110min 时主动回收进程。
#   ⇒ 线性放到 10 标的约 90~100 min/轮，会撞上进程存活上限、轮次中途被打断。
#   故：每轮只搜 UNIVERSE_CYCLE_BUDGET 个标的（轮转、无状态、可复现），
#   靠**多轮累积**出横截面 —— 这也符合 R8 实测的功效需求（需 5~8 个标的累积尾部事件）。
#   0 = 每轮搜全部（= 放开前行为）。
UNIVERSE_CYCLE_BUDGET = int(os.environ.get("UNIVERSE_CYCLE_BUDGET", "0"))
# 条数上限基数（#42·二 结构饿死整改，2026-09-19）：spec 条数 cap = UNIVERSE_STRUCT_CAP × 本轮标的数。
#   旧 `specs = _uniq[:20]`（nodes/strategy.py:1628）是绝对条数上限：PIT 下 1 条结构展开成
#   10 条带标的 spec ⇒ cap 只容 2 条结构，第 3+ 结构（轮换/变异/兜底）按插入序被砍 ⇒ 结构维度饿死。
#   FIXED（UNIVERSE_FIXED=["BTCUSDT"]）⇒ ×1 ⇒ cap=20 与旧行为逐字节恒等；PIT 10 标的 ⇒ cap=200。
#   上限值由闸门 10 实测调档（实测单轮回测条目超预算 >30% ⇒ 改本值，不返工代码）。
#   ⛔ 与 UNIVERSE_CYCLE_BUDGET（每轮搜索的标的数，成本护栏）是两个旋钮，不许混用。
# 回滚：删掉本行 + strategy.py 恢复 `specs = _uniq[:20]`（tag pre-struct-cap-20260919）。
UNIVERSE_STRUCT_CAP = 20
# 自进化（系统级）：agent 可改自己代码，但 opencode 反代理、终审门禁、精算底座与风控配置绝对禁止篡改
FORBIDDEN_FILES = [
    "ocexec.py", "ocserver.py", "llm.py",
    # D-048 拆分后：终审门实际载体（facade evolve.py 与四个子系统必须同列，
    # 否则禁区哈希守卫对真实门禁代码不设防——2026-09-13 审计 P0-1）
    os.path.join("nodes", "evolve.py"),
    os.path.join("nodes", "evolve_gate.py"),
    os.path.join("nodes", "evolve_pop.py"),
    os.path.join("nodes", "evolve_review.py"),
    os.path.join("nodes", "evolve_inplace.py"),
    "backtest_lib.py",
    os.path.basename(__file__),
    "population.py",
    "council.py",
    "worker_pipeline.py",
    "daily_report.py",
    # 治理面（2026-09-13 审计 P0-1 连带）：凭据门校验本体 / CEO 控制面 / 验收仪器
    "deliver.py",
    "ceo_controls.py",
    "instrument_registry.py",
    "canary.py",
    "audit_lookahead.py",
    "positive_control.py",
    # D-128（2026-11-02）：评估器必须对自愈层不可改。
    # 优化器若能改评估器，它做的第一件事就是把判据调松让指标好看 ——
    # 那么「改好了还是改坏了」就永远无法分辨，这正是本块存在的全部理由。
    # 注意：禁区防「自愈层乱写」，锚防「改坏了没人知道」，两者不可互相替代（D-075）。
    "independent_eval.py",
]
SELF_IMPROVE_EVERY = 5   # 每 N 轮触发一次系统级自我审视+改码
# D-060（2026-09-23 用户令）：改码层独立模型 glm-5.3-flash；LLM 执行器一日仅一次调用；
# 当日发现的问题记录于 audit_hotfixes，交 CEO 层裁定是否自愈；获准后经 ceo_orders 派发本层执行。
# 落地：SELF_IMPROVE_MODEL(env) + self_improve._quota_* 日闸（一日一次，尝试即计费）。



SELF_IMPROVE_MODEL = os.environ.get("SELF_IMPROVE_MODEL", "")
TF_TARGET_BARS = {tf: int(5 * 365.25 * 1440 // m) for tf, m in TF_MINUTES.items()}
CRYPTO_STALE_TF = {"1m": 86400, "5m": 86400, "15m": 86400, "1h": 2 * 86400,
                   "4h": 2 * 86400, "1d": 86400}
STOCK_STALE_DAYS = 3
MIN_BARS_PER_TF = {"1m": 50000, "5m": 20000, "15m": 8000, "1h": 2000, "4h": 600, "1d": 200}

# ---- 样本窗口单一真源（2026-09-18 路线丙；修复"留出集失效"）----
# 背景：回测的数据窗口此前在四处各自决定（worker.py / nodes/strategy.py /
# combo_structure.py 截到 10 万行，而终审门 nodes/evolve_gate.py:_load_rows 吃全量）。
# 但 backtest_lib.run_backtest 的 mode 契约——search 扣掉末段 LOCKED_FRACTION、
# locked 只评估末段 LOCKED_FRACTION——**只有两侧拿到同一个 rows 时才成立**。
# 两侧 N 不同 ⇒ backtest_lib.py:35 写明的"locked 段从未进入 search 视野"不变量被打破：
# 实测 1m/5m 的搜索评估段 100% 落在锁定段内部（1m 锁定段达搜索段的 6.9 倍）。
#
# 本表是**唯一定义**：所有消费方只能经 window_rows(tf) 取值，任何调用点不得再自行截断。
# 取值与历史 MAX_ROWS_PER_SHARD 一致（100_000）⇒ 对搜索段行为零改变；
# 1h/4h 的全量行数（43,830 / 10,957）本就低于该上限，行为完全不变。
# 调整本表 = 调整"每个周期看多少历史"，属**治理参数**（须同步评估 TPY 门禁
# min_trades_per_year=52（R3 2026-11-18 由 120 下调）与统计充分性），不是工程细节。
#
# ★2026-09-18 补充判据（宪法 D-052）：窗口不是"统一行数"，而是
#     window_rows(tf) = max(该周期 1 年行数, 100_000)
# 依据 D-028 Tier-1「最新 1 年」硬门禁：**可见样本必须至少覆盖最近 1 年**，
# 否则该周期结构性地无法进入 Tier-1（实测：100,000 行对 5m 只覆盖 347 天，差 18 天）。
# 各周期 1 年行数：1m 525,600 / 5m 105,120 / 15m 35,064 / 1h 8,766 / 4h 2,192 / 1d 366
# ⇒ 只有 1m、5m 需上调；15m 起其 1 年行数低于 100,000，保留历史基线 100,000 不变。
# 行为影响：15m/1h/4h/1d 零改变（仍 100,000）；5m 100,000→105,120（搜索段 0.54→0.57 年，
# 锁定段 0.14→0.149 年）；1m 条目按新判据预置为 525,600，但 1m 已退出 CRYPTO_TFS（见上）。
TF_WINDOW_ROWS = {"1m": 525_600, "5m": 105_120, "15m": 100_000,
                  "1h": 100_000, "4h": 100_000, "1d": 100_000}
DEFAULT_WINDOW_ROWS = 100_000


def window_rows(tf):
    """样本窗口（行数）的**唯一**取值入口。未知周期回退默认值。"""
    try:
        return int(TF_WINDOW_ROWS.get(str(tf), DEFAULT_WINDOW_ROWS))
    except (TypeError, ValueError):
        return DEFAULT_WINDOW_ROWS

CODE_VERSION = "v5.1"

# ---- 行情数据路由（第一性原理：按可用性选路+短超时快失败，绝不长挂）----
# 优先级：① clash 可达→走本地代理 ② clash 不可达→经SSH隧道用服务器中继拉取 ③ 都不行→直连短超时
DATA_CLASH_HOST = os.environ.get("DATA_CLASH_HOST", "127.0.0.1")
DATA_CLASH_PORT = int(os.environ.get("DATA_CLASH_PORT", "7897"))
DATA_RELAY_URL = os.environ.get("DATA_RELAY_URL", "http://127.0.0.1:8752/fetch")
DATA_RELAY_HEALTH_URL = os.environ.get("DATA_RELAY_HEALTH_URL", "http://127.0.0.1:8752/health")
DATA_ROUTE_TTL_S = 60
DATA_TOPUP_MIN_GAP_S = int(os.environ.get("DATA_TOPUP_MIN_GAP_S", "900"))
DATA_TOPUP_MAX_PAGES = int(os.environ.get("DATA_TOPUP_MAX_PAGES", "30"))  # 单次补齐最大翻页数(渐进填平,防长阻塞)  # 同数据集最小远程刷新间隔(秒)，防同cycle多批重复拉取         # 路由决策缓存秒数
DATA_DIRECT_TIMEOUT_S = 10    # 直连兜底硬超时
DATA_CONNECT_PROBE_S = 0.5    # clash 端口探测超时

# ---- 回测并行（数据集分片：每子进程加载一份(symbol,tf)并算完其全部策略）----
WORKER_PARALLEL = os.environ.get("WORKER_PARALLEL", "auto")   # auto|on|off
WORKER_MAX_PROCS = int(os.environ.get("WORKER_MAX_PROCS", "0"))  # 0=cpu_count
WORKER_NUMBA = os.environ.get("WORKER_NUMBA", "auto")         # auto|on|off（指标JIT，缺库自动回退纯Python）

# D-019/D-020 架构裁定 + 法证审计整改：模板清单 = factor_combo 多因子中台的因子基因池。
# ① liquidity_grab 已被 template_rejection.json 熔断(33次终审拒绝) → 从生成菜单清除；
# ② rsi_reversion 虽已熔断(588次)但为均值回归基础因子（combo 组件基因池契约，
#    tests/test_config_integrity.py::test_d019_d020_frozen_templates_not_generatable 锁死），
#    其单模板独立出线路径由 template_breaker.active_templates() 运行时熔断隔离 +
#    evolve._final_gate D-003 模板白名单双重拦截，combo 内仍可作组件贡献协方差；
# ③ orderflow_imbalance / iceberg_detection 为中台必需因子输入，保留。
TEMPLATES = ["rsi_reversion", "orderflow_imbalance", "iceberg_detection"]
# 冻结基因黑名单——拦截确定性失效的死家族（sma_cross, momentum, bollinger_breakout, ema_cross）
FROZEN_TEMPLATES = {"sma_cross", "momentum", "bollinger_breakout", "ema_cross"}
# 手续费率下调 20%：从 0.02% (2.0 bps) 降至 0.016% (1.6 bps)
FEE_BPS = 1.6                 # 单边手续费 0.016%（合约 maker/VIP 优惠费率）
SLIPPAGE_BPS = 0             # 历史基线：显式滑点输入为 0（保留以兼容 _slip_bps 的 base=None 回退）
# 【2026-09-14 用户批准】按周期分级的滑点下限（bps/单边）。
#
# 背景（实测，非推断）：**生产基线此前滑点恒为 0**。逐笔核算 `trades_detail`：
#   旧配置(0bps) Σ滑点=0.000000 / 179 笔；新配置(2.5bps) Σ滑点=0.124226 / 179 笔。
# 与此同时 `_simulate` 的自适应分支只在 `adaptive_slippage=True` 时激活，而常规轨
# 从不传该开关（仅 cost_stress 传）⇒ **常规轨滑点从未计费**。项目自查文档亦早已
# 记录 `_slip_bps` 为「全库无调用点的死代码」（RECHECK_REPORT.md:163）。
# 因此本表不是"把隐含常量显式化"，而是**给基线补上一个此前完全不存在的成本项**。
#
# 性质声明（D-015 诚实纪律）：下表是**结构性假设，不是实测标定**。
# 我们**没有** BTC 永续的订单簿/成交回报数据，无法反推真实成交滑点。
# 取值依据仅两点：① 相对买卖价差随 bar 周期缩短而放大（短周期更接近 taker、
# 逆向选择更重）；② 以 2.5bps 为主锚点（≈ BTC 永续典型点差量级），不引入更激进假设。
#
# 成本量级（1627 窗口实测，杠杆 1.39）：逐笔往返滑点 = 2×1.39×2.5bps = 0.000694 权益，
# 占单笔风险单位(0.025) 的 **2.78%**；相对手续费 0.000444 高出 **1.56×**；
# 使合计摩擦/净收益从 5.95% 升至 16.81%。E_GATE=0.20R 中约 **13.9%** 被滑点吃掉。
# 门禁通过数不变（6/10），即本项**未杀死任何存活候选**，只让边缘候选回归负值。
#
# 生效方式：作为 `run_backtest` 解析基线 eff_slip_bps 的依据（base），**撮合路径零改动**。
# 显式传入 slip_bps 的调用路径不受影响（仍原样生效，见 backtest_lib 的 V-D-04a 注释）；
# 故 `cost_sensitivity` 的压力轨仍固定 5bps，其"基线与压力只差费率"的设计性质得以保留。
SLIPPAGE_BPS_BY_TF = {
    "1m": 4.0,     # 结构性假设：点差+逆向选择最重
    "5m": 2.5,     # 主锚点；测得的自适应 0.25*sd 中位为 2.46bps，二者量级一致
    "15m": 1.0,
    "1h": 0.5,
    "4h": 0.5,
}
SLIPPAGE_BPS_DEFAULT = 2.5   # 未知 tf / 空 tf 的回退
# 怀疑一切方法论 v2
OOS_FRACTION = 0.4           # 评估区内后 40% 为样本外
LOCKED_FRACTION = 0.15       # 末段锁定测试集：进化搜索永远不可见，仅终审判一次
WF_FOLDS = 4                 # walk-forward 分块数
PERM_K = 200                 # 置换检验次数
PERM_BLOCK = 20              # 分块长度
# ---- 养蛊+收紧漏斗（D-003）：相对竞争与收紧参数，不是筛选门槛 ----
# 固定门槛废则（2026-09-06 法证审计修订）：盈亏比/胜率等**风格类**固定门槛维持废除，
# 候选按相对适应度排名生存；但宪法**底线类**硬门禁不可豁免——D-001 底线（与 objective_floor 一致：payoff≥1.50 / ≥52 笔/年 / 持仓≤7 天）、
# D-028 Tier1 准入、D-016 风控红线（详见 VALIDATE_RULE 与 evolve._final_gate）。
# 下列只是"机制旋钮"：保持率随世代收紧、有限验证/优化槽位。
FUNNEL = {
    "keep_ratio_start": 0.85,   # 首代候选保留比例（相对排名生存）
    "keep_ratio_floor": 0.30,   # 收紧下限（最紧时仍保留30%候选）
    "tighten_step": 0.03,       # 每代收紧幅度（漏斗不断收紧）
    "validate_slots": 2,        # 每代可进入终审(验证)的槽位数
    "optimize_slots": 3,        # 每代可获得邻域优化预算的候选数
    # ── 区域新颖度偏好（2026-09-12 新增，依据见 ARCHITECTURE_REVIEW_2026-09-12 §11/§14）──
    # 实测：`optimize` 的置信域微调 |Δw| ≤ 0.1 对应 param_distance ≈ 0.0250，
    # 而终审门区域防重阈值 eps = 0.06 ⇒ **其产出到达终审门时结构性必然被判
    # "锁定集近邻区域已测过"**。结果是漏斗末段每轮都在打磨已经烧过的区域，
    # 而终审门 7/8 的拒因正是这一条（台账：706 次区域记账 vs 仅 140 次真正评估过锁定集）。
    #
    # 处置**不是**放松区域防重（那是 L1-4/C 为一桩实测事故立的硬约束，且
    # "花锁定集预算打磨未验证家族的 ±0.1 权重"本就是 D-001 要防的参数过拟合）；
    # 而是让漏斗**自己感知区域新颖度**：家族评分对"该区域已被烧过"施加惩罚，
    # 使末段优先打磨**尚未消耗过锁定集预算**的家族。
    # **不改变任何门禁，只改变"打磨谁"。** 取惩罚而非硬过滤：全部烧过时优雅退化。
    "burned_region_penalty": 0.5,
    # 防清零下限也随世代收紧（D-003 漏斗不断收紧）：若保留下限定死(24)，
    # 一旦候选数≥24，keep 永远被 floor 顶住=漏斗失效（囤蛊而非养蛊）。
    # 从 24 每代压向 cand_floor_min，纯机制参数（防种群清零的安全下限），不是筛选门槛。
    "cand_floor_start": 24,
    "cand_floor_min": 10,
    "cand_floor_step": 0.10,
    # 终审拒绝冷却（相对竞争机制，非硬杀）：同一假设近 N 轮在终审门被拒后，
    # 验证槽位排序被软降级（惩罚值见下），把有限槽位让给新假设，期满自动恢复竞争。
    "gate_reject_cooldown": 8,
    "gate_reject_penalty": 1.5,
    # 家族多样性保留（养蛊机制，非筛选门槛）：候选生存以相对适应度排名为主，
    # 但把保留槽位按此比例留给"将被整体剪光家族"各自最强成员——防最强家族克隆体
    # 独霸育种池（单蛊退化=漏斗失去竞争）；纯相对机制，随 keep 同比例收紧。
    "diversity_reserve_frac": 0.25,
    # ── 区域防重预算计数器（2026-09-13 采纳 ARCHITECTURE_REVIEW §11.6 方案 (b)）──
    # 实测（继任会话 2026-09-13）：区域新颖度惩罚上线后拒因分布**仍为 88.9% 区域防重**
    # （近 13 条 92.3%）⇒ "对齐无效"，结构性冲突依旧。预算量化：state.locked_tested_regions
    # 全部 628 个区域**均只评估过 1 次** ⇒ 允许每区域有限次复验的边际成本 ≈ 每轮 1~2 次
    # 锁定集评估（单次 10~70s），预算完全可承受。语义：同区域允许至多 N 次**近邻**复验
    # （精确重复仍被 locked_tested 一票否决；全部统计门/DSR 严格照旧），第 N+1 次起才拦。
    # 这同时保留 L1-4/C 事故约束的本意（防**无限**重走漏斗），只是把"一次定生死"
    # 改为"有限次验证"。设为 1 即回退到旧行为。
    "region_max_visits": int(os.environ.get("REGION_MAX_VISITS", "3")),
}
TARGET_TPY = 250.0              # 换手软偏好（约1~1.5天一单，250单/年）：鼓励敏捷高换手的机制旋钮；
                                # 下方 VALIDATE_RULE["min_trades_per_year"]=52 才是 D-001/D-028 硬地板（一票否决；R3 2026-11-18 由 120 下调）

# ---- 方案 B 进化多样性与防塌缩配置 (D-009) ----
DIVERSITY_CONFIG = {
    "max_per_niche": 8,          # 每个生态位(template@symbol@tf)在种群中最大保留条数（防单家族垄断）
    "novelty_weight": 0.20,       # 复合排序中新颖度分位数权重 (0.0~1.0)
    "k_nn": 3,                    # 新颖度计算的 k 近邻数
    "micro_eps": 0.06,            # 参数归一化曼哈顿距离微调判定阈值
    "locked_eps": 0.06,           # 锁定集区域级防重判定阈值
    "greenhouse_quota": 4,        # 每轮为休眠/濒危生态位保留的强制探索配额
    "max_speciated_parents": 5,   # 每轮从不同生态位 Top 1 提取的亲本数上限
}

# 安全轨（O-004 成本口径真实，唯一绝对底线，不算筛选条件）：
# 高频策略必须过成本敏感性检查——按真实taker口径(手续费上浮+滑点)重算，
# 若 OOS 收益由正转负 → 安全轨拒绝。
HIGH_FREQ_TPY = 60             # 超过即视为高频，必须过成本敏感性检查
COST_STRESS_MULT = 2.5         # 手续费压力乘子（0.02%→0.05%，taker口径）
SLIP_STRESS_BPS = 5.0          # 压力滑点（bps/单边）

# ---- D-016 & D-014 风控红线（董事会 2026-08-27 施工总蓝图修正案）----
# 标的价格止损全面解绑，单笔净值风险物理锚定，账户级回撤预算 45% + CPPI 阶梯自衰减
RISK_RULE = {
    "target_risk_pct": 0.025,   # D-016 单笔账户基准净值风险目标 (2.5%)
    "max_trade_loss": 0.040,    # D-016 单笔最大亏损(权益口径)：仅作为极端滑点兜底熔断
    "consec_stop_breaker": 10,  # 连续止损熔断线 (10 次，Board Directive 026)
    "mdd_retire": 0.45,         # D-014 45% 账户代际日落退役线 (50%±10% 黄金中枢)
    "cppi_cushion_enabled": True, # D-014 启用 CPPI 阶梯自衰减
}
# D-016 物理底线（法证审计 R3.1，2026-09-06）：连续止损熔断的宪法地板 = 4 次。
# RISK_RULE["consec_stop_breaker"]（含 CEO 覆盖项）只能收紧（更小），不得放宽到此地板之上；
# evolve._final_gate 按 min(覆盖项, CONSEC_STOP_FLOOR) 执法。
CONSEC_STOP_FLOOR = 4

# ---- D-021 自由无控动态杠杆配置 (1-100x) ----
LEVERAGE_CONFIG = {
    "unconstrained": True,      # 杠杆封印解除，完全自主探索
    "min_leverage": 0.10,       # 最低 0.10x (支持超宽止损)
    "max_leverage": 100.0,      # 最高 100.0x 动态浮动
    "default_leverage": 1.0,    # 无止损策略默认杠杆
    "target_risk_pct": 0.025,   # 目标风险预算 r* = 2.5%
    "max_portfolio_heat": 0.10, # 组合并发持仓总风险暴露不超过 10%
    "mmr": 0.005,               # 维持保证金率 0.5%
}

# 验证门 v5（交易者口径：日内 + 约3天一单换手 + 高盈亏比 + 胜率；无回撤上限）
# 废则修订（2026-09-06 法证审计，对齐 D-001/D-028）：风格类固定门槛（profit_factor/win_rate）
# 维持废除为存档参考；**年化频次 min_trades_per_year=52 为 D-001/D-028 绝对硬门禁**（R3 2026-11-18 由 120 下调；
# 与 objective_floor 一致：payoff≥1.50 / ≥52 笔/年 / 持仓≤7 天；一票否决，
# 由 evolve._final_gate 物理执法），不再是软偏好。保留的统计安全轨：OOS保持、置换检验、
# 时间外推、锁定集——它们属于"数据真实可信"底线。
# v5 修订（2026-09-12 DEF-1/DEF-2，董事会工单）：① 新增 D-001 非对称盈亏比硬地板
# payoff_ratio_floor（终审门禁4b 一票否决）；② 新增 min_expectancy_r 作为单笔净数学期望 E
# 的**唯一真源**，终结终审门禁(0.20R) 与搜索端/反问端/优选端(0.15R) 长期口径分裂。
VALIDATE_RULE = {
    "oos_sharpe": 0.0, "oos_return": 0.0, "oos_trades": 10, "oos_keep_ratio": 0.3,
    "min_trades_per_year": 52,   # R3（2026-11-18）基线：年化≥52笔（至少每周1笔往返交易，对齐 F3≤7天），低频死尸一票否决
    # ---- D-001 非对称盈亏比铁律（DEF-1 修复）----
    # 硬地板（实绩口径，evolve._final_gate 门禁4b 一票否决）。
    # v5.0 §2.3.1：2.0 → 1.50。ATR 自适应出场（sl_atr/tp_atr/trail_atr）令实绩赔率进一步低于
    # 设计几何（追踪截断 + 成本/滑点），2.0 会把几何上已非对称的候选误杀在终审；1.50 仍显著高于
    # 盈亏平衡 1.0，并与 workshop_payoff_floor=1.15 构成"车间准入 → 终审"两级漏斗（D-003）。
    # v4.0 沿革：取 2.0 而非 D-001 设计值 2.5，因门禁读的是含成本/滑点/追踪截断的实绩
    # avg_win/avg_loss；D-028 Tier-1 与 Novelty Shield 的 `_payoff >= 2.0` 曾与之同源。
    # D-001 更严的 2.5 设计意图（严禁微小固定止盈）仍由门禁 4c 从**参数面精确执法**（veto，未动）。
    "payoff_ratio_floor": 1.50,
    # ---- v5.0 §2.3.1 车间准入赔率地板（两级漏斗的第一级）----
    # optimize/challenge 的 P_FLOOR 只读此键，不再复用终审 payoff_ratio_floor：
    # 1.15 < 1.50 ⇒ 赔率未达终审线但已具非对称雏形的候选可进车间继续进化，而非在搜索入口
    # 就被一票否决（旧口径把终审线当准入线，掐死了 ATR 原型族的爬坡空间）。
    "workshop_payoff_floor": 1.15,
    # D-001 非对称赔率**设计目标**：仅供搜索端 population._payoff_keep 软爬坡锚点使用，
    # 不是任何门禁线（避免把设计线当实绩线用）。
    "payoff_ratio_target": 2.5,
    # ---- 单笔净数学期望 E = WR×Payoff − (1−WR) 硬阈值（DEF-2 修复，单一真源）----
    # 终审门禁4（evolve._final_gate）、搜索端（population._expectancy_factor）、
    # 反问端（challenge.E_GATE）、优选端（optimize.E_GATE）四者**必须**共用此值。
    # 方向选择：抬软门对齐硬门（0.15 → 0.20），绝不下调宪法级终审门禁——D-003 要求
    # "漏斗随世代动态收紧"，且门禁4 的 0.20R 承载着"杜绝高胜率低赔率负偏态爆仓"的
    # 唯一机械防线（下调即弱化既有门禁）。
    "min_expectancy_r": 0.20,
    "win_rate": 0.50,            # 已废除为硬门槛，仅存档参考
    "profit_factor": 1.1,        # 已废除为硬门槛，仅存档参考
    "perm_p_base": 0.10,         # 防过拟合
    "p_tiers": [(100, 0.10), (400, 0.05), (10**9, 0.02)],
    "wf_pass_ratio": 0.5,        # 时间外推：≥50%分块盈利
    "locked_sharpe": 0.0,
    "locked_return": 0.0,
    # ---- 净值形态门禁（E-2 修复 2026-09-13，单一真源）----
    # v5.0 §2.3.1：三项形态地板 0.75 / 0.75 / 1.50 → 0.0（**门禁代码原样保留**，只降阈值，便于回滚）。
    # 理由：高换手非对称策略的净值天然锯齿（大量小亏 + 少数大赢），对数净值 R²、季度正斜率占比、
    # 恢复因子这三项"平滑形态"指标与其收益结构系统性冲突，旧值把凸性候选整族误杀。置 0.0 后三门
    # 数学上恒真（R²≥0、pos_slope∈[0,1]、RF 负收益经符号隔离归 0）⇒ 事实停用；防爆仓仍由
    # evolve_gate Gate 0 与 objective_floor F1/F2/F3 兜底，安全轨未削弱。
    # v4.0 沿革：原硬编码于 evolve._final_gate，D-026(≥0.75)/D-028(≥0.70) 冲突时裁定取严 0.75。
    "equity_r2_floor": 0.0,         # D-026 对数净值拟合优度 R²（v5.0 停用）
    "pos_slope_floor": 0.0,         # D-026 季度正斜率占比（v5.0 停用）
    "recovery_factor_floor": 0.0,   # 稳健恢复因子 RF（v5.0 停用）
    "cpcv_floor": 0.60,             # CPCV 样本外效率
}

# ---- D-3 可配置目标档案（Objective Profile，2026-09-13）----
# 用户明言"目标后期会变"（当前=高换手+高赔率）。档案=目标承载参数的命名预设，
# 加载后**覆盖写入** VALIDATE_RULE——消费者（evolve/challenge/optimize/population）
# 继续只读 VALIDATE_RULE，单一事实源不变；切换目标 = 换档案名，不改任何门禁代码。
# 默认档案数值与上方 VALIDATE_RULE 字面值**逐字一致** → 零行为变更（可被单测校验）。
OBJECTIVE_PROFILES = {
    "high_turnover_asym": {     # 董事会 026 指令 / D-001 非对称赔率 / R3 每周≥1笔基线（52/年）
        "min_trades_per_year": 52,
        "payoff_ratio_floor": 1.50,
        "workshop_payoff_floor": 1.15,
        "payoff_ratio_target": 2.5,
        "min_expectancy_r": 0.20,
        "equity_r2_floor": 0.0,
        "pos_slope_floor": 0.0,
        "recovery_factor_floor": 0.0,
        "cpcv_floor": 0.60,
    },
}
OBJECTIVE_PROFILE = os.environ.get("OBJECTIVE_PROFILE", "high_turnover_asym")
if OBJECTIVE_PROFILE not in OBJECTIVE_PROFILES:
    raise ValueError(
        f"未知目标档案 OBJECTIVE_PROFILE={OBJECTIVE_PROFILE!r}，"
        f"可选: {sorted(OBJECTIVE_PROFILES)}")
OBJECTIVE_PROFILES[OBJECTIVE_PROFILE]["__active_profile"] = OBJECTIVE_PROFILE
VALIDATE_RULE.update(OBJECTIVE_PROFILES[OBJECTIVE_PROFILE])

# ---- D-009 审查层红线警报（Data Integrity Red Flag）----
# 这不是筛选门槛（D-003）：不自动拒绝任何候选。作用是"极端指标必须逐笔反推+
# 最高级警报+验收官必须正面回应"，杜绝 Sharpe 17.7/PF 12.6 式天文数字被形式主义放行。
# （2026-08-25 修复：早间 D-015 部署曾因开发基线漂移丢失此块，audit 节点连续导入失败——
#   教训：部署前除查自进化账本外，还须对"备份 vs 现网"做规范化 diff。）
RED_FLAG_METRICS = {
    "sharpe_abs": 3.0,          # |年化夏普| 超此值触发红旗（日内策略长期>3 已属异常极值）
    "profit_factor": 3.0,       # 盈亏比超此值触发红旗
}

# ---- D-045 结构可信度乘子（董事会 2026-09-12 批复）------------------------
# 批复原文（董事会，2026-09-12）：
#   「单因子出线没问题，但是在**现实概率**中非常低，不能一刀砍死」
#   「但不能为了出线而组合，像前面你调查出来的一样，另一个因子完全没作用的情况」
#
# 背景：D-003 原先以**二元否决**执行"禁单因子"（_final_gate 硬门禁 A/A2），
# 与 D-003 自己写的"严禁设立僵死机械参数门槛"相冲突；而实测（BTCUSDT 15m，
# 100k bar，26 个去重组合）显示 **46.2% 的 factor_combo 存在"零激活配重"**——
# 名义 2~3 因子、实质单因子，却因 `len(factors) >= 2` 通过了伪 combo 检查。
# 二元门槛因此同时犯两个错：砍掉罕见的**真**单因子信号，又拦不住凑数组合。
#
# 处置：改为**渐变先验**。它**只改排序先验，不放宽任何质量门禁**
# （TPY / E / 赔率 / R² / DSR / 置换 / 锁定集一律不动）。
# **关键不变量**：假组合（k_eff = 1）的乘子恒等于 single_factor_prior
# ⇒「加一个不工作的因子」不带来任何收益（凑组合无套利）。
# 机制实现见 agent/combo_structure.py::credibility_of_keff。
STRUCTURAL_CREDIBILITY = {
    "single_factor_prior": 0.35,   # 单因子/单模板/实质单因子的先验乘子（低但非零）
    "full_credit_keff": 2.0,       # 有效贡献因子数达此值即给满额（1.0）
    "redundancy_weight": 0.5,      # 与同伴共激活且恒同向（冗余、无信息增益）的因子
    "conflict_weight": 0.25,       # 与同伴共激活且恒反向（相互抵消）的因子
    "zero_keff_floor": 0.05,       # 全部因子零贡献时的地板（不归零，保证排序稳定）
}

# ---- D-007 在位版本迭代（In-place Versioning v1->v2->v3）----
INPLACE_EVERY = 20        # 每 20 世代强制对 validated 策略发起一轮在位再细化评审（周期触发）
INPLACE_MAX_VARIANTS = 24 # 单策略再细化变体预算（防爆炸）
INPLACE_TP_GRID = (0.03, 0.05, 0.08)      # 放宽止盈空间（放开利润奔跑）
INPLACE_SL_GRID = (0.010, 0.015, 0.020)   # 收紧初始止损截断
INPLACE_TRAIL_GRID = (0.02,)              # 引入移动止损

# ---- State Summary 防爆 ----
SUMMARY_KEEP_N = 8           # 滚动保留最近 N 条节点摘要
SUMMARY_TOTAL_CHARS = 6000   # 进入 prompt 的历史摘要总字符上限

# ---- 保留策略（磁盘防膨胀）----
KEEP_BACKTEST_CYCLES = 10
KEEP_STRATEGY_CYCLES = 20
KEEP_LESSONS = 60
KEEP_ANALYSIS_CYCLES = 30   # evolution/cNNN-analysis.json 保留轮数（2026-09-13 补漏：此前从未清理）

# ---- DSR 门禁测量口径（2026-09-12 治本修复：废止硬编码 var_trials=0.5）----
# 背景：evolve._final_gate 原以 var_trials=0.5 硬编码调用 backtest_lib.deflated_sharpe_ratio，
#   且 n_trials=max(state.tested_count,1) 无下限——state.json 丢失即静默退化为 N=1，门禁变空操作。
# 现改为由 agent/trials_ledger.py 的试验台账**测量** N 与 V[{SR_n}]（Bailey & LdP 2014 定义：
#   V = "the variance across the trials' estimated SR"）。以下为口径与护栏常量。
#
# 【设计取舍】var_trials 必须与 observed_sharpe 同口径 = **年化**夏普方差（已核对
#   backtest_lib:1322-1326 用日收益年化，DSR 内部再以 sqrt(ann_factor) 反年化，三者同频）。
#   理论上另一个可选口径是 H0 下 iid 采样方差 1/years（本仓库 years≈3.25 → 0.31），
#   但实测：同质桶（同 tf 同样本长度）内的夏普横截面方差为 12.0（5m/15m 更高达 13~20），
#   是 1/years 的 ~39 倍——说明日收益强自相关/候选间真实离散使 iid 先验严重低估。
#   对**拒绝型**门禁取大值（保守）是正确方向，故以台账实测为主路径。
#   审计日志同时打印 var_raw（全历史精确 Welford）与 winsor 值，可用 DSR_VAR_TRIALS_FLOOR 等覆盖。
DSR_N_FLOOR = 2500              # 累计试验数机械下限（代码注释早已承诺 N>=2500，此前从未执法）
DSR_VAR_TRIALS_FLOOR = 0.5      # var_trials 下限 = 修复前硬编码值 ⇒ 修复后严格不弱于修复前
DSR_VAR_TRIALS_FALLBACK = 1.0   # 台账样本不足时的保守回退（= backtest_lib 自身默认 sd=1.0）
DSR_LEDGER_MIN_SAMPLE = 200     # 保留样本低于此量不做"测量"，回退并大声告警
DSR_LEDGER_MAX_RECORDS = 60000  # 台账 JSONL 行数上限（超出按最旧先出裁剪）
DSR_LEDGER_RETAIN_RECORDS = 20000  # 保留样本上限（winsor 分位数估计用）
# 【T5 对抗审查 2026-09-12】经济可实现性上限护栏：
# var_trials 的横截面定义正确，但非同质样本（1m 与 1h 并存）会把估计量
# 放大两个数量级 ⇒ E[maxSR] 达到 42.7 这类经济上荒谬的值 ⇒ 门禁从
# '永不触发'翻转为'永不可能通过'（fail-closed 空操作）。超过即 fail-loud。
DSR_VAR_TRIALS_CEIL = 25.0      # var_trials 上限（E[maxSR] ∝ sqrt(V)）
DSR_SR0_CEIL = 12.0             # E[maxSR] 上限（年化夏普，12 已极激进）

# ---- 告警 ----
TG_API = "https://api.telegram.org"
