# DESIGN D-154：新因子挖掘（factor_miner）——补上「知识 → 可回测因子」一环

> 状态：设计稿（待评审）｜日期：2026-11-26｜范围：只读调研结论 + 方案，不含代码改动
> 基线：本地 main（≈7106d8f），线上 VPS 代码与之一致（用户声明，未 ssh 复核）

---

## 1. 问题与证据

### 1.1 线上症状（用户实测，本稿未复核）
- `relax_ladder` 已在 lv6 终态「搜索空间无解」，每轮空报。
- 假设台账 70 条仅用 7 个因子，`funding_crowding` 出现 54 次；`data_needed` 多为 funding/orderflow。
- 70 条 `signal_file` 全空；VPS 无 `signals_custom/`；日志 `write_signal`/`new_factor` 计数 0。
- `knowledge/` 持续更新，但没有新因子入池。

### 1.2 现有链路（文件:行号）

| 环节 | 证据 | 结论 |
|---|---|---|
| 知识库编译 | `trading/agent/nodes/knowledge.py:1`、`:754`（library.md）、`:761`（factor_library.md）、`:759` 读 `D_SIGNALS_CUSTOM/registry.json` | `knowledge` 节点生成 library.md 和 factor_library.md；「已入池因子」看的是 registry.json |
| research_briefs | `nodes/learn.py:29`、`:51` 写入；`nodes/knowledge.py:46`；读取方 `hypothesis_registry.py:85,501`、`nodes/strategy.py:900-902,2569`、`worker_pipeline.py:223-230`（AlphaMiner） | learn 生产，三处消费，都只当提示词或假设来源用 |
| 卡片 → 实现队列 | `nodes/learn.py:25,1071-1119` `enqueue_cards` → `evolution/implement_queue.json`（D-130h） | 队列由 self_improve 消费 |
| 队列消费 | `nodes/self_improve.py:101-116` `cards_block`；`:1467-1474` 结算/取卡 | **受 D-060 日闸约束**：`:1432-1446,1461-1466` 每天只调一次执行器，当天额度用完就整轮跳过 |
| write_signal 工具 | `nodes/self_improve.py:298-435`（D-149）：路径正则 `:313`、guard `:407-413`、沙箱校验 `:355-384`、只新建 `:419-428` | 只是执行器工具环里的一个**可选工具**，LLM 不调用就不会落盘；而且和 hotfix、CEO 订单抢同一个日配额 |
| **业务线入池（半成品）** | `nodes/learn.py:208-212` 注释写明「因子生产属于业务，不走 D-060」；`:222-269` `try_register_factor` | **可以直接复用**：compile_signal → runtime_guard_check → validate_output → 写文件 + 登记 registry（`gate="learn_forge"`）。但它只处理卡片里**自带 `code`** 的情况（`:233-235` 没 code 直接返回「无 code」） |
| 沙箱注册（完整版） | `signal_sandbox.py:356` `compile_signal`；`:1020-1084` `register`：静态前视 `:1046`、运行时护栏 `:1056`、双算因果门 `:1064`、真实数据因果门 `:1069-1082`、性能预算 `:1083` | 这里的门比 learn_forge 更严，新组件应该走这一条 |
| 因子注册路径 | `config.py:43` `D_SIGNALS_CUSTOM = BASE/agent/signals_custom`；`signal_sandbox.py:917` registry.json | 回测按名字找因子：`factor_combo.py:1665-1683`（先查 registry 注入默认参数，再 `_load_factor_function`，找不到就抛 Unknown factor） |
| 模板族 | `factor_combo.py:49` `MULTIFACTOR_TEMPLATES = ("factor_combo","factor_rank","factor_consensus")`；`backtest_lib.py:880,2344,2701,3012` 引用 | 新因子只能作为组合成分进入回测；`factor_combo.py:1476-1486` 在生成层入口就拒绝单因子独立出线 |
| 前视扫描 | `worker_pipeline.py:737` 和 `:743-794` `_builtin_factor_trees`（D-152，扫描内建因子源码）；`governance.py:87` `scan_lookahead_factors`；`agent/audit_lookahead.py:125` `_scan_plugin_lookahead`（模块体即执行，且 `:157` 会 `sys.exit(1)`，**不能 import**，见 `independent_eval.py:96-118`） | 入池前查前视用 `signal_sandbox.future_index_violations` + `register`；入池后巡检用 `governance.scan_lookahead_factors` |
| 假设选因子 | `hypothesis_registry.py:245-273` `_normalize_entry`、`:464-599` `ingest_from_sources`、`:599` `next_proposed`、`:751` `falsified_factors_and_mechanisms` | 因子名直接沿用来源（brief/worker 假设）里的 `factors` 字段，**没有任何机制约束「必须用池里存在的因子」**，也没有对冷门因子加权 ⇒ LLM 反复写 funding_crowding |
| relax_ladder 终态 | `relax_ladder.py:1171-1204` `mark_exhausted`（只记录 + 首次通知，`:1200` 日志写「须人工改假设/扩机制」）；驱动 `:1233` `tick`；接线 `graph.py:65-125` | 终态没有任何自动出口，正好可以作为转向挖掘的触发点 |

