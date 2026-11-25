# 系统性卡点审计与 D-143 深度治疗方案（2026-11-26）

> **审计基准**：JP-Osaka VPS 实盘运行态（`cycle=17990..18041`，D-142 多周期扩容上线后）＋ 本地主干源码对照。
> **核心结论**：`validated_count=0` 且 `relax_ladder` 两次进入 `level=6 (terminal=True)`，**并非“门禁太严”或“周期太短”的单一表象**，而是**出场机制自毁、非 K 线数据断供、知识库/learn 自我回声造垃圾、Worker 管道锁死、以及中段漏斗拥挤**五大结构性卡点叠加所致。降门禁只会放进垃圾，必须**在不放松任何终审底线（`OOS E`、`Payoff ≥ 1.50`、`TPY ≥ 52`、`DSR p99`、9 bps 压力成本、15% 锁定集物理隔离）**的前提下实施手术级根治。

---

## 一、D-142 后实盘漏斗基线（证伪“只调周期就能出单”）

D-142（`397e5df`）上线后，搜索面多周期分布已按计划展开，证明调度机械链路工作正常：

| 维度 | 实测分布 / 通过率（`c17990..c18041`，21 份策略文件） |
|---|---|
| **策略周期分布** | `1h`: 2,015 ｜ `4h`: 925 ｜ `15m`: 1,842 ｜ `5m`: 100 |
| **策略模板分布** | `factor_consensus`: 2,735 ｜ `factor_combo`: 1,124 ｜ `factor_rank`: 1,023 |
| **回测 OOS Sharpe > 0 比例** | `1h`: **131/348 (37.6%)** ｜ `4h`: **72/230 (31.3%)** ｜ `15m`: **103/357 (28.9%)** |
| **Control 门禁通过率** | `4h`: **10/13 (76.9%)** ｜ `1h`: **29/47 (61.7%)** ｜ `15m`: **53/91 (58.2%)** |
| **终审拒绝统计（`audit.json` 自 `c17988`，81 笔）** | 按周期：`15m`: 49、`1h`: 24、`4h`: 8；**产出 `validated=0`** |
| **终审拒绝主因拆解** | `OOS数学期望不足`: **43 (53%)** ｜ `DSR未过`: **17 (21%)**（15 笔在 `15m`，`1h`/`4h` 各仅 1 笔）｜ `置换p>0.02`: **~8** ｜ `盈亏比塌陷`: **4** ｜ `锁定集已测过`: **3** ｜ `oos崩溃`: **2** |
| **放宽阶梯状态** | `cycle=18037`（`2026-11-26 03:17:32`）再次触及 `level=6 (terminal=True)`，`DSR p99=2.8390` |

**反证潜力存在**：同期 `done.json` 中 **`IS_SR >= 1.5` 的 621/2,292 个候选**，实测平均 **`IS_SR=2.55 -> OOS_SR=2.29`**（82.1% OOS 为正，平均 `OOS_WR=43.2%`，`OOS_Payoff=2.25`）。这说明**样本外 Alpha 并非不存在，而是在出场端、数据源、研究生成与中段筛选链路中被系统性绞杀**。

---

## 二、五大结构性卡点取证分析

### 卡点 #1：出场机制自毁（`trading/agent/backtest_lib.py` ＋ `trading/agent/params.py`）

对 VPS `c180*` `done.json` 中真实完成的 **603,655 笔交易**按出场原因拆解：

| 出场类型 | 成交笔数 | 占比 | 平均单笔净盈亏 | 问题本质 |
|---|---|---|---|---|
| **`signal`（反向信号平仓）** | **254,792** | **42.2%** | **`+0.751%`** | 多空反转噪声频繁截断趋势利润 |
| **`sl`（硬止损）** | **240,899** | **39.9%** | **`-2.668%`** | 无保本迁移，浮盈单回吐打穿全额止损 |
| **`trail`（追踪止损）** | **66,753** | **11.1%** | **`+1.134%`** | 激活与回撤偏紧，难放飞胖尾收益 |
| **`tp`（止盈）** | **41,195** | **6.8%** | **`+8.427%`** | 真正拉动期望的大赢家不足 7% |
| `liquidation` | 16 | 0.0% | `-129.575%` | 极端高波动无持仓上限/保护 |

