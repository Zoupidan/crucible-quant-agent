# CODEMAP — Crucible 代码全景地图（v5.1）

> **版本基线**：`CODE_VERSION = "v5.1"` ｜ **约定**：运行时 `sys.path` 含 `trading/agent/` 与 `trading/agent/nodes/`，内部 `import` 采用扁平模块名；冲突时一律以源码为准并同步更新本文。

---

## 1. 仓库拓扑（清理后）

```text
HK-交易Agent交接/
├── README.md                          # 项目定位、核心架构与快速命令
├── AGENTS.md                          # 协作纪律、21 禁区、工程铁律与当前状态
├── CODEMAP.md                         # 本文件：代码拓扑、状态机与模块索引
├── scripts/
│   └── check_claims.py                # docs/claims_ledger.md 审计核查器
├── docs/
│   ├── OPS_20261110_VPS_JP_Osaka.md   # VPS 连接、UFW、端口与服务启停手册
│   ├── STRATEGY_TEMPLATE.md           # BNK 策略交付包 schema 规范
│   ├── bug_fix_log.md                 # 修复流水与回滚点台账
│   └── claims_ledger.md               # 结论审计轨迹（哈希链 + 源码行锚点）
└── trading/
    ├── DECISIONS.md                   # 董事会裁定宪法（D-001 ~ D-146）
    ├── agent.env.example              # 环境变量配置模板
    ├── quarantine_lookahead.py        # 前视因子离线隔离应急工具
    ├── _research/                     # btgates.py / calib_pbo.py 统计研究模块
    ├── agent/
    │   ├── *.py                       # 57 个核心引擎/基础设施/治理模块（含 D-141/D-145/D-147/D-149 新增 tg_ceo_bridge / hypothesis_registry / portfolio_engine / dsr_effective / pooled_evidence）
    │   ├── nodes/                     # 15 个 State Graph 进化节点 + __init__.py
    │   └── signals_custom/            # 854 个 AST 沙箱信号插件 + registry.json
    ├── deploy/                        # 15 个生产 systemd unit 与运维脚本（含 trading-tg-ceo.service、trading-alt-data.{service,timer}）
    ├── knowledge/                     # factor_library.md / library.md / entries/
    ├── scripts/                       # 23 个生产与离线基线/探针/审计脚本（含 D-144 collect_alt_data.py）
    ├── tools/                         # audit_bare_except.py / audit_silent_degradation.py
    └── tests/                         # 124 个 test_*.py（含 Gate 15 守卫）
```

---

## 2. 主循环状态图与治理闭环

### 2.1 State Graph 11 节点主循环（`graph.py` + `nodes/__init__.py`）

```text
learn → knowledge → strategy → backtest → analyze → challenge → optimize → control → evolve
  ↑                                                                                    │
  └────────────────────────── audit ◄──── self_improve ◄───────────────────────────────┘
```

- **调度入口**：`main.py` 驱动 `graph.step(state)`，每轮加载滚动压缩上下文 `state.context(state)`；`evolve` 执行前自动触发 `prune_guard.py` 归档即将裁剪的 `backtests/`，返回后推进 `relax_ladder_tick(state)` 并原子写回 `state/state.json`。
- **未知节点免疫**：`graph.step()` 内置闭包守卫，任意非法 `next` 自动降级回 `strategy` 并走 `t3_heal` 告警，防止服务进入崩溃循环。

### 2.2 Super-agent CEO–Worker 与看门狗治理闭环

- **每日系统评估（`ceo_review.py`）**：汇总 `stats.py` 九栏观测指标与失败特征，输出系统指令与治理建议，通过 `ceo_controls.py` 下发或路由进工单账本 `ticket_store.py`。
- **五通道统一工单账本（`ticket_store.py` + `tickets_adapters.py`）**：将研究/风控/放宽/自改进指令统一工单化，`resume_all()` 与 `tick_stale()` 共享 `_interrupt_or_fail()` 同一套重试封顶防无限复活；`board_request.py` 负责必须由人类董事会拍板的越界申请（如改写 F1/F2/F3 底线）。
- **自适应放宽阶梯（`relax_ladder.py`）**：连续停滞时按阶梯逐级探测/放宽搜索空间（先扩标的宇宙、再审慎调节，涉及底线项强制停步并走 `board_request`）。
- **外部健康看门狗（`trading/scripts/health_watchdog.py` + `health-watchdog.timer`）**：独立于主进程检测停滞、卡死、磁盘与进程异常并派发处置。