### 1.3 为什么线上没有产出（推断，按可信度排序）
1. **配额被挤占**：write_signal 和 hotfix/订单共用 D-060 的单次日配额（`self_improve.py:1461`）。另外执行器的 prompt 里因子卡片只是「最高优先级之一」（`:111`），没有强制。
2. **业务线缺代码**：`try_register_factor` 要求卡片自带 `code`（`learn.py:233`），learn 挖到的多半只有 formula 文本，于是全部返回「无 code」，而且这一步不计入 new_factor 计数。**待线上 grep「无 code」核实。**
3. **目录不存在**：VPS 上没有 `signals_custom/`。写入方 `self_improve.py:427` 会 `makedirs`，但 learn 的 `SIGNALS_DIR` 写入（`learn.py:255`）不会建目录，会落入「落盘失败」分支。另外 `learn.py:1074-1075` 记载 2026-11-03 时有 854 个文件，说明目录后来被清掉或迁移过。**这个矛盾需要人工核对**（是否有 prune/归档脚本或部署删除了它）。
4. **数据缺口**：`data_needed` 是 funding/orderflow，而信号签名只有 `taker_delta/cvd_norm/aux.funding`（`self_improve.py:150-151`）。缺字段的假设既写不出因子，也没有被标记为缺口。

## 2. 目标与验收标准

目标：每天在**独立预算**内，把知识库里「池中尚没有」的候选自动实现成因子，安全校验后入池，并让假设生成**必须消费**新因子或冷门因子。

| # | 验收标准（可测） |
|---|---|
| A1 | 开关打开后 24h 内 registry.json 出现 ≥1 条 `gate="factor_miner"` 条目，对应文件位于 `signals_custom/` |
| A2 | 所有入池因子都通过 `signal_sandbox.register` 全部五道门；`governance.scan_lookahead_factors()` 返回空 |
| A3 | 挖掘调用**不消耗** D-060 日闸（`_DAY_FILE` 的 calls 不变），使用独立的 `miner_day.json` 计数 |
| A4 | 新生成的假设中，至少有 `MINER_MIN_FRESH_SHARE`（默认 30%）包含「新因子或冷门因子」；单一因子在滚动 50 条中占比 ≤ 40% |
| A5 | 数据缺失的候选不生成代码，写入 `data_gaps.json`，日报中可见 |
| A6 | `FACTOR_MINER_ENABLED=0`（默认）时行为与现网逐字节一致（回归测试锁死） |
| A7 | 不改动任何禁区文件；如确需改动，单列 guard.grant 清单（见 §7） |

## 3. 新组件 factor_miner 流程

新文件：`trading/agent/factor_miner.py`（非禁区）。graph 的接线点见 §5。

```
候选选择 → 数据可得性判定 → LLM 生成 → 静态检查 → 沙箱 register（前视/因果/性能）
        → 数值合理性 → 入池登记 → 配额/冷却记账 → 推送到假设生成
```

### 3.1 候选选择（从知识库里挑「池中没有」的）
- 来源（按优先级）：`implement_queue.json` 中 pending 的卡片 > `research_briefs.json` 中带 formula 的条目 > `knowledge/entries/` 的因子卡片。
- 去重：名字和**公式指纹**（规范化 formula 后取 sha1）都不能出现在 `registry.json`、`_quarantined_lookahead/`、`hypothesis_registry.falsified_factors_and_mechanisms()["factors"]` 中。
- 打分：族多样性加分（当前池中该族成分越少越优先）；已证伪机制扣分；每天最多取 `MINER_DAILY_N`（默认 3）张。

