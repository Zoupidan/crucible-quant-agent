# 终态自主量化研究架构与验收规格书（D-144）

> **定位**：确立「给定目标与红线后，系统全自主驱动学习、提假设、写特征/结构、克制实验、归因与交付」的终态期望、5 条可机检硬验收标准、6 个现存结构断口与 P0–P3 建设路线。
> **关联审计**：[`docs/SYSTEMIC_BOTTLENECK_AUDIT_20261126.md`](SYSTEMIC_BOTTLENECK_AUDIT_20261126.md)（D-143 已完成五大止血手术：现代波段出场、22 标的费率回填、4 个非 K 线内置因子、沙箱 `aux` 通道、`learn`/`knowledge` 增量蒸馏及 Worker 松绑）。

---

## 一、终态期望（自主研究闭环，而非定时抽卡）

人类只承担两项职责：**① 设定最终目标与不可逾越底线**（`Payoff ≥ 1.50`、`TPY ≥ 52`、`持仓 ≤ 7 天`、`OOS E > 0`、真实手续费/滑点与 9 bps 压力成本、15% 锁定集物理隔离）；**② 在关键治理节点（底线变更 / 禁区修改 / 方向裁定）拍板**。

其余链路全部由系统自动完成一个**假设驱动的科研状态机**：

```text
发现漏斗瓶颈 / 失败归因（如 Payoff 塌陷、OOS 衰减、单因子失效）
  ↓
主动外部学习（真实拉取 arXiv q-fin / 市场微结构数据 / 交易所原生流，生成可证伪简报）
  ↓
形成显式假设（Hypothesis Registry：机制、目标标的/周期、数据依赖、预期失效边界）
  ↓
自主补武器（缺数据即采数，缺因果特征即写沙箱 `aux` 因子，缺结构即扩跨资产/事件模板）
  ↓
克制地做定向实验（机制预筛过关才进全样本回测，避免暴力排列抬死 DSR 门槛）
  ↓
归因与双相记忆（证伪即写入反面经验并封存同源方向；证实即进入多策略低相关组合与终审）
  ↓
端到端打包交付（`deliver.package()` 产出独立可复现策略包，喂给独立评估/模拟验证）
```

---

## 二、五条硬验收标准（全部必须实机量化达标）

> ⚠️ 2026-11-26 修正：下表状态栏已按 HANDOFF §2.1 改为如实状态（🟡 代码上线但未验证/未生效，❌ 未做，⏳ 待线上数据），**无一项达标**。P1–P3 逐项完成度与缺口（含 L3 预筛实际空转、组合相关性过滤因缺收益序列不生效、交付只比了信号未对账收益、横截面结构未做等）见 [`HANDOFF_D145_20261126.md` §2.1](HANDOFF_D145_20261126.md)。

| 维度 | 硬验收标准 | 截止 D-145 架构与实盘状态 |
|---|---|---|
| **L1. 真学习与消化闭环** | 连续 7 天：`learn` 定期拉取真实外部文献与实时市场微结构产出非重复研究简报；`research_briefs.json` 与 `worker_hypotheses.json` 被下游真实消费为可执行代码/实验；零产出冗余 OHLCV 垃圾卡。 | 🟡 **代码上线、未达标**：arXiv 简报已实机打通（✅），registry 首次摄入 11 条全为 `proposed`；self_improve 未观察到按假设产出信号（P2-4 🟡），`sync_cycle` 因因子名未回填永不触发证伪（P2-5 🟡）；陈旧积压剪除 0 条、pending 13 未归零（P2-6 🟡）；7 天连续观察 ⏳ |
| **L2. 多信息源与多结构覆盖** | 进入终审的候选不再单一依赖单资产 OHLCV 指标拼盘：至少 3 类独立非 K 线信息源（资金费率/OI/多空持仓流、UTC 时段跳空、跨资产领先滞后/配对价差）稳定产出有效候选，且具备跨资产/事件驱动结构。 | 🟡 **部分生效**：6h 原生流采集与 7 个结构因子 + `event_gate` 已接入；配对价差只是因子、非双腿结构（P1-2a 🟡），横截面轮动未做（P1-2b ❌），事件仅为过滤门（P1-2c 🟡）；OI 背离/基差回归此前被 50% 覆盖地板整体清零，D-146 修复后最近 400 根覆盖率 OI 0.97 / 基差 0.47，漏斗通过率未统计 ⏳ |
| **L3. 实验效率（防试次通胀）** | 单位千次回测到达 `control` 与终审的有效转化率持续上升；低区分度排列组合由前置假设预筛拦截，不再靠无效试次将 `n_trials` 无上限堆高抬死 DSR 门槛。 | 🟡 **实际空转**：证伪方向避让已上线，但当前无 falsified 假设 ⇒ 空操作（P3-1 🟡）；小样本/IC 机制预筛未做；家族预算冷却未做（P3-2 ❌）；转化率 ⏳ |
| **L4. 真实终审破零产出** | 在**绝不放松任何终审底线**的前提下，`validated_count` 稳定破零并形成多条低相关性有效策略（例如 `≥ 3` 条不同标的/机制/周期策略，收益两两相关性 `< 0.5`）。 | ⏳ **待线上产出实证**（当前 `validated_count = 0`，引擎已装载现代出场、7 个结构因子与 `event_gate` 全速运行） |
| **L5. 可交付可复现闭环** | 终审通过策略可由 `deliver.package()` 自动打包为独立零依赖策略资产（回测收益逐笔一致），并直接进入独立样本外/模拟跟踪链路。 | 🟡 **白名单死锁已解除、收益未对账**：[`deliver.py`](../trading/agent/deliver.py) 支持三类多因子族打包，信号逐位一致（P1-1a ✅）；交付包逐笔收益 vs 引擎未对账（P1-1b ❌）；无真实 validated 可打包（P1-1c ⏳）；`portfolio_engine` 未传收益序列，相关性过滤不生效（P3-3 🟡） |