关键取证：
1. **保本保护真空**：在 **390,325 笔最终亏损交易**中，有 **76,990 笔（19.7%）曾出现 `MFE >= +1.5%` 浮盈**，却因缺乏 `breakeven_r` 止损迁移机制，最终全部回吐打到 `-2.668%` 的 `sl`。
2. **典型受害样本**：`c18041` 中的 `factor_consensus@XAGUSDT@1h` 一路打到终审，**`OOS_SR=2.68, OOS_E=+0.26R`**，仅因 `盈亏比塌陷(Payoff=1.12 < 1.5)` 被杀——`signal` 与过早 `trail` 把盈利单截死在微利区。
3. **参数空间缺失**：[`params.py`](file:///d:/Box/HK-%E4%BA%A4%E6%98%93Agent%E4%BA%A4%E6%8E%A5/trading/agent/params.py) 的 `OPTIONAL_BOUNDS` 缺少 `breakeven_r`（保本触发 R 倍数）、`ignore_signal_exit`（屏蔽反向噪声平仓，交给 SL/BE/Trail/TP/时间止损）、`max_hold_bars`（最大持仓 bar 数）。

---

### 卡点 #2：非 K 线特征饥饿与资金费率断供（`signal_sandbox.py`, `factor_combo.py`, `data.py`）

1. **物理数据笼子**（[`trading/agent/signal_sandbox.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/signal_sandbox.py#L4-L6)）：全库 1,713 个自定义因子强制锁定 6 个单资产数组签名 `closes, highs, lows, volumes, taker_delta, cvd_norm`——**零资金费率、零持仓量 OI、零 UTC 时段/时间戳、零跨资产 BTC 领先滞后基准**。1,713 个自定义因子被迫在同一组 OHLCV+CVD 上做近亲排列组合。
2. **现成基础设施但生产盘缺数（实锤断供）**：
   - [`factor_combo.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/factor_combo.py) 已内置 `funding_crowding`（D-083），[`data.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/data.py#L315) 也已实现 `get_funding(symbol)` 全历史拉取；
   - 但 VPS 实机查验 `/home/ubuntu/trading/data/funding` **`exists = False`**！因线上盘从未回填 `data/funding/*.csv`，`funding_crowding` 按 D-015 fail-closed 原则在生产环境从未可用；而 [`cross_market_features.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/cross_market_features.py)（或跨市场特征模块）也未接入因子池与沙箱。

---

### 卡点 #3：知识库膨胀与 `learn` 自我回声垃圾工厂（`nodes/learn.py`, `nodes/knowledge.py`, `factor_eval.py`）

这是当前**算力与认知退化最严重的隐蔽病灶**：

1. **Bug 3A — 违背 CEO 停购指令继续造卡**（[`learn.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/nodes/learn.py#L431-L452)）：
   - `_pick_topic()` 只在 `procurement.need == True` 时走采购分支；当 CEO 在 `procurement.json` 中明确判定 **`need: false, want: 0`**（理由："库存不缺，积压 40 张，再补因子会稀释复用"）时，`_pick_topic()` 直接滑落到 `analyze(next_topic)`，每小时继续烧 8,000 `supervisor` token 硬造 4 张老指标/CVD 变体卡（`ATRTrend_OFPulse_v1`、`SqueezeRelease_OFBreak_v1` 等）。
2. **Bug 3B — 零外部阅读与研究消化**（[`learn.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/nodes/learn.py#L603-L630) vs [`llm.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/llm.py#L532)）：
   - `llm.py:532` 已提供 `llm.chat_search()`，但 `learn.py` 全文从未调用外部搜索与文献研读；提示词反向把新卡死锁在 6 数组 OHLCV/CVD 签名和 `["5m", "15m", "1h"]` 周期内。
3. **Bug 3C — 选择面“只考 BTC 15m 25 席”导致新陈代谢停摆**（[`learn.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/nodes/learn.py#L314-L380,L716-L721) ＋ [`factor_eval.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/factor_eval.py)）：
   - `refresh_selection_surface()` 默认写死 `symbol="BTCUSDT", tf="15m"`，上限 `ACTIVE_MAX_FACTORS=25` 且无家族多样化配额；
   - `learn.py:716-721` 只有 `into_pool` 为空时才执行 `digest_selection_surface(limit=8)`；因为 `learn` 每轮硬塞 4 张卡进 `into_pool`，存量消化路径长期饿死。
   - **生产日志实锤**：几乎每轮稳定输出 **`进货入池4张 / 选择面新增0个 / 活跃25`**；`pool_total=1,697`、`distinct_factors_used=26`（**`usage_ratio=1.5%`**）、`queue_pending=40`。
4. **Bug 3D — 知识库腐化与每轮 43–66s 死编译**（[`knowledge.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/nodes/knowledge.py)）：
   - `knowledge/entries/` 已膨胀至 **3,251 条（788 个家族）**；`knowledge.py` 每轮线性重读并重写全量 `library.md`，耗时 **43–66 秒/轮**，既不去重蒸馏，也未向策略与 Worker 输出真正的研究简报（Research Briefs）。

---

### 卡点 #4：Worker 创意与探索笼子（`worker_pipeline.py:163-310`）

1. **`AlphaMiner` 禁止假设发散**：提示词明确禁止提出新假设或新因子名，配合 `temperature=0.2` 与 `reasoning_effort=low`，导致多轮反复挑选相同的头部老旧因子卡片。
2. **`ComboArchitect` 锁死模板与周期**：写死仅允许 `factor_combo` 与 `tf in ('15m', '5m', '1h')`（把 `4h` 与 `factor_consensus`/`factor_rank` 及现代出场参数排除在 Worker 能力之外）。

---

### 卡点 #5：中段漏斗拥堵与短历史 TradFi 挤占（`nodes/challenge.py:366`）

1. **`[:3]` 强截断浪费**：在 `c18041` 中有 **29 个候选**达到 `OOS_E >= +0.15R & TPY >= 52`，却在 `challenge.py:366` 被 `[:3]` 一刀砍掉 26 个，仅 3 个能进 `control`。
2. **短历史标的挤占配额**：部分仅 4–5 个月历史的 TradFi 永续（如 `KORUUSDT@1h`，`OOS_SR=3.01, OOS_E=+0.21R`，OOS 仅 31 笔）挤入前 3 后，在终审因样本数过少无法通过置换检验（`p=0.13 > 0.02`），同时挤掉了具备 3 年完整历史的强候选。

---

## 三、D-143 深度治疗手术蓝图（三浪推进、绝不降底线）

| 手术浪次 | 目标模块 | 核心改动 | 验收红线 |
|---|---|---|---|
| **Wave 1A：知识与学习康复** | `nodes/learn.py`, `nodes/knowledge.py`, `factor_eval.py` | 1) CEO `need=False` 时**停造垃圾卡**，转入「存量多周期消化 + `llm.chat_search` 外部研究简报（6h 节流，fail-visible）」；<br>2) `factor_eval` 支持 `1h/4h/15m` 多周期、容量 `25→48`、单家族上限 `6`；<br>3) `knowledge.py` 增量索引缓存编译 `<3s`、输出精炼研究简报。 | 不造假搜索数据；保留既有 `test_knowledge.py` 契约。 |
| **Wave 1B：出场手术与中段扩容** | `backtest_lib.py`（禁区/D-006）, `params.py`（D-006）, `nodes/strategy.py`, `nodes/challenge.py` | 1) `backtest_lib` 新增 opt-in `breakeven_r`（严格因果：当根收盘后武装、下一根生效）、`ignore_signal_exit`、`max_hold_bars`；<br>2) `strategy` 注入现代出场组合与 `research_briefs`；<br>3) `challenge` 扩至 `[:6]`、按 `(symbol, tf)` 去重且限制短历史标的 `<=2`。 | 缺省参数时与原回测**逐笔完全一致**；绝不触碰 `backtest_lib.py:35` 锁定集。 |
| **Wave 2：非 K 线数据与 Worker 松绑** | `factor_combo.py`, `signal_sandbox.py`, `worker_pipeline.py`（禁区/D-006）, `params.py` | 1) 新增 3 个严格因果内置因子：`funding_momentum`、`session_open_drift`、`btc_lead_lag`；<br>2) `signal_sandbox` 支持可选第 8 参 `aux` 并在 AST 污点分析中封死 `aux` 前视索引；<br>3) 解锁 `worker_pipeline` 的 `4h`/`factor_consensus`/`factor_rank`/现代出场与 `new_hypothesis` 收集；<br>4) VPS 回填全标的 `/home/ubuntu/trading/data/funding/*.csv`。 | 所有新因子/沙箱通过未来篡改因果单测；不放松任何终审底线。 |

---

## 四、上线与回滚防线

- **本地 Git 回滚标签**：`pre-d143-deep-treatment-20261126`
- **VPS 物理备份目录**：`/home/ubuntu/backup_d143_20261126/`
- **禁区与 D-006 合规**：`backtest_lib.py`、`params.py`、`worker_pipeline.py` 改动后同步更新 `trading/tests/test_knowledge.py` `expected_hashes` 并提交；部署后在 VPS 执行 `guard.grant(['backtest_lib.py', 'params.py', 'worker_pipeline.py'], ...)`，随后将 `relax_state.json` 从 `level=6 (terminal=True)` 重置至 `level=5` 重启观察。