### 3.2 数据可得性判定（缺数据就标缺口，不硬造）
- 白名单输入：`closes/highs/lows/volumes/taker_delta/cvd_norm` 和 `aux` 中**已实装**的键（`funding/utc_hour/btc_ret`，以 `signal_sandbox._synthetic_aux` 为真源）。
- 卡片的 `data_needed` 或公式里出现不在白名单的字段（如 OI、清算、orderbook depth）时：**不调用 LLM**，写入 `evolution/data_gaps.json` `{field, cards[], first_seen, count}`，并在假设台账中把对应条目标为 `blocked_data`，避免它继续占用生成名额。
- 禁止用代理量偷换（比如拿 volume 冒充 OI）。prompt 中明确写出这一条，并在 §3.4 用静态检查兜底：生成的代码引用了白名单外的 aux 键就拒绝。

### 3.3 LLM 生成
- 一张卡对应一次调用，固定 prompt 契约：单文件，只定义 `def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p,aux=None)`，纯标准库（允许 `math`；以 `compile_signal` 的受限命名空间为准），返回等长的 -1/0/1 序列，参数从 `p` 读取，同时输出 `param_schema`（name/low/high/default）。
- 输出严格 JSON `{name, code, param_schema, rationale}`，解析失败不重试（计入配额）。
- 模型：复用 `llm.chat`。**不用** D-060 的专用改码模型通道（避免与 self_improve 抢通道），具体档位待拍板（§9-Q2）。

### 3.4 静态检查（register 之前的快拒）
复用而不重写：`self_improve._validate_signal_code`（签名、合成数据契约）+ `signal_sandbox.compile_signal`（受限命名空间）。另加一层 AST 黑名单：
- 禁止 `Import/ImportFrom`（`math` 除外）、`open/exec/eval/compile/__import__/getattr/globals`、任何 dunder 属性访问；
- 禁止字符串常量中出现路径或 URL 模式（`/`、`http`）；
- aux 键必须在白名单内（`aux.get("x")` 的字面量检查）；
- 名字匹配 `signal_sandbox.NAME_RE`，且不能和现有因子重名。

### 3.5 前视、因果、性能、数值合理性
- 直接调用 `signal_sandbox.register(name, code, param_schema, meta={"gate":"factor_miner",...})`（`:1020`）：静态污点 → 运行时护栏 → 双算因果门 → 真实数据因果门 → 性能预算。**不复用 `learn.try_register_factor`**：它缺双算门和真实数据门，门槛比 register 低。
- 数值合理性（miner 自带，用真实样本 `default_real_sample()`）：非零信号占比在 [1%, 60%]；不能恒为常数；多空不能单边超过 95%；与池中已有因子输出的相关系数（|ρ|）≤ 0.9，否则视为重复并拒绝。

### 3.6 入池与注册
- 由 `register` 写入文件和 registry.json（版本化落盘）。miner 只追加 `evolution/factor_miner_ledger.json`：`{name, card, fingerprint, gates, at, cycle, outcome}`。拒绝的也记，原因可追溯。
- 目录不存在时由 miner 用 `makedirs(D_SIGNALS_CUSTOM)` 创建（修复 §1.3-3）。

### 3.7 冷却与配额；强制假设使用新因子或冷门因子
- 独立预算 `evolution/miner_day.json`：每日 `MINER_DAILY_N` 个**LLM 调用**名额（尝试即计费，与 D-060 语义一致但账本分开）。
- 冷却：同一张卡失败 2 次后冷却 7 天；同一族连续 3 次被拒后当天停挖该族。
- 推送：`hypothesis_registry.ingest_from_sources` 增加 miner 来源，每个新因子生成 1 条 `proposed` 假设（`factors=[新因子, 1 个已有低相关因子]`，模板取 `factor_combo`），`signal_file` 回填。
- 配比约束（在 `next_proposed` 的打分里，非禁区）：`funding_crowding` 这类**过热因子**（滚动占比 > 40%）降权；新因子或冷门因子（近 50 轮使用 ≤ 2 次）加权，保证 A4。具体实现为 `_score` 元组里加一个 freshness 维度。