---

## 3. 核心模块清单

### 3.1 核心引擎与回测链路（`trading/agent/`）

| 模块 | 行数 | 职责 | 禁区 |
|---|---|---|---|
| `main.py` | 367 | systemd 主入口、信号处理、周期睡眠控制与主循环驱动 | 否 |
| `graph.py` | 192 | State Graph 调度器、未知节点闭包守卫、`prune_guard` 与阶梯钩子；D-154 `factor_miner_tick`（lv6 优先、每日一次摘要，`FACTOR_MINER_MODE=off` 不导入） | 否 |
| `config.py` | 1024 | 全局常量/环境读取真源：`CODE_VERSION`、`CRYPTO_TFS`、`FORBIDDEN_FILES`、`ROLE_REASONING_EFFORT`、`VALIDATE_RULE` | **是** |
| `state.py` | 242 | `state.json` 原子读写、滚动摘要防 Context 爆炸（含短摘要短路辅助） | 否 |
| `data.py` | 847 | Binance USDT-M / Spot 增量 K 线缓存与 `window_rows(tf)` 窗口真源 | 否 |
| `prefetch.py` | 132 | 独立行情预取工具（全量补齐 + 增量刷新） | 否 |
| `universe.py` | 452 | 标的宇宙单一真源（FIXED / PIT 排程读取与周期预算） | 否 |
| `universe_regen.py` | 249 | 宇宙 1d 日线与排程临近过期时的自动刷新/重生成（闸门 7） | 否 |
| `backtest_lib.py` | 3113 | 纯标准库向量化/有状态回测内核（v5.0/v5.1：`locked_dir`、`pos_trace`、ATR 自适应出场、DSR/CPCV/Walk-Forward/排列检验、3 级 CAS 缓存） | **是** |
| `factor_combo.py` | 2275 | 多因子组合引擎（因子评估、`weighted_score`/`consensus` 融合与沙箱调用；D-143/D-145 结构因子 + `event_gate`；D-146 流因子可见降级与 `flow_factor_coverage()`） | 否 |
| `hypothesis_registry.py` | 1221 | D-145 假设台账：摄入 research_briefs/worker_hypotheses/audit 瓶颈，proposed→implementing→testing→validated/falsified 状态机；D-151 `register_directed_spec`/`_settle_directed_pending`（定向 spec 未进终审记前置失败）、`factor_set_of` 因子集合去重、`record_trial_outcome(match_factors=)`；D-153 testing 续测由 `strategy._directed_hypothesis_specs` 驱动；D-154 `combo_key`/`combo_falsified_status`（跨 tf 证伪 3 次冷却）/`mark_inherited_falsified`（duplicate_of）/`_prestage_detail`（`prestage:<门>@c<cycle>[...]`）/`recent_pool_factors`（COLD_QUOTA）、`data_gap` 状态；D-154c `assign_factors`/`pick_factors_for`（新假设必填池内因子、生成时 COLD_QUOTA）、`revive_data_gaps`（`HYP_DATA_GAP_REVIVE_N`=4）、`seed_starvation`（空台账 ≥2 条）、`prompt_factor_block` | 否 |
| `factor_miner.py` | 888 | D-154 因子挖掘：LLM 通道（每日 3 名额 `miner_day.json`，静态快拒→`signal_sandbox.register`→数值合理性，缺数据记 `data_gaps.json`）与 `absorb_oss`（确定性公式、幂等）；`FACTOR_MINER_MODE` off/shadow/on（默认 shadow，只写 `signals_custom/_shadow/`）；`recent_factors` 仅返回 on 模式产物；D-154c 开源吸收独立开关 `FACTOR_MINER_OSS_MODE`（默认 on） | 否 |
| `portfolio_engine.py` | 401 | D-145 组合引擎：相关矩阵、正交选择（\|ρ\|<0.50）、反波动率加权，写 `evolution/portfolio_report.json` | 否 |
| `tg_ceo_bridge.py` | 1529 | D-141 Telegram CEO 双向桥（`trading-tg-ceo.service`）：zone_proposal 裁定、近 6h 上下文、假设/组合摘要 | 否 |
| `factor_eval.py` | 1337 | 因子库批量 IC / 相关性与活跃度评估（配合 `factor-eval-refresh.timer` 刷新） | 否 |
| `factors.py` | 101 | D-005 基础因子打分器 | 否 |
| `signal_sandbox.py` | 1123 | AST 受限插件编译沙箱、白名单内置函数、因果双算与超时隔离 | 否 |
| `params.py` | 962 | 参数空间归一化（含 v5.0 9 键可选出场参数）、邻域生成器与键规范化 | **是** |
| `population.py` | 864 | 生态位种群管理、在位保护、超龄僵尸驱逐（D-138 R2）与日落淘汰 | **是** |
| `rotation.py` | 292 | 横截面动量轮动引擎与多币种序列对齐 | 否 |
| `worker.py` | 427 | 回测子进程 Worker（数据集分片隔离执行，防止单轮内存膨胀） | 否 |
| `worker_pipeline.py` | 943 | 4-Worker 敏捷假设中台流水线（创意生成 + 确定性精算/红队前视硬检；D-152 `_builtin_factor_trees` 对内建结构因子做 AST 前视扫描；D-155a 红队否决记 `stage=worker_pipeline`、Step1/2 推理档 medium） | **是** |