---

## 三、现存六大结构断口清单

1. **断口 #1 — 交付层白名单构造性死锁（`deliver.py`）**：系统唯一能过终审的 `factor_combo` / `factor_consensus` / `factor_rank` 不在 `deliver._SIG_SOURCES` 内，导致即使终审破零也无法产出可部署包。
2. **断口 #2 — 外部研究缺少真实公开论文与盘口信号输入（`nodes/learn.py`）**：VPS 此前无稳定外部文献源（仅依赖模型先验）；须接入纯标准库 arXiv（`q-fin.TR` / `q-fin.PM` / `q-fin.ST`）最新论文抓取 + 实时永续盘口/费率快照作为研究输入。
3. **断口 #3 — 研究与执行仍是“死时钟”而非假设闭环（`evolve.py` / `self_improve.py`）**：`evolve.py:546` 按固定轮数切换 `learn`/`self_improve`；`self_improve.py` 只看旧的 `implement_queue.json`，尚不自动消费 `research_briefs.json` 与 `worker_hypotheses.json`，也缺乏假设维度的立项/证实/证伪台账。
4. **断口 #4 — 策略结构维度局限在“单资产线性加权打分”**：缺少跨资产配对/价差均值回归（如 `ETH/BTC`、`XAU/XAG`）、横截面多空轮动与极端费率/开盘事件驱动结构。
5. **断口 #5 — 原生流数据断采与预检 `_symbol` 漏传（`strategy.py:1952` + `data.py`）**：`OI / 主动买卖比 / 大户多空比` 在 Binance 仅保留约 30 天滚动历史，但 VPS 没有定时采集任务；同时 `strategy.py:1952` 的结构过滤预检未传 `_symbol` 参数，导致 `funding_crowding`/`funding_momentum` 在预检期报 `ValueError` 被降级跳过。
6. **断口 #6 — 盲搜推高 DSR 惩罚与缺乏组合层合成**：缺少假设预筛、家族淘汰预算及 `validated ≥ 2` 后的多策略去相关组合合成。

---

## 四、P0 → P3 分阶段实施路线图

| 阶段 | 核心交付 | 阶段验收标准 |
|---|---|---|
| **P0（立即落地，非禁区）** | 1. 修复 [`strategy.py:1952`](../trading/agent/nodes/strategy.py#L1952) 预检 `_symbol`/`_tf` 透传（含 `btc_lead_lag` 按实际标的取数）；<br>2. [`learn.py`](../trading/agent/nodes/learn.py) 接入纯标准库 **arXiv `q-fin` 论文抓取 + 实时行情微结构快照**喂给 `llm.chat_search`；<br>3. 新增 [`scripts/collect_alt_data.py`](../trading/scripts/collect_alt_data.py) + systemd `6h` 定时器持续攒 `funding` / `oi` / `taker_ls` / `top_pos_ls` / `top_acct_ls` / `cross_basis`；<br>4. 打通 [`tg_ceo_bridge.py`](../trading/agent/tg_ceo_bridge.py) 与 [`ceo_review.py`](../trading/agent/ceo_review.py) 持久化工程变更简报（`evolution/engineering_briefs.json`），完成与 CEO 的线上对齐简报。 | VPS 零 `[STRAT-DEGRADED] funding_crowding 拿不到标的`；`research_briefs.json` 含真实 arXiv ID；`data/flow/`、`data/basis/` 与 `alt_data_status.json` 正常落盘且定时器 `active`；CEO 线上已收到并确认 D-143/D-144 升级简报。 |
| **P1（核心增量，含禁区 `deliver.py` / `backtest_lib.py`）** | 1. `deliver.py`（走 D-006 双锚 + `guard.grant()`）支持多因子族独立可复现打包与合成测试验证；<br>2. 新增「跨资产配对价差」与「横截面强弱多空 / 事件驱动」至少 2 类高阶策略结构并打通回测与评估。 | 任意通过终审口径的 `factor_consensus`/`factor_combo` 策略可由 `deliver.package()` 生成独立可复现脚本且信号与收益与引擎一致；新结构进入正常回测评估。 |
| **P2（研究状态机闭环）** | 建立 `Hypothesis Registry`：失败模式自动立项 → `learn` 查论文/数据 → `self_improve` 消费 `research_briefs`/`worker_hypotheses` 编写代码 → 定向回测归因 → 证实晋升 / 证伪封存；清空陈旧无效的 `implement_queue.json` 历史积压。 | 能从日志与台账端到端追踪完整科研周期，旧积压归零，假设重复试错显著下降。 |
| **P3（效率控制与组合输出）** | 前置轻量化假设预筛控制无效试次增速 + 家族预算冷却机制 + 终审通过后的多策略相关性过滤与波动率倒数权重组合报告。 | 有效漏斗转化率提高，产出低相关多策略组合交付资产。 |