## 4. 与 D-060 日闸的关系
- 依据 `learn.py:208-212` 的既有裁定（「因子生产属于业务，不走 D-060」），miner 属于业务线，**不读也不写** `_DAY_FILE`。
- miner 不改任何既有 .py 文件，只新建 `signals_custom/*.py` 并登记 registry；不触发 `restart_requested.json`（回测在下一次 load_registry 时生效，无需重启）。
- self_improve 的 write_signal 保持原样，作为第二通道；两者通过 registry 去重。

## 5. relax_ladder lv6 → 转向挖掘
- 在 `graph.relax_ladder_tick`（`graph.py:65`，非禁区）读取 `state["terminal"]`：如果处于终态且开关打开，本轮额外调用 `factor_miner.run(state, budget=MINER_TERMINAL_N)`（默认等于日名额，不叠加），并把日报文案改成「搜索空间无解 → 已转向新因子挖掘：x 个候选 / y 个入池 / z 个数据缺口」。
- 不改 `relax_ladder.py` 的状态机。终态解除仍按原路径（operator `unlock`，或新因子带来 validated 增量后由既有 rollback/observe 逻辑处理）。
- 非终态时 miner 按日节奏运行（每日首轮 `strategy` 之前），不依赖 ladder。

## 6. 安全边界与回退开关

| 开关（env） | 默认 | 作用 |
|---|---|---|
| `FACTOR_MINER_ENABLED` | `0` | 总开关；0 时 graph 接线点直接 return，不导入模块 |
| `MINER_DAILY_N` | `3` | 每日 LLM 名额 |
| `MINER_SHADOW` | `1` | 灰度：走完全部校验但**不登记 registry**，只写 ledger 和 `signals_custom/_shadow/`，观察 3 天再改成 0 |
| `MINER_FORCE_FRESH` | `0` | 打开 §3.7 的配比约束（与入池解耦，单独灰度） |

边界：只写 `signals_custom/`、`evolution/{factor_miner_ledger,miner_day,data_gaps}.json`；任何异常都 fail-closed（不入池），只记 warning；不碰门禁或阈值常数；不改禁区。一键回退：开关置 0，再运行 `governance.quarantine_factors` 按 `gate="factor_miner"` 批量隔离。

## 7. 改动文件清单

| 文件 | 禁区? | 改动 |
|---|---|---|
| `trading/agent/factor_miner.py` | 否（新建） | 主体 |
| `trading/agent/graph.py` | **待核对**（是否在 21 个禁区名单内） | `relax_ladder_tick` 后加 3 行接线 |
| `trading/agent/hypothesis_registry.py` | 待核对 | ingest 加来源；`next_proposed` 加 freshness 维度 |
| `trading/agent/config.py` | 待核对（常被列为禁区） | 只加 env 读取；如属禁区，改为在 factor_miner 内部读 env，**不需要 grant** |
| `trading/agent/nodes/learn.py` | 否 | 可选：`SIGNALS_DIR` 写入前 `makedirs`（修复 §1.3-3） |
| `trading/agent/signal_sandbox.py` | **禁区可能性高** | **不改**，只调用 |
| `trading/agent/relax_ladder.py` | 待核对 | **不改** |
| `trading/tests/test_d154_factor_miner.py` | 否（新建） | 见 §8 |
| `trading/DECISIONS.md`、`docs/claims_ledger.md` | 文档 | 记 D-154 |

> 21 个禁区的权威名单见 AGENTS.md / DECISIONS.md。本稿未逐条比对，**实施前必须先跑 `guard.is_forbidden` 核对上表**；凡是命中的行，要么改走「不改该文件」的替代方案，要么申请 guard.grant 并单独评审。