### 3.2 验证门禁、基准对比与研究工具（`trading/agent/`）

| 模块 | 行数 | 职责 | 禁区 |
|---|---|---|---|
| `objective_floor.py` | 158 | 董事会三条不可放宽底线：F1 非对称盈亏比 ≥1.50 / F2 年换手 ≥52 / F3 周内持仓 ≤7d | 否 |
| `regime_eval.py` | 948 | 行情状态（Regime）条件内期望与样本充分性侧车计算 | 否 |
| `dsr_effective.py` | 200 | D-147 DSR 有效 N（去标的唯一结构簇数，下限 2500）与分层 V（(template,tf) 层内去均值 MAD，下限 max(0.5/years,0.5)），`[DSR-D147]` 新旧口径并列日志；D-155c 起默认 `DSR_V_MODE=denoised`：层内 MAD² 减 Lo 估计噪声、按候选 years 加回噪声（`matched_var`），legacy 一键回退 | 否 |
| `pooled_evidence.py` | 143 | D-149b 簇级证据合并：同 `structure_key` 全部成员过六项底线后等权合并日收益，按 D-147 N/V 算 DSR + 统一分块循环置换（0.02），作为 `_final_gate` 额外晋升路径，`[POOLED-D149]` 日志 | 否 |
| `trials_ledger.py` | 868 | Welford 在线试验台账、`var_trials` 实测估算、日聚合与 DSR 统计输入；D-154 每行带 `hyp_id`/`rationale`；D-155a `record_directed_elim` 为定向候选记 stage 丢弃（带 hyp_id） | 否 |
| `directed_elim.py` | 72 | D-155a 定向假设候选在 optimize/control/worker_pipeline 被淘汰时记 `[HYP-DIRECTED-ELIM]` + 带 `hyp_id` 的 discard（同 trials_ledger discards 文件/格式） | 否 |
| `combo_structure.py` | 467 | 因子组合结构合规扫描、去重与结构可信度先验 | 否 |
| `lifespan_window.py` | 276 | D-056 策略寿命/频次映射诊断窗口单一真源 | 否 |
| `template_breaker.py` | 241 | 失效模板家族运行期机械熔断与冷却管理 | 否 |
| `beta_baseline.py` | 462 | 无 Alpha 因子的纯粹波动率目标 + 趋势过滤 Beta 基准线 | 否 |
| `independent_eval.py` | 1600 | 第三块地基：独立只读五维评估器与 5×4 逐位前视扰动探针（UNKNOWN 不伪造 PASS） | **是** |
| `positive_control.py` | 535 | 端到端正对照验收仪器（合成强 Edge 必须通过完整终审门） | **是** |
| `canary.py` | 277 | 对抗性金丝雀自检（合成作弊策略持续攻击终审门禁，被 audit 日常调用） | **是** |
| `audit_lookahead.py` | 158 | 源码/运行态前视偏差独立验收脚本（被 `audit` 节点以子进程运行） | **是** |
| `instrument_registry.py` | 253 | 验收仪器注册表与依赖指纹校验（`canary` / `positive_control` / `audit_lookahead` 等） | **是** |
| `archive.py` | 242 | 每轮研究快照归档与回溯元数据打包 | 否 |
| `deliver.py` | 896 | 晋升策略打包为 `STRATEGY_TEMPLATE` 合规的 BNK 交付包 | **是** |

