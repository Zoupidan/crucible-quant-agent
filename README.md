# Crucible — Self-Evolving Crypto Quant Research Agent (v5.1)

**自进化加密资产量化研究引擎（纯 Python 3.11 标准库 / 零第三方运行依赖）。**

自主运行 **因子学习 → 假设生成 → 多核并行回测 → 归因分析 → 对抗质询 → 权重优化 → 孤岛稳健性对照 → 终审淘汰与种群进化 → 有界自改代码与审计** 11 节点闭环。

> **核心红线**：纯研究引擎——**不托管资金、不直连交易所下单**。
> 当前代码版本：`v5.1`（`trading/agent/config.py::CODE_VERSION`）｜运行态位于 JP-Osaka VPS（当前运行中：2026-11-26 实测 `trading-agent` / `trading-tg-ceo` / `trading-alt-data.timer` 三服务 active，cycle≈18058，validated_count=0，见 [`docs/OPS_20261110_VPS_JP_Osaka.md`](file:///d:/Box/HK-交易Agent交接/docs/OPS_20261110_VPS_JP_Osaka.md)）。

---

## 核心特性（v5.1）

| 维度 | 设计与当前实现 |
|---|---|
| **零第三方依赖** | `trading/agent/` 全部基于 Python 3.11 标准库（无 `numpy` / `pandas` / `requirements.txt`），含向量化回测器、AST 插件沙箱、HTTP/LLM Keep-Alive 客户端与只读 Web 面板 |
| **11 节点 State Graph** | `learn → knowledge → strategy → backtest → analyze → challenge → optimize → control → evolve → self_improve / audit`，状态持久化于 `state/state.json` |
| **有状态撮合与 ATR 自适应出场 (v5.0/v5.1)** | 同向持仓重入锁 (`locked_dir`)、`pos_trace` 逐 bar 真实敞口、`SL/TP/Trail` ATR 自适应坐标系 + `+1R` 保本缓冲、三级内容寻址回测缓存 |
| **多门禁防过拟合验证链** | 样本窗口统一真源 `config.window_rows(tf)`、锁定末 15% 测试集物理隔离、DSR 多重检验（真实试验账本 `trials_ledger`）、置换检验、Walk-Forward、CPCV、成本压力敏感性、D-138 周频次基线 `≥ 52/yr` 与董事会底线 F1/F2/F3（`objective_floor.py`） |
| **禁区与写码守卫 (`guard.py` + D-006)** | `config.FORBIDDEN_FILES`（21 个核心信任根/门禁文件）对线上自进化 `self_improve` 绝对只读；人工运维须走 `guard.grant()` + D-006 哈希/Git 双锚校验（`tests/test_knowledge.py`） |
| **LLM 成本与缓存优化** | 静态系统提示前缀复用 + KV Cache 友好字段排序、短摘要短路与上下文摘要压缩（`LLM-CACHE`）、角色推理档隔离与 3000 token 安全地板 |
| **CEO–Worker 治理闭环** | `ceo_review` 每日系统复盘 → 统一工单账本 `ticket_store.py`（含 `tick_stale` / `resume_all` 共享重试上限防复活）+ `relax_ladder.py` 自适应阶梯 + 外部看门狗 `health_watchdog.py` |

---

## 目录导航

```text
.
├── README.md                          # 项目总览与快速入口（本文件）
├── AGENTS.md                          # Agent 与人工协作纪律、21 禁区、核心铁律与发版规范
├── CODEMAP.md                         # 代码全景地图（目录树、状态机流转、模块清单、数据契约）
├── scripts/
│   └── check_claims.py                # 结论审计轨迹核查器（校验 docs/claims_ledger.md 哈希链与锚点）
├── docs/
│   ├── OPS_20261110_VPS_JP_Osaka.md   # 唯一运行态 VPS 连接/防火墙/端口/启停手册
│   ├── STRATEGY_TEMPLATE.md           # BNK 策略交付包格式契约
│   ├── bug_fix_log.md                 # 历次缺陷修复、回滚点与验证记录
│   └── claims_ledger.md               # 结论审计轨迹（只增不改 + SHA1 哈希链）
└── trading/
    ├── DECISIONS.md                   # 董事会裁定宪法（D-001 ~ D-146，唯一权威）
    ├── agent.env.example              # 环境变量模板（真实凭据不入库）
    ├── quarantine_lookahead.py        # 前视因子离线隔离应急脚本
    ├── _research/                     # 独立统计研究工具（btgates / calib_pbo）
    ├── agent/                         # 核心引擎（55 模块 + nodes/ 16 文件（含 `__init__`） + signals_custom/ 854 插件）
    ├── deploy/                        # systemd unit 与看门狗部署文件（15 项，含 trading-tg-ceo.service、trading-alt-data.{service,timer}）
    ├── knowledge/                     # 因子/知识库索引（library.md / factor_library.md / c502 样本）
    ├── scripts/                       # 运维、基准复算、缓存探针、孤儿/密钥扫描脚本（23 项，含 collect_alt_data.py）
    ├── tools/                         # 代码级静态审计工具（audit_bare_except / audit_silent_degradation）
    └── tests/                         # 全量单元测试与 Gate 15 零写入/零联网护栏（124 个 test_*.py）
```

> **未入库目录**（见 [`.gitignore`](file:///d:/Box/HK-交易Agent交接/.gitignore)）：`agent.env*`、`*.pem`、`trading/data/`、`trading/state/`、`trading/logs/`、`trading/evolution/`、`trading/backtests/`、`trading/strategies/` 以及本地离线快照/草稿均被明确排除，仓库不含任何密钥与运行期二进制垃圾。

---

## 快速校验与常用命令

> **运行测试时工作目录必须在 `trading/` 内**（部分子进程测试使用相对 `PYTHONPATH="agent"`）。

```bash
# 1. 运行全量单元测试（含 Gate 15 零外发/零写入护栏与 D-006 禁区锚校验）
cd trading && py -3.11 -m unittest discover -s tests -q

# 2. 扫描孤儿模块（预期 exit 0，0 孤儿）
py -3.11 trading/scripts/arch_orphan_scan.py

# 3. 扫描跟踪文件中的疑似凭据（预期 exit 0）
py -3.11 trading/scripts/secret_scan.py

# 4. 校验结论审计轨迹（docs/claims_ledger.md）哈希链与代码锚点
py -3.11 scripts/check_claims.py

# 5. 检查 VPS 实时运行态（运行态一切以真机现查为准）
ssh -i "<path-to-key.pem>" -p 49222 ubuntu@66.245.221.184 "systemctl status trading-agent --no-pager"
```

---

## 文档索引

| 我要… | 请看 |
|---|---|
| 了解协作红线、禁区授权与测试部署流 | [`AGENTS.md`](file:///d:/Box/HK-交易Agent交接/AGENTS.md) |
| 定位模块职责、节点闭环与状态文件 Schema | [`CODEMAP.md`](file:///d:/Box/HK-交易Agent交接/CODEMAP.md) |
| 查阅董事会宪法级裁定与阈值依据 | [`trading/DECISIONS.md`](file:///d:/Box/HK-交易Agent交接/trading/DECISIONS.md) |
| 查阅历次修复、回滚点与审计轨迹 | [`docs/bug_fix_log.md`](file:///d:/Box/HK-交易Agent交接/docs/bug_fix_log.md) · [`docs/claims_ledger.md`](file:///d:/Box/HK-交易Agent交接/docs/claims_ledger.md) |
| 连接/运维 JP-Osaka VPS | [`docs/OPS_20261110_VPS_JP_Osaka.md`](file:///d:/Box/HK-交易Agent交接/docs/OPS_20261110_VPS_JP_Osaka.md) |