## 8. 测试计划
1. 开关关闭时零行为变化：mock graph 一轮，断言 factor_miner 未导入、registry 和账本文件 mtime 不变。
2. 候选去重：registry 已有名字、公式指纹重复、在隔离区、已证伪的候选都被跳过。
3. 数据缺口：`data_needed=["open_interest"]` → 不调用 LLM，`data_gaps.json` 计数 +1，假设标为 `blocked_data`。
4. 静态黑名单：分别用 `import os`、`open()`、`__class__`、`aux.get("oi")`、URL 字符串作为反例，全部被拒。
5. 前视：`closes[i+1]` 和全序列 `max(closes)` 两个反例，被 register 拒绝（复用 `signal_sandbox` 既有用例的形状）。
6. 数值合理性：恒 0、恒 1、和现有因子 ρ=0.99 的输出都被拒。
7. 配额：第 N+1 次调用被拒；D-060 的 `_DAY_FILE` 不变；跨日自动重置。
8. 终态触发：`state.terminal=True` 加开关打开 → 调用 miner；终态但开关关闭 → 不调用。
9. 灰度：`MINER_SHADOW=1` 时 registry 不变，`_shadow/` 有文件。
10. 配比：构造 54/70 条 funding_crowding 的台账，`next_proposed` 前 3 条中至少有 1 条新或冷门因子。
11. 端到端（离线）：伪造一张卡和 LLM 返回 → 入池 → `factor_combo._load_factor_function(name)` 能加载，且参与 `factor_combo` 模板计算不报 Unknown factor。

## 9. 风险与未决问题
- **R1 过拟合放大**：多挖因子等于多做试验，DSR 多重检验惩罚会上升。缓解：每日名额很小，并且试验计数照常进入 DSR（不另开口径）。
- **R2 LLM 生成的代码有隐性前视**：依赖 register 的四层门，其中双算门对 off-by-one 灵敏度低（`signal_sandbox.py:1061-1063` 自述），主防线是静态污点和运行时护栏。
- **R3 内存**：真实数据因果门和相关性计算会增加峰值内存。服务 MemoryMax 偏紧（见附录 A），miner 应放在回测阶段之外，并且一次只校验 1 个因子。
- **R4 目录消失之谜**（§1.3-3）未解：入池后如果又被不明进程清掉，验收 A1 会出现假阴性。需要先查清。
- 未决：`graph.py` 和 `hypothesis_registry.py` 是否属于禁区；LLM 档位；灰度期长短。

---

## 附录 A：进程重启机制与今天三次 `Started trading-agent.service`

**仓库内 unit**（`trading/deploy/trading-agent.service:12-16`）：`Restart=always`、`RestartSec=10`、`MemoryMax=1G`。**没有** `RuntimeMaxSec`、`WatchdogSec`、`MemoryHigh`。

**代码层主动退出（三条路径）**：
1. **定时自回收**：`config.py:531` `UPTIME_LIMIT_MIN = 110`；`main.py:358-362` 每轮循环结束后检查，存活超过 110 分钟就写 `planned_recycle.flag`（`main.py:72-84`）并 `break`，正常退出后由 `Restart=always` 在 10s 后拉起。
2. **改码重启**：`main.py:336-344` 检测到 `evolution/restart_requested.json`（由 `self_improve.py:1366` 写入）就退出。
3. **异常退出**：`main.py:213` `sys.exit(1)`（启动或自愈失败路径），以及 OOM（cgroup 超出 MemoryMax 被 kill）。

**三次启动的间隔**：12:40→14:31 = **111 分钟**，14:31→16:26 = **115 分钟**。这和「110 分钟上限 + 收尾那一轮循环用时 + 10s RestartSec」吻合（检查点在循环末尾，所以实际存活 = 110 分钟 + 最后一轮的超出量）。**结论：最可能是设计内的定时自回收，不是故障。** 佐证：`main.py:90-95` 本来就说明了这种回收；D-140 会跳过 600s 内带 flag 的启动通知。核实方法（需要线上只读）：`journalctl -u trading-agent` 在每次 Started 之前应能看到「存活超 110 分钟，主动回收进程」，以及 `state/planned_recycle.flag`；如果看到的是 `oom-kill`/`status=9` 或「检测到self_improve重启请求」，就说明是另外两条路径。

**漂移提示**：仓库 unit 是 `MemoryMax=1G`，而 `docs/bug_fix_log.md:1116,2572` 和 `DECISIONS.md:670` 记载线上是 `MemoryMax=1200M / MemoryHigh=1000M / CPUQuota=150% / OOMScoreAdjust=800`。说明**线上 unit 有本地 deploy 文件未同步的 drop-in 或手工修改**，应以 `systemctl cat trading-agent` 为准。`bug_fix_log.md:313` 提到的 `RuntimeMaxSec=2h` 属于另一个服务的历史记录，不在本 unit 中。