### 3.3 LLM 通道、治理、自进化与观测（`trading/agent/`）

| 模块 | 行数 | 职责 | 禁区 |
|---|---|---|---|
| `llm.py` | 1115 | LLM 统一通道：多商路由、前缀缓存兼容封装、角色超时、3000 地板、严格 JSON 提取 | **是** |
| `llm_backup.py` | 241 | D-017 备用 LLM 通道与熔断器封装 | **是** |
| `ocexec.py` | 137 | CLI 工具代理执行器（供 `self_improve` 与工具调用任务使用） | **是** |
| `ocserver.py` | 224 | CLI 服务化反代封装 | **是** |
| `token_usage.py` | 369 | 全局 Token 消耗（含 cached/input/output 统计）跨重启持久化 | 否 |
| `stats.py` | 1957 | **观测口径单一真源**：汇总 24h 窗口、漏斗、成本、LLM 健康度、被动基准、研究产出与改码治理面 | 否 |
| `daily_report.py` | 465 | 每日早 8 点 CEO 投研日报生成与多段降级简报渲染 | **是** |
| `notify.py` | 1686 | Telegram 告警与 4-Tier 治理通知中枢（含测试期外发拦截接口） | 否 |
| `ceo_review.py` | 654 | 每日 CEO 系统评审，输出宏观方向与 Mandate 指令 | 否 |
| `ceo_controls.py` | 481 | CEO 控制指令存储（`ceo_orders.json`）与重放状态管理 | **是** |
| `council.py` | 407 | 三 CEO 闭门对抗评议委员会，用于长期停滞或关键架构分歧裁决 | **是** |
| `council_distill.py` | 224 | 闭门评议备忘录压缩与长期规则蒸馏 | 否 |
| `board_request.py` | 619 | 越界变更向董事会发起审批申请的队列与通知通道 | 否 |
| `relax_ladder.py` | 1404 | 停滞期自适应放宽阶梯状态机（前置供给自探与升级节流） | 否 |
| `ticket_store.py` | 560 | Super-agent 统一工单状态机（`_interrupt_or_fail` 共享封顶、防死单复活） | 否 |
| `tickets_adapters.py` | 255 | 将 `ceo_orders` / `implement_queue` / `board_request` 等 5 通道影写至工单账本 | 否 |
| `governance.py` | 316 | 坏数据清理、因子隔离执行层 | 否 |
| `guard.py` | 411 | 写码边界守卫：拦截 `self_improve` 对禁区越权写入、记录审批提案、校验 `operator_authz.json` MD5 | 否 |
| `roles.py` | 194 | 角色权限边界与证据隔离工具 | 否 |
| `webui.py` | 246 | 纯标准库只读 Web 监控面板（默认配合 UFW/SSH 隧道访问） | 否 |

### 3.4 状态图节点（`trading/agent/nodes/`，15 节点）

| 节点 | 行数 | 核心职责 | 禁区 |
|---|---|---|---|
| `learn.py` | 1334 | 向 LLM 学习新微观结构因子概念、做去重后沉淀候选因子卡片/采购队列；D-154 `CROSS_ASSET_STRUCTURAL`（`btc_lead_lag` 改在 `CROSS_ASSET_EVAL_SYMBOL`=ETHUSDT 评估） | 否 |
| `knowledge.py` | 771 | 编译 `knowledge/entries/*.json` 为结构化 `library.md` 与 `factor_library.md` | 否 |
| `strategy.py` | 3181 | 多路策略提案（`4_worker_pipeline` / 知识库 / 种群变异 / `15m+factor_consensus` 烧透避让与引导） | 否 |
| `backtest.py` | 494 | 拉起隔离 `worker.py` 子进程并发回测并落盘指标与 `regime_eval` 侧车 | 否 |
| `analyze.py` | 729 | 归因分析本轮样本表现、更新 `lessons.json` 与短摘要短路检测 | 否 |
| `challenge.py` | 653 | 对胜出候选执行进出场假设反问、结构扫描及条件内前置门检；D-154 `[HYP-DIRECTED-ELIM]` + `record_discard` | 否 |
| `optimize.py` | 845 | 权重二次微调、ATR 自适应出场原型比较与 ±15% 参数孤岛稳健性检验；D-155a 各淘汰点记 `stage=optimize` | **是** |
| `control.py` | 149 | 参数邻域平滑对照组验证（证伪刀锋式过拟合）；D-155a 非 pass/截断记 `stage=control` | **是** |
| `evolve.py` | 629 | 种群管理主入口（串联裁决/终审/种群刷新/在位升级） | **是** |
| `evolve_gate.py` | 1323 | 终审一票否决流水线（D-138 TPY≥52、F1/F2/F3 底线、OOS/IS 期望、DSR、置换、WF、CPCV、成本压力、锁定集） | **是** |
| `evolve_pop.py` | 666 | 种群排名竞争、生态位替换、超时负 OOS 僵尸驱逐（D-138 R2）与日落退役 | **是** |
| `evolve_review.py` | 406 | 终审裁决汇总与 supervisor 二次复核 | **是** |
| `evolve_inplace.py` | 266 | 在位候选再精细化并作为新 `candidate` 重新入闸 | **是** |
| `self_improve.py` | 1633 | 有界自我代码进化节点：结合 `self_evolution` 历史摘要、S1/S2 回归验证与 `guard.py` 边界生成补丁或提案 | 否 |
| `audit.py` | 709 | 每日系统意图/因果前视审计（调用 `audit_lookahead`、`canary`）与因子池清理治理 | 否 |

### 3.5 运维与验证脚本（`trading/scripts/`、`trading/tools/`、`trading/deploy/`）

- **监控/诊断/部署探针**：`health_watchdog.py`（看门狗）、`probe_llm_cache.py`（KV 缓存探针）、`arch_orphan_scan.py`（孤儿模块扫描）、`secret_scan.py`（凭据扫描）、`rolling_diag_report.py`、`prune_guard.py`
- **基准与离线复算**：`verify_measurement_chain.py`（回测复算校验）、`run_regime_baseline.py`、`run_beta_baseline.py`、`run_independent_eval.py`、`probe_control_overfit.py`、`analysis_inputs.py`、`freeze_snapshot.py`
- **宇宙与行情维护**：`build_universe_schedule.py`、`universe_1d_refresh.py`、`fetch_universe_1d.py`、`fetch_binance_metrics.py`、`pit_universe_probe.py`、`preheat_backfill.py`、`_universe_probe.py`、`_universe_1d_probe.py`、`purge_unreachable_factor_ledger.py`
- **一次性数据修复**：`d151_dedupe_hypotheses.py`（D-151 假设台账按因子集合去重）
- **源码级静默缺陷普查（`trading/tools/`）**：`audit_bare_except.py`、`audit_silent_degradation.py`
- **systemd 部署件（`trading/deploy/`）**：`trading-agent.service`、`trading-web.service`、`health-watchdog.{service,timer}`、`factor-eval-refresh.{service,timer}`、`prefetch-flow.{service,timer}`、`trading-tg-ceo.service`（D-141）、`trading-alt-data.{service,timer}`（D-144 6h 另类数据采集）、`install_health_watchdog.sh`、`uninstall_health_watchdog.sh`、`render_units.sh`、`stop_bleed.sh`

---

## 4. 关键状态与账本文件契约（运行期于 `trading/` 下）

| 文件 | 写入方 | 用途 |
|---|---|---|
| `state/state.json` | 仅主进程 `state.save` | 当前 `cycle`、`node`、`validated_count`、滚动 `summaries` |
| `strategies/user_tasks.json` | 人工投递，系统读完即删 | 最高优先级人工研究指令注入通道 |
| `evolution/trials_ledger.jsonl` | `trials_ledger.py` | 全历史回测试验与 `excess_sharpe` 账本（DSR `N` 与 `var_trials` 来源） |
| `evolution/tickets.jsonl` | `ticket_store.py` | Super-agent 统一工单状态与防复活封顶账本 |
| `evolution/ceo_orders.json` | `ceo_controls.py` | CEO 指令队列与完成回执 |
| `evolution/self_evolution.json` | `nodes/self_improve.py` | 每次自改代码的变更摘要、S2 结果与回滚指针 |
| `state/operator_authz.json` & `evolution/write_guard_audit.json` | `guard.py` | 禁区临时授权（MD5 绑定）与写码守卫审计日志 |
