# 🏛️ 董事会决策宪章（DECISIONS.md）— 核心宪法精炼版

> **定位**：**宪法，不是规格书**。  
> 本文件仅固化「核心方向 / 投资价值观 / 工程禁区 / 门禁准则」。  
> 机制由 agent 依据第一性原理自主设计演化，严禁设立僵死机械参数门槛。  
> **状态**：📌 董事会正式拍板全量执行 ｜ **优先级**：P0

---

## 🏛️ 六大核心宪法铁律

### 1. D-001 目标画像：极致高盈亏比非对称日内敏捷交易
* **第一前提（非对称大赔率）**：追求大盈亏比（Payoff Ratio $\ge 2.5:1 \sim 6:1$），核心靠“极窄初始止损截断亏损（$SL = 1.5\% \sim 2.0\%$）+ 放开止盈空间让利润奔跑捕捉爆发主升浪（$TP = 4.5\% \sim 7.5\%$）+ 单调移动追踪锁定盈利”，**严禁使用微小固定止盈（0.5%~1%）自废武功**；
* **换手率底线与空间**：提升资金周转与敏捷性，**最低 3 天 1 笔（年化 $\ge 120$ 单，鼓励 150~350 单日内敏捷波段）**，坚决淘汰数周不开单的低频僵死策略；
* **运行周期与标的**：严格限定 **BTCUSDT 永续合约**，周期全面开放 **1m / 5m / 15m / 1h** 日内敏捷周期。


### 2. D-002 标的生态与真实摩擦纪律
* **标的范围**：聚焦加密货币永续合约（BTCUSDT 为绝对核心标的），剥离现货假设与传统金融休市偏见（7×24 全天候微观数据驱动）；
* **成本与压力测试**：常规回测扣除 1.6 bps 手续费，高频/敏捷策略必须通过 **真实 Taker (0.05%) + 自适应滑点 (5.0 bps)** 压力测试，严防纸面富贵。

### 3. D-003 机制地基：多因子组合中台（factor_combo）与养蛊演化
* **单因子处理（★2026-09-13 E-1 修订：与 D-045 对齐）**：原「**严禁**单因子作为独立策略使用」的**二元一票否决已被 D-045 废止**（因其与 D-003 自身"严禁僵死机械门槛"冲突，且砍掉现实概率虽低但非零的真单因子信号）。现行口径为 **渐变先验**：单因子仍可出线，但按有效贡献因子数 `k_eff` 折减适应度先验；**禁止为出线而凑因子**（假组合 `k_eff=1` 的乘子恒等于单因子先验，不带来任何收益，由测试锁死）。系统仍以 `factor_combo` 为核心手段，通过状态门控（State Gate）+ Taker 能流脉冲 + 动量共振合成多因子组合；
* **养蛊机制**：坚决废除固定死门槛，策略按多维度相对综合适应度自然竞争排名，漏斗随世代动态收紧。

### 4. D-026 单调确定性出场与净值平滑度第一
* **两权分立**：入场由多因子加权打分与状态门控决定；出场坚决执行**单调确定性纪律**（开仓初始止损锁定 + 严格单调 ATR 移动追踪），严禁盘中浮动重算自掐仓位；
* **资金曲线平滑度（$R^2$）**：对数净值拟合优度 $R^2 \ge 0.75$、季度正斜率占比 $\ge 75\%$ 作为核心终审门禁，坚决打击单笔暴赚掩盖长期阴跌的伪策略；
  * **★2026-09-13 E-2 修订（消除阈值冲突 + 单一真源）**：D-028 Tier-1 草案写的 $R^2 \ge 0.70$ 与本条 $0.75$ 冲突，**以本条 0.75 为唯一权威值**（取严；D-044 实证该门当前零拒绝/零误杀，从严无副作用）。该阈值及配套形态门禁已从 `evolve._final_gate` 的硬编码迁入单一真源 `config.VALIDATE_RULE`（`equity_r2_floor` / `pos_slope_floor` / `recovery_factor_floor` / `cpcv_floor`），取值与迁移前逐字一致（零行为变更）；
* **逐单复盘不抛弃律（LAW-2）**：回测失败策略必须进行成败单（Winners vs Losers）特征分离度复盘，提取教训沉淀至 `lessons.json`。

### 5. D-027 市场微观结构与价格冲击模型准则
* **学术与实盘边界**：彻底清退无 L2 挂单簿的 OFI、Avellaneda-Stoikov 双边做市与瞬态核等伪高频概念；
* **中观量能流三大算子**：
  1. **Amihud (2002) ILLIQ 弹性**：官方第一流动性算子，捕获“无量空涨/空跌”与流动性枯竭假突破；
  2. **实证 Kyle's $\lambda$ 滚动回归**：利用 Taker CVD 与价格位移估算即时冲击弹性，作为假突破门控与大单吸收反转因子；
  3. **简化 Taker 能流失衡比 (TFI)**：作为毒性流证伪止损（Flow Invalidation Exit）判定基准；
  4. **Bouchaud 平方根定律**：作为容量/滑点非线性压力测试模型。

### 6. D-028 阶梯分层跨区制准入范式（1年先锋 ➔ 3年稳健 ➔ 5年常青）
* **破除 5 年全覆盖教条**：废除“单一固定参数必须在 5 年全周期每一阶段都机械盈利”的静态假设；确立“以最新 1 年（当前生态位）为实战准入核心硬门禁，以 3 年/5 年牛熊转换作为跨区制稳健约束”的分层评估范式；
* **三级阶梯标准**：
  * **Tier 1 最新 1 年实战准入（硬门禁）**：正收益、胜率 $\ge 50\%$ 或盈亏比 $\ge 2.0$、资金曲线 $R^2 \ge 0.70$、回撤 $\le 20\%$、交易数 $\ge 120$ 笔/年；
  * **Tier 2 最新 3 年牛熊穿越（稳健加分）**：平稳穿越 2023~2026 周期转换，MDD $\le 30\%$；
  * **Tier 3 完整 5 年极端压舱（底线防御）**：全历史不穿仓，作为宏观风控底线。

### 7. D-030 本地与云端生产协同防覆盖铁律（REMOTE_SYNC_FIRST）
* **先拉取后开发（PULL FIRST）**：云端生产环境存在自主运行的自愈 Agent（`self_improve.py`），会在实战运行中根据真实回测与实盘表现自主提交优化代码。在本地开发新需求前，必须先拉取云端 Git 记录与修改文件，严禁盲目覆盖；
* **实证优先双向合并（RECONCILE）**：线上自愈产出的实战经验（如废弃假突破门控 `vol_squeeze`、多进程 fork 共享加速）必须 100% 吸收合并至本地新方案，严禁主观回退；
* **精准打包与双向 Git 锚定**：仅打包新需求真正修改的文件，部署后云端与本地同步提交 Git 固化基线，彻底消灭版本剪刀差。
* **★2026-09-13 C-2 前提订正（重要）**：本条"云端存在自主运行的**自愈 Agent**（`self_improve.py`）"这一前提，
  在 2026-09-12 审计时**已实质失效**——该节点所依赖的 `ocexec`/opencode 通道被系统整体废弃
  （`config.OC_MODEL_POOL=[]`、`oc_enabled=False`）且 opencode 凭据损坏，致其**连续 ~300 轮 100% 失败**
  （最后成功 cycle≈1164），并因 `t3_heal` 假成功（A-1）被静音。该执行器已于 2026-09-13 移植到在用通道
  （`llm.chat_json` 受限工具环，见 C-1 修复），本条前提**恢复成立**。
  **维护纪律**：若再次长期无 `self_improve` 产出，**应先核查执行器可用性**，不得默认"它正在自主运行"。

---

### 8. D-031 因子存在性判据单一真源与测试环境隔离铁律（T3）

* **判据等势铁律**：`factor_combo.known_factor_names()` 必须与
  `factor_combo._load_factor_function()` 的两条解析分支**完全等势** ——
  即 `factor_exists(n)` 为真 ⟺ `_load_factor_function(n)` 返回可调用的组合组件。
  该集合 = 沙箱注册表（848）+ `backtest_lib.SIGNALS` 中 argc==2 的内置模板
  （momentum / bollinger_breakout / sma_cross / ema_cross / rsi_reversion），
  再减去 `_NON_COMPONENT_NAMES`（`combo` / `factor_combo`）。
* **排除项判据（按签名实测，非推测）**：`combo` argc=6 落 `compute_factor_series`
  的 5 参档位（`fn(closes,highs,lows,volumes,f_params)`）→ 形参 `p` 收到 list →
  `p.get` 即 AttributeError，必须排除；`factor_combo` argc=2 可加载但语义自引用
  （组件再触发组合派发，实测输出恒为全 0），必须排除。5 个 argc==2 模板因子
  经 `fn(closes, f_params)` 档位实测返回等长信号序列，**必须判真**（判假即生成层
  误杀合法组合）。判据锚定签名与传参档位，禁止凭"名字像模板"推测。
* **测试环境隔离铁律（`config.BASE` 冻结陷阱）**：`config.BASE` 在 **import 时**
  从 `TRADING_HOME` 解析并**永久冻结**，此后改环境变量不会重算。任何在模块级
  改写 `TRADING_HOME` 的测试模块：
  1. 必须**先**在干净环境 import `config` 并取真值快照，**再**改写环境变量
     （顺序颠倒会使快照拿到污染值，还原等于把污染永久钉死）；
  2. 必须在 `tearDownModule` 中**显式还原**全部 `BASE` 派生属性
     （D_SIGNALS_CUSTOM / D_STRATEGIES / ...），仅还原环境变量**无效**；
  3. 需要读取真实因子库的模块，应用 `SIGNALS_DIR` 显式指向仓库真实
     `agent/signals_custom`（与生产同构：运行区隔离、因子库可读）。
* **实证教训**：T3 引入 `factory_exists` 硬门后，暴露了 `test_owner_channel` /
  `test_config_integrity` 两个**潜伏已久**的模块级环境污染（它们自 99f9b2b 起
  就把 `config.BASE` 钉在临时目录）。此前无害只因无人读取 `config` 派生路径；
  T3 的判据一读即全线连带失败（`test_llm_ark_worker` 2 个 / `test_red_team_adv`
  3 个）。修复后全量 311+20 tests OK，两模块跑后残留检查 `config.BASE` 均还原为
  仓库真值、registry size=848。

### 9. D-032 字段名正典性与幻影名铁律（T2 收尾）

* **幻影名禁令**：任何字段名必须以**唯一产出点**为准，禁止在消费端凭印象
  编造别名。`cost_flips_negative` 是全库**无任何产出点**的幻影名 ——
  `backtest_lib.cost_sensitivity()` 只产出 `flips_negative`
  （`FIELD_WINDOW` 登记为 `"oos"` 窗，`backtest_lib.py:104` / 产出 `:2196`）。
* **实测损毁面（一处幻影名波及 3 个环节，全部静默失效）**：
  1. `evolve._refresh_comparison_metrics` 用幻影名回填 → OOS 压力成本翻转
     标志**永远补不上**（`m.get("cost_flips_negative")` 恒 None）；
  2. `population.entry` 的 `_KEYS` 持久化白名单含幻影名 → **死条目**；
     真实字段 `flips_negative` 既不在白名单也不在黑名单，**从未被持久化**；
  3. `deliver._manifest` 用幻影名取值 → `cost_stress_negative` **恒 False**，
     终审投递的"成本压力是否使 OOS 转负"证据失真（falsy 静默，不报错）。
  三者共同特征：**静默失效，无异常**。这是幻影名最危险之处 ——
  `dict.get(幻影名)` 不抛错，只返回默认值。
* **口径自律（本次一并核验，防止"修名字"顺手把口径也修错）**：
  `flips_negative` 属 OOS 窗，落在 `FIELD_WINDOW` 的
  "仅终审门禁读取、搜索面禁读"区段。`deliver._manifest` 该字段所在块
  整体为 OOS 终审证据区（`oos_sharpe` / `oos_return_pct` /
  `max_drawdown_pct` / `perm_p`），读 OOS 口径**语义自洽**，与 P1 不冲突。
  搜索面适应度乘子 `_cost_keep` 已另行切至 IS 口径 `cost_is_ratio`
  （见 D-021 与 `backtest_lib.cost_sensitivity` docstring）。
* **防御建议**：新增字段消费点时，先在产出侧 `grep` 确认字段名存在；
  持久化白名单（`_KEYS`）与 `FIELD_WINDOW` 的字段集合应定期做
  **双向差集审计**，幻影名与孤儿产出点都应告警。

---

### 10. D-033 淘汰即选择：清理逻辑同受 P1 窗口纪律约束（T2 收尾）

* **判据（对"清理非搜索"论的否决）**：`purge_unhealthy_entries` 的淘汰决定
  **改变存活集** = 反向塑造搜索梯度。`full` 窗物理上含 OOS 留出集，
  故凡影响"谁能活到下一轮"的判据**只能用 IS 证据**，与 P1 同源。
  作者原注释"本函数是清理逻辑、非搜索目标函数，不受 P1 约束"**不成立**。
* **实测证伪（修复前）**：构造 IS 全绿（`fitness=2.1252`）但 full 窗
  `trades=5 / win_rate=0.9` 的候选，被该函数淘汰、存活 0 条。
  即"用 OOS 污染的证据处决了一个 IS 健康的候选"。
* **半 IS 化陷阱（本次最易漏的缺陷）**：把判据切到 IS 口径时，
  **必须连同其全部输入一起切**。本次 `tr`/`wr`/`_nep` 已切 IS，但赔率仍走
  `realized_payoff(m)` —— 传裸 `metrics`（full 字段名）。
  `realized_payoff` 本身**口径无关**（按传入 dict 的裸名取值，由调用方负责
  重映射，既有范式见 `population._expectancy_factor` 与
  `evolve.py` 门禁 4b）。漏做重映射的后果是**方向性误杀**：
  IS 条目 → 找不到 full 键 → 判"证据不足" → `payoff=None` →
  `e_ret = wr*0-(1-wr) = -(1-wr) < 0` → **IS 全绿候选被淘汰**。
* **修复范式**：显式 IS 重映射（`is_payoff_ratio` / `is_avg_win` /
  `is_avg_loss` / `is_profit_factor`），并补"赔率不可得但
  `is_net_expected_payoff` 在场 → 采信该 E 值"分支；两者皆无则**暂缓不淘汰**。
* **暂缓不等于免疫（必须核验兜底，不可假设）**：暂缓出口的持久免疫风险，
  由 `evolve._refresh_is_metrics` 的**齐备性判据**兜住 ——
  `_missing = [k for k in _need_is if k in _JUDGEABLE_IS and m.get(k) is None]`，
  而 `_JUDGEABLE_IS`（`evolve.py:1443`）**含 `is_trades` / `is_win_rate`**，
  故缺 IS 证据的条目**下一轮必被强制补测**，逃逸不持久化。
  另核验：补测回填走 `for k, v in r.items(): if k.startswith("is_")`，
  是**全量搬运**（不只 `_JUDGEABLE_IS` 子集），`_JUDGEABLE_IS` 仅作
  **"是否需要跑补测"的触发器**。故 `_JUDGEABLE_IS` 相对 `FIELD_WINDOW`
  的 11 个 `is` 字段缺口（`is_net_expected_payoff` / `is_skewness` /
  `bh_is_total_return` 等）**不构成逃逸通道**，仅可能少一条降级链证据，
  不产生错判 —— 故**不改**（改动会扩大回测开销而无收益）。
* **回归护栏**：`tests/test_purge_is_regime.py`（5 tests）锁死四个不变量：
  IS 全绿存活 / IS 僵尸淘汰 / IS 负期望淘汰 /
  **full 口径诱饵逃逸防护**（full 赔率 5.0 但 IS 负期望 → 必须淘汰）。

### 11. D-034 显式赔率门与 fail-closed 样本守卫（T4）

* **背景**：`E = WR×Payoff − (1−WR)` 只是**隐式**赔率约束，可被
  "高胜率 + 低赔率"组合绕开。实测反例：`WR=60%, Payoff=1.05 → E=+0.23R ≥ 0.20`
  被 E 门放行，却直接违反 D-001"极致高盈亏比非对称"（2.5:1~6:1）与
  "严禁微小固定止盈自废武功"。终审端已由门禁 4b（`payoff_ratio_floor=2.0`）
  一票否决；T4 补齐**反问端（challenge）/ 优选端（optimize）**的同源显式赔率门，
  避免为终审必死候选白烧变体与邻域回测预算。
* **单源铁律（DEF-2 同型病根）**：E 阈值 `E_GATE` 与赔率地板 `P_FLOOR`
  在 challenge/optimize 中**一律由 `config.VALIDATE_RULE` 派生**，禁止硬编码。
  旧硬编码 0.15 与终审 0.20R 的分裂使 [0.15,0.20) 候选白烧算力后被必杀——
  目标函数与门禁互相打脸。方向：**抬软门对齐硬门**，绝不下调终审门禁（D-003）。
* **样本守卫必须 fail-closed（红队 P1，本次关键教训）**：赔率是比值统计量，
  <10 笔即噪声（单笔极值可翻倍比值）。但"证据不足"的正确处理**不是放行**：
  本函数**全部调用点均已先过 `trades_per_year≥120`**，实测 191 条真实
  tpy≥120 候选**100% 携带 `trades≥10`** → "tpy≥120 却 trades<10"
  是**自相矛盾的畸形记录**，不可能来自合法回测 → 必须**拒绝**。
  初版实现的 `trades<min → 放行`（fail-open）实为**逃逸通道**：
  `trades=9 + Payoff=1.05` 可绕过赔率门（且脏值 None/'abc'/-5/0 全放行）。
  **通用原则：在已经被上游硬门（此处 tpy≥120）筛选过的上下文里，
  字段缺失/矛盾 = 畸形，应 fail-closed 拒绝，不得以"不误杀"为名放行。**
* **口径边界（据实，勿过度声明）**：本门读**裸字段名**（full 窗口径）；
  `evolve` 门禁 4b **优先 oos_\* 口径**（`oos_trades≥10` 方采信，否则退回
  full `trades≥30`）。二者**共用 `population.realized_payoff` 但口径不同**，
  函数同源 ≠ 口径一致（实测同一候选 trades=4334：bare=1.40/is=1.15/oos=1.54）。
  本端仅做**前置粗筛**，终审 4b 的 OOS 判定具最终效力 —— 两道互补非重复。
* **回归护栏**：`tests/test_t4_payoff_gates.py`（27 tests）锁死：
  单源一致性（含源码级反硬编码护栏）/ 赔率门边界（1.99 拒 / 2.0 过 /
  WR=60%+Payoff=1.05 拒且 E 门确实放行）/ **fail-closed 守卫**
  （trades=9 逃生口、脏值、证据缺失全拒）/ 三重门端到端契约。

* **适用范围补注（2026-10-30；仅补注，两条阈值一字未改）**：实测 8 轮 198 个主池 spec
  （`backtests/c13899..c13906/done.json`）给出两门关系：**`TPY≥120` 已过的前提下，
  「仅 E 拦 117 ／ 仅赔率拦 0 ／ 两者同拦 38」** —— 赔率门**从不单独**拦人，
  但它**不是白送**（失败者 100% 同时 E 也失败）。代数原因：`E=(PF−1)(1−WR)`、
  `PF=WR·payoff/(1−WR)` ⇒ 样本中位 `WR=23.15%` 时 `E≥0.20 ⇔ payoff≥4.22`，
  而 `P_FLOOR=2.0` ⇒ **E 门在低胜率下等价于一条比赔率门严 2 倍的门**，两门高度共线。
  **且 E 的门禁作用只在 5m 成立**：非 5m 样本 n=120、`E≥0.20` **0 条**，
  各周期 max E = 0.0592 / 0.1734 / **−0.0033**（15m/1h/4h）；5m 为 4/78，
  三关全过仅 1 条（c13906 BTCUSDT factor_consensus，E=0.2192）。
  **裁定：`config.min_expectancy_r=0.20` 与 `payoff_ratio_floor=2.0` 维持不动**
  —— 改阈值的杠杆极小（三关全过数 `E≥0.20`→1 / `0.15`→3 / `0.00`→19），
  改它不改变"产不出"这一事实；且"E 与赔率二选一"会重开 D-034 已封的洞。
  **未闭合**：`E` 门在 15m/1h/4h 是"结构性够不着"还是"样本不足"，尚未判定。

### 12. D-035 DSR 方差口径：横截面定义 + 稳健估计 + 经济可实现性上限（T5 对抗审查）

* **背景**：T5 把 DSR 门禁的 `var_trials` 从硬编码 `0.5` 改为台账**实测**。
  上线后实测 `var_winsor=118.54` ⇒ `E[maxSR]@N=13006 = 42.7` ——
  **年化夏普 42.7 是经济上不可能实现的量级**。这使门禁从修复前的"永不触发"
  （fail-open）翻转为"永不可能通过"（fail-closed 空操作）—— 同一枚硬币的反面。
* **口径裁决（已核原文，纠正一次对抗审查的误判）**：
  一次对抗审查主张"按 Bailey-LdP 原文，V 应是零假设下采样噪声 1/T，故横截面
  方差是根本性语义错误"。**经核 primary source（handwiki/marti.ai 复述原文
  §3 推导），该主张不成立**：原文明确"**If σ² is estimated as the
  cross-sectional variance of Sharpe Ratios V[SR̂ₙ], then** SR₀=√V[SR̂ₙ]·(...)"。
  已用文中标准算例交叉验证：V=1/252、N=100 ⇒ 年化 E[maxSR]=2.53，
  与原文公布值 2.53 完全一致。**故横截面方差的"定义"是对的，问题在
  "估计量的稳健性"** —— 原论文假设 N 个试验同质（同一历史、同一 T），
  本系统 1m/1h 并存、样本跨度 0.11~3.25 年是原论文未覆盖的结构。
* **归因（ANOVA 分解 + 单点剔除实测）**：原始方差 156.46 的构成：
  ① 2 条 `trades=0` 退化记录（sharpe=0.0，未成交伪值）；② 组间（timeframe 之间）
  SS 占 **61.9%**（反映期限/微观结构差异，非策略离散）；③ 1m 层内 var=914.7
  由**单条** -52.148 主导（437 笔 / 0.11 年样本）。剔除退化+极端值后 var 塌到 8.25。
* **最小可行修正**：
  1. `var_robust` 主路径：**剔退化记录（sharpe=0.0）+ MAD 稳健尺度（σ=1.4826·MAD）**
     ，样本不足回退样本方差；`var_winsor` 降级为诊断量。
  2. **fail-loud 上限护栏** `DSR_VAR_TRIALS_CEIL=25.0` + `DSR_SR0_CEIL=12.0`：
     任何使 E[maxSR] 越界为"经济不可实现"的输入在此**直接炸掉**，
     绝不静默让门禁失去意义（与下限护栏对称：下限防 fail-open，上限防 fail-closed 空操作）。
* **不变量**：`var_trials ≥ DSR_VAR_TRIALS_FLOOR=0.5` 与 `var_trials ≤ CEIL`
  双侧夹逼，`n_trials ≥ DSR_N_FLOOR=2500` —— 门禁**严格不弱于修复前**，
  且任何静默退化（过松或过紧）都会 fail-loud。
* **回归护栏**：`tests/test_trials_ledger.py`（27 tests）新增：
  `test_robust_var_excludes_degenerate_zero_trade` /
  `test_robust_var_resists_single_outlier`（小样本复现生产 winsor 失效场景）/
  `test_ceiling_guard_rejects_economically_absurd_var` /
  `test_sr0_ceiling_guard_rejects_absurd_expected_max`。

### 13. D-036 阶梯乘子平滑化 + 对照零值稳健（T6+T7）

* **背景（P4/P5 病态地形）**：`population.fitness` 是 11 个乘子连乘，其中
  `_freq_penalty`（四档）与 `_sample_penalty`（五档）是**阶梯函数**，档位边界
  存在 39~44% 值断崖（TPY=90→89: 0.5625→0.3423；N=60→59: 0.7071→0.3933）。
  实测：真实候选 `base_fitness=0.0259`，±15% 微扰后 6 邻点全 0.0 →
  `control.py` 判 `robustness=0` → `verdict="overfit"` 处死。**这是把"适应度
  标度过小"误判为"刀锋式过拟合"，与信号稳健性无关。**
* **T6 修复（`population.py`）**：两处阶梯 → **锚点线性插值**（`_lerp_anchors`
  C0 连续）。锚点取原各档"档首"端点值，保持单调递减方向（低频/小样本仍被惩罚），
  仅消除档位边界处的值断崖。实测断崖从 39%/44% 降到 **0.03~0.59%**（`probe_cliff.py`）。
  选线性（C0）而非三次（C1）的理由：T6 目标是"消除断崖（不连续）"，线性已达成；
  端点斜率变化（kink）仅约 7%，对变异+排名式选择面无实质影响。配套把
  `fitness` 的 `round(...,4)` 提为 `round(...,6)`（量化地板 5e-5 → 5e-7，
  不再把小但非零的 fitness 钉成精确 0.0）。
* **T7 修复（`control.py` + `evolve.py`）**：对照节点相对稳健性阈值对零值不稳
  （`base_f=max(fitness,1e-6)` 撞地板）。抽出纯函数 `_classify(base_f, fits)`，
  三态裁决：`base_f < CONTROL_FITNESS_FLOOR=0.01` → **"insufficient"（证据不足）**，
  而非 "overfit"。`evolve.py` 把 "insufficient" 与 "overfit" 分开标注
  （"对照证据不足:适应度标度过小" ≠ "刀锋过拟合"），二者同属拒绝但语义分明。
* **不变量**：`_freq_penalty`/`_sample_penalty` 单调递减、锚点保持
  （TPY≥120 / N≥120 满奖励；低频/小样本仍被显著惩罚，D-001/D-028 方向不变）。
  `CONTROL_FITNESS_FLOOR=0.01` ≈ 理论 fitness 上限 ~1.4 的 0.7%——低于此的
  候选本就无出线资格，跳过相对稳健性检验不造成放行。
* **回归护栏**：`tests/test_t6_smooth_penalties.py`（14 tests）锁死：
  无断崖 / 单调性 / 锚点保持 / 读 is_trades 非裸名 / 三态裁决 / 小值不量化成 0。

### 14. D-037 数据层审计结论（T9）

对 `agent/data.py` + `agent/backtest_lib.py` 数据链路做首次系统审计（HANDOFF §5-T9
"完全没查过"）。四项结论（均已实证核验，非纸面推导）：

1. **K 线正确性 —— ✅ 通过**。`_binance_fapi_tf` 字段映射正确（fapi klines 12 字段，
   b[0]=openTime/b[1..4]=OHLC/b[5]=volume/b[9]=takerBuyBaseAssetVolume），去重、时间戳
   往返（`_iso`/`_epoch`）、`quality()` 的 gap(>6 间隔)/jump(>30%)/zerovol 检查齐全。
   实证 BTCUSDT@15m 175,320 根：OHLC 关系非法 0、时间戳非单调 0、负成交量 0。
2. **`zerovol` 含义 —— ✅ 已澄清**。`quality()` 返回值 `zerovol=N` 表示序列中 N 根
   K 线 `volume ≤ 0`（零量/停摆柱），是**数据质量 flag** 而非 bug。
3. **`taker_buy` 来源 —— ✅ 正确**。确为 Binance USDT-M 永续 fapi 第 10 字段
   `takerBuyBaseAssetVolume`（主动买量，base 计价）。CVD 派生 δ = 2×taker_buy − volume
   数学正确（实证 175,320 根 0 处 taker_buy > volume）。**非伪造，非现货源。**
4. **funding 现金流口径 —— ✅ 基本正确（一处需修正的先前误判）**。
   8h 边界结算机制已实装（`n_cross × pos × lev × eff_funding_rate_8h`，
   BOARD_DIRECTIVE_026 §5.3）。**关键更正**：`run_backtest` 对 `funding_rate_8h`
   的默认值是 **0.0001（0.01%/8h）**（`... or 0.0001`），而非 0——首版审计只看了
   `_simulate` 的签名默认 `0.0`，漏了 `run_backtest` 主入口的 `0.0001` 回退。
   实证：BTCUSDT 费率中位 |rate|=0.0100%/8h、均值 0.0106%/8h → **扁平 0.01% 正是
   中位近似**，方向正确（多头付费、空头收息）。故 funding 成本**并未被忽略**。
   剩余局限（记录，非缺陷）：① 扁平常数不随时间变化，漏掉 ±0.30%/8h 的极端尾
   （清算级联期）；② 恒为正，漏掉 14.3% 的负费率期（彼时空头应付费而非收息）。
   两者均为"扁平中位近似"的固有精度损失，量级远小于"完全忽略 funding"。
* **处置**：无需修复（此前"funding=0、低估 13.7%/年"的结论**作废**）。若将来需
  更高精度，可把 `data.get_funding()` 真实费率按 8h 边界接入（后续优化项，非缺陷）。

### 15. D-038 置换检验 fail-open 修复 + CPCV/walk_forward 简化口径（T11）

* **核心缺陷（已修复）**：`backtest_lib.permutation_pvalue` 的合成 permuted 行
  **只含 ts/open/close/high/low，缺 volume/taker_buy**。任何依赖 CVD/taker 的
  factor_combo 因子在 `run_backtest(prows)` 里 honest-fail 抛 `ValueError("rows 缺
  volume 列")` → 被 `except Exception: continue` 吞掉 → `done=0` → 返回
  `hit/max(done,1)=0.0`。终审 `if p > p_th`（p_th∈[0.02,0.10]）**恒不触发** →
  置换门对这类策略**恒通过（fail-open 空操作）**。实证：修复前 BTCUSDT@1h 真实
  factor_combo 跑 k=30 → "honest-fail" ×30 → p=0.000；修复后 p=0.100（有意义）。
* **修复语义**：只置换**收益率序列**（block shuffle），volume/taker_buy 按**原始
  位置**原样携带——信号计算看到原始量能流，仅价格路径被置乱。这正是"信号对价格
  收益是否预测性"的零假设。护栏 `tests/test_t11_permutation_cpcv.py`（3 tests）：
  合成行必须携带 volume/taker_buy、p 不得退化为 0、block_shuffle 多重集不变。
* **CPCV / walk_forward 的简化口径（记录，暂不重写）**：二者均**不做 per-fold
  重拟合**（参数固定跑一次全 equity，再切块评估），是"purged 交叉分块 OOS 稳定性
  度量"，非 López de Prado 的真 CPCV（带重优化）或真 walk-forward（扩窗重拟合）。
  作为"OOS 保持率 / 时间外推一致性"检查**合理且保守方向正确**，但**名称与经典
  定义不符**，会低估重优化型过拟合（真 CPCV 才能暴露）。属术语不精确 + 简化，
  非功能性 bug；如需更强过拟合审计，应由 T8 的 PBO/CSCV（`_research/btgates.py`）
  补足。
* **置换检验的合成 high/low（记录，暂不改）**：permuted 行 high/low 用
  `max(open,close)*1.001 / min(open,close)*0.999`，柱内波动被压到 ~0.1%，
  使 SL/TP 在置换数据上触发概率失真。这是"收益置换法"的已知局限；方向偏保守
  （高/low 失真 → 置换分布更温和 → p 更高 → 门更严），非 fail-open，故记而不改。

### 16. D-039 LOCKED_FRACTION=0.15 物理隔离审计（T12）—— ✅ 通过

追完整调用链，确认锁定集（末 15%）确为**第二层物理留出集**，无泄漏路径：

* **截断物理生效**：`run_backtest` 默认 `mode="search"` 即 `rows[:int(len*0.85)]`，
  锁定 15% 被**物理移除**（`backtest_lib.py:1721`）。生产回测/优选/反问均经
  `worker.execute` → 默认 `mode="search"`，**从不传 mode="full"**。
* **mode 使用点全审计**：`mode="locked"` 仅 `evolve.py:673`（终审锁定集实测，每 key
  一次）；`mode="full"` 仅 `audit_lookahead.py`（审计脚本，非生产选择面）。
  `walk_forward`/`cpcv_evaluate` 亦各自截断到 85%（`backtest_lib.py:2016/2278`）。
* **选择面二次隔离**：即便在 85% 内，`population.fitness` 及其 11 个乘子**只读
  `is_` 前缀字段**（IS 窗 [warm,split)），OOS 窗 [split,85%) 字段不进目标函数
  （FIELD_WINDOW 契约）。故锁定 15% 被双重隔离：物理截断 + 字段契约。
* **"只测一次"记账正确**：`evolve.py:344` 精确 key 拦截（`locked_tested`）+
  `_check_locked_region_duplicate` 近邻拦截（`locked_tested_regions`）+
  `:349` 受理即记账，锁定集预算不被反复烧。
* **一处文档不一致（非缺陷）**：`population.py` 头部声称
  "tests/test_selection_window_honesty.py 机械锁死"，该测试文件**当前不存在**
  （FIELD_WINDOW 契约由 `backtest_lib.py` 内 `SELECTION_READABLE_FIELDS`/`IS_FIELD_NAMES`
  单一真源 + 红队测试间接约束）。可后续补一个静态扫描测试，属锦上添花非缺陷。

### 17. D-040 PBO/CSCV 独立第二意见 + 噪声校准（T8）

* **工具恢复**：`_research/btgates.py` 源文件曾丢失（仅 `__pycache__/*.pyc` 残留），
  已从 `docs/btgates_ref.py`（490 行纯 stdlib 参考实现，PSR/DSR/PBO·CSCV/White RC/
  Hansen SPA/Romano-Wolf/Bonferroni·Holm·BH/block-sign-flip 置换）恢复。自检通过
  （Acklam 逼近 vs NormalDist 最大误差 2.9e-9；DSR/MinBTL 数值正确）。
* **噪声校准（`_research/calib_pbo.py`，T8 核心）**：N=200 纯噪声试验 × T=1000 期、
  S=8 分块、100 次模拟。**纯噪声 PBO 零分布：mean=0.487、median=0.500、sd=0.161、
  5%~95% 分位 = 0.214~0.729。**
* **关键结论（实证）**：
  ① 纯噪声 PBO **≠ 0.5**（是宽分布，非点值）；中位恰为 0.50，但 5~95% 跨 0.21~0.73。
  ② **"PBO>0.5=过拟合"是无效判据**：纯噪声就常 >0.5（100 次模拟最高 0.84）。
  ③ **建议阈值：PBO > 0.73（纯噪声 95 分位）才判显著过拟合**（仅 ~5% 概率为噪声）。
  ④ 单 seed 判不可靠（单次 sd≈0.16），须多 seed 或与 95 分位比较。
  与 HANDOFF 预期（"PBO≈0.34~0.61"）一致：0.34~0.61 恰为本校准的 25%~75% IQR。
* **用途**：作为 DSR 的**独立第二意见**（model-free、不需 trial count）。未接入生产
  门禁（T8 定位为"补独立审计工具 + 校准"，非生产 wiring）——如未来需把 PBO 纳入
  终审，须用本校准的 0.73 分位（而非朴素 0.5），并多 seed 判定。

### 18. D-041 正对照生成器修复：direction_mode + hold 重入场（T10）

* **背景**：正对照生成器（`agent/positive_control.py`）输出与构造值不一致——
  `bounce_prob=0.5` 实测胜率仅 0.128、MDD −100%，使该模块"不得用于判定管线健康"。
* **根因一（主因）**：`build_spec` 用 `direction_mode="dual"`。z-score 化的连续评分
  在信号衰减期产出负值 → 反向做空 → 被"迟到回收"（输路径的价格线性拉回）反复打
  止损。实测每注入点产生大量 direction=-1 的空单连续 sl。**修复：改为 `"long"`
  （负信号归零，仅做多）**，实测 bounce_prob=0.5 胜率从 0.128 → 0.373。
* **根因二（次因）**：控制因子 `hold` 默认 14 根。信号在 tp/sl（~6~7.5 根即触发）
  之后仍持 1，引擎**反复重开仓**：no-bounce 路径每注入 2.26 笔全亏 vs bounce 路径
  1.24 笔 → 系统性压胜率。**修复：hold 默认 14 → 5**，使每次注入恰 1 笔、由价格
  方向定胜负。实测 bounce_prob 0.3/0.5/0.7 胜率偏差 0.000~0.106，全部 <0.15。
* **一致性断言（doc 验收标准）**：新增 `assert_market_consistency()`（fail-loud），
  纳入 `main()`，验证"构造值=实测值"（容差 ±0.15）后**才**给管线结论。实测通过：
  `0.30→0.250`、`0.50→0.500`、`0.70→0.605`（偏差 0.000~0.095）。
* **附带修正**：`calibrate()`/`assert` 统一用宽止损 sl=0.0125/tp=0.028（原
  `build_spec()` 默认 sl=0.005/tp=0.010 触发杠杆-成本陷阱，与 run_case 口径不一致）。
* **正对照的首个答案**：一致性通过后，注入 bounce_prob=0.6 的已知 edge 跑真实终审
  → **死于"净值曲线拟合度不足(R²=0.09<0.75)"**。这是正对照的设计目的：**直接指出
  R² 门对"块状"合成 edge 过严**（合成 edge 的净值曲线是注入式阶梯，非对数线性，
  R² 天然低）。NULL 对照仍正确拒绝（R²=0.00）。此结果回答"管线是否过度门禁"：
  **R²≥0.75 这道门对块状 edge 过严**，属待决策的门禁调优项（非 T10 生成器范畴）。

### 19. D-042 T9 funding 时间序列接入评估：关闭该待办，不实施（2026-09-12）

* **背景**：HANDOFF §五·2 记录待办——当前回测用扁平 `funding_rate_8h=0.0001`，
  未读 `data.get_funding()` 真实时序费率。属"精度优化，非缺陷"。
* **决定**：**不实施时序接入**。判定为不影响生产决策。
* **实证依据**：
  ① **机制本身无缺陷**：`_simulate` 以真实 UTC 8h 边界跨越检测结算
     （`n_cross = int(ep_curr//28800) - int(ep_prev//28800)`），非逐 bar 计提。
     合成数据验证：300 根 1h K 线检测到 9 次跨越，符合物理预期。
  ② **持仓期结构性极短**：10 条线上候选（20000 根样本）合计 494 段持仓，
     跨越 8h 结算边界仅 9 次（**跨越率 1.82%**）。中位持仓期为 **1 根 K 线**
     （5m/15m 策略）。资金费事件几乎不发生。
  ③ **敏感性实测**：BTCUSDT 15m（208 天），现状 0.0001 vs 真实近一年均值
     0.0000299，净值差异仅 **0.0097%**，低于指标 4 位小数上报精度。
  ④ **偏差方向混合**：0.0001 对 BTC/ETH/DOGE/NEAR/SUI 高估 3.3~4.6 倍
     （偏保守）；但对 SOL/WIF/APT（近一年均值为负）**反向低估**。
     不存在单向乐观偏置。且 0.0001 实为费率分布**下界/众数**（q0.75 密集于此）
     而非均值。
* **技术权衡**：以 0.0097% 精度提升，换取回测不确定性上升（时序对齐、
  潜在前视风险）与可复现性下降（常数可复现，时序随数据覆盖漂移）——**净收益为负**。
* **副产物（待加固项）**：`_simulate` 的 `eff_funding_rate_8h` 链式表达式
  `kwargs.get("funding_fee_rate", kwargs.get("funding_rate_8h", funding_rate_8h)) or 0.0`
  在**显式传入 `None`** 时静默归零（fail-open，乐观偏置）。当前无调用方触发，
  非现存缺陷；建议未来加固为显式 `is not None` 判定。
* **例外条件**（任一成立需重启评估）：① 持仓期中位数 > 8 根 K 线；
  ② 引入资金费套利类模板；③ 市场费率进入持续高费率期（均值 > 0.0005）；
  ④ 门禁精度要求提升到需区分 0.01% 量级。
* **保留**：`data.get_funding()` 采集器继续运行（成本极低），为未来预留数据基础。
* **详见**：`docs/T9_FUNDING_EVAL_2026-09-12.md`。

### 20. D-043 T8 PBO/CSCV 生产接入评估：不接入，转为条件激活（2026-09-12）

* **背景**：HANDOFF §五·3 记录待办——T8 已备好 `btgates.py` 与噪声校准阈值
  （PBO>0.73，D-040），未接入生产门禁。
* **决定**：**不接入**。理由为**结构性**（样本量/流水线拓扑错配），非实现难度。
* **实证依据**：
  ① **输入契约错配**：`pbo_cscv` 需 N×T 逐期收益矩阵，其判定核心是
     `n* = argmax R_c`（在 N 条试验中选出 IS 最优，模拟研究者的选择行为）。
     系统内 `grep -rn "perf_matrix|returns_matrix|per_period"` **无任何结果**——
     不存在收益矩阵基础设施；`trials_ledger` 只存标量摘要（sharpe/trades）。
  ② **种群结构导致 N 不足**：10 条线上候选按 (template,symbol,tf) 分组，
     **最大同族 N=7**（5m），而 D-040 校准用 **N=200**。校准得到的零分布
     不适用于小 N 场景。
  ③ **实测无区分度**：真实候选 PBO = 0.4286(S=8) / 0.3900(S=16)，
     落在纯噪声零分布 0.214~0.729（median=0.500, sd=0.161）中位数附近，
     **完全不显著**。若按阈值 0.73 接入，当前全部候选放行——门禁形同虚设
     却增加算力开销。
  ④ **与 DSR 门禁功能重叠**：两者同属多重检验校正家族。DSR 已接入、
     有 fail-loud 输入护栏（`DSR_N_FLOOR=2500`），且台账 N 累积恰好解决了
     PBO 在小 N 下失效的那个维度。PBO 的增量信息（选择过程的秩稳定性）
     需大 N 才可测。
* **对 D-040 阈值 0.73 的保留意见**：该值在 N=200 下推导。因 CSCV 的秩分布
  性质，**不可直接移植到小 N**。未来小 N 场景如需 PBO，必须用小 N 重新校准
  零分布（`CALIB_N` 须与生产实际 N 一致）。
* **条件激活触发器**（任一成立时重新评估）：
  ① 单轮同族候选数 ≥ 50（使 `argmax` 选择具有统计意义）；
  ② 台账新增逐期收益持久化（消除数据通路差距）；
  ③ 引入"参数邻域批量试验"机制（天然 N×T 矩阵来源，语义正确）；
  ④ D-003 养蛊机制改为批量种子生成。
* **保留**：`btgates.py` 与 `calib_pbo.py` 维持研究工具定位。
* **详见**：`docs/T8_PBO_EVAL_2026-09-12.md`。

### 21. D-044 R² 终审门禁严格调研：不改数值，仅做治理动作（2026-09-12）

* **背景**：D-041 遗留判断"R² 门对块状 edge 过严"，标注为待决策的门禁调优项。
  董事会指令：**门禁放宽问题需严格调研，不实施**。
* **调研结论（六项）**：
  ① **C1 数学缺陷确证**：R² 衡量「净值曲线形状」而非「盈利能力」。对照实验中
     +200% 块状曲线 R²=0.049，+20% 平滑曲线 R²=1.000。阶梯函数对数线性拟合
     残差平方和天然巨大，与累计收益无关——**任何阈值都无法同时容纳
     "平滑平庸"与"块状优秀"**。
  ② **C2 真实种群零误杀**：10/10 条候选 R²<0.75，但**每条同时撞 ≥3 道更硬
     独立门禁**。最强反证：即便**同时删除 R² 与 pos_slope 两道门**，#0/#2 仍被
     E(OOS)=+0.003 与赔率 1.52 双杀。
  ③ **C2b R² 门禁处于「事实上休眠」**（线上 journalctl 实证）：近 7 天全部终审
     拒绝均为「锁定集近邻区域已测过（防预算透支）」，**R² 拒绝记录 0 条**。
     候选在防重门即被拦截，从未执行到 R²。该门禁当前**不拦截任何东西，
     也不误杀任何东西**。
  ④ **C3 前任论证证据错配**：D-041 的"注入 bounce_prob=0.6 → R²=0.09"曲线是
     **末段集中爆发**形态，恰为 R² 门禁的**设计靶心**（横盘突变），并非"块状
     edge"。用它论证"门禁过严"不成立。真正暴露误杀需用多窗口跨区间持续盈利
     的曲线（8 窗块状）。
  ⑤ **C4 对抗审查修正**：初稿称"R² 比 pos_slope 更严"，但该现象**仅在人工合成
     曲线出现**。真实 10 条候选 R² 与 pos_slope **完全同向（10/10）**，不存在
     "R² 拒绝但 pos_slope 通过"的实例。故"正在误杀有效策略"属**过度断言**。
  ⑥ **C5 宪法条文冲突（须上报）**：D-026 第 4 条要求 R²≥**0.75**，
     D-028 Tier-1 要求 R²≥**0.70**。实现取更严的 0.75 并**硬编码于
     `evolve.py:355`**，未进 `VALIDATE_RULE` 单一真源——与项目其余门禁阈值
     的"集中治理"改造方向不一致。
* **处置决定（不改数值）**：
  * **T1 上报修宪**：D-026 与 D-028 的 R² 阈值数值冲突，请董事会裁定唯一权威值。
    这是**修宪，非工程调优**。
  * **T2 消除硬编码**：将取值迁入 `VALIDATE_RULE["equity_r2_floor"]`（取值维持
     现状，待裁定后调整）。
  * 两项均为**零风险**：实测该门禁当前零拒绝，迁入常量不改变任何行为。
* **明确反对**：
  * 反对擅自降到 0.70——在董事会裁定前单方面改动宪法数值 = 工程层凌驾宪法；
  * 反对删除 R² 门禁——违反 D-003"漏斗只收紧"，且未获修宪授权；
  * 反对以"让更多候选通过"为动机的任何放宽——当前种群的问题**不是门禁太严，
    而是策略本身不达标**（10/10 条 E(OOS) 为负或近零）。
* **附带发现（另案）**：`ComboArchitect` 的 LLM 近 30 天 597 次调用中 18 次失败
  （**失败率 3.0%**），其中 17/18（94%）为格式问题（`no valid JSON in model
  output` × 14 + `输出非 JSON 对象` × 3，部分 `raw_len` 高达 21539），仅 1 次为
  LLM 服务端 520。兜底链条为三级（严格提示词重试 2 次 → `chat_json` 通用降级 →
  硬编码兜底并留痕），设计合理；但 `degraded_to_hardcoded` 近 30 天 9 次（全部
  ComboArchitect），且 `_telemetry` 对 `llm_ok` **不打印日志**（`worker_pipeline.py:105`），
  导致**成功路径不可观测、真实成功率无法计算**。建议单独开项排查。
* **详见**：`docs/R2_GATE_INVESTIGATION_2026-09-12.md`。

---

### 22. D-045 单因子禁令由「二元否决」改为「渐变先验」+ 禁止凑组合（董事会 2026-09-12 批复）

* **董事会批复原文（2026-09-12）**：
  > 「单因子出线没问题，但是在**现实概率**中非常低，不能一刀砍死」
  > 「但不能为了出线而组合，像前面你调查出来的一样，另一个因子完全没作用的情况」

* **为何要改（两个并存的缺陷）**：
  1. 旧实现以 `_final_gate` 硬门禁 A/A2 **一票否决**执行禁单因子 ——
     与 D-003 自身「**严禁设立僵死机械参数门槛**」直接冲突，
     且会砍掉罕见的**真**单因子信号（"现实概率低"≠"不可能"）；
  2. 该二元门槛**拦不住凑数组合**：实测（BTCUSDT 15m，100k bar，26 个去重组合）
     **46.2% 的 `factor_combo` 存在「零激活配重」**（某因子激活 0 次、从不产生信号），
     却凭 `len(factors) >= 2` 通过伪 combo 检查；另有 46.2% 无共激活、
     23.1% 共激活时恒反向（相互抵消）、23.1% 恒同向（完全冗余）——
     **至少一项结构失效的比例 = 92.3%（24/26）**。

* **裁定：改为渐变先验（只改排序先验，不放宽任何质量门禁）**：
  * **结构可信度乘子** `credibility ∈ (0,1]`，由「有效贡献因子数 `k_eff`」决定：
    `act=0` 的因子贡献 0；与同伴共激活且恒同向（冗余）贡献折半；
    恒反向（相互抵消）贡献折到 1/4；其余为 1；
  * 先验曲线：`k_eff ≤ 1` 时 `credibility = single_factor_prior × k_eff`；
    `k_eff > 1` 线性升到 1.0（在 `full_credit_keff = 2.0` 给满额）；
  * **★ 关键不变量（必须由测试锁死）**：假组合（`k_eff = 1`）的乘子
    **恒等于**单因子先验 ⇒ **「为了出线而凑一个因子」不带来任何收益**。
    若破坏此不变量，本机制就只是把二元禁令换成了更隐蔽的漏洞；
  * 应用于**两处**：终审门（不否决，只记录折减并要求可见）
    与**验证槽位竞争**的排序（否则先验形同虚设）；
  * 折减口径为 `f - (1-cred) × max(f, 0)` —— **只折减正适应度**，
    绝不允许用低先验给负适应度候选相对加分；
  * **唯一保留的硬拒**：组合内**全部因子激活 0 次**（`k_eff ≤ 0`）——
    那是"无信号"而非"弱策略"，与 D-001 频率地板同源，不属"一刀砍死单因子"。

* **明确不放宽**：TPY / E / 赔率 / R² / DSR / 置换 / 锁定集 / 成本压力
  **一律不动**。本裁定**不追求"让更多候选通过"**，只把"真结构"与"假结构"
  在竞争中公平区分。

* **实现与出处**：
  * 参数：`config.py::STRUCTURAL_CREDIBILITY`（本文件 §11 之后的常量块，含本批复注记）；
  * 机制：`agent/combo_structure.py::credibility_of_keff` / `contributions` /
    `structural_credibility`；
  * 执法：`agent/nodes/evolve.py::_final_gate`（替换原硬门禁 A/A2）与 `run()` 的槽位排序；
  * 依据实测：`docs/FOUNDATION_AUDIT_2026-09-12.md` §十二 与第 7 轮结构扫描。

* **附带：结构失效的持久知识化**。上述结构性发现（零激活配重 / 无共激活 /
  恒反向 / 完全冗余）**upsert 为持久知识条目**（`knowledge/entries/struct-*.json`，
  family=`组合结构失效`），由 `nodes/knowledge.py` 每轮渲染进 `library.md`
  并进入后续策略生成的 prompt。理由：旧的组合归因只进 `evolution/lessons.json`
  （`KEEP_LESSONS = 60` 滚动窗口）⇒ **会随时间被挤掉、蒸发**。

---

### 23. D-046 禁区文件改动授权（董事会 2026-09-12）

* **董事会批复**：「你所有需要审批的我都批准」。据此批准下列**原属
  `config.py::FORBIDDEN_FILES`** 的改动（逐项、留痕、可回滚）：
  1. ✅ **已实施**：`config.py`（新增 `STRUCTURAL_CREDIBILITY`）、
     `nodes/evolve.py`（终审门 A/A2 → 渐变先验；槽位排序折减）——见 D-045；
  2. ✅ **部分实施（2026-09-22 读码+实测复核）**：在位升级**旁路已消除** ——
     `_inplace_versioning` 现为 candidate 提案语义，不再就地升级 validated
     （函数头 D-046② 注释在案）；函数随 D-1 拆分迁至 `nodes/evolve_inplace.py`，
     本项授权范围随函数迁移覆盖。**剩余"闭环"（pending_candidate 注入
     optimize/challenge 段）未实施**；在 `validated_count=0` 现实下它是死路径
     （无 validated 策略 ⇒ 该函数零次执行）⇒ 裁决：暂缓，validated>0 后重估；
  3. ✅ **已实施且真机生效（2026-09-22 实测）**：`worker_pipeline._telemetry`
     成功路径已落盘 `evolution/worker_telemetry.jsonl` —— 4354 行，
     cycle 2367 末 3 行 `llm_ok` 实测在场；全量状态分布 llm_ok=3835 /
     llm_failed=260 / fallback=35 / degraded=224；
  4. ✅ **已实施，效果待样本（2026-09-22 实测）**：`council._resolve_cycle`
     记真实 cycle + `COUNCIL_CONVENED` 日志均在码；但现存 20 条 memo 系
     历史数据（cycle 1×19 + 1511×1），日志覆盖期内 council 未再召开
     （COUNCIL_CONVENED=0）⇒ 行为生效**尚无新样本可证**，列观察项。

* **纪律**：本授权**仅限逐项列明**的改动；每项必须附测试与双端复跑；
  第 2~4 项在实施前不得默认已生效。

---

### 24. D-047 区域防重预算计数器（2026-09-13，继任会话；授权：管理员全权指令）

* **背景**：区域新颖度折减上线（D-044 后续）后，终审门拒因分布**仍为 88.9% 区域防重**
  （近 13 条 92.3%，`scripts/gate_rejection_report.py` 实测）⇒ 搜索目标对齐无效，
  `optimize` 置信域产出与 eps=0.06 近邻拦截的结构性冲突依旧
  （ARCHITECTURE_REVIEW_2026-09-12 §11.4/§11.6）。
* **裁决**：采纳 §11.6 **方案 (b)**——同区域（niche key）允许至多
  `FUNNEL["region_max_visits"]=3` 次**近邻**复验；**精确同参重复一票否决不变**
  （c337/c322 事故的"无限重走"正是同参形态，零信息增量），第 N+1 次近邻起才拦，
  拒因携带 `本区域已评估x/3次` 计数。设 `REGION_MAX_VISITS=1` 即回退旧行为。
* **预算依据（量化，非拍脑袋）**：`state.locked_tested_regions` 全部 628 个区域
  **均只评估过 1 次** ⇒ 放宽到 3 次的边际成本 ≈ 每轮 1~2 次锁定集评估
  （单次 10~70s），远低于资源上限；被拦候选所属家族锁定集夏普普遍 6~10，
  证明门在拦"复验"而非拦"透支"。
* **不变项**：全部统计门（R²/RF/CPCV/DSR/置换/锁定集）与 D-001 频次地板逐字保留；
  `locked_tested` 精确键否决保留。
* **禁区授权**：本次改动触及 `nodes/evolve.py`、`config.py`（均属 FORBIDDEN_FILES），
  授权依据为管理员 2026-09-13 全权修复指令（「把问题全部修复…不要遗留遗漏」），
  逐项留痕于此；回归防线 `tests/test_region_budget_counter.py`（7 例）+
  `tests/test_dedup_guards.py` 全量复跑通过。
* **观察判据**：部署后 `gate_rejection_report.py` 的区域防重占比应显著低于 90% 基线；
  若仍 ≈90% ⇒ 冲突另有源头（challenge 注入侧），须回本条重查。

---

### 25. D-048 evolve.py 纯机械拆分（2026-09-13，继任会话；授权：管理员 D-046 级指令）

* **授权依据**：管理员明示「以 D-046 级授权执行 D-1：对 `agent/nodes/evolve.py`
  做纯机械搬移式拆分（每步 py_compile + 全量单测 + 双端 md5）」。
* **拆分结果**（2117 行 → 5 个文件，函数体**逐字搬移零逻辑改动**，
  经 AST 源码段对比 14/14 与拆分前字节一致）：
  | 模块 | 行数 | 职责 |
  |---|---|---|
  | `nodes/evolve.py`（facade） | 524 | `run()` 节点入口 + 常量 + 全量公开符号重导出（`evolve._final_gate` 等契约不变） |
  | `nodes/evolve_gate.py` | 740 | 终审门 26 道 + 区域防重计数器（D-047）+ 门禁辅助 + D-009 红旗 + 因子源码审计 |
  | `nodes/evolve_pop.py` | 470 | 漏斗收紧/裁剪/防清零、审计与意见台账、漂移退役、指标刷新、候选入库 |
  | `nodes/evolve_review.py` | 368 | supervisor 三 CEO 评审、裁决三态分类、CEO 清空执行 |
  | `nodes/evolve_inplace.py` | 258 | D-007 在位升级与变体细化 |
* **依赖方向**：gate ← pop/review/inplace ← facade，无环；各子模块复制原 import 头
  （含常量副本，值同源 FUNNEL/VALIDATE_RULE）；logger 名保持 `evolve`（日志观测不变）。
* **测试接线（非产品逻辑）**：monkey-patch 断言改打属主模块
  （`evolve_gate._load_rows` / `evolve_pop._load_rows|_audit` / `evolve_inplace._load_rows`）；
  源码结构契约测试改读 `evolve_gate.py`；D-006 白名单补 4 个新模块名。
* **暴露并修复的既有陈旧**（与拆分无关，`audit_code_gate_governance.py` 不匹配
  discover 的 `test_*.py` 模式而从未在服务器跑过）：① AGENT 路径双重拼接
  （兼容双布局）；② 三处断言仍是 D-045 前旧契约（模板白名单机械否决/伪 combo
  机械否决），改对齐 D-045（渐变先验 + 冻结基因在种群层剪枝）；③ 缺
  `backtest_lib.cpcv_evaluate` mock（假因子名撞真实注册表触发诚实失败）。
* **验证**：py_compile ×5；`unittest discover` 全量（结果见 bug_fix_log #18）；
  仪器重验收 VERIFIED=6；服务重启后 cycle 推进。
* **回滚点**：`/home/ubuntu/trading/_fixbak_20260913b/evolve_pre_split.py`
  （拆分前完整单体）+ `/tmp/split_stash/` 部署中转。

---

### 26. D-049 通知打断判据收窄（2026-09-13，继任会话；授权：管理员"自主决策"指令）

* **裁决**：非静默 Tier-1 推送仅保留三类——①策略终审出线（broadcast_production）；
  ②资金风险事件（已验证策略掉回/回撤红线）；③引擎死亡/升级呼叫（t3_heal escalate）。
* `broadcast_incubation`（孵化观测）改 `silent=True`：信息仍入 Telegram 时间线，
  不推送提示音；摘要由每日 CEO 日报承载。回退：去掉 silent=True。
* 理由：validated=0 阶段孵化观测无"值得打断人"的决策价值（HANDOFF §6 三问全不满足），
  却贡献了 24h 内 31 条推送中的大多数。

### 27. D-050 ocserve 从主服务依赖中移除（2026-09-13）

* `trading-agent.service` 原 `Wants/After=... ocserve.service ...` 导致已退役的
  ocserve 在主服务每次重启时被重新拉起（01:35 停用后 01:47 与 03:47 两次复活实测）。
* 服务器单元与仓库 `deploy/trading-agent.service` 均已移除 ocserve 依赖；
  `/etc/systemd/system/trading-agent.service.d/no-ocserve.conf` 留痕。
* 依据同 D-048 会话：运行时 `OC_ENABLED=False`、24h+ 零成功调用、261MB + OOM 豁免。

---

### 28. D-051 禁区清单扩展至治理面与 evolve 拆分件（2026-09-13，继任会话）

* **背景**：D-048 将 evolve.py 拆为四子系统后，`FORBIDDEN_FILES` 仍列 facade，
  自进化守卫对真正的终审门代码（evolve_gate.py 等）不设防（审计 P0-1）；
  交付凭据校验本体 deliver.py、CEO 控制面 ceo_controls.py、验收仪器族同样裸奔。
* **扩展**（+10 项，共 20 项）：`nodes/evolve_gate.py`、`nodes/evolve_pop.py`、
  `nodes/evolve_review.py`、`nodes/evolve_inplace.py`、`deliver.py`、
  `ceo_controls.py`、`instrument_registry.py`、`canary.py`、
  `audit_lookahead.py`、`positive_control.py`。
* **配套**：self_improve 禁区哈希基线缺失时 fail-loud 拒绝改码
  （`self_improve_guard_gap`），防清单与文件脱节后守卫静默失效。
* **红线 #4 同步**：本条替代 E-3 修订的"10 个文件"表述，以 `config.py` 运行值为准。

### 29. D-052 周期集合治理：1m 退出回测 + 样本窗口按 D-028 Tier-1 校准（2026-09-18，授权：管理员"专业的事情你来定"）

* **授权来源**：管理员本会话指令「我只是一个指手画脚的投资人，专业的事情你来定」——
  与 D-047「管理员全权指令」、D-049「管理员自主决策指令」同级，故本条由会话自行裁定并落宪。
* **前提（同日先行改动）**：路线丙已把「样本窗口」从四处各自动手收敛为单一真源
  `config.TF_WINDOW_ROWS` + `window_rows(tf)`；同时修复了**留出集失效**——
  此前 search 走 10 万行窗口、locked 走全量，致搜索评估段 100% 落在锁定段内部
  （1m 段：锁定段达搜索段 6.9 倍），违反 `backtest_lib.py:35` 的"locked 段从未进入
  search 视野"不变量。修后两侧同源，五周期搜索/锁定段互斥。
* **窗口判据**：`window_rows(tf) = max(该周期 1 年行数, 100_000)`。
  依据 D-028 Tier-1「最新 1 年」硬门禁——可见样本必须至少覆盖最近 1 年，否则该周期
  **结构性地无法进入 Tier-1**。实测：100,000 行对 5m 只覆盖 **347 天**（差 18 天，不达标）。
  各周期 1 年行数：1m 525,600 / 5m 105,120 / 15m 35,064 / 1h 8,766 / 4h 2,192 / 1d 366。
  ⇒ 仅 5m 上调 `100,000 → 105,120`（搜索段 0.54→0.57 年、锁定段 0.14→0.149 年）；
  15m/1h/4h/1d 保留 100,000，**零行为改变**。
* **裁定**：`CRYPTO_TFS` 由 `["1m","5m","15m","1h","4h"]` 收窄为 `["5m","15m","1h","4h"]`。
  四项实测依据，各自独立成立：
  1. **结构性不达标**：1m 覆盖 1 年需 525,600 行；现窗口下其搜索段 0.11 年（≈40 天）、
     锁定段 0.03 年（≈11 天）⇒ 在 100,000 行窗口下 1m 不可能通过 Tier-1，只能产出拒绝。
  2. **内存不经济**：1m 达 Tier-1 需 525,600 行，实测单次载入峰值 **423 MB**（2 年 745 MB）；
     而 `WORKER_MAX_PROCS = os.cpu_count() = 2` 且 `CRYPTO` 有 2 个标的 ⇒ 两个 1m 分片
     可并发，峰值逼近 `MemoryMax=1200M`（本机有 OOM 历史，`OOMScoreAdjust=800`）。
  3. **成本口径最差**：`SLIPPAGE_BPS_BY_TF["1m"]=4.0`，为全周期最高（点差+逆向选择最重）。
  4. **性价比**：D-001「日内敏捷」由 5m 承接——5m 达标只需 +5% 行数（实测 107MB / 2.6s），
     比 1m 达标路径便宜一个数量级。
* **保留物（不删）**：`data/crypto_perp/1m` 缓存、`TF_WINDOW_ROWS["1m"]=525_600`、
  `MIN_BARS_PER_TF["1m"]`、`CRYPTO_STALE_TF["1m"]`、`TF_MINUTES["1m"]`。
* **回滚**：把 `"1m"` 放回 `CRYPTO_TFS` 即恢复（窗口侧已按新判据预置）。一行改动，无需重构。
* **配套改动**：`nodes/strategy.py` 的组合生成器原自带第二份周期清单
  `["1m","5m","15m","1h"]`（既漏 4h，又会在 1m 退出后继续生成必然被 `_normalize`
  拒绝的提案），改为直接派生自 `CRYPTO_TFS`——消灭第二真源。
  `worker_pipeline.py:454` 的周期白名单**本条件未改**（禁区文件、且为超集，当前行为无害），
  列为待办；改它须连动禁区哈希守卫，不属本裁定范围。
* **测试同步**：`tests/test_selfimprove_robustness.py` 移除「必须含 1m」断言
  （该断言会把**治理裁定**误判为**代码缺陷**，正是 2026-09-13 事故的反向形态），
  改为锁「prompt↔config 绑定 + 无重复项」不变量。
* **已知未闭合**：① 2 年/3 年窗口下 1m 是否可用未做实测；② 若将来扩容内存或把
  `WORKER_MAX_PROCS` 设为 1，可重开本裁定复核；③ 5m 达标后 0.57 年仍低于 Tier-1 的
  "最新 1 年"字面要求——因 search 段本身要扣 `warm`，此点属 `backtest_lib` 的口径细节，
  不在本条件内解决，另行登记。

---

### 30. D-053 LLM 模型/地址/凭证单一真源化 + `meta/muse-spark-1.3-contributor` 启用（2026-09-21，授权：用户本会话指令）

* **授权来源（逐字）**：「key 改为 user_4dUt…，url 不变，2026年9月21日 14:06:04后有额度，
  模型用 meta/muse-spark-1.3-contributor，**把所有 llm 模型 调用地址 key 都统一到一个配置文件**。」
  ⇒ 用户为本系统最终权限方，本条据此落宪。key 值**不入档**（明文卫生红线，见 §四·9），
  本文只记其 sha1[:16]。
* **裁定一：模型统一 = `meta/muse-spark-1.3-contributor`（commandcode 供给）。**
  覆盖执行/审查/搜索全部角色：worker / supervisor / search / search_pro / miner /
  architect / actuary / verifier / light。
  **例外保留（B-5，未随本次变更）**：`challenger` / `compliance` 仍为
  `deepseek/deepseek-v4-flash`——三 CEO 闭门对抗席必须与主席异源异档，防"同一模型自问自答"；
  运行期 council 仍将挑战官升级为跨供应商席（`config.LLM_COUNCIL_SECONDARY`）。
* **裁定二：解除 D-025 对命名空间模型的禁令（收窄，非废除）。**
  - 事实核验：`config.py:53` 与 `tests/test_config_integrity.py:300` 均引 `D-025` 为禁令依据，
    但 **`D-025` 编号在本宪法中查无原文**（条款编号缺号，D-001~D-052 中无 25 号）⇒
    禁令的宪法依据悬空，而机械锁在真实执行。**此为该治理缺陷，登记为未闭合项。**
  - 裁定：`D-025` 的历史禁令**仅适用于 opencode/zen 时代的裸模型名**（如 `muse-spark-1.0`）；
    命名空间形式（含 `/`，如 `meta/muse-spark-1.3-contributor`）**不属该族，放行**。
  - 机械锁同步：`TestBannedModels.BANNED = ("muse-spark",)` 由**子串匹配**改为
    **裸名前缀匹配**（`startswith("muse-spark")` 且不含 `/`），并新增红/绿**双向鉴别**断言
    （裸名 `muse-spark-1.0` 必须红；`meta/muse-spark-1.3-contributor` 必须绿）。
* **裁定三：LLM 连接信息单一真源 = `agent/config.py`。**
  - 唯一声明块 `config._LLM_SS`：zen 遗留 / 备用链(D-017) / 闭门会议第二供应商席 的
    全部地址、凭证变量名、模型名。
  - 凭证变量名统一规范名 **`LLM_API_KEY`**，置于每个提供商 `key_envs` 首位；
    历史别名（`COMMAND_CODE_API_KEY` / `COMMANDCODE_API_KEY` / `ARK_API_KEY` /
    `VOLC_API_KEY` / `DEEPSEEK_API_KEY`）按原序保留在后 ⇒ 换 key 只需认一个变量名。
  - 消灭的重复真源（4 处）：`llm.py:162` 内联 `volces.com` 地址兜底、
    `llm.py:183` 内联 host 兜底、`llm.py` 内 8 处模型名 getattr 兜底字面量、
    `council.py:39` 内联 `api.deepseek.com` 第二席地址与模型名。
  - **回归判据（可机械执行）**：`grep -rn "https?://" agent/*.py | grep -v "^agent/config.py"`
    中不得出现任何 LLM 端点（行情/通知/本地桥等非 LLM 地址不在此列）。
* **红线 #2 例外声明（逐项、一次性）**：红线 #2「严禁碰触与修改 `ocexec.py` / `ocserver.py` / `llm.py`」
  —— **D-046 例外名单不含 `llm.py`**。本条为 `llm.py` 授予**一次性、逐项**放行，仅覆盖
  「删除内联地址/凭证/模型名字面量、改为读取 config」这一改动；
  **不构成对 `llm.py` 后续任何改动的授权**，亦不放行 `ocexec.py` / `ocserver.py`。
  `config.py` / `council.py` 属 D-046 既有例外项，同样逐项留痕。
* **验收与回滚**：双端 `py_compile`（零警告）＋ `tests/test_config_integrity.py` ＋ 全量测试；
  备份 `backups/llm_unify_20260921/`（双端，含 `MANIFEST.sha1` 与两个 drop-in 原件）；
  回滚 tag `pre-llm-unify-20260921`。**不动服务**：重启时机归验收方。
* **已知未闭合**：① `D-025` 编号在宪法中缺号，本条仅**事实核验**未做编号补录（属他人编纂范围）；
  ② 新 key 在 **2026-09-21 14:06:04 CST** 前无额度，生效需重启，**端到端真机验证未做**；
  ③ `meta/muse-spark-1.3-contributor` 在 commandcode 端点的**可达性与质量未实测**
  （`LLM_PROVIDER` 识别、模型名可否被端点接受，须待额度可用后活体验证）；
  ④ `tests/test_llm_ark_worker.py:152` 等文档字符串仍写旧模型名（仅注释，未改）。

### 31. D-054 线上 LLM 全部更替为 `xiaomi/mimo-v2.6-flash`（2026-09-22，授权：用户本会话指令 + 三闸逐项裁定）

* **授权来源（逐字）**：用户指令「线上llm全部更替为xiaomi/mimo-v2.6-flash」；三闸逐项裁定：
  ①「案B：逐项放行 config.py」——禁区 `config.py` 对**本次**改动逐项授权（D-046 既有例外 +
  本条留痕，附绑定断言与回滚，**不构成对其后任何改动的授权**）；②「保留两席 deepseek」——
  B-5 异源异档例外不随本次更替；③「只改模型名，跨供应商两处不动」——commandcode 供应商/
  端点/key 一字不动，council 跨供应商副席与 D-017 备用链保持原样。
* **实测依据（2026-09-22 真机）**：`xiaomi/mimo-v2.6-flash` 走生产同款 `llm._chat_ark` 实测
  `PROBE_OK HTTP 200 / 2.0s`；对照 `urllib` 默认 UA 触发 CF `403/1010`，该轮探针作废
  （`llm.py:206` 注释已预告此坑）；更替前生产画像 9 角色 = `meta/muse-spark-1.3-contributor`、
  env 10 项 `ARK_MODEL_*` 全注释、双端三文件 sha1 一致（`b9c52cdb` / `3f73877c` / `69ea5645`）、
  服务 active（cycle 2343，`ARK_OK` 连续 lat 5.3–84.5s）。
* **修法**：`config.py` commandcode 画像 `_MS → _MIMO = "xiaomi/mimo-v2.6-flash"`，覆盖
  worker/supervisor/search/search_pro/miner/architect/actuary/verifier/light + `pool` 首位；
  `challenger/compliance` 恒为 `deepseek/deepseek-v4-flash`（B-5），`pool` 末位保留其兜底；
  `LIGHT_MODELS`/`MODEL_POOL`/`MODEL_TIERS` 由 `_apply_provider_pools` 自动跟随；
  机械锁绑定断言改挂 D-054（9 角色 + light + pool 首位 + B-5 两席反锁，红/绿双向鉴别保留）。
* **验收与回滚**：双端 `py_compile` + 全量测试（本地须在 `trading/` 内跑）；备份
  `backups/mimo_v26_20260922/`（双端 + `MANIFEST.sha1`，三文件 sha1 同上）；
  回滚 tag `pre-mimo26-flash-20260922`；回滚 = 双端恢复备份原件 + sha1 对账。
  **不动服务**：生效需重启，重启时机归验收方。
* **已知未闭合**：① `xiaomi/mimo-v2.6-flash` 在 CEO/审查/回测流水线任务上的**输出质量未实测**
  （仅证端点可达 + 极简输出）；② 单轮墙钟/成本基线需重启后重观察；
  ③ `daily_report.py` 提示词、`tests/test_llm_ark_worker.py:152` 文档字符串等旧模型名残留
  （禁区/注释，未改）；④ 重启前生产运行态仍是旧模型（config 导入期加载，重启归验收方）。

### 32. D-055 宇宙门控真源化与"授权冲突不单方裁决"（2026-09-22，授权：用户全权授权独立裁决）

* **授权来源（逐字要点）**：用户本轮指令「我授予你管理员权限……自主编辑目标模式的目标然后开始工作
  ……全撒手」「有不懂的自主通过互联网或者各种渠道收集信息完成**独立裁决**」⇒ 宪政级冲突
  （C1 单标的 × 闸门11② PIT 翻闸）由执行方独立裁决并落宪；冲突双方原始授权均在案、互不撤销。
* **实测依据（2026-09-22 真机，复现命令见 `docs/问题全集_2026-09-22.md` Q001）**：
  self_improve 于 09-22 16:49–17:17 三笔（`26f8081`/`8d6b813`/`b2921a5`）给
  `nodes/backtest.py` 加"宇宙硬门控"，硬编码 `symbol == "BTCUSDT"` 并整批 `raise`；
  而 drop-in `u5-pit.conf`（闸门11②）授权 `UNIVERSE_MODE=PIT`，strategy 经唯一真源
  `universe.select_for_cycle(cycle)` 合法产出 3 标的 30 spec ⇒ 门控全批丢弃 +
  误文案「上游strategy越界生成」⇒ **backtest 57 连败、hotfix=pending、cycle 冻结 2367**。
* **裁定**：
  1. **PIT 翻闸授权有效**。C1「单标的」是 8 月原点约束，其"单标的"解释已被后续授权超越
     （`config.CRYPTO` 双标的现值 + U5/U6 放开系列 + 闸门11②），**不得再援引 C1 单方面否决**。
  2. **门控判据必须与 spec 生成同源** = `universe.select_for_cycle(cycle)`，
     禁止硬编码任何标的字面量；两侧不同源即为缺陷（Q001 根源）。
  3. **门控只过滤 + 告警，不制造失败**；过滤后一无所剩才 fail-loud，且文案必须指向
     "两阶段授权集突变（配置真异常）"，**禁止**定性为"上游越界"（治理冲突 ≠ 代码越界）。
     —— 本款系实施中对草案第 3 条的**细化**：草案原写"永远不得 raise"，但同源门控下
     全军覆没只可能由 `UNIVERSE_MODE`/排程在两阶段间突变引起，属真配置异常，
     静默空批会让故障伪装成正常，与本系统 fail-loud 家法冲突，故保留该单点 raise。
  4. **self_improve 护栏（规则 6）**：授权冲突不得用代码单方裁决，须 finish 上报。
     自进化**无权**裁决宪政冲突——它裁了，且裁错了方向，代价是全管线 57 连败。
* **修法**：`nodes/backtest.py` 门控真源化（`_gate_authorized_symbols`，可单测）+
  三段错误文案按根因分叉；`nodes/self_improve.py` 协议增规则 6。
  `backtest.py` 吸收生产侧三笔 diff 的诊断增量（spec=0 / 空 results 分支）后改写，不回退其有效部分。
* **验收与回滚**：新增 `tests/test_backtest_universe_gate.py`（红/绿双向鉴别：授权内放行、
  授权外丢弃、全丢弃返回空）；双端 `py_compile` + 受影响测试 + 全量（本地基线 654/1）；
  备份 `backups/q001_gate_20260922_q001/`（含 `MANIFEST.sha1`）；回滚 tag `pre-q001-d055-20260922`。
* **已知未闭合**：① 生产 pending hotfix `e2367-93701d13c072`（针对已消失的旧错误）需处置，
  否则重启后 self_improve 可能再次触碰 `backtest.py`；② C1 条文（D-001）的"单标的"字样
  与 `CRYPTO`/PIT 现实的字面矛盾**未改 D-001 正文**（宪法正文修订属决策权人，本条只裁定适用关系）；
  ③ `strategy._normalize` 内 C1 锁与 `_expand_by_universe` 的先后关系本次未动（行为正确，仅登记）。

---

### 33. D-056 策略寿命/频率 → 回测与诊断窗口口径（2026-09-22，授权：用户全权授权独立裁决）

* **课题与调研**：以策略真实寿命第一性定义中低频回测/诊断窗口。独立调研
  `docs/调研_策略寿命窗口_2026-09-22.md`（7 子命题裁决：A1 修正 / A2 机制证伪+数值待验证 /
  B1 修正 / B2 证伪 / B3 修正 / C1 证实 / C2 证伪 / C3 修正；42 出处，MC 脚本本地可复现）。
* **三定理（裁定）**：
  1. **寿命 ≠ 窗口**：窗口长度由统计功效决定（Lo(2002) SE 式，T=1 年 SE≈1.02，
     与采样频率几乎无关 ⇒ 提频救不了时长）；寿命只定**重估周期**（12 月，经验值待验证）
     与滚动**步进**（月度）。窗口长度按"窗内必须攒够多少笔"反推
     （`required_window_months(tpy, n_min)`：40 笔/年判 E=0.35 需 N≥135 ⇒ 41 个月 ≥3 年档）。
  2. **禁止单点判死**：真 SR=1 健康策略 5 年内滚动 12 月窗 any<0 = 84.7%（MC 实测）
     ⇒ 判据必须 **SE 下界 + 连续≥3 步进窗 + 双指标共振（D8 漂移）+ 可逆**（无死亡粘滞态）；
     断崖分级 L0~L3 纯函数化（`evaluate_cliff`），CUSUM（h=4, k=0.5）为 L3 要件之一。
  3. **样本量按笔数分级**：报告 WR≥25 / 报告 PF≥30 / 判定 PF≥100 / 规划 PF≥300；
     期望 E 的 95%CI 下界>0 所需 N 查表（0.35→135 / 0.225→400 / 0.096→3000），
     表下（E<0.096）返回 None **不猜**；表间插值取弦偏保守。
* **单一真源与消费者**：`agent/lifespan_window.py`（诊断口径真源；**数据窗真源仍是
  `config.window_rows(tf)`，两者不混**）；消费者 `scripts/rolling_diag_report.py`（只读，
  done.json 逐笔 → 滚动窗 → 分级报告；无绝对时间戳用 tf 折算相对年，5m 口径与
  window_rows=105120 同源）；`tests/test_lifespan_window.py` 36 用例锚定调研已验证档
  （口径漂移即红）。消费者禁止自写同名公式/阈值（同 window_rows 家法）。
* **M1 §七 A 级新发现的处置（同一裁定）**：
  - **TPY≥120 vs 中低频定位：结构性冲突、非当前瓶颈**（真机拒因台账 56 行完备分布
    41+6+4+3+1+1 中 TPY 触发 **0** 次；主导=区域防重 73.2%）⇒ 门禁改革（速率→笔数+窗口，
    依据本条 `required_window_months`）**本窗口不实施**：涉禁区 `config.py`+`evolve_gate.py`、
    20+ 红绿锁测试，须独立回归基线；列**未闭合门禁改革项**（设计依据在案，调研 §七.1）。
  - `oos_trades≥10`（N=10 CI 宽 49.5pp）与 `sharpe_abs=3.0` 红旗线（低于随机搜索
    E[max SR]：V=1 时 3.5）同批登记**未闭合**（调研 §七.2/§七.3），证据=静态读码+文献，
    无实测流量影响（同上台账 0 出现）。
* **验收与回滚**：36 测试本地绿（全量回归同步）；新文件三件（agent 模块+script+测试）
  **零禁区改动、零既有行为改动**；回滚 tag `pre-d056-lifespan-20260922`。
* **已知未闭合**：① L1（k=3）与 L2 联合误报率未做联合 MC（调研 §4.3 自标待验证）；
  ② 联合 MC 为正态/对数正态假设，真实厚尾下误报率是**下界**；③ 门禁改革项（上）。

---

### 34. D-057 线上 LLM 全部更替为 `gpt-6-luna` + 跨供应商副席停用（2026-09-23，授权：用户逐字指令）

* **授权来源（逐字）**：「在线上试一下gpt-6-luna模型，不用换url，不用换key，测试一下服务器
  能不能请求通」→ 探针通过后「模型都换成gpt-6-luna」→ 两席问询答复「两席也换，但是不能
  同一个对话，理解吗，虽然是同一个模型，但是对话窗口不同」→「全换，别问了，然后看一下有没有
  统一化的llm配置文件，以后全部统一用配置文件管理，不要在散落各处。配置文件里定好角色就行」；
  禁区放行 = 用户选定「案A：逐项放行改 config.py」（D-054 授权已明示不覆盖后续，本条即逐项）。
* **实测依据（2026-09-23 真机）**：现有 URL `api.commandcode.ai/provider/v1/chat/completions`
  + 现 key（sha1[:16]=9db0dd98f74e81c9）只换 model 名探针 `gpt-6-luna` →
  `HTTP 200 / 2.00s / content=PONG / finish_reason=stop / usage 28t（含 reasoning 8t）`
  ；更替前画像 11 角色 = 9 主链 `xiaomi/mimo-v2.6-flash` + 两席 `deepseek/deepseek-v4-flash`，
  运行时 `ARK_MODEL_*` env 全未设（全走画像默认）；服务运行 env 实测**含** `DEEPSEEK_API_KEY`
  ⇒ 跨供应商副席运行期激活中（挑战官/合规官实际走 deepseek-reasoner/deepseek-chat）——
  不停用副席则"两席换"为空改。
* **修法（5 文件）**：
  ① 禁区 `agent/config.py`（本条逐项放行）：`_MIMO → _LUNA = "gpt-6-luna"`，
    commandcode 画像 11 角色（worker/supervisor/search/search_pro/miner/architect/
    actuary/verifier/light/challenger/compliance）+ `pool` 首位全量更替；
    `pool` 末位保留 `deepseek/deepseek-v4-flash` **仅作端点故障兜底，非角色席位**；
    `LLM_COUNCIL_SECONDARY = {}` 置空停用副席（`council._secondary_seat()` 空表自动失活，
    两席回落 `_chat_ark` 走主链 luna；原字典注释保留 + `_LLM_SS` 数据未删，一键还原）。
  ② `tests/test_config_integrity.py`：绑定断言改挂 D-057（11 角色 + pool 首位 +
    裸名红/绿鉴别保留 + 新增副席停用绑定），方法更名 `test_d057_…`；B-5 两席反锁按
    用户本条裁定撤销。
  ③ `tests/test_ceo_council.py`：三席断言由"跨供应商异源"改挂"同模型独立窗口"
    （challenger/compliance == 对应 config 角色值，无"跨供应商"标记）。
  ④ `tests/test_llm_ark_worker.py`：docstring 模型真值行 D-054 → D-057。
  ⑤ `DECISIONS.md`：本条落宪。
* **统一配置文件答复（用户同批指令）**：LLM 连接信息**已有统一真源** = `config.py`
  顶部「★ LLM 单一真源」（2026-09-21 用户同款指令已落实：模型/地址/key 变量名唯一声明点，
  消费方不得内联字面量；回归判据 `grep -rn "https\?://" agent/*.py | grep -v config.py`
  无 LLM 端点——2026-09-23 实测通过，仅行情/Telegram 地址）。角色即 `PROVIDER_PROFILES`
  分工表；本次更替继续收归该单一文件，零散落新增。key **值**按 D-053 只进 env
  drop-in，不进配置文件。
* **范围外（维持不动）**：D-017 备用链（另一供应商，只授权 `stealth/ox-alpha` 单模型，
  换名=断链）；`daily_report.py` 提示词旧模型名残留（禁区，D-054③ 登记，继续未闭合）；
  **端点/凭证一字未动**（用户红线）。
* **验收与回滚**：双端 `py_compile` + 双端全量测试（本地必须在 `trading/` 内跑）；
  备份 `backups/gpt6luna_20260923/`（双端 + `MANIFEST.sha1`，5 文件双端 sha1 一致）；
  回滚 tag `pre-gpt6luna-20260923`（本地@783ee4b、生产@8b9af22）；回滚 = 双端恢复
  备份原件 + sha1 对账；生效走 uptime 自然回收（不人工启停，重启时机归验收方）。
* **已知未闭合 / 风险**：① B-5 跨供应商异源对抗由用户本条裁定以"同模型 + 独立对话窗口"
  替代——三席同模型，若模型自身有立场盲区则三席同盲（用户明示自担）；
  ② `gpt-6-luna` 为推理模型，`llm.py:178` max_tokens 关键词加成不含该名——重度任务
  可能 `finish=length` 截断，**待真机观察**；③ 单轮墙钟/成本基线待生效后重观察
  （对照 mimo 基线 lat 5.3–84.5s）；④ 生效前生产运行态仍为 mimo（config 导入期加载）。

### 35. D-058 线上 LLM 双模型分工：mimo 主链 + deepseek-v4.1 对抗两席（2026-09-23 晚，授权：用户逐字「可以，授权」）

* **授权来源（逐字）**：luna 撞闸后用户指令「目标两个模型，mimi2.6flahs&deepseek 4.1flash，
  你看下怎么安排」→ 方案呈报（11 角色分工 + 额度账 + 风险）→「可以，授权」；
  禁区放行 = 本条逐项 `config.py`（同案A，D-057 授权不覆盖本条）。
* **背景/根因（真机）**：gpt-6-luna 撞 commandcode 订阅制「每模型每月点数」闸门——
  2026-09-23 16:39 起端点 400 `insufficient credits`（6/6 拒，0.21–0.26s 即拒；
  同 key 同端点 mimo/deepseek-v4-flash 各 200；窗口类报错按文档会指名窗口、本报错不指名
  ⇒ 坐实模型月度点数；luna 在册非目录问题）；11 角色全 luna ⇒ 4 worker
  `degraded_to_hardcoded`、LLM 智能面停摆（回测不受损）。机制见 /docs/plans/{goat,pro,max}。
* **实测依据（2026-09-23 晚）**：`deepseek/deepseek-v4.1-flash` **首测** `HTTP 200 / 1.63s`；
  mimo 对照 `200 / 3.56s`；今日 mimo 时代 journal 实测 400 次成功、≈47 次/时、
  avg lat 18.0s / max 89.5s；降级期（16:39–17:19）ARK_OK=0、*_ARK_FAIL=17、
  degraded_to_hardcoded=32；运行 env 无 `ARK_MODEL_*` 覆盖（仅 LLM_PROVIDER=commandcode）
  ⇒ 画像值即运行值。
* **修法（5 文件）**：
  ① 禁区 `agent/config.py`（本条逐项放行）：`_LUNA` → `_MIMO`/`_DS41` 双常量；
    主链 9 角色 + `light` + `pool` 首位 = `xiaomi/mimo-v2.6-flash`，
    `challenger`/`compliance` 对抗两席 + `pool` 末位 = `deepseek/deepseek-v4.1-flash`
    （原 pool 末位 `deepseek-v4-flash` 由 v4.1 取代退役）；`LLM_COUNCIL_SECONDARY = {}`
    维持停用（两席已由画像角色实现、回落 `_chat_ark` 读 `ARK_MODEL_CHALLENGER/COMPLIANCE`；
    副席原模型 id `deepseek-v4.1-flash-expires-on-0910` 已过期）。
  ② `tests/test_config_integrity.py`：绑定断言改挂 D-058（主链 9+light+pool 首位 = mimo、
    两席+pool 末位 = v4.1、异源 NotEqual 锁、副席停用维持），方法更名
    `test_d058_dual_model_declared_in_commandcode_profile`；裸名红/绿鉴别保留，
    `NAMESPACED_ALLOWED` 增补 v4.1。
  ③ `tests/test_ceo_council.py`：三席断言增补**异源锁**（lead ≠ challenger/compliance，
    回归单模型即红）；注释改挂 D-058。
  ④ `tests/test_llm_ark_worker.py`：docstring 模型真值行 D-057 → D-058。
  ⑤ `DECISIONS.md`：本条落宪。
* **分工依据**：量大高频（47 次/时）走 mimo——output $0.28 vs v4.1 $0.60（省 54%）、
  无峰谷价、月度点数格最大（GOAT $67 / Pro $77，9-24 优惠到期后 $30/$40）；
  对抗两席量极小（`COUNCIL_DAILY_BUDGET=2`）走 v4.1——已评分（intel 39.5）、
  模型级异源恢复 B-5、峰时（工作日 09:00–12:00 + 14:00–18:00 CST，2× 价）影响≈0；
  双模型合计点数格 = 单 luna 格的 2–3 倍（到期后 GOAT $70 / Pro $90）。
* **验收与回滚**：双端 `py_compile` + 双端全量测试（本地必须在 `trading/` 内跑）；
  备份 `backups/d058_20260923/`（双端 + `MANIFEST.sha1`，5 文件双端 sha1 一致）；
  回滚 tag `pre-d058-twomodel-20260923`（本地@783ee4b、生产@8b9af22）；回滚 = 双端恢复
  备份原件 + sha1 对账；生效走 uptime 自然回收（不人工启停，重启时机归验收方）。
* **已知未闭合 / 风险**：① 池/tier 轮换对 400 类错误**未接住**（luna 事故降级期 ARK_OK=0
  而 v4-flash 同期探针 200）——轮换触发条件**待验证**；容灾现靠角色级分模（mimo 挂席位活、
  v4.1 挂主链活）；② 计划级 5h/周/月滚动窗**双模型共用**，按 47 次/时 + 30k in/1k out
  **推断** ≈$5/天 ⇒ 周窗（GOAT $35 / Pro $40）高估情形贴边——真实烧钱率待 `/usage` 核（未闭合）；
  ③ mimo 优惠 9-24、v4.1 优惠 9-28 到期致点数格回落（不改方案，预算按缩格计）；
  ④ reasoning 模型 max_tokens 关键词加成不含其名的截断风险沿 D-057 原判**待真机观察**；
  ⑤ 两席生效确认待 council 自然触发（`COUNCIL_DAILY_BUDGET=2`，可能次日）；
  ⑥ luna 点数归零的用户侧消耗归因待 Studio `/usage` 核（未闭合）；
  ⑦ `daily_report.py` 提示词旧模型名残留（禁区，D-054③ 登记）照旧未闭合；
  ⑧ D-017 备用链（`stealth/ox-alpha`@cheaperinference）不随本条变动。

---

## 🚫 架构与工程绝对红线

1. **纯标准库零依赖铁律**：必须保持 **Python 3.11 标准库零依赖** 与极低内存开销，完美适配 2C4G 生产环境；
2. **底层反代理绝对禁区**：严禁碰触与修改 `ocexec.py`, `ocserver.py`, `llm.py`；
3. **因果与零前视泄漏**：所有因子与特征计算严格 $O(1)$ 在线滚动递推，证据只准来自样本外（OOS）。
4. **防篡改核心中台保护**：严禁自愈 Agent 修改 `config.py:FORBIDDEN_FILES` 所列的系统级治理模块。
   **★2026-09-13 D-051 扩展**（终审门拆分件与治理面纳入；历史 E-3 修订 10 项见下，现以 `config.py` 运行值为准，共 20 项）：
   `ocexec.py`、`ocserver.py`、`llm.py`、`nodes/evolve.py`、`backtest_lib.py`、`config.py`、
   `population.py`、`council.py`、`worker_pipeline.py`、`daily_report.py`。
   **例外**：经董事会**逐项**授权者可改（见 D-046：`config.py` / `nodes/evolve.py` / `council.py` /
   `worker_pipeline.py` 已获授权）。授权须逐项留痕、附测试、可回滚；未获授权项不得默认已放行。

## 36. D-059/D-060（2026-09-23 深夜）：LLM 主链切 opencode go（全员 mimo）+ 改码层独立模型与日闸

**授权**：用户逐字「1.独立模型加  2.让你切换opencode服务商你全忘了？ 3.既然客户端反代没用就直接删了  4.我要恢复工作…快一点」+ 前置「付费为主、免费兜底；免费池除 mimo-v2.6 不行；暂不考虑 4.1」。授权链：本会话探针 #1-#9 全绿（CLI PONG、go 200×6、并发2×200、reasoning_effort 合法）。

**D-059 架构**：
- **主链** = `_chat_ark` 直连 `https://opencode.ai/zen/go/v1/chat/completions`；key=`LLM_API_KEY` = Go key `oc_sk_…`（台账 sha1[:16]=`96cf94c47e5b6a1e`，明文不落库）；11 角色全员裸名 `mimo-v2.6-flash`（go 唯一合法名，免费名不认）；
- **兜底** = 免费 CLI（`ocexec.rotate_chat(models=OC_MODEL_POOL)`，池=`['mimo-v2.6-flash-free']`）；
- **serve 反代链整体摘除**（用户令「反代没用直接删了」；探针 #7-D 实测：修复凭据后仍 403 FreeTierError）；`ocserver.py` 文件保留（md5 锚定不变=fd89e140…/70747de3…），`ocserve` systemd stop+disable；
- `_detect_provider` 加 opencode 双检（url 含 `opencode.ai` / key 前缀 `oc_sk_`），堵 volcengine 死画像兜底残留；
- `chat()` 增 `model=` kwarg（D-060 self_improve 独立模型入口）；`OC_MODEL_POOL` 只留 free；llm.py :170/:178 关键词组加 `"mimo"`（探针 #8-C 近截断线 703/800、#9-B 实测 117.8s ⇒ `ARK_TIMEOUT_SUPERVISOR` 默认 120→**180**）；
- `auth.json`（`~/.local/share/opencode`）修复：原引号全被转义成非法 JSON（09-13 复发），按原结构重写 `{"opencode":{"type":"api","key":…}}` ⇒ `auth list = 1 credentials (OpenCode Zen api)`，免费 CLI 身份通（PONG 实测）；
- env：agent.env `LLM_PROVIDER=opencode_go` + `LLM_API_KEY=`；llm-key.env 同步（两文件同值，无换行口径 sha1[:16]=96cf94c47e5b6a1e）。D-058 commandcode 画像原样保留 = 回滚点。

**D-060 架构（改码层纪律）**：
- `SELF_IMPROVE_MODEL=glm-5.3-flash`（agent.env:60实测）。「模型留空则不改」= 空值时跟随 supervisor 档。
- self_improve.py `_quota_exhausted/_quota_consume`：**一个日历日只准调用一次 LLM 执行器**（尝试即计费——失败/回滚轮同样计费，防通道抖动日反复烧）；预算耗尽 ⇒ `self_noop` 记账跳过，问题仍 pending；
- 当日问题记录通道不变：audit_hotfixes（零改动/失败轮一律保持 pending——Q051/回滚语义）；CEO 批准 ⇒ ceo_orders → self_improve.run() 顺序消化 hotfix/订单/方向；
- 台账 `evolution/self_improve_day.json`（date + calls + history 30 条）；`_DAILY_MAX_CALLS = 1`（调档须 CEO 级裁定）。

**验证（真机 2026-09-23 晚）**：
- 双端 py_compile ✓；定向 3 模块（test_config_integrity/test_llm_ark_worker/test_ceo_council）+ test_knowledge 生产 **OK (skipped=4)** ✓；
- go 端直连 200 ×6（含并发 2×200 2.6s/3.4s）、`reasoning_effort=low` 200/13.5s、fat supervisor 117.8s finish=stop 零截断；
- `glm-5.3-flash` go /models 在册 + 1 发 `HTTP 200 20.7s`（finish=length: 40 token 全被 reasoning 吃——正常，self_improve 8000 预算充足）；
- 本地全量 713/3 FAIL：2=D-006 anchor 重登记（已修：登记 llm.py=9d470900…、`git commit 8358cf5`）+ 1=known-red `test_no_secrets_in_tracked_files`（deploy/ 旧备份历史明文，交付台账 L2984 已登记，**先于本次=零回归**）；
- 生产 git commit `5e933f0`（llm/config/self_improve + tests + test_knowledge）+ 定向全绿。

**回滚点**：tag `pre-d059-mimo-20260923`（双端）；`backups/d059_20260923/`（ kissed6 文件 MANIFEST + env 双备份）；D-058 commandcode 画像原样保留 ⇒ 一键回滚 = `agent.env LLM_PROVIDER=commandcode` + `LLM_API_KEY` 回旧值 + `git checkout` 3 agent 文件 + tests 回原值 + sha1 对账 + 重启。

**风险/未闭合**：
1. ~~go 促销 4x：`$60/月`（5h=`$12`/周=`$30`），**9-27 后掉到 `$15/月`**（5h=`$3`/周=`$7.5`）~~ —— **2026-09-27 经 D-064 三源核实（opencode.ai/go、docs/go、第三方当日抓取）判定本条推断错误、予以作废**：Go 始终为**每月 $10 订阅 / 每月 $60 API 值上限**（5h `$12`、周 `$30`），**从未按 $15 计费**；首次月 $5 优惠已于 2026-08-24 取消。按实测吞吐估我方 ≈$16/月、占上限约 27%，**额度充裕，订阅无需变更**。详见 §37.6；
2. 免费 CLI 并发饿死一路（#8-B）——**仅故障叠加场景**影响；主链付费直连并发安全（#9-C 2×200）；
3. OC 兜底轮换池（tier 首位=付费名）CLI 会先吃一次 402 快败再转 free（~2s，仅故障路径）；
4. `self_improve.py` 日闸每 5 cycle 触发浪费的轮次 = self_noop 记账不烧额度——期望每 cycle 至多一次真调用，无副作用；
5. `evolution/self_improve_day.json` 是增量台账（默认 ⚠ 陷阱 `agent.env`/`llm-key.env` 双源必须同值——不改 D-053 单一keyword）；
6. `docs/README.md:26` 滞后（B 类）待修；test_zz_no_writes 无论 profile 均红=既有。


---

## 37. D-064（2026-09-27）：观测口径单一真源 + 写码边界守卫（禁区语义纠正）

**触发**：用户「这几个问题修了好几次」+「做对抗审查，多用第一性原理」+ 代理授权「禁区文件对线上llm是禁区，对你对我对本地来说都不是」。

### 37.1 元根因（宪法级教训）
**同一份事实有 N 个消费端各自实现读取。** 2026-09-27 全仓普查实测：
`structure_reject` **7 个**消费文件、`controlled.json` **6 个**、`token_usage` **9 个**。
D-063 只改了 `notify.py` ⇒ 日报继续说谎。`git log` 佐证：近 6 次提交**每次只碰 1~2 个文件**。
⇒ **铁律新增：任何"事实"若有多个消费端，修复必须收口到单一真源 + 机械锁，否则等于没修。**
消费端只许**委托**，不得自建判据；新增第二份实现即测试红。

### 37.2 观测口径三分（喂 LLM 之前就物理隔断）
`stats.collect()` 把口径**物理分栏**，每栏自带说明，消费端不得跨类取值：
- `window_24h` —— 滚动 24h 实测（轮次/候选/control 对照/**活跃**停滞）
- `final_gate` —— **终审门真实拒因**（此前从未流向任何报告，见 37.3③）
- `history_cum` —— 历史累计（**不是 24h**，且标明已墓碑）
- `cost_period` —— 上一个完整日报周期的算力账（含真实美元成本）
- `change_governance` —— 改码守卫裁决与待裁定禁区提案

**语义钉死**：`controlled.json` 的 `verdict` 来自 **control 节点的邻点稳健性对照**
（`robust>=0.5`），**不是终审门判决**；终审拒因只落在 `state.structure_reject`。
日报把前者讲成后者 = **张冠李戴**，本轮起全程标注。

### 37.3 本轮定位并修掉的真缺陷
① **键名契约断裂**：`control.py` 写 `why`、`daily_report` 读 `reason`（该键从不存在）
   ⇒ 实测 24h 内 48/48 候选塌成「未通过」，细分拒因全靠 LLM 编。
② **Token 周期错位**：日报实测 08:04:31 发出、基线 08:00:29 已建立 ⇒ 窗口仅 4 分钟；
   且 `_roll()` 覆盖基线使上一周期账**永久销毁**。⇒ 新增闭合周期归档 + `last_closed` 口径
   （默认仍 `current`，`main --status`/webui 行为不变）。
③ **终审拒因闭环断点**：`evolve_gate` 的 why 只进台账，无通路流向观测面。
④ **治理 bug**：`evolve_review` 的 `stag_count=max(全台账 count)` 含墓碑 ⇒ 实测
   `count>=5` 的 **33 个族群全部已墓碑、近 24 轮活跃 0 个** ⇒ 闭门会议门禁被死数据永久满足。
⑤ **禁令文本冒充实测拒因**：`taboo_patterns` 与实测拒因平级喂 LLM ⇒ 编出查无实据描述。
   ⇒ 独立分栏 + 性质标注。
⑥ **台账 schema 混合**（实测 379 dict + 49 int）：初版 `except: return []` 是**静默退化**
   （本轮要治的病本身）⇒ 显式归一 + 原因可观测。
⑦ **D-063 通知面缺口**：墓碑只写 `log.info`，从未 `notify.board()` ⇒ Telegram 看不到。已补，
   仅新增墓碑时发一次（幂等，不刷屏）。

### 37.4 禁区语义纠正（本条为宪法级澄清）
**`config.FORBIDDEN_FILES` 是「自愈层（线上 LLM）的自治边界」，不是项目级的「谁都不许碰」。**
用户原话：「禁区文件对线上llm是禁区，对你对我对本地来说都不是」。
自愈层需要这个边界来保证**无人值守改码**不 wreck 门禁；而人工/代理（operator）必须能
合法修门禁——否则门禁坏了只能干看着。原实现**无身份概念**，导致两类真实缺陷：
- operator 改禁区只能绕过整个系统直接写盘 ⇒ **生产系统自身审计面零记录**；
- operator 在 `self_improve` 运行期间合法改禁区 ⇒ 该轮 md5 校验**误判为自愈破坏并回滚**。

**新增 `agent/guard.py`，三条不变式**：
1. **自愈层对禁区绝对无权**（无任何豁免路径）；被拒时写 `evolution/zone_proposals.json`
   ——给「提议但不改」的出口，**禁区诉求不得静默消失**。
2. **operator 授权绑定授权时刻的 md5**（`expect_md5`）⇒ 文件一旦再变，授权**立即失效**，
   须重新授权。杜绝「授权一次、长期私改」。默认 24h 短时效。
3. **允许与拒绝全部留痕**（`evolution/write_guard_audit.json`，有界环形 200）⇒
   「排除不可见」会退化成静默失效，故拒绝必须带原因。

`self_improve` 删自带判据改委托；写后校验**区分授权内改动**（修误伤回滚）。
**机械锁**（`tests/test_write_guard.py`，16 项）对抗性验证：全 20 禁区一律拒绝、
6 种路径别名（`./`、前导 `/`、绝对路径、大小写、中段 `/./`）均不得绕过、越界拒绝、
授权 md5 漂移即失效、过期即拒、授权范围不扩散、三类裁决均留痕、提案≠授权。
该锁**当场抓出守卫自身两处真缺陷**（`relpath` 分隔符归一不一致致 Windows 上 5 个
`nodes/*` 禁区漏拦；扩展名判定大小写敏感）⇒ 修法：所有比较统一走 `normcase+normpath`。

### 37.5 消费端普查结论（含「刻意不改」）
| 消费端 | 处置 | 理由 |
|---|---|---|
| `daily_report.py`（禁区） | 改为委托 stats | 失真主现场 |
| `nodes/evolve.py`（禁区） | 删 `except` 分支第二份实现 | 重复判据 |
| `nodes/evolve_review.py`（禁区） | 门禁只认活跃 + 裁剪 council 上下文 | 治理 bug |
| `nodes/audit.py` | 活跃/已封存分栏 + 标 `N轮前` | 审计面时效不可见 |
| `nodes/strategy.py` | 摘要分冷热 + 标时效与墓碑 | 规避名单被冻结在 2000 轮前 |
| `template_breaker.py` | **刻意不改** | 熔断阈值本就是**历史累计**语义，接窗口过滤会让已熔断模板复活。已加**反向锁**防「为统一而统一」 |
| `positive_control.py` | 不改 | 只造合成 state，不消费 |

### 37.6 成本口径（纠 §36 风险 1 的错误推断）
**§36 风险条 1「go 促销 4x，9-27 后掉到 $15/月」= 推断错误，现作废。**
三源核实（opencode.ai/go、opencode.ai/docs/go、第三方 2026-09-24 抓取）：
`opencode go` = **每月 $10 订阅 / 每月 $60 API 值上限**（5 小时 $12、周 $30），
**从未按 $15 计费**；首次月 $5 优惠已于 2026-08-24 取消。
`mimo-v2.6-flash` 挂牌 **$0.14 in / $0.28 out / $0.0028 cache_read per 1M**
（opencode Zen 价目表 + models.dev + benchable 三源一致）。
按实测吞吐（~1100~1300 次/日，~1778 in / 853 out 每次）估 **≈$0.54/日、≈$16/月，
占 $60 上限约 27%**；周约 $3.76 占 $30 约 12.5% ⇒ **额度充裕，订阅无需变更**。
**制度**：成本必须来自带来源与生效日期的价目表（`stats.PRICE_TABLE`），
未定价模型一律进 `unknown_models`、金额 `None` —— **绝不猜价**（此前日报成本栏完全空缺，
由 LLM 自行编造）。

### 37.7 验证与回滚
- 本地全量 **747 tests OK**（skipped=9, expected failures=1）；14 文件**逐字节 sha1 对账全等**；
  双端 `py_compile` OK；生产全量与上线实证见 `docs/bug_fix_log.md` D-064 条。
- **回滚点**：生产 tag `pre-d064-obs-20260927`（基线 HEAD `59bf818`）+
  `backups/d064_20260927/`（10 个被改文件原件 + `MANIFEST.sha1`）；
  `git checkout pre-d064-obs-20260927 -- agent tests` 即可。
  本地提交 `89df26a`（代码）/ `0e948dd`（台账）。
  **注意**：`stats.py`/`guard.py` 是新文件，删除会使 `daily_report`/`evolve_review`
  ImportError ⇒ 回滚须**整批**执行。

### 37.8 风险 / 未闭合
1. **git 历史仍含脱敏前的两条真实 key**（ark + go，`b68ba7b` 引入）。工作树已替换为占位符；
   **真正补救是轮换密钥**（go key 需用户在 opencode 侧操作；ark key 疑已随 D-059 停用）。
   **未闭合**。
2. 闭门会议停滞门禁收紧后**可能长期不触发**（实测近 24 轮真活跃仅 1 个族群、count=1）
   —— 这是 D-062 生效后的**诚实读数**（「当前无结构停滞」），**不是故障**，不为此放宽门禁。
3. `final_gate.rejections` 依赖台账 `last_why`；缺失时该栏**显式 `empty:true`**，不静默。
4. `test_zz_no_writes_to_runtime_dirs` **单跑仍红**（指向 `data/crypto_perp/{15m,1h}`）：
   判定为**既存时间依赖**（`CRYPTO_STALE_TF["15m"]=86400`，补拉是否追加新 bar 取决于撞
   bar 边界），全量套件内绿。**未闭合**（不掩盖）。
5. `validated_count=0` 根因**仍未查**，与本条无关，单独查。


---

## 38. D-065（2026-09-27）：LLM 推理档位与「预算×超时」配比（宪法级不变量）

**触发**：用户「推理问题，你自己按照职称安排，我是觉得 worker 不需要什么高强度思考，甚至可以降低」。

### 38.1 三条不变量（机械锁 `tests/test_llm_reasoning_policy.py`，11 项）
1. **重试先对因**：未限推理时，预算耗尽的重试必须**同预算 + `reasoning_effort=low`**，
   **不得**以"放大预算"应对。预算是症状，"我们要求了无限推理"才是病因。
2. **预算与超时必须同步**：确需放大预算时，放大量由**硬上限可负担量**推导
   （`_affordable_budget`），且**同一步放大超时**；放大空间不足则**放弃重试**，
   交上层降级——**绝不发起必然超时的请求**。
3. **推理档必须显式**：`reasoning` 是**参数**，不得从 tier 推断。默认 `deep`
   保既有行为；结构化产出的调用点必须显式标 `brief`。

配套：**超时按角色取，不按模型名取**（`_ROLE_TIMEOUT_KEY` + `_role_timeout`）。

### 38.2 事故链与实测依据（生产）
- 原实现 `bigger = min(max(mt*3, mt+4000), 16000)` ⇒ supervisor 算出 **15000**，
  **超时仍是 180s**；实测吞吐 9~48 tok/s（p50≈30）⇒ 15000 token 需 375~500s
  ⇒ **物理上生成不完，重试必然超时**。`analyze` 节点实测单次 **1252.6s** 后 fallback。
- `chat()` 的 supervisor 分支**主动注入**"展开完整推理过程"指令且**不限推理档**
  ⇒ 对"只输出 ACCEPT/REJECT"的任务**保证烧穿预算**。该指令被无差别注入 11 个调用点。
- 真实端点 3×3 探针：带指令 p50 **28.0s** ／不带指令 p50 **12.5s** ／low+不带 **9.3s**，
  三者空正文均 0 ⇒ **指令本身是最大延迟源（2.2×）**，而输出质量无差别。
- `reasoning_effort="low"` **是建议不是保证**：实测 low 仍 `reasoning=14280 字 /
  finish=length / 空正文`（与生产日志 `14254字` 逐字复现）。
- 生产延迟基线 n=1908：p50 **2.6s** ／ p90 **26.3s** ／ max **177.2s**。

### 38.3 档位表（按**产出形态**，不是按"重要性"）

| 档 | 注入指令 | reasoning_effort | 调用点 |
|---|---|---|---|
| `deep`（默认） | 展开完整推理过程 | 不传（默认高档） | `council` 三席辩论、`ceo_review`(8000/12000)、`council_distill`、`self_improve` 改码 |
| `brief` | 要求给出结论依据与主要反面证据，**不要求展开全部过程** | `low` | `analyze` / `audit` / `evolve_review` / `evolve_pop` / `daily_report` |

超时：worker **90s**（失败要快，上层本有硬编码降级语义可接）／supervisor **180s**／
council **90s**（`ARK_TIMEOUT_COUNCIL` 此前是死常量，本轮接入）／单次硬上限 **300s**。

### 38.4 防过度修复条款（重要）
**mimo 的 3000 token 预算地板不得拆。** 实测：worker 预算降到 200 ⇒ **2/2 空正文**
（reasoning 580~617 字吃掉全部预算）。**可降的是超时，不是预算。**
已加反向机械锁。此条写入宪法的原因：它是一条"看起来像浪费、实际是承重"的配置，
最容易被后续"优化"掉。

### 38.5 元教训（与 D-064 §37.1 同源，第三次出现）
**"测试断言当前行为"而非"应有行为"，会把 bug 固化进契约。** 本项目已三次：
① D-064 `test_daily_report` 读不存在的 `reason` 键并断言旧分类；
② D-064 契约锁首版误报（未剔除 docstring）；
③ D-065 `test_length_truncation_retries_with_larger_budget` 的 docstring 写着
"**必须用更大预算重试**"——正是本条修掉的缺陷。
⇒ **写测试时断言必须来自"应有的不变量"，不是"跑一遍现在的输出"。**

### 38.6 验证 / 回滚 / 未闭合
- 本地全量 **761 tests OK**；生产全量 **761 tests，唯一失败 = `test_zz_no_writes_to_runtime_dirs`**
  （既存环境项，运行中 agent 自身写 `evolution/*`）⇒ **零新增失败**。
- 9 文件逐字节 sha1 全等；D-006 锚点双端 md5 一致 `783b7b96…`；生产提交 `2d6e3a2`。
- 上线实证（11:33:51 重启）：`ARK_OK ... role=worker reasoning=low max_tokens=3000
  lat=2.05~8.09s`；`-> retry 15000` 之后再为 0；cycle 2816→2817。
- **回滚**：tag `pre-d065-llm-budget-20260927`（基线 `59bf818`）+ `backups/d065_20260927/`
  （8 文件 + `MANIFEST.sha1`）。**须与 D-064 同批**（`stats.py`/`guard.py` 为 D-064 新文件）。
- **未闭合**：① brief 档的延迟收益需生产 **≥30 个 `role=supervisor` 样本**确认
  （受控探针 2.2×，上线端到端 2 样本噪声大不足以定论；`role=` 日志已就位）；
  ② supervisor 在 5000 预算 + 300s 硬上限下**已无放大空间**（可负担上限 3420 < 5000），
  两次烧穿即交上层降级——真解是**降推理需求**而非加预算；
  ③ 吞吐下界 12 tok/s 刻意保守，模型提速后可下调以恢复放大空间（调参非缺陷）。
### 38.7 D-065b 补：观测参数的默认值必须"无意见"（宪法级原则）

D-065 上线后即抓到**我自己引入的缺陷**：`_chat_ark` 的 `role` 默认值是 `"supervisor"`，
而 `worker_pipeline.py:64` **直接调 `_chat_ark`、不经 `chat()`** ⇒ 4 个 Worker 角色被
**静默归类**成 supervisor（日志里表现为 `role=supervisor max_tokens=6000`，
而 6000 是 `WORKER_MAX_TOKENS`，任何 supervisor 调用点都不该是这个值）。

**危害不是"多花了时间"，而是 `role=` 正是 D-065 新建的按角色可观测面 ——
污染它就无法用它验证 D-065 的效果**（实施者本人即被误导过一次）。

**宪法条款**：
1. **观测参数的默认值必须表达"无意见"**（`role=None`），**宁可缺数据也不可造错数据**。
   缺数据会促使人去看；错数据会让人得出自信的错误结论。
2. **凡不经 `chat()` 的直接 `_chat_ark` 调用，必须显式声明 `role`**，
   否则按角色实测失去意义。已由 `test_external_direct_chat_ark_callers_tag_role` 锁死。
3. **常量要么被引用，要么改到与实际生效值一致**：`ARK_TIMEOUT_COUNCIL` 曾是死常量（90s），
   而 council 实际经模型名兜底拿 180s。D-065b 给 council 标 `role="council"` 让它成为真源，
   同时把默认值改为 **180 = 与改前实际生效值完全一致** ⇒ **零行为变化**。
   由此得出一条通用做法：**让常量变真源时，必须先核对它的实际生效值，
   改成一致，而不是"顺便调成你想要的 nicer 值"**（后者是伪装成清理的静默调参）。
4. **防静默调参**：`council` 超时**不得低于 supervisor**（辩论是全系统最大推理负载），
   要砍必须先有 `role=council` 的 ≥30 个实测样本（`test_council_timeout_not_shrunk`）。
5. **桩函数签名必须跟随真实签名**：本次 council 测试的桩缺 `role` 参数 ⇒ 调用 TypeError 后
   **静默降级**为 `council_convened=False`，表现为一个与真实原因无关的**假失败**。
   这与 §38.5 的"测试保护 bug"、D-064 的"测试读不存在的键"同源：
   **测试与被测对象的契约漂移，失败会被伪装成别的问题。**

**验证**：本地 764 OK；生产 764（唯一失败 = 既存的 `test_zz_no_writes_to_runtime_dirs`）；
上线后 `role=supervisor`+`max_tokens=6000` 计数 **= 0**（误分类消除），
六类失败计数全部 **0**，cycle 2822→2823。生产 `63be06e` / 本地 `4614461`。
**未闭合**：`role=supervisor` 的 brief 档样本尚不足 30，**延迟收益仍未定论，不下结论**。
### 39. D-066（2026-09-27）：降级必须可见，解析器不得返回碎片

**触发**：用户「深入查这个新问题」——`analyze` 节点 LLM 产出过半数是硬编码兜底（历史 207/365 = 57%）。

#### 39.1 四条不变式（机械锁 `tests/test_llm_degrade_visibility.py`，21 项）

1. **解析器不得返回碎片**：文本里只要有 `{`，**就必须解析出对象**；失败一律抛错并带
   可诊断信息。**只有完全没有 `{` 时才走数组分支**（顶层数组是合法输出，不是缺陷）。
   保留原实现对 `[{"a":1}]` 返回内层对象的怪癖 ⇒ **零新增行为偏差**（已加锁）。
2. **截断必须可观测**：`finish_reason == "length"` 且正文非空 ⇒ 必须留痕
   （`ARK_CONTENT_TRUNCATED` + `_stats["truncated"]`，带 reasoning/content 长度与 role）。
3. **降级必须留痕**：沿用 `audit.py`（2026-09-13「R4 静默降级」）**项目既有标准**三件套——
   ① 显式标来源 ② 产物写明缺失 ③ `log.warning` 给原因。原因落进 `_meta.fail_reason`。
4. **兜底模板不得进经验库**：`entry_optimization` 仅在 `_meta.source == "llm"` 时写入
   `lessons.json`；⚠️ **刻意不挡 `state_observations`**（降级路径下它也是数据算出来的，
   一并挡掉会误伤真实证据）。

#### 39.2 事故链（生产实测，五环皆有物证）

- **① `reasoning` 吃预算 ⇒ 正文硬截断**：真实 analyze 任务、brief 档、5000 预算下，
  正文仅 **3589 字符（≈900 token）而 `}` 数为 0**（`Unterminated string at 3576`）
  ⇒ **reasoning 占 82% 预算**。⚠️ **这是在 `reasoning_effort="low"` 已生效时测到的**
  ⇒ **`low` 只管延迟，连"保护正文预算"都做不到**。
- **② 截断完全不可见**：`_chat_ark` 只处理"正文为空"；`finish_reason=="length"` 且正文
  非空的半截内容被当正常结果返回。**全仓无第二处消费 `finish_reason`**。
- **③ `extract_json` 静默返回 list 碎片**：外层 `for opener, closer in (("{","}"), ("[","]"))`
  中，对象分支 `json.loads` 失败只 `break`，而**外层还有第二个 `opener='['`**
  ⇒ `text.find('[')` 命中**对象内部的数组**并返回它。16 处消费端全按 dict 用
  ⇒ `AttributeError` ⇒ 被无日志 except 吞掉。**6 次实测：`ok=3, extract_fail=3`**，
  3 次全是"返回 list"。离线确定性证明：`tools/prove_extract_json_bug.py`。
- **④ `analyze` except 三件全无** ⇒ 失败零痕迹。
- **⑤ 兜底模板污染进化闭环**：`lessons.json` 容量 60 **已满**，**13/60（22%）是 analyze
  固定模板**，**连续 12 轮（c2816..c2827）同一句**；12 个读取点含
  `strategy.py`（喂生成 prompt）、`self_improve[-8:]`、`ceo_review[-8:]`
  ⇒ **系统把自己的硬编码模板当成"学到的东西"再喂回 LLM**。

#### 39.3 对因条款：降低输出需求，而非加预算

prompt 硬性限死「每数组 ≤3 条、每条 ≤60 字」。此前模型自发产出 4~7 条/键
（合计 25~31 条、1000~1400 token）⇒ 必然超预算。
**`ceo_review.py:122` 的注释已证明"加预算"这条路走过且不治本**：
「预算不足时正文 JSON 被截断（首验实测 5000 预算 no-valid-JSON）。给足 8000」。
⇒ **宪法条款：结构化产出撞预算时，先降输出需求；加预算不是修因。**

#### 39.4 元教训（第四次"测试/探针自己骗自己"）

- 我用**当前** cycle 调 `ctx_last_results` 读到 0 条 ⇒ 推断"analyze 在分析不存在的数据"。
  **真相是探针时点不对**（`backtests/c{cyc}/done.json` 尚未写）；`_meta.n` 在全部 30 个
  产物里从不为 0。**探针时点错误被数据推翻。**
- 我说"CEO 报告那段大部分是模板"—— **未核实就说了**，实测 `daily_report`/`audit`/`council`
  **根本不读** analysis 文件。
- 我说"analyze 是唯一把不可见失败写进闭环的"—— **普查推翻**：`audit.py` 完全不可见的
  except 是 6/8，比 analyze 的 2/3 还多。
⇒ 追加一条通用纪律：**探针的时点/入参必须先自证**（"读到 0" 先问"是不是数据还没生成"），
**结论落地前必须先 grep 确认消费关系**，**不得由单点样本推广到全局**。

#### 39.5 验证 / 回滚 / 未闭合
- 本地 **785 tests OK**；生产 **785 tests，唯一失败 = 既存的 `test_zz_no_writes_to_runtime_dirs`**
  ⇒ 零新增失败。7 文件逐字节 sha1 全等；D-006 锚点双端 md5 一致 `67ddbafe…`；
  生产 `b9560d1` / 本地 `f08128e`。
- 上线实证（13:35:02 重启，PID 2764381→2787295）：`analyze.run()` **22.9s /
  `source: "llm"`**，五数组各 3 条（落在新上限内）。cycle 2831，无新异常。
- 回滚：tag `pre-d066-json-fragment-20260927`（基线 `63be06e`）+ `backups/d066_20260927/`。
  **须与 D-064/D-065 同批**。
- **未闭合**：① **全仓 444 个 except 块中 371 个（84%）对外完全不可见**（LLM 相关文件
  209 个中 157 个），top `strategy.py` 54/56、`notify.py` 15/19、`llm.py` 11/26。
  普查工具 `tools/audit_silent_degradation.py`。**须单独立项。**
  ② `analyze` fallback 率是否下降需生产长样本；**本次修的是"失败不可见"与"兜底污染"，
  不是"LLM 一定成功"**——reasoning 仍可能吃掉 82% 预算而截断，但届时会**显式报错**。
  ③ `ceo_review.py` 同样中过截断之毒（注释自陈"给足 8000"），本次**未改**，需独立取证。
### 40. 结论**审计轨迹**与「四关」（宪法级：约束陈述，不约束代码）

**缘起**：2026-09-27 一天内，实施方在 D-064 / D-065 / D-065b / D-066 四批工作里
**四次**把「未经有效性验证的证据」当结论交给验收方，全部靠**事后自查**才发现。
验收方当场指出：「我前面还单独强调了一次，然后你这一次差点还弄了三个错误结论给我。」

**"我下次注意"已失效四次 ⇒ 必须机制化。**

**⚠️ 正名（D-068 实测后）**：本条最初自称「闸门」，实测证明它**拦不住任何东西**：
① 它只遍历**已存在**的条目，全函数没有"本该有哪些结论"的输入
   ⇒ 对"我没记条目"这类失效**零保护**，而四次翻车全是这一类；
② 「只增不改」**无强制**（篡改结论文本+状态，退出码仍 0）；
③ 「已修正」是**一个词**即可永久豁免的静默口。
**它唯一能做的是：把违规**事后报告**出来，供人审。**
故正名为**审计轨迹**。任何人不得再把它当闸门引用或依赖它作拦截。

#### 40.1 统一病根

**在没验证「这个证据本身对该问题是否有效」的前提下，就把它当证据用了。**

代码有机械锁（`tests/test_stats_contract.py` / `test_write_guard.py` /
`test_llm_reasoning_policy.py` / `test_llm_degrade_visibility.py` 共 69 项），
**结论却没有任何可审记录**。结论是没有测试、也没有留痕的代码。

#### 40.2 四关（陈述前逐关过；`事实` 类必须全过）

| # | 关 | 提问 | 已发生的翻车（台账编号） |
|---|---|---|---|
| ① | 消费方 | 说"影响面是 X"——**谁真的读它**？grep 过吗？ | C-01：「CEO 报告那段大部分是模板」，而 `daily_report`/`audit`/`council` **根本不读** `c*-analysis.json` |
| ② | 普查 | 说"只有它/首次/唯一"——**普查过全量**吗？ | C-02：「analyze 是唯一污染源」，普查发现 **`audit.py` 自身 6/8 不可见**，更严重 |
| ③ | 数据有效性 | 数据为空/异常——**生产者跑了吗**？**我的探针写入了吗**？ | C-03：读到 0 条即断言"在分析不存在的数据"（`done.json` 尚未写）；C-04：产物 mtime 显示"修复无效"（**探针自己覆盖了产物**） |
| ④ | 测试即规格？ | 引测试当规格——**被断言的键/参数/签名真实存在且与实现一致**吗？ | D-064 断言的 `reason` 键不存在；D-065 docstring 写着"**必须**放大预算"（把 bug 写成契约）；D-065b 桩签名缺 `role` ⇒ 静默降级 |

#### 40.3 机制

- 台账 `docs/claims_ledger.md`（**约定只增不改，无强制**）+ 核查器
  `scripts/check_claims.py`（**只报告，不拦截**）。
- **`事实` 类必须四关全过 + 证据含具体锚点**（须含数字或反引号代码 token；
  占位词不算证据），否则退出码非 0 ⇒ **报告为违规**。
  ⚠️ **它拦不住我，只告诉评审者哪里违规** —— 不得当作拦截机制依赖。
- `推断` / `待验证` 允许证据不足，但**报告里必须带标签原样说出来**。
- **`已修正` 条目豁免判定，但逐条点名**（哪条、哪一关没过）——
  故意保留，那是"错过什么"的证据。
  ⚠️ **但豁免本身是静默的**：改一个词（`生效中`→`已修正`）即可让任意违规
  永久豁免且核查器不再报告（C-13 实测 rc 1→0）。**这是已知且未修的缺口，
  不是设计优点。**
- **陈旧检测**：证据引用 `文件:行号` 时必须带 `锚点` 指纹（该行内容 sha1 前 8 位，
  格式 `path:line#8位hex`）；代码改动致指纹不符 ⇒ 报漂移。
  **实测已有 2 条漂移**（C-14 记录的 `analyze.py:328` 与 `llm.py:713`
  在记录时就已经指错内容）。
- 核查器本身**必须做反向测试**（`scripts/_negtest_check_claims.py`：注入违规 → 期望红；
  还原 → 期望绿 + 台账 md5 未变）。**没证明过会红的检查器，不算检查器。**

#### 40.4 核查器自身的两次设计缺陷（实施方自查发现，非验收方指出）

1. **第一版把归档条目也纳入判定** ⇒ 永远转绿不了、失去意义。
   改为只对 `生效中`/`待验证` 生效。
2. **第一版"证据非空"只判 `-`/`无`/空串** ⇒ 反向测试注入「（空）」**成功绕过**
   ⇒ 纸糊的检查。收紧为"证据须含具体锚点（数字或反引号 token）"。

⇒ **纪律：任何机械检查都必须先证明它会红，再宣称它有效。**

**⚠️ D-068 补充（实测后）**：上面两条缺陷都是**形式**缺陷。真正的缺陷是**定位**：
它校验"已记的条目写得对不对"，而四次翻车全是"**我说了却没记**"——
后者对它是完全不可见的。故 D-068 正名为**审计轨迹**（只报告，不拦截），
**任何人不得再把它当闸门依赖。**

#### 40.5 验证
- 反向测试：注入 4 类违规（事实+四关未过 / 类型非法 / 四关缺项 / strict 模式误用）
  **全部命中**，退出码 1；还原后台账 md5 一致、退出码 0。
- 正式台账：6 条（事实 5 / 待验证 1），归档 4 条（全部为已修正的错误结论），
  四关复发项 6/6 在册，**无违规**。
- 同步落 `AGENTS.md` §1 第 0 步（工作闭环新增"结论审计轨迹"）与 §4 口径铁律第 15 条。

## 41. D-071 / D-071b（2026-09-28）：「稳健性检验」测的不是它 docstring 声称的东西 —— `validated_count` 恒 0 的机械根因

- **授权来源**：AGENTS.md §1.2（验收方 2026-09-28 原话「从现在开始，这是你的项目，0 询问，自主决策」）。
  本条改的是**测量**，不是门槛；且用户此前已明确要求「把『门禁是否过严』与『生成质量是否不够』分开取证」。
- **缺陷**：`control.py` 的刀锋检验 docstring 写着「**真 ±15% 扰动**」，
  但它调的是 `params.mutate` —— **探索算子**（在参数域里跳，用于找新点）。
  `optimize._verify_island_stability` 更严重：把**同批次所有其它候选**当扰动邻点，
  而它们与基准点的距离可能是整个参数域的量级，不是邻域。
  ⇒ 两个"稳健性检验"一个在做随机探索、一个在测全局离散度，**都不是局部稳定性**。
- **修法**：
  - `agent/params.py` 新增 `perturb_numeric`（**真 ±rel 有界数值扰动，专供检验**）
    与 `numeric_distance`（数值距离度量），`mutate` 与 `perturb_numeric` 职责分离。
  - `agent/nodes/control.py` 改用 `perturb_numeric` 生成扰动源。
  - `agent/nodes/optimize.py` 的邻点**只认真邻点**（`numeric_distance` 判阈），
    并新增**最小样本数**下限；`_selection_sharpe_cap` 改为**只测量不拦截**。
  - **阈值一个都没动**：`CONTROL_FITNESS_FLOOR=0.01`、0.5 判定、3000 地板均原样。
    **这是本条最重要的自我约束：修的是"测量"，不是"门槛"**（见 §41 的教训段）。
- **D-071b（生产数据当场抓到我自己第一版的疏漏）**：`max_neighbor_dist` 初版 0.25 放宽，
  生产 c3028 那个候选的真实保留率是 **0.05** ⇒ 0.25 太宽，收紧为 **0.15**，
  并新增 `min_neighbor_samples = 3`（邻点太少则**不下结论**，而不是"看起来稳"）。
- **实测依据**：
  - **反直觉且必须记录**：真 ±15% 扰动下保留率是**候选相关**的 —— 离线 6 个候选落在 0.98~1.02，
    但生产 c3028 那个候选只有 **0.05**（它确实在适应度悬崖上，判据杀它**是对的**）。
    **"修完拒绝率会大降"这个预期是错的**，6 个样本不能外推。
  - 机械锁 `tests/test_d071_perturbation_truth.py` **24 项**，反向测试 **5/5 会红**。
- **回滚**：`git tag pre-d071-perturbation-truth-20260928`；`backups/d071_20260928/`
  （改前 sha1 `optimize.py=54c64303…`、`llm_backup.py=33351fed…`）。
- **已知未闭合**：**`validated_count` 仍为 0。** 唯一写入点 `evolve.py:310`
  = `len(population.validated(pop))`，而 `population.py:602-603` 只认 `status=="validated"`，
  全仓唯一创建点是 `evolve.py:272`。**本条修的是"判据在测错东西"，不是"候选进不来"。**
  ⚠️ 更根本的读数（未随本条改变）：40476 次回测 Sharpe 中位 **−0.82**；
  每轮最大值超出零假设 p99 的组占 **1.5%**（期望 1.0%）⇒ **未检出任何超出多重检验的信号**。
  若该结论成立，正确结论是"**生成侧无 edge**"，该讨论应关停而非继续修判据。

## 42. D-072（2026-09-28）：签名漂移第三次复发 —— 这次它把 `analyze` 打成 100% 兜底

- **授权来源**：同上（§1.2 全权授权）；改 `llm_backup.py`（禁区）走 `guard.grant()`。
- **缺陷**：`llm_backup._chat_with_backup` 的 docstring 写着「**签名与原函数完全一致**」，
  但 D-065 给 `llm.chat` 加了 `reasoning=` 之后它**一直没同步**。
  该包装器经 `llm.chat = _chat_with_backup` 猴补丁生效（`llm_backup.py:236`），
  而 `llm.py:707-715` 的 `chat_json` 内部调用的是**模块级 `chat`**
  ⇒ **每一次 `chat_json(..., reasoning=...)` 都抛 `TypeError`** ⇒ 被各节点无日志 `except` 吞掉。
- **影响面**：**全部 brief 档调用点** —— analyze / audit / evolve_review / evolve_pop / daily_report。
  **签名漂移第三次复发**（前两次见 D-071 教训段），**根因同一个：docstring/注释与实现脱节**。
- **修法**：补 `reasoning="deep"` 并四处转发；`_try_backup` 记 `BACKUP_REASONING_UNSUPPORTED`；
  新增 `tests/test_backup_wrapper_signature.py`（**6 项**，`inspect.signature` + AST 双重断言）。
- **实测依据**：`logs/agent.log` 相关行 **569 条**（首 2026-09-27 12:45:02、
  末 2026-09-28 17:24:06）。按重启切分 `evolution/c*-analysis.json` 的 `_meta.source`：
  修复前 **{'fallback': 29}** → 修复后 **{'llm': 1}**，`fail_reason=None`；
  日志 `17:44:38 [analyze] 13.4s …完成(llm) → c3033-analysis.json`。
- **回滚**：`git tag pre-d072-backup-signature-20260928`；`backups/d072_20260928/`。
- **已知未闭合**：**兜底率未普查**（只有 1 个样本 ⇒ 只能说"从 100% 兜底变为至少 1 次真产出"，
  **不能推任何比率**）。⚠️ 且这 569 条告警**不进任何统计口径**（`stats.collect` 看不到 `log.warning`），
  只能靠手工普查产物才发现 —— 已登记为未闭合项。

## 43. D-073（2026-09-28）：LLM 主链切 OpenCode Zen `/zen/v1/` + `space-bunny-free`

- **授权来源**：用户 2026-09-28 指令「space-bunny-free 改用 zen 节点，url = `https://opencode.ai/zen/v1/`，
  CEO 用 v4.1flash」，并说明**上一次（2026-09-18）否决只是因为当时没有这个模型**。
  改 `config.py` / `llm.py`（均禁区）走 `guard.grant(['config.py','llm.py'], …, 'D-073')`。
- **改前真机状态**（不是文档转述）：`LLM_PROVIDER=opencode_go`、
  `ARK_URL=https://opencode.ai/zen/go/v1/chat/completions`、**11 角色全 `mimo-v2.6-flash`**（$0.14/$0.28）。
  **`ARK_URL` 未在 env 中设置** ⇒ 取画像默认值 ⇒ **改 config 即可换端点，不必动通道逻辑**。
- **实测依据（探测先行，三轮）**：
  | 路径 | 凭据 | 模型 | 结果 |
  |---|---|---|---|
  | zen `/zen/v1/` | 现有 `LLM_API_KEY` | `space-bunny-free` | **200 / 1.4s** |
  | zen `/zen/v1/` | 匿名 | `space-bunny-free` | **200 / 1.1s** |
  | zen `/zen/v1/` | 现有 key | `deepseek-v4.1-flash` | **402 Insufficient account funds** |
  | zen `/zen/v1/` | 匿名 | `deepseek-v4.1-flash` | 401 Missing API key |
  | `api.deepseek.com` | `DEEPSEEK_API_KEY` | `deepseek-v4.1-flash` | **402 Insufficient Balance** |
  | `api.deepseek.com` | 同上 | `deepseek-chat` | **402** ⇒ **该账户零余额** |
  | commandcode | 现有 key | `deepseek/deepseek-v4.1-flash` | 401 Invalid Authorization |
  - **12 个免费档普查**：只有 `space-bunny-free` 200，其余 11 个全 403 `FreeTierError` / 400 `Model is unavailable`。
  - **四种 payload 各一次全 200**（无 effort 2.8s / `low` 2.1s / `high` 2.9s / `max_tokens=200` 3.5s），
    **content 均非空且 JSON 可解析** ⇒ Zen **接受** `reasoning_effort` **且可测地生效**（99 字 vs 422 字）。
  - 上线后 2 个自然 cycle：`ARK_OK space-bunny-free` **26 次**（中位 2.3s / p90 10.0s / max 14.3s）；
    `analyze` 产物 `{fallback:20, llm:8}` → **`{llm:2}`**，两条 `fail_reason=None`；
    失败计数（降级/截断/烧穿/重试/超时/429/`No valid JSON`）**全 0**。
- **★ 连带修掉的静默降级（本次最要紧的技术点）**：`llm.py` 有两条**按模型名子串**的门槛 ——
  3000 token **预算地板**（D-065 认定"承重、不得拆"，实测降到 200 ⇒ 2/2 空正文）与
  **supervisor 超时档**。`space-bunny-free` **一个关键词都不匹配**
  ⇒ 换模型名而不改关键词，**门槛静默失效且不抛异常**。修法：两处各加一个关键词
  `space-bunny`，**无逻辑改动**；由 `tests/test_d073_zen_space_bunny.py`（**11 项**）锁住。
- **回滚**：`git tag pre-d073-zen-space-bunny-20260928`；`backups/d073_20260928/`
  （改前 sha1 `config.py=8a15c624…`、`llm.py=c107fb62…`、`agent.env=17b3d6ca…`）。
  改 `agent.env` 单行回 `opencode_go` 即用（画像原样保留 = 一键回滚点）。
- **已知未闭合（重要）**：
  1. ⚠️ **CEO 席未按指令落地。** `deepseek-v4.1-flash` 在**所有**可达路径不通（上表）
     ⇒ 11 角色（含 challenger/compliance）统一 `space-bunny-free`，
     **D-058 的 B-5 异源对抗语义当前不存在**。这是本次改造**牺牲掉**的东西。
     充值后改画像两行即可切回；画像注释**明确警告** commandcode 的
     `deepseek/deepseek-v4.1-flash`（带命名空间）与 Zen 的 `deepseek-v4.1-flash`（裸名）
     **不是同一个东西**。
  2. ⚠️ **免费档无公布到期日**（`docs/zen` 只写 "free for a limited time"；
     `/zen/v1/models` 只返回 `id/object/created/owned_by`；同页 Deprecated 表 14 条均带明确日期
     ⇒ 免费模型无承诺日期）⇒ **不可作长期依赖**。
  3. ⚠️ 402 结论是**本时点读数**（各测一次），非永久结论。
  4. ⚠️ 成本口径须同步：`stats.PRICE_TABLE` 当时仅含 `mimo-v2.6-flash`，
     新模型若未定价会进 `unknown_models`、金额 `None`（铁律 11：绝不猜价）。

## 44. D-074（2026-09-28）：推理强度改为**按角色配置**（新增口径铁律）

- **授权来源**：用户 2026-09-28 指令「全换，并根据角色不同配置不同的思考强度」。
- **改前的真实形态**：全链路只有**两个默认值** —— worker/search/brief 硬编码
  `reasoning_effort="low"`，其余一律 `None`（不注入字段）。
  D-073 切到新模型后实测：**全部调用都跑在 `low` 上**（26/26）。
  **那不是"按角色配置"，是两个默认值。**
- **前提重查（不猜枚举值）**：真机探针，五档各一次，同 prompt 同 4000 预算 ——
  `low` 125 reasoning 字/2.3s、`medium` 146/2.9s、`high` 142/2.8s、`xhigh` 171/3.0s、
  `max` 241/3.6s、不传 296/3.5s。**六种形态全部 200，无枚举报错** ⇒ 5 档枚举真实可用
  ⇒ **D-065 当初"只有传/不传两档"的近似前提已失效**。
  ⚠️ `medium` 与 `high` 的差距**在单样本下落在噪声内**，**相邻档收益未量化**。
- **修法**：
  1. `config.ROLE_REASONING_EFFORT`（**单一真源**，每档可 env 覆盖）+ `config.role_effort(role)`。
  2. **`_chat_ark` 入口**按 `role` 解析（调用方未显式指定时）。
     **放入口而非各调用点是关键**：`council.py`（禁区）直接调
     `_chat_ark(..., role="council")` 且**不传** effort ⇒ 只改调用点的话
     **CEO 三席拿不到配置**，会退回端点默认（不限推理），恰是要改掉的行为。
  3. worker×3 / search×2 / supervisor×1 由硬编码改为查表；
     `supervisor` 放弃 `"low" if brief else None`（D-065 旧契约）——
     **`brief` 只管提示词，不再兼职决定档位**。D-065 自己的注释就写过
     "角色重要性与任务形态是两件事，正交，混为一谈就会出错"；**本条是兑现那句话**。
  4. **分档**：worker/light/search = `low`（高频、延迟敏感，D-065 已证 low 是保住正文的关键）；
     supervisor/challenger/compliance = `high`（**验收层**，判据错了整条链白跑）；
     council/ceo_review = `xhigh`（全系统推理代价最高的决策点）。
- **★ `role_effort` 三种情形必须分开（本条自身踩过一次）**：
  已登记且合法 → 该值；已登记但非法（env 拼错）→ `low`（**不透传**，免得把配置错误变成线上 400）；
  **未登记 → `None`**（保留 D-065 安全网与改造前行为）。
  首版把"未登记"也回落 `low`，**被我同时写的 `test_role_effort_accessor` 当场抓红** ——
  回落 `low` 会**静默关掉** D-065 的「预算烧穿 ⇒ 降推理重试」安全网。
  **这与 D-071 同类：docstring/判据与实现脱节。**
- **同批改正三处当场过期的 docstring**（**没留到以后**）：`chat()` 的 `brief` 段仍写
  "+ `reasoning_effort=low`"、`_chat_ark` 的 effort 段仍写"CEO 层不传保持默认推理"、
  `chat_search` 首段仍写"强制最低推理档"。**代码改完的同一刻它们就是错的。**
  另修：search 通道两处调用**一直没带 `role=` 标签** ⇒ 档位在日志里永远显示 `role=None`。
- **实测依据（逐角色实调，读 `ARK_OK … reasoning=` 的**实际值**，不是读配置表）**：
  `worker → low`(1.6s)、**`supervisor → high`**(1.6s)、`search → low`(1.3s)、
  **`council → xhigh`**(1.8s)、**`ceo_review → xhigh`**(1.4s)、
  **未登记角色 → `default`（不注入字段，安全网保留）**(2.6s)。
  机械锁 `tests/test_d074_role_reasoning.py` **11 项**；回归 15+11+6+18 全绿。
- **回滚**：`git tag pre-d074-role-effort-20260928`；`backups/d074_20260928/`；
  改回 `config.py` / `llm.py` 即可（env 覆盖则删 env 行）。
- **已知未闭合**：① **只证明"5 档可用且端点不报错"，不证明"档位越高判据越准"** ——
  "验收层该用 high"是**设计判断**，本项目**无数据**支持；需每档 ≥5 次比较方差。
  ② **真实管线的分档分布尚未普查**（只验了手调 6 例）。
  ③ 与 D-065 安全网的相互作用是**刻意选择**：角色表填值 ⇒ 降推理重试**不触发**
  （运维已明确要求该档强度，失败时偷偷降档等于违背指令）；未登记角色仍为 `None` ⇒ 安全网照旧。
  ④ `validated_count` **仍为 0**，与 D-073/D-074 **无因果证据**。

## 45. D-075（2026-09-28）：D-006 锚点覆盖面 3 → 7

- **授权来源**：AGENTS.md §1.2 全权授权。**未改任何判据、阈值或代码逻辑**，只加覆盖面。
- **发现方式**：自查（D-073 收尾时问「我前面引入了蒙特卡洛没有」，顺手 `git status`），
  **不是故障**。D-071 / D-072 改动的四个文件在生产上是 `M`（已修改、**未提交**）——
  那两轮是 scp 落地生产的，**从未在生产 git 历史里出现过**
  （`3ceaed1` / `6e026a6` / `dc078d5` 只存在于本地 master）。
- **两个后果**：
  1. **没有回滚点** —— `pre-d073` / `pre-d074` 两个 tag 都早于这些改动，都不含它们。
     一次误操作或 `git checkout` 就能无声改掉生产行为。
  2. **没有任何机械锁会响** —— D-006 锚此前只覆盖 `llm.py` / `ocexec.py` / `ocserver.py`，
     而 D-071 / D-072 **一行都没碰这三个文件**。
- **★ 关键区分（此前被混为一谈）**：`guard.FORBIDDEN_FILES`（20 文件）管的是
  **"自愈层不许写"**；D-006 锚管的是 **"改坏了要有人知道"**。
  **两者是不同的失效模式，不能互相替代** —— 在禁区 ≠ 有锚。
  `params.py` / `control.py` / `optimize.py` / `llm_backup.py` 此前**既在禁区、又无锚**。
- **为何这四个值得锚**：它们装的是**门禁与稳健性判据**，不是某一次模型调用 ——
  `params.perturb_numeric` / `numeric_distance`（D-071 的测量算子）、
  `optimize._verify_island_stability`（`max_neighbor_dist=0.15` / `min_neighbor_samples=3`）与
  `_selection_sharpe_cap`（只测量不拦截）、`llm_backup` 的签名根修。
  **它们被静默改掉 ⇒ `validated_count` 的归因全不可信，而这类改动不抛异常、不改日志格式。**
- **修法**：先在生产补提交那 6 个文件（`0916ce3`，**只为给现状一个名字**），
  再把四个文件同时加进 **两份独立清单**（`expected_hashes` 管 md5、
  `expected_paths` 管 git 侧；历史上就是分开的，只改一处会出现半覆盖）。
- **★ 阈值一个都没动**：`max_neighbor_dist`、`min_neighbor_samples`、`CONTROL_FITNESS_FLOOR`、
  0.5 判定、3000 地板全部原样。**D-071 的教训在此复用：修测量，不修门槛。**
- **验证**：登记 md5 先**双端逐字节核对**一致（避免把漂移写进锚）；反向测试
  **4/4 会红**（各追加一行注释即转红，命中"被篡改"与"未提交"两条判据），还原后全绿、工作树干净；
  生产侧复跑同样转红。宪法 §40.3 要求的"先证明会红"在此兑现。
- **回滚**：`git checkout` 到 `55ad270` 的父提交；文件原件另存于
  `backups/d071_20260928/` 与 `backups/d072_20260928/`。
- **已知未闭合**：锚点机制本身**只覆盖这 7 个文件**，
  `config.py` / `evolve*.py` / `backtest_lib.py` / `population.py` 等**禁区文件仍无锚**
  （`config.py` 的 D-073/D-074 改动同样只有 tag、没有锚）。**未闭合项已登记。**

## 46. D-077（2026-09-28）：镜像对账工具首次反向测试 —— 证出一个**结构性盲区** + 一处 docstring 脱节

- **授权来源**：AGENTS.md §1.2 全权授权。触发=D-076 收尾时我自问
  「对账脚本报的那个 A 类漂移会不会是假阳性」⇒ 发现它**从未被反向测试过**。
  宪法 §40.3 明写「**任何机械检查都必须先证明它会红，再宣称它有效**」，
  而这是本项目**唯一**的镜像安全网，**一次都没证明过**。
- **先纠正我自己的一个错误判断**：D-076 我写下「对账报的『A CODEMAP.md 漂移』**可能是假阳性**，
  因为根 `CODEMAP.md` 与生产 `CODEMAP.md` 是两份不同文档」。
  **读源码后证明我错了**：`mirror_drift_check.sh:46` 是
  `awk -v d="$LDIR" '{print d"/"$2}'`，把每个生产路径前缀成 `trading/...`
  ⇒ 它比的是**生产 `CODEMAP.md` ↔ 本地 `trading/CODEMAP.md`**，**根本没碰根 `CODEMAP.md`**。
  **那次漂移是真的。**（顺带：我把两份文件推到同一路径是**蒙对**了方向，不是"没造成损坏"。）
- **★ 实测证出的结构性盲区（R4，不是推断）**：脚本输入是生产的 `git ls-files`
  ⇒ **生产上未被 git 跟踪的文件（`git status` 里的 `??`）永不参与比对**，
  既不会被报成「漂移」，也不会被报成「缺失」，**完全不可见**。
  实测：在生产建一个未跟踪的 A 类文件，跑对账，报告里**没有任何一行提到它**。
  **⇒ 推论：「scp 落地但从未在生产提交」的文件，对账看不见。**
  D-071/D-072 的六个文件曾长期处于该状态（已由 D-075 补提交 `0916ce3` 修掉，
  **但机制缺口仍在**）——那六个文件当时是**四道网全漏**：
  无 tag（`pre-d073`/`pre-d074` 都早于它们）、未提交、D-006 锚不覆盖、对账看不见。
- **★ 顺带修掉一处 docstring 与行为脱节（D-071 同类）**：
  `mirror_drift_check.sh` 的用法注释写 `--quiet` = 「只打印汇总（CI 用）」，
  而实现**只压掉了 A 类明细**，4 行进度与整张表格照打。
  修法是**让代码去对齐文档**（新增 `q()`，quiet 时只放行汇总与结论），
  错误信息**始终**打印（静默失败比误报更危险）。
  由 R7 锁住：quiet 进度行必须为 0、汇总结论必须可见、明细必须被压掉。
- **反向测试本身的两处修正（都是"测量工具没被验证"）**：
  1. 第一版判据写成 `rc=$(run)` —— 抓到的是 **stdout** 不是退出码 ⇒ 8 项判据全假红。
     **用错工具测工具**，与 D-076 那次（漏了 `.strip()` 的 sha1）同类。
  2. 收尾判据写成「工作树必须零改动」—— 只要存在**合法的在途未提交工作**就永远红
     ⇒ **那等于教人忽略这条判据**。改为与**测试开始时的基线**做 diff。
- **验证**：`_negtest_mirror_drift.sh` **17/17 通过**（R1 内容漂移转红 / R2 本地缺失转红 /
  R3 B 类滞后不误报 / R4 盲区实测确认 / R5 干净态转绿 / R6 退出码一致 /
  R7 quiet 语义）。每次注入均在退出前**逐字节还原**并校验 sha1 与生产临时文件已清。
- **回滚**：`git checkout` 到本节对应提交；`--quiet` 旧行为可由删掉 `q()` 调用恢复。
- **已知未闭合**：① **对账看不见未跟踪文件** ⇒ 部署后置检查**必须额外断言
  「生产 `git status --porcelain` 为空」**，本脚本替代不了那一条（未实现，已登记）。
  ② 该脚本**不在任何 CI 里**——本项目没有 CI，退出码只靠人跑。
  ③ R4 只验了「未跟踪的 `.py`」一种形态，未普查其它扩展名/目录下的表现。

## 47. D-079（2026-09-29）：`validated_count = 0` 的根因**已测量** —— 缺口在生成侧，不在门禁

- **授权来源**：AGENTS.md §1.2 全权授权；用户明示「你是管理员，随便做，别让我做任何事」。
  本条**未改任何代码、阈值或配置**——是**测量**，且结论指向"不要再调门禁"。
- **为什么必须测这个**：§9 第 1 项长期写着「核心业务缺口，**根因仍未查**」。
  而 D-071/D-072 修的都是**测量 bug**（扰动源用错算子、签名漂移）——都真、都该修，
  但它们修的是"尺子不准"，**没回答"有没有东西可量"**。
  此前唯一的多重检验读数是**单轮内**的（1.5% vs 期望 1.0%），**跨轮累计从未被独立核算过**。
- **★ 方法纠正（我自己的两个错误前提，都记在这里）**：
  1. 我先前说「跨轮累计假设数没人算过」——**错的**。`trials_ledger.derive_dsr_inputs`
     每轮算 `n_trials = max(台账累计N, state.tested_count, 2500)` = **43206**，
     `var_trials` 由台账 winsor(1,99) **实测** = 1.8808（`var_source=ledger_robust_mad`，
     `var_floored_to_floor=False`）。**累计会计一直有，且是 fail-loud 护栏保护的。**
  2. 我先前说「需要补 OOS instrumentation」——**也错的**。OOS 机制早已存在：
     `evolve_gate.py:355-361` 读 `oos_win_rate`/`oos_payoff_ratio`/`oos_trades`，
     `_load_rows` 明确 `search = 前 85% / locked = 末 15%` 严格互斥。
     **我差点在已有机制上重造一层。** 教训（AGENTS.md §1.1 第①关「消费方」）：
     **说"需要什么"之前先 grep 谁已经提供了它。**
- **★ 测量方法（关键：不作分布假设）**：`trials_ledger` 的 43206 个 Sharpe
  **极度左偏**（mean −2.264、sd 6.740、**min −179.208**）。
  正态近似会给出 `1/43206 分位 = 28.87`，而**经验分布同分位 = −157.87**
  ⇒ 正态**严重高估**右尾、下看左尾，故**一律用经验分布自身当零假设**。
  尾概率用**闭式精确解** `P(max < x) = F(x)^N` ⇒ `p = 1 − F(x_obs−)^N`，零抽样、零误差。
  ⚠️ 首版我用了 12000×43292 ≈ 5.2 亿次蒙特卡洛跑 4 个口径 = 21 亿次 ⇒ **超时 30 分钟**。
  **能用精确式算的量不要用暴力 MC 近似。**
- **★ 测量结果**：

  | 切法 | 观测 | 对照纯噪声 |
  |---|---|---|
  | 全局 max Sharpe | **4.741** | **p = 0.6321**（去重后 34498~43206 行，p 几乎不变） |
  | **仅现行合法格**（tf∈CRYPTO_TFS ∧ symbol∈CRYPTO） | **2.870** | **p = 0.9997**（N=5412） |
  | 轮内 max 超阈占比 vs 噪声期望（阈值 0/1/2/2.3） | — | **观测/期望 = 1.03 / 0.99 / 1.06 / 1.08** |

  最后一列最硬：**系统每轮挑出的最好候选，与纯噪声挑出的没有区别。**
- **★ 全局 4.741 本身也不成立**：`key = factor_combo@BTCUSDT@1m`、cycle 1768，
  而 **`1m` 不在 `config.CRYPTO_TFS = [5m,15m,1h,4h]` 内**（铁律 2：1m 已退出），
  且 **`trades = 14`、`years = 0.11`**。14 笔交易上的 Sharpe 4.741，
  标准误约 `1/√14 ≈ 0.27` ⇒ 约 **17 个标准误** —— 这正是从 4 万次抽样取最大值**必然**出现的东西。
- **★ 假设空间的大小（这才是根因所在）**：
  `template` 种类 **= 1**（全部 `factor_combo`）；symbol 10 种 × tf 5 种 ⇒ **41 个格子**；
  **平均每格被调了 1054 组参数**；1709 轮里每轮平均只碰 0.02 个格子。
  ⇒ **这是参数搜索，不是在搜索交易假设。** 多样性全部来自参数，不来自假设。
- **★ 门禁侧已排除（不是门禁的问题）**：
  - 门禁 5（DSR）在生产上**执行次数 = 0**（无候选走到过）⇒ 直接用实测输入扫：
    `expected_max_sr = 5.7663`，**门槛在 `observed_sharpe ≥ ≈ 7.0`**（p<0.05），
    7.0 / 8.0 / 9.0 / 12.0 全部转绿 ⇒ **门禁功能正常，不是 fail-closed、不是标定错**。
  - 对照：系统历史最好 4.741（非法 tf）/ 2.870（合法格）/ `state.best_sharpe` 1.114。
    **缺口 ≈ 1.5~4.1 个 Sharpe 单位，在生成侧。**
  - `control`（刀锋）拒 68/70 —— **这是正确行为**：最好的一批 IS 是**选择偏差**
    （winner's curse），其邻点必然更差；实测保留率 0.98~1.02（离线 6 个）到 0.05（生产 c3028），
    **候选相关，不可外推**。
- **★ 一条必须说清的坏消息**：磁盘上**没有一份干净的 IS/OOS 数据集**。
  - 此前记录的 `r(IS,OOS) = −0.6754`（n=243）**其原始数据已不存在** ⇒ **无法复核，不得引用**。
  - 现存唯一能取到的是 `population.json`/`audit.json`/`lookahead_quarantine.json` 的 29 对，
    算出 **r = +0.8733**（置换 p=0.0000）—— 但这 29 条 **IS 均值 5.86**（总体 −2.26）
    ⇒ **按 IS 筛过的幸存者**，在筛后样本上算相关 = **选择偏差**。
  - ⇒ **两个数都不能用来回答"高 IS 是否预测高 OOS"。**
- **结论（可执行的那一句）**：**继续调门禁是错的方向。**
  测量、稳健性、门禁精度这三层都已修到位并可自证；
  **生成侧在 41 个格子里做了 43206 次参数搜索，最好成绩与纯噪声无法区分。**
- **回滚**：本条**无代码改动**，无需回滚。
- **已知未闭合**：① 「高 IS 是否预测高 OOS」**在现有数据下无法回答**；
  要回答它需要**先验注册**的选择规则 + 规则化 OOS 记录（不是补机制，是补**记录**）。
  ② 41 个格子 × 1054 组参数的分布**未普查**（哪几格被搜得最狠、对结果贡献多少）。
  ③ 噪声对照用的是**同一批** Sharpe 作经验分布，其中含那 1 个极值 ⇒
  对零假设的 max 有 `1/N ≈ 2.3e-5` 量级的**乐观偏差**，可忽略但不为零。

## 48. D-084（2026-09-29）：`validated_count=0` 的**近因**已定位到 optimize 局部搜索算子；D-079 的方向结论维持，机制需修正

> **授权来源**：验收方 2026-09-28 起的全权代理（`AGENTS.md` §1.2，「0 询问，自主决策」）。
> **性质**：D-079 的**补充与修正**，不推翻其方向结论。

### 1. 裁定

1. **D-079 的方向结论维持**：缺口在生成侧不在门禁，**继续调门禁是错的方向**。
   本条不作任何门禁松紧裁定。
2. **但 D-079 的归因需要修正**：D-079 把缺口定位为"在 41 个格子里做参数搜索"，
   这是**搜索空间**层面的描述。本条实测显示，**在搜索空间被收窄到 1 维之前，
   更近的一道工序已经先把机会耗尽**——见下节"近因"。
3. **禁止把 E 门（`E_GATE=0.20`）当作调节旋钮**。实测变体 E 中位 **−0.13**：
   降回 D-DEF-2 之前的 0.15 **一个都救不回来**，放到 0 也会放进一批负期望变体。
   这是 AGENTS §1.2「不得拿拟合出来的阈值当门禁」在本项目上的具体适用。
4. **`optimize` 的局部搜索是破坏性的，不是探索性的** —— 本条把它登记为
   **待独立回归的设计缺陷**，但**不代决策权人指定修法**（收窄步长 / 保范式变异 /
   先刷、母体指标……均属研究前提变更）。

### 2. 实测依据

- **母体是合格的**：`evolution/population.json` 10 成员逐条用生产判据函数复算，
  E = 0.529 / 0.488 / 0.412 / 0.296 / 0.271 / 0.199 / 0.191 / 0.173 / 0.156 / 0.109，
  p50 = **0.271**，**≥0.20 者 5/10**；Sharpe 3.376→0.635；`trades_per_year` 194~318（门槛 120）。
  ⇒ **母体本可过 E 门。**
- **变体不合格**：对生产 `backtests/c3215|c3217|c3218-opt/done.json` 的 81 个变体，
  **import 生产 `optimize.py` 本体**（不复刻逻辑）施加其五重门复算：
  门1 81/81 → 门2 81/81 → 门3 81/81 → **门4 0/81** → 门5 0。
  变体 E 区间 **−0.002 ~ −0.217**，中位 **≈ −0.13**。
- **期望值净损 ≈ 0.40 R/笔**（0.271 → −0.13）。这不是搜索效率低，是**搜索方向反了**。
- 产物侧证：三份 `optimized.json` 实测均为 `len=0`，同目录 `specs.json` 均 27 条
  ⇒ **变体生成了、回测了，落库时全灭**。
- 溯源：日志 148 个可解析轮次中「稳健」字段**全为 0**（0/148）。
  我先前据此归因于「孤岛稳定性检验把它全灭了」—— **该推断被推翻**：
  `optimize.py:662-668` 的 if/else **两分支都 append**，只是标记 + `fitness*=0.7` 降权，
  **不构成过滤**；且它在 `best` 之后运行，而 `best` 本就为空。
  正确的近因是 `optimize.py:609`（`net_expected_payoff < E_GATE`），
  而它的上游是变体生成本身。

### 3. 附带裁定的口径失真（1 条）

`optimize.py` 在 `n_candidates == 0`（**零候选**）时仍写
`selection_noise_cap.json` 的 `noise_cap_is_sharpe`（实测 6.62~23.50，中位 15.20），
并在 digest 印「噪声上限=9.2171/超限0」。**「超限 0」是 0 个元素上的 0/0 计数**，
却被呈现为"没有超标"的实测结论；且该值恒为门禁 `expected_max_sr`（5.72~6.13）的 2~3 倍、
高于全历史最好 Sharpe 4.741。
⇒ **系统内同时存在两个互不相容的"可达"概念**：门禁按 5.7~6.1 判，审计按 15.2 判。
登记为**口径失真**，修法（零候选时置 NA / 抑制输出）留待与本条 §1.4 同一轮回归。

### 4. 回滚方式

本条**无门禁/阈值改动**。已改动的仅两处**纯观测**文件，走 git tag
`audit-2026-09-29-r2-degrade-visibility` + `docs/_rollback/audit20260929_r2/`（含 SHA-256 清单），
回滚为拷贝还原，见 `docs/bug_fix_log.md` AUD-R2-01/02。

### 5. 已知未闭合项

1. **母体指标可能陈旧**：10 成员出生轮次横跨 1445~3217，最老者近 1800 轮前，
   其 `metrics` 是**出生时**的 IS 值，当轮未复测。
   ⚠️ 但方向上这**加固**而非削弱本条：陈旧 IS 若偏乐观，则"母体其实不过门"，
   那样就轮不到优化算子了——而实测母体确实过门。
2. **口径未逐字段对齐**：母体取 `metrics` 裸键组（OOS 口径），
   变体取 worker 回测 `results`（全窗口径），二者是否同源**未逐字段核实**。
   ⇒ **0.40 的幅度带口径不确定性，"变体系统性劣化"的方向性结论稳健。**
3. **变体生成代码未通读**：`optimize.py` 变体生成段（约 `:474-592`）本轮**未逐行读完**，
   故"为何系统性劣化"的机理**未知**——本条只定位到现象与近因，不提供机理。
4. **`min=10` 交易的样本量口径未复核**：生产复算时该参数为 10，
   宪法未就其取值作出裁定。
5. **`d` 键的口径冲突**（`:120-158` 注释中"扣点差" vs `:584-598`"扣开收差"）**未闭合**。

---

## 49. D-085b（2026-09-29）：D-084 未闭合项 3「变体为何系统性劣化」的**机理已查明** = 标的替换，并已修复部署

> **授权来源**：验收方 2026-09-28 起的全权代理（`AGENTS.md` §1.2）。
> **性质**：闭合 D-084（§48）未闭合项 3。**不作任何门禁松紧裁定**，方向结论维持。

### 1. 裁定

1. **`optimize` 的变体系统性劣化，机理是标的替换，不是参数扰动强度。**
   D-084 §2 只测到"变体 E 中位 −0.13"这一现象，把机理列为未知（未闭合项 3）。
   本条查明：变体并非在父候选的标的上扰动，而是**被搬到 BTCUSDT 上重跑**。
2. **修法只做透传，不改搜索算子**。`optimize` 的族键补上 `symbol`，
   变体一律继承父候选的 `symbol` 与 `tf`；`evolve` 五处准入改为透传。
   **步长/保范式变异等研究前提变更，本条一律不代决策。**
3. **`worker_pipeline` 的提示词是"假指令"，不是崩塌点**——见 §3。
   该处提示词已与 PIT 宇宙对齐，但**不得据此宣称"已修复第三处崩塌"**。

### 2. 实测依据（真机，非静态推断）

| 轮次 | 父候选（过三重门） | `optimize` 重跑在 | E 塌陷 |
|---|---|---|---|
| c3222 | **BNBUSDT** 5m，E=**+0.278**，payoff 2.58，wr 0.357 | BTCUSDT | **−0.170** |
| c3224 | **XRPUSDT** 5m，E=**+0.464**，payoff 3.33，wr 0.338 | BTCUSDT | **−0.260** |

扰动类分解（6 轮、78 变体）：`3_换状态门` 9 样本中位 −0.2435、
`5_权重+其他混合` 18 样本中位 −0.1321、`6_其他` 51 样本中位 −0.1704。
各轮 base E = `['-0.325','-0.170','-0.260']` ⇒ **扰动算子是二阶效应**，
base 本身已是负的，因为 base 已经是"搬运到 BTC 之后的结果"。

### 3. 一处**被推翻的推断**（留痕）

我先前判定 `worker_pipeline` 的 red_verify 是"第三处标的崩塌点"——**该结论无效**。
真机复查：`strategy.py:1852 s = _normalize(prop)`，而 `_normalize:157` **重置 symbol**、
`:483` **再展开** ⇒ LLM 的改写本就被丢弃。此处只是**提示词给了假指令**，
已与 PIT 宇宙对齐，但不存在"崩塌"。

⚠️ **残留未测量风险**（**未闭合**）：`worker_pipeline.py:413`
`candidates = verified if verified else priced_combos`，而 `strategy.py:1853`
在展开**之前**去重 ⇒ 若验证器只返回 BTCUSDT，可能砍掉 9/10 提案。
**本条未测量，不作任何结论。**

### 4. 部署与回滚

- 本地 `d64ad14`（optimize + worker_pipeline + evolve）→ 生产 `5ee0d0a`。
- 禁区文件走 `guard.grant()` 逐项留痕（3 条，见 `evolution/write_guard_audit.json`）。
- 回滚：`git tag audit-2026-09-29-r3-symbol-passthrough`
  + `docs/_rollback/audit20260929_r4/MANIFEST.sha1`。
- D-006 锚：optimize/evolve/worker_pipeline 三个 md5 已同步进
  `tests/test_knowledge.py` 的**两份独立清单**（`expected_hashes` + `expected_paths`，铁律 17）。
  锚覆盖 7 → **9 个文件**。

### 5. 验证

`tests/test_d084_symbol_passthrough.py` **7/7 OK**（本地与生产同绿）。
`test_05` 含**反向对照**：用"真亏损档"参数（E=−0.085）必须印"全否"，
用"过关档"（E=+0.611）必须不印 ⇒ 该检测能复现已知失败，不是恒绿。
⚠️ 首次写的 `test_05` 用父候选的 0.357/2.58 参数，实际 E=**+0.272**（是**赢**的档），
"全否"分支根本触发不了 ⇒ **检测器本身是坏的**，已改用真亏损档。

### 6. 已知未闭合项

1. **修复未在生产自然周期上验证**。重启后首轮（c3234）`optimize` 因
   "无满足三重门禁"整体跳过 ⇒ **变体现在是否真能过门4，尚无生产证据**。
   **不得声称本修复已恢复产出。**
2. **符号塌陷是否已绝迹未证**。需观察若干真实轮次的 `specs.json`。
3. `optimize` 全否时的 digest 现印实测 E 分布（min/中位/max，n，门限），
   但 `funnel_ledger.jsonl` 的元组由 2 元素改 3 元素，**该 schema 变更未在宪法登记**。

---

## 50. D-085（2026-09-29）：生态位记账被种群头部顺序垄断 —— `niche_highest_fitness` 193/193 全是 BTCUSDT

> **授权来源**：验收方 2026-09-28 起的全权代理（`AGENTS.md` §1.2）。
> **性质**：纯记账公平性修复，**不改门禁、不改阈值**。

### 1. 裁定

1. **按位置切片（`cands[:5]`）选生态位记账对象，等于让种群头部标的独占全部记账名额。**
   叠加同函数 `break`（每轮只记 1 条）后，非 BTC 标的**结构性饿死**。
2. **修法只改选序**：优先返回「该 `(symbol, tf)` 格尚未出现在记忆里」的候选；
   无新格时回退原顺序（与旧版一致，零回归面）。
   **不改**记账条件（`n_trades>=10`、`fitness>0.05`）、**不改** `break` 语义。
3. **`params.niche_key_of` 本身正确**（`:702` 读 `spec["symbol"]`）——**不是写死 BTC**，
   不得把本条误修成"改 key 函数"。

### 2. 实测依据

- `state.json` → `niche_highest_fitness` **193 条，标的 100% BTCUSDT**；
  周期 5m=100 / 15m=77 / 1h=9 / 4h=7。
- `population.load()` 实测 **10 条 = BTCUSDT×8 + ETHUSDT×2，全部 5m**。
- 生产 `backtests/` 实测：c3233 跑 UNI/BTC/ETH、c3234 跑 SOL/XRP/ZEC
  ⇒ **proposals 确已覆盖多标的**，但生态位记忆里没有任何非 BTC 记录。
- 前 5 条**全是 BTCUSDT**，且 5 条**全部**满足过滤 ⇒ 位置切片必然单调产出 BTC。

### 3. 实证边界（**不得越读**）

留存种群仍是 BTC×8 + ETH×2。**本条只保证「已留存的格」被公平记账，
不能凭空造出非 BTC 种群，更不能凭空造出 edge。**
种群多样性与「100% 5m」属 σ 偏置排名问题（`fitness()` 读 `is_excess_sharpe`，
仍是 Sharpe 口径，未按格标准化），**本条未做，仍是待办**。

### 4. 部署与回滚

- 本地 `799bd79` → 生产 `799bd79`（两端同 SHA）。
- 禁区文件 `agent/nodes/evolve.py` 走 `guard.grant(['nodes/evolve.py'])` 留痕。
- D-006 锚 evolve.py md5 = `bb54fcc9a4fcac61f2951d59437c6f15`（`expected_paths` 内）。
- 回滚：`git tag audit-2026-09-29-r4-niche-fairness` + `backups/audit20260929_r5/evolve.py`。

### 5. 验证

`tests/test_d084_symbol_passthrough.py` 新增 `test_06` / `test_07`，**7/7 OK**
（本地与生产同绿）。`test_06` 含**反向对照**：同一输入下
修前首条 = BTCUSDT、修后首条 = ETHUSDT ⇒ **判据可分**，
不是恒绿断言。`test_07` 覆盖空列表 / `None` / 无 `spec` 条目。

---

## 51. D-089（2026-09-29）：「scp 落地 ≠ 已提交」第二次复发且**对账看不见** —— 立为机械闸门

### 1. 裁定

`scripts/mirror_drift_check.sh` 的退出条件从「A 类漂移=0 且缺失=0」
扩为**三项**：`A_DRIFT=0` ∧ `A_MISS=0` ∧ **`A_UNCOMMITTED=0`**。
第三项取自生产 `git diff HEAD --name-only` ∩ `scope()=='A'`。

`A_UNCOMMITTED > 0` ⇒ 摘要行显式报数、`exit 1`，
**并按「A 类漂移 / A 类缺失 / A 类未提交明细」三段分别指名文件**。

### 2. 授权来源

验收方 2026-09-29：「全方位整改，worker 层问题还有其他的问题你不要丢回来给我，
而是全部弄好，你是负责人」+ §1.2 全权授权。本条不涉禁区文件，
未调用 `guard.grant()`。

### 3. 现象与根因（**第二次复发，不是偶发**）

同一会话内两次出现**完全相同的失效形态**：

| # | 文件 | 症状 | 为什么老闸门看不见 |
|---|---|---|---|
| 1 | `agent/nodes/challenge.py`、`agent/stats.py` | 已在生产运行、两端 md5 一致，**两端 git 都不含该提交** | `git ls-files` **只列已跟踪路径**，不校验工作树字节 ⇒ A 漂移=0、A 缺失=0 |
| 2 | `scripts/mirror_drift_check.sh` **自身** | 改完 scp 上去就在生产跑，脚本内容两端一致，**生产 HEAD 仍停在 D-078 之前** | 同上 |

⇒ **根因不是「忘了提交」，是对账的输入选错了**：
它问的是「两端文件是否一样」，从未问「生产的工作树是否等于生产的 HEAD」。
**D-075 已把它记成「流程缺口」，本次证明它同时是**检测缺口**——
不落成机械判据就必然复发第三次。**

### 4. 为什么不能只靠人记 / 为什么必须 `exit 1`

`--quiet` 模式是 R7 锁定的契约（进度行 `^\[[0-9]/4\]` 必须 0 行、
摘要行必须含 `镜像代码层`、不得出现 `A 类漂移明细`）。因此新判据的
抓取动作放在**已有步骤 `[1/4]` 内部**（不新增进度行），
明细块用 `[ "$QUIET" -eq 0 ]` 显式守卫。**否则加闸门就会破坏 R7。**

### 5. 反证：这条闸门**真会红吗**（铁律「先证明它会红」）

**闸门抓到了自己**。首次实跑时本地正处于「已改未提交」状态，
脚本立即报 `A 类未提交 1 个: A scripts/mirror_drift_check.sh`、退出码 1。
**这是自证的第一半**（能红）。

**第二半更重要——它红得**独立**于老的内容比对**。
反向测试 R8 的注入形式**必须是两端同时追加同一行**（`printf >> 本地` 再 `scp`）：
若只改生产，两端就不同了，A 漂移=1，那是**老闸门**在起作用，
新闸门**从未被执行过**——这样的测试等于没测（§9 #39 类失效）。
R8 实测输出：

```
两端字节已对齐（c82f3530c7a19e95）
注入确实改变了生产 CODEMAP.md（6f7b8222f94949ad → c82f3530c7a19e95）
未提交注入后 exit=1（会红）
注入期间 A 漂移=0（证明测的是新闸门，不是老的内容比对）
报出 A 类未提交 1 个（判据可读）
还原后 exit=0
还原后生产 sha1 回原值（6f7b8222f94949ad）
```

⇒ **同一时刻 `A 漂移=0` 且 `exit=1`**：唯一可能的触发源是 `A_UNCOMMITTED`。
反向测试合计 **17 → 24 项**，`scripts/_negtest_mirror_drift.sh` **24/24**。

### 6. 本条**引入**的运行代价（必须记录，不得装作没有）

新闸门把「在途的合法改动」也算红 ⇒ R5 基线要求 A=0，而 negtest 的
R1~R5 会在**任何未提交改动**存在时**全部假红**。
2026-09-29 实测踩过：5 项假红，差点被误读成「新闸门改坏了」。
⇒ **已写入 AGENTS §5：跑 `_negtest_mirror_drift.sh` 前工作树必须干净。**
这是本条唯一已知副作用，属**显式取舍**（换取可追溯性，付出一次提交纪律）。

### 7. 残余盲区（**本条只闭合了一半，不得越读**）

`git diff HEAD --name-only` **只覆盖已跟踪文件**。未跟踪（`??`）那一半
——也就是 D-077 记的原问题——**仍然开着**，R4 仍预期漏检。
实测规模：生产 `git ls-files --others --exclude-standard` = **17881 个**，
其中 `scope A` 口径 **15689**（几乎全在 `backups/`）。

**不能直接把它也变成判据**：那些是**有意**不入库的运维备份（U2 回滚物料），
且本地 `trading/` 下不存在同名路径（本地 `backups/` 在仓库根）⇒
真要闭合必须**先给「运维备份」显式 C 类豁免**，
而不是删掉 15689 个真备份。**本条不做，留 AGENTS §9 #21。**

### 8. 部署与回滚

- 本地 `8a8083b`（脚本）、`710e114` + `393a6f4`（反向测试）→ 生产 `e9d0aac` / `a4a8e34`。
- 生产 `scripts/mirror_drift_check.sh` md5 = `555ed61f24d7e3d0568861731dda1ca6`；
  `scripts/_negtest_mirror_drift.sh` md5 = `129a56a647000ced60dfcfb9f227b13e`（两端同值）。
- 本条**不属 `FORBIDDEN_FILES`** ⇒ 补提交即可，无需锚更新（铁律 17 的锚义务不触发）。
- 回滚：`git checkout e9d0aac~1 -- scripts/mirror_drift_check.sh`；
  反向测试回滚 `git checkout a4a8e34~1 -- scripts/_negtest_mirror_drift.sh`。

### 9. 已知未闭合

① 未跟踪那一半（见 §7）；② **无 CI**——这条闸门本轮靠人工跑了一遍，
没人保证下次会跑（AGENTS §9 #22）；③ 闸门只判「是否提交」，
不判「提交内容是否等于生产实际行为」——后者是锚（`expected_hashes`）的职责，
两者是不同失效模式（铁律 17）。

---

## 52. D-090（2026-09-29）：结论台账的哈希链**自第一次追加起就恒红**，而两个反向测试**结构上永远跑不过**

### 1. 裁定

三件事一并定死，因为它们是同一条因果链上的三节：

1. **判据的「条目正文」= 该条目块截到紧随其后的首个 `---` 为止**（并去掉「链」行）。
   这是**原作者的规则**（见 §4 复算），`check_claims.py` 漏实现了它。补实现，**不重算任何既有链值**。
2. **判据只能有一份实现。** 任何测试/工具需要「算出合规的链」时，**必须 import 被测的那个模块**，
   不得重抄一份算法。
3. **反向测试的桩脚手架必须从被测对象推导**，不得硬编码行号/字节；否则它测的是脚手架，不是被测物。

### 2. 授权来源

AGENTS §1.2 全权授权（0 询问，自主决策）+ AGENTS §1 第 0 步：
**完成判据就是 `py -3.11 scripts/check_claims.py` 退出码 0**。
本条修的正是这个判据本身——它红着，工作闭环就停在第 0 步，
而**没人当回事**（把它当成"台账旧了"）。不修它，后面每一条结论的落账都建立在一条恒红的判据上。

### 3. 现象

`check_claims.py` 报 `C-2026-09-29-16 链断裂：记录=0f58327eb72c 实算=799b1f606f88`。
台账最后一条记录是 `### C-2026-09-29-16`（行 811），`- **链**：0f58327eb72c`（行 819）。

### 4. 根因（**是结构，不是篡改**）

`parse_ledger` 只在 `### C-…` 处切块 ⇒ **最后一条记录的块一路吃到文件末尾**。
之后每追加一节（`---` + `## …`），它的正文就被撑长一次、链值就变一次
⇒ 「哈希链断裂」**自台账第一次追加起就恒红**。

**决定性一步（反证搜索，不是推测）**：把 C-2026-09-29-16 的正文**截到紧随其后的 `---` 为止**再算，
得到的链**正好等于**它记录的 `0f58327eb72c`。
⇒ **原作者用的就是「截到 --- 为止」这条规则，是核查器漏了实现，不是有人改过正文。**
把该规则套用到全表 62 条：**62/62 绿，0 断**。

若截断后**不等于**记录值，则应改判为篡改并追查作者。实测**等于**，该分支排除。
本判据不依赖任何外部假设，是纯哈希复算。

### 5. 为什么修算法而不是重算链（**这一步是本条的纪律核心**）

最省事的做法是把最后一条的链重算成当前值。但那等于**重写我没参与的审计正文**，
让链迁就现状——**把篡改伪装成修复**。
选「补上作者原本的规则」而非「把链改成现在这样」，判据是：
**修完之后 62 条既有记录一条都不用动**。实测确实一条未动
（重算工具报告：条目总数 67，被改动的**只有**新追加的 5 条）。
**「重算后既有条目零改动」就是「我没有改写历史」的可验证证据。**

### 6. 顺带暴露的、更严重的问题：**两个反向测试自己在造假**

`scripts/_negtest_d069.py` 与 `scripts/_negtest_check_claims.py` 是 §9 #14 那四个
「唯一还在跑的」治理验证。二者都长期 exit 1，而**根因全在脚手架**：

| # | 脚手架缺陷 | 后果 |
|---|---|---|
| a | 硬编码 `("agent/llm.py", 713)`，而台账真实锚点在 `agent/llm.py:453` | 桩必改 453 行 ⇒ **自造**一条"锚点已漂移"，且「还原后 rc=0」**结构上不可能** |
| b | `ORIG_MD5` 拿 CRLF 文件的**文本模式回编码**去比磁盘字节 | 每个用例都报 `真实台账 md5 !! 被改了！` —— **假警报**（假警报比没警报更糟：它训练人忽略这条输出） |
| c | `_chain_all` **重抄了一份 `entry_body`**，且少了 `---` 边界 | 夹具自带**假**链断裂 ⇒ 「引 file:line 但无锚点应仅警告不挡」那个用例**真正要测的东西根本没被测到**（它一直是被别的判据带红的） |

**判别 c 的指纹**：它报出的两条链断裂是**互相对调**的
（`C-16 记录=799b1f606f88 实算=0f58327eb72c`）——
**互相对调正是两份实现算岔了的典型特征**，单一实现的算错不会这样。

**为什么这件事比"判据红"更严重**：AGENTS 铁律「任何机械检查都必须先证明它会红，再宣称它有效」。
这两个 negtest **从未跑到过终点** ⇒ "它们能证明检查会红"这句话**一直没有证据**。
与 §9 #22（无 CI）是同一族失效：**没人跑 ⇒ 没人知道它跑不跑得起来。**

### 7. 修法

- `check_claims.py::entry_body` 增加 `---` 边界。
- 两个 negtest：桩脚手架改为**从台账扫出被引用的 `.py` 与行号**（`_negtest_d069.py` 整份拷贝真实文件）；
  链算法改为 `import check_claims` 后委托 `_cc.entry_body` / `_cc.chain_of`；
  md5 比**原始字节**。
- `_negtest_check_claims.py::case()` 补自诊断：`rc` 不符合预期时**必须打出到底哪条判据红了**
  （原版只在"期望子串没命中"时打印，"命中=True 但 rc 不对"时只能靠猜——
  而猜出来的修法通常是去改实现）。

### 8. 验证（**先红后绿，逐项留证**）

| 步骤 | 修前 | 修后 |
|---|---|---|
| `check_claims.py` | **exit 1**（链断裂） | **exit 0**（67 条） |
| `_negtest_d069.py` | **exit 1**，`还原后 rc=1（期望 0）` | **5/5，exit 0** |
| `_negtest_check_claims.py` | 「还原后 rc=0」红 + 「应仅警告不挡」rc 应为 0 实为 1 | **8/8，exit 0** |

**「检查没被改成永远绿」的证据**：修复后，`_negtest_d069.py` 的「哈希链断裂」用例**仍然 rc=1**、
`「前言被抹掉」仍然 rc=1` ⇒ 补边界没有把检查改成橡皮章。
其余对照用例（事实但四关未过 / 类型非法 / 四关缺项 / 证据是占位词 / 陈旧检测 /
锚点格式不合法 / `--strict` 待验证却四关全过）**全部仍红**。

### 9. **刻意不给** `check_claims.py` 加 `--rechain`

技术上很容易加（本轮就是用一次性脚本做的，用完即删）。**不合并进核查器**，理由：
一个能"把链改成与正文一致"的开关，等于**一个可以伪造审计轨迹的按钮**。
重算链必须是**人在台账外**做的一次性动作，且必须留下"哪些条目被改了"的清单以便复核。
本轮该清单 = 新追加的 5 条 + 62 条零改动。

### 10. 回滚点

- 判据：`git checkout <d089-commit>~1 -- scripts/check_claims.py`（回到恒红）。
  ⚠️ 回到恒红**不是回滚到健康**，只是回到"红着"；健康状态是本条。
- negtest：同法各自 `git checkout` 回上一版。
- 台账 5 条新记录：直接删（`docs/claims_ledger.md`，B 类，不进生产镜像）。
- 本节可整节删除，不影响任何运行路径。
- 本条**不属 `FORBIDDEN_FILES`**，不涉生产代码 ⇒ **无需 `guard.grant()`、无需推生产**
  （`scripts/` 是仓库级治理，按 AGENTS §8 **不进生产镜像**；`docs/` 为 B 类）。

### 11. 风险标注

① **本条没有提高台账的"防篡改"能力**，只修好了它的**可用性**——
AGENTS §9 #14 ②（链能证明"正文未被静默改"，**不能证明没删条目**）**依旧未闭合**；
③（前言在链外）依旧。**不得把本条读成"台账可信了"。**
② 补 `---` 边界后，`## …` 散文节**明确落在链外**。这是原作者的意图（散文不参与指纹），
但也意味着**改散文不受链保护**——与 #14③ 是同一件事的两面。
③ 本条的修法**只在本仓库生效**（`scripts/`、`docs/` 不进生产镜像），
所以它**不影响生产任何运行路径**，这是有意的低风险设计。
④ 唯一跨端的遗留风险：`trading/DECISIONS.md` 本节与 `AGENTS.md` §5 属 A 类，须推生产并对账。

### 12. 已知未闭合

① 两个 negtest **仍靠人工跑**（§9 #22 无 CI，本条未改变这一点——
它只是让这两个终于**跑得起来**了）；② 台账四缺口 #14 的 ①静默豁免 ②不能防删条目 ③前言在链外，
**本条一条都没关**；③ `worker_pipeline.py:413` 的 `verified if verified else priced_combos`
与 `strategy.py:1853` 去重是否真会砍掉 9/10 提案，**仍未测量**（§9 待办）。

## 53. D-091（2026-09-29）：`template` 假设轴 **1 → 3 族**，且**不加试次**（加族不加槽位）

### 1. 授权来源

验收方两轮明示，且专门点名了本条：
> 「把 template 种类从 1 变成多个真正的假设族这一条可以做」
> 「全方位整改，worker 层问题还有其他的问题你不要丢回来给我，而是全部弄好，
> 你是负责人……基于这个项目你做什么都是合法的，唯一目的是产出。」

原话里的限定是「**可以做**」⇒ 明确授权，非待议项。§1.2 代理授权（0 询问）适用。

### 2. 实测依据（D-079 §47 的直接后继）

`validated_count = 0` 的根因已测量为「**参数搜索而非假设搜索**」：
48,194 次试验 / 41 个格子 / 平均每格 1054 组参数 / **`template` 种类 = 1（全为 `factor_combo`）**。
在同族内再加标的（T2/T3/T4）、加周期、加因子个数，都**只是换一组参数**：
先验已实测支持——8 个核心标的各约 4,100 次试验的 max Sharpe 落在 2.29~3.38，
而**噪声期望** `Φ⁻¹(1−1/N)` ≈ 3.83 ⇒ 该轴已被搜索预算榨干。
提案中唯一真命中假设轴的是 T1 的「剥离大盘 Beta 残差」，
但它落在既有 `factor_combo` 内、不构成新的**可熔断/可记账**族。

⇒ **缺口不在门禁、不在标的数、不在周期数，在「假设本身的种类数」。本条只动这一条。**

### 3. 裁定

**多因子假设族全集 = 3，`MULTIFACTOR_TEMPLATES` 置于 `factor_combo.py` 文件头，为全仓唯一真源。**

| 族 | 合成形式 | 机械含义 |
|---|---|---|
| `factor_combo` | 滚动 z 加权和 → 阈值出信号 | 连续、可微的权重视图（**历史 48,194 次试验全部在这里**） |
| `factor_rank` | 滚动 z → 滚动秩 → `2·rank−1` → 阈值 | **尺度/异常值不变**的秩视图：合成只吃序，不吃幅度 |
| `factor_consensus` | = `factor_combo` 的输出 ∧ 逐因子一致性 `<= consensus_q` | **合取**视图：整体通过但因子内部分歧时**不入场** |

三族**不是三个权重方案**，是三个**对「什么算 edge」不同的回答**：
加权平均问「合力多大」；秩问「合力排在第几位」；合取问「是不是大家都同意」。
`test_families_axis.py::TestFamiliesAreDistinguishable` 逐条机械验证三者**输出不相同**（`assertNotEqual`），
防止三族退化成同一函数的三个名字。

**族内切分，不加槽位**：每轮候选结构数恒为 8，比例 **3/3/2**（`consensus` 取 2，因它多一个
`consensus_q` 门，最易被这一个门吃满预算）。因此 **`n_trials` 不变 ⇒ `expected_max_sr` 不变**。
这是本条的核心纪律：**加假设轴不该偷偷抬高统计门槛**。
反例：若按「加族即加槽位」去做，8 → 10 试次会抬高 DSR 门槛，而门禁当前**生产执行 0 次**、
D-079 已证明其门槛（`observed_sharpe ≥ ≈7.0`）本就比历史最好（4.741）高 1.5~4.1 个 Sharpe ⇒
那样做等于同时关门。本条**明确否决**该路径。

> ⚠️ **更正（D-093）**：上面「每轮候选结构数恒为 8，比例 3/3/2」**已被实机数据推翻**——
> 该预算只描述 `_synthesize_factor_combos` **函数内部**，不描述每轮总结构数。
> 实测每轮 **39~52**（均值 43.7）、族分布 **58.8/24.0/17.2**。详见本节 6 与 §55。

### 4. 实施面（改了什么 / 刻意没改什么）

**改**：`factor_combo`（族共享原语 `_l1_normalize` / `_sanitize_directions` / `_signals_from_scores`
+ 三路分派 + `compute_signals(..., family=)`）、`params`（族感知归一化/邻域/变异/距离）、
`strategy`（族循环、8 槽族拆分〔**D-093 更正：3/3/2 只在本函数内成立**〕、族感知 `_th_hi` 与 `consensus_q` 夹取、族键入 `spec_key`）、
`backtest_lib.dispatch_signal`（按族集分派，**`SIGNALS` 注册表刻意不加宽**）、
`evolve_gate._structure_family`、`evolve_inplace` 的门槛查表、`combo_structure` 的多因子分支、
`optimize` 的最优槽去重键（⇒ 三族各占一个**独立** best-per-cell 槽，41 → **123 格**）。

**刻意不改**：`worker_pipeline.py:387/395/534`。理由——生成侧的族轴**已由 `strategy.py` 四处
确定性地供给**（轮内合成、网格池、插件轮换、信号注册），让 LLM 再选一次族是**第二套未测量的机制**，
而它的 `[0.55, 0.80]` 阈值带是**只为 `weighted_score` 拟合**的。改它 = 同时动两个变量，事后无法归因。

**顺带修掉的真 bug**：`strategy._normalize` 曾把 `"template": template` **硬写成 `"factor_combo"`**。
在本次放宽准入之前它是自洽的；放宽之后它会把已准入的 `factor_rank` / `factor_consensus`
**静默改名**成 `factor_combo`——新族会「跑起来了但记账全归到旧族名下」，
正是本项目最典型的静默失效形态。已改为回写真实族，并加锁
（`test_normalize_roundtrips_every_family`）。

### 5. 已知未闭合（本条**不**解决的）

① **三族是否真的产出更高 max-Sharpe = 待验证**，需至少一个完整轮次的 `trials_ledger.jsonl`
`template` 分布不再 100% 归一后再测。**在此之前不得声称本条已产生 edge。**
② **3/3/2 是未经验证的先验**。定它是为了让每族都拿到够样本量，**不是**因为测过族内胜率。
首个轮次出来后应按族内胜率重分配；在此之前**不得**用"某族看起来弱"去砍预算。
> ⚠️ **D-093：本条这条修复指令作废**——实测该比例从未生效（见本节 6），**没有旋钮可转**。
③ **多因子族全族无 `template_breaker` 熔断记账**：实测 `config.TEMPLATES` 仅
`['rsi_reversion','orderflow_imbalance','iceberg_detection']`，`record_rejection` 对不在其中的 `tpl`
直接 `return False, None, 0` ⇒ **`factor_combo` 从来就没有熔断保护**（既有不对称，非本条造成），
但本条把它从 1 族扩到 3 族 ⇒ **一个坏族可以无限期烧试次而不被熔断**。
**本条不改**：熔断语义是为单信号模板设计的，阈值 20 次终审拒绝。
⚠️ **本条原文的后半句「在 D-091 实验中途打开它会污染归因」已由 §56 / D-094 判死**（一道当前对 100% 试验无效的闸门，
打开它不可能改变已测出的族分布 58.8/24.0/17.2）；**换成真正成立的理由**：该过滤**无任何解冻路径**（见 §56.4 / §56.6）。
立为 §9 #28 独立项。
④ `scripts/purge_unreachable_factor_ledger.py` 曾把 `REACHABLE_PREFIX` 硬编码为 `"factor_combo@"`，
在三族下会**静默清掉现在已可达的 `factor_rank@*` / `factor_consensus@*` 并照样报成功**。
已改为由 `MULTIFACTOR_TEMPLATES` 派生。**顺带修掉其 `--apply` 的 `TypeError`**
（README 的 `%` 占位元组顺序与文本顺序不符，5 元组已错配）。

### 6. ⚠️ 更正（D-093，2026-09-30）：本节 3 与本节 5② 的族预算描述**已被实测推翻**

§53 写下时，「每轮候选结构数恒 8、比例 3/3/2」是**推定**（本节 5② 自己承认是「未经验证的先验」）。
6 轮实机普查（cycle 3262~3267，n=261，台账 `C-2026-09-30-07`）证明**它从来没有在生效**：

| 断言（§53） | 实测 | 判定 |
|---|---|---|
| 每轮候选结构数恒 8 | **39~52（均值 43.7）** | ❌ 假 |
| 三族比例 3/3/2 | **58.8 / 24.0 / 17.2** | ❌ 假 |
| `max_combos=8` 是「每轮结构预算上限」 | 全仓按 8 调的**只有一处** | ❌ 作用域被夸大 |

**根因（两处，都不是偶然）**：
① `FAMILY_CYCLE` 轮转只发生在 `_synthesize_factor_combos`（`strategy.py:1055-1056`）**内部**，
而该函数全仓**只有一处**按 `max_combos=8` 调用 ⇒ 那个 8 槽旋钮只管得住 ~8 个结构，管不住那 ~36 个。
② **`factor_combo` 有一条他族没有的独占生成路径** `_mutate_speciated_population`
（`strategy.py:1126`，`max_parents=5`）：它按**亲本自身的 template** 产出
（`strategy.py:1168` `因子组合亲本变异@{params.niche_key_of(e['spec'])}`）⇒ **不参与族轮转**，
仅它一家就占 c3266 的 **12/39 = 31%**。⇒ `factor_rank` 的 spec **100% 来自中台前缀**，
它**根本没有亲本变异对应物**。

**本节的其余部分全部不受影响**（`MULTIFACTOR_TEMPLATES` 单一真源、三族定义、族键入 `spec_key`、
`SIGNALS` 不加宽、`optimize` 41→123 格），**「加族不加槽位」这条纪律本身仍然成立**——
它保护的是 `n_trials` 不被悄悄抬高，而 `n_trials` 确实没被抬高。**被判死的是那个「8」和「3/3/2」，
不是「加族不加槽位」。**

⚠️ **连带作废**：§54 7② 用来论证「提示词改动不影响 D-091 归因」的依据
（「3/3/2 由 `FAMILY_CYCLE` 在代码里轮转、不经提示词」）**已随之失效**。
该改动的效果**仍标 `[推断 / 未验证]`**——失效的是**论据**，不是结论；本轮未测。

**为什么这条假契约能活这么久**：门 ④ 实测，`trading/tests/` 内**没有任何一处**断言族分布或 3/3/2
（`test_families_axis.py` 只断言三族**输出互不相同**）⇒ **一个没人断言的契约可以错到实验做完为止**。
这是本项目第二次栽在同一形状上（D-071 的 ±15% 稳健性检验）。**教训：假契约的存活期由测试覆盖决定，
不由它离真相多近决定。**

---

## 54. D-092（2026-09-30）：墓碑（`archived`）**从未阻止过生成**，而 16 行用户可见文案宣称它会 —— 措辞与实现不一致（D-071 同类失效）

### 1. 裁定

**`archived` 是告警级语义，不是生成级停止。** 任何说"已停止继演化 / 停止再投入算力 / 已熔断该族"
的用户可见文本都是**错的**，一律改为「**已封存 = 仅移出告警与门禁视野；生成侧未停止，不会自动拦截**」。

### 2. 授权来源

验收方 2026-09-29「全方位整改……你是负责人……基于这个项目你做什么都是合法的，唯一目的是产出」；
`AGENTS.md` §1.2（2026-09-28 起全权、0 询问）。本条**先做后报**、未请示。改禁区文件 `daily_report.py`
走 `guard.grant()` 逐项留痕（铁律 3）。**不涉及**任何门禁常量、阈值或 DSR 标定。

### 3. 实测依据（四关 ①② ④ 全过；③ 不适用——本条判的是代码路径不是数据）

**① 消费方（谁真的读 `archived`）**：全仓 `archived` 消费方 **34 处**，逐一列举为
`stats.py` / `notify.py` / `nodes/audit.py:107` / `nodes/evolve_review.py:234` / `nodes/strategy.py` /
`daily_report.py` / `evolve.py`，外加 `trading/deploy/pre_*` 三个**已死的历史快照**。
**没有一个消费方参与生成侧的准入判断。**

**机械停止的唯一来源**：`agent/population.py:701` `banned = template_breaker.banned_templates()`。
而 `agent/template_breaker.py:133-135` 的 `record_rejection` 对不在 `config.TEMPLATES` 里的 `tpl`
**直接 `return False, None, 0`** ⇒ `banned` **在结构上只能装下 3 个单信号模板**
（`rsi_reversion` / `orderflow_imbalance` / `iceberg_detection`），
**装不下族键，更装不下多因子族**。故 `population.py:701` 是**唯一的生成侧停止**，
而多因子假设族（含 D-091 的三族）**永远不在其中**。

> ⚠️ **本段「唯一的生成侧停止」已被 §58（D-096）判死**：生产 AST 普查实测
> `purge_unhealthy_entries`（`population.py:676`）**全仓 0 个调用点** ⇒
> `population.py:701` 所在的函数**从未被执行过**，"机械停止"是**死的**。
> 活着的机械漏斗是 `nodes/strategy.py:154 _normalize`（7 个调用点），
> 其中 `:224` 的 `is_banned` 在生产上**是活的且无日志**。
> ⇒ **"多因子族不在熔断集里"这个结论仍然成立**（D-092 的核心判断不受影响），
> 但**"唯一的机械停止在 `population.py:701`"是错的**——**当前不存在任何活的机械停止**。

**`archived_reason` 是只写字段**：全仓零读者（写入点 `notify.py:1341/1344`）。
⇒ **改它的文本可证明是惰性的**，这是本条敢只改措辞不改逻辑的证据。

**② 普查（"16 行"不是估计）**：正则普查 `trading/agent/**` 得 **16 处 / 5 个活文件**：
`daily_report.py:123` 报告节键 + `_口径警告`、`notify.py:1221/1238/1287/1333/1336`、
`strategy.py:1536/1538/1572/1741/1774/1776`、`stats.py:472`、`nodes/audit.py:119`。
`git diff --numstat` 的删除行数 **16**（2+1+6+5+2），与普查数**互为独立佐证**。
同正则打在 `trading/tests/*.py` 上 = **0** ⇒ **无任何测试钉住这些字符串**。

**④ 测试即规格**：`tests/test_daily_report.py:177` 与 `tests/test_stats_contract.py:190`
**只断言外层键**，不断言本条涉及的措辞 ⇒ 改文案不会破测试，测试也**从来没打算**覆盖它。

**普查推翻了我自己的上一条结论**：台账 `C-2026-09-30-05` 与 `AGENTS.md` §9 #28 写的
「**四处**用户可见措辞」是**漏数**（当时只普查了通知面，漏掉 `daily_report.py` / `nodes/audit.py`
以及 `strategy.py` 的 LLM 提示词行）。**更正为 16 行 / 5 文件**，并由
`C-2026-09-30-06` 留痕（台账追加式，C-05 的错数不改、只被更正）。

### 4. 实施面（改了什么 / 刻意没改什么）

**改**（纯措辞与 docstring + 一处报告节键，**零逻辑改动**）：`notify.py` 的
`archived_reason` 文案与 `explain_stagnation_exclusions` 标签、`strategy.py` 的 docstring /
**LLM 提示词摘要** / `log.info` / Telegram 板报、`stats.py` 的 `tombstoned_families` docstring 与 note、
`nodes/audit.py` 的报告行、`daily_report.py` 的报告节键与 `_口径警告`。

**刻意不改（且必须不改）**：

① **不改 `template_breaker` / `population.py` 的熔断语义**。把 `MULTIFACTOR_TEMPLATES` 并入跟踪集
（§9 #28 的修法）的真正阻碍**不是**「污染归因」——⚠️ **该理由已由 §56 / D-094 判死**（一道当前对 100% 试验无效的闸门，
打开它不会改变已测出的族分布）；**真正的理由是 `banned_templates` 无解冻路径**（`agent/template_breaker.py:10` 自陈
「解冻只能由人删 banned 条目或新批复」，全文件公开面也无 unban/unfreeze/restore/reset）⇒ 对 `factor_combo`
（占末 4000 条试验 **96.5%**）一次误判即**永久停掉整个研究引擎**，且机器无人值守。见 §56.4 / §56.6。
⚠️ **本行原写「须等 D-091 累计 ≥3 个完整轮次的族内胜率后独立回归」，该门已作废（D-095）**：门确实达成了
（实测 6 轮，cycle 3262~3267，台账 `C-2026-09-30-07`），**但它等的东西不存在**——当时以为要等族内胜率来重排 3/3/2 预算，
而 6 轮普查证明 **3/3/2 从未生效**（实测 39~52 结构/轮、58.8/24.0/17.2）⇒ 「重排 3/3/2」这个修法按错旋钮写的、无法执行。
**§9 #28 仍不修**，但阻碍是上面的「无解冻路径」，不是「归因污染」。
② **不改 `population.py:702` 的 `except Exception: banned = set()`**。这是**唯一那道机械闸门自身的
静默降级**（铁律 10 同罪），确为缺陷；但它是**另一条独立缺陷**，混修会让本条的归因不可分离。
③ **不下调 DSR 标定**。「加族不加槽位」是 D-091 §53 的纪律；改门槛 = 拿拟合阈值当门禁（AGENTS §1.2 明禁）。

### 5. 验证

- `py_compile` 5 文件全过；受影响 **7 模块 59 项** `Ran 59 tests in 3.201s / OK`；
  全量 `Ran 883 tests in 344.141s / OK (skipped=12, expected failures=1)`，**与 D-091 基线同条数**。
- 台账追加 `C-2026-09-30-06` 后 `py -3.11 scripts/check_claims.py` **exit 0**（`✓ 无违规`）。
- 改后残余正则普查 `trading/agent/**` = **2 处**，均为**有意保留的口径更正说明**
  （`strategy.py:1581` / `stats.py:98`，它们引用旧措辞是为了说明旧措辞错在哪）。

**本轮新踩的坑（写进纪律）**：更正说明最初写在被锚定行（`strategy.py:1558`）**上方**，
顶掉了 `C-2026-09-30-05` 的行指纹，`check_claims.py` 当场报「锚点已漂移
`fb871958` → `e14fb1e0`（计入违规）」。⇒ 已把说明**移到函数之后**，
并把 `:1536` / `:1538` 改成**等行数替换**，指纹复原为 `fb871958`。
**教训：在本仓里行号是治理基础设施，加注释也要付行号代价。**

### 6. 回滚方式

```bash
# 整轮回滚
git checkout audit-2026-09-30-r9-tombstone-wording   # = a1abb62，D-091 收尾态
# 仅回滚本条改动（生产）
cd /home/ubuntu/trading && git checkout -- agent/notify.py agent/stats.py \
  agent/daily_report.py agent/nodes/audit.py agent/nodes/strategy.py
# 撤销禁区授权：把 state/operator_authz.json 中该条目的 expires_at 改到过去
```

回滚物料：`backups/d092_wording/`（5 份改前文件 + `MANIFEST.sha1`）；
生产 `backups/d091_20260930_prod/` 之外的独立目录 `backups/d092_wording/`。

### 7. 已知未闭合（本条**不**解决的）

① **机械熔断缺口本身未修**（§9 #28）：一个坏族仍可无限期烧试次。本条只让**用户不再被误导**，
没有让**系统变得更安全**。这是本条与 §9 #28 的分工，**不得拿本条当作那条已修**。
② **`strategy.py:1572` 不是纯文案**——它改了**喂给 strategy LLM 的文本**。
判定「对 D-091 归因无影响」**是推理不是测量**：原依据是 3/3/2 族预算由 `FAMILY_CYCLE`
**在代码里轮转**、不经提示词。**标签 `[推断 / 未验证]`**（`C-2026-09-30-06` 反证搜索 (b)）。
> ⚠️ **D-093：上面那个依据已被实测推翻**——3/3/2 只管得住 ~8 个结构，管不住每轮实测的 ~44 个。
> 结论**仍为 `[推断 / 未验证]`**：**失效的是论据，不是结论**；本轮未测，也未为此做归因实验。
③ **本条只普查了活文件**。`trading/deploy/pre_*` 三个历史快照里**也有同源措辞**，
刻意不动（死代码，改它只会制造无意义的对账漂移）。
④ **口径统一靠人**：本条没有加机械锁防止新文案再次漂回「已停止」。真正的锁需要在
`stats.py` 提供 `explain_tombstone_semantics()` 单一真源、由各消费端**只许委托**（铁律 10 的形状）——
**独立立项，不是本条的补丁**。

---

## 55. D-093（2026-09-30）：宪法自己写了一条代码从未实现的契约 —— §53「每轮 8 槽 3/3/2」被判死

### 1. 裁定

**§53 3 与 5② 关于「族预算」的描述作废，不再是任何决策的依据。**
D-091 的其余部分（`MULTIFACTOR_TEMPLATES` 单一真源、三族定义、族键入 `spec_key`、`SIGNALS` 不加宽）
**继续有效**。本条**不改一行代码的行为**，只把一处**假的宪法条文**改回与实测一致。

> 这是本项目第三次 D-071 同类失效（D-071 写在两个"稳健性检验"的 docstring 上，
> D-092 写在 16 行用户可见文案上），**第三次发生在唯一权威文件自己身上**。
> 严重性排序：宪法 > 用户可见文案 > docstring。**前两次都没有查出第三次。**

### 2. 授权来源

§1.2 代理授权（0 询问）+ §1 工作闭环第 5 步「治理裁定必须落宪」。用户已明示
「你是负责人……基于这个项目你做什么都是合法的，唯一目的是产出」。
本条不涉及禁区文件（`strategy.py` 不在 `FORBIDDEN_FILES`），无需 `guard.grant()`。

### 3. 实测依据（全部为实机读数，非静态推断）

数据源：生产 `/home/ubuntu/trading`，`evolution/trials_ledger.jsonl` + `strategies/c*.json`，
cycle **3262~3267**，n=**261**，台账 `C-2026-09-30-07`。

| 项 | 实测 |
|---|---|
| 每轮候选结构数 | **45 / 42 / 52 / 45 / 39 / 39** ⇒ 均值 **43.7** |
| 族分布（结构） | combo **154** / rank **63** / consensus **45** ⇒ **58.8 / 24.0 / 17.2** |
| 族分布（试次） | combo 153 / rank 63 / consensus 45 ⇒ **58.6 / 24.1 / 17.2** |
| 偏斜产生于何处 | 261 条 `stage` 全为 `backtest`、`discarded=False`、`discard_reason=None` ⇒ **偏斜在生成侧，不是下游过滤** |
| 是否有重复膨胀 | 261 个 `key` 全互异 ⇒ **无** |
| 结构来源分解（c3266，39 = 21+12+6） | `D-001多因子中台合成` **21**（combo 6 / rank 9 / consensus 6）｜`因子组合亲本变异@` **12**（**combo 独占**）｜`插件轮换@` **6**（combo 3 / consensus 3） |

代码侧对应：`FAMILY_CYCLE`（`strategy.py:39`）的轮转赋值 `family = FAMILY_CYCLE[i % 3]`
（`strategy.py:1056`）**只存在于 `_synthesize_factor_combos`（`strategy.py:1019`）体内**；
`max_combos=8` 全仓**只有 `strategy.py:1953` 一处**按 8 调用。
另 3 处族赋值点（`:482`、`:1353` 插件轮换、`:1413`）与亲本变异（`:1126`）**均不参与该轮转**。

### 4. 实施面

改：`trading/DECISIONS.md` §53（加 §6 更正 + §3 就地警示）、新增本节 §55；
`agent/nodes/strategy.py` 的 `_synthesize_factor_combos` docstring **等行数替换**（1024-1032 九行换九行）
——它是 §53 那句假断言的代码侧孪生文本。

刻意不改：
① **不动族分配**。`factor_combo` 31% 的独占路径要拉平 ⇒ 得让 `_mutate_speciated_population`
参与族轮转，那是**独立立项 + 独立回归**（且会改变 D-091 实验的生成机制，**污染归因**）。
② **不动 DSR 校准**。`n_trials` 未变 ⇒ `expected_max_sr` 未变。**本条绝不构成下调门槛的依据**——
`expected_max_sr` 5.7213 是实测算出来的，不是"拟合出来的阈值"，动它即触犯 §1.2 第一条禁令。
③ **不动熔断记账**（§9 #28）。仍是独立项。

### 5. 判定边界（本条最要紧的部分：什么被推翻，什么没有）

**被推翻**的只有族预算的**分配比例**。⇒ §9 #28 原本挂着的修法「按族内胜率重排 3/3/2 预算」
**按错旋钮写的，无法执行**——那个旋钮不存在。该项**仍不修，但理由已换**：
从「等 ≥3 个完整轮次的族内胜率」改为「要动的是生成路径本身，是独立立项」。

**未被推翻，且不得被本条的任何后续解读动到**：
- `MULTIFACTOR_TEMPLATES` 三族真实存在、可记账、可分派；
- 「加族不加槽位」纪律**仍然成立**（它保护 `n_trials`，而 `n_trials` 确实没被动）；
- DSR 及格线 ≈ **5.72**；全局历史 max **4.741**；D-091 期 max **2.976** ⇒ **仍差 ≥2.75 个 Sharpe**。

⚠️ **本条不得被读成"分配拉平就能出 edge"**——**恰恰相反**：即使做到完美 37.5/37.5/25，
也**填不平** 2.75 个 Sharpe 的洞。分配是**公平性**问题，不是**产出**问题。
把两者混起来，正是本项目过去两轮栽的同一个坑。

⚠️ **同时撤回我自己在 D-092 footer 写的一句话**：「三族 max 全部低于 D-091 之前 p95 1.325」
——那是**拿 cycle 3262 单轮当结论**。6 轮下 combo **2.976**、rank **1.577** **都已超过** 1.327。
**但这仍不是 edge**：DSR 零假设用**全史 N=48878**（噪声期望 Φ⁻¹(1−1/N) ≈ **4.05**），
2.976 < 4.741 < 5.72 ⇒ `validated_count` **仍为 0**（cycle 3267）。**未测出 edge 就是未测出。**

### 6. 回滚方式

git checkout audit-2026-09-30-r9-tombstone-wording   # = a1abb62，D-092 收尾态
# 仅回滚本条（生产）
cd /home/ubuntu/trading && git checkout -- DECISIONS.md agent/nodes/strategy.py

回滚物料：`backups/d093_falsified_contract/`（改前 2 份 + `MANIFEST.sha1`），双端各一份。
**代码侧是纯 docstring 等行数替换 ⇒ 回滚零行为风险。**

### 7. 已知未闭合（本条**不**解决的）

① **族分配不对称本身**（combo 独占路径 31%）。要动就是动生成机制 ⇒ 独立立项。
② **那个 21 次的 `D-001多因子中台合成` 前缀超过 `max_combos=8`**（c3266 内）——它 21 > 8，
而全仓只有一处按 8 调。**要么还有第二处发同一前缀的调用点（未定位）**，
**要么 spec 文件聚合了不止一次调用的产出**。**未定位，不得下结论**，已记入台账反证搜索 (c) `[待验证]`。
③ **族间强弱仍不可比较**：n 结构性不等（154/63/45）**且** combo 有独占路径 ⇒ **双重混淆**。
④ **无机械锁**。本条加了回归断言吗？**没有**——加断言等于把「3/3/2」这个**已死的假值**重新钉进测试。
真正该钉的是「结构总数不得再被文档写成常数」——**本条未做**，独立立项。

---

## 56. D-094 — 多因子族熔断：**本条不修的理由被换掉**（旧理由的一半是错的）

> 日期 2026-09-30 ｜ 授权来源：验收方 §1.2 全权代理 ｜ 台账 `C-2026-09-30-08`
> 性质：**只改理由，不改决策**。§9 #28「本条仍不修」**不变**。

### 1. 触发

§9 #28 原写的不修理由是两句：「阈值 20 是为单信号模板设计的」+「在 D-091 实验中途打开会**污染归因**」。
复查第一句，站得住（单信号模板的阈值语义确实不适用于三族预算）。
复查第二句，**站不住**。

### 2. 实测依据（生产，一次性只读探针，跑完即删）

| 项 | 实测值 |
|---|---|
| `config.TEMPLATES` | `['rsi_reversion','orderflow_imbalance','iceberg_detection']` |
| `factor_combo.MULTIFACTOR_TEMPLATES` | `['factor_combo','factor_rank','factor_consensus']` |
| `banned_templates()` | `['rsi_reversion']` |
| 两者交集 | **∅**（完全不相交） |
| 末 4000 条试验的模板分布 | `factor_combo` 3859（**96.5%**）/ `factor_rank` 81 / `factor_consensus` 60 |
| 末 4000 条中单信号模板条数 | **0** |
| `template_rejection.json` | `rsi_reversion{count:107, last_cyc:527}`、`liquidity_grab{count:14, last_cyc:655}` |

### 3. 撤回的错误论据

原文「打开会污染 D-091 归因」**不成立**，理由是它把一道**当前对 100% 试验无效**的闸门当成了活跃变量：
`banned_templates()` 与实际生成集合交集为 **∅**，末 4000 条试验里单信号模板 **0 条**，
最后一次记账停在 cycle **527 / 655**（约 2740 轮前）。
⇒ **一道对 0% 试验起作用的闸门，不可能在事后改变已测出的族分布 58.8 / 24.0 / 17.2。**
「污染」需要「作用于被测对象」，这里没有。

**该错误的方向必须记清楚**：我当时是被"实验进行中不要动旋钮"这条通用直觉带着走的，
**没有先去量这个旋钮是否咬着被测对象**——而它根本没咬着。
这与 D-093「把 3/3/2 当成在生效的旋钮」是**同一个错误的第二个实例**。

### 4. 换上真正成立、且更强的反对理由

不修的结论不变，但理由换成**失效模式更严重**的一条：

- `agent/population.py:701` 的过滤是**按模板名从候选集里移除 spec**；
  ⚠️ **载体已由 §58（D-096）判死**：该行所在的 `purge_unhealthy_entries`（`:676`）**全仓 0 调用点** ⇒
  下面这条「无解冻路径」的论证描述的是一条**从不执行的路径**。
  **但反对理由因此更强而非更弱**：真正活着的停止点（`strategy.py:154 _normalize`）**根本没有解冻概念**，
  它读 `ceo_controls.is_paused`（`:170`，**可逆**：改 `ceo_controls.json` 即可解）
  与 `template_breaker.is_banned`（`:224`，**不可逆**）两个不同来源 ⇒
  要加熔断必须**先决定加在哪一个上**，而选错的后果是**无人值守停掉 96.5% 的试次**。
- 该路径**没有任何解冻入口**。**一手依据是模块自己的 docstring** —— `agent/template_breaker.py:10`：「解冻只能由人删 banned 条目或新批复（**系统可熔断，不可自解冻**）」。
  实测复核：全文件公开面只有 `banned_templates / is_banned / active_templates / rejections / record_rejection / seed_historical / digest`，
  **无 unban / unfreeze / restore / reset**；`banned` 只能由 `record_rejection` 写入 ⇒ 唯一「解冻」手段是**手改 `template_rejection.json`**。
  ⚠️ **此处曾误引 §9 #12**（"墓碑族无自动复活"）——`#12` 讲的是 `archived` 墓碑（`mark_stale_families_tombstoned`），
  与本条所述的 `banned_templates` 闸门是**两条独立机制**，混引等于把两条证据当一条。**已改正（D-095）。**
  ⚠️ **更早一层还有一处错引**：`template_breaker.py:10` 原文把这条约定标为「**D-018/D-019 语义**」，
  而实测 D-018 = 标的宇宙卫生、D-019/D-020 = 失效家族冻结，**两条都不含解冻语义** ⇒ 那是**一条悬空引用**，
  「不可自解冻」实为模块自身约定、**无上位裁定背书**。该行已由 D-095 改正。
- `TEMPLATE_REJECT_THRESHOLD = 20`（`template_breaker.py:145`）若作用到 `factor_combo`
  ——它占末 4000 条试验的 **96.5%**——则**一次误判即永久停掉整个研究引擎**；
- 而这台机器**无人值守**（`Restart=always` + 110 分钟自回收），误判发生时**没有人在回路里**。

⇒ 「多烧一点试次」与「引擎自毁」**不在一个量级**。选后者，**不修**。

**代价必须认**：三族**确实没有**机械熔断。D-091 之前**一族也没有**，
所以旧文「不对称是既有的」是错的（实测见 §2）——**不对称是被 D-091 放大的，不是历史遗留**。

### 5. 新增硬约束（D-091 之前不存在）

**多因子族不得沿用单信号模板的熔断语义。** 「一次 ban 永不解冻」是为**可人工复核的低产出模板集**
设计的；把它套到占 96.5% 试次的族上，等于**用熔断换停机**。

将来若独立立项修复，必须**同时**满足：
① 多因子族**单独阈值**（不得共用 20）；
② **按族计预算**（各族独立配额，不得跨族连坐）；
③ **自动解冻或降级**（须有恢复路径，不得只有 ban 方向）；
④ `deliver.py:430` 的可交付白名单判据**同步**。

⚠️ 缺任何一条都**不得上线**——这不是风格要求，是第 4 条失效模式的直接补丁。

### 6. 回滚方式

本条**只改文档**，无代码变更 ⇒ 回滚零行为风险。

```
# 本地
git checkout audit-2026-09-30-r11-breaker-inertness -- AGENTS.md trading/DECISIONS.md
# 生产
cd /home/ubuntu/trading && git checkout -- AGENTS.md DECISIONS.md
```

### 7. 已知未闭合（本条**不**解决的）

① **零回归网**。`trading/tests/` 对 `banned_templates` / `MULTIFACTOR_TEMPLATES` **无任何断言**
（门 ④ 实测）⇒ 「不修」这个决定目前**没有测试兜着**。加断言本身不难，
但**必须等第 5 节的 ①~④ 有方案后再加**，否则等于把「三族无熔断」这个**待修状态**钉成契约。
② **闸门自身有静默降级**：`population.py:702` 是 `except Exception: banned = set()`
⇒ 唯一那道机械闸门失效时**不报错**（铁律 10 同罪）。本条不修熔断，**这条也不修**，但缺陷**独立成立**。
③ `banned_templates()` 目前对生产**零产出**这个事实本身，**没有进任何观测口径**
（`stats.py` 不读它）——即"熔断系统存在"这件事**不可观测**。与 §9 #5b 同源。
④ 本条只覆盖**生成侧机械闸门**。D-092 已确认的 `structure_reject` 是**告警级**、
`archived` 的 34 处消费方**无一阻止生成**——那个缺口仍归 D-092，不在本条范围。

---

## 57. D-095 — 把 §56 的证据换成一手依据，并判死两处仍在生效的旧论据

**授权**：AGENTS §1.2（全权，0 询问）。**授权来源**：验收方 2026-09-30「你是负责人…唯一目的是产出」。

### 1. 触发：§56 本身留了一个洞

§56.4 为「不修」换上更强理由时，**新理由仍挂着一个引用**——`§9 #12`。落账后复查发现：

- `§9 #12` 讲的是 **`archived` 墓碑**（`mark_stale_families_tombstoned`）：告警级、34 处消费方全在报告面。
- 本条讲的是 **`banned_templates` 闸门**：机械级、`population.py:701` 在**生成侧**消费。
  ⚠️ **「在生成侧消费」已由 §58（D-096）判死**——该行所在函数从未被执行。
  本条的**对比仍然成立**（#12 讲 `archived` 告警级、34 处消费方全在报告面；
  本条讲的是机械级熔断集）⇒ **论点为真、载体为假**，与 §56.4 同一形态。
- ⇒ **两条独立机制，零交集**。**论点为真，引用为假。**

**这正是 D-071 的形态**（判据/说法与其所引依据不一致），只是这次长在**论证**上而不是 docstring 上。

### 2. 换对依据：一手证据是模块自己的 docstring

按「先查后推」，我没有停在 grep 负证据上。`agent/template_breaker.py:10` **逐字写着**：

> 解冻只能由人删 banned 条目或新批复（系统可熔断，不可自解冻）。

⇒ **一手依据是该模块自身的约定声明**，不是 §9 #12。实测复核（负证据，作为交叉验证而非主证据）：
全文件公开面只有 `banned_templates / is_banned / active_templates / rejections / record_rejection /
seed_historical / digest`，**无 `unban / unfreeze / restore / reset`**；`banned` 只能由 `record_rejection` 写入
⇒ 唯一「解冻」手段是**手改 `template_rejection.json`**。

### 3. 连带查出：`template_breaker.py:10` 那行自己的引用也是错的（D-071，第三层）

原文写作「（**D-018/D-019 语义**：系统可熔断，不可自解冻）」。实测全仓普查：

| 裁定 | 实际内容 | 是否含解冻语义 |
|---|---|---|
| D-018 | 标的宇宙卫生（`LUNAUSDT/FTTUSDT/PEPEUSDT` 不得回流，见 `config.py:533`） | **否** |
| D-019 / D-020 | 架构裁定 + 四个失效家族冻结（`config.py:713`、`deliver.py:418`） | **否** |

且 **`D-018` / `D-019` 在本宪法正文里根本不存在**（`DECISIONS.md` 全文 D 编号普查：这两个号缺号）。

⇒ **「不可自解冻」是模块自身的约定，没有任何上位裁定背书**；那行却挂着一个看似权威的裁定号。
**已改正**（`template_breaker.py:10` 单行同行数替换，行号/指纹不变）。
⚠️ 这条**不改变** §9 #28「不修」的决定——**没有上位背书反而是更强的反对理由**：
一条谁都能推翻的约定，套在占 96.5% 试次的族上更危险。

### 4. 判死：两处仍在生效的旧论据（§53 / §54）

§56 判死了「污染归因」这半句，但**宪法正文里那两处原文还在**，且仍以肯定句式写着：

| 位置 | 原文 | 处置 |
|---|---|---|
| `DECISIONS.md` §53（D-091） | 「在 D-091 实验中途打开它会**污染归因**（族预算被熔断悄悄改变）」 | 判死，换成 §56.4 的「无解冻路径」 |
| `DECISIONS.md` §54（D-092） | 「在 D-091 实验中途打开 = **污染归因**」+「须等累计 ≥3 个完整轮次的族内胜率后独立回归」 | 判死；该回归门**已作废**（3/3/2 从未生效，见 `C-2026-09-30-07`） |

⇒ **只改 AGENTS.md 而不改宪法，等于让宪法自己和自己打架。** 本条是补这个洞。

### 5. 验证

- 负证据**先自检**：grep「无 unban」这个判据在**两个已知答案**上跑过——`record_rejection`（有写入）命中、
  `mark_stale_families_tombstoned`（另一机制）不命中 ⇒ 判据能区分被测对象。
- 行数/指纹：所有替换**同行数**，`git diff --numstat` 纯小增量；`template_breaker.py:10` 指纹变化**是预期的**
  （该行内容被改），但 `template_breaker.py:134/135` 两个被台账锚定的指纹**必须不变** ⇒ 已核。
- 换行符：`template_breaker.py` / `DECISIONS.md` 保持 **crlf=0**（铁律 15）。

### 6. 回滚点

tag `audit-2026-09-30-r12-citation-truth` + 目录 `backups/d095_cite/`（含 `MANIFEST.sha1`）。
本条含**唯一的代码改动**（`agent/template_breaker.py` docstring 单行，**纯注释、零行为**）。

### 7. 已知未闭合（本条**不**解决的）

① `population.py:702` 的 `except Exception: banned = set()` 静默降级——**独立缺陷**，本条只引不修（§9 #28 ⑦）。
② 「不可自解冻」至今**无上位裁定**。本条只是把悬空引用删掉；**要不要把这条约定正式落宪，是一次独立裁定**，
本条**刻意不代做**——因为落宪就等于承认「多因子族也不可自动解冻」，而 D-092 已把正确修法定为
「多因子族**必须**有自动解冻/降级」⇒ 落宪会与那条硬约束冲突，必须一次单独裁。
③ 零回归网（§56.7 ①）仍未闭合。

---

## 58. D-096 — 熔断闸门的**载体是死的**：§54/§56.4/§57 指着的那个函数从未被执行

**授权**：AGENTS §1.2（全权，0 询问）。**授权来源**：验收方 2026-09-30「唯一目的是产出」。

### 1. 触发

§57 把三处引用改对了，**却没有人回头查那个被反复引用的函数到底跑不跑**。
D-092 / D-094 / D-095 / §9 #28 四轮讨论全部建立在同一句断言上：

> 「**唯一的机械生成侧停止**是 `agent/population.py:701` 的 `banned_templates()`」

四轮引用、一个载体、**零次执行验证**。

### 2. 生产一手普查（AST 级，2026-09-30）

判据先自检：`_normalize` 必须**命中**（真调用点），`purge_unhealthy_entries` 必须**不命中**（死代码）
⇒ 两者都命中或都不命中即判据失效、本节读数作废。

| 函数 | 定义 | 全仓调用点 | 判定 |
|---|---|---|---|
| `purge_unhealthy_entries` | `population.py:676` | **0** | **死代码** |
| `banned_templates` | `template_breaker.py:102` | 6（`notify.py:1232/1281`、`population.py:701`、`stats.py:74`、`template_breaker.py:111/117`） | 其中 `population.py:701` **在死函数体内** |
| `_normalize` | `nodes/strategy.py:154` | **7**（`:549/1117/1166/1354/1414/1919/1940`） | **活的生成侧漏斗** |
| `is_banned` | `template_breaker.py:110` | 3（`deliver.py:430/434`、**`strategy.py:224`**） | 活的 |
| `is_paused` | `ceo_controls.py:152` | 12 | 活的 |

判据自检：`purge_unhealthy_entries` 在 `population.py` 之外 **0**、`_normalize` **7** ⇒ **判据有效**。

**⇒ `population.py:701` 从未执行。§54 的「唯一的生成侧停止」是死的。**

### 3. 活着的漏斗长什么样（这才是 D-096 的正题）

`strategy.py:154 _normalize` 是**每一条生成路线**（7 个调用点）共用的机械闸门，按序：

| 行 | 判据 | 语义 | 失效模式 |
|---|---|---|---|
| `:168` | `template not in MULTIFACTOR_TEMPLATES` | 非多因子模板直接丢 | 沉默但**正确** |
| `:170` | `ceo_controls.is_paused(template)` | **按族**人工暂停 | **可逆**（改 `ceo_controls.json`） |
| `:189-192` | 周期白名单 | 丢非法周期 | 有 `log.warning` |
| `:219` | `factor_exists` | 因子不存在 | 沉默 |
| `:222` | `ceo_controls.is_paused(fname)` | 按因子暂停 | 可逆 |
| **`:224-229`** | **`is_banned(fname) → return None`** | 因子已被熔断 | **沉默、无日志** |

⚠️ **生产实测**：`banned_templates() = {'rsi_reversion'}`，而 `active_templates()` 报的两个「可用」模板
（`orderflow_imbalance` / `iceberg_detection`）**在末 4000 条试验里生成 0 次**。
⇒ **`:224` 在生产上是活的**：任何含 `rsi_reversion` 的 combo 被**静默丢弃且不留痕**。

⚠️ **已钉死的失效模式**：`ceo_controls.is_paused`（`:152-174`）是**精确或前缀**匹配
⇒ 像 `factor` 这样的短前缀会**同时暂停三个族**。该行为由 `test_d096_breaker_topology.py` 钉住。

### 4. 裁定

1. **§54 / §56.4 / §57 的载体断言就地判死**（见各节 `⚠️` 标注）。**D-092 的核心结论不变**：
   多因子族确实不在熔断集里；变的是「**当前不存在任何活的机械族级熔断**」，
   而**不是**「熔断在别处正常工作」。
2. **若将来给多因子族加熔断，接入点是 `_normalize:170`（`is_paused`）而不是 `population.py:701`**：
   - `is_paused` 已**按族**分键、**可逆**、有 `ceo_controls.json` 这条人可操作的出口；
   - `is_banned` 沿用单信号模板的**一次 ban 永不解冻**语义（§56.4），
     套在占末 4000 条试验 **96.5%** 的族上 ⇒ **无人值守下一次误判就永久停机**。
   ⇒ **两者不可混用**；先补 §56.7 ① 的回归网，再谈接哪个。
3. **本条只判死载体，不动行为**（`population.py` 在禁区且属独立立项，见 §9 #28）。

### 5. 验证

- **判据有效性自检**：must-pass（`_normalize` 7 命中）/ must-fail（`purge_unhealthy_entries` 0 命中）。
  这对检查曾在本项目**当场抓到我自己的错误**——第一版普查用字符串匹配，
  把 D-096 的**更正说明文本**里的 `purge_unhealthy_entries` 当成了调用点（假阳性）。
  ⇒ 改用 `ast.Call`，并加 `test_census_detector_itself_can_fail` 把这个失效模式钉住。
- 回归网：`trading/tests/test_d096_breaker_topology.py` **11 项**。
- 全量：**910 tests / 311.5s / OK**（skipped=12, xfail=1），exit 0。
  条数与基线对账：883（D-092 轮）+ 16（D-097）+ 11（本条）= **910**。

### 6. 回滚点

tag `audit-2026-09-30-r12-citation-truth` + `backups/d095_cite/`。
本条**零代码改动**（仅宪法文本 + 新测试）。

### 7. 已知未闭合

① `population.py:702` 的 `except Exception: banned = set()`——载体既已死，本条的修法优先级进一步下降，
但**死代码里的静默降级仍是静默降级**（铁律 10 同罪），独立立项。
② `_normalize:224` 的 `is_banned` **静默丢弃无日志**——本条测出但**未修**（`strategy.py` 有 9 个被台账锚定的行号，
改动须先核锚点；且 §9 #28 的族熔断立项尚未裁定接入点）。
③ 「不可自解冻」是否落宪，仍未裁定（§57.7 ②）。

---

## 59. D-097 — 候选池的 Sharpe 分布**是一条成本曲线，不是一条技能曲线**

**授权**：AGENTS §1.2（全权，0 询问）。**授权来源**：验收方 2026-09-30「唯一目的是产出」。

### 1. 触发

D-079 定了根因（`template` 种类 = 1 ⇒ 是参数搜索不是假设搜索），
D-091 把假设轴扩到 3 族，**6 轮实测仍然 `validated_count = 0`**。
按 §47 的路径继续推：**"找不到 edge" 到底是不是因为"没有 edge"？**
本条不问"怎么再找"，问 **"过去 1,900 轮到底在买什么"**。

### 2. 测什么

台账 `evolution/trials_ledger.jsonl` 记了每一条试验的 `sharpe` / `trades` / `years`。
把 `turnover = trades / years` 换算成年往返次数，乘往返成本 `FEE_BPS × 2`，就是**年资金成本**。
**在这之前，系统里没有任何一个字段能让人看出这件事**——台账只记 post-cost 的 Sharpe，
于是「搜索引擎在赚钱」和「搜索引擎在按 75%/年 的速度烧钱」在报表上**长得一模一样**。

### 3. 生产一手读数（2026-09-30）

⚠️ **两个口径必须分开引用，混用就是本项目已经犯过的「把一个读数当另一个读数」**：

| 口径 | 样本 | 用途 |
|---|---|---|
| **全量普查** | 49,886 条试验（`trials_ledger.jsonl` 全文件） | 描述整体 |
| **出厂函数读数** | **19,725 条**（`stats.cost_curve_digest()` 默认只读**台账尾部 2 万行**内的有效记录） | **代码实际会显示的** |

**出厂函数在生产真台账上的读数**（`by_turnover` 十分位，升序）：

| 换手（往返/年） | n | 均值 Sharpe | 正例率 | 年成本 |
|---|---|---|---|---|
| 0 ~ 267 | 1,972 | −0.115 | 38.0% | 6.60% |
| **267 ~ 336** | 1,972 | **+0.113** | **46.4%** | 9.71% | ← 峰值档
| 336 ~ 396 | 1,972 | +0.087 | 52.4% | 11.73% |
| 396 ~ 446 | 1,972 | −0.298 | 32.8% | 13.54% |
| 447 ~ 525 | 1,972 | −0.582 | 22.4% | 15.23% |
| 525 ~ 816 | 1,972 | −0.873 | 8.4% | 19.64% |
| 816 ~ 1,265 | 1,972 | **−0.752** | 24.2% | 32.85% | ← **一次相邻反转**
| 1,265 ~ 1,938 | 1,972 | −1.828 | 4.6% | 50.91% |
| 1,939 ~ 3,874 | 1,972 | −3.330 | 1.4% | 85.58% |
| 3,875 ~ 30,398 | 1,972 | **−11.309** | **0.0%** | 265.47% |
| 30,660 ~ 35,032 | 5 | −31.509 | 0.0% | **1071.24%** |

逐 tf：

| tf | n | 均值 | 最大 | 正例率 | 年成本 |
|---|---|---|---|---|---|
| 5m | 9,274 | −2.799 | **+3.356** | 36.4% | **74.92%** |
| 15m | 4,358 | −1.794 | +1.749 | 5.4% | 54.20% |
| 1h | 3,608 | −0.573 | +1.210 | 16.2% | 15.39% |
| 4h | 2,485 | −0.628 | +1.133 | 14.2% | 10.88% |

### 4. 三条结论（逐条标注类型）

**① 事实**：**最高换手档的 `max` 也是负的**（−0.331，正例率 **0.0%**，1,972 个样本）。
换手 3,875~30,398 往返/年这一档里**没有一个正 Sharpe**。
⇒ 那一档不是"没找到好的"，是**结构上不可能好**：年成本 265% 吃掉了任何信号。

**② 事实**：全量普查口径下，5m 的年资金成本 **78.65%**（2,458 往返/年 × 3.2 bps），
历史 top-20 **全部**落在 ≤503 笔 / ≤0.57 年的角落；记录保持者 4.741 是 **14 笔交易 / 0.11 年**。

**③ 事实**：1,900 轮搜索**什么都没买到**——正例率 32.9% → 22.0%，均值平在 −1.85。
⇒ **不是"找不到 alpha"，是"没有在控制换手"。**
**假设空间、族预算、38 标 universe、墓碑、熔断——没有任何一个旋钮碰过换手。**

⚠️ **诚实标注（`[推断 / 未验证]`）**：「成本归零后 5m 均值从 −2.96 升到 **+0.96**」。
成本拖累的 Sharpe 单位 = `年成本 / σ_annual`，而 **`σ_annual` 不在台账里**
⇒ 该结论对任何 `σ_annual > 26.5%` 成立，**未直接测量**。
实测的换手→Sharpe 曲线与年成本数字**不受此限制**。

⚠️ **不要把它说成"单调"**：`by_turnover` 在**换手轴**上有**一次相邻反转**（第 6→7 档）。
早先按**绝对成交笔数**分箱时是严格单调的，但 **成本 ∝ 换手（笔数/年），不 ∝ 笔数**
（`years` 逐条不同，中位数 1.62）⇒ 笔数轴不是成本轴。
**正确表述：强负相关 + 高换手端全部为负。**

### 5. 为什么 DSR 门不是杠杆（这一条否掉了最省事的修法）

| 口径 | 门槛 | 对比 |
|---|---|---|
| 全量 49,886 | 6.944 | 历史最好 4.741（**差 2.2**） |
| 去重后 28,050 | 6.767 | 同上 |
| N 砍到 10 | 3.77 | 仍差 1.0 |
| 活角（tf∈白名单 ∧ symbol∈CRYPTO）最好 | — | **3.380** |

⇒ 即便 N 砍 **49 倍**，门槛 7.37 → 6.05，**仍高出现在能拿到的最好成绩 3.380 以上**。
**继续调门禁是把 2.2 个 Sharpe 的缺口当成 0.05 的 p 值问题。**

### 6. 唯一的文献许可路径，与它为什么还关着

`N̂ = ρ̂ + (1 − ρ̂)·M`（Bailey–López de Prado，Eq. 9）是唯一能把 N 压到可承受量级的**文献许可**做法。
但它要求 **ρ 被实测**，而**台账不存收益率序列** ⇒ ρ 只能靠**重跑回测**才能测。
⇒ **这是下一步唯一值得立项的量化工作**，不是本条能顺手关掉的。

### 7. 落地（产出，不是报告）

| 文件 | 改动 | 类别 |
|---|---|---|
| `agent/trials_ledger.py` | `_cost_fields()` + `record_results` 落 `turnover_yr` / `cost_drag` 两列 | A |
| `agent/stats.py` | `cost_curve_digest()` / `cost_curve_summary()` / `explain_cost_curve()`，`collect()` 第 ⑥ 栏 | A |
| `agent/daily_report.py` | prompt **G 栏** + `_fallback_fact_sheet` 一行 + 段数 4→5 | A（禁区） |
| `tests/test_d097_cost_curve.py` | **16 项** | A |

**为什么口径只写在 `stats.py` 一处**：铁律 10。消费端只渲染，不自建判据。
**为什么摘要走 LLM prompt 与降级单两条路**：`daily_report` 用的是**显式白名单**而非整个 `collect()`；
只加 `collect()` 字段 ⇒ **算完没人读**＝§9 #5b「告警不进任何统计口径」重演。
`test_summary_reaches_both_human_paths` 把这两条路都钉住，并断言段数 `五段`（漏改就是自相矛盾）。

**两处踩坑，都写进测试而不是注释**：
① `cost_drag` 用**未舍入**的换手算，而 `turnover_yr` 落盘舍入到 3 位。
   差 ≤ 5e-4 × 3.2e-4 = **1.6e-7 < 6 位小数的半 ULP 5e-7** ⇒ **可证两列互相对账**。
   测试断言的**是这个界**，不是当前实现的写法；哪天把落盘精度从 3 位降到 0 位，**测试会红**。
② `n=19,725` 是**本窗口**数不是历史累计 N ⇒ 返回值显式带 `n_is_window_not_history`。
   不写明 = 读者会把 19,725 当 49,886，两次读数一比就得出「记录在丢」的错误结论。

### 8. 回滚点

tag `audit-2026-09-30-r12-citation-truth` + `backups/d095_cite/`。
`daily_report.py` 属 `FORBIDDEN_FILES` ⇒ 部署走 **部署 → `guard.grant()` → 提交 → 重启**（D-089）。

### 9. 已知未闭合

① **换手本身没有被任何环节度量或约束**——本条只让**看得见**，没有让**管得住**。
   真正的修法（生成侧换手预算 / 成本归零对照的正式门）**未立项**。
② 互试验收益相关性 ρ **未测**（台账无收益率）。
③ 1m 周期已退出，但其 **349 条**记录仍留在 DSR 池里，σ(1m)=36.66 **单独把池方差抬高 18%** ⇒ 应清除。
④ `var_trials` 的 σ 估计器是**未验证的取舍**（MAD vs 普通 sd：2.62 vs 6.46，同一份数据），
   而其真正的理由（隐式左尾排除）**既没写进代码也没被测试**。

---

## 60. D-098 — 知识条目 `params` 形状：**写入端从不强制铁律 7，且失败被静默吞掉**

> 裁定日 2026-09-30 ｜ 授权来源 验收方「全权自主」 ｜ 禁区 `nodes/learn.py` **不在** `FORBIDDEN_FILES`（实测），无需 `guard.grant()`
> 回滚点 生产 tag `d099-pre` / 数据备份 `/tmp/bak_d098_kparams/` ｜ 测试 +13

### 1. 现象（生产真机）

全量套件红测 `tests.test_knowledge.TestKnowledgeNode.test_all_137_entries_valid_json_and_dict`。
普查 `knowledge/entries/*.json`：**464 条**里 **4 条**（cycle c3271 写入）`params` 是**对象**而非**数组**，违反铁律 7。

### 2. 根因不是"LLM 不听话"，是**三个缺陷叠在一起**

| # | 缺陷 | 位置 | 性质 |
|---|---|---|---|
| a | 提示词把 `params` 与**同级**的 `markets: ["crypto"]` / `suitable_timeframes: [...]` 并列描述，后者**带了方括号**、前者没有 | `nodes/learn.py` prompt 行 | **语料级诱因**：同级字段给了正确样例，`params` 没给 ⇒ 模型输出 dict |
| b | 写入端**零校验**：`params` 原样进 `state` 并落盘 | `nodes/learn.py` | 违反铁律 7「必须是数组」 |
| c | `except Exception: pass` 把校验/解析失败**整类吞掉** | `nodes/learn.py` | 铁律 10 同罪（静默退化）——**正是它让这个缺陷在生产潜伏** |

**为什么 (a) 是可证的根因而不是推测**：`markets` 与 `suitable_timeframes` 的同级字段**确实带方括号**，
LLM 对它们的输出**正常带方括号**；唯独 `params` 不带 ⇒ 差别只能来自提示词里那处形状样例的缺失，
不能归给"模型随机性"。

### 3. ⚠️ 诚实定级：**latent，不是 live**

普查那 4 个条目的因子名在注册表里的命中情况：**`reg_hit=False`（4/4）**
⇒ `factor_combo` 里遍历 `entry["params"]` 的代码对它们**从未执行**。
⇒ **它没有造成过错误回测结果**。真正被修掉的是**写入端的三处缺陷**（a/b/c）与那条红测。

**这条定级必须留着**：若日后有人把 D-098 说成"修了一个正在污染实验数据的 bug"，那是夸大。

### 4. 修法（4 处，全在 A 类文件）

| 文件 | 改动 |
|---|---|
| `agent/nodes/learn.py` | ① prompt 给出 `params` 的**完整 JSON 数组样例** ② 新增 `normalize_entry_params(raw) -> (params, repaired, dropped)`：dict→`[dict]`（计入 repaired）；list 里的非 dict 元素丢弃（计入 dropped）；空/`[]`/None 合法且**不计数**；标量/垃圾→`[]` ③ 调用点接上三个计数器 ④ **digest 显式播报修复量**（铁律 10：不静默） |
| `agent/factor_combo.py` | 新增 `_inject_default_params(entry, f_params, name)`：先 `try` 拿注册表条目、**再**在独立步骤里规整形状；每一次丢弃/非法形状都 `log.warning`。原先包在一起的一个 `try` 拆成两步——**否则规整失败会连带把"拿不到注册表"一起静默** |
| `tests/test_d098_knowledge_params.py` | **13 项**（7 规整 / 4 注入 / 2 判据非空，后者含对判据自身必须失败的对照 + 活体普查打印） |

⚠️ **测试导入必须插两个 `sys.path`**（`agent` 与 `agent/nodes`）：
`nodes/__init__.py:2` 用的是 **Python 2 式隐式相对导入**（`from learn import run`），
只插 `agent` 则 `import nodes.learn` 直接 `ModuleNotFoundError: No module named 'learn'`。
（与仓库已有 13 个测试模块的写法一致。）

### 5. 数据修复

先证**无损**再改：4 条全部是"单参数字典"（键 `default/high/is_int/low/name`），
包装成 `[dict]` 后 `wrap_lossless=True, idem=True`（4/4），原始值不变。
`/tmp/bak_d098_kparams/` 存改前原件；改后自检「`params` 非 list 的条目数 = 0」。

### 6. 已知未闭合

① `normalize_entry_params` 遇到**双层** dict（`{"a": {"b": 1}}`）判为"单个参数对象"并包装
   ——这是**刻意**的：双层与单参数字典在形状上不可区分，误判成垃圾会丢数据。
   我第一版的断言恰恰在这里**写反了**（判它应被丢成 `[]`），是实现对、测试错，已改测试。
② 提示词改动对 LLM 输出形状的**实际改善率未测**（本条只保证**写入端不再接受异形**，不保证模型不再吐异形）。
   待观察：下一批 `learn` 写入的 `params` 里 `repaired>0` 的比例。

---

## 61. D-099 — 因子清单里「全库共 N 个」的 N **不是全库数**（D-071，且落在 LLM prompt 上）

> 裁定日 2026-09-30 ｜ 回滚点 生产 tag `d099-pre` + `/tmp/bak_d099_strategy.py` ｜ 测试 +4 ｜ **零禁区文件**

### 1. 现象

`tests.test_t3_factor_existence.py::test_digest_reflects_full_registry` 在**生产 3/3 稳定判红**：

```
AssertionError: '854' not found in '…（全库共 843 个真实注册因子；…）'
```

### 2. 先排除我自己的嫌疑（这一步是必要的，否则会把既有缺陷记成我的回归）

| 检查 | 读数 | 结论 |
|---|---|---|
| 单方法跑 / 整模块跑 | 同红 | 不是测试间污染 |
| 同进程内 `fresh=854 / cached=854` | 一致 | 不是 `_KNOWN_CACHE` 失效问题 |
| `strategy.factor_combo is test.factor_combo` | `True` | 不是两份模块 |
| 注册表 `registry.json` mtime | 2026-09-14，**16 天未变** | 静态文件，无并发写者 |
| `strategy.py` / 缓存机制改动 | **无** | 与 D-098 无关 |

⇒ **不是污染、不是 D-098 回归，是一个既有的真实缺陷。**

### 3. 根因：标签与实现相反（D-071）

`_factor_pool_digest()` 在**被封存区域过滤之后**取 `len(known)`，却把那 个数**标成「全库共」**。
生产实测四个数**精确闭合**：

| 量 | 值 |
|---|---|
| 注册表全库 `known_factor_names_cached()` | **854** |
| 封存区域数 `_burned_regions()` | 12 |
| 被封存隐去的**因子名** | **11** |
| **854 − 11** | **843** ← digest 实际打印的数 |
| docstring 自称"注册表实测有 **855** 个" | **第三个对不上的数**（陈旧） |

⇒ 「全库共 843」是**假的**；LLM 读到的是一句把自己视野说窄了的陈述。

### 4. 裁定：**测试是对的，标签是错的**

`test_digest_reflects_full_registry` 断言 `str(len(known_factor_names()))` 出现在 digest 里，
**它断言的正是真实注册表规模**。**判据侧没有错，实现侧的标签错。**
⇒ **不得改测试去迁就实现**（那正是 D-092 判死的做法：把"宣称了不存在的东西"改小到与现实相容，
而不是把现实补齐）。修法是**让两个数都报出来**：

```
（全库共 854 个真实注册因子，扣除已封存区域后本轮可用 843 个；以上为每类采样，…）
```

同时把 docstring 里写死的 855 去掉（会漂的数字不进注释，与 AGENTS.md §0 同原则）。
顺手删掉一行**注释写"保序"但实际是恒等变换**的语句：`known = list(known) + []`。

### 5. ⚠️ 这个缺陷**在本地镜像上结构性不可见**

本地 `_burned_regions()` 为空 ⇒ 旧口径的数**恰好等于**全库数 ⇒ **910 项本地全绿也照样判红不了**。
我第一版判据自检正是这么写的，**当场被自己的对照测打红**（`854 == 854`）。
⇒ 判据自检改为**注入一个确定存在的封存区**再跑同一判据（`tests/test_d099_registry_count.py`），
使分辨力**不依赖任何一端的运行态**。

> 教训与 D-095 同一族：**一条判据如果在"出问题的那台机器"之外恒绿，它的绿灯是无效证据。**
> 这次不是"阈值太松"，是**判据的输入分布两端不同**。

### 6. 落地

| 文件 | 改动 | 类别 |
|---|---|---|
| `agent/nodes/strategy.py` | ① docstring 去陈旧数字 ② 过滤前取 `n_registry_total` ③ digest 报"全库 + 本轮可用" ④ 删恒等语句 | A |
| `tests/test_d099_registry_count.py` | **4 项**：全库标签可对账 / 两数自洽（`可用 = 全库 − 封存`）/ **判据自检（注入封存区）** / 清单里每个名字仍真实在册 | A |

⚠️ **行数必须守恒**：本函数在 `:845` 之后插入 3 行、删 1 行、docstring 净 +1 又压回 −1
⇒ **全文行数保持 2040 不变**，否则 `:1019 / :1055 / :1056 / :1120 / :1126 / :1168 /
:1558 / :1572 / :1774 / :1776 / :1953` 十条台账锚点全部作废，而台账**只能追加不能改写**。
实测 `scripts/check_claims.py` = **✓ 无违规**。

### 7. 本轮同时闭合的 A 类镜像漂移

`agent/nodes/strategy.py` 此前 **local ≠ production**（`eedfa28e…` vs `ae0df4c2…`）：
本地带着 D-096 的注释更正（`population.py:701` 死代码的 3 行替换）而**从未部署**。
是本条的 diff 把它暴露出来的（否则它会一直漂到下一次全量核对）。
⇒ **任何"两次读数不一致"的异常，都应先问"是不是镜像漂了"，再问"是不是代码错了"。**

### 8. 验证

| 端 | 结果 |
|---|---|
| 本地全量 | `Ran 927 tests in 311.021s / OK (skipped=12, xfail=1)` ＝ 910 + 13(D-098) + 4(D-099)，**逐项对上** |
| 生产受影响 | `tests.test_d099_registry_count tests.test_t3_factor_existence` → `Ran 24 tests / OK`（**原 3/3 判红已闭**） |
| 生产字节 | `strategy.py` `8a2aaa3b…`、`test_d099_registry_count.py` `91bdb504…`，与本地 `Get-FileHash` **逐字节相同** |
| 生产 prompt 文本 | 实际打印「全库共 854 … 本轮可用 843 …」，`LABEL TRUTHFUL=True / LEDGER AGREES=True` |
| 台账 | `check_claims.py` **✓ 无违规**（锚点未动） |
| 提交 | 生产 `0f3321b`；`git diff HEAD --name-only -- agent tests scripts DECISIONS.md CODEMAP.md` **空** |

### 9. 回滚点

`git tag d099-pre`（生产）+ `/tmp/bak_d099_strategy.py`（改前字节 `ae0df4c2…`）。
回滚：`cd /home/ubuntu/trading && git checkout d099-pre -- agent/nodes/strategy.py`（连带删新测试文件）。

### 10. 已知未闭合

① D-099 让**标签**变真了，但它顺带暴露一件没被处理的事：
   **12 个封存区域仍在物理移除 11 个因子**（D-062 用户令），而那条"锁定集近邻复验已达上限"的判据
   **是否真的复验过**、上限由谁定、为何是 12——本条**未查**。这是 §9 #12 墓碑机制的近亲。
② 封存移除发生在**提示词组装期**，而 `_normalize()` 的硬门在**生成之后**——
   两处口径是否一致（一个按 `split("@")[0]` 前缀匹配，一个按别的键）**未核**。





## 62. D-101 — 「跑赢买入持有」的基准：引擎**早就算了**，丢在落盘那一行

> 裁定日 2026-09-30 ｜ 生产 `e8e98fb` ｜ 回滚点 生产 tag `pre-d101-passive-baseline` + `/home/ubuntu/backups/d101_20261001/`
> 配套台账 C-2026-09-30-32 ｜ **禁区文件 1 个**：`agent/daily_report.py`（经 `guard.grant('daily_report.py','operator',…,'D-101')` 逐项授权）
> 业务上行 **0**

### 1. 现象

`stats.passive_baseline_digest()` 在生产上恒为 `available=False / n=0 / n_with_baseline=0 / coverage_pct=0.0`，
原因栏写着「台账里没有任何一条带 `excess_sharpe`」——即**引擎跑了五万多次试次，一次都没留下被动基准**。

### 2. 根因：缺口在落盘，不在计算

`backtest_lib.py:2088-2090` 对**每一条**试次都算出同窗口的 `bh_sharpe` 与 `excess_sharpe = sharpe - bh_sharpe`；
`:2065` 的注释自称这就是「搜索面唯一合法的『跑赢买入持有』对照」。
而 `trials_ledger.record_results` **只落 `sharpe`**，把这两列**整列丢弃** ⇒ 生产 54,254 行**零条**带 `excess_sharpe`。

**⇒「有没有被动基准」这个问题的答案一直是：代码里有，数据里没有。** 此前把它当成「引擎没有基准」是错的方向。

### 3. 裁定

1. **规范口径 = `full` 窗口那一对**（`excess_sharpe` / `bh_sharpe`）。理由：台账已落盘的 `sharpe` 本身是
   **full 窗口** Sharpe，故 `excess_sharpe` 与既有列 **1:1 同窗口**，不引入第二个窗口口径。
2. **IS 窗口的 `is_excess_sharpe`（`backtest_lib.py:2065-2068`）不予落盘、不作引用**，维持「算了不用」。
   理由：落盘它会与 `sharpe` 构成**两个并存的超额口径**，而本项目已因「多套口径混引」吃过亏
   （C-2026-09-30-31 那组手算买入持有即属此类，且其构造与引擎不同 ⇒ 已被判为一次性审计观察）。
3. **覆盖率必须与结论一起读**：该列自本日起才补记，`coverage_pct` **从 0 起步**。
   **空读数永远不得读成「跑赢」**——它是「**没记**」，不是「测了没赢」。
4. **不得为提高覆盖率而回填或伪造该列。**

### 4. 验证

生产实测：修前 `has_excess_sharpe=0`（54,254 行**全量**扫描，非尾窗）；修后 digest 仍为 `coverage_pct=0.0`
——**这是正确结果**，因为新列要等新轮次落列才会有值。

### 5. 回滚点

`git checkout pre-d101-passive-baseline -- agent/trials_ledger.py`（连带 `agent/stats.py` 与日报接入）。

### 6. 已知未闭合

① 该列转可读**依赖新轮次落列**，在此之前日报第五栏恒为「没记」——这是**已知且正确**的状态，不是缺陷。
② `is_excess_sharpe` 的「算了不用」**未复核**：若将来要用，须先回答它与 `excess_sharpe` 谁作准。


## 63. D-102 — `explain_*` 对可读数据谎报「不可读」（D-071，且当时正在生产上跑）

> 裁定日 2026-09-30 ｜ 生产 `5930ef9` ｜ 回滚点 生产 tag `pre-d102-explain-lying` + `/home/ubuntu/backups/d102_20260930/`
> 配套台账 C-2026-09-30-32 / C-2026-09-30-33 ｜ **零禁区文件**（`agent/stats.py` 与 `tests/` 均不在禁区内）｜ 业务上行 **0**

### 1. 现象

`collect()` 同时下发两栏：`cost_curve_summary`（真实分箱数字）与 `cost_curve_note`。
生产实测同一屏上**摘要给出真实分箱，注释却说「不可读 … 空读数是没测到」**——**一份简报自我否定**，
而这段文本**同时喂给人和 LLM**。

### 2. 根因（两处，同一类）

1. `explain_cost_curve()` 是**无参且无条件**的：它**从不读**传入的 digest，恒返回「不可读」；
   而 `collect()` **无条件下发**它。
2. `explain_passive_baseline()` 写作 `(d or {}).get("unavailable_reason") or "原因未给出"`——
   **`d=None` 时不去取 digest**，解释函数解释不出原因，等于没解释。**这一处是 D-101 当天我自己新写的**。

### 3. 裁定

1. **`explain_*` 必须按 `d["available"]` 分支**，且两个方向都要有话说：
   可读 ⇒ 说清**可读到什么程度**（`n` 只是台账尾窗、不是全史）；不可读 ⇒ 给出 digest 里的**真实**
   `unavailable_reason`，不硬编码可能为假的理由。
2. **`d is None` 时必须现取 digest**，不得在参数缺失时**猜测**状态。
3. **「保守」不是免责**：注释与自己同一份简报里的真实数字冲突时，它就是错的——
   保守只适用于**没有**相反证据的情形。
4. **`collect()` 须把已算好的 digest 传下去**，不得让消费端二次读台账。
5. **可读分支不得给阈值判决**（§1.2：不许把「没测到」报成「测了不合格」，反向同理）。

### 4. 验证

生产复验：`cost_curve_note` 已改口为「**可读**（样本 n=19,256）」并声明 n 只是尾窗；
同屏 `passive_baseline_note` 因覆盖率确为 0 **仍诚实报「没记」**。
本地全量 `Ran 962 tests / OK`；生产受影响 `Ran 54 tests / OK`（Python 3.14）。

### 5. 回滚点

`git checkout pre-d102-explain-lying -- agent/stats.py`（连带两个测试文件）。

### 6. 已知未闭合

① **锚点漂移无合法修复路径**（本轮新发现，台账 C-2026-09-30-33）：本条使 `agent/stats.py` 行数 +204、
`agent/daily_report.py` +9，导致 `C-2026-09-30-11` / `C-2026-09-30-17` 的 6 个 `path:line` 锚点漂移，
`check_claims.py` 由 **exit 0 转 exit 1**。已复核：**5/6 处新锚点指纹与旧锚点逐位相同**（纯位移，证据未失效），
唯一真变的是本条改签名的那一处。**未采用**两条捷径：改旧条目正文会**破哈希链**，
标「已修正」是 `check_claims.py:8` 自陈的**静默豁免口**且在此**本身就是假的**。⇒ 单独立项，不在本条捆绑。
---

## 64. D-103（2026-09-30）— 熔断器普查判死 §9 #28 的头条句 + 三处静默降级修复

**授权来源**：§1.2 全权（2026-09-28 验收方令）。**改动文件**：`agent/population.py`（禁区，经
`guard.grant()`）、`agent/template_breaker.py`、`agent/stats.py`、`tests/test_d103_*.py`（3 个新文件）。

### 1. 裁定一：§9 #28「**唯一的**机械生成侧停止是 `population.py:701`」**判死**

生产 AST 普查（19,954 个 `Call` 节点、0 解析失败，遍历 `agent/` + `scripts/`）：

| 函数 | 调用点数 | 调用方 |
|---|---|---|
| `banned_templates` | 6 | `template_breaker.py:117`、`:111`（内部）、**`population.py:701`（位于死函数内）**、`notify.py:1232`、`notify.py:1281`、`stats.py:74` |
| `is_banned` | 3 | `deliver.py:430`、`:434`、**`strategy.py:224`（活的生成侧）** |
| `active_templates` | 2 | `strategy.py:1783`、`:1601` —— **两处都只拼提示词文本** |
| `record_rejection` | 1 | `nodes/evolve_gate.py:150` —— **`banned` 唯一活的写入方** |
| `seed_historical` | **0** | `banned` 第二个（死的）写入方 |
| `_synthesize_factor_combos` | **1** | `nodes/strategy.py:1953` |
| `purge_unhealthy_entries` | **0** | **死，确认** |

⇒ 承重结论：`banned` 只能由 `record_rejection` 写入，而它对任何 `tpl not in config.TEMPLATES`
**直接 `return False, None, 0`**；生成集合 `{factor_combo, factor_rank, factor_consensus}` 与
被跟踪集**交集为空**（生产实测 `banned_templates() = {'rsi_reversion'}`，
`config.TEMPLATES = ['rsi_reversion','orderflow_imbalance','iceberg_detection']`）
⇒ **当前不存在任何活的机械族级熔断**。D-096 的结论**不变且更强**。

⚠️ **附带一处易被误用的证据**：`set(known_factor_names) ∩ set(banned) = {'rsi_reversion'}` ——
854 个注册因子里**只有 1 个**能触发 `strategy.py:224`。那是**命名空间错配的反走私护栏**，
**不是**族级停止，**不得**引作「模板闸门是活的」的证据。
`record_rejection({'template':'factor_combo'})` 实测返回 `(False, None, 0)`。

### 2. 裁定二：`population.py:702` 静默降级 → **fail-closed**

原 `except Exception: / banned = set()` 会让熔断集读不出来时**生成面完全放宽**（最危险方向）。
现按 `template_breaker.py:106` 自己的损坏分支同款处理（**fail-closed，绝不 fail-open**）：
`banned = set(TEMPLATES)`，并 `logging.warning` 留痕。**行数守恒 797**，
D-006 之外的三处台账行锚 `591#bac542f1` / `676#424518cc` / `701#826e7822` 逐字节复验未变。

### 3. 裁定三：C-07「第二个 `_synthesize_factor_combos` 调用方」**证伪**

全仓仅 `:1953` 一处调用。其余 4 处匹配是 `:1019` 的 `def` 本身 + `:472`/`:939`/`:1003` 的
docstring/注释引用。**真正通向 `factor_combo` 的第二条路径**是 `_mutate_speciated_population`
（`strategy.py:1126`，按亲本自身 template 产出、**不参与族轮转**，占 c3266 的 12/39 = 31%）。

### 4. 裁定四：§9 #28 的「`trading/tests/` 零断言 ⇒ 没有回归网」**证伪**

`test_d096_breaker_topology.py` **已含 6 条真实行为断言**（`:150`/`:160`/`:167`/`:174`/`:206`/`:227`）。
按符号名 grep 得 0，是因为被断言的是**行为**不是符号 —— **与 D-099 #33 同一个陷阱**。
真正无网兜着的承重前提是 `template_breaker.py:10`「系统可熔断，不可自解冻」这条**无上位裁定背书**的
模块约定；新文件 `test_d103_breaker_decision_invariants.py`（**10 项**）守的正是它。
**判据已做反向注入验证**：注入 `unfreeze()` + 第三个 `banned` 写入方 ⇒ `FAILED (failures=2)`，
文件已按 sha1 逐字节复原。

### 5. 裁定五：`template_breaker.py:128` docstring 与实现矛盾（D-071 第七处）

docstring 承诺未达阈时返回 `None`，而 `:175` 是 `tpl` **无条件回填**。**判据在 `:134-135`**：
非内置名在 `_read()`/`_write()` **之前**就 `return False, None, 0` ⇒ 族名**零磁盘改动**
（本会话已实测复核）。⇒ 属**判据与呈现不一致**，就地改正、行数守恒 241、
双锚 `102#65bf3d7f` / `111#2046024d` 未变。

**顺带更正一条会误导人的裁定**：`seed_historical`（`:178`，0 调用点）是 `banned` 的**第二个写入方**
（AST 普查确认写入方集合恰为 `("record_rejection", "seed_historical")`）。我第一版测试断言
「写入方**恰好一个**」——**前提错了，不是代码错了**。已改写为守真正成立的安全性质
「**每一个**写入方都受命名空间约束」；注入第三个写入方时该判据转红。
⚠️ **该函数有一处潜伏缺陷**（`:213` 引用只在 `record_rejection:152` 局部 import 的 `D_EVOLUTION`
⇒ 若复活会 `NameError` 被 `:221 except: pass` 吞掉），但**熔断本身仍在 `:224` 落地**，故不修。

### 6. 裁定六：§9 #5b「告警不进任何统计口径」的前提**过期**

原文暗示失败**没有计数器**。**实际一直有**：`llm.py:50 _stats` / `ocexec.py:26 _oc_stats` /
`ocserver.py:28 _stats`，且 `llm.py:1040 stats()` 是**公开聚合适配器**。缺的只是**没人播报**。
⇒ 修法是**接线**，不是加计数器。已加 `stats.llm_health_digest()` / `llm_health_summary()` /
`explain_llm_health()`（**只委托、不自建判据**，铁律 10），测试 `test_d103_llm_health_digest.py`（**14 项**）。

**三个承重不变量**：
① **形状**——`llm.stats()` 的 llm 自身 counters 在**顶层**（`s = dict(_stats)`），只有
ocserver/ocexec 是子 dict。我第一版按「三层同级子 dict」写，**被自己的判据当场打红**
（llm 层恒缺且被误报成「退化」）⇒ 判据的形状必须从**被测对象真实返回**推（§1.1 ④）。
② **方向**——缺层对失败率是 **fail-open**（分子分母同时变小 ⇒ 偏低）⇒ 必须显式报 `degraded_tiers`。
③ **窗口**——计数是**进程内**的，服务自回收（§9 #3，>110 分钟）会**归零** ⇒ 不写明就会把
「重启」读成「失败率下降」。

**判据已做反向注入验证**：把 ① 的形状改回错误写法 ⇒ `FAILED (failures=5, errors=2)`，
文件已按 sha1 逐字节复原（`6F7454983B322DA8`）。

### 7. 裁定七：§9 #29 开的药方 `NO_PROXY=*` **对本系统是错的**

实测源 `tests/_gate15_guard.py:211-231`：`:222` 对**非回环一律 `RuntimeError`**（fail-closed 已就位），
`:231` 回环**直通真 socket**。⇒ 那 ~281 次 connect **全部是回环**
（`127.0.0.1:7897` 本机代理 / `127.0.0.1:8752` notify-bridge），
**波动源是「本机这两个服务在不在听」，不是外网**。
⚠️ **`NO_PROXY=*` 会让请求绕过本机代理直连真实 API 主机** —— 把一次回环调用变成**真实外网调用**，
再被 `:222` 拦下。**§9 #29 的处方必须换掉**，正确方向是**让环境里的代理配置对测试进程不可见**
（在进程内清空 `HTTP_PROXY`/`HTTPS_PROXY` 等，而非设 `NO_PROXY`）。**本条未实施 ⇒ 见 §6 未闭合 ①。**

### 8. 回滚点

`git checkout pre-d103-breaker-census -- agent/population.py agent/template_breaker.py agent/stats.py`

### 9. 已知未闭合

① **§9 #29 未实施**：上文第 7 条已证伪其原处方，但**替换隔离尚未做** ⇒ 套件时长**仍不确定**。
② **DSR 门禁可达性只完成 2/3 条腿**：论文腿已用一手源交叉验证（MinervaScore，见下条），
**开源仓库腿未做**；且「本域做得好者 OOS Sharpe ≈ 2.4」这个锚**两次 arXiv 检索均返回 0 条，未找到**。
③ **多因子族机械熔断仍不存在**（§9 #28 本体，**本条刻意不修**），理由与代价见 §9 #28。

---

## 65. D-104（2026-09-30）— DSR 门禁可达性裁定：**在本域不可达，且它把核心假设变成不可证伪**

**授权**：§1.2（2026-09-28 起全权）。**触发**：D-103 未闭合 ②（"DSR 可达性只完成 2/3 条腿"）。
**风险标注**：本条**不执行**任何门禁语义改动（未闭合 ①）；本条**不得**被读成"引擎有 edge"（§6 末）。

### 1. 先改正三个我们自己写错的数（D-071，长在自己身上）

| 原写的 | 实测（2026-09-30，生产实况） | 判死理由 |
|---|---|---|
| 门槛 `observed_sharpe ≥ ≈7.0` | **不是一个数，是一条带：6.36 ~ 7.73** | 门槛由 `z=(SR−SR0)/se_sr` 反解，而 `se_sr` **随候选自己的 `t_samples`(=years×365.25) 与 skew/kurt 变** ⇒ 不存在单一门槛 |
| `expected_max_sr = 5.7213` / `5.5259` | **5.4611** | N 与 `var_trials` 随台账增长而变，是**快照不是常数**；5.7213 是 2026-09-29 那一次的读数 |
| 差距「2.15」/「2.3~3.6 个 Sharpe」 | **4.27 ~ 5.27**，最好的一格 **4.353** | 差距必须拿**该格自己的门槛**减，不能拿 `expected_max_sr` 减 |

⚠️ §9 #1 与 §9 #30 里的「≈7.0」「5.7213」「差 2.15 / 2.3~3.6」**据此作废**，改用本节两张表。

### 2. 逐格实测（生产实况 `n_trials=54839`、`var_trials=1.64468`、`var_source=ledger_robust_mad`）

| tf | years | t_days | 门槛(skew0/kurt3) | 活角最好 Sharpe | 差 |
|---|---|---|---|---|---|
| 5m | 0.57 | 208 | **7.733** | **3.380** | **4.353** |
| 15m | 1.62 | 591 | 6.795 | 1.749 | 5.046 |
| 1h | 3.25 | 1187 | 6.399 | 1.513 | 4.886 |
| 4h | 3.25 | 1187 | 6.399 | 1.133 | 5.266 |

**承重结论**：**门槛最高的那一格（5m，7.733）恰好就是最好成绩所在的那一格**（3.380 全部来自 5m）
⇒ 真实差距不是"平均差 4.35"，而是**最好的一格也差 4.353**。

### 3. N 不是杠杆（这一步把"调参"这条路堵死）

同一格（5m，`t_samples=208`），N 每砍 10 倍：

| N | 54839 | 5483 | 548 | 10 |
|---|---|---|---|---|
| `expected_max_sr` | 5.4611 | 4.7593 | 3.9499 | 2.0193 |
| 门槛 | **7.733** | 7.016 | 6.191 | **4.230** |

**N 砍 5484 倍只换来 3.503 个 Sharpe 的松动**，而缺口是 **4.353**
⇒ 即使把 N 砍到 10，仍差 **0.85**。⇒ "少试几次就能过门"这条路**在数学上已经封死**——
不是"代价太高"，是**杠杆本身不够长**。

### 4. 门禁是棘轮（ratchet）—— 这才是本条的裁定

> ⚠️⚠️ **本节 §4 的两处量化表述已于 2026-09-30 按生产实测撤回（宪法 §74 D-108 ①）**：
> ① `d(bar)/dN > 0 恒成立` **只在 `var_trials` 固定时成立**；真机跑的是
> `bar = f(n_trials, var_trials)`，而 `var` 项在**更大 4312 倍的幅度上反向移动**。
> 实测斜率 **+0.005~0.007 Sharpe / 1000 次试次（≈ +0.00018 / 轮）**，
> 对 `var` 换算的 **+21.56 个 Sharpe**；且 7 天内 N 涨 **+195.9%** 而 `E[maxSR]` **跌 6.57%**。
> ② 「越努力搜索，越不可能通过自己的准入门」**撤回为机制说法**——它命名的是次要项。
> **⚠️ 本节 §5「三条腿」与 §8 根因裁定（参数搜索不是假设搜索）不受影响、继续有效**；
> 「门禁不可达」的结论**不依赖**棘轮。**本节原文保留在下方，作为被推翻的表述留证**（勿据其引用量级）。

`n_trials` 取**台账全史累计**，而 `expected_max_sr` 对 N **单调递增** ⇒
**引擎每跑一次试次，就把自己的准入门槛抬高一点**；`d(bar)/dN > 0` 恒成立。

⇒ 引擎当前的行为是：**越努力搜索，越不可能通过自己的准入门**。
⇒ 而唯一能抬高观测 Sharpe 的手段是**在同一个总体里反复搜索**（参数搜索），
那恰好是 DSR **存在的目的就是惩罚**的东西。
⇒ 于是**这道门把"我们有没有 edge"变成了不可证伪命题**：能过门的那一天，多半已经过拟合到
DSR 自己都测不出 edge；而诚实的候选永远过不了。
⇒ **`validated_count=0` 因此不携带任何关于 edge 的信息**——它是门禁结构的恒等输出，不是测量结果。
（D-071 的又一例：**判据与它要回答的问题脱钩**。）

### 5. 三条腿的交叉验证

| 腿 | 来源 | 结论 |
|---|---|---|
| 论文（一手） | [arXiv 2608.23808v2](https://arxiv.org/abs/2608.23808)《Equity Strategy Backtesting: Luck or Edge?》——预注册检验，在**未见真机**上 `ρ_s=0.013`、单侧置换 `p=0.40`；AUROC 0.989 **只在已知真值的合成市场**成立 | 作者自陈：*"is intended to rank statistical support, **not to estimate the probability of future profit**"* ⇒ **不能当 edge 代理** |
| 开源（**本轮补上**） | [`quantskills/skill-backtest-overfit`](https://github.com/quantskills/skill-backtest-overfit)（GPL-3.0，独立实现 DSR + PBO + MinTRL）。其自带 demo：N=200，**纯噪声最好 SR 1.65 → DSR 0.63 FAIL**；**注入真 edge SR 2.58 → DSR 0.98 PASS** | 一个独立实现认为"真 edge"在 **SR≈2.6** 就够 ⇒ **约为我们门槛的 1/3** |
| 本域实况 | §2 / §3 | 最好 3.380，门槛 6.40~7.73，**缺口 4.27~5.27** |

⚠️ **开源腿有一条不能丢的限制**（否则就是拿两套不同口径硬比）：该实现的**零假设宽度 σ 未公布**，
而门槛 ∝ σ·E[max_N] ⇒ **它的绝对 Sharpe 不能搬到我们这里**；能搬的只有**形状**——
**门槛是试次总体的性质，不是策略的性质**。这与 §2 同源（σ 逐周期差 10.6 倍，§9 #24）。

⚠️ **本轮顺带证伪了一个陷阱**：`pip install dsr` **不是** Deflated Sharpe Ratio——
PyPI 上的 `dsr` 1.0.4 是 Charles Xu 的数据结构 `__repr__` 玩具（`from dsr import BinaryTreeNode`）；
`github.com/baobach/DSR` 返回 404。**照直觉走这条路会拿到错的实现，不得引用。**

### 6. 裁定（可执行）

| # | 动作 | 理由 |
|---|---|---|
| 1 | **不降门槛** | §1.2 禁"拿拟合阈值当门禁"；且缺口 4.353 是唯一可用杠杆松动量（3.503）的 **1.24 倍** ⇒ 降门槛是**编一个数**，不是修因 |
| 2 | **不灌 N、不压 `var_trials`** | 这两个量被门禁**直接奖励** ⇒ 任何"为了让门变绿而动它们"的动作都是朝判据退化方向走 |
| 3 | **把 DSR 从"硬门禁 5"降级为"上报统计"**，并写死恢复为门禁的准入条件 | 依据 §4（使核心假设不可证伪）+ §5 论文腿（其作者自陈不能当 edge 代理）。**这不是"放宽质量"**：它从未放过任何一个候选，移除它也放不过任何一个 |
| 4 | **阻塞点不变** | 缺口在**参数搜索不是假设搜索**（`template` 种类、41 格、每格约 1054 组参数）。去掉门禁**不创造 edge**，只让一个测不出 edge 的指标不再永远报 0 |

⚠️ **不得被读成**"门禁错了 ⇒ 引擎有 edge"。**恰好相反**：按现有实测
（最大 z=2.7276 vs iid 期望最大 4.1215；活角最好 3.380），
**此刻放行的候选与纯噪声不可区分**。降级门禁只解决"永远报 0"这个**测量缺陷**，
**不解决"有没有 edge"**——后者仍未闭合。

### 7. 回滚点

本条**未改任何代码** ⇒ 无需回滚。

### 8. 已知未闭合

① **降级动作本身未执行**——改 `evolve_gate.py`（`FORBIDDEN`）的门禁语义 = **门禁基线迁移**，
须走 `guard.grant()` + 独立回归；本轮只出裁定。
② **恢复为准入的准入条件只有散文、没有可执行判据** ⇒ §6 第 3 条不可自动化。
③ **「本域做得好者 OOS Sharpe ≈ 2.4」这个锚仍未找到**（两次 arXiv 检索 `totalResults=0`）⇒ §5 论文腿缺一个本域标尺。
④ **Bailey–López de Prado 2014 原文未读**（不在 arXiv；SSRN 有 CAPTCHA）⇒ 本条引用的公式来自**库内实现**
`backtest_lib.py:675-724`，其 docstring 自称引自该文；**该实现与原文是否一致，未验证**。
已做的自检只到内部一致性：闭式 `E[maxSR]` 对 σ=1.0/1.3002/6.2971 各 200 次 N=52,826 模拟，
闭式与模拟差 −0.02 个模拟标准误（`mad*1.4826` 在 n=20000、σ=1 正态下给 1.0059）。
⑤ `evolve_gate.py:491` 的 `t_days` 取自**未经独立验证的 `years`**，而本条已证明 `t_samples` **直接决定门槛**
（208→7.733，1187→6.399，**差 1.33 个 Sharpe**）⇒ 该字段的误差**直接搬运到门槛上**，
比它现在的地位重要得多。

---

## 66. D-105（2026-09-30）— 两个诊断工具的「假绿灯」：普查到 0 个 handler 报 0%，被拦下的外发永远没有调用栈

**授权**：§1.2。**触发**：§9 #6（普查工具）与 §9 #29（外发归因）本轮实测各自踩中同一种失效。
**风险标注**：本条只改**诊断工具与其测试守卫**，不动任何门禁、判据或生成逻辑。

### 1. 裁定（一句话）

**一条检测器的绿灯，只有在「它确实测到了东西」时才是证据。**
§1.1 第 ③ 关只要求**被测对象**的数据有效性；本条把它推广到**检测器自身**。

### 2. `tools/audit_silent_degradation.py` 的三个缺陷

| # | 缺陷 | 实测证据 | 修法 |
|---|---|---|---|
| A | 取「`except` 行起**固定 14 行**」当处理器体 ⇒ 短处理器（`except: pass` 只有 1 行）**继承后面 13 行无关代码**的 log/来源标记 | 逐条比对 **51 条判定**与真实处理器体不符。例：`llm.py:387` `except LLMError: raise`（**重抛**）被误判 `has_log=True`；`daily_report.py:192` 确实 `log.warning` 但 `mentions_source` 是从下方继承的 | 用 handler 真实跨度（`end_lineno`） |
| B | **普查到 0 个 except 块时打印 `0 / 0 (0%)` 并照样打出结论横幅** ⇒ 一次路径没对上的调用会读成「全仓干净」 | 把脚本放到 `trading/`（而非 `trading/tools/`）运行**当场复现** `共 0 个 except 块` + `0%` | 0 行 ⇒ `stderr` FATAL + **exit 2**；`agent/` 不存在 ⇒ exit 2 |
| C | 解析失败**静默 `continue`** ⇒ 文件从普查里消失且报告只字不提 | 读码 | 记账并在报告里列名 |

**⚠️ 必须连同修一起说的诚实更正**：缺陷 A 修完，**聚合数几乎没动**
（`389/464 → 389/468`、`382/464 → 382/468`）⇒ **它没有抬高 §9 #6 的头条数字**。
我此前「普查工具已修好」的说法过头了——修的是**逐条判定的正确性**（51 条），不是那个 82%。
**缺陷 B 才是实质的**：它让一个**什么都没普查的**运行输出绿灯。

**验证**：3 个**已知答案**对照全过（正常 468 / exit 0；有 `.py` 但 0 个 except ⇒ FATAL exit 2；
`agent/` 缺失 ⇒ FATAL exit 2）——**判据能复现已知失败**，否则绿灯不算数。

### 3. `tests/_gate15_guard.py` 的三个缺陷 —— 第 3 个推翻了本条我自己的中间结论

| # | 缺陷 | 实测证据 | 修法 |
|---|---|---|---|
| D | 归因 `if GATE15_ATTRIB:` 排在 `raise RuntimeError` **之后** ⇒ 被拦下的外发**拿不到调用栈**，只剩一个 `CURRENT_TEST` 标签 | 读码；`llm.py:718` 的宽 `except` 把异常连同栈一起吞掉 | 归因前置 |
| E | 真正拦下外发的是**防御缝** `socket.create_connection`（`:250`），不是主缝 `socket.connect`（`:230`）；两条缝**各写了一份** tripwire ⇒ **只补主缝等于没补** | 补完主缝重跑全量：栈**一条都没有** | 两条缝都补 |
| F | 栈只活在异常消息里，而异常必被吞 | 同上 | 栈**另落 stderr**（异常会被吞，stderr 不会） |

**定案（推翻我本条的中间结论）**：§9 #29 原始判断「`test_09` 泄漏」**是对的**。
stderr 落盘的完整调用链：

```
test_llm_ark_worker.py:195  llm.chat([...], tier="worker")
  → llm_backup.py:212  _chat_with_backup
  → llm_backup.py:126  _try_backup
  → llm_backup.py:74   post_backup  →  urllib.request.urlopen
  → api.cheederinference.com:443
```

**该用例只 mock 了 `llm._chat_ark` 与 `OC_ENABLED`，没 mock `llm_backup`**
⇒ Ark 一"失败"就真的落进备用层，**发出带 key 的真实 HTTPS 请求**。
用例之所以仍绿，是因为备用层**也**失败了，`assertRaises(LLMError)` 被满足
⇒ **它靠一次真实外发来失败**。这就是 §9 #29「套件时长不确定」的真正来源。

**我先前的"证伪"是无效的**，且无效得很典型：`_gate15_guard.py:377` 的 `_tripwire_depth = 0`
意味着 import 只**装上**间谍、**没有布防**，`if _tripwire_depth > 0` 之内的记账与拦截全都不生效
⇒ 隔离跑读到的「0 连接」是**空洞的**。
**「装上了检测器」≠「检测器在起作用」**——本项目第三次栽在同一族陷阱上。

**修法**：`test_08b` / `test_09` 增 `mock.patch("llm_backup._try_backup", return_value=None)`
（保留原契约：备用层被尝试但不可用 ⇒ 原异常上抛），**两个断言一字未改**。

**判据自检（对照必须能复现已知失败）**：老写法 **1 次**外发 / 修后 **0 次**且 0 失败 ⇒ PASS。
⚠️ 这个自检**第一次跑读成 0 / 0 = FAIL**：熔断状态是**落盘**的，前几轮全量已把它打开
⇒ `_chat_with_backup` 在 `llm_backup.py:196` 就抛 `LLMBackupDown`，压根走不到 socket
⇒ **连对照项自己都是 0**。复位 `_load_state/_save_state` 后才得到上表读数。
**教训：对照项本身也会被持久状态污染**——"读出 0"要先问「是被测路径没走到，还是被上游短路了」。

### 4. 顺带查出（不修，登记）

`backtest_lib.py:413` 的 `fn is None → return [0] * len(closes)` 会**伪造一条全平信号**而非报错
（铁律 10 同罪）。实测：对 `orderflow_imbalance` 与拼错的模板名**都返回全 0**。
**但它不是活缺陷**：`orderflow_imbalance` / `iceberg_detection` 是**插件**信号，
走 `backtest_lib.py:548` 的 `signal_sandbox.load_signal`；三族在 `:539` 更早返回。
可达路径只有 `signal_combo` 的子模板（`:444`/`:451`）⇒ **latent**，登记入 §9 #6 普查项。

### 5. 回滚点

`git tag D-105-pre`（两端同 tag 名）；回滚 = `git checkout -- trading/tools/audit_silent_degradation.py trading/tests/_gate15_guard.py`。

### 6. 已知未闭合

① **`llm_backup` 这一层还有没有别的用例没 mock**——本条只普查到**触发外发的那 1 次**
（每轮恰好 1 次，栈已指名），**没有普查「哪些用例走到了 `post_backup` 但没真发」**。
⚠️ 反过来说：**此前所有跑过 `test_09` 的全量执行，都可能真的把 key 发出去过一次**
（本地有代理时经 `127.0.0.1:7897`，清代理后直连；生产实测零外发 ⇒ **生产未受影响**）。
② `backtest_lib.py:413` 的静默伪造**未修**（`backtest_lib.py` 在 `FORBIDDEN`，须 `guard.grant()`）。
③ §9 #6 的**修法**（把 382 个不可见处理器逐个补 `log.warning` + 来源标记）**未开工**，仍须单独立项。
④ **§9 #29 的「外发」已定位并修掉，但它当初被立为未闭合项的理由（套件时长不确定）
是否因此闭合，未验证**——需连续几轮全量的耗时分布作证。

---

## 67. D-106（2026-09-30）— 全量绿 ≠ 单例封闭：`test_08b`/`test_09` 的裁决由**磁盘上的一枚熔断状态**决定

**授权**：§1.2。**触发**：§9 #29 ① 的普查要求把「还有没有别的用例走到备用链」查清，结果查到本条自己头上。
**风险标注**：只改 `tests/`，不动任何门禁与生成逻辑。**断言一个字未改**（沿用 D-105 判例）。

### 1. 裁定

**套件全绿不能证明单个用例是封闭的**——全套件可以在 import 期把某个全局重定向掉，
让那个用例在**自己以为的沙箱之外**测了另一个对象，而它仍然绿。

### 2. 缺陷

`tests/test_backup_wrapper_signature.py:33-38` 的 docstring 自陈它是**全套件第一个
`import llm_backup` 的测试**，并在 `:43` 把 `config.D_STATE` 改指向临时沙箱。
而 `agent/llm_backup.py:29` 的 `_CIRCUIT_PATH` 是**模块级**、由 `config.D_STATE` 在
**首次 import 时**算出 ⇒ **谁先 import，谁决定路径**。整套件只靠**字母序**保证这件事，
**没有任何断言**保护它。

后果：`test_08b` / `test_09`（`tests/test_llm_ark_worker.py`）的裁决取决于
**磁盘上那份** `state/llm_circuit.json` 的 `open_until` 新鲜度，以及
`BACKUP_LLM["enabled"]`——**两者都不是它们自己控制的**。
且 `test_09` **写盘**：`llm_backup.py:211` 的 `_save_state` 在 `:212` 那个**已被 mock 掉的**
`_try_backup` **之前**执行 ⇒ **mock 被调用方压不住它前面那一次写**（C 类运行态文件）。

### 3. 修法

两条用例各自 `mock.patch` 掉 `_load_state`（返回**每次新建**的关闭态 dict——`:203` 会就地改 `st`）、
`_try_backup`、`_save_state`；`assertRaises(llm.LLMError)` 两处**判据逐字未动**。
模块级新增 `_closed_breaker()` 辅助函数，并写明**为什么必须每次返回新 dict**。

### 4. 验证（先跑对照，再看绿灯）

修前 A/B（同一份代码、只改磁盘上那枚熔断态）：关闭 ⇒ 绿且**写盘**；
打开 `open_until=now+600` ⇒ **2/2 ERROR**，异常来自 `llm_backup.py:173` / `:196` 的 `LLMBackupDown`，
且磁盘字节不变。
修后三种播种态（关闭 / 打开未过探测间隔 / 打开已过）**全部 绿=True、写盘=无**（原先 B、C 会 ERROR）。
⇒ **判据能复现已知失败**，绿灯才算数。

### 5. 附带更正：「本地全量是红的」是**我的测量错误**，不是代码缺陷

我为做普查写的探针**先 `import llm_backup`、后 `unittest discover()`**
⇒ 它自己抢先绑定了**真实的** `state/`，把沙箱顶掉了。
**教训**：**测试的测量工具只要 import 了被测模块，就有能力自己破坏它要测的那个沙箱**；
自造的"红灯"必须先问"是不是我自己的探针干的"。

### 6. 回滚点

`git tag D-106-pre`（两端同 tag 名）；回滚 = `git checkout -- trading/tests/test_llm_ark_worker.py`。

### 7. 已知未闭合

① `test_backup_wrapper_signature.py` 对「我必须是第一个 import」这件事**仍然只有 docstring、没有断言**
⇒ 任何人把文件改名排序都能静默破掉它；**本条只让**消费者**不再依赖**这个顺序，**没有把它变成承重**。
② 真实进程的 `_CIRCUIT_PATH` 仍绑在真实 `state/`（这是**对的**）；被本条固定住的只有**测试**。

---

## 68. D-107（2026-09-30）— 「已交付、已测试、但没人调」的观测面：把 `llm_health_digest` 接进真实汇报链路

**授权**：§1.2。**触发**：§9 #5b 的未闭项原文——「只交付了函数，尚未进入任何实际汇报链路」。
**禁区**：`agent/daily_report.py` 在 `FORBIDDEN_FILES` ⇒ 经 `guard.grant('daily_report.py','operator',…,'D-107')` 逐项授权。
`agent/stats.py` **不在**禁区，无需授权。**风险标注**：本条只新增一栏观测与一段渲染，**不改任何判据、不新增阈值**。

### 1. 裁定

**§1.1 第 ① 关（消费方）不只是一条提问纪律，它是一条可机械化的要求**：
一个交付了函数、配了 14 项测试、却**全仓零调用**的观测面，
在测试全绿的情况下与不存在**无法区分**。修法是给它配一道**测「接线」而不是测「符号」**的判据。

### 2. 修法（三处接线 + 一条 fail-safe）

| # | 位置 | 改动 |
|---|---|---|
| ① | `stats.collect()` | 新增第 **⑧** 栏 `llm_health` / `llm_health_summary` / `llm_health_note`，走 walrus 一次读取 |
| ② | `daily_report.generate_ceo_report_text` | payload 新增 `H_LLM腿健康度_进程启动以来`（摘要 + 口径说明 + 分层 + 缺层） |
| ③ | `daily_report._fallback_fact_sheet` | 降级简报新增一行，并把自述「以上六段」按实现改成**十段** |
| ④ | `llm_health_summary(d=None)` | **新增可选入参**：消费端传同一份 digest，零参保留兼容 |

**④ 为什么是承重的**：`llm.py:50 _stats` 是**进程内可变全局量**。零参调用会**再读一遍**计数器
⇒ 摘要可能对不上同一次 `collect()` 里上一行的 digest ⇒ **两栏说的不是同一时刻的事**。
判据 `test_collect_reads_the_counters_exactly_once` 数的就是这个：要求 `collect()` 全程**恰好读一次**。

**③ 顺带修掉一个真缺陷（由本条自己的判据当场打红）**：降级简报在键缺失时会回退去调
`stats.llm_health_summary()`，而它自己会 `import llm` —— 计数器整块不可读时它抛异常，
**把唯一还能出稿的降级路径一起带走**。已加 `try/except` 并把**原因念出来**（铁律 10）。

### 3. 顺带订正的 D-071（两处判据与呈现不一致）

① `collect()` 的 docstring 自称「**口径三分**」却列了四栏、且早已有 ⑤~⑦ ⇒ 改为**可数的 8 栏表**，
并由 `test_collect_docstring_lists_every_key_it_returns` 锁住「自述栏数 == 实际返回键数」。
② 降级简报 docstring 自称「现为六段」而实际九段 ⇒ 改为**十段**，
由 `test_declared_segment_count_equals_rendered_segments` 从**实际渲染文本**数段落。
**两个数字都是手写的**，所以判据必须数出来而不是 grep。

### 4. 判据自检（两轮 A/B，绿灯必须能转红才算数）

| 拆什么 | 红 |
|---|---|
| 第 1 轮：抽掉 `collect()` 返回的三个 `llm_health*` 键 | **3/5** 转红（键存在性 / docstring 栏数 / prompt 带栏） |
| 第 2 轮：抽掉**渲染层**那一行（并把自述数字改回九段） | **2/2** 转红 |
| 两轮的「接线完整」对照 | **0/5、0/2 全绿** |

⚠️ 第 1 轮有两条**测不出灵敏度**，原因已查明且**不是判据坏了**：
`_fallback_fact_sheet` 在键缺失时会回退再取一次 digest ⇒ 那一行照样渲染 ⇒
「简报带没带这一段」「自述段数」本就不该由「键在不在」决定，故第 2 轮专测渲染层。

### 5. 附带：A 类代码里 9 处把**工作发生日**误写成未来日期 `2026-10-01`

真机时钟 `2026-09-30 19:07 +08:00` ⇒ `2026-10-01` **尚未发生**。
`stats.py` 8 处、`trials_ledger.py` 1 处已改为 `2026-09-30`。
**数据时间戳一律不动**：`universe_schedule` 末桶 `t1 = 2026-10-01T00:00Z`（`universe_regen.py:5`、
`main.py:215`）是**数据里的真未来时刻**，改它就是伪造排程。脚本内 `assert` 逐条守卫两类字面的计数。

### 6. 回滚点

`git tag D-107-pre`（两端同 tag 名）；
回滚 = `git checkout -- trading/agent/stats.py trading/agent/daily_report.py trading/agent/trials_ledger.py`
并 `rm trading/tests/test_d107_llm_health_wiring.py`。

### 7. 已知未闭合

① 栏位进了 prompt，但日报「5 大板块」**没有**加第 6 段（会让 300~500 字的篇幅约束与 CEO 指令打架），
⇒ **是否被 CEO 主动引用仍未验证**，需等真机首个 8:00 日报。
② `_fallback_fact_sheet` 里 `cost_curve` / `passive_baseline` 两处回退**仍是零参调用**，
本条只按 D-097 的先例给 `llm_health` 做了同快照处理，**没有回头统一另两处**。

---

## 70. D-108（2026-09-30）— D-104 裁定 (3)「把 DSR 从硬门禁降级为上报统计」：**驳回，不执行**

**授权**：§1.2。**触发**：D-104（§65）列了 4 条候选处置，其中 (3) 在上一轮被我自己排到「今天做完」。
**本条把这个承诺撤回。**

### 1. 裁定

**(3) 不执行。** D-104 裁定的「本域不可达」**保留**；门禁 5 维持**硬拒**。**本条不产生任何代码改动**。

### 2. 为什么撤回

上一轮我说的原话是「今天做完 DSR 降级」。**这个承诺作废。**

`deflated_sharpe_ratio` 的 `E[maxSR]` 随 N 增长**不是缺陷，是设计**：
对一个规模为 N 的搜索做多重检验校正，**就该**要求它超过 N 次尝试的期望最大值。
降级为「上报统计」= 取消这道校正 ⇒ 后果是
**「我们什么都没找到能打败噪声的东西」被渲染成「我们有已验证的策略」**。

**这与 D-104 的第 (4) 条是同一件事的两面**：真正的阻塞点是**搜索是参数形状的、不是假设形状的**
（3 个 template 族、41 个格、平均每格 1054 组参数，D-079 §47）。
参数搜索里出现「看起来很好」的结果**是必然的**，不是发现。
⇒ **门禁越松，假阳性越多；而唯一的真信号（假设）根本不在搜索面里。**

### 3. 为什么不能两头都要

「降 DSR 门槛」与「降门槛换产出」在本项目里是**同一个动作**：
D-104 已实测唯一杠杆（砍 N）松动 **3.503** 个 Sharpe，而缺口 **4.353** ⇒ **即使砍到 N=10 仍差 0.85**。
把硬拒改成上报，等于**在数字上没挪动分毫的情况下放开门禁** ⇒
**既没解决可达性，又引入了新的失真方向**。

### 4. 那就做第 4 条（真要提高命中率，唯一的正路）

把**假设**放进搜索面（D-091 已开 3 族；缺口是族轴的覆盖，不是族内参数），
并**按族单独记账**（`_mutate_speciated_population` 的独占路径不参与族轮转，占 c3266 的 12/39 = 31%）。
**独立立项 + 独立回归**，不在本条范围内。

### 5. 已知未闭合

① D-104 §4 的**棘轮**（`n_trials` 取全史、门槛对 N 单调递增 ⇒ 引擎每跑一次试次就抬高自己的准入门）
**未解**，且**不是**靠调参能解的。**这一条现在没有任何处置**，是本轮留下的最大未闭项。
② §9 #1 那个「本域不可达」的最终解，只能来自第 4 条（换搜索形状），不是来自门禁。

---

## 71. D-109（2026-09-30）— §9 #23 的前置判据**三项前提全错**；裁定：**交付侧以研究侧为准**，并改掉真缺陷

**授权**：§1.2。**触发**：§9 #23 写明「修它必须先有一条『交付 `_sig` 输出 ≡ `backtest_lib` 对应族 `compute_signals` 输出』的钉死测试」。
本条去写那条测试，**写不出来** —— 因为判据本身的三项前提都不成立。台账 `C-2026-09-30-41`。

### 1. 判据错在哪（三项，逐项实测）

| §9 #23 的前提 | 实测 | 后果 |
|---|---|---|
| oracle 是 `compute_signals` | `compute_signals` 属 `factor_combo` 模块，只服务 `MULTIFACTOR_TEMPLATES`（`factor_combo`/`factor_rank`/`factor_consensus`），**三者一个都不在 `deliver._SIG_SOURCES`** | 该 oracle 对 8 个键**全部无法求值** |
| 8 个键都有研究侧对应物 | 8 键中 3 个（`liquidity_grab`/`orderflow_imbalance`/`iceberg_detection`）属 `backtest_lib._OHLCV_TEMPLATES` 而**不在 `SIGNALS`（7 个内建）**，也不在 `load_registry()` 的 **849** 条里；`dispatch_signal` 对三者抛 `KeyError` | 这 3 个键**不存在"等价"可言**，缺陷在研究侧模板菜单 |
| 直接比对即可 | 交付件是**只做多**契约（`compute()` 仅在 `sig[-2]==0 and sig[-1]==1` 开仓；`evaluate_exit()` 在 `sig[-1]!=1` 平仓） | oracle 必须显式给 `direction_mode="long"`。用 `dual` 比对 ⇒ 5 键**无一全等**（319/202/264/307/234 of 400），分叉无从归因 |

### 2. 裁定的真问题：分叉在哪一侧

换成正确的 oracle 后，5 个可对照键里 **4 个逐根全等**，`rsi_reversion` **分叉** ⇒ 差异在**交付侧**。
两处独立成因：① **预热长度**——交付从第 **2** 根出值，研究从第 **n** 根出值；
② **播种**——交付用**单根** delta 播种，研究用**首 n 根 delta 的均值**播种。

### 3. 裁定与修法

**交付侧对齐研究侧**，理由是 `deliver.py:9-10` 自己的契约：
「本模块不制造策略证据、不向因子喂分——只把已验证策略的 OOS 指标原样抄进 manifest」。
manifest 的 OOS 指标是研究引擎算的 ⇒ **若交付件算的是另一个指标，交付物就不是被验证过的那个东西**。
修法：逐行转写 `backtest_lib.rsi`（含 `inv_n` 乘法顺序，保证**逐位**相等而非近似）。

**实测修后**：seed 1/7/42/2026 × period 2/5/14/21 共 16 组**逐位相等**；
5 个可对照键在 `long` 口径下**全部 400/400**。

### 4. 明确不做的三件（各自有理由，不是遗漏）

① **不改 `_sma`/`_stdev`**：与研究侧 `sma`/`stdev_win` 逐位不等但**相对误差 <1e-9**（样例 `1.5099635429247926` vs `1.5099635429237201`），
成因是**求和顺序不同、算法相同**；可观测契约是 `_sig` 的整数输出，已被 400/400 钉死。
在没有一次真实阈值翻转前改它 = 把两个没有缺陷的实现重写一遍。
② **不把 3 个 OHLCV 键补进 `SIGNALS`**：那是**研究侧模板菜单**的变更，触及门禁基线，独立立项（见第 5 节②）。
③ **不因本条就判定 §9 #23 的死锁已解**：本条只交付了它的**前置判据**。

### 5. 判据自检（两条，都是"不能复现已知失败就不是判据"）

① `test_pre_fix_rsi_reproduces_indicator_divergence_on_every_seed`：把 `_HELPERS` 换回修前版本，要求**指标层逐位不等**。
**`n=2` 被排除且写明理由**——两种播种在 n=2 退化重合（实测 seed=42 逐位相等、seed 1/7 仅 11~13 根不等）⇒
在 n=2 上要求"必不等"是**错判据**，不是更强。（实测不等根数：n=3 约 45%、n=5 约 64%、**n=14 386/386 全不等**、**n=21 379/379 全不等**。）
② `test_the_parity_check_can_reproduce_the_pre_fix_divergence`：要求**信号层**至少一条 seed 转红
（分叉是否跨过 `oversold` 取决于数据，不可要求复现具体条数）。
另含 `test_dual_mode_is_not_the_oracle_for_the_long_only_delivery_contract`
（`dual` 必须不等，否则说明比对选错了口径）与一条 **arity 判据自纠**（`_sig` 含隐式 `self` ⇒ 5 参形式的 `co_argcount == 6`，我第一版写的 5 是错判据）。

### 6. 已知未闭合

① **3 个 OHLCV 键在研究侧无实现** ⇒ 交付物对它们**不可比对**（不是"等价"，是"无法比对"）。
`config.TEMPLATES` 与 `deliver._SIG_SOURCES` 都含这 3 个键，但 `backtest_lib` 既不实现、`load_registry()` 也不收录
⇒ **模板菜单与可回测实现集不闭合**。
② **`deliver._OHLCV_DELIVERY_TEMPLATES` 只列 2 个**（缺 `orderflow_imbalance`），
与 `backtest_lib._OHLCV_TEMPLATES`（3 个）**分类不一致**。交付侧自身是自洽的
（`iceberg_detection`/`liquidity_grab` 的 `co_argcount == 6`，其余 3，与 `_SIG_USES_OHLCV` 一致，已被测试钉住），
今天不产生错误信号 ⇒ **披露，不在本条修**。
③ **§9 #23 的死锁本身未闭**（可出线模板 ∩ 可交付模板 = ∅）。
④ **今日对线上零产出影响**：`deliver.py:516` 拒绝全部 8 个模板、47,597 次试验从未出线 ⇒ 回滚成本为零。
回滚点：生产 `backups/d109/deliver.py.41a752c8`（`41a752c8224f1e9b2f543250ab54a3cee2a197e8`）+ 提交 `fcf2774`。

### 7. 本条的方法论留痕

**判据的前提本身要先被普查。** 本条真正的成本不在写测试（324 行、16 项、0.1 s），
而在**发现"要写的判据"的三项前提全错**——若照 §9 #23 原样写，会得到一个
**恒不通过或恒无意义**的测试，而失败会被误读成"交付侧又坏了"。
**「把一条不可执行的判据改成可执行的」是独立交付物，不是前置杂活。**

---

## 72. D-110（2026-09-30）— CEO 终审的两道**机械否决门**在依赖失效时是 fail-open：改为 fail-closed，并给每条降级路径留痕

**授权**：§1.2。改 `evolve_gate.py` 走 `guard.grant()`，**部署之后**下发（D-089 顺序）。
**触发**：§9 #6「全仓 except 块多数对外不可见」——本条不是把它做完，是做掉其中**方向最危险**的一组。
台账 `C-2026-09-30-42`。

### 1. 缺陷（修前实测，不是读码推断）

`_red_flag_gate`（极端指标硬门）与 `_factor_code_audit`（前视/隔离否决）的输出都是**字符串**，
而**空字符串的含义是「本门没有否决」**。
⇒ **依赖失效时这两道门返回空串，等于门自己把自己关掉了。**
这与「少了一条日志」不是同一类缺陷：**是门失效，且不可见**。

| 破坏方式（探针跑磁盘上的修前版本） | 修前行为 | 后果 |
|---|---|---|
| `config.RED_FLAG_METRICS` 读不到 | `_red_flag_gate` → `''` | `\|Sharpe\|=9.5 / PF=8.2` 的候选**穿过**极端指标硬门 |
| 指标非数值 `{"sharpe":[1,2]}` | `''` | 同上（**非空值也会塌成空串**） |
| `signal_sandbox` 不可导入 | `([], [], [])` | 前视门**完全空操作** |
| 注册表加载失败 | `([], [], ['liquidation_spike_rejection_v1'])` | **已注册**因子被降级成 `unknown`；按该函数 docstring，`unknown` **不否决** |
| 隔离名单失败 | 因子落进 `unknown` | 隔离否决关闭 |

同一轮根 logger 捕获到的降级日志 = **0 条**，而 `hasattr(evolve_gate,'log')` 为 `True`
⇒ **「有 logger」不等于「留了痕」**（铁律 10 的同罪在门禁侧重演）。

### 2. 裁定：否决门 fail-closed，**方向逐处论证、不照抄**

同一条 `except` 形状，**方向可以相反**：

| 站点 | 读不到时按空集处理的后果 | 正确方向 |
|---|---|---|
| `population.py:702`（**生成侧** banned 集） | 生成面**放宽** | **closed**（D-103 已改） |
| `stats.py` 的 `banned_templates`（**报告过滤**） | 过滤出的行**更多**、告警**更多** | **open 才是对的** |

⇒ 已在 `stats.py` 该处加了**写明方向的代码注释**，防止下一个来的人「照抄修法」把 fail-open 抄进生成侧。

**改法**（`evolve_gate.py`）：

1. **新增共用出口 `_audit_unavailable(spec, source, err)`**（`:651`）：收集因子名、发
   `[GATE-LOOKAHEAD-DEGRADED] source=… err=… action=fail_closed_unreadable rejected_factors=N`、
   返回 `([], names, [])`。**复用已有的 `unreadable` 列表作硬否决载体**（该处 docstring 已写明
   unreadable 是硬否决）⇒ **3-tuple 形状不变，两个调用点零改动**。
   三处依赖（`:706` import / `:712` load_registry / `:720` quarantined_names）全部改走它。
2. **`_red_flag_gate`**：阈值/指标不可得时不再 `return ""`（`:789`），返回显式拒绝串
   `【CEO 机械否决·极端指标硬门不可评估】…按 fail-closed 处理：本门不得因自身降级而放行候选。`
3. `population.key_of` 失败（`:799`）：**判据不变**（既有行为本就正确），只补留痕。
4. `record_discard`（`:161`）与 TPY 强制转换（`:258`/`:264`）：补 `[GATE-AUDIT-DEGRADED]` / `[GATE-FREQ-DEGRADED]`。
5. **D-071 复发**（判据与呈现不一致）：拒绝信息此前**无论哪条触发都把两条一起打出来**
   ⇒ 改为只打真正触发的那条。

**并把前提写进 docstring**（`:700`）：`unknown` **只有在注册表可读时**才是安全的。

### 3. 代价——必须写下来，否则就是另一种粉饰

| 代价 | 事实 |
|---|---|
| `_red_flag_gate` fail-closed | 坏 `config` ⇒ 候选**停下来**，而不是被放行。吞吐降为 0 |
| `_factor_code_audit` fail-closed | 依赖坏 ⇒ **全部**候选硬否决。吞吐**归零** |

对**否决门**而言这个方向是对的（宁可停，不可放行不可判定的候选）。
**但正因如此，「停了」必须看得见** ⇒ §9 #6 要求的 `log.warning` 在本条**不是可选项、是组成部分**：
一个 fail-closed 的门若静默停机，运维看到的是「没有产出」，而不是「门锁死了」。

**不是死锁**：拒绝串明写「依赖恢复后请重跑本候选」⇒ 依赖恢复后重跑即通过。

### 4. 判据（14 项，双端绿）+ 判据自检（4/4）

`tests/test_d110_gate_fail_closed.py` 断言的是**行为**（返回串内容、`unreadable` 内容、日志条数），
**不是符号名**。其中一条走**真实消费方**：直接调 `evolve_review._supervisor_review`（只桩掉
`_log_ceo_warning`），断言机械否决块在**任何 LLM 调用之前**就返回——真到了 LLM 那一段就说明门没拦住。

`tools/_d110_negtest.py` 是**判据自检**：把 `evolve_gate.py` 按精确文本退回成修前版本、
**在内存里 exec（不换盘上文件）**，再跑同一批断言 ⇒ **必须复现修前的 4 个失败**，否则 `exit` 非 0。
**全绿的判据若不能复现已知失败就不是判据**——这是本项目反复付费买到的一条。

| 端 | 定向判据 | 全量套件 |
|---|---|---|
| 本地 3.11 | `Ran 14 tests / OK` | `Ran 1032 tests in 308.650s / OK (skipped=12, expected failures=1)` |
| 生产 3.14.4 | `Ran 14 tests / OK` | `Ran 1032 tests in 319.585s / FAILED (failures=1, skipped=8, expected failures=1)` |

生产那 1 条是 `test_zz_no_writes_to_runtime_dirs` ＝ §9 #3 的**结构性恒红**（部署形态决定，不是本条引入），
**不得加白名单刷绿**。`1018 → 1032` 净增 14，**零回归**。

### 5. 顺带 `stats.py` 4 处

`active_stagnation` 三处 + `_fee_bps_x2` 一处补 `[STATS-DEGRADED] source=… err=… action=…`。
其中 `banned_templates` 一处**方向相反**（见第 2 节），已写明。

### 6. 普查口径的两处更正 + **本条自己造出的一个新盲区**（自曝）

① **§9 #6 的头条数字是上界，不是缺陷数。** 普查判「不可见」的条件是
「该 handler 无 `log` 调用且无来源字符串」。但降级**本来就可能经返回值对消费方可见**：
`evolve_gate.py` 的 `:310`（→"净值斜率不可得"）、`:349`/`:579`（→`_reject(...)`）三处就是假阳性。
② **本条给判据造了新盲区**：三个修复点改走**共用出口** `_audit_unavailable`，
日志在出口里发 ⇒ **普查看不见它们**，仍被判为「不可见」。
⇒ **行为已修好而数字没降，是本条的直接产物，不是普查坏了。** 必须写出来，否则下一个人会以为没修。

`tools/audit_silent_degradation.py`（`agent/` 口径）：修前 469 块里 **390 无日志 / 383 既无日志也无来源** ⇒
修后 **379 / 372**，**两列各降 11**。全仓 372 仍是**上界**。

### 7. 已知未闭合

① `evolve_gate.py` 仍有 **6** 个 handler 被普查判为不可见（3 个共用出口 + 3 个经返回串暴露）。
② `stats.py` 仍有 **11** 个未处理，主要在 `change_governance` 的降级面——**本条没碰**。
③ §9 #6 的主体工作**远未完成**；本条只做了其中 11 个。
④ §9 #14 ③「链断裂区分不了行号漂移与证据失效」在**本条现场重演**：D-110 在 `stats.py`(+17 行)/
`evolve_gate.py`(+67 行) 插入代码后，**11 处锚点行号整体位移**。已逐处核对
**HEAD 版的指纹逐字节相同**（8/8 唯一命中）⇒ 判定为**纯位移、证据未失效**，
同步更新「证据」引用与「锚点」行号并**全链重算**，未改任何指纹。

### 8. 落账与回滚

台账 `C-2026-09-30-42`；实施台账 `docs/bug_fix_log.md`。
**回滚点**：本地 `backups/d110_predeploy/` + `MANIFEST.sha1`（改前原件）、
生产 `git checkout` 至部署前提交、或把 `state/operator_authz.json` 里该条 `expires_at` 改到过去。
## 73. D-111 — 组合信号（`combo`）不可解析模板不再被静默伪造成信号

> 2026-09-30 ｜ 授权：§1.2 全权（operator 合法改禁区，走 `guard.grant()`，逐项留痕）
> 文件：`agent/backtest_lib.py`（禁区）｜ 回滚点 `backups/d111_predeploy/` + tag `d111-pre-backtest_lib`
> 判据：`tests/test_d111_unknown_template_not_fabricated.py`（12 项）｜ 自检 `tools/_d111_negtest.py`（4/4）

### 1. 结论先行

`combo` 模板的 **gate / filter 子模板**若不在 `SIGNALS` 注册表内，修前**伪造**出一个结果并照常记账：
gate 不可解析 ⇒ **返回全零信号**（该 spec 在台账里长得和「真没信号」一模一样：跑完了、0 笔、sharpe=0）；
filter 不可解析 ⇒ **静默丢掉过滤门照跑**（跑的是另一个 spec，收益却记在原 spec 头上）。
两处都是**静默降级**（铁律 10 同罪、14③ 缺 `log.warning`），且与同文件
`dispatch_signal` docstring 声称的「未知模板保持 KeyError 语义」**直接矛盾**（D-071 同类）。
**改法：fail-closed + `log.warning`**，`KeyError` 交 `worker.py` 的单 spec `except` 记拒因。

### 2. 修前实测（不是读码推断）

| 站点 | 修前代码 | 伪造出什么 | 是否可达 |
|---|---|---|---|
| `_call_signal:418` | `return [0] * len(closes)` | 全零信号 | **不可达**（两个调用点都在 `if ... in SIGNALS` 内），作兜底收紧 |
| `signal_combo` gate `:449` | `return [0] * len(closes)` | 全零信号 | **可达**（gate/filter 模板是 `params` 里的数据，只有**顶层** template 被 `dispatch_signal` 校验） |
| `signal_combo` filter `:463` | `return g_sig` | 丢掉过滤门 | **可达**，同因 |

`_OHLCV_TEMPLATES` 的 3 键（`liquidity_grab` / `orderflow_imbalance` / `iceberg_detection`）
**不在 `SIGNALS`（7 键）**，正是 D-109 未闭合①点名的「研究侧无实现」⇒ 修前它们作 combo 子模板会静默产出全零。

### 3. 影响面（先量后改）

- **消费方（关①）**：`dispatch_signal` 3 个内部入口（`:1848/:2155/:2423`），
  上游是 `evolve_pop` / `positive_control` / `worker` / `evolve` 的 `run_backtest`；
  **每个调用点都在 `try/except Exception` 里**（已逐个读码确认 `evolve_pop:407/460`、
  `worker.py:242-257`）⇒ 抛错只会变成**该 spec 的 error 拒因**，不中断整片。
- **数据有效性（关③）**：生产最新 12 轮（`c3588`~`c3599`，258 spec）模板分布
  **100% 多因子族**（`factor_rank 93 / factor_combo 87 / factor_consensus 78`），
  **`combo` 计数 0** ⇒ 三条分支**今天零活流量**，属**潜伏缺陷**而非正在发生的错误。
- **真机验证（关②）**：部署重启后 `logs/agent.log` 中 `backtest_lib honest-fail` **计数 0**，
  轮次 3596 → 3599 正常推进 ⇒ 未引入回归。

### 4. 方向论证：为什么是 fail-closed

与 D-110（否决门 fail-closed）**同族但不同面**，判据一致：
**「拿不到就放行」在这三处等于「把自己变成假数据」**，而假数据的危害不是不准，是**不可区分**。
反方向（fail-open 回全零）会让不可解析的 spec 静默进入人口与台账。
唯一保留的 fail-open 是**「filter 没声明」**——那不是降级，是文档化的向后兼容单模板路径。
方向理由已写进代码注释，不只在裁定书里。

### 5. 判据与自检

- 12 项判据，**5 项钉死新行为**（抛 `KeyError` / 消息指名是 gate 还是 filter / 两处各一条 `log.warning` /
  `_OHLCV_TEMPLATES` 三键作 gate 也抛）、**7 项控制组**（filter 缺省仍退化为纯 gate、
  `filter: {"template": None}` 视作未声明、方向一致不放行、**方向冲突仍必须全零**、
  `gate: {}` 走 docstring 默认 `ema_cross`、顶层未知模板契约未变、三族不受影响）。
  ⚠️ **「方向冲突仍全零」这一项是承重的**：没有它，「拒绝伪造」会退化成「拒绝空仓」，
  判据本身就错了（空仓是文档化的合法结果，不是伪造）。
- **自检**：把修法**在内存里逐处退回**（4 处精确文本替换）后跑**同一份出厂判据**，
  要求**对应用例转红** ⇒ 实测 **4/4**（`tools/_d111_negtest.py`，exit 0）。
  ⚠️ 自检自身栽过两次，都记在脚本注释里：① 清理 `sys.modules` 时把刚注入的退回版一起冲掉
  ⇒ 4/4 判失灵而 stderr 打的是**新版** warning；② 期望集没算 `subTest` 的参数后缀。
  **判据只能有一份实现，自检必须跑出厂判据而不是手抄断言。**

### 6. 普查盲区：这是 D-110 之后的**第二类**新盲区

`tools/audit_silent_degradation.py` 只数 `except` 块 ⇒ 本条三处是 **`if` 守卫**，
**结构上不进普查**。实测修前修后普查两列**完全不变**（469 块 / 379 无日志 / 372 既无日志也无来源）。

⇒ **D-111 修了 3 个真实缺陷，而普查数字一个没降。这不是普查坏了，是它测的不是这个。**
§9 #6 的头条数字（`382→372`）**不可**被读成「静默降级面在缩小」——
它只覆盖 `except` 面。**未闭合**：普查工具要不要扩到「返回常量兜底」这一形态，属独立立项。

### 7. 顺带闭掉的一个洞（铁律 17）

`backtest_lib.py` 是禁区文件且**长期不在任何锚的覆盖内**（§9 #18）。
铁律 17 要求「改禁区文件必须同时确认 ① tag 回滚点 ② 在 D-006 锚清单内」——
① 本轮补了（tag + `backups/d111_predeploy/` + `MANIFEST.sha1`），② 本轮补了：
`backtest_lib.py` 同时登记进 D-006 的 **md5 与 git 侧两份清单**（覆盖面 **9 → 10**），
登记值 = 本次修法落地后的实测 md5。
⚠️ **两份清单必须同改**，只改一处就是半覆盖（`test_knowledge.py` 注释里已写明）。
**证据**：部署后首次跑该判据，**`test_d006_anchors_are_committed` 当场打红**
（`AssertionError: 'M agent/backtest_lib.py' != ''`）——这正是防洗白判据的**设计行为**：
锚值只能由**一次提交**来变更。提交生产（`647a783`）后同判据转绿。

### 8. 已知未闭合

① **三族之外没有第二个假设族**：`combo` 结构仍然潜伏 ⇒ 本条改的是**正确性**，不是**产出**；
`validated_count` 仍为 0，与本条无关（缺口在生成侧，见宪法 §47/§65）。
② **§9 #6 主体远未完成**（普查仍是 379/372 上界，`evolve_gate` 6 个、`stats` 11 个未处理）。
③ **§9 #18**：禁区锚覆盖 10/20，仍有 10 个禁区文件无锚（含 `config.py` / `population.py` / `deliver.py`）。
④ **本条给普查造了新盲区**（见 §6），工具是否扩面未决。
⑤ **生产全量仍是 1 条红**：`test_zz_no_writes_to_runtime_dirs`，实测差异项为
`evolution/c3568-analysis.json` / `c3569-analysis.json` 两个 C 类产物 ⇒ **在跑的服务写的，不是测试**，
与 §9 #3 的结构性恒红一致，**未加白名单**。

### 9. 落账与回滚

台账 `C-2026-09-30-43`；实施台账 `docs/bug_fix_log.md`。
**回滚点**：本地 `backups/d111_predeploy/backtest_lib.py` + `MANIFEST.sha1`、
tag `d111-pre-backtest-lib`（`git checkout d111-pre-backtest_lib -- trading/agent/backtest_lib.py`）、
生产 `git checkout` 至部署前提交 `ddfb00c`（含 `test_knowledge.py` 与两份新文件的删除），
或把 `state/operator_authz.json` 里该条 `expires_at` 改到过去即刻失效授权。

---

## §74 D-108 ①：门禁棘轮已实测——量级不是机制，`d(bar)/dN > 0` 作为无条件命题**撤回**

> §65（D-104）§4「门禁是棘轮（ratchet）—— 这才是本条的裁定」是**待检验的前提**，不是结论。
> 本条把它拿到生产上测了。**结论：方向对，量级差 4 个数量级，且不是系统里起作用的项。**
> §65 §4 的两处表述按本条 §3 更正；**D-104 §8「参数搜索不是假设搜索」的根因裁定不变、不受影响。**

### 1. 结论

`expected_max_sr` 对 N 单调递增**只在 `var_trials` 固定时成立**；真机实际运行的是
`bar = f(n_trials, var_trials)`，而 **`var_trials` 这一项在同量级甚至更大的幅度上以**相反方向**移动。**
⇒ 「引擎每跑一次试次就抬高门槛」描述的是一个**次要项**，把它当成「越努力搜索越不可能过门」的机制**是错的**。
⇒ 本条**不降低任何阈值**（§65 §4 / §70 §5 ① 的禁令照旧），也**不换估计量**（§3 给出硬阻塞）。

### 2. 实测（生产，原子三元组；普查口径见 §4）

数据源：生产 `logs/agent.log.3` / `.2` / `.1` / `agent.log` 的
`[DSR] 输入审计` 与 `[DSR] cyc=` 两种行形态（**每个时刻两行各一条**），
加现读 `evolution/trials_ledger_stats.json`（`updated_at=2026-09-30T22:01:11`）。

| # | 时刻 | `n_trials` | `var_trials` | `E[maxSR]` | 备注 |
|---|---|---|---|---|---|
| 1 | 09-23 17:43:36 | 19266 | 2.0469 | 5.7488 | `retained=19266`（环未满） |
| 2 | 09-29 14:15:47 | 46226 | 1.8403 | 5.7247 | `retained=20000` |
| 3 | 09-29 20:24:23 | 47945 | **1.8403** | 5.7358 | **`var` 逐位相同 ⇒ 纯 N 段** |
| 4 | 09-29 22:35:20 | 48455 | 1.8283 | 5.7202 | |
| 5 | 09-29 23:05:03 | 48617 | **1.8283** | 5.7213 | **纯 N 段**（门禁 5 首次执行并否决的那次） |
| 6 | 09-30 00:42:55 | 48998 | 1.8163 | 5.7048 | |
| 7 | 09-30 05:49:01 | 50897 | 1.7647 | 5.6346 | |
| 8 | 09-30 10:56:36 | 52799 | 1.6868 | 5.5195 | |
| 9 | 09-30 11:03:11 | 52826 | 1.6906 | 5.5259 | |
| 10 | 09-30 22:01:11（现读） | **57011** | **1.5844** | **5.3710** | `n_floor=2500` 不binding；`var_floor=0.5` 不binding |

**① 纯 N 项（`var` 逐位相同 ⇒ 只可能是 N 在动）**：

| 段 | Δn | Δ`E[maxSR]` | 斜率 |
|---|---|---|---|
| 09-29 14:15→20:24 | 1719 | +0.0111 | **+0.00646 /1000 次** |
| 09-29 22:35→23:05 | 162 | +0.0011 | **+0.00679 /1000 次** |

独立于日志的另一条测法（过 `backtest_lib.expected_max_sharpe` 本体反算，不依赖日志）：
`n=57011, var=1.584395` 下 **+0.0050 /1000 次**（N+1000）、**+0.0046 /1000 次**（N+10000）。
⇒ **三种测法同量级、同号，棘轮斜率 = +0.005 ~ +0.007 Sharpe / 1000 次试次。**
按实测每轮中位数 **27 次**（2212 轮，最小 6 / 最大 100 / 均值 25.77）⇒ **每轮约 +0.00018 Sharpe。**

**② `var` 项的量级（同一个 N，只换 `var`）**：

| `var_trials` | 5m 格门槛 | 1h/4h 格门槛 |
|---|---|---|
| floor 0.5 | 5.2432 | 3.9400 |
| **MAD 1.5844（现读）** | **7.6416** | **6.3083** |
| 全史原始方差 37.09 | **29.2034** | **27.2837** |

⇒ **N 不动、`var` 从 MAD 换成原始方差，门槛动 +21.56 个 Sharpe。**
⇒ 对比：**N 每 1000 次试次只动 0.005 个 Sharpe ⇒ 相差 4312 倍。**
⇒ 且 `var` 项**不需要搜索就会自己动**：§2 表 #1→#10 一周内 `var` 从 2.0469 降到 1.5844
（σ **−12.02%**），`E[maxSR]` 随之 **5.7488 → 5.3710（−0.3778，−6.57%）**，
而同期 N 涨了 **+195.9%**。归因：**N 项 +0.3561、`var` 项 −0.7338**，合计 −0.3777（实测 −0.3778）。
⇒ **真机门槛在 `n_trials` 涨 3 倍的这 7 天里不升反降。** `d(bar)/dN > 0` **不是**运行系统的性质。

**③ 缺口对照**（5m 那格，最好成绩 3.3800）：门槛 **7.6416** − 3.3800 = **缺口 4.2616**，
门槛是好成绩的 **2.26 倍**。⇒ 要靠 N 消掉这个缺口需 **+1 Sharpe ⇒ N=2.71e6（现值 47.5 倍）**、
**+4.27 ⇒ N≈1.96e15（现值 3.44e10 倍）**；而 §2 表给出的实际速率是
**每轮 +0.00018** ⇒ 按每轮 27 次计，消掉 4.2616 的缺口需要 **≈2.4e10 轮**。
⇒ **N 不是缺口的原因，也不是缺口的成因。**

### 3. 裁定

**① §65 §4 的 `d(bar)/dN > 0 恒成立` 撤回。** 正确表述：
*给定 `var_trials` 不变时 `E[maxSR]` 对 N 单调递增，斜率实测 +0.005~0.007 Sharpe/1000 次；
无条件地，真机门槛不是 N 的单调函数，因为 `var_trials` 同时在以更大的幅度、反向地移动它。*
**这一条是本条唯一被推翻的既往表述，其余 D-104 裁定（门禁不可达、根因是参数搜索）不变。**

**② 「越努力搜索，越不可能通过自己的准入门」撤回为机制说法。**
它命名的是次要项：同一时刻另一个项能动 21.56 个 Sharpe 且不需要任何搜索。
**但「门禁不可达」这个结论不受影响**——它由 D-104 §8（`template` 种类=1、41 格、平均每格 1054 组参数）
与本条 §2 ③（缺口 4.2616 要 2.4e10 轮）共同支撑，**不依赖棘轮**。

**③ 不动任何阈值。** `DSR_N_FLOOR` / `DSR_VAR_TRIALS_FLOOR` / `DSR_VAR_TRIALS_CEIL` / `DSR_SR0_CEIL`
**一条都不改**（§65 §4 / §70 §5 ① 禁令照旧）。§9 #34 主张的「fail-open 该修」**本轮不执行**，因为它撞硬约束：

| `var_trials` 取法 | `E[maxSR]` | `_DEF_VAR_CEIL=25` | `_DEF_SR0_CEIL=12`（`trials_ledger.py:67`） |
|---|---|---|---|
| floor 0.5 | 3.0172 | 过 | 过 |
| MAD 1.5844（现读） | 5.3710 | 过 | 过 |
| C-29 winsor 8.5380 | 12.4681 | 过 | **撞 ⇒ `assert_dsr_inputs_ok` 抛 AssertionError** |
| C-29 字面方差 15.3529 | 16.7193 | 过 | **撞** |
| 全史原始方差 37.09 | 25.9867 | **撞** | **撞** |

⇒ ⚠️ **§9 #34 原文的「`_DEF_VAR_CEIL=25` 三档都未触顶 ⇒ 上限不是绑定约束」不成立**：
它只核了 `var` 上限，**漏了同文件里第二道 `SR0` 上限**（`trials_ledger.py:67`，`trials_ledger.py:620` 执行）。
⇒ **换估计量不是「调紧一点」，是当场硬失败**（`assert_dsr_inputs_ok` 的 fail-closed 是设计行为，不改）。
⇒ 真要修 §9 #34，必须**先**独立裁定 `SR0` 上限的语义（它是「数学成立、经济荒谬」的护栏，
而 §9 #34 的方向会让它天天触发），**那是独立立项，不在本条**。**未闭合。**

**④ 不把「var 项更主要」当成「该去调 var」。** §9 #34 的 σ-估计量选择（`MAD×1.4826` vs 字面方差）
仍是开放的设计问题；本条只裁定**它比 N 项大 4312 倍**，不裁定该选哪个（那会变成拿未验证的估计量当门禁）。

### 4. 四关自检（`事实` 类）

① **消费方**：`deflated_sharpe_ratio` 的活消费点 = `trials_ledger.py:619`（`assert_dsr_inputs_ok` 的
`sr0` 校验）与 `evolve_gate.py:500`（门禁 5）；`expected_max_sr` 另在 `tests/test_trials_ledger.py:488`
与 `tests/test_families_axis.py:173` 被断言。生产 AST 普查（`agent/` + `tests/`）无第四个活调用点。
② **普查**：`grep -ac 'n_trials=' logs/agent.log.{3,2,1} agent.log` = 2/0/16/0 = **18 行**
= **9 个时刻 × 2 种行形态**，去重后 **9 个原子三元组**，加现读 1 个 = 本条表 10 行，**无遗漏**。
⚠️ 第一版 sed 把「18」误报成「18 个三元组」——**这是计数口径错误**，用 `n_trials` 去重后是 9。
⚠️ 另一处已修的计数错误：`logs/*.log` **匹配不到轮转文件** `agent.log.1/.2/.3`（扩展名是 `.1` 不是 `.log`）
⇒ 首轮普查得到 **0** 条；换 `logs/agent.log*` 后得 18。**「计数为 0」必须换模式重探**。
③ **数据有效性**：两个纯 N 段的 `var` **逐位相同**，这不是巧合能造出来的——若 `var` 在动则不可能 15 字节相同。
10 个三元组全部能被 `trials_ledger.expected_max_sr` **复算到日志自身 4 位小数的精度内**
（`worst |Δ| = 1.13e-4`，且该差来自我把日志里的 4 位 `var` 当输入，非实现差异）；
`trials_ledger` 与 `backtest_lib` 两份 `E[maxSR]` 实现**逐点一致到 1.75e-9**
（`tests/test_d100_expected_max_sharpe_sigma.py:371` 已在钉这条）。**探针写入 = 无**（全部只读）。
④ **测试即规格**：门槛值本身用**已知答案**自检——门槛的语义就是「上方必显著、下方必不显著」，
在 `bar ± 1e-3` 上对 `deflated_sharpe_ratio` **本体**求值：
5m 格 `p=0.0501 sig=False` / `p=0.0499 sig=True`；1h/4h 格 `p=0.0502 sig=False` / `p=0.0498 sig=True` ⇒ **两组都 PASS**。
⚠️ **首版自检 FAIL 过**：反解时漏了 `var_term` 里的 `(kurt−1)/4·sr_period²` 项（`backtest_lib.py:730`），
门槛不是一个常数偏移而是**不动点**；漏掉该项会让门槛**系统性偏低约 2%**。
**若不装这道自检，这个 2% 会直接进入本条的每个数字。**

### 5. 已知未闭合

① **`var` 项会漂回去。** 本条 §2 ② 的「门槛下降」是**滚动 20,000 条环**（台账已 57,011 ⇒ 环只覆盖最近 35% 历史）
的性质，近期试次比历史尾部（`min=−179.208`）轻 ⇒ σ 走低。**σ 走高时同样的机制会把门槛顶上去。**
⇒ **可持久的结论是量级对比（4312 倍），不是方向。** 方向不可写进任何常设引用。
② **`var` 项的斜率比 N 项陡、但没有上界。** 本条未测 `σ` 的漂移速率是否会撞 `_DEF_SR0_CEIL=12.0`；
按 §2 ②，`var` 每 +8.5 就会撞。**未测，未闭合。**
③ **§9 #34 的 σ-估计量选择仍未裁定**（见 §3 ④），且现在多了一个硬阻塞（§3 ③ 的表）。
④ **`config.py:588` / `params.py:60` 的注释把门槛写成 `σ·√(2·ln N)`**（真式是
`σ·[(1−γ)Φ⁻¹(1−1/N) + γΦ⁻¹(1−1/(Ne))]`）。N=57011 处前者 **4.751**、后者 **4.267** ⇒ **简化式高估 11.3%**。
该注释只用于论证「扩标的数 ⇒ 门槛更高」，**方向不错、量级未用**，本条**不改**（`config.py` 在禁区，
为一处注释动护栏不划算）——**记此备查。**
⑤ **未改任何代码。** 本条是**测量 + 表述更正**，修的不是一个 bug 而是一句**量级错的话**。
**真缺陷（§9 #34 的 fail-open 方向）仍开着，且现在多了硬阻塞。**

### 6. 落账与回滚

台账 `C-2026-09-30-44`。**回滚点**：`git checkout <§74 之前的提交> -- trading/DECISIONS.md`
（本条**只改文档、未改任何 `.py`** ⇒ **生产无需重启、无 A 类代码漂移**）。

---

## 75. D-112（2026-10-01）— 样本窗口判据的口径裁定：**量产能，不量 cap**；并记下 `window` 的语义

**授权来源**：验收方 2026-09-30「密钥怎么泄露都是我的事情，你能不能别废话？…你先把问题给我修复了再考虑这些行吗」
+ §1.2 全权。**本条裁定一个判据口径，不动任何门禁常数。**

### 1. 裁定

① **`config.window_rows(tf)` 返回的 `window` 是「上限」，不是「配额」。** 依据两处一手材料：`get_bars` 自身 docstring
（「只物化尾部 N 行…返回行数收敛为 ≤N」= 上界）与 `config.py:676-681`（「15m 起其 1 年行数低于 100,000，
保留历史基线 100,000 不变」）。⇒ **「返回行数 < window」本身不构成缺陷**，
历史浅的标的（山寨币 / 退市币 / 源历史本身短）**不是违规者**。
② **凡以窗口长度作判据的地方，量的是**取数产能** `min(window, _target_for(kind, tf))`**，不是 cap。
`config.TF_TARGET_BARS`（`config.py:654`，5 年目标）才是这条约束的真正绑定面。
③ **方向选 fail-open（显式化），不选 fail-closed。** 与 D-110 同一条判据、**不同向**：
判反了会把「如实反映短样本」升级成「拒绝短样本」，研究吞吐归零——那是**把如实当缺陷**，比漏痕更坏。
**缺的是可见性，不是许可。**
④ **判据只能有一份实现。** `get_bars` 的快/慢两条返回路径共用同一个出口（`data.py:_mark_window_shortfall`），
并由 `tests/test_d112_window_shortfall_visible.py::TestMarkerIsSingleImplementation` 按源码文本钉死
（2 个调用点 / 1 个定义）。

### 2. 依据（真机实测，2026-10-01）

| 项 | 实测 |
|---|---|
| cap | `config.TF_WINDOW_ROWS`：`1h` / `4h` / `15m` / `1d` 均 **100,000**（`config.py:682-683`） |
| 产能 | `config.TF_TARGET_BARS`（5 年）：`1h` **43,830** / `4h` **10,957** ⇒ 结构性低于 cap |
| cap ÷ 产能 | 1h **2.28×** / 4h **9.13×** |
| 缓存普查 | 53 标的 × 4 周期逐个读行数：**1h 53/53、4h 53/53 全部取不满**；5m 52/53 满 |
| 低于**产能**的 | 全库 **212 个 symbol×tf 中仅 5 个**（LUNAUSDT 四周期 + WIFUSDT 15m） |

⇒ **第一版判据（`n < window` 就告警）会每轮每格刷屏**，噪声比沉默更糟（它训练所有人忽略告警）。
**这是本条最重要的一次自我否证：真机上量一次，比事后道歉便宜。**

### 3. 反证搜索

① **「本条是不是在给自己开脱——把静默降级改名叫『如实』？」** 已反驳：改后 n 低于产能仍会
`note` 打 `short-window:n/floor(-x%)` + `log.warning`（铁律 14③ 三件套齐全），
**不是**改成什么都不做。方向是**加可见性**。
② **「会不会只是给真丢数据打掩护？」** 已反驳：控制组
`test_structural_target_short_call_is_silent` 钉死「1h 43,830 行 / cap 100,000 **必须静默**」，
must-fail 组钉死「1h 10,671 行 **必须报**」⇒ 两个方向都被钉住，判据能红能绿
（反向测试：出口退回 pass-through ⇒ **4/4 红、6/6 绿**）。
③ **「快路径用『只剩窗口』的 rows 参与 `_merge`/`_save_cache`，会不会把缓存截短？」** 已排除：
`data.py:682-689` 明确**只在缓存新鲜时走快路径**，需合并/刷新即退回全量路径拿全量 rows；
控制组 `test_overlong_cache_still_truncates_to_window` 钉死「返回行数仍收敛为 ≤N」
（锁定集不变量 `backtest_lib.py:35` 依赖这条）。
④ **「`config.py:676-681` 的理由与真实约束对不上，这算不算缺陷？」** **算，已记为口径不一致**
（它拿 1 年行数与 100,000 比，而绑定面是 5 年取数目标）⇒ **本条不改**：`config.py` 是禁区，
改它 = 门禁基线迁移；且 cap 语义下**两者返回同一批行、行为影响为零**。**为一处注释动护栏不划算。**
⑤ **「下游真的不记录窗口长度吗？」**——**这条我自己的框定被证伪**：`years` 由实得行数算出
（`backtest_lib.py:2056`）并逐条落盘（`trials_ledger.py:267`），生产 **57,785 条零缺失**；
反解 `years=3.25` ⇔ `n≈37,255` ⇔ `43,830 × 0.85` ⇔ `1−LOCKED_FRACTION` 预截断
（`backtest_lib.py:1845`）⇒ **`years` 是实得窗口、不是常数**。
⇒ 附带排除：`evolve_gate.py:499` 的 `years` 缺省 3.0 会让 DSR 门槛偏松，但零缺失 ⇒ **今天不可达**，不作缺陷上报。

### 4. 明确**不**做的四件

① **不改** `config.window_rows` / `config.TF_TARGET_BARS` 任何一个数值。
② **不**把标记接进 `stats.collect`（D-072 同型问题，但那是**独立决定**，不夹带）。
③ **不**宣称 §1.1 ①「消费方」已闭：`combo_structure.py:162` / `nodes/evolve_gate.py:135` /
`nodes/strategy.py:1217` **仍丢弃 note**（数据层看得见、决策层看不见）。
④ **不**修一个不存在的缺陷：有人会据本条去「补下游窗口记录」——**不需要**，`years` 已在记。

### 5. 落账与回滚

台账 `C-2026-10-01-45`。已部署生产（提交 `1322893`）并对账（A 漂移 0 / A 缺失 0 / A 类未提交 0）。
**回滚点**：`git checkout 1d1744a -- trading/agent/data.py trading/tests/test_d112_window_shortfall_visible.py`
（`1d1744a` = 本条之前的生产 HEAD）；另有本地 tag `d112-pre-data` 与 `backups/d112_predeploy/`。
---

## 76. D-113（2026-10-01）— `_drift_retire` 的退役判定失败必须可见；方向是**不退役**，不是退役

**授权来源**：§1.2 全权（2026-09-28 起）。验收方 2026-09-30「不列清单了，开修」。
**改的是禁区文件** `agent/nodes/evolve_pop.py`，按 §5 走 `guard.grant()`，按铁律 17 留 tag 回滚点。

### 1. 缺陷（事实）

`evolve_pop.py:346-347` 原为：

    except Exception:  # noqa: BLE001
        pass

这是 `_drift_retire` **整函数里唯一一个无日志、无声明的裸 pass**——其余 10 处 except
（`:193/:207/:296/:396/:407/:417/:460/:533/:554/:577`）都带 `# —— 单个补测失败不阻塞` 一类
**显式意图声明**。判据可复跑：`tools/audit_bare_except.py`。

> ⚠️ **2026-10-01 补注（D-114 / §77）**：本节及 §76 §4② 写的「全仓 **119** 处未声明裸 except」
> **是低报**——该工具当时只认 `pass`/`continue` 一种形态（**形态 A**），**认不出 `return 常量`
> （形态 B）**，而**铁律 10 点名的 `except: return []` 正是形态 B**。现读数：**形态 A 115 +
> 形态 B 58（45 静默常量 + 13 非常量）= 合计 173**，详见 §77。119 是当时的工具输出，不是全貌。

它包住的是**真回测 + D-007 日落门禁**，三种失效形状都从这里静默返回：

1. `_load_rows` 取不到该标的 bars（IO / 空缓存）；
2. `backtest_lib.run_backtest` 对该 spec 抛错；
3. 回测**活着返回**但 metrics 缺 `profit_factor` 之类的键 ⇒ `KeyError`。

任一发生 ⇒ 该 entry **不退役**、**不写 `retired_why`**、**不发任何日志**，函数照常
返回一条外观正常的 `retired` 列表 ⇒ **「因为取数失败而一条都没退役」与「因为没触发
日落门禁而一条都没退役」在返回值上不可区分**（铁律 10 同罪）。

### 2. 方向裁定：**不判退役，只留痕**

**fail-closed 在这里不可照抄**（承 D-110「方向不可照抄」与 D-112「短窗口是真数据」）。
读不到回测证据 **≠** 策略已退化。若按「取不到证据 ⇒ 视为退化 ⇒ 退役」处理，一次瞬时
取数失败会在**无人值守**的机器上**永久删除一个已验证的好策略**，事后只剩 `retired_why`
可追 ⇒ **那比不退役更坏**。本项目已为此付过账：D-101 的自愈层改码、回滚机制。

⇒ **修法**：`except Exception as _exc:` → `log.warning` 点名 `entry key` / `symbol` /
异常类型 / 异常文本，**本轮不判退役**，返回值语义不变。**残留缺陷只修可见性这一件**。

### 3. 判据（`tests/test_d113_drift_retire_visible.py`，12 项；反向测试 12/12）

| 组 | 条数 | 契约 |
|---|---|---|
| must-fail | 5 | 四种失败形状各自**必须**打出含 `[DRIFT-RETIRE]` 的 WARNING；告警**必须点名 key/symbol/异常类型**；10 条里 5 条炸 ⇒ **5 条**告警（逐条点名，不许只报第一个） |
| must-pass | 5 | **方向断言**：判定失败**不得退役、不得改状态、不得写 `retired_why`**；对照组：PF<1.0 照退役（证明门没被关死）、健康 entry 退役为 0 **且 0 条告警**（防刷屏）、`candidate` 根本进不来、一条抛错**不得中断整轮清扫**（4 条全走到，3 退役 1 不退役） |
| 源码文本 | 2 | 标记**全仓只有 1 处发射点**；`_drift_retire` 体内**不再有体仅 `pass` 的 except** |

反向测试 `tools/_d113_negtest.py`：把 `:346` 在**内存里**退回 `pass`、重跑同一批断言 ⇒
**该红全红（7）、不该红全绿（5）、磁盘 sha1 未变**。

⚠️ **自检当场抓到三处判据写串了**，都记在这里因为它们是方法论：
① 两条方向/扫描判据当时套了 `assertLogs` 当上下文 ⇒ 回退版因「一条日志都没有」而
AssertionError，**方向判据被可见性判据带红** ⇒ 方向断言已解耦；
② 两条源码文本判据直接读磁盘 ⇒ 回退多少次都绿（**装了但没上膛的检测器**）⇒ 已改为
经单一 `_source()` 出口，自检注入回退文本；
③ 自检脚本把「已失败」标成「该红未红」，且通过数是**硬编码**的 `11/11`（实为 12）——
**自述的数字与实际跑的条数不一致，正是 D-071 那类失效**，已改为实算。

### 4. 已知未闭合

① **今天零产出影响。** 真机 `evolution/population.json` 共 **10 条 entry，status 全为
`candidate`**（模板分布真机现读：`factor_combo` **6** / `factor_consensus` **4**，**无
`factor_rank`**）⇒ **`validated` 为 0 条** ⇒ 该循环体**在生产上一次都没执行过**。
本条是**潜伏缺陷**，按 D-111 先例据实上报，**不得**当成「省了一个好策略」。一旦有
`validated` 条目落进 population 即刻生效。
② **119 处未声明裸 except 只修了这 1 处。** ⚠️ **119 是形态 A 的低报数**（见本节开头补注 / §77），
真实总量现读 **173**（形态 A 115 + 形态 B 58），**本条只修了 1 处**。`evolve_pop.py` 内还剩
`:193/:207/:296/:396/:407/:417/:460/:533/:554/:577`；`:417` 与本条同在
`_refresh_comparison_metrics` 的家族内。**未闭合**——须逐条做方向分析，
**禁止按计数批量修**（D-071）。
③ **`evolve_pop.py` 在禁区但不在 D-006 锚清单内**（10/20，见 AGENTS.md §9 #18）
⇒ 本条只有 tag 回滚点，**改坏了不报警**。未闭合。
④ **不宣称普查面貌改善。** `tools/audit_silent_degradation.py` 头条仍是
469 except / 379 无日志 / 372 无来源——**修的就是它普查的那一类，修完数字本就不该降**
（同 D-111：行为修好了而数字没降，是本条的产物，不是普查坏了）。

### 5. 落账与回滚

台账 `C-2026-10-01-46`。**回滚点**：`git checkout bcc52ab -- trading/agent/nodes/evolve_pop.py`
（`bcc52ab` = 本条之前的 HEAD）；tag `d113-pre-evolve_pop` 同指 `bcc52ab`；另有
`backups/d113_predeploy/`（含 `MANIFEST.sha1`）。

---

## 77. D-114（2026-10-01）— 静默降级普查认不出**铁律 10 自己点名的形态**；并给出「方向不可照抄」的第三条判据

**授权来源**：§1.2 全权（2026-09-28 起）。验收方 2026-09-30「你先修问题」。
**改的文件** `agent/nodes/strategy.py` **不在禁区**（非 `FORBIDDEN_FILES`）⇒ 无需 `guard.grant()`。

### 1. 缺陷（事实）：检测器对宪法的盲区

§76（`tools/audit_bare_except.py`）判定「未声明裸 except」的条件是 **handler 体仅 `pass` / `continue`**
（**形态 A**）。而 **铁律 10 原文点名的是 `except: return []`**——那是**形态 B（单 `return`）**，
§76 的判据对它**结构性失明**。

⇒ **不是漏了几个点，是检测器覆盖不到宪法自己写下的失效形态。** 这比漏点更严重：
§76 报出的「119 处」会被当成「其余 118 处一条未动」，实际还有一整类没进视野。

### 2. 裁定：两种形态分别报，并给出**方向不可照抄**的第三条判据

① **普查拆两种形态分开报，绝不合并成一个头条数。** 形态 A 仍按 §76 口径；形态 B 再分三档：

| 档 | 含义 | 现读 |
|---|---|---|
| `disclosed` | `return` 值里带理由字符串，**消费方看得见原因** | 30 |
| `silent_const` | 返回常量且无任何可见性 ⇒ **静默降级** | **45** |
| `nonconst` | 返回非常量且无可见性 | 13 |

② **形态 B 的方向同样不可照抄。** 判据（D-110 fail-closed / D-113 方向保留 / 本条方向保留）：

> **测试：判据若返回相反结果，我会不会改动作？**
> 不会 ⇒ 缺的是**可见性**，修法 = `log.warning` + 显式声明，**方向不动**。
> 会（尤其「会放过一个不该过的东西」）⇒ 改 fail-**closed**。
> 唯一例外：**破坏性动作**（§76 的退役、删除、清空）读不到证据时，**绝不能 fail-closed**，
> 也不能 fail-open 着不吭声 ⇒ `log.warning` 点名 + **跳过该条判定**（D-113）。

本轮三处修复**全部只加可见性、方向一条没改**，理由写进代码注释：

| 位置 | 原 | 改后方向 | 为什么方向不动 |
|---|---|---|---|
| `strategy.py:256-257` | 拒绝理由落账失败被吞 | 仍 `return None`（**仍拒绝**） | 返回空**不伪造通过**；照 fail-closed 会让拒绝面变宽 |
| `strategy.py:657-658` | 单个 `struct-*.json` 读失败被吞 | 仍 `continue` | 该组合确实不可用，跳过是**如实**而非伪造 |
| `strategy.py:659-660` | 失效组合清单整体不可读被吞 | 仍 `return sets`（**当空集**） | 改成 fail-closed ⇒ 机械避让面整体消失、**吞吐归零** |

③ **普查口径必须自证**：`scan(agent_dir=None)` 是**唯一可注入出口**；所有源码文本判据必须经
`_source()` 单一出口读，否则回退多少次都绿——**装了没上膛的检测器**。

### 3. 代价与自伤（照实记）

① **工具第一版把 45 条报成 13 条。** `_classify_return` 里 `ast.walk` 吐出 `Load` 节点，
`Load` 不在 `trivial_types` ⇒ 全部 `return []` 落进 `nonconst`。**修好后 `silent_const` 31→45、
`nonconst` 27→13。** 已加**分档断言**钉死，使它不能再这样通过。
② **自检脚本第一版打印 3 条 FAIL 却 exit 0**——`ok/bad` 被当成返回值回传再解包，覆盖了
`nonlocal` 增量 ⇒ 「打印的判据」与「出口码的判据」不是同一个。已改**共享可变计数器**。
③ **自检回退第一版产出不可解析代码**——只替换了 `except` + 注释两行，把多行
`log.warning(` 的续行孤立成语法错误 ⇒ 改为**整块替换**。
④ **新测试第一版往 C 类运行区真写**：`strategy._log_strategy_reject` 自己
`write_json_atomic(D_EVOLUTION/"audit.json")`（`strategy.py:919`），任何走成功路径的用例都会写。
被**闸门 15** `test_zz_no_writes_to_runtime_dirs` 当场打红 ⇒ 已加 `_TempEvolutionDir` 重定向模块全局。
**该闸门今天拦住的是真缺陷，不是噪声，不得加白名单。**

### 4. 已知未闭合

① **173 是上界，不是缺陷数。** 分档是**机械切分**，不等于「有 173 个缺陷」；每处是否成立
须逐条做方向分析（§2② 测试）。**禁止按计数批量修**（D-071）。
② 形态 A 剩余 **115**、形态 B 剩余 **58**，**一条未做方向分析**。
③ `strategy.py` 内另 24 处未声明 `pass/continue`：`strategy.py:607/:625` 已**实测不可达**
（`evolution/factor_eval.json` 25 条全为 float，写者 `factor_eval.py:594/612/829` 恒
`round(float, n)`）⇒ 按「声明生产者保证」处理，**不改行为**；`:82` 方向安全；
其余逐条未分析。
④ **形态 C（`except` 体只有一条 fallback 赋值）未普查**，刻意未纳入。已知唯一实例
`population.py:699-703` 已**声明 + `log.warning` + fail-closed**（`banned = set(TEMPLATES)`）。
⑤ **AGENTS.md §9 #28 原有一句断言为假**：「`population.py:702` 是 `except Exception: banned = set()`
⇒ 机械闸门自身静默降级」。2026-10-01 现读该处**已是** `log.warning` + `banned = set(TEMPLATES)`
（fail-closed，方向正确：读不到熔断集 ⇒ 生成面只收紧不放宽）⇒ **该句已撤**。
**这是我自己写进纪律文件的第 21 处失实断言**，当时未现读磁盘、凭印象写了行号。

### 5. 落账与回滚

台账 `C-2026-10-01-48`、`docs/bug_fix_log.md` 同名条目。
**回滚点**：本地 `git checkout 525d24e^ -- trading/agent/nodes/strategy.py trading/tools/audit_bare_except.py`；
生产 `git checkout 4bc0e5a -- agent/nodes/strategy.py tools/audit_bare_except.py`
（生产两次提交 `4e0c575` / `f3dd0cd`）。
## §78（D-115）判据自身也会失明：不可见的条目、不受检的锚点

**缺陷**。治理机制不是元数据，是**代码**，也会有洞，且本轮实测出三类：

1. **条目不可见**。`ENTRY_RE` 结尾是 `\s*$`，而台账里 1 条标题写成
   `### C-2026-10-01-46 D-113：……` ⇒ 该条**不参与**链校验 / 四关 / 锚点 / 条目计数，
   当轮核查器报「记录 119 条」而磁盘上有 120 条。
   **它看着已核查、实际没查**——与「装了但没上膛」同族，高一层。
   ⚠️ 这是**判据朝开失效**：条目不可见 ⇒ 它的一切违规都不会被报出来。
   故按 D-110 的方向判 **fail-closed**（守卫报违规），不是「记录未解析数」了事。
2. **锚点与证据成对耦合**。漂移判据（`check_claims.py:226`）取**证据首行**的 `file:line`，
   再用**同一个行号**去锚点字段里找 `path:line#8hex` ⇒ 改码后**两边必须同行号**一起改。
   只改一边，判据转而报「锚点格式不合法」/「锚点已漂移」——**这不是判据有毛病，是我没读懂它**。
3. **绝大多数锚点从未受检**。核查器只扫证据**首行**的 `file:line`
   ⇒ 锚点字段里其余引用**永不被检查**。实测 **约 41 处早已漂移而无人报告**，
   另 2 处（`stats.py:739` / `:902`）**记录时即无效**。
   **本条之前，我不会知道这件事——`exit 0` 只说明「已记的条目形式合规」。**

**裁定**。
① 修复 = **重新取证**，不是改判据：记录指纹是那行内容去空白后的 sha1，
   若它在当前文件**唯一命中**，就证明内容没变、只是行号平移 ⇒ 改行号是取证。
   **唯一命中是硬门槛**：0 处或多处一律拒绝自动改，交人工判并**逐条写明依据**。
   **不按计数批量改**（D-071 第三次付费）。
② 成对重取（证据 + 锚点）**必须在同一次遍历里**从锚点原文读出对应关系。
   我第一版写了「事后按同一指纹把证据拉回锚点那一行」，**一条记录里同文件多引用时全塌到同一行**
   （832/845/846 → 847），另一条把 1030 改成 36 ⇒ 发现即 `git checkout --` 退回重做，
   并加自检「同文件多引用塌到同一行 ⇒ 拒绝写入」。
③ **方向不照抄 D-110**：此处该 fail-closed 的是**判据的可见性**（不可见 ⇒ 报违规），
   而「锚点指错了」在重新取证的语境下**不是伪造一个通过** ⇒ 修法是重取 + 重链，**不是翻转方向**。
   判据自己的问法不变：**「如果这个检查反过来，我会不会做不同的事？」**
   这里的答案是「会」——所以判据缺失必须报出来。
④ **反面纪律（本次新增，代价已付）**：**只测会红的那一半等于没测。**
   D-115 守卫必须带 **must-fail（带后缀标题 ⇒ 红）+ must-pass（裸标题 ⇒ 不报）一对**；
   只测前一半的话，一个「对任何输入都报红」的判据也能通过。

**代价与自伤**。
① **重链 44 条**：链不再能证明「自最初记录起未被改过」，原始链值只在 git `525d24e`。
   **用可审计性换一致性，不是零成本。**
② **承认两条锚点从写下那天起就是无效的**（`stats.py:739` / `:902`）⇒ 删锚，正文不改。
③ 工具第一版把「锚点已修好、证据还落后」的半修状态留在磁盘上，才被迫补第二路
   ⇒ **顺序错了**。半修状态比没修更贵：它会让判据转红，而转红原因与真因不同。
④ `C-2026-10-01-46` 的「类型」是复合写法 ⇒ 核查器要求**字面三选一** ⇒ 拆成
   「类型 + 分项」两行，三项判定一字未改。**判据只认字面值时，别去改判据。**

**已知未闭合**。
① **检查面扩不扩**：把检查从证据首行扩到锚点字段全文，会多拉进 17 处从未受检的引用
   （其中 2 处会立刻报漂移）。**这是 D-069 的独立裁定，本次刻意不夹带**——
   「修好一个洞」与「改了判据」混在一次变更里，谁都说不清哪条是修好的。
② 3 条「引 `file:line` 但无锚点指纹」仍只是**警告不挡**。
③ 锚点字段里的其余 `file:line` **依旧永不受检**（同 ①）。

**落账与回滚**。台账 `C-2026-10-01-48`（D-114）/ `C-2026-10-01-49`（D-115）、
`docs/bug_fix_log.md` 同名条目。回滚：`git checkout -- docs/claims_ledger.md
docs/bug_fix_log.md`（原始链值在 git `525d24e`，未覆盖）。

## §79（D-116）六个静默 handler 转显式化：方向逐条判读，**缺的是可见性不是许可**

**缺陷**。`agent/nodes/evolve_pop.py` 有 **6 处 `except` 把「读不到」静默吞掉**：
`_refresh_comparison_metrics` 的 rows / backtest / cost 三段、
`_refresh_is_metrics` 的 rows+backtest（同一个 try）与 cost、
`_upsert_candidate` 的 fitness 重算。按 `tools/audit_bare_except.py` 的口径
（形态 A 体仅 `pass`/`continue`、形态 B 体仅 `return 常量`）它们全属「无声明静默降级」。
**最重的一处是 `_refresh_is_metrics` 的 cost 失败**：`cost_is_ratio` 缺失
⇒ `population._cost_keep` 返回中性 1.0 ⇒ **fitness 乘子静默失效**，
而**返回值看不出来**（`changed` 已是 true）——系统照常选出一个「看起来更新过」的本子。

**裁定**。

① 方向**逐条**判读：不照抄 D-110、不按计数批量修（D-071 第四次）。
   这六处暴露的是**可重试的「读不到」**：`need_base/need_cost` 每轮重算 ⇒ 自动重试；
   `fitness()` 只读 `is_*`；`evolve_gate` 的 cost 轨是现算；
   `audit._validated_picture` 本就自陈「未测成本」。
   ⇒ **不是「伪造一个通过」**，所以 `log.warning` 就够，**不改方向**。
   判据仍是 D-114 那第三问：「这个检查反过来，我会不会做不同的事？」——这里答案是「不会」。
② **`_refresh_is_metrics` 的 try 刻意不拆** rows 与 backtest：拆开会改变
   `cost_sensitivity` 是否执行 ⇒ 那是**改行为**、不是修缺陷。日志如实写「不区分」。
③ 告警**刻意不去重**（每 entry 每 cycle 至多一条），并把这条代价写进代码注释：
   现网零噪声是因为该循环体**至今一次都没跑过**（population 10 条全为 `candidate`、
   `validated`=0）⇒ 一旦 `validated>0` 就是每轮每条各一条。
   **噪声比沉默更糟**（铁律 1）——届时的修法是**聚合**不是静音。
④ `deliver.py:406` 的 `bool(m.get("flips_negative", False))` **本轮刻意不碰**：
   它确实把「缺」读成「过」，但零活体影响、属禁区、改它要先改 schema ⇒ 独立立项。
   **排除必须写理由**（写在判据 docstring 里），否则下一个人会以为没人查过。
⑤ **D-006 锚 +1**：`evolve_pop.py` 进**两份**清单（md5 + git 路径），禁区文件覆盖 **10/20 → 11/20**。
   锚值 = 修后实测 md5，且与生产 `guard.grant` 写入 `state/operator_authz.json` 的
   `expect_md5` **同值**——三处独立算出同一个数，才认这字节上生产了。

**方法论（本轮新付的价钱，比修复本身更值得记）**。

① **普查读数不是修复效果的度量**。D-110 记过「行为修好了而数字没降」（日志发在共用出口）；
   本轮是**同族新形态**：六处里有三处**本来就带声明注释**，而普查**只数未声明的**
   ⇒ 修它们**一个数都不动**。反过来同样成立：**普查数没降，不能推出「没修」**。
② **日志里写一个不存在的函数名，对 grep 完全隐形**。我三条日志都写成了
   `_refresh_metrics`（真名 `_refresh_comparison_metrics`）——没有任何工具会报错，
   grep 也查不出来，测试当时还是绿的 ⇒ 由 `test_warning_text_names_the_real_function` 钉死。
③ **判据自检不得内嵌被改文本**：自检若把「修前原文」写死，代码再改一次就会
   「找不到要替换的文本」而**假装通过**。改法是按 AST 定位行段整段替换。
   写这一段时又踩了两次，且**两次的报错信息一模一样**（`expected an indented block`）：
   `ExceptHandler.lineno` 指向 **`except` 那行**（不是体首行）；
   且**把 N 行换成 1 行会让后面所有行号前移** ⇒ 必须**自下而上**替换。
④ **回退自检不能查「文件里还有没有 `log.warning`」**——`_drift_retire` 那一条是 **D-113** 的修复，
   本轮回退**不得**动它，文件里本来就该剩它。⇒ 按 AST 断言「**这 6 个 handler 内**无日志」。

**已知未闭合**。

① 六处中**尚无**任何一处做 fail-closed 改造，本条也**不建议**做（理由见裁定①）；
   但「`deliver.py:406` 把缺省读成通过」独立立项，**未闭合**。
② ⚠️ **账实不符（新发现，未闭合）**：AGENTS.md §9 #6 记的「形态 A=115 / 合计 173」
   与本轮现测「113 / 171」**对不上**，而本轮**没有**测修前读数 ⇒ **不声称任何差值**；
   §9 #6 那两个数按「本轮未复核、不得引用」处理，更正按该行现有格式**追加**，不改旧正文。
③ 其余形态 A 113 + 形态 B 58 一条未做方向分析，**禁止按计数批量修**（D-071）。

**落账与回滚**。台账 `C-2026-10-01-50`（D-116）、`docs/bug_fix_log.md` 同名条目；
判据 `tests/test_d116_evolve_pop_refresh_visible.py` 12 项、自检 `tools/_d116_negtest.py` 12/12。
回滚：`git checkout d116-pre-evolve_pop -- trading/agent/nodes/evolve_pop.py`
（tag = `4fe21b4`，备份 `backups/d116_predeploy/`，sha1 `58cf102c…`，已逐字节核对）。

## §80（D-117）`change_governance` 的「先置位后读」：**读不到 ≠ 没有禁区改动**

**缺陷**。`agent/stats.py` 的 `change_governance`（旧体 552-573）**先** `out["available"] = True`，
**再**读三个来源，末尾 `except Exception: pass` ⇒ 三个来源里**任何一个**读取抛异常，
都返回 `{"available": True, "guard": {}, "recent_decisions": [], "pending_zone_proposals": []}`
——一个**假干净证明**：把「读不到」渲染成「禁区没被改过、没有待裁定提案」。
生产此刻**零注入故障**就是这样：`evolution/zone_proposals.json` **不存在**，
而 `guard.status()` = `forbidden_count=20 / authz_entries=24 / authz_active=9 /
pending_zone_proposals=0 / audit_entries=61` ⇒ 照常读出空提案列表。
第二处是**语义层**的：`state.read_json` 对**不存在/损坏/权限错**同回默认值且从不抛
⇒ `[]` 这个返回值**分不出「没有」与「不知道有没有」**（铁律 10 / 14③②）。

**裁定**。

① 方向：**读取失败 ⇒ fail-closed**（D-110）。判据仍是那一问：返回值会不会**凭空造出一个结论**？
会——`available=True` + 三个空列表正是 D-110 判过的那一类。改法：`available` **只在三次读取全部成功后**置位
   （`_gov_assign` 先把三个值读进局部变量，全部成功才一次性落 out 并置位）；失败走 `_gov_unavailable`：
   `available=False` + `unavailable_reason`（含异常类型与消息）+ `log.warning` + 新增 `explain_change_governance`。
② **缺失不翻 `available=False`**——这是本条最容易被照抄错的一步。`zone_proposals.json` 不存在是**常态**
   （没有待裁定提案），若把缺失也翻成不可用，这一栏就**永久不可用**、每轮刷「读不到」（D-112 的刷屏教训）。
   ⇒ **缺失是已知事实，只做显式披露**：`sources` 逐来源记 `path/exists/bytes/mtime`
   （`exists` **三态**：真 / 假 / **读不到**），缺失写进**已被消费的 `note`** 与 `explain_*`。
③ 披露必须**上膛**：只加 `sources` 列而无人渲染，正是 D-115 的「装了但没上膛」。
   故缺失事实同时落在 `note`（已有消费方）与 `explain_change_governance`，并各有一条测试钉住措辞。
④ **零行位移是硬约束**：台账里指向 `stats.py` 的 13 个既有锚点是 `path:line#8hex`（按行号定位），
   故新体**必须与旧体等长**（21 行 = 21 行），helper 全部追加在**最后一个锚点之下**。
   实测旧 `:612#ec2e05c5`、`:1060#2653f36c` 逐个复算仍对得上 ⇒ 零漂移。
⑤ **判据抓到过实现缺陷，且是同一个缺陷**：`_gov_sources` 里 `Path.stat()` 对缺失文件抛
   `FileNotFoundError`，被我最初写的 `except Exception` 收成 `exists: None`
   ——**「空」与「读不到」在一层之下被混同**。补 `except FileNotFoundError: exists=False` 后 16/16 绿。
   ⚠️ **若判据只测会绿的那一半，这个缺陷会带着一张绿通行证进生产。**

**方法论**。

① **fail-closed 的方向不可照抄**。D-110 的门是「读不到依赖 ⇒ 门自己把自己关了」，必须朝闭；
   D-117 的文件缺失是**常态而非故障**，朝闭会让面板恒不可用。
   判据：**这个异常会不会让返回值凭空造出一个结论**——会 ⇒ fail-closed；
   不会（缺的是**可重试的测量**、常态缺失）⇒ **显式披露**（D-113「读不到回测证据 ≠ 策略已退化」同族）。
② **「空」与「读不到」是不同的事实，在任何一层被混同都是同一个缺陷**。D-113 记的是第一层，
   这次复发在**自造的辅助函数**里 ⇒ 派生态：`exists` 必须是三态，不能是布尔。
③ **普查读数仍不可当效果度量**（§79 方法论①的同族形态）：本轮合计 171→169，两格减少**逐格**对上
   旧 `:564`（`return out`，无理由串）与旧 `:571`（`pass`）——它们如今带上了理由串、被判 disclosed。
   ⇒ 读数下降只证明「会自报」，**不证明方向改对了**。
④ **假设被推翻也要落账**：「CEO 日报读到假治理面」经 grep **证伪**——
   `daily_report.generate_ceo_report_text` 的 9 个 payload 分栏**一个都不含** `change_governance`
   （`daily_report.py:104-157`）⇒ 缺陷收窄为函数自身两处 + 无渲染方。
   为一条不成立的影响面花两次工具调用是值的：它改了严重度主张。

**已知未闭合**。

① **整列仍无渲染方**：CEO 9 栏 / 告警面 / 审计面都不含 `change_governance`。补上必须改 `daily_report.py`
   （禁区文件，走 `guard.grant()`），且会同时牵动日报 prompt 与降级简报 ⇒ **独立立项，本轮刻意未做**。
② `zone_proposals.json` 的**真实内容在生产从未被读到过**（文件不存在）
   ⇒ `sources` 的 `exists=True` 分支**一次都没跑过**。
③ `guard.status()` 抛异常时的 `available=False` **由注入探针覆盖**，未在真机上自然发生（无故障时不会抛）。

**落账与回滚**。台账 `C-2026-10-01-51`；判据 `tests/test_d117_change_governance_visible.py` 16 项 3 类；
自检 `tools/_d117_negtest.py`（**内存退回**修前源码后：must-fail 15 条全红 / 真对照绿 / 整模块 16/16 /
**磁盘 `stats.py` sha1 未变**）。
回滚：`git checkout d117-pre-stats-gov -- trading/agent/stats.py`
（tag `d117-pre-stats-gov`；备份 `backups/d117_predeploy/stats.py`，
sha1 `bdad6f1539684b7dcf5c7ed48864229c0fb4ac94`，`MANIFEST.sha1` 已列）。
⚠️ 回滚后**必须重算台账里指向 `stats.py` 的 13 个锚点**——它们按行号定位，版本一变即漂移。

## §81（D-118）禁区改动留痕的**渲染方**：日报与降级简报必须先说「读不到」

**缺陷（未闭合项的兑现）**。D-117 把 `change_governance` 修成 fail-closed，但它**只有生产方、没有渲染方**：
`daily_report.generate_ceo_report_text` 的 9 个 payload 分栏一个都不含它（D-117 经 grep **证伪**过
「CEO 日报在读假治理面」这个假设）⇒ 治理面只在 `stats` 里可读，**日报、告警面、审计面都读不到**。
而它记的恰恰是「自愈层有没有碰禁区」——**唯一不能省的一栏**。
降级单（LLM 挂掉时唯一还能出稿的路径）同样没有这一栏 ⇒ 治理面**只在正常时段可见**，
而「改了禁区的当天，大概率就是模型不可用的那天」。

**修法**。① 新增 `I_禁区改动留痕_非24h` 一栏，内容由**模块级** `_governance_section(stats_data)` 渲染
（摘要委托 `stats.explain_change_governance`，铁律 10「消费端只许委托」）；② 降级单加第 11 段
`🛡️ 【禁区改动留痕(留痕制·非24h)】`，口径声明由「十段」改「十一段」；③ prompt 规则 4 把
「照实说读不到」「**严禁**把读不到改写成『禁区没被改过』」写进**已被消费的产物**（D-115「装了没上膛」的解法）。

**裁定一：方向仍不可从 D-110 照抄**，但本次的禁改清单固定为三条。
`available=False` ⇒ 摘要说「不可读」+ 显式句「此时**不能**说『禁区没被改过』」+ **授权概览留空**
（不渲染任何数字，空 `{}` 与「读出来的空」不可区分）⇒ **宁可空着也不许显示一个假数字**。
快照里**没有这个键**（`collect()` 未返回）⇒ 第三种措辞「本栏**未进入统计快照**」，**既不说可读也不说不可读**
（区分标志就是共享前缀「改码治理面」）；渲染器自己抛异常 ⇒ 摘要点名异常类型 + 「没测到」。
`exists` 的三态（真 / 假 / **读不到**）**原样透传，不归一**（D-117 §2）。

**裁定二：撤掉手写的「M 种口径」（D-071）。** 原自述「十段分属七种口径」里的**七是编的**——
把渲染出的段落按口径归类，同一份数据可得 6 也可得 7，取决于归并粒度；复核得 **6**。
它既不受实现约束、又与实现冲突 ⇒ 是装饰不是判据。现在核验的是**两件可核验的事**：
段数（数出来 vs 自述的数字）+ **口径标签的存在性**（声明里每个标签都要能在某个渲染段落的标注里找到，
判「声明有、渲染无」＝凭空写的自述）。**只留可机械判定的，删掉不可判定的**。

**裁定三：禁区文件纳入 D-006 双清单**（铁律 17）。`daily_report.py` 此前在禁区但**无锚**；
本轮合法改它 ⇒ md5 `ee8ab06d…` 进 `expected_hashes`、路径进 `expected_paths`，**两份与代码同一个提交落地**
（分两次提交会制造一个必红的中间态，本轮实测：`test_d006_anchors_are_committed` 在提交前打红、提交后转绿）。
锚覆盖 11 → **12** 个文件，其余禁区仍无锚（§9 #18，**未闭合**）。

**方法论**。

① **弱锚会伪装成强覆盖**。本文件被三个旧锚 `:251#dd33004a` / `:260#dd33004a` / `:281#dd33004a` 指向，
实测**三者的行指纹相同**（同一行：`【换手-成本剖面】`）⇒ 一个行号被登记了三次，看起来像三重覆盖，
实为**一个**。加新栏使该行由 `:281` 移到 `:335`（**+54**，非算术推得的 +46 ⇒ 一律**实测复算**），
按 D-069 的先例**追加更正条目点名新位置**，不去迁就行号制造假连续性。
② **自检的第一版曾经打印了「红 12 / 绿 0」而模块是坏的**：回退时按语句删，
但解析器把相邻字面量并成**一个 `ast.Constant`**（prompt 的规则、`return` 的整份简报都是）⇒ 删「语句」删掉了整个赋值
⇒ 回退树因 `NameError` 而非因缺栏而红。**判据红 ≠ 判据在测东西** ⇒ 现在自检强制
「回退树的降级单仍可渲染」作为**对照**，且每处删除都 `assert` 精确命中数（否则静默空删会伪造 PASS）。
③ **新增一栏会打红既有判据，且那个判据当时是对的**：`test_d107` 的 `段分属(\S+?)种口径` 正则与
「九段 +1」的登记数。修法**不是放宽判据**——新判据换成可核验的两件（见裁定二），并**证明它会红**
（注入一个渲染物里没有的口径「成本预测」，`failures=1`）。

**落账与回滚**。台账 `C-2026-10-01-52`；判据 `tests/test_d118_change_governance_rendered.py` 16 项 3 类
（6 must-fail / 6 方向与对照 / 4 源码文本）；自检 `tools/_d118_negtest.py`
（**内存退回**修前源码：接线判据 12 条**全红** / **回退树的降级单仍可渲染**＝对照绿 / **磁盘 sha1 未变**）。
双端全量：本地 `Ran 1128 / OK`（唯一红是提交前的 D-006 中间态，已随提交转绿）、生产 `Ran 1128 / 1 红`
（**唯一那条红是已知的结构性红** `test_zz_zero_write_check`＝活体文件被正在跑的服务写，**未加白名单**）。
回滚：`git checkout d118-pre-report-render -- trading/agent/daily_report.py`
（tag `d118-pre-report-render`；备份 `backups/d118_predeploy/daily_report.py`，
sha1 `836e06a955bfc14b9cabe94361b1756f21390a28`，`MANIFEST.sha1` 已列）。
⚠️ 回滚后**必须重算**本文件与台账里指向 `daily_report.py` 的锚点，并从 `test_knowledge.py` 的两份清单里撤掉该文件。

**未闭合**。① 告警面与审计面仍无渲染方（只在日报/降级单可见）；② `zone_proposals.json` 的
`exists=True` 分支在生产**一次都没跑过**（文件不存在）；③ 其余 8 个禁区文件仍无 D-006 锚。

---

## §82（D-119）核查器把「锚点漂移」一分为二：地址移了 ≠ 证据失效

**缺陷**。`scripts/check_claims.py` 把两件不同的事判成同一种违规：**地址移了**（文件上面插了行，
那一行的内容仍在文件里，只是行号变了）与**证据失效**（那行内容被改/被删，全文件再也找不到同一指纹）。
两者都会输出 `锚点已漂移: <path>:<line> 记录=<fp> 实际=<fp>`，措辞统一是「证据已失效，须重新取证」——
**判据自己有 bug 时，输出看不出异常**。后果不只是噪声：唯一的历史处置手段是「在旧条目里改写坐标
+ 全量重算链」（已做过两次：台账 `C-2026-09-30-38` 改 3 条重算 26 条、`C-2026-10-01-40` 改 9 条重算 29 条），
代价是**销毁 D-069 链唯一的保证**（已记正文未被静默改），而这条保证正是台账存在的理由。

**修法**。漂移时先在全表锚点里找**同一指纹**，且**当场复算目标行内容确实仍等于该指纹**：
找得到 ⇒ 只警告（`↷ 锚点漂移·已取证`）并逐条打出旧/新两个坐标；找不到 ⇒ 仍旧计违规。**旧条目一个字不动。**
两处实现细节是踩出来的，不是设计出来的：① 建表键必须是 `os.path.realpath()`，**不能是条目里写的路径字符串**
——本表同一文件有 `agent/…` 与 `trading/agent/…` 两种写法，按字符串配对会**配不上**，而报出来的仍是一句
看起来完全正常的「证据已失效」；② 指纹一律用 `line_fp` 现算，**不抄第二份算法**（D-069 已为抄第二份链算法付过钱）。

**裁定**。这条规则**只降级到警告**，不静默、不豁免，也**不解决**「结论今天是否仍然成立」——
后者属 §1.1 ① ② ④ 三关，是人的判断，脚本判不了。**不得因本条存在而降低验收方的抽查。**
两条路（重算链 / 本条）都留痕，本条选**不销毁保证**的那条，并把这个选择写进台账供人否决。

**方法论**。判据改完先跑反向测试，且**控制组必须能红**：`scripts/_negtest_anchor_relocation.py` 4 组 9 项——
R1 漂移指纹在文件里任何位置都不存在 ⇒ 必须判违规；R2 指纹**被写着**在别处的锚点里、但**该行内容对不上**
⇒ 登记无效、仍判违规（**专治"信任台账写法而不当场复算"的退化实现**：只查「别处登记过」的话 R1 与 R2 会一起变绿）；
R3 同一指纹被登记**且当场复算成立** ⇒ 只警告；R4 跑真台账验退出码。
⚠️ **第一版假通过了一次**：合成夹具天生缺台账前言 ⇒ 退出码被无关噪声污染，R1/R2 是「红在了错误的原因上」；
且报告图例行里就写着「漂移·已取证」四个字，整段输出做关键词 grep **被图例满足**。
⇒ 断言必须落在**带条目号的那一行**上（`✗ C-…` vs `↷ C-…`），那比退出码更强：它问的是「那一条被判成什么」。

**落账与回滚**。台账 `C-2026-10-01-53`（链 `bb5a2a914d6a`，接 `13e2f8d7d09b`）。回滚：`git checkout -- scripts/check_claims.py`
（改码前后该文件内容见台账条目正文）。三个闸门现均 **exit 0**：`scripts/check_claims.py`、
`scripts/_negtest_anchor_relocation.py` 9/9、`scripts/_negtest_check_claims.py` 11/11、`scripts/_negtest_d069.py` 5/5。
本条同时处置了**新判据把自己锚推进漂移**这件事（改 `check_claims.py` ⇒ `C-2026-09-30-25` 的
`scripts/check_claims.py:171#39642cf2` 移到 `:209`）：处置手段就是本条规则本身，在 C-53 的锚点里把同一指纹
重新登记在新行号上 ⇒ 该条自动降为「已取证」，**同样一个字没改**。

**未闭合**。① 本条只解决「漂移的原因」，§9 #14 其余缺口一条未关（链证明不了删除 / 前言在链外 /
只约束执行方 / 条目是否被解析 / 锚点只在证据首行受检）；② 3 条「引 `file:line` 但无锚点」的既有 ⚠️
警告未因本条改变（走的是另一条分支）；③ 「已取证」这条判据**只能在锚点漂移时**发挥作用，
对**链断裂**（正文被改）仍然无能为力——那种情形现在仍按原样报违规。

---

## §83（D-120）一个模块的静默降级必须收敛到**单一出口**；普查数与修复效果无关

**缺陷**。`agent/nodes/strategy.py`（**非**禁区）里除 `except Exception:` → `return []`（D-113 形态 A /
D-114 形态 B）之外，还有第三种普查**结构上数不到**的形态：**handler 体只做一件事、且那件事是给变量赋一个
常量**（`w = 0.5` / `rj = ""` / `st = {}` / `max_visits = 3` / `scores[fn] = 0.0`）。两个普查工具都只看
「体是 `pass`/`continue`」或「体是单个 `return`」，这类赋值体两头不落。首次按此形态普查得 **23 处**，
逐条读码后确认它们与 D-110（门禁读不到依赖 ⇒ 伪造通过，fail-closed）**方向不同**：
它们的返回值是**中性默认 / 静态优质池 / 空摘要 / 排除面关闭**，不是「把坏数据渲染成一个通过」。
⇒ 按 D-113/D-116 的方向处理：**只补可见性，不改方向**。

**修法**。模块顶部（`strategy.py:23`）新增**唯一**降级出口
`_degrade(site, err, action, fallback=None, **kv)`：一条 `log.warning` 带 `site/action/err/fallback`
（铁律 14③ 三件套：显式标来源 + 产物写明缺失 + 日志），随后**原样返回 `fallback`**——
不改方向。**两轮共 49 处**收敛（第一轮 30 处形态 A/B，第二轮 19 处赋值体），
另 **4 处**只写声明注释：`:380`/`:384`（`_pick_trail` 按 bar 调用）与 `:795`（池内每个活跃因子，可数百次/轮）
**逐次告警会刷屏**（D-112 噪声比沉默更糟 ⇒ 训练所有人忽略告警），取的是中性常量，方向不变，故只声明并写明理由。

**方向逐条判读，不按计数修**（D-071）。22 对读码后落成四类，各有依据：
① **选择面/prompt 摘要读不到**（组合失败台账、已 pass 台账、审计指令、CEO 指令、组合自选块、
state_edge 摘要、两段 `return ""` 摘要）—— 缺一段 ⇒ LLM 在残缺视野上推理，
`evolve_gate._factor_code_audit` 不覆盖这些 ⇒ **显式化**，不是 fail-closed（fail-closed 会让机械避让面整体消失、吞吐归零）。
② **D-062 排除面关闭**（`burned = {}` / 隐藏名单为空 / `max_visits = 3`）—— 方向**刻意**：
误杀生成比多搜一轮贵（`:223` 原注释即如此声明），且终审 `evolve_gate._region_is_dup` 会再查一次、读不到即硬否决。
③ **中性数值兜底**（`w = 0.5` / `scores[fn] = 0.0` / `sl|tp = 0.0`）—— 0.5 是中性权重而非放宽；
`floor = max(0.030, s, 0.55*t)` 保证 0.0 也不会把止损放宽成「不设损」。
④ **排序/序列化兜底**（`spec_key`、知识条目 `stat` 失败时按名排）—— 只影响展示顺序。

**判据与自检**。`tests/test_d120_strategy_degrade_visible.py` **16 项**：
must-fail **6**（注入 CVD 读取失败 / 拒绝理由落账失败 / `factor_eval.json` 损坏 / 隔离名单读取失败 /
`combo_structure` 导入失败 / 三件套字段齐全）+ 方向与对照 **5**（健康路径零告警 ×2、
`fallback` 原样返回（同一性 + 类型）且仍可排序、结构判据健康路径无导入告警）+ 源码文本 **5**。
自检 `tools/_d120_negtest.py`：**在内存里**把源码退回 D-120 形态（AST 定位 `_degrade` 与 49 个调用点，
按**函数名**定位、`compile`+`exec` 进一次性模块并同时换掉测试模块的 `strategy` 与源码出口）⇒
must-fail **11/11 全红**、控制组 **3/3 全绿**、真树 **16/16 全绿**、磁盘 sha1 未变。

**代价（三条，都要认）**。
① **普查总数几乎不动，而"这个文件的未声明站点归零"才是事实**：A 88 / B 43 / nonconst 11 / 合计 **142** ⇒
A 88 / B 42 / nonconst 11 / 合计 **141**。两个数差**逐个对得上**（第一轮 28→1 = −27，第二轮 1→0 = −1），
但这**只证明这些站点现在会自报**（`_degrade` 带着来源串 ⇒ 普查把它重分类为 `disclosed`），**不证明方向改对了**。
⚠️ 派生后果：`tests/test_d114_bare_except_census.py` 的「已知阳性」指针原来指着
`_eval_active_entries` 的 `except: return []`，站点被修好 ⇒ **判据变瞎与站点修好在同一条测试上长得一模一样**。
已把指针改指 `universe.n_target()` 的 `except (TypeError, ValueError): return 10`（读码确认仍未声明，
按**函数名**定位），并新增反向用例 `test_d120_fixed_sites_are_no_longer_flagged`：
该文件在未声明集合里必须**为空**。**没有放宽判据，是把指针换了方向并补了对照。**
② **新判据第一版报了 23 处假红**：`ast.get_source_segment` 对 `ExceptHandler` **只回到 `except` 那一行**，
声明注释在下一行 ⇒ 「有没有声明」必然假红。已改为按 `lineno..end_lineno` **行切片**取源码。
**教训与 D-111 同源：判据量的是哪个对象，源码片段本身就是判据的输入。**
③ **`log.warning(fmt, *args)` 是惰性格式化**，`str(mock_call)` 里只有 fmt 与原始实参、
**没有渲染后的 `site=…`** ⇒ 子串断言必须先渲染。第一版 6 个 must-fail 全红在**正确的产品**上（是我自己的判据坏了）。

**方法论（新增一条，与 D-069/D-119 同族）**。`scripts/check_claims.py` 的 `line_fp` 是**剥空白后行内容**的
sha1 前 8 位 ⇒ **逐字相同的行共享同一指纹**。D-120 把 `except Exception:` 批量改成
`except Exception as e:  # noqa: BLE001` 之后，`strategy.py` 里这样的行 **20 → 35**，
指纹同为 `cf0ec280` ⇒ §82 的「漂移后按指纹重定位」规则**无法在其中区分**。
本轮靠**函数名**（`_normalize` 内唯一的同指纹行 = `:274`）才定位到 C-48 的锚点。
⇒ **未闭合**：指纹唯一性无任何保证；本轮**未改** `check_claims.py`（改了会把自己的锚再推漂移）。
按 §82 的先例，处置手段是**追加**新条目登记新坐标，不重写旧正文、不重算链。

**落账与回滚**。台账 `C-2026-10-01-54`。回滚：`git checkout -- agent/nodes/strategy.py`，
并删 `tests/test_d120_strategy_degrade_visible.py`、`tools/_d120_negtest.py`
（`tests/test_d114_bare_except_census.py` 的指针改动随该提交一并回退）。
`strategy.py` **不在** `FORBIDDEN_FILES` ⇒ 本轮**无需** `guard.grant()`，也无需改 `test_knowledge.py` 的两份清单。
**本条同时处置了 D-118 那次自推漂移的另一半**：`daily_report.py` 的 8 个锚点不受影响（不同文件），
而 `strategy.py` 的 16 个锚点因本补丁整体下移（2055 → 2086 行），由 §82 规则降为「已取证」，
新坐标在 C-54 一次性登记。

**未闭合**。① 指纹逐字相同的行无法重定位（见上，35 行共用 `cf0ec280`）；
② 全仓形态 A **88** + 形态 B **53**（silent_const 42 + nonconst 11）**一条方向分析都没做**，**禁止按计数批量修**（D-071）；
③ 本条只在 `strategy.py` 落地，其余文件（含 `evolve_gate.py` 6 处、`stats.py` 6 处）仍是原状；
④ 判据 `test_no_undeclared_empty_handler_remains` 只覆盖**单语句** handler，
多语句 handler 里的静默子路径仍不在判据内。

## §84（D-121）自愈必须先补被依赖的数据；**并且本条撤销 `build_universe_schedule.py` 的零改动边界**

**现象**。2026-10-01 05:41Z 起生产连续告警「宇宙排程重生成失败（闸门 7 自愈失效）」，
`universe_regen.RegenError: 重生成后 bucket_at(…) 仍不可用: 时刻 … 超出宇宙排程覆盖范围（末桶到
2026-10-01T00:00:00+00:00）」；`state.json` 的 cycle 停在 3755，最新策略产物 `strategies/c3754.json`。

**根因是两条独立缺陷，任何一条单独存在都足以让自愈永远失败**（只修一条 ⇒ 今天仍然停摆）。

① **没有数据刷新路径**。`state/universe_schedule.json` 是 `scripts/build_universe_schedule.py` 的产物，
而该生成器是 `data/universe_1d/1d/*.csv` 的**纯函数**；那批 CSV 是**一次性产物**
（`manifest.generated_at=2026-09-18T08:35:53`、107 个标的的末根 K 线全部停在 `2026-09-18`）。
全仓**没有任何代码**写 `data/universe_1d/1d/*.csv` ⇒ 输入恒定 ⇒ 输出恒定 ⇒ 末桶恒为
`2026-10-01T00:00Z` ⇒ `ensure_coverage` 每次都重算出同一个排程、每次都验不过、每次都
`log.error` + `notify.alert_error` + `raise RegenError`（**fail-closed，方向正确**：拒绝沿用过期宇宙静默运行）。
② **月网格把 `t1` 定死在下个月 1 日**。`t_list = month_starts(global_last, …)`、`t1 = next_month(t0)`
⇒ **即使数据补到 09-30**，最后一个 `t1` 仍只到 `2026-10-01T00:00Z`，落后 now 约 5 小时 ⇒ 照样失败。

**算术（已核）**。数据补到 09-30 ⇒ 追加的 `t0=2026-10-01` 桶取窗口 `[2026-09-01, 2026-10-01)`
（30 天 ≥ `need = int(lookback_d × min_coverage + 0.9999) = 27`）⇒ 末桶 `t1 = 2026-11-01`
⇒ `bucket_at(2026-10-05)` 可解析。生产实测：刷新后 `new_end=2026-11-01T00:00:00+00:00`，
`coverage_gap={}`，`manifest` 的 `last=2026-09-30 / ok=107 / failed=[]`。

**修法（三处，缺一不可）**。
① **新增** `scripts/universe_1d_refresh.py`（**非**禁区）：从每个 CSV **最后一根 bar 所在日（含）**向
Binance `fapi/v1/klines` 增量取数并 upsert，**只追加不重写历史**；半截 bar（`ts + 1d > now`）直接丢弃，
已存在的半截 bar 靠「从最后一根含它」被覆盖修正（生产实测「追加 1284 根、覆盖 81 根」）；
429 退避、**418 立即中止且不碰任何文件**、同目录 `.u1d.*.csv.tmp` + `os.replace` 原子替换。
`agent/universe_regen._regenerate` 在构造 builder 命令**之前**先跑它（顺序由判据钉死），
失败**只 `log.warning` 不中止**（数据旧 ≠ 不能重生成，由生成器自己 fail-closed 报错）。
② `build_universe_schedule.py`：**在 `if not t_list: raise` 之后**追加一个
`extra_t0 = next_month(global_last)` 的桶（两个 `None` 守卫），仍走**同一个** `build_bucket`
⇒ 硬性 no-lookahead（`max_used + TF_DELTA[1d] <= t0`）与 `selfcheck` 的 `qualified` 要求**一字未动**；
构造失败**不静默**：`coverage_gap["YYYY-MM"] = str(exc)`，且 `main` 打印
「⚠ 覆盖空洞 : N 个追加再平衡日构造失败（引擎在该月末 t1 之后会停产）」及逐月原因。
③ `agent/universe.py` **零改动**（`bucket_at` 的越界抛错语义、fail-closed 方向全部保留）。

**★ 撤销 `build_universe_schedule.py` 的零改动边界（`bug_fix_log.md:1704` / `:1969` 的「M1/M2 已闭，#4 ⛔」
/「M1/M2 冻结」，本条正式作废该条、只保留 `agent/universe.py` 的零改动）**。
理由三条，都不是「方便」：
① 那条边界的**目的**是锁住 M1/M2 刚冻结的点时口径不被随手改，而本条的改动**没有触碰口径**——
它只多构造一个桶，`build_bucket` 的选池、no-lookahead 与 `selfcheck` 全部复用；
② 拒绝它的后果是**引擎在每月最后 1 天停产**（末桶 `t1` = 当月 1 日 0 点 ⇒ 当月 0 天覆盖）
⇒ 一个纯 PIT 正确性的边界会变成**可用性事故**，这正是 D-110 讨论过的那类取舍；
③ 边界若保留，正确修法会退化成「手工改 `state/universe_schedule.json` 的 `t1`」——
**那才是真正的口径篡改**，且会让排程的 `t1` 超过数据支撑范围（D-117「空与读不到不得混同」同族）。
⇒ 判据 `tests/test_d121_universe_selfheal.py:1` **13 项**，其中 `test_10` 是 **no-lookahead 的性质判据**
（不是回退探测器）：断言任何桶的 `max_bar_ts + 1d <= t0`；
`test_11` 是**反向对照**（数据停在 09-20 ⇒ 构造失败并落进 `coverage_gap` ⇒ 不许悄悄放行）。

**既有实现的取舍（诚实记录）**。仓库里早就有 `scripts/fetch_universe_1d.py`（同 `BASE`/`UA`/`PAGE=1500`，
同样写 `<out-dir>/<tf>/<SYMBOL>.csv` 与 `manifest.json`），**本条是查它之后才写的**，不用它的理由是
它自己的纪律写着「**intended to be pointed at a scratch dir such as /tmp/… so the production data mirror
is left untouched**」「touches no repository file」⇒ 让它就地写生产数据镜像是**违反它自己声明的边界**，
且它是**全量重下**（每标的 1,840 根）而不是增量 ⇒ 闸门 7 每 30 天跑一次全量重下没有必要。
⇒ **未闭合**：三个文件重复了同一组 `BASE`/`UA`/分页常量，未统一（跨文件抽取属独立重构，不夹带）。

**代价（三条，都要认）**。
① **闸门 7 现在会真的联网**。原先它只跑本地生成器；刷新失败**不中止重生成**，只
`log.warning("[UNIVERSE-REFRESH-MISSING|FAIL] …")` ⇒ 失败时仍会撞生成器的 fail-closed，
**方向正确**，但**告警面多了一个来源**，且 `418`（Binance 封禁）会让它连续失败直到解封。
② **刷新把 `manifest.json` 改写成新格式**（新增 `refreshed_at`）——该文件是 C 类运行态，判据
`test_zz_no_writes_to_runtime_dirs` 会看到它被改；生产实测刷新确实重写了它（属**预期**）。
③ **本条的判据会向 C 类运行区写**（刷新器是真代码），因此必须**全部用临时目录 + 假 opener**，
禁止连真网；判据自检 `tools/_d121_negtest.py:1` 用**内存回退**三个目标文件并断言磁盘 sha1 未变。

**落账与回滚**。台账 `C-2026-10-01-55`；生产 tag `d121-pre-selfheal`（改前提交 `96fe928`）；
备份 `backups/d121_predeploy_20261001/` + `MANIFEST.sha1`。
回滚一行：`git checkout d121-pre-selfheal -- agent/universe_regen.py scripts/build_universe_schedule.py &&
rm -f scripts/universe_1d_refresh.py`（两个测试/自检文件无代码即惰性）。
⚠️ 回滚会**让引擎重新停在 2026-10-01T00:00Z**，因为根因①的数据会再次停摆——
**回滚不是无害操作**，这是「fail-closed 正确但不可用」的必然代价。

**未闭合**。① 零改动边界只撤销了 `build_universe_schedule.py` 一项，`bug_fix_log.md:1704/:1969`
两处旧表述**未回改**（append-only 纪律，以本条为准）；② 刷新器与 `fetch_universe_1d.py` 的常量重复；
③ 判据只覆盖 1d 单 tf；④ 刷新的**幂等性**只在单测里验过（第二次刷新无新增），未在真机量过重复触发闸门 7 的成本。

---

## §85（D-122）审计节点**不得自造事实**：分区后再下处置、扫描数从实测取、金丝雀带分母

**授权来源**。2026-10-02 系统自身 LLM `audit` 节点的告警（`evolution/daily_audit.json` 末条
cycle 3927、verdict `alarm`）＋验收方「我只管结果，核实并修复」。本条只裁定**报告面的诚实性**，
不裁定任何研究面（研究归系统自己，见 §1.2 与 D-013）。

**裁定一：分区后才可下处置。** `evolution/factor_eval.json` 的 `high_correlation_pairs` 是
**全表**共线对，**横跨活跃池与已下线桶**。审计节点此前**原样取前 4 条**印成「活跃池内 N 对…
（建议去重/暂停次优因子）」。⇒ **必须按 `active_factors` / `dropped_redundant` /
`dropped_inactive` 三桶分区**：池内对才可建议去重；池外对**禁止**建议，且**禁止**对已下线因子
下达暂停/去重处置；桶归属不明的对必须**明说口径不明**，不得计入活跃池口径。
**依据**（2026-10-01 04:36 生产产物，108372 B）：`high_correlation_pairs` **32 对，池内 0 对**；
`causal_test_plugin_v1..v8` **0 个在 `active_factors`、8 个全在 `dropped_redundant`**。

**裁定二：扫描覆盖数一律从产物解析，禁止硬编码。** 此前汇总行硬写 `853`，而**同一段落**里
T9a 的实测值是 `854` ⇒ **同一段文字自相矛盾**。⇒ 覆盖数用 `re` 从 T9a 行解析，解析不出来
就不许打印该数字（D-112：噪声比沉默更糟；D-117：空 ≠ 读不到）。

**裁定三：金丝雀的点估计必须带分母与分辨率。** `sens=1.0 / spec=1.0` 在真机是
**12 只前视 / 4 只干净** ⇒ 特异度 1.0 实为 **4/4**，分辨率 0.25。
⇒ 通过分支必须写出分母与「小样本下不构成门禁有效的证明」。**不得拿点估计当门禁**（§1.2）。

**裁定四（读不到 ≠ 读数为 0）。** `factor_eval.json` 缺失/损坏时，日报必须打
「因子池监控不可得：<原因>」，**不得**输出「活跃因子 0 个」或「无高相关对」，并
`log.warning("[FACTOR-POOL-READ-FAIL] …")`。这是 D-117 在审计面的同一条纪律。

**消费方（§1.1 第①关，已 grep）**。`daily_audit.json` 的**唯一活消费方**是
`agent/nodes/learn.py:103` —— 它把上一条审计的 `observations` / `recommendations` 各取前 3 条
拼进**下一个研究主题的 prompt**（另 12 处 grep 命中全在 `trading/deploy/*` 历史备份目录，
不是活代码）。⇒ 那句「建议去重/暂停次优因子」会**直接改写研究议程**，不是只读给人看的措辞。

**明确拒绝的三条指令**（alert 自己给出的处置建议）。① 「保留 `causal_test_plugin_v1@15m`
作临时代表，v2-v5 保持暂停」——`v1` **0 个在 `active_factors`**，8 个全在 `dropped_redundant`
⇒ 这是在**指派一个早已被判冗余下线的测试夹具**当生产代表。② 「加同簇互斥 + 组合构建器总权重上限」
——针对的是「池内 37 对」这个**不存在的问题**（真实池内 0 对，32/32 都在池外，其中 28/32 涉及
那 8 个夹具）。③ 「按 PIT 滚动窗口把 |IC|<0.005 的因子自动暂停」——`factor_eval.json` 的
`governance` 里 `ic_threshold: 0.005` **已经实现了**（同块还有
`correlation_threshold: 0.85` / `max_active_factors: 25`），**不是新发现**；
且 `active_factors` 的条目**没有 `rank_ic` 键**，低 IC 分支读到的 `abs(rank_ic)` 恒为 0.0
⇒ 该 LLM 拒绝编造 |IC| 暂停名单是**克制，不是缺陷**。同理**拒绝**冻结晋级/上线与删除 15 个夹具
（那会改动研究面与 DSR `n_trials`，是系统自己的活，§9 #1：**继续调门禁是错的方向**）。

**裁定五（本条的判据必须自己钉住自己）。** 判据 `tests/test_d122_audit_report_integrity.py`
**27 项**；自检 `tools/_d122_negtest.py` 用**内存回退**四步：R1 must-fail **15/15 全红**、
R2 控制组 **10/10 绿**、R3 真树整模块 **27/27 绿**、R4 磁盘 sha1
`d0273f0a0aea3e88e997b729b34cc90da6da703c` 未变。⚠️ **控制组在回退树上也得绿**——
本轮据此拆了 2 条误分类的用例（`test_large_n_*` 与 `test_partition_*`）。
**R1 绿 = 判据有洞，不是判据的证明。**

**附带修复（D-121 遗留，写着「零写入」的那句当时是假的）**。
`tests/test_universe_regen.py` 的 9 条用例没有任何一条断言刷新器行为，但它会经
`universe_regen._refresh_data` 拉起**真实** `universe_1d_refresh.py` 子进程、以
`config.D_DATA` 真路径作 `--data-root` ⇒ 单测里**真联网刷一遍**并改写真
`data/universe_1d/manifest.json`（实测全量后该文件 `generated_at=2026-10-02T00:45:31Z`）。
这正是闸门 15 那条红的写者之一。⇒ 打 temp 桩 + 补一条钉死桩位置的用例。
**实测效果**：该模块在闸门 15 口径下 `diff=0`（修前单模块跑 **370.0s**、写脏 1 个文件 ⇒
修后 **0.8s**、零写入）。**顺带说明**：`data/crypto_perp/15m/BTCUSDT.csv` 的写者**仍未定位**
（逐模块法对「依赖跨模块状态」的写者是瞎的，这一条**不得**据此断言「没人写」）。

**回滚**。生产 tag `d122-pre-audit-report`（改前提交）；备份
`backups/d122_predeploy_20261002/` + `MANIFEST.sha1`。
一行：`git checkout d122-pre-audit-report -- agent/nodes/audit.py tests/test_universe_regen.py`
（回滚会把那 4 条自造事实的措辞与本条附带修复一起退回去；判据与自检文件无代码即惰性）。
⚠️ 回滚**只退措辞，不退数据**：被误处置的因子不会因为回滚而复活（那是生成侧的活）。

**未闭合**。① 「池内 0 对」只对 2026-10-01 04:36 这一份产物成立，下一份产物若池内真有高相关对，
本条只是把问题推后；② `learn.py` 实际 prompt 内容**未在真机读过一次**，「改写研究议程」按推断记；
③ T9a 的 `854` 按字面取用（该行自陈「扫描文件数=854」），**未独立复算**扫描集合；
④ 审计节点落账时 `audit.py` 增一行 `import re`，把旧 107 行推到 108 行 ⇒ 已按 D-119 重锚
`C-2026-09-30-05`（:107 → :108，内容指纹 `bb6f5bc7` 未变）并自该条起重算全部链值。

---

## §86（D-124）「近 30 天」必须可答：行级时间戳 + 跨裁剪永续日聚合 + 产出面渲染

**缘起**。验收方 2026-10-17 问「看一下近期 30 天产出，有没有正向收益的」。
该问题在**试次级口径**上**结构性不可答**，且不是数据缺失，是三处缺口叠加：
① 台账每行**没有时间戳**（按日聚合在物理上做不到）；
② 台账有**保留窗**（`DSR_LEDGER_MAX_RECORDS=60000` / `DSR_LEDGER_RETAIN_RECORDS=20000`
⇒ 真机 37,504 行只覆盖 **2.23 天**，`n_pruned=244,152`）；
③ `stats.collect()` 与日报 payload **没有任何产出面读数**。
⇒ 观测面缺三件东西：**行级时间**（可聚合的前提）、**跨裁剪保留**（可回溯的前提）、
**消费出口**（可见的前提）。缺任一件，「近 30 天」都只能靠人数文件 mtime 与环形审计。

**裁定一（新增栏不得改既有栏）。** `collect()` 只**追加**第⑨⑩栏（`**_d124_columns()`），
既有各栏一个字未改；日报只**追加**两栏 prompt 键（`J_近30天试次级读数` / `K_近30天产出面`）。
铁律 10 的物理分栏不得跨类取值：两栏**均标「非24h」**，且**只委托** `stats` 的两个 digest，
`daily_report` **不自建判据**。

**裁定二（「没记」与「没赚」必须分开）。** 三腿读数一律区分**缺失 / 损坏 / 空**：
日聚合按 `YYYY-MM-DD` 建键，**没有这一天**与**这一天 0 条**不得混同；
`config.D_DELIVER` 按 `exists/empty/unreadable` **三态**报；`evolution/audit.json`
读不到时**说读不到**，不得渲染成「30 天没动作」。这是 D-117 第三类盲区
（`state.read_json` 对不存在/损坏/权限错同回默认值）在本条的落地。

**裁定三（旁路永不阻断主链路）。** 日聚合是**旁路**：`_rollup_update_safe(rows)` 捕获一切异常、
`log.warning` 点名、**原样返回**，不改变 `record_results` 的返回与退出语义。
依据：聚合是**观测**，观测坏掉不得让研究吞吐归零（与 D-112「噪声比沉默更糟」同一条推论）。
反向的一条同样承重：**聚合跨裁剪保留**——行被裁掉不再等于那一天的读数消失
（这是本条对验收方那个问题的回答基础）。

**裁定四（A 类文件的改法收敛为「单行替换 + 末尾追加」）。** A 类文件带**行位锚点**
（`docs/claims_ledger.md` 以 `path:LINE#fp` 记录证据坐标；本轮现测坐标数
`trials_ledger.py` **33** 处、`stats.py` **24** 处、`daily_report.py` **9** 处，
同一文件的两种路径写法合计）⇒ **中途插行 = 让已记录的证据失效**。
本轮第一版改法正是中途插行，被 `scripts/check_claims.py` **当场报出 12 项锚点漂移**；
同一批改动还被 `tests/test_passive_baseline_digest.py::test_04`（`trials_ledger.py` 的
**行数守恒闸门**）报 `844 != 638`。⇒ **改 A 类文件的合法姿势只有两种**：
① 对**未被锚定**的行做**单行内容替换**；② **文件末尾追加**。
需要新代码就用**模块级追加 + 末尾函数**（本轮 230 行 / 约 470 行 / 61 行都是这么落的）。
守闸门**不许放宽**：行数闸门由 638 改 868 时**同时加严**——新符号必须**只**出现在 `lines[638:]`，
两处落点逐行钉死。

**裁定五（本条的判据必须自己钉住自己）。** 判据
`tests/test_d124_trials_daily_rollup.py`（**16 项**，含一条 must-fail：**裁剪后聚合仍在**、
一条 `assertLogs` 钉死旁路失败被点名、一条钉死纯标准库）
+ `tests/test_d124_research_output_wiring.py`（**19 项**，含「没记≠没赚」「损坏≠缺失」
「不自行裁定阈值」「越窗 validate 不得计入」）+ 自检源码文本锁。
⚠️ **代价与定位**：本轮两条既有机制各挡下一次（锚点漂移 12 项、行数守恒 `844 != 638`），
**都发生在我事后自查之前** ⇒ 这**证明机制有效，不证明我没犯错**。

**她问的那个问题的答案（2026-10-17 实测）**：**正收益读数大量存在，通过终审的一条都没有。**
- 终审面（**全量普查**）：30 天窗 **350** 条动作 = 344 `reject` + 3 `inplace_propose`
  + 3 `strategy_factor_reject` + **0 `validate`**；全史唯一一次 `validate` 是 **2026-09-10**；
  `validated.json=[]`、`state.validated_count=0`、population 10 条**全为 `candidate`**。
- 交付面：`策略产出/`（`config.D_DELIVER`）最新一件 **2026-09-12 07:39** ⇒ **35 天零交付**。
- 人口面（**搜索读数，不是终审判决**）：快照 10,931 份，30 天窗 **10,490 份 / 104,886 行**，
  其中 **6,981 个不同候选**满足 `oos_sharpe>0 ∧ oos_trades>0`；逐轮最好 `oos_sharpe`
  中位 **1.562** / p90 **3.280** / 最大 **7.388**。
- **反证一并列出**：`backtests/*/results.csv` 的「正收益」是**选择伪影**
  （`-ctrl` 240 目录 mean +0.369 / 64.8% 为正，非 ctrl 11 目录 mean −1.344 / 10% 为正）；
  试次级 30 天窗**覆盖率仅 23.8%** 且有一个 **23.05 天**空洞（2026-09-18 17:04 → 2026-10-11 18:10）；
  6 次 `[DSR] cyc=` 门禁**全部否决**（p 0.966–1.000 vs `E[maxSR]` 5.46–5.72）。

**回滚**。改码前提交（本地 `529a7e0`）⇒ 一行：
`git checkout 529a7e0 -- agent/trials_ledger.py agent/stats.py agent/daily_report.py`
（生产侧 `guard.grant()` 授权项到期即失效）。`evolution/trials_daily.json` 是 C 类产物，
删掉即回到「无日聚合」，**不影响主链路**；回滚**只退代码**，已进该文件的按日读数**不退**
（退代码后无人读它）。

**未闭合**。① 日聚合**自 2026-10-17 起算**，历史按日读数**不可回填**（对应行已裁剪）
⇒ 本条那句「结构性不可答」对**今天**仍成立，须等 ≥30 天自证；
② `trials_ledger.py` 与 `stats.py` **不在任何 D-006 锚清单内**（两份清单各 12 个文件），
本轮**刻意不扩**（扩清单要连改两份 + 重登记 md5，属独立立项）；
③ `population_oos` 腿是**抽样**（`max_snapshots=200`），与全量普查**不可直比**；
④ `(n_pruned + 文件行数)` 与 Welford `n` 的 **+4,056 缺口未解释**；
⑤ 部署后生产**首个十三段日报未观察**。

---

## §87（D-125）「加速」的正确定性：**先修生成侧、再谈吞吐**；休眠 5s→0s；免费档已死、主链回切付费档

**缘起**。验收方 2026-10-17 令：「让线上加速，不要有任何休眠了」。

**裁定一（「0 休眠」必须真的可达）。** `main.py:46 ceo_sleep_seconds()` 旧实现有两处结构性封堵：
`s = int(rec.get("sleep_s") or CYCLE_SLEEP_S)` **把显式 `0` 当假值吞掉**；`if 5 <= s <= 3600:`
**下限硬写 5s** ⇒ 即便运维文件写 0 也无效，**「不休眠」在结构上不可达**。
⇒ 改为 `rec.get("sleep_s", CYCLE_SLEEP_S) or 0` + `if 0 <= s <= 3600:`（**两次单行替换，行数不变**），
`evolution/ceo_sleep.json` 置 0。**缺失/非法仍然回退 config 默认**（失败安全保留），
**删掉 json 即回 5s**（一键回滚）。⚠️ 这不是「优化」，是**把不可表达变成可表达**：
一个无论如何都写不进去的设置，其纪律约束是假象。

**裁定二（加速的定义：单位时间的**有效**产出，不是循环次数）。** 本轮排查同时查出
**LLM 腿已全线死亡**：D-073（用户令）把 11 角色钉在免费档 `space-bunny-free`，而 OpenCode
**已把免费档对非 OpenCode 客户端关闭**（三个免费模型实测 403 `FreeTierError`；付费档
`/zen/go/v1/` + `mimo-v2.6-flash` 实测 **200/3.9s**）。现场后果：`llm_circuit.json` `streak: 37`、
4 小时窗 **651 条**「主链熔断且备用不可用」、`worker_pipeline` 明写**候选由硬编码默认值兜底**、
`analyze` 落 `fallback`。**⇒ 带死生成器的「速度」是负价值**：每一轮多记的都是同一个默认候选，
而台账每加一条 `n_trials` 就把 DSR 门槛 `E[maxSR]` 往上推（D-104）——**跑得越快，门越难过**。
故本条**先修生成侧**（回切付费档），再谈吞吐。

**裁定三（回切付费档 ≠ 改主意，是执行已记载的预案）。** §9 #16 原话：免费档「**无公布到期日**……
**不可作长期依赖**，须有付费档回退预案」；`config.py:226` 也把付费画像留作**一键回滚点**。
本条执行的就是那份预案。**零代码改动**：`config.py:363 _detect_provider()` 本就支持
`LLM_PROVIDER` env 显式覆盖 ⇒ 走 systemd drop-in。
⚠️ **systemd 陷阱（实测踩过）**：`EnvironmentFile=` 在 `Environment=` **之后**生效，
而 `agent.env:10` 写着 `LLM_PROVIDER=zen_space_bunny` ⇒ **只加 `Environment=` 压不住**，
必须再追加一个**读序更晚**的 `EnvironmentFile=`。**key 一个字未动**（`sha1[:16]=96cf94c47e5b6a1e`）。

**裁定四（探针自身会改变被测对象——又一次付费买到）。** 本轮第一次端点探针用 urllib 默认 UA，
三个端点**全部 403 `error code: 1010`**（看着像整站被 Cloudflare 封）；而 `llm.py:97` 的注释**早就写着**
「CF 对 `/zen/go` 路径按 UA 拦截，urllib 默认 UA 会 403」，生产用的是 `curl/8.0`。
⇒ **换 UA 重探才拿到真结果**（`MissingSessionID` / `FreeTierError` / `200` 三种各归其位）。
**结论：凡「探针报死」，先问「我的探针像不像生产」**（与 §1.1 第③关同源）。

**代价与实测（必须认）**。休眠占墙钟实测量：休眠 5s 段 **n=102 轮，mean 用时 115.9s** ⇒ 休眠 ≈ **4.1%**。
回切付费档后单轮明显变慢：**「LLM 死+休眠 0」n=7 mean 75s** vs **「LLM 活+休眠 0」n=2 mean 258s**
（**n=2，小样本，不得当结论**）。慢的来源可见：`ARK_REASONING_ATE_BUDGET (mimo-v2.6-flash)
role=supervisor: reasoning=31894字 max_tokens=8000 effort=high -> retry 同预算+reasoning_effort=low`
（D-065/D-081 对因机制照常工作，但 180s 超时 + 重试是实打实的墙钟）。
**没有动的三处等待，逐条给理由**：① `data.py` 分页节流 = 交易所限频合规；② `main.py:119`
节点失败退避 = 去掉会 crash-loop 烧预算；③ `UPTIME_LIMIT_MIN=110` 自回收 = 防内存膨胀
（每 110 分钟 ~10s ≈ 0.15%）。`生态位休眠代数`/`greenhouse_quota` 是**研究侧反停滞机制**、
不睡墙钟——**「休眠」这个词在本仓有两种含义，本条只消掉了「睡墙钟」那一种**。

**验证**。生产 cycle **12357~12365 连续 9 轮**日志 `休眠 0s`；`llm_circuit.json` 由
`streak:37/open_until:1792197982` → **`streak:0/open_until:0`**；日志出现
**`BACKUP_PROBE_OK 主链恢复，熔断关闭`**；`c12364-analysis.json` 的 `_meta.source` 由 `fallback` → **`llm`**；
随后 10 分钟窗 `FreeTierError=0`、`主链熔断=0`、`流水线降级=0`、`OC_CLI_FAIL=0`；
本地全量 **Ran 1228 / OK（exit 0）**；对账 **A 漂移 0 / 缺失 0 / A 类未提交 0**。
判据 `tests/test_d125_sleep_override.py` **7 项**（探针**子进程 + `TRADING_HOME` 临时目录**，
**不在进程内 import main**——`main.py` import 期就 `setup_logging()` 会真写运行态 `logs/`，
闸门 15 抓过同类事故）。⚠️ **判据第一版报 6 处假红，两次都是「判据量错了对象」**：
默认值取的是测试进程的（本机 `agent.env` 写 `CYCLE_SLEEP=900`，生产实测 5）⇒ 改成拿**被测进程自己**的；
`llm_backup` 在 import 期往 **stdout** 打一行 ⇒ 按位置取列**错位一格** ⇒ 改哨兵前缀解析。

**回滚**。三条各自独立：① `git checkout d125-pre-no-sleep -- trading/agent/main.py`；
② `evolution/ceo_sleep.json` 的 `sleep_s` 改回 5（或删该键）；③ 删
`/etc/systemd/system/trading-agent.service.d/{zz-llm-provider.conf,d125-provider.env}` +
`daemon-reload && restart`（回到免费档——⚠️ **免费档仍是 403**，即回到降级态）。

**未闭合**。① 「LLM 活 ⇒ 258s/轮」只有 **2 轮**样本，稳态待观察；
② supervisor 推理档与 `mimo-v2.6-flash` 是否匹配**未评估**（调它要改禁区 `ROLE_REASONING_EFFORT`，
且是质量/速度权衡，本轮不动）；③ 付费档成本闸（`$12/5h`、`$30/周`、`$60/月`）**本轮零观测**
（`day_toks=0`，该计数器在此路径未累加）；④ 免费档死亡是**外部政策变更**，
若付费档也变，项目**没有第三条路**（§9 #15：deepseek/commandcode 均 402/401）；
⑤ 双端 `CYCLE_SLEEP_S` 默认值**不同构**（本机 900 / 生产 5），**无任何文档记载**。

### §87 补注（2026-10-17 09:1x）：回切付费档后第一个小时实测——**supervisor 步是墙钟大头，且它不是「想太久」**

D-125 正文把「supervisor 推理档与 `mimo-v2.6-flash` 是否匹配」列为**未评估**；回切后 40 分钟内它自己撞出来了。
真机（窗 08:45~09:12）：`reasoning_effort=high` 下 supervisor **一次都没成功过**——`08:50:37
ARK_REASONING_ATE_BUDGET … reasoning=31894字 max_tokens=8000 effort=high -> retry low`，其间
**四次** `ARK_FAST_RETRY TimeoutError` + 一次 `SUPERVISOR_ARK_FAIL`，`node=strategy` **卡 16 分钟**
（`ps` 实测 `%CPU=3.2` ⇒ **在等超时，不是在算**）。
处置走 env（`config.py:327` 每个角色都读各自 env ⇒ **零代码**）：`REASONING_EFFORT_SUPERVISOR=low`。
⇒ 改完 supervisor 首次 `ARK_OK`，但**耗时仍 180.25s** ⇒ **真因是这一步的输出体量**
（8000 token ÷ 实测 ≈44 tok/s ≈ 182s），**不是推理档**。

**逐档实测（与「加速」直接对冲，必须一起读）**：休眠 5s+LLM 死 **n=102 mean 115.9s**；
休眠 0s+LLM 死 **n=7 mean 75s**；休眠 0s+LLM 活 **n=1 252s**（supervisor=low）。
⇒ **带活生成器 ≈14 轮/小时，带死生成器 ≈48 轮/小时**：**5s 休眠（4.1%）与这个量级不在一个数量级**。
**这是取舍不是回归**（§87 裁定二：死生成器下多跑轮次只会把 DSR 门槛推高）。
**未闭合**：① `supervisor=low` 仅 **1 轮**样本；② `challenger`/`compliance`(`high`)、
`council`/`ceo_review`(`xhigh`) **同源风险未测**；③ 唯一能同时要速度与质量的是**降 supervisor 的
`max_tokens`**（D-065/D-081「先降输出需求」），但截断会触发 `ARK_CONTENT_TRUNCATED` 与
**兜底模板不得进经验库**（铁律 14）⇒ **须独立回归，本轮不动**。
---

### §88 主链模型全部切换为 DeepSeek-Flash-V4.1（D-126，2026-10-17）

**授权来源**：验收方原话「线上主力模型全部切换为 DeepSeek-Flash-V4.1 v4.1 flash」（2026-10-17）。
沿用既有红线：**只换模型名，不换 url、不换 key**（端点仍是 `/zen/go/v1/chat/completions`，凭据仍是
`LLM_API_KEY`，`sha1[:16]=96cf94c47e5b6a1e` 一字未动）。

**裁定一（端点的真名是裸名——命名空间名是另一个字符串）。** Zen 端点只认 `deepseek-v4.1-flash`；
commandcode 画像里的 `deepseek/deepseek-v4.1-flash` **不是同一个东西**，写错即 `400 unsupported_model`
（D-058/D-073 的"别混"警告这次是**正面用法**）。`/zen/go/v1/models` 实测在售清单里确有
`deepseek-v4.1-flash`，故本条**不需要新端点、新凭据、新预算档**。

**探针实测（2026-10-17 生产，同一把 key / 同一端点 / 与 `llm._chat_ark` 逐项相同的请求头：Chrome UA +
`x-opencode-session`，D-059 的会话头）**：

| # | 模型 | 请求 | HTTP | 耗时 | finish | 正文 | reasoning | 结论 |
|---|---|---|---|---|---|---|---|---|
| 1 | `deepseek-v4.1-flash` | 短 prompt / low / 3000 | 200 | 1.96s | stop | 4 字 | 71 字 | 可用 |
| 2 | `deepseek-v4.1-flash` | 短 prompt / 不传档 / 3000 | 200 | 1.61s | stop | 4 字 | 52 字 | 可用 |
| 3 | `deepseek-v4.1-flash` | 7.9k 字重 prompt / low / 3000 | 200 | 9.69s | stop | 365 字 | 2355 字 | 可用 |
| 4 | `deepseek-v4.1-flash` | 7.9k 字重 prompt / **high** / 8000 | 200 | 22.82s | stop | 426 字 | 10346 字（3992 tok） | 可用 |
| 5 | `deepseek-v4.1-flash` | 7.9k 字重 prompt / **high** / **3000** | 200 | 19.12s | **length** | **0 字** | 9194 字 | **截断空正文** |
| 6 | `mimo-v2.6-flash`（旧主链） | 短 prompt / low / 3000 | 200 | 5.28s | stop | 4 字 | 51 字 | 对照 |
| 7 | `mimo-v2.6-flash-free`（旧 light/池首位） | 短 prompt / low / 3000 | **400** | 0.57s | — | — | — | **"Model is unavailable"** |

**裁定二（顺手摘掉一处**潜伏**陷阱——并纠正我自己第一版的机制判断）。** 探针 #7 实测旧画像的 `light`
与 `pool[0]`（免费名 `mimo-v2.6-flash-free`）在 go 端点**根本不服务**（400）。
⚠️ **但它不是"活的故障"——第一版写成"主链一失败就跳进必然失败的池"，那是错的**：`llm.chat()` 在
Ark 失败后**从不迭代** `pool`（局部变量 `pool` 只被赋值、**从不被消费**；2026-09-18 zen 摘除后的
路径是 Ark 重试 → OC CLI → `raise LLMError`，见 `llm.py:754-755`）⇒ 该池**在现行路径上是死代码**，
免费名的危害是**潜伏**（任何未来的池消费者、或恢复 `_chat_direct` 式轮换，都会踩到它），而不是当时的
产线故障。**这条修正是 §1.1 第②关（普查）的现场应用**：原断言"影响面 = 主链失败路径"，
grep 消费方才发现**该类没有消费方**。本轮仍把池值改为 `["deepseek-v4.1-flash", "mimo-v2.6-flash"]`
（同端点实测 200），但理由只剩两条：① 去掉潜伏陷阱；② 让配置说实话（`light` 键在现行路径**同样不被
消费**——light 主路径直接用 `ARK_MODEL_WORKER`，见 `llm.py:654`）。

**裁定三（D-125 未闭合③正式作废：「supervisor `max_tokens` 8000→3000」不可行）。** 探针 #5 实测
`high` 档 3000 预算 = `finish=length` + 正文 0 字（reasoning 独吞 9194 字）；且 `llm.py` 对 supervisor
本就有 **5000 地板**（`max(max_tokens, 5000)`）⇒ 该杠杆**同时被实测与实现否掉**，不再作为候选优化。

**改法与纪律**。`config.py` 的 `opencode_go` 画像 **12 个模型位单行替换**（10 角色 + light + pool 首位），
**行数 1008 → 1008 不变** ⇒ `config.py` 的行位锚点零漂移（D-124 那次中途插行曾报 12 项锚点漂移，
本次是那笔学费的直接回收）。禁区文件走 `guard.grant(scope=["config.py"], ticket="D-126")`，
`expect_md5=b8829701bb09a80a8006b6bb3de34c55`，授权 24h；部署顺序照 §5：**部署 → grant → 提交 → 重启**。
机械锁 `tests/test_d126_model_switch.py` **7 项**：正控（10 角色 + light + pool 首位 = 主链模型）、
端点名形式（opencode.ai 必须裸名 / commandcode 必须命名空间名）、免费名禁令、
3000 地板与超时档关键词必须覆盖主链模型、**反控**（端点真在售但未登记的名字必须被判"未覆盖"）、
池派生一致性（**子进程 + `LLM_PROVIDER=opencode_go`**，因为双端活动画像都不是它 —— 按"活动画像"
写会在两端同时被 skip，那是 D-099「判据在出问题的那台机器之外恒绿」的形态）。

**实测效果（真机，双窗对比；同一端点、同一 `reasoning_effort=low`、同一 key）**：

| 指标 | 切换前（mimo，09:02~09:31 + 4.5h 窗） | 切换后（ds41，09:31:43~09:50） |
|---|---|---|
| `ARK_OK` | 4.5h 窗 55 次 | **19 分钟 49 次**（worker 45 / supervisor 4） |
| `SUPERVISOR_ARK_FAIL` / `ARK_RETRY` / `ARK_FAST_RETRY` | **40 / 43 / 7** | **0 / 0 / 0** |
| `OC_CLI_FAIL` | 0 | 0 |
| worker lat（3000 预算） | 3.2~8.8s（n=12） | 1.3~**44.8s**（6 次 ≥24s） |
| worker lat（6000 预算） | 16.2~45.3s（n=8） | 3.4~26.4s（n=13） |
| supervisor lat（low） | 15.7~**180.3s**（n=4） | 20.8~38.4s（n=4） |
| `ARK_CONTENT_TRUNCATED` | **0** | **1**（worker/low：reasoning 5466 字 → 正文 904 字截断） |
| `ARK_REASONING_ATE_BUDGET` | 1（supervisor/high） | **1**（worker/low：reasoning 5153 字 → retry 3420 + **超时 90→300s**） |
| 单轮用时 | 195 / 321 / 252 / 264 / 279s | 125 / 269 / 492 / 231s |

⇒ **诚实读数三条**：① **LLM 腿修好了**（失败类全 0、19 分钟的成功调用数是此前 4.5 小时的量级）；
② **单轮墙钟没有量级改善**——切换后的分解是 LLM 调用链（每轮约 10 次 × 1.3~45s）+ `strategy` 55~90s +
`backtest` **72~108s** + `analyze`/`evolve` 20~38s ⇒ **回测与策略生成的计算才是墙钟大头**，
换模型动不了它；③ **新模型在 low 档比 mimo 更能烧 reasoning**（同预算下 mimo 的 3000 档实测
3.2~8.8s 全部成功，ds41 出现 24~45s 的近撞线与一次真实撞线）⇒ **3000 地板对它偏窄**，这是**新增的
失败模式**，恢复机制（D-065 对因重试）有效但一次最贵 +210s（90→300s）。

**回滚**（两级，都不动 url/key）：① **即时**（10 个角色）——在 drop-in
`/etc/systemd/system/trading-agent.service.d/d125-provider.env` 加 `ARK_MODEL_*=mimo-v2.6-flash` 后
`daemon-reload && restart`（该文件读序晚于 `agent.env`，D-125 已验证）；② **完整**（含 light/pool）——
`git revert` 本地 D-126 提交 + 生产 `59cfeb4` 后重新部署（`config.py` 的 md5 会回到 grant 之外，
故回滚后须重跑 `guard.grant()` 或让授权自然过期）。

**未闭合**：① **3000 地板对新模型偏窄**（实测 1 截断 + 1 预算墙 + 1 条 `LIGHT_ARK_FAIL 无正文`
reasoning=5742 字 ⇒ light 路径也中招）；修法两条路——**抬地板**（`llm.py` 禁区，且抬地板只抬上限、
模型自然 stop 时不多烧，但撞线样本会变多）或**降推理需求**（铁律 14 的对因条款：先降输出需求，
不是加预算），**须独立取证后再动**；② supervisor 仍是 D-125 的 `REASONING_EFFORT_SUPERVISOR=low`
（env，零代码）——它现在是**与 D-074 角色表唯一的偏离**；`high` 在新模型上探针可用（22.82s），
但**真实 fat prompt 未测**，且 `high+3000` 已实测截断；③ `challenger`/`compliance`（`high`）与
`council`/`ceo_review`（`xhigh`）**换模型后未单独取证**；④ `stats.PRICE_TABLE` **没有**新模型挂牌价
⇒ 日报成本栏走 `unknown_models`、金额 `None`（**绝不猜价**，铁律 11）；⑤ `oc_enabled=True` +
`OC_MODEL_POOL=["mimo-v2.6-flash-free"]` 的 CLI 兜底**实测已死**（免费名 400），四份日志窗
`OC_CLI_FAIL` **0 次** ⇒ 零观测成本，本轮**不动**（改它会动 `oc_enabled` 语义，独立立项）；
⑥ **本轮查出 `pool` 在 `llm.chat()` 里是死变量**（赋值后从不被消费）——「要么删、要么接回」是
禁区文件里的独立裁定，本轮**只记录不动**；⑦ 单轮墙钟的真正大头是 `backtest` 72~108s 与
`strategy` 55~90s，属**计算侧**，与模型无关，D-125「加速」指令的下一步应落在这里。
---

### §89 supervisor `max_tokens` 8000→3000 的带对照回归：字面要求是空转，可达的那一档无收益（D-127，2026-10-17）

**授权来源**：验收方原话「把 supervisor 的 `max_tokens` 8000 → 3000 做一次带对照的回归」（2026-10-17）。
**本轮不改任何文件**（含禁区文件），交付物是判决与它的数。

**裁定〇（字面要求有一半是空转）。** `llm.py:665` 的 supervisor 地板 `max_tokens = max(max_tokens, 5000)`
把调用点的 3000 **夹成 5000** ⇒「8000→3000」在只改调用点时**拿不到 3000**。真拿到 3000 必须同时改这一行
（`llm.py` 属 `FORBIDDEN_FILES`，须 `guard.grant()`；且 `tests/test_llm_reasoning_policy.py` 把 3000/5000
两条地板**机械钉死**）。⇒ 回归**按生效预算分臂**：3000（须改地板）/ 5000（只改调用点即可）/ 8000（今日基线）。
调用点普查：显式传 `max_tokens` 的 supervisor 调用只有两处（`ceo_review.py:126` 的 8000 + 其 `:130` 的 12000
加码重试、`nodes/self_improve.py:61` 的 `_JSON_MAX_TOKENS=8000`）；其余八个 `tier="supervisor"` 调用点走
`chat_json` 默认 1000 ⇒ 一律被地板抬到 5000。真机现读（窗 `logs/agent.log.1` 2026-10-16 20:16:32 →
`logs/agent.log` 2026-10-17 10:06:30）：`max_tokens=8000` **2 次**、`5000` 13 次 ⇒ 该改动的**影响面是每天约 2 次调用**。

**回归设计（预登记，提示词逐字复刻生产装配）。** prompt = `ceo_review.py:106-119` 原文 + `chat_json` 的
JSON 指令（`llm.py:772`）+ supervisor 档 **deep** 注入（`llm.py:678-679`；`ceo_review` 未传 `brief`），
材料长度 6000（`material_text[:6000]` 真值，实测 `prompt_tokens=4013`）与 20000（外推档，生产不出现）；
臂 = 生效预算{3000,5000,8000} × 推理档{low=**生产现值**（D-125 env 覆盖）, high=D-074 默认} × 3 次，
另加**同格加密采样**（6000/low 各臂再 6 次）与**已知答案对照**（预算 200，D-065 实测 2/2 空正文）。
判据 = 生产自己的 `llm.extract_json`（从 `agent/llm.py` **按 AST 取源码就地执行**，不 import；sha1[:8]=`40f4128e`），
并自带判据自检 4/4（合法/非法/未闭合对象必须分得开）。**端到端** = 首发 + （首发非 dict 时）按站点自身降级路径
加码 12000 重试一次——只比首发会得出"降预算更快"的假结论（省下的首发在重试里还回去）。观测总数 **55 发**。

**裁定一（真 3000：否决）。** 生产那一格（6000 字 / low）合并 n=10：**首发失败 7/10 = 70%**（Wilson 95%
39.7%~89.2%），逐发序列 `PPPFFFFFFF`；六次失败全部是 `finish_reason=length` + **正文 0 字或 153 字**
（reasoning 独吞 3000 预算），端到端中位 **44.28s vs 基线 25.92s = 慢 1.7 倍**（+18.4s/次）。
跨档更糟：20000 字时 3000 **3/3 撞顶**，high 档 6000/20000 均 **3/3 撞顶**。

**裁定二（可达的 5000：无收益，不改）。** 同一格 n=9：**首发 0/9 失败**（Wilson 0%~29.9%），
端到端中位 24.81s vs 基线 25.92s ⇒ **省 1.11s/次 × 2 次/天 = 2.2 秒/天**。**代价不对称**：下调上限
**只能增加**截断，每次截断实测 **+20~37s**（12000 重试）⇒ 收益上限 ~1s/次、下行 ~20~37s/次，
**约 20:1 反对**。Fisher 精确检验：3000 vs 5000 `p=0.0031`（真差别）、3000 vs 8000 `p=0.0498`、
**5000 vs 8000 `p=0.4375`（没有可辨别的差别）** ⇒ 5000 与基线在失败率上**分不开**，而收益也在噪声内。

**裁定三（比速度更硬的理由：与一个未闭合的 env 覆盖强耦合）。** 同一 prompt 在 **high** 档下
5000 **2/3 失败**（6000 字）/ **3/3 失败**（20000 字）。生产 supervisor 现在停在 `low`，那是 D-125 留下的
`REASONING_EFFORT_SUPERVISOR=low`，**是与 D-074 角色表唯一的偏离**（§88 未闭合②）⇒ 该覆盖一旦被撤，
5000 立刻从"无害"变成"必然截断"。⇒ **任何下调 supervisor 预算的改动都挂在一个未闭合项上。**

**裁定四（更正 §88 裁定三的理由，结论保留）。** §88 裁定三写「该杠杆同时被实测与实现否掉」。
**实现那一半对**（地板把 3000 变成 5000）；**实测那一半对 3000 对、对 5000 错**——那条实测来自
D-126 探针第 5 发（`high` 档 + worker 形状 prompt），而生产 supervisor 跑 **low**，二者不可互推；
本轮在 low 档实测 5000 = **0/9 失败**。⇒ **「5000 一定失败」作废**；「不要动这个预算」的结论**保留**，
但理由换成裁定二/三那两条有数的（2.2 秒/天、20:1 不对称、与 low 覆盖强耦合）。
**方法论**：把一次 `high` 档探针外推成"生产不可行"，与 D-071 同形（**判据与它声称测的东西不一致**）；
本条正是那次外推的对照回收。

**裁定五（反向发现：贴边的是 worker 的 3000 地板，不是 supervisor 的 8000）。** 同批 low 档合法首发的
`completion_tokens` 分布 `[1528 … 6491]`：**6000 字档 11/18 = 61%、20000 字档 5/6 = 83% 超过 3000**
⇒ `llm.py:290` 那条 worker 地板在这些 prompt 规模上会截断大半（**旁证**：模型/档位/prompt 规模同档，
但 worker 提示词形态不同，**不得当 worker 实测**；worker 侧真凭据是生产日志的 `ARK_CONTENT_TRUNCATED` /
`ARK_REASONING_ATE_BUDGET` 计数）。**且现今的 8000 本身也不宽裕**：low 档 6000 字实测 **1/7 首发撞顶**
（`completion_tokens` 恰为 8000、正文 0 字、端到端 62.11s），5000 档峰值输出 4502/5000 = **90%**
⇒ 两个上限都落在输出分布的尾部。⇒ 按铁律 14 的对因条款，正确修法是**降输出需求**（每数组 ≤3 条 /
每条 ≤60 字）或**抬 worker 地板**，**两者都不在本轮**，须独立立项（`llm.py` 是禁区）。

**本轮自己犯的两个错（都已当场更正，非事后自查）。** ① **预登记的判决文案写死了「首发全合法」**，
而该分支也接住了 `first_ok < n` 的格子（如 `20000/high/3000` 首发 0/3 却因端到端更快被判 `PASS`）
⇒ 判据的逻辑没错，**是那行叙述在撒谎**（D-071 形态）；已用 `scripts/_d127_verdict.py` 重出**事实列与
结论列分开**的表，**判据与阈值一个没改**。② **n=3 的预登记规则会给出假绿**：主矩阵（先跑）
在 6000/low/3000 上是 **3/3 成功**，按规则**不触发 BLOCK**；同格加密 6 发**全败**、smoke 1 发也败
⇒ 合并 7/10 才看到真面目。**教训：样本量必须由失败模式的方差决定，不能由跑起来方便决定。**

**未闭合**：① 单格 n=9~10、失败率区间仍宽（5000 的 Wilson 上界 **29.9%**）⇒ **不得引用成
「5000 永远不会截断」**；② 失败呈**簇状**且机制未查明——同一格 10 分钟内从 0/3 变 6/6，同一批里
3000 连败 6 发**紧接着** 5000 连过 6 发 ⇒ 驱动因素是**预算**不是时钟，但服务端侧机制（负载/路由/
前缀缓存）**未查**；③ 20000 字档是**外推档**，只用于找截断边界；④ 判决不覆盖 `self_improve` 的
`_JSON_MAX_TOKENS` 真实 prompt（形态不同，本轮只做旁证）；⑤ 本轮**零代码改动**，故无回滚点、
无锚点位移、无 `guard.grant()`。
---

### §90 §89 的影响面数字更正：8000 档每天不是 2 次而是约 10 次，其中 8 次跑在**第三个模型**上（D-127b，2026-10-18）

**缘起**：验收方令「看一眼运行情况」。现查生产时发现 `max_tokens=8000` 在 **1.9 小时窗内出现 9 次**
（`logs/agent.log` 2026-10-17 23:51:43 → 2026-10-18 01:45:54），而 §89 写的影响面是「每天约 2 次」——
**差约 5 倍**。逐行归属（只读）：

| # | 次数 | 归属 | 证据 |
|---|---|---|---|
| ① | **1 次** | `ceo_review` 每日体检 | `00:02:12 ARK_OK deepseek-v4.1-flash role=supervisor reasoning=low max_tokens=8000 lat=71.69s`，紧接 `00:02:12 ceo_review CEO系统评估下发 2 条修复指令`；产物 `evolution/ceo_review_latest.json` mtime 00:02 ⇒ **首发即成功**（未走 12000 重试） |
| ② | **8 次** | `self_improve` 的**改码工具环** | `00:06:18~00:06:36` 连续 8 发 `ARK_OK glm-5.3-flash role=supervisor reasoning=low max_tokens=8000 lat=1.76~4.06s`，紧接 `00:06:40 [self_improve] 21.0s 自进化改码0个文件:（重启申请已提交）` ⇒ 对应 `self_improve.py:327` 在 `_agent_edit_via_llm` 的**每轮迭代**都按 `_JSON_MAX_TOKENS=8000` 调一次 |

⇒ **影响面 = 每天 1 次 `ceo_review` + 每次 `self_improve` 运行 8~10 发工具环 ≈ 9~11 次/天**
（§89 写的 2 次是**按那 13.8 小时窗内的出现次数直接折算**造成的低估——那扇窗里**没跑过 self_improve**）。
**判决不变**：省 1.11s/次 × 10 次/天 ≈ **11 秒/天**，仍是零收益（§89 裁定二的三条理由与代价不对称 20:1 一字未动）。

**新事实（比数字更正更重要）：8000 档横跨三个模型，而 D-127 的回归只测了其中一个。**
`ceo_review` 跑 `deepseek-v4.1-flash`（reasoning 重、71.69s）；改码工具环跑 **`glm-5.3-flash`**
（D-060 起的 `SELF_IMPROVE_MODEL` 改码专用模型——**不是**兜底/降级：本窗 `BACKUP_BREAKER_OPEN=0`、
`OC_CLI_FAIL=0`，且 8 发**全部 200**、1.76~4.06s）。D-127 的 55 发对照**全部只测 ds41**
⇒ 对 glm 那一半**零观测**。所以「8000→5000」若要实施，等于**同时改一个从未测过的模型的预算**——
这是 §89 裁定三「不下调」的**又一条理由**，不是新证据支持下调。

**§89 的正确读法**：把「真机现读…`max_tokens=8000` 2 次 ⇒ 影响面是每天约 2 次调用」读作
「**每个调用点每天的次数**：`ceo_review` 1 次 + `self_improve` 工具环 8~10 发」；
把「2.2 秒/天」读作「**约 11 秒/天**」。§89 的裁定一/二/三/四/五**结论不变**，
阈值、比例、Fisher 值、Wilson 区间**一字未动**。

**顺带两条现查（都不是故障）**：① `state/llm_circuit.json` =
`{"day":"2026-10-17","streak":0,"open_until":0,"day_toks":0,"capped_notified":false}`（mtime 10-17 08:45）
⇒ 熔断**关闭**；**注意路径是 `state/`**（`llm_backup.py:29` 的 `_CIRCUIT_PATH`）——本轮我第一次检查
按 `evolution/llm_circuit.json` 去找、报「文件不存在」，**那是我路径写错**，不是产线异常
（§9 #36 与宪法都没写过该文件的路径，故不构成文档缺陷）。② `day_toks` **仍为 0**
⇒ D-125 未闭合①（付费档三档成本闸零观测）**仍未闭合**；本轮顺带现查出来，与本条无因果关系。

**未闭合**：① glm 那一半的 8000 档**零观测**（要测须另立探针，且先查 `SELF_IMPROVE_MODEL`
走哪个端点）；② 工具环**迭代次数** 8 只在一次运行上测到，波动范围未知。


---

## 91. D-128a（2026-10-25）— 高推理档 `max_tokens` 保底 24000（补录：此决定此前未进宪法）

**授权来源**：验收方 2026-10-25 令「高推理档 token 预算保底」；§1.2 全权。
**改的是禁区文件** `agent/llm.py`，按 §5 走 `guard.grant()`（ticket `D-128`，
`expect_md5=eccf8fcc2df11d2fa4c316849e3c9c2b`，到期 2026-10-26 10:17）。

### 1. 缺陷（事实）
`effort=high` + `max_tokens=8000` 时，模型把 29,886 字 reasoning 吐完、预算耗尽、**正文 0 字**，
随后降档重试 ⇒ 每次白烧一次调用。同模型同档在 `max_tokens=24000` 下实测 **2.1~2.7 s 正常返回**
（reasoning 仅 38 token）。

### 2. 修法
`llm.py` 在 `role_effort` 解析后加一行：`high/xhigh/max` 档 `max_tokens = max(max_tokens, 24000)`
（6 行注释 + 1 行代码，全部带 `D-128` 标记）。

### 3. 回滚
删掉 `llm.py` 里带 `D-128` 的注释与那一行代码，重启服务。零数据迁移。

### 4. 已知未闭合
① 24000 与原 worker 3000 地板的关系**未验证**（D-127 实测 worker 3000 在长 prompt 上 61%~83% 超界）；
② 抬地板只抬上限，正常 stop 时不多烧，但**撞顶样本会变多**（成本方向未测）。

---

## 92. D-128b（2026-11-03）— CEO 自适应放宽阶梯（补录 + 编号冲突裁定）

**授权来源**：验收方 2026-11-03 令「挖不到就放开，再挖不到继续放开，这是 CEO 层的工作」。
**编号冲突裁定**：`D-128` 在项目里被**两个不同决定**共用（a：§91 的 24000 地板；b：本节的放宽阶梯）。
自本条起，规范引用必须写 **`D-128a` / `D-128b`**；历史文件里的裸 `D-128` 不得再作为唯一标识引用。

### 1. 交付（2026-11-02~03，未部署生产）
`agent/relax_ladder.py`（8 级：扩搜索与降标准交替）、`agent/objective_floor.py`（三条底线唯一真源）、
`agent/board_request.py`（CEO→董事会申请通道，复用 `ceo_controls` 存储与 Tier-2 限流）、
6 个新模块中 5 处重复与既有能力的合并、`independent_eval.py` 入 `FORBIDDEN_FILES`（20→21）。

### 2. 独立审查结论（`docs/HANDOFF_20261103_接手续点.md` §10，2026-11-03 05:20）
🔴 有条件驳回 / 挂起上线。战略判断（§5/§6/§8）批准采纳；工程交付驳回：
- **P0-1** `relax_ladder` 写端（`observe/advance/save_state`）全仓 **0 调用**，`level` 永久 0；
- **P0-2** Level 1/2/3/4 消费链路 4 处结构性断裂（绑错函数 / 漏接上游入口门 / 未接生成层）；
- **P0-3** `objective_floor.check()` 未接入 `evolve_gate._final_gate`，F2/F3 有声明无拦截；
- **P1-1** level 6（放宽压力费 9→6 bps）**违反铁律 4**（O-004 成本安全轨）；
- **P1-2** level 7 的 `max + 1σ` 是**棘轮自锁**（候选在进终审前就把自己的门槛抬高）；
- **P1-3** 双端 git 与两份治理台账分叉（根有 D-124~D-127b 无 D-128；`trading/docs/` 反之）；
- **P1-4** 3.85（全史极值）与 3.38（现存窗口极值）口径混用。

### 3. 裁定（本条就地生效，替代原设计）
① **删除** level 6（压力费放宽）——成本压力测试是绝对底线，不接受任何「挖不到」作为放宽理由；
② level 7 若启用，门槛改为**入场前历史固定分位**（p99），禁止 `max + 1σ`，且须董事会批准；
③ 阶梯级定义由 **D-129** 重写为可实现级（旧 8 级作废）；在 D-129 落地前，**不得声称阶梯已上膛**。

### 4. 回滚
WSL：`git reset --hard da710fa`；Windows：`git reset --hard c91a8a5`（tag `d129-baseline`）。
`backups/dedupe_20261103/` 保存合并前 6 个原始文件。

### 5. 已知未闭合
① 三条底线 F1（`payoff_realized`）在存量 38,676 行台账上**零覆盖** ⇒ 至今无法度量；
② 阶梯的「扩搜索」级会抬高 `n_trials`（方向与目标相反，量级小）；
③ 生产未部署（`101.32.184.127:22` ssh 超时，实例状态未知）。


---

## 93. D-129（2026-11-03）— 接手第一轮：测量链复算 + 阶梯重定义/写端 + 三条底线进终审

**授权来源**：验收方 2026-11-03「接手项目继续开发……你做任务派发和统筹验收标准制订也验收判断工作」。
**改动范围**：`relax_ladder.py` / `universe.py` / `graph.py` / `nodes/evolve.py`（1 行）/
`nodes/evolve_gate.py` / `regime_eval.py` / `nodes/challenge.py` / `nodes/optimize.py` / `board_request.py`
+ 测试。禁区三文件按 §5 走 `guard.grant(ticket="D-129")`，并按铁律 17 重锚 D-006 两份清单。

### 1. 裁定
① **测量链先行**：先用独立实现核验 `backtest_lib` 账目，再谈 alpha（7 case 逐位一致，4 个扰动注入全 BLOCK）；
② **阶梯级定义以"可实现"为准**：0..6 七级，删除压力费级（铁律 4）与两个无实现的动作；第 5 级改**入场前 p99**；
③ **写端必须每轮**（`graph.step` 的 evolve 收敛点），不是每日一次；
④ **三条底线进终审**：`_final_gate` 门禁 4d，`any_fail`/`UNKNOWN` 一票否决（董事会 UNKNOWN≠PASS）；
⑤ **入口三重门与终审门同源**：判定一律读 `relax_ladder.effective()`，level 0 等于 config。

### 2. 明确不做
① 不降 DSR 门槛、不动 `var_trials` 估计量；② 不放宽压力费；③ 不给 rotation 开 F1 豁免；
④ 不改正对照参数（未验证，登记 D-130）；⑤ 不改 `_signals_from_scores` 的 tie-break（门禁基线迁移，D-130）。

### 3. 已知未闭合
见 §92 三项 + 本轮新增：rotation 不可交付、正对照未验证、浮点刀口未裁定、Level 1 跨轮生效、生产未部署。

### 4. 回滚
`git reset --hard c91a8a5`（tag `d129-baseline`）；运行态删 `evolution/relax_state.json`。

---

## 94. D-135（2026-11-13）— UPGRADE v5.0：有状态撮合 / ATR 自适应出场 / 凸性目标 / 管线提纯 / 三级内容寻址缓存

**授权来源**：验收方 2026-09-28 全权授权（「这是你的项目，0 询问，自主决策」）+ v5.0 施工任务书（Stage 3 红队验收与 Stage 4 部署指令）。规格唯一真源 `UPGRADE_v5.0_SPEC.md`。
**改动范围**：`trading/agent` 14 文件（`backtest_lib` / `factor_combo` / `config` / `params` / `objective_floor` / `population` / `council` / `worker_pipeline` / `state` / `worker` + `nodes/{strategy,optimize,challenge,evolve_inplace}`），**零新建业务 .py**；禁区 6 文件走 `guard.grant(ticket="D-135")`；D-006 四文件锚（`params`/`optimize`/`worker_pipeline`/`backtest_lib`）同一提交同步。

### 1. 裁定
① **撮合语义换代**：`_signal_mode="pulse"` 内部契约 + `hold_mode` + `locked_dir` 七分支状态机（SPEC §2.1.2 逐行）——止损后禁止同向盲入、非门控 Regime 零泄漏、敞口由 `pos_trace` 实测。
② **出场坐标系升维**：`_compute_atr14` 零前视（建仓只读 `atr_arr[i-1]`）、`rel_atr` 钳位 [0.002,0.15]、恒定风险杠杆随波动反比缩放；`trail_act` 缺省 = `max(active_sl_pct, 0.008)`（+1R 缓冲防首根锁喉）。
③ **参数契约**：`OPTIONAL_BOUNDS` 3→9 键（`sl_atr/tp_atr/trail_atr/trail_act/confirm_pct/confirm_max_wait`），全部纳入 `spec_key` 去重。
④ **目标函数凸性化**：`workshop_payoff_floor=1.15`（车间准入）/ `payoff_ratio_floor=1.50`（终审）二级分离；`min_expectancy_r=0.20` 不动摇；`equity_r2_floor`/`pos_slope_floor`/`recovery_factor_floor` 三地板置 0（只留 Gate 0 爆仓底线 80%）；**F2 板锚 250/年（沿革 120→300→250；本条勘误 SPEC §2.3.1「120→250」的表述——300 是 D-129 期实值，120 是 `min_trades_per_year` 入围线）**；`_FREQ_ANCHORS` 250/年满分。
⑤ **流水线 ROI**：Step 3/4 改确定性引擎（`_mechanic_harden` + `_factor_lookahead_check`），`PIPELINE_TELEMETRY` 四键逐字保留；council 注入 Top5 门禁死因。
⑥ **计算图缓存**：`DatasetCtx(8) / FactorSeries(256) / SignalSynthesis(128)` 三级内容寻址，`row_fp` 含四价格序列 hash（单点篡改必失效）；`worker` fork 前 CoW 预热。
⑦ **code_version 写端**：`state.load()` 补盖 / `save()` 盖章 `config.CODE_VERSION`（C1 判据的写端）。

### 2. 验收（Stage 3 实测，2026-11-13）
A1~A6 六把回归锁全绿（`tests/test_d135_a1~a6_*.py`）；`audit_lookahead.py` exit 0；A7 全量 **Ran 1941 / OK**；测量链平价：引擎与 SPEC 逐字一致，独立镜按 SPEC v5 语义重实现后 31 笔逐位闭合（Δ=0.0）——**引擎零缺陷、Stage 3 零改动**；首轮全量 30 红对基线差值 28 条净引入全部闭合（平价 10 镜旧/常数 12/曲线 5/杂项 1）；台账 13 项锚点漂移第 2 版清零（`C-2026-11-12-03`，EXIT=0 + 双 negtest 绿）。

### 3. 明确不做
① 不放开 Gate 4c 微止盈高频禁令（`tp <= 3×round_trip_cost` 仍封杀）；② 不动锁定集不变量（`backtest_lib.py:35`）；③ 不改 `evolve_gate.py` 源码（三项平滑地板经 `config.VALIDATE_RULE` 置 0 生效）；④ 不以任何缓存脏读换速度（`row_fp` 全字段哈希）。

### 4. 已知未闭合
① C2~C7 待部署后连续 5 Cycle 采集（本条登记时点未采，**不得声称 C 级验收通过**）；② `scripts/verify_measurement_chain.py` 本体仍含 v4 镜（独立工单）；③ AGENTS §9 #3 哨兵旧名/旧判据记载过时（独立工单）；④ 免费档模型无承诺日期（§9 #16 承接，未变）。

### 5. 回滚
`git checkout pre-v5.0-upgrade -- trading/`（双端 tag：本地 `2fca8b2` / VPS `194e7c2`）；随后 `systemctl restart trading-agent` 即回 v4.0 语义。

---

## 95. D-135-RW（2026-11-13）— 终审返工与四轮对抗验收补记

**授权来源**：终审审计裁决（🔴 有条件驳回，7 项怀疑全部成立）+ 验收方「整改完成后过 4 次对抗审查，缺一或再犯属严重违规」指令。
**改动范围**：`strategy.py`（R1 生成端 ATR 穿透 + `insert(0)` 消除 + 防饿死首尾交错）、`worker_pipeline.py`（`trail_atr` 补齐、静态 `trail_act` 预填删除、部分键逐键补齐——禁区，`guard.grant(D-135-RW)` 重授）、`optimize.py`/`challenge.py`（四原型纯 ATR 化）、`verify_measurement_chain.py` + `test_measurement_chain_parity.py`（测量链单一实现）、`test_d135_a7`（新）/`test_d135_a1`（二次触损）/`test_d135_a3`（进程内只读桩）、D-006 双锚三次同步、台账第 3/4 版重定位。

### 1. 四轮对抗记分板（4/4 完成，缺一不竣工）
| 轮 | 攻击面 | 裁决 |
|---|---|---|
| #1 源码 | 三断路修死性 + 返工新缺陷猎杀 | ✅ 放行（N1 反向净化/N2 种子收敛/N3 5m 覆盖列下批工单） |
| #2 真机 | VPS 7 轮独立复算 + 零轮归因 | ✅ **C2 有条件 PASS**（零轮率 81%→29%，两零轮完整归因=结构合规过滤 coord-blind 判死弱因子组合、ATR 种子陪葬，**无 ATR 特异吞没路径**五环排除） |
| #3 判据 | 10 独立变异 + 双源 v4 参考 + 单一实现 | ✅ 放行（高危旁路「部分 ATR 键」按令当场闭合；**首版守卫回归被 a2 锁当场抓获**） |
| #4 治理 | 逐提交对账 + 账目锚自洽 | ⚠️ 打回一项（1131443 注释位移击穿 v3 登记表）→ ✅ 已修复（台账第 4 版 `C-2026-11-13-06`，EXIT=0） |

### 2. 总监裁定
① **wp 种子双坐标系并存 = 唯一在册例外**（backtest_lib 激活语义下行为良定义，对抗 #2 实测 10+10 条零畸形；纯化收敛=下批工单 N2，裁定已写入 `strategy.py:_atr_exit_variant` docstring）；② 「混血 0」口径限定为「ATR∧trail_act 并存」（challenge 反问应答通道的显式 `trail_act=0.005` 固定坐标探针是设计内变体，非污染）。

### 3. 明确不做
不为「每轮必有 ATR」把 ATR 注入改到结构过滤之后（=对幸存簇无差别施加，属设计裁定且会重排 DSR 口径——挂工单待验收方裁）；不为本批第四轮 md5 循环去收敛 N2。

### 4. 已知未闭合（下批工单）
N1 百分比网格反向净化｜N2 wp 种子纯化｜N3 5m 结构性 ATR（i%2×i%4 耦合）｜RedVerifier 拦截链正例锁｜challenge trail_act 探针去留｜backtests/ 保留期静默清理（审计轨迹缺口）｜零轮率 29% 的设计裁定待验收方。

### 5. 回滚
不变：`git checkout pre-v5.0-upgrade -- trading/`（双端 tag）。

**链**：无（宪法不走哈希链，追责靠 git 历史）。

---

## 96. D-136（2026-11-13）— UPGRADE v5.1：出场坐标系正交净化与审计锁闭环

**授权来源**：验收方全权代理（2026-09-28「这是你的项目，0 询问，自主决策」）+ v5.1 施工工单（四项必做：N3-Plus / N1+N2 / 审计轨迹 / A7 三锁）。
**改动范围**：`trading/agent` 4 文件（`nodes/strategy`、`nodes/optimize`、`nodes/challenge`、`worker_pipeline`）+ 3 测试文件；**零新建业务 .py**；禁区 1 文件（`worker_pipeline.py`）走 `guard.grant(ticket="D-136")`；D-006 两文件锚（`optimize` / `worker_pipeline`）同一提交同步；台账追加第 6 版重定位（`C-2026-11-13-09`）。

### 1. 裁定
① **正交性 = 相位键必须跨维**：凡用模运算把「假设维度」(tf) 与「执行坐标系」(ATR / 固定%) 分配到同一条序列，相位键必须含**至少两个不同模数**的维度（`(tf_idx + round_idx + cyc_parity)`）；禁止 `i%2` 与 `i%len(tfs)` 同相（gcd=2 ⇒ 100% 锁死，事故 2）。机械锁 `test_lock_f`。**同一纪律适用于相位挂在哪**：`_plugin_rotation_specs` 的相位必须挂在**目标周期序号**上（`(((off + k) % len(tfs)) + gen) % 2`），不得挂在 `k` 上——`k` 与 tf 序号的耦合随 `cap` 变；2026-11-13 对抗审查实测：首版 `(k + k//2 + gen)%2` 在 **cap=6** 下仍把 ATR 锁在 2/4 个周期（5m/1h），注释却写「已打破耦合」＝D-071 形态，已改。
② **出场坐标系全链路互斥**：同一条 `params` 内固定 `sl/tp/trail` 与 `sl_atr/tp_atr/trail_atr` **绝不并存**。写出侧（`_mechanic_harden`）只写启用的一套；车间侧（optimize/challenge）切换坐标系时**连根 pop** 另一套；±15% 孤岛探测扰动的是**底座实际持有的**那套。依据 `backtest_lib:1406-1408`「ATR>0 无条件覆盖固定键」——并存即固定侧 100% 静默空转（事故 3）。机械锁 `test_lock_a/a2/d2`。
③ **D-135-RW 的「wp 种子并存 = 唯一在册例外」作废**（工单 N2 闭环）。当时以「行为良定义 + 零畸形」保留，但良定义 ≠ 可观测：并存使「百分比微调是否生效」在产物上不可判定（D-071 同类）。**代价认账**：固定坐标系的 D-026/D-028 钳位在 ATR 默认注入路径上不再进入输出，不变量改由 ATR 倍数表达（3:1 赔率、`trail_atr=2.0`）；钳位实现保留为固定坐标系单一真源，未删。**第二条必须认的语义改写**：`_mechanic_harden` 现在会丢弃上游**显式**给出的固定 `sl/tp/trail`（对抗审查实测：输入 `0.018/0.054/0.018` → 输出只剩 ATR 默认），不只「钳位不再进输出」；要保留上游固定值须先让 ATR 注入可显式关闭，属独立工单。
④ **审计轨迹不新增 I/O 调用点**：`funnel_ledger` 的 ATR / 固定存活数就地加进既有 `strategy_struct_filter` 行（`atr_out` / `fixed_out`）——`backtests/c*.json` 有滚动清理，历史轮次的坐标系分布否则不可回溯。判据：零新增写入点 ⇒ 免疫闸门 15。
⑤ **行位锚点纪律**：改带台账锚点的 A 类文件必然位移；一律「旧条目一个字不动 + 追加登记表」，**不改旧坐标、不重算旧链**（D-119）。
⑥ **版本号写端（2026-11-13 验收通过后）**：`config.CODE_VERSION` `v5.0 → v5.1`——单行取值替换（该文件行位锚点均在其上方，零位移）；`state.load()` 补盖 / `save()` 盖章使盘上 `code_version` 恒等于写它的代码，生产重启后现读 `v5.1`。此改动使 `config.py` 的 md5 变化 ⇒ 须在 VPS 重新 `guard.grant`（禁区文件），旧 D-135 票对新 md5 立即失效（绑定语义，非回滚）。

### 2. 验收（2026-11-13，本地）
四周期 × 坐标系实测：`_grid_pool` 逐 tf 前后均 (5 ATR, 5 固定)——**该函数原本没有 tf 锁死，真缺陷是阈值共线**（旧 `th=0.0` 层 0/20、`th=0.03` 层 20/0，新各 10/10）；`_synthesize_factor_combos(max_combos=8)` 旧 `5m(0,2)/15m(2,0)/1h(0,2)/4h(2,0)` → 新**四周期各 (1,1)**；`_plugin_rotation_specs`（相位挂周期序号）gen1..4 实测：cap=4 每代 2 ATR / 2 固定、逐代互换 ⇒ **四个周期 2 代内全部拿到 ATR**；cap=6 每代 3/3，累计 5m 4 / 1h 4 / 15m 2 / 4h 2，同样四周期全覆盖。混血（ATR∧Fixed）：wp 种子三种输入形状 0、optimize 纯 ATR 底座 0（23 变体 = 16 ATR + 7 固定，孤岛探测 2/2 纯 ATR）、challenge 纯 ATR 底座 grid 0、分离度通道 0；残余仅在「输入本身已混血」的 passthrough 分支（optimize 10 / challenge 入场确认 3），不切换坐标系。测试：A7 **14/14**、worker_pipeline **6/6**、knowledge **10/10**；本地全量 **1955 条**，6 红全为 `%TEMP%` `os.replace` 的 `WinError 5` 环境竞态（空载复跑全绿）⇒ 净引入红 **0**；台账核查器 + 双 negtest 三绿。

### 3. 明确不做
① 不改 `backtests/` 滚动保留期（磁盘护栏优先，审计缺口用 `funnel_ledger` 补）；② 不做 optimize/challenge 入口级「ATR 优先、清固定」归一（生产生成通道已纯化，改动面大、收益为零）；③ 不动 `max_combos` 槽位（加槽 = 抬高 DSR 及格线）；④ 不删 `_mechanic_harden` 的固定坐标钳位实现。

### 4. 已知未闭合
① 已混血的历史底座经 passthrough 分支（optimize §1~§4、challenge #1 入场确认）仍继承两套键 —— **D-137 A4 已在唯一入口 `strategy._normalize` 强制互斥**（ATR 启用即 pop 固定三键）⇒ 混血**不再可能**进入 `strategies/c*.json`；但 optimize/challenge 自身的 passthrough 变体在内存里仍短暂并存（行为等价：撮合层不读被覆盖的固定键）；② `params.jsonable_key`/`niche_key` 键集由 6 键变 3 键，去重 / 生态位语义变化**未量化**；③ `cf0ec280` 行指纹 36 行碰撞（D-120 承接）；④ 生产零轮率 29%（§95）不在本条范围；⑤ 单轮内「假设族 × 坐标系」仍耦合（偶数轮 `factor_consensus` 2 条全固定、奇数轮全 ATR，跨轮平衡）——三把锁只测 tf 维；⑥ `funnel_ledger.fixed_out` 的口径是「未带任何 ATR 键」（含未带任何出场键的条目），不是「带固定 `sl/tp/trail`」的严格计数。

### 5. 回滚
`git checkout pre-v5.0-upgrade -- trading/`（双端 tag 不变）；单笔回滚 `git revert 0c4852c`。

---

## 97. D-136-B（2026-11-13）— 董事会申请 LADDER_5 裁定：**驳回**；附申请通道 TTL 失效的修复

**授权来源**：验收方全权代理（2026-09-28「这是你的项目，0 询问，自主决策」）+ 本次明确指令「有董事会呼叫记录，你看下是否要批准你决定即可」。

### 1. 裁定：不批准 `LADDER_5`（DSR 门槛 → 入场前历史 p99 固定分位）
四条理由，全部可复算：
① **它把「拟合出来的阈值」当门禁** —— AGENTS §1.2 明列的禁止事项。`p99` 是**试次 Sharpe 分布的经验分位**（取自同一条搜索流），而 DSR 的 `expected_max_sr` 是**参数化零假设**下的极值期望；两者不是「松紧」之差，是**参照系**之差：拿**边缘分位**去卡「N 次搜索的**最大值**」，属极值语义错配（判据量错了对象，D-071 同族）。
② **实测量级**（生产 `evolution/trials_ledger.jsonl`，n=39,440，2026-11-13 现读）：`p50=-0.751 / p95=0.536 / p99=**1.567** / max=**3.741**`，`≥p99` 的试次 **396 条（1.004%）**；现行参数化门槛 `expected_max_sr(359,565, 1.5033) = **5.7155**`（今日通过 0 条；逐格真实门槛按 `t_samples` 更高，D-104 已观测 6.31~7.64）。⇒ 批准后门槛从 **5.7155 降到 1.567（−4.15 个 Sharpe，松 3.65 倍）**，且 **1.567 低于全史最好试次 3.741、更低于 35.9 万次纯噪声的期望最大值 5.7155** ⇒ `validated_count` 会**立刻从 0 跳到数百条**——那不是 edge，正是 D-104 §65 点名警告的「把噪声放进来让 0 变成非 0」。
③ **它绕过 D-104 的裁定与门禁迁移纪律**：D-104 §6 的裁定是「DSR 从硬门禁**降级为上报统计**」，不是换一个更松的拟合门槛；任何门禁基线迁移须走 `guard.grant()` + 独立回归（§1.2 / §5）。申请 `reason` 只有一句「需董事会批准」，四关（消费方 / 普查 / 数据有效性 / 测试即规格）一条未过。
④ **可逆性不足以抵消**：门槛类改动一旦放行，其后 30 轮的 `validated_count`、种群结构、墓碑与**烧透记账**（D-062 按"该族已烧透"排除整个维度）都会被新分布污染；回退门槛**不能回退已污染的搜索面**。

**批准的等价物（将来真要动，按此办理）**：① 新增 `board_request.ITEMS` 条目承载「DSR 降级为上报」而非「换分位」；② 若只为可见性，把 `p99` 作为**诊断列**进日报 / 审计，**不参与** `dsr_pass`；③ 提高产出只能靠**增加假设轴**（D-091 已把 template 1→3 族，下一轴是因子结构而非参数网格），不能靠降门禁。

### 2. 顺带查出的两个通道缺陷（本次一并处置）
① **`order_1794537395055` 不在生产存储**：`evolution/ceo_orders.json` 经 `board_request._all()` 只读到 **2 条**（均 `LADDER_2`：一条 rejected、一条 pending）。`is_approved('LADDER_5')` 恒 `False` ⇒ 该申请即便提交过也**不可能生效**（fail-closed）。缺口在「通知载体 vs 存储真源」：通知发出但记录不在，须查提交方实例；**本条不据通知文本认定申请已受理**，裁定针对的是**提案内容**。
② **`expire_stale()` 全仓无生产调用点**（只有测试）：72h TTL 从未真正生效。实测 2026-11-07 的 `LADDER_2` 过期两天仍是 `pending`，而 `submit()` 的「同一 item 已有 pending ⇒ 不重复提交」把它变成**永久封锁**。**已修**：`submit()` 写入前结算 TTL（结算失败 fail-open，不阻断申请）；`pending()` 读侧不再把「已过 TTL」报成「待批」（**只读、不落盘**，落盘仍归 `expire_stale`）。判据 `tests/test_board_request.py` +2：`test_pending_hides_expired_without_writing` / `test_submit_auto_expires_stale_pending`。

### 3. 明确不做
不因「`validated_count` 长期为 0」放宽任何门禁（`LADDER_2/4/5` 一律不批）；不改 DSR 的 `var_trials` 估计量（D-104）；不把 `p99` 接进任何 `dsr_pass` 分支（第 5 级保持 `board_not_approved` 的 level-0 行为）。

### 4. 已知未闭合
① 申请来源实例未定位（`order_1794537395055` 不在生产存储）；② `LADDER_2` 历史 pending 由新结算逻辑清理（本次另跑一次 `expire_stale()` 落盘）；③ 放宽阶梯在生产**从未推进**（无 `relax_state.json`）——「未启用」，不是「失败」。

### 5. 回滚
`git revert <本提交>`（只回 `board_request.py` 两处读写语义）；申请通道语义不变（pending 仍不改任何阈值）。

---

## 98. D-137（2026-11-13）— 零轮归因 / 键集量化 / 三分口径 / 出场坐标系入口互斥

**授权来源**：验收方「可以，开始吧」（对 §97 报告里 A1/A2/A3 三项提议的批准）+ 全权代理。
**改动范围**：`trading/agent/nodes/strategy.py`（+44 行，2368 → 2412）+ 新测试 `tests/test_d137_funnel_channels.py`（7 项）；零新建业务 `.py`。

### 1. 裁定
① **A1 零轮归因**：`funnel_ledger` 的 `strategy_struct_filter` 行新增 `channels{source,proposals,normalized,combos,new_signals,rotation,mutate,user,expanded,deduped}`；**带 `channels` 时即使一条都没剔除也写一行**——旧实现只在 `dropped` 非空时落账，于是「本轮什么都没产出」永远查无实据（零轮率 29% 不可归因的直接原因）。复用同一写入点，**零新增 I/O 调用点**（闸门 15 免疫面不变）。
② **A3 三分口径**：`atr_out / fixed_out / none_out` 互斥且完备（`sum == out`）。旧 `fixed_out = 「非 ATR」` 把「一个出场键都没有」也算成「固定」（D-071 标签失真）。
③ **A2 键集量化（只读结论）**：生产 `strategies/c*.json` 最近 40 个文件、**530 条 spec**：`distinct_keys` 在「当前 3 键」与「按旧 wp 形状补回固定三键」两种口径下**都是 62**，**delta = 0** ⇒「键集 6→3」在当前种群上**不改变去重/生态位分组**（固定三键对任一 tf 是常量，且纯 ATR 下恒为 0）。同时实测**仍有 10 条 ATR∧Fixed 并存**，全部集中在 `c15142.json`（同一 15m 亲本、rationale「主因子 vol_squeeze_expansion_v1…」），即**继承型通道**（亲本变异）不经过 optimize/challenge 的切换点 ⇒ 我此前「生产不可达」的说法是**观测结论、不是构造保证**，据此加 A4。
④ **A4 入口互斥**：`strategy._normalize`（7 个调用点的唯一漏斗）在 ATR 三键任一 >0 时 **pop 固定 `sl/tp/trail`**。**行为等价**：`backtest_lib:1406-1408` 在 ATR>0 时无条件覆盖固定键 ⇒ 被删的键本就不被读取，回测结果逐位不变；改变的是 `spec_key`/去重不再把「两个行为完全相同的 spec」当成两条（否则生态位与试验数平白翻倍）。这是把「混血 0」从**观测**升级为**构造保证**。

### 2. 验收
`tests/test_d137_funnel_channels.py` **7/7 OK**（三分互斥+完备、零产出轮仍落行、`cycle` 非正不落账、无 `channels` 保持旧行为、normalize 三方向：ATR∧Fixed→只留 ATR / 纯固定→保留 / 纯 ATR→保留）；受影响模块 `test_d135_a7` 14/14、`test_d120` 16/16、`test_d124` 16/16、`test_knowledge` 10/10、`test_owner_channel` OK、`test_worker_pipeline` OK、`test_board_request` 21/21、`test_relax_ladder` 55/55；全量与本轮其余结果见 `docs/bug_fix_log.md`。台账第 7 版重定位 `C-2026-11-13-10`（14 锚点），`check_claims` + 双 negtest 三绿。

### 3. 明确不做
不改 `backtest_lib` 的覆盖语义（D-136 已裁定「ATR 优先」是行为正本）；不在 optimize/challenge 的 passthrough 分支强删坐标系（那会把「只改权重」的变体悄然改成另一个坐标系）；不把 `channels` 接进任何门禁（纯观测）。

### 4. 已知未闭合
① `channels` 只覆盖 `run()` 一个入口，`_fallback_specs` 内部各通道未细分；② 零轮归因的**结论**要等 ≥30 轮真实数据（本条只保证「可归因」，不保证已归因）；③ 继承型通道的混血源头（`population.json` 里的历史混血条目）未清理——A4 只是让它们**在入口被净化**，不是删除旧种群；④ `fixed_out` 口径变化后，D-136 期的历史行（旧口径）与新行（三分）**同文件并存**，回看时必须按 `at` 截断。

### 5. 回滚
`git revert <本提交>`（`strategy.py` 三处：funnel 行形状 / `_normalize` pop / `run()` 的 `channel_stats`）+ 重跑 A1 前的 `funnel_ledger` 不受影响（追加型）。

### 6. D-137b（同日收尾）— 输入侧三分 + 口径版本键 + 零轮回溯 + B 组结案

**① A1b 观测补强**：跟踪行再增 `atr_in / fixed_in / none_in`（**输入侧**三分类，与输出同源单一实现 `_exit_caliber_counts`）与 `exit_caliber="atr_fixed_none_v2"`（口径版本键，替代「按 `at` 截断」这种脆弱读法）。**判据价值**：`atr_in>0 ∧ atr_out==0` ⇒ ATR 提案被结构过滤吃掉；`atr_in==0` ⇒ 生成端根本没产出 ATR。这两件事在 v2 之前**无法区分**，是「零轮不可归因」的最后一块缺口。

**② 零轮回溯（生产，19 个 D-136 起可测轮次）**：`atr_out==0` 的轮次 **3 个（15.8%）**，全部为 `fixed_out>0`（40/30/40）——即**不是全灭，而是 ATR 侧全灭**；3 轮全部同时带 E1/E3/E4 三个 tag，`dropped` 90~110。机制与 D-135 的归因一致：`_filter_structurally_degenerate` 是**坐标系盲**的——它判的是因子组合的结构，ATR 与固定只是同一条结构的两种出场坐标 ⇒ 结构退化时**整条因子组合被剔除**，ATR 变体随之陪葬。**v2 之后**这一句可由数据自证（`atr_in`），不再需要推断。

**③ 混血源头已核实为空**：`evolution/population.json` 现有 **10 条、mixed = 0**（逐条检查 `params` 里 ATR∧Fixed 并存）⇒ §96 §4① 的「历史混血底座」在生产**已无存量**；`strategies/c15142.json` 的 10 条是 D-136 部署前的历史产物（wp 种子六键形态），新轮次 `mixed = 0`（c15146~c15165 实测）。A4 的入口互斥因此是**净增保证**，不是在补救活跃污染。

**④ B 组结案（不再挂账）**：
- **B1 假设族 × 坐标系耦合**（偶数轮 `factor_consensus` 全固定）：**不做**。它只在单轮内共线、跨两轮平衡，未见任何产出损失证据；改它要给 `_synthesize` 的相位再加一族维 ⇒ 改 spec 分布 ⇒ DSR/基线迁移。触发条件：`channels` 显示某族在 ≥30 轮内持续零产出（届时按族预算立项，而不是改相位）。
- **B2 `cf0ec280` 行指纹 36 行碰撞**：**不做**。修法是给 `line_fp` 加行号/上下文窗口 ⇒ 改变全部历史锚点的语义、必须全表重锚并**销毁既有链保证**（D-119 已论证过这条代价）。碰撞已由「显式行号」在重定位登记表里规避（第 6/7/8 版均钉 275）。
- **B3 `_mechanic_harden` 丢弃上游显式固定值**：**不做**。ATR 注入不可关闭是 D-136 的裁定（②③）；给它加开关＝门禁基线迁移。该行为已由 §96③ 与 `lock_a` 钉死、并在 bug_fix_log 认账。

**⑤ 结论**：A 组（A1/A1b/A2/A3/A4）与 B 组（B1/B2/B3）**全部结案**，无挂账项；D-137 的剩余工作只有「等 ≥30 轮后用 `atr_in` 出一次零轮归因报告」，它不再是需要裁定的未闭合项，而是**例行观测**。

---

## 99. D-138（日期待补证）— `15m+factor_consensus` 引导 / 负 OOS 僵尸驱逐（R2）/ 周频次基线 TPY≥52

**授权来源**：待补证（提交早于 `c502663`，本次未取证其提交信息）。
**改动范围**：待补证；据 `CODEMAP.md` 与 `AGENTS.md` 旧状态表，涉及 `nodes/strategy.py`（15m+factor_consensus 烧透避让与引导）、`population.py` / `evolve_pop.py`（超时负 OOS 僵尸驱逐 R2）、`evolve_gate.py`（TPY≥52）。

### 1. 裁定
待补证（仅能确认上述三项已合入并同步双端，见旧 `AGENTS.md` §5 第 2 行）。
### 2. 验收
待补证。
### 3. 明确不做
待补证。
### 4. 已知未闭合
① 原条目内容未在本宪法落盘，需按原提交补写；② 线上漏斗通过率观察结论待补证。
### 5. 回滚
`git revert <D-138 提交>`（提交号待补证）。

---

## 100. D-139（2026-11-23）— 因子饥饿自愈 / D-060 崩溃循环升级 / 日内 CEO 评审 / 300c 摘要短路 / Crypto+TradFi 提示词

**授权来源**：待补证。**提交**：`297e69c`（前置 `8b04ec9`：universe 纳入 `TRADIFI_PERPETUAL`，120d 下限 + quote_volume 排名，`scripts/{_universe_probe,build_universe_schedule,fetch_universe_1d,universe_1d_refresh}.py` + `tests/test_universe_tradfi.py`）。
**改动范围**：`ceo_review.py`、`main.py`、`nodes/learn.py`、`nodes/strategy.py`、`state.py`、`worker_pipeline.py`、`tests/test_knowledge.py`；新测试 `tests/test_d139_starvation_ceo_fixes.py`（+568/−27）。

### 1. 裁定
按提交信息：① 修复因子饥饿（strategy 候选池枯竭自愈）；② D-060 崩溃循环升级处置（`main.py`）；③ 日内 CEO 评审（`ceo_review.py`）；④ 300 cycle 摘要短路；⑤ 提示词覆盖 Crypto+TradFi 两类标的。具体阈值与行为细节待补证。
### 2. 验收
`tests/test_d139_starvation_ceo_fixes.py` 新增（项数与结果待补证）；`test_knowledge.py` D-006 哈希随禁区 `worker_pipeline.py` 更新。
### 3. 明确不做
待补证。
### 4. 已知未闭合
线上效果待补证。
### 5. 回滚
`git revert 297e69c`（如需同时回退 universe：`git revert 8b04ec9`），并同步回退 `test_knowledge.py` 的 `expected_hashes`。

---

## 101. D-140（2026-11-25）— analyze 提示词压缩 / notify·ladder·CEO 治理修复 / 自主日报 / DeepSeek 计价

**授权来源**：待补证。**提交**：`47dc0d9`。
**改动范围**：`ceo_review.py`、`daily_report.py`（重写，918 行改动）、`main.py`、`nodes/analyze.py`、`nodes/learn.py`、`nodes/strategy.py`、`relax_ladder.py`、`stats.py`、`token_usage.py`、`tests/test_knowledge.py`；新测试 `test_d140_daily_report_pricing.py`、`test_d140_token_notify_governance.py`（+1934/−513）。

### 1. 裁定
按提交信息：① 压缩 analyze 节点提示词；② 修复通知、放宽阶梯（`relax_ladder.py`）与 CEO 治理链路；③ 自主日报（`daily_report.py`）；④ `token_usage.py` 引入 DeepSeek 计价。细节待补证。
### 2. 验收
两个新测试文件（结果待补证）。
### 3. 明确不做
待补证。
### 4. 已知未闭合
放宽阶梯改动对线上门槛的实际影响见 D-146 §4③（OOS E 门槛实为 +0.15R）；其余待补证。
### 5. 回滚
`git revert 47dc0d9`。

---

## 102. D-141（2026-11-25）— Telegram CEO 双向桥 `tg_ceo_bridge`

**授权来源**：待补证。**提交**：`2ccc891`（主体）、`d103495`（空 `req_id` 守卫 + 测试隔离 board_request）、`a55df04`（systemd 直启时 nodes 目录入 `sys.path`）、`afb51b9`（近 6h 上下文 + 自然对话回复）、`9682389`（支持 `zone_proposal` 裁定，经 worker tier 人性化回复）；同期 `5715130`（`AGENTS.md` 改为分层测试，小改不强制全量）。
**改动范围**：新模块 `agent/tg_ceo_bridge.py`（初版 1114 行）、新单元 `deploy/trading-tg-ceo.service`、新测试 `tests/test_d141_tg_ceo_bridge.py`；`test_red_team_full_code_adversarial.py` 登记新模块。

### 1. 裁定
新增独立 systemd 服务承载 CEO↔Telegram 双向通道：接收消息、带近 6h 运行上下文回复、可对 `zone_proposal` 作裁定；空 `req_id` 不得落盘。
### 2. 验收
`test_d141_tg_ceo_bridge.py`（各提交递增用例，结果待补证）；线上 2026-11-26 实测 `trading-tg-ceo` active。
### 3. 明确不做
待补证。
### 4. 已知未闭合
待补证。
### 5. 回滚
`git revert 9682389 afb51b9 a55df04 d103495 2ccc891` + VPS `systemctl disable --now trading-tg-ceo`。

---

## 103. D-142（2026-11-25）— TG CEO 多行 JSON 解析修复 / 解锁 1h·4h 多模板搜索空间

**授权来源**：待补证。**提交**：`397e5df`。
**改动范围**：`nodes/strategy.py`、`tg_ceo_bridge.py`；测试 `test_d141_tg_ceo_bridge.py`、新增 `test_d142_multitf_search_space.py`（+526/−34）。

### 1. 裁定
① CEO 回复中的多行 JSON 可被正确解析；② strategy 搜索空间从单一周期解锁到 1h/4h 多模板。
### 2. 验收
`test_d142_multitf_search_space.py`（结果待补证）。
### 3. 明确不做 / 4. 已知未闭合
待补证。
### 5. 回滚
`git revert 397e5df`。

---

## 104. D-143 / D-143b（2026-11-26）— 系统瓶颈审计：现代出场 / 非 OHLCV 因果数据 / learn·knowledge 复健 / worker 松绑

**授权来源**：待补证（审计依据 `docs/SYSTEMIC_BOTTLENECK_AUDIT_20261126.md`）。**提交**：`8623090`、`6ba5ead`（D-143b）；VPS `1fa7205`。
**改动范围**：`backtest_lib.py`、`factor_combo.py`、`factor_eval.py`、`nodes/{challenge,knowledge,learn,strategy}.py`、`params.py`、`signal_sandbox.py`、`worker_pipeline.py`；新测试 `test_d143_exit_and_funnel.py`、`test_d143_learn_knowledge_rehab.py`、`test_d143_non_ohlcv_and_workers.py`；台账 `bug_fix_log.md` / `claims_ledger.md` 大幅重排。

### 1. 裁定
① 现代化出场键 `breakeven_r` / `ignore_signal_exit` / `max_hold_bars`；② 22/22 标的资金费率回填；③ 4 个结构因子 + 沙箱 `aux` 通道；④ learn 维护模式与知识库增量编译；⑤ worker/challenge 解封；⑥ D-143b：`knowledge.py` 的 combo_structure 扫描按 `population.json` 指纹缓存。终审底线一律不放宽。
### 2. 验收
三个新测试文件（结果待补证）；VPS 部署于 `1fa7205`。
### 3. 明确不做
不放宽任何终审底线（HANDOFF §1）。
### 4. 已知未闭合
RedVerifier 对 `funding_crowding` / `session_open_drift` 报「源码不可定位」，前视扫描降级（HANDOFF §4.2）。
### 5. 回滚
`git revert 6ba5ead 8623090`，同步回退 D-006 `expected_hashes` 并重新 `guard.grant()`。

---

## 105. D-144 / D-144b（2026-11-26）— 终态规格 / P0 `_symbol` 修复 / arXiv 真实研究 / 6h 另类数据采集 / CEO 简报感知

**授权来源**：待补证。**提交**：`6a3400c`、`93f5852`（D-144b）；VPS `bb6d5ce`。
**改动范围**：新文档 `docs/AUTONOMOUS_RESEARCH_ENDSTATE_SPEC.md`；`ceo_review.py`、`nodes/learn.py`、`nodes/strategy.py`、`tg_ceo_bridge.py`；新脚本 `scripts/collect_alt_data.py`、新单元 `deploy/trading-alt-data.{service,timer}`；新测试 `test_d144_alt_data_and_ceo_brief.py`、`test_d144_p0_research_and_symbol_fix.py`。

### 1. 裁定
① strategy 结构过滤预检透传 `_symbol/_tf`；② learn 接入纯标准库 arXiv q-fin 论文 + 行情快照；③ 6h 定时采集 funding/oi/taker_ls/top_pos_ls/top_acct_ls/cross_basis；④ CEO 可见 `evolution/engineering_briefs.json`；⑤ D-144b：`refresh_research_briefs` 的 `chat_search max_tokens=3000`（推理预算）。
### 2. 验收
两个新测试文件（结果待补证）；VPS `research_briefs` 含真实 arXiv（HANDOFF §2.1 P2-3 ✅）；`trading-alt-data.timer` active。
### 3. 明确不做
待补证。
### 4. 已知未闭合
`backtest_lib`/`worker_pipeline` 回测路径 `_symbol` 注入当时未在线上确认（由 D-146 定位到真实根因为覆盖地板）；CEO D-143/D-144 简报线上确认待补证。
### 5. 回滚
`git revert 93f5852 6a3400c` + VPS `systemctl disable --now trading-alt-data.timer`。

---

## 106. D-145 / D-145b（2026-11-26）— P1–P3：多因子交付 / 高阶结构因子 / 假设闭环 / 组合引擎 / CEO 接线

**授权来源**：待补证。**提交**：`9a69674`、`27e0551`（D-145b）；交接 `f18c7ff`、`c2436fb`；VPS `809f951`。禁区授权 `guard.grant(['deliver.py','worker_pipeline.py','nodes/evolve.py'], ..., 'D-145')`，2026-11-27 05:15 到期。
**改动范围**：`deliver.py`、`factor_combo.py`、`params.py`、`nodes/{evolve,learn,self_improve,strategy}.py`、`worker_pipeline.py`、`ceo_review.py`、`tg_ceo_bridge.py`；新模块 `hypothesis_registry.py`、`portfolio_engine.py`；新测试 `test_d145_p1_deliver_and_structures.py`、`test_d145_p2_hypothesis_loop.py`、`test_d145_p3_portfolio_and_wiring.py`（+4045/−52）。

### 1. 裁定
① P1：`deliver.py` 支持 `factor_combo`/`factor_rank`/`factor_consensus` 打包（`_SIG_SOURCES` 8 老键与两道硬闸不变）；新增因子 `pair_spread_zscore` / `oi_price_divergence` / `basis_mean_reversion` 与可选 `event_gate`（默认关）；② P2：`hypothesis_registry` 状态机（3 败转 falsified，上限 200）、`prune_stale_implement_queue`（>500 cycle 归档）、`hypotheses_block`；③ P3：`portfolio_engine`（|ρ|<0.50 正交 + 反波动率），evolve 每轮末尾 `sync_cycle` + 组合评估（失败只记日志）；CEO 可见 `hypothesis_summary` / `portfolio_digest`；④ D-145b：新模块登记 D-006 stdlib 守卫，隔离 learn/ceo_review 测试副作用。
### 2. 验收
本地全量 `Ran 1691 tests — OK (skipped=13, expected failures=1)`，gate15 0 real socket；`secret_scan` 0；VPS 定向 24 + D-006 2 项 OK；18 文件 SHA1 一致；05:19 重启三服务 active（cycle=18053）。
### 3. 明确不做
终审底线不放宽；真正双腿配对、横截面轮动、小样本快筛、族冷却未做（HANDOFF §2.1）。
### 4. 已知未闭合
见 HANDOFF §2.1：P1-1b 收益对账 ❌；P1-2a/2c 仅因子/过滤门；P2-4/P2-5 假设不回填因子名 ⇒ 永不证伪；P2-6 pending 13 未归零；P3-3 未传 `returns_by_key` ⇒ 相关性过滤不生效；manifest `template` 字段为 None；CEO D-145 简报未发。
### 5. 回滚
本地 `git tag pre-d145-p1p2p3-20261126`；VPS `/home/ubuntu/backup_d145_20261126/` + git 回退 `bb6d5ce`；同步回退 `test_knowledge.py` `expected_hashes` 并重新 `guard.grant()`。

---

## 107. D-146（2026-11-26）— 流因子覆盖地板整体清零修复：可见降级 + 缺 `_symbol` fail-closed

**授权来源**：待补证（HANDOFF §4.1-2 指派的优先级 1）。**提交**：`bdc1604`。
**改动范围**：`trading/agent/factor_combo.py`（+64/−10）+ 新测试 `tests/test_d146_flow_factor_visibility.py`（123 行）；非禁区，零新建业务模块。

### 1. 裁定
① **根因**：`oi_price_divergence` / `basis_mean_reversion` 末尾 `covered < 0.5*n ⇒ return [0.0]*n`。OI 仅约 30 天滚动、回测窗口数年 ⇒ 覆盖率恒 <50% ⇒ 覆盖段内真实信号也被整体抹零；线上 BTC/ETH/SOL 实测非零率 **0.0%**。D-145 冒烟时非零正常是因为只取了 600 根（窗口短于数据覆盖）。
② **修法**：覆盖段输出真实值、段外为 0；`covered < n` 或数据缺失时 `[FACTOR-DEGRADED]` 告警，按 (因子, symbol, tf) 去重只告一次（AGENTS.md「降级必须可见」）。
③ **fail-closed**：`_symbol` 为空且无 `_oi_rows`/`_basis_rows` 注入 ⇒ `raise ValueError`（D-015），不再静默返回 0；无 `rows` 同样 raise。
④ 新增诊断函数 `flow_factor_coverage(name, rows, params)` 返回非零 bar 占比。
### 2. 验收
`tests/test_d146_flow_factor_visibility.py`（新增）；上线后最近 400 根覆盖率 **OI 0.97 / 基差 0.47**；VPS 备份 `/home/ubuntu/backup_d146_20261126/`。用例数与 VPS 提交号待补证。
### 3. 明确不做
不改覆盖段外的取值语义（仍为 0，而非插值/前向填充，避免前视）；不改终审门槛。
### 4. 已知未闭合
① 长窗口回测中覆盖段只占尾部 ⇒ 因子在早期样本为 0，IC/终审评估对其天然不利，需随数据累积复评；② fail-closed 后若某回测路径确实漏传 `_symbol` 将显式报错——需观察线上日志是否出现该 ValueError；③ **另记**：线上 OOS E 门槛实为 **+0.15R**（放宽阶梯生效），而代码注释写 0.20R，注释与实效不一致，待单独裁定是否修注释。
### 5. 回滚
`git revert bdc1604`；VPS 用 `/home/ubuntu/backup_d146_20261126/` 还原 `factor_combo.py` 并重启 `trading-agent`。

---

## 108. D-147（2026-11-26）— DSR 有效 N / 分层 V 口径修正 + deliver 逐笔一致 + 假设↔因子绑定 + 组合 OOS 收益

**授权来源**：待补证。**提交**：本地 `5bb77d5`；VPS `e6dcd86` / `9c2d247`。禁区授权 `guard.grant(['deliver.py','nodes/evolve.py'], ...)`，2026-11-26 06:19 起有效 24h；`evolve.py` D-006 哈希 `dc35ee72aa3eb45fb8a647fda71eb6c6`。
**改动范围**：`deliver.py`、`nodes/evolve.py`、`nodes/strategy.py`、`hypothesis_registry.py`、`portfolio_engine.py`、`trials_ledger.py`；新模块 `dsr_effective.py`；新测试 `test_d145_p2p3_followup.py`、`test_d146_deliver_pnl_reconcile.py`、`test_d147_dsr_effective_n_v.py`（14 文件 +947/−26）。

### 1. 裁定
① **DSR 口径（`dsr_effective.py`，`trials_ledger` 接入）**：修正前 N=545,195（Welford 累计全历史，每标的、每次重跑各计一次）、V=2.198、SR0=7.04，过门需年化 SR≈8，正对照 SR 1/1.5/2 的 p≈1，对现实策略构造性不可达。修正后 N 取去标的后唯一结构簇数（下限 2500）；V 按 (template,tf) 分层、层内去均值后取 MAD（下限 max(0.5/years, 0.5)）。线上台账估算 N=2500（簇 1246）、V=2.537、SR0=5.59。p 阈值不变；日志新增 `[DSR-D147]` 行，同时打印新旧口径。
② **deliver 逐笔一致**：ATR 改为 `atr14[i-1]/open` 并夹在 [0.002, 0.15]；实现 `breakeven_r`；`StrategyDecision` 增加 `leverage`；`_sig` 注入 `_signal_mode`；新增 `simulate()` 复用 `backtest_lib.run_backtest`；manifest 增加 `template` 字段。
③ **假设↔因子绑定**：`strategy` 新增 `_directed_hypothesis_specs`（每轮 ≤2 条）；`mark_testing(factors=)` 回填因子，使证伪可触发。
④ **组合 OOS 收益**：终审通过时写入 `evolution/oos_returns/`，经 `evaluate_from_pop` 传入 `returns_by_key`。
### 2. 验收
负对照 2000 个零 edge 策略假阳性率 0/2000；正对照 SR 1.5/2/3 过门率 0/0/0.245；三族 × 四种出场共 12 组逐笔对账全部通过（`test_d146_deliver_pnl_reconcile.py`）。
### 3. 明确不做
不改 p 阈值、不放宽终审底线；双腿配对、横截面轮动等新结构推迟到 DSR 可达后再评估。
### 4. 已知未闭合
① SR<3 仍过不了 DSR——3 年样本 + N 下限 2500 的功效限制，非 bug；② `trials_clusters.json` 只能从在库窗口回填，已裁剪历史无法恢复；③ `evolve_gate` 的 `dsr_inputs` 白名单未加 `*_legacy` 字段；④ BNK 实盘端对 `leverage` 字段契约未核对。
### 5. 回滚
本地 tag `pre-d147-dsr`、`pre-d146-deliver`；VPS 备份 `/home/ubuntu/backup_d147_20261126/`。

---

## 109. D-148 / D-148b（2026-11-26）— 测试上下文硬禁真实外发（Telegram 测试刷屏根因修复）

**授权来源**：待补证。**提交**：本地 `794213c`、`a1a6c0e`（D-148b）。
**改动范围**：`trading/agent/notify.py`（+27）、`trading/tests/_gate15_guard.py`、新测试 `trading/tests/test_d148_no_real_notify_in_tests.py`。

### 1. 裁定
① **事故**：2026-11-26 06:12–06:16 Telegram 董事会频道连续收到 5 条「Level 6 cycle=500」刷屏。
② **根因**：本地子代理跑 `test_relax_ladder` 时真实外发——`notify._deliver` 只认 `DSH_TEST_MODE`/`NOTIFY_SINK`，不认 pytest/unittest 运行器标记；`load_env` 在 import 时即加载 `agent.env` 真实 token；gate15 socket 间谍只在被 import 时生效，单文件运行时不在场。
③ **修法**：`notify._send_via_bridge` 与 `_send_direct` 首行调用 `_real_net_forbidden`，测试上下文外发恒为 0（含 `high=True`）；新增 `test_d148` 共 7 用例（含反控）；gate15 增加 `ORIGINALS`。
### 2. 验收
全量 1726 tests OK（skipped=13）。处置：期间线上服务停机，06:30 恢复，三服务 active，cycle 18062。
### 3. 明确不做
不改通知业务语义与 relax_ladder 逻辑。
### 4. 已知未闭合
① relax_ladder 仍处 Level 6 终态，靠 `was_terminal` 防重复通知；② Q010 压力费差依旧。
### 5. 回滚
`git revert a1a6c0e 794213c`。

---

## 110. D-149a / D-149b（2026-11-26）— self_improve 写新因子通道 + 簇级证据合并晋升路径

**授权来源**：待补证。**提交**：D-149a 本地 `727f473`（VPS 已部署）；D-149b 本地 `9c0a4ec` + `21cb18c`，VPS `f061fe6`。禁区授权 `guard.grant` 于 2026-11-26 07:17：`backtest_lib.py`（MD5 `d905c9af937908ad7b32459d086e67ce`，已更新 D-006 锚）、`nodes/evolve_gate.py`（MD5 `c9e54c3200a1b291e398c0e07c9c5cd2`）。
**改动范围**：`nodes/self_improve.py`、新模块 `pooled_evidence.py`、`nodes/evolve_gate.py`（`_final_gate`）、`backtest_lib.py`（`run_backtest(return_oos_series=False)`）；新测试 `test_d149_self_improve_api_codegen.py`。

### 1. 裁定
① **D-149a 根因**：VPS 未装 opencode CLI，近 7 天 `OC_CLI_FAIL` 共 66 次；`self_improve` 工具环只能对已有文件精确替换，`signals_custom` 不在白名单，「按假设写新因子」从未成功。
② **D-149a 修法**：新增 `probe_cli()`（进程内只探测一次并缓存，探测不到则关闭 `llm.OC_ENABLED` 并 `log.warning`）；新增 `write_signal` 工具——路径仅限 `signals_custom/<snake>.py`；过 `guard.is_forbidden`；只新建不覆盖；每次 ≤2 文件、单文件 ≤20k；过 `signal_sandbox.compile_signal`；签名须 8 参带 `aux=None` 并通过输出契约检查；回滚时删除新建文件。
③ **D-149b 簇级证据合并**（`pooled_evidence.py`，接 `evolve_gate._final_gate`，作为 DSR/置换之外的额外晋升路径）：触发条件为单标的 DSR 未过、同一 `structure_key` 台账中 ≥2 个标的且含本标的；簇成员取该结构实际回测过的全部标的，不得事后挑选；缺成员以 search 模式重跑，锁定段物理截掉；每轮最多评估 2 个簇。每个成员须过六项底线（OOS E、F1、F2、F3、9 bps 压力、锁定隔离），任一不过 fail-closed。簇内等权合并为日收益，按 D-147 的 N、V 计算 DSR，p 阈值不变；置换检验对所有成员用同一分块循环置换，阈值 0.02。簇级通过后仍须过单标的锁定集；WF、CPCV、最近段、灾难亏损等其余门禁保持单标的口径。日志前缀 `[POOLED-D149]`。
④ `backtest_lib.run_backtest` 新增 `return_oos_series=False`，默认行为逐位不变。
### 2. 验收
D-149a：`test_d149_self_improve_api_codegen.py` 5 条。D-149b：负对照 ρ=0/0.5/0.8 假阳性均 0%，端到端 ρ=0.3 为 0/20；正对照 ρ=0 时 SR1.5 过门 62%、SR2 过门 100%，ρ=0.3 时 SR2 不过（有效独立数约 3，功效极限），单标的路径全部为 0；全量 1748 tests OK。VPS 实测 15m 相关性：多数标的对 ρ 在 0.1–0.4，CL 与其他标的负相关，XAU/XAG、BTC/ETH/SOL、SOXL/MU/SKHYNIX 组内 0.7–0.9。线上：07:18 三服务 active，无 Traceback；06:32 起每轮生成 2 条定向假设 spec，假设台账由全部 proposed 变为 proposed 10 / testing 6。
### 3. 明确不做
不改 p 阈值与置换阈值；不放宽任一单标的底线与锁定集隔离；WF/CPCV/最近段/灾难亏损不改为簇级口径。
### 4. 已知未闭合
① 线上 `LLM_PROVIDER=opencode_go` 时，其他节点的 `llm.chat` 在 `self_improve` 运行前仍会尝试 CLI；② 沙箱可用内建函数很少；③ 等权合并在高相关簇里功效接近 0，逆协方差加权或去 β 需另做负对照；④ canary 与 positive_control 走新路径未逐条断言；⑤ 重跑成员消耗算力。
### 5. 回滚
tag `pre-d149b`、`pre-d149-pooled`；VPS 备份 `/home/ubuntu/backup_d149_20261126/`。

---

## 111. D-150（2026-11-26）— 撤销董事会 LADDER_5 批准（关闭 relax_ladder DSR 旁路）

**授权来源**：用户授权最高负责人自主决策（本项为收紧，不是放宽）。**提交**：本地 `2120480`；VPS 2026-11-26 07:43 部署。
**改动范围**：`trading/agent/board_request.py`（新增 `revoke`）、新测试 `trading/tests/test_d150_board_revoke.py`、一次性运维脚本 `scripts/revoke_ladder5.py`。

### 1. 裁定
① **发现**：线上 relax_ladder 处 level 5 且董事会已批准 `LADDER_5`，`dsr_pass` 走「观测 Sharpe ≥ 入场前历史 p99 快照」旁路（`relax_ladder.py:801-833`），线上 p99=2.97；07:34 一个 Sharpe 3.98 的候选借此过了 DSR（后被其他门拒绝）。
② **根因**：该旁路是 D-147 前 DSR 构造性不可达时的应急手段；D-147 修正口径后，它比正确门槛宽得多，且不考虑样本长度。
③ **处置**：`board_request.py` 原无撤销接口（注释称批准等同永久）。新增 `revoke(req_id_or_item, by, note)`：`approved`→`revoked`，留 `revoked_at`/`revoked_by`/`note`，并保留原批准字段；`is_approved` 对 revoked 返回 False；digest 增 `n_revoked`/`revoked_items`。
### 2. 验收
`test_d150_board_revoke.py` 6 例（含 level=5 撤回后 `dsr_pass` 回到 p≤0.05 逐值比对）；全量 1770 tests OK。VPS 07:43 部署，执行 revoke 返回 True，`is_approved(LADDER_5)=False`，重启后三服务 active。
### 3. 明确不做
不改 DSR p 阈值、不改 relax_ladder 其余逻辑、不 unlock 阶梯。
### 4. 已知未闭合
① 阶梯仍处 level 5/6 终态标记；② 单标的 SR<3 难过 DSR，依赖簇级路径（D-149b）；③ 是否 unlock 阶梯待线上数据。
### 5. 回滚
恢复 VPS 备份 `/home/ubuntu/backup_d150_20261126/ceo_orders.json` 即恢复批准（同目录另存 `board_request.py`）。

---

## 112. D-151（2026-11-26）— 假设前置淘汰记账与 ingest 去重（testing 假设 trials 恒 0）

**提交**：本地 `d38164a`；VPS `623c895`。
**改动范围**：`trading/agent/hypothesis_registry.py`、`trading/agent/nodes/strategy.py`、新测试 `trading/tests/test_d151_hyp_prestage_reject.py`、一次性运维脚本 `trading/scripts/d151_dedupe_hypotheses.py`。

### 1. 裁定
① **发现**：线上取证，16 条 testing 假设 trials 全为 0。
② **根因**：定向 spec（`[HYP-DIRECTED]`）都在终审前被淘汰，而 `sync_cycle` 只记终审结果；另外 ingest 不去重，16 条中 14 条是 `funding_crowding`+`funding_momentum` 重复。
③ **处置**：`register_directed_spec` 把定向 spec 登记进 `hyp_directed_pending.json`；`sync_cycle` 中 `_settle_directed_pending` 对本轮未进终审的假设按 id 记一次前置失败（`record_trial_outcome` 新增参数 `match_factors=False`）；ingest 与定向生成按因子集合去重；`d151_dedupe_hypotheses.py` 清理存量重复。
### 2. 验收
新测试 `test_d151_hyp_prestage_reject.py`。VPS 部署前备份 `backups/d151_20261126_083121` 与 `evolution/hypothesis_registry.json.bak_d151_20261126_083250`；去重后 archived 14 / proposed 5 / testing 2；重启后三服务 active，无 Traceback。
### 3. 明确不做
不改任何终审底线，不动禁区文件。
### 4. 已知未闭合
① 副作用：回测整体崩溃的那一轮，定向 spec 也会被记一次前置失败；② `funding_crowding`、`session_open_drift`、`btc_lead_lag` 的 RedVerifier 前视扫描报「源码不可定位」，一直降级。
### 5. 回滚
恢复 `evolution/hypothesis_registry.json.bak_d151_20261126_083250` 与 `backups/d151_20261126_083121`，代码回退 `d38164a`。

## 113. D-152（2026-11-26）— 内建结构因子前视扫描回退：从 `factor_combo` 取源码（「源码不可定位」恒降级）

**提交**：本地 `ee2698a` + `ef915c3`；VPS `a16a728`。
**改动范围**：`trading/agent/worker_pipeline.py`（新增 `_builtin_factor_trees`，接入 `_factor_lookahead_check`）及对应测试。

### 1. 裁定
① **发现**：`worker_pipeline._factor_lookahead_check` 对内建结构因子（`_STRUCTURAL_NON_OHLCV_CATALOG` 中的 7 个，含 `funding_crowding`、`session_open_drift`、`btc_lead_lag` 等）恒报「源码不可定位」，前视检查对这些因子实际失效（即 D-151 §4 ②）。
② **处置**：新增 `_builtin_factor_trees`，从 `factor_combo` 取因子本体及其直接调用的辅助函数做 AST 扫描；否决语义不变（检出违规仍否决，取不到源码仍按原路径降级）。
③ **实测**：扫描结果 7 个内建结构因子 0 违规。
### 2. 验收
全量 1777 tests OK（skipped 13，expected failure 1）。上线：回滚 tag `d152-baseline`=`acf9642`；VPS `a16a728`，线上 md5 `1cc7528f494bcaad3b046d246584b21f`，已 `guard.grant`，备份 `backups/d152`；08:43 重启后三服务 active、无 Traceback。
### 3. 明确不做
不改 `signal_sandbox` 扫描器本身（修盲区需动它，本次不做）；不改终审底线与否决语义。
### 4. 已知未闭合
① 扫描器只对 `for` 循环变量做污点分析，下标以参数传入辅助函数的写法识别不了；② 外部序列（funding、跨标的等）与 K 线的时间对齐不在扫描覆盖内；③ 上述两项需改 `signal_sandbox`，留待后续独立条目。
### 5. 回滚
代码回退至 tag `d152-baseline`（`acf9642`）；VPS 恢复 `backups/d152` 后重启三服务。

## 114. D-153（2026-11-26）— 定向假设续测：testing 假设每轮再出 spec（假设台账永远走不到 falsified/validated）

**提交**：本地 `c3c9d1f`；VPS `7106d8f`（`strategy.py` 两端 SHA1 `96b248b5a75ec99242f15ab83990d519e22c5558`），08:52 重启后三服务 active、无 Traceback。
**改动范围**：`trading/agent/nodes/strategy.py`（`_directed_hypothesis_specs`）、新测试 `trading/tests/test_d153_hyp_retest.py`、`docs/claims_ledger.md` 锚点续接（C-2026-11-26-09）。

### 1. 裁定
① **发现**：D-151/D-152 上线后线上取证，08:33 之后定向 spec 0 条、`hyp_directed_pending.json` 不存在、prestage 记账 0 次；台账 testing 2 条（trials 0）、proposed 5 条（瓶颈类 topic，factors 为空）。
② **根因**：`_directed_hypothesis_specs` 只从 `next_proposed` 取候选；5 条 proposed 的瓶颈类 topic 匹配不上 `_HYPOTHESIS_FACTOR_MAP`，映射为空被跳过；2 条 testing 在 D-151 前已 `mark_testing`，不会再出 spec，且 D-151 的 `_busy` 去重把它们自己的因子集合也挡住。结果是 testing 假设永远等不到 3 次失败。
③ **处置**：候选改为「testing 且 failures<3 优先（按 `updated_cycle` 从旧到新轮换），其后 proposed」；testing 假设直接用自身 factors，至少 2 个结构内建因子，否则跳过；每轮照旧 `register_directed_spec`；`_busy` 只拦另一条假设占用同一因子集合，不拦自身；总数仍受 `MAX_DIRECTED_SPECS_PER_CYCLE=2` 限制，不抬高 DSR 的 N。映射不了的 proposed 保持 proposed，一次性 `log.info` 说明「无可映射因子」（无现成不占名额状态，不新增状态值）。
### 2. 验收
`py -3.11 -m pytest -q tests/test_d153_hyp_retest.py tests/test_d151_hyp_prestage_reject.py tests/test_d145_p2p3_followup.py tests/test_d145_p3_portfolio_and_wiring.py tests/test_knowledge.py` → 44 passed；`py_compile` 通过；`scripts/check_claims.py` 退出码 0。上线：已部署（VPS `7106d8f`，见本节“线上验证”）。
### 3. 明确不做
不改终审底线、不动禁区文件（`hypothesis_registry.py`、`strategy.py` 均不在 `FORBIDDEN_FILES`），不新增假设状态值，不给瓶颈类 topic 硬套因子。
### 4. 已知未闭合
① 瓶颈类 proposed 仍无出口，需另行设计映射或归档机制；② D-151 遗留副作用仍在：回测整体崩溃的一轮也会记一次前置失败，续测后该副作用会更快推进 falsified。
### 5. 回滚
代码回退 `c3c9d1f`；台账无数据迁移，无需恢复文件。
### 6. 线上验证
闭环已跑通：cycle 18080 生成 2 条续测 spec；`hyp_f0e3128269`、`hyp_4bbcb2e134` 于 cycle 18082 达 3/3 前置失败转 `falsified`（原因 `prestage:未进入终审`）；随后 `hyp_e0cb5e0992`、`hyp_de0e1b7095` 接续测试各 1/1。09:22 实测 cycle 18084，台账 archived 14 / proposed 6 / falsified 2 / testing 2，validated 0。08:52 后无 Traceback、无回测故障；唯一可疑日志为 08:57 `ARK_FAST_RETRY` LLM 读超时（正常重试），故本次证伪不是 D-151 副作用所致；前视扫描「源码不可定位」0 次。09:23 清理备份，VPS 仅留 `backups/d153`（172K，原 5.5M）。

## 115. D-154（2026-11-26）— 因子挖掘通道与定向假设去重（假设台账只在两组 funding 因子上换 tf 空转）

**提交**：本地完成，未提交；待部署。设计稿 [`docs/DESIGN_factor_mining_D154.md`](../docs/DESIGN_factor_mining_D154.md)。
**改动范围**：`trading/agent/{graph.py,hypothesis_registry.py,nodes/challenge.py,nodes/learn.py,nodes/strategy.py,trials_ledger.py}`、新模块 `trading/agent/factor_miner.py`、`trading/deploy/trading-agent.service`、新测试 `trading/tests/test_d154_*.py`、`trading/tests/test_red_team_full_code_adversarial.py`；`docs/claims_ledger.md` C-2026-11-26-10/11/12。

### 1. 问题与证据
① 40 条 falsified 中 37 条是两组 funding 因子换 tf 重测，Sharpe 中位数 -1.09——证伪在同一组合上反复发生，没有产生新信息。
② 从知识到因子的通道断了：知识条目与研究主题无法落成可回测的新因子，定向 spec 只能在既有少数结构因子上打转。
③ lv6 终态下主循环空转。
④ `btc_lead_lag` 在 BTCUSDT 上评估时 IC 恒为 0（领先自身无意义）。

### 2. 改动
**D-154a 定向假设**：定向 spec 优先用假设自身 `factors`，按 `_factor_exists` 校验；无效时回退关键词映射；映射不到标 `data_gap`。`DIRECTED_WEIGHTS`/`TFS`/`MAX_FACTORS` 可配置。已证伪组合以 `combo_key` 归并为 `duplicate_of`（`mark_inherited_falsified`）；同组合跨 tf 证伪满 `COMBO_COOLDOWN_FALSIFIED=3` 次整体冷却（`combo_falsified_status`）。prestage 原因格式 `prestage:<门>@c<cycle>[sharpe,E,trades]`（`_prestage_detail`），取不到门写 `unknown_gate`。`trials_ledger` 每行带 `hyp_id`、`rationale`。`next_proposed` 加因子冷却（`FACTOR_COOLDOWN_K=5`）与 `COLD_QUOTA=30%`（冷门/新入池因子取自 `recent_pool_factors`）。trades=0 记 `invalid_trials`，累计 3 次标 `data_gap`。challenge 淘汰定向假设时打 `[HYP-DIRECTED-ELIM]` 并调 `record_discard`。unit 改为 `MemoryHigh=5G`、`MemoryMax=5500M`。
**D-154b 因子挖掘**：`factor_miner.py` 两条通道——① LLM 通道每天 3 个名额（`miner_day.json`，不占 D-060 名额），流程为静态快拒 → `signal_sandbox.register` → 数值合理性检查，缺数据记 `data_gaps.json`；② `absorb_oss` 按确定性公式吸收开源因子库，幂等。shadow 只写 `signals_custom/_shadow/`，`recent_factors` 只返回 on 模式产物。`graph.factor_miner_tick`：lv6 时优先执行，每天一次摘要。LLM 角色 `factor_miner` 用 `deepseek-v4.1-flash`、档位 high。`btc_lead_lag` 属 `CROSS_ASSET_STRUCTURAL`，改在 `CROSS_ASSET_EVAL_SYMBOL`（默认 ETHUSDT）上评估。
本地 shadow 实测：Alpha101 通过 21/22，Alpha158 9/9，加密结构因子 6/10（4 个缺 OI/清算/基差/盘口数据，记 data_gap）。Alpha191、Alpha360 未做：191 需截面数据或 VWAP，360 是特征不是信号。

### 3. 开关与回退
`FACTOR_MINER_MODE=off|shadow|on`，默认 `shadow`（非法值按 shadow，不入池）。回退：设 `FACTOR_MINER_MODE=off`（`factor_miner_tick` 直接返回、不导入模块）；代码级回退为还原本节改动文件，unit 内存限额一并还原。台账新增字段为追加式，无需数据迁移。

### 4. 验收
本地 `cd trading && py -3.11 -m unittest discover -s tests -q` → OK；`scripts/check_claims.py` 退出码 0。上线后观察：falsified 不再集中于同一组合换 tf；`data_gap` 与 `unknown_gate` 计数可见；shadow 摘要每天一次；`btc_lead_lag` IC 不再恒为 0；无 OOM。shadow 观察期满再评估切 on。

### 5. 未改的禁区
`optimize`/`control`/`worker_pipeline` 淘汰路径仍记 `unknown_gate`——这几处属禁区，未接入门名；worker 角色思考档位在禁区 `config.py` 中，未调整。

## 116. D-154c（2026-11-26）— 假设必填池内因子、开源吸收独立开关、data_gap 复活与空台账防饥饿

**提交**：本地完成，未提交；待部署（线上为 c1fd8d0，本地 D-154 为 0d344e7）。
**改动范围**：`trading/agent/{factor_miner.py,graph.py,hypothesis_registry.py,nodes/strategy.py,nodes/learn.py}`；测试 `trading/tests/test_d154c_factor_fill.py`（新）、`test_d154_factor_miner.py`、`test_d154_directed_hypotheses.py`、`test_d145_p2_hypothesis_loop.py`；`docs/claims_ledger.md` C-2026-11-26-13/14。

### 1. 实测证据（D-154 上线 25 分钟）
① 台账清空：falsified 51、archived 14、data_gap 10，proposed 0、testing 0。新增 10 条 data_gap 均为 `data_gap:no_valid_factor_combo` 且 `factors=[]`；另一批为 `inherited:combo_cooled:funding_crowding+funding_momentum falsified×27`。去重与冷却按设计生效，但 worker / chat_search 来源基本不填 `factors`（或只填 funding），定向通道无可测对象。
② 开源吸收 shadow：Alpha101 21/22、Alpha158 9/9、加密 6/10，全部过 `signal_sandbox.register` 完整门；但 shadow 不入主池，假设生成器与 `recent_factors()` 看不到这 36 个因子。
③ LLM 通道 3 次 `deepseek-v4.1-flash`（role=factor_miner）：1 次被拒（恒为 0）；其余 2 次结果在线上 `evolution/factor_miner_ledger.json`，本地无该文件，未核实（待验证）。

### 2. 决定与改动
**A 开关拆分**：新增 `FACTOR_MINER_OSS_MODE`（off|shadow|on，默认 on，非法值按 shadow）专控开源确定性吸收；LLM 代码仍由 `FACTOR_MINER_MODE`（默认 shadow）控制。`validate_and_register(run_mode=)` 显式传模式；`absorb_oss` 用 `oss_mode()`，幂等不变（已在池 base 名跳过、同 fid+mode 账本去重）。`recent_factors()` 按通道各自开关返回 on 入池产物。`tick`/`graph.factor_miner_tick` 两者均 off 才不导入模块。
**B 假设必填 factors**：`hypothesis_registry.ingest_from_sources`（research_briefs/chat_search、worker_hypotheses、audit_bottleneck 三入口的唯一汇合点）对每条新 proposed 调 `assign_factors`：保留自带且在池、未冷却的因子，不足按机制关键词（`_MECH_FACTOR_KEYWORDS`）从池中挑，新入池 > 冷门 > 计数少优先；挑不到入库即 `data_gap:no_valid_factor_combo@ingest`。COLD_QUOTA 30% 在生成时按批内累计强制（`require_cold`），不再只靠排序。池 = 结构内置因子 + signals_custom 主 registry（`available_factors`），存在性走 `strategy._factor_exists`。`learn.refresh_research_briefs` 提示词注入 `prompt_factor_block`（冷门/新入池在前、冷却标禁用），brief 透传 `factors`。`strategy._directed_hypothesis_specs` 在自身/关键词映射不足时再调 `pick_factors_for` 兜底，单因子附 `state_gate=trend_up`。worker 假设由禁区 `worker_pipeline.py` 写出，**未改该文件**，在下游 ingest 补齐。
**C data_gap 复活**：`revive_data_gaps` 每轮（`sync_cycle` 末尾）对 `no_valid_factor_combo` 的 data_gap 重选因子（factors=[] 走 B 兜底），成功即回 proposed，每轮 ≤`HYP_DATA_GAP_REVIVE_N`（默认 4）。其他原因（如 zero_activation）不动。
**D 防空台账饥饿**：proposed=testing=implementing=0 时 `seed_starvation` 从新入池/冷门、未冷却因子确定性生成 ≥2 条（`starvation_seed`，单因子与因子+trend_up 交替，tf 按 1h/4h/15m 轮换，同 combo@tf 已证伪跳过）。

### 3. 开关与回退
`FACTOR_MINER_OSS_MODE=off` 停开源入池（已入池因子不自动撤回，需要时人工从 registry 删除）；`FACTOR_MINER_MODE=off` 停 LLM；`HYP_DATA_GAP_REVIVE_N=0` 停复活。代码回退为还原本节文件；台账新增 `gate` 字段为追加式。

### 4. 验收
定向 `test_d154c_factor_fill`/`test_d154_*`/`test_d145_p2_hypothesis_loop` OK；全量 `unittest discover` OK；`check_claims.py` 退出码 0。上线后观察：proposed/testing 不再同时为 0；新 proposed 的 factors 非空且在池；`[D-154c]` 复活/兜底日志；开源因子出现在 `recent_factors()`。

### 5. 未改的禁区
`worker_pipeline.py`（worker 假设生成入口）未动，factors 在下游 `ingest_from_sources` 补齐。

## 117. D-155a（2026-11-26）— 定向假设在 optimize/control/worker_pipeline 被淘汰时补记丢弃门；Worker 推理档分层

- **现象**：D-154 上线后最新两条证伪均为 `prestage:unknown_gate`。`_prestage_detail` 只在 discards 里按 `hyp_id` 或 spec key 命中；challenge 之外的淘汰点（optimize、control、worker_pipeline）从不记 discard，且 optimize 变体的 rationale 被改写为 `因子置信域优化@…`，丢失 `[HYP-DIRECTED]` 标签。
- **决定**：
  1. 新增 `agent/directed_elim.py`：`directed_hyp_id`（与 `hypothesis_registry` 同一正则，内联避免节点层反向依赖）、`record_discard`（与 `trials_ledger.record_discard` 同文件同行格式，额外带 `hyp_id` 字段）、`record_directed_elim(cycle, cand, stage, detail)`：仅对定向候选写一行 `[HYP-DIRECTED-ELIM]` 日志 + discard（带 sharpe/E/trades/tpy）。`trials_ledger.py` **未改**（其 868 行守卫与 20+ 行位锚点不允许中间插行）。
  2. 淘汰点普查与补记（**判据一字未动，只在既有 `continue`/截断/判定之后记账**）：
     - optimize：非多因子族过滤、入口三重门（TPY/E/Payoff）、家族 slot 竞争（`optimize_slots`）、家族内只取最强成员、变体落库门（TPY/E/Payoff）、`stable_optimized[:10]` 截断；入选家族最强成员若为定向候选，其 `[HYP-DIRECTED] hyp_xxx:` 前缀透传给变体 rationale（仅文本，不参与任何判据）。去重（`seen`）只合并同参变体，不淘汰假设，不记。
     - control：非多因子族过滤、`opt[:8]` 截断、verdict ≠ pass（overfit/insufficient）。
     - worker_pipeline：RedVerifier 前视否决、加固失败、加固后复检前视否决。
  3. `hypothesis_registry._prestage_detail` 只读核对：`_PRESTAGE_GATES` 已含 optimize/control/worker_pipeline，`_hit` 先按 `r["hyp_id"]` 命中 ⇒ 新行可被读到（测试 `test_prestage_detail_reads_new_stages`）。未改 hypothesis_registry。
  4. `config.ROLE_REASONING_EFFORT` 新增 `alpha_miner`、`combo_architect`（medium，env `REASONING_EFFORT_ALPHA_MINER/COMBO_ARCHITECT`）；`worker_pipeline._call_worker` 按 `_WORKER_ROLE_KEY` 取档，其余 Worker 走 `worker`（low）。分层原则：代码生成/研究=high，组合/挖掘=medium，摘要/路由=low。现有键核对：worker/light/search=low（摘要/路由/检索）、supervisor/challenger/compliance=high、council/ceo_review=xhigh、factor_miner 由其模块 `llm_effort()` 自管（不在本表，未动），未发现与分层明显不符的项，未调整。
- **未改**：strategy.py、hypothesis_registry.py、factor_miner.py、learn.py、graph.py、challenge.py；任何门槛常数。
- **双锚**：optimize.py / control.py / worker_pipeline.py 的 md5 已更新于 `test_knowledge.py`；config.py 不在 D-006 锚内（仍是禁区，需 guard.grant）。git 侧须提交后才绿。


## 118. D-155c（2026-11-26）— DSR 的 V 去估计噪声并按候选样本长度匹配；B1 OOS 赔率 fail-closed；B3 锁定集已测过改为跳过

**根因**：D-147 的 V 是台账各试验**观测**年化夏普的分层 MAD 方差。观测 SR = 真实 SR + 估计误差，Var(观测) = 真实离散度 + E[σᵢ²]。台账 50% 是 0.24–0.54 年短样本（years 分位 10/25/50/75/90% = 0.27/0.36/0.54/1.62/3.25），σᵢ² ≈ 1/years ⇒ V≈2.41 中约 1.95 是抽样噪声；再用同一个 V 卡 1.62/3.25 年候选，口径不匹配（短样本把 SR0 抬到 5.48）。

**证据**（线上 `evolution/trials_ledger.jsonl`，2026-11-26 拉取，只读）：按年限分组观测 V / 平均噪声：<0.6 年 4.61/3.08，0.6–2 年 1.86/0.73，≥2 年 0.42/0.31——观测方差随样本变短单调放大，与噪声项同步。

**修法**（`agent/dsr_effective.py`，N 口径不变）：
1. σᵢ² = (1 + 0.5·SRᵢ²/365.25)/yearsᵢ —— Lo(2002)/Mertens 渐近方差，与 `backtest_lib.deflated_sharpe_ratio` 同单位（日频，sr_p=SR/√365.25，T=years·365.25）；直接把年化 SR 代入 (1+0.5SR²)/T 会错 365 倍。
2. (template, tf) 层内 V_s = max(0, MAD²_s − mean_s σᵢ²)，按层样本加权 ⇒ V_true；0.5/yt 噪声地板在 denoised 下撤销（去噪后再按短样本噪声加地板等于把噪声加回去）。
3. **匹配候选样本长度**（evolve_gate 调用点 1 行）：V_eff = max(V_true + σ²_null(候选 years), 0.5)。理由：V[SR_n] 本是试验**估计**夏普的离散度，等价于"N 个与候选同长的试验"的 E[max]。不加回时回放空策略 best-of-2750（0.54 年）假阳性 14%，不合格；加回后 0%。可选 `DSR_V_MATCH=on`：V_true 改用 years ≥ 0.8×候选 且同 tf 的子集（样本 < DSR_LEDGER_MIN_SAMPLE 则回退全量）。
4. 地板 0.5（`DSR_VAR_DENOISED_FLOOR`）：= 修复前硬编码值且是 `assert_dsr_inputs_ok` 的 fail-loud 下限，不放松护栏。

**回放**（N=2750，skew=0/kurt=3）：
| 量 | legacy（D-147） | denoised（D-155c） |
|---|---|---|
| V（全量台账 57,118 行 / 11 层） | 2.4081（MAD² 2.4081，0.5/yt=0.926） | V_true=0.7236（层内平均 Lo 噪声 1.950 已扣除） |
| 候选 0.24 年：V_eff / SR0（N=2750） | 2.4081 / 5.48 | 4.890 / 7.81 |
| 候选 0.54 年 | 2.4081 / 5.48 | 2.576 / 5.67 |
| 候选 1.62 年 | 2.4081 / 5.48 | 1.341 / 4.09 |
| 候选 3.25 年 | 2.4081 / 5.48 | 1.031 / 3.59 |
| 真实 SR=1/2/3，1.62 年，通过率 | 0/0/0 | 0/0/0 |
| 真实 SR=1/2/3，3.25 年，通过率 | 0/0/0 | 0/0/0.002 |
| 历史 DSR 拒绝（14 天 264 条，全部唯一 key） | 264 拒 | 转通过 0 |
| 空策略 best-of-2750 假阳性（0.24/0.54/1.62/3.25 年） | 2.7%/0/0/0 | 0/0/0/0 |

结论：denoised 对 ≥1.62 年候选 SR0 从 5.48 降到 4.09/3.59（更贴近真实口径），对短样本反而更严（0.24 年 7.81）；历史 264 条 DSR 拒绝中无一转通过（最接近者 LINKUSDT 5m sr=4.08、1.62 年 p=0.50；years 为按 symbol×tf 台账中位重建，DSR 行原无 years 字段）——功效限制仍在（真实 SR=3 也几乎过不了），本次是**纠正测量口径**，不是降门槛。其余各门：这些候选已在 DSR 处被拒，OOS E/置换/CPCV/底线 未在同一次终审中评估，回放无从给出。

**B1**：`evolve_gate` OOS 期望门在 `oos_trades>=5` 且 `oos_payoff_ratio` 缺失时判 UNKNOWN、拒绝并打 `[OOS-E] 判定=UNKNOWN`，不再回退全样本 `payoff_ratio`。
**B3**：精确 key / 同参 / 近邻预算用尽 ⇒ `_locked_skip`：不写 rejected_at_gate、不计 template_breaker、不记台账丢弃，`state.locked_skip_count`+1，打 `[LOCKED-SKIP]`；判据本身不变。`evolve.py` 调用点需按 `evolve_gate.is_locked_skip(why)` 跳过 tested_count/拒绝统计——**evolve.py 不在本次写入范围，未改**，见交付遗留。**（2026-11-26 补：B3 已完成——`evolve.py` 在 `_final_gate` 后 `if not info and is_locked_skip(why): continue`，不计 tested_count、不进 rejected/structure_reject、不做因子扣分；其他判据未动；`test_d155c_dsr_denoise.test_b3_evolve_locked_skip_not_counted` 锁定。）**
**审计行**：`[DSR]` 行追加 `t_samples= years= V_mode=`。
**开关/回退**：`DSR_V_MODE=legacy` ⇒ D-147 逐字节行为（diag 不新增键、返回值与 `[DSR-D147]` 行不变，matched_var 原值返回）；默认 `denoised`。

### D-155 线上复查结论（2026-11-27 19:10，窗口 2026-11-26 21:02:23 起，94,707 行日志）
**(1) 线上 PASS**：Traceback 0；unknown_gate 0；终审 `[DSR] cyc=` 79 行，全部 `V_mode=denoised`；cycle 18178→18344；服务 active，PID 442948，NRestarts=11，全部为"存活超 110 分钟，主动回收进程"计划回收（10 次），非崩溃；`[LOCKED-SKIP]` 2 次、`[OOS-E]` 0 次；终审通过 0，种群 34/已验证 0。
**(2) 暂不切 `FACTOR_MINER_MODE=on`**：LLM 通道仅 3 因子、2 个过 shadow 但只过初筛，台账无 IC 字段无法与非 shadow 比较；OSS 通道 36 入池、0 验证；btc_lead_lag 正 Sharpe 仅来自 1–5 笔成交（噪声）。重评条件：shadow 因子累计 ≥20 个带 IC/OOS 字段、且至少 1 个经终审验证后再评。
**(3) 终审 0 通过根因**：
- `var_trials` 由台账 V≈0.73 变为 ≈4.0–4.3 **是设计如此，非 bug**：`evolve_gate.py:1105-1106` 调 `dsr_effective.matched_var`（`dsr_effective.py:301-328`），V_eff = max(V_true + σ²_null(候选 years), 0.5)，σ²_null = lo_noise_var(0, y) = 1/years（`:236-242`），即 D-155c 第 3 条"匹配候选样本长度"（回放空策略假阳性 14%→0%）。复算：cyc=18337 0.7309+1/0.28=4.302（日志 4.3024）；cyc=18338 0.7344+1/0.30=4.068（日志 4.0678）。比值不固定是因为加的是随 years 变化的常数项。
- 真实主因是**样本期过短**：此前 24 条终审中 19 条 years≤0.37，p 全在 0.96–1.00；短样本下 σ²_null 大，SR0≈7.3–7.5，功效不足——属测量口径正确下的"真实无效/不可判定"，不是管线 bug。
- 叠加因素：取数缺口（如 SKHYUSDT@15m 缺 87%）、regime 标签不足（大量 `[REGIME-GATE-ENTRY] 判定=LEGACY label_status=insufficient`）。
- 结论：无管线 bug，不改代码、不降门槛；下一步应补长样本数据（≥1.6 年）而非放宽 DSR。

## 119. D-156（2026-11-27）— 终审样本期过短根因诊断：A 类（标的上市时间短），无管线 bug

**背景**：D-155(3) 认定终审 0 通过主因是样本期过短（24 条中 19 条 years≤0.37）。D-156 判定其属于 A（真实无数据）/B（窗口配置截断）/C（取数/缓存 bug）哪一类。

**证据**（agent-23 诊断，只读）：
| 标的 | 缓存最早K线 | 可得历史（年） |
|---|---|---|
| SKHYUSDT | 2026-07-10 | 0.38 |
| KORUUSDT | 2026-06-22 | 0.43 |
| SKHYNIXUSDT | 2026-06-02 | 0.49 |
| SPCXUSDT | 2026-05-21 | 0.52 |
| SOXLUSDT | 2026-05-15 | 0.54 |
| SNDKUSDT | 2026-04-07 | 0.64 |
| MUUSDT | 2026-04-07 | 0.64 |
| CLUSDT | 2026-04-01 | 0.66 |
| BZUSDT | 2026-04-01 | 0.66 |
| XAGUSDT | 2026-01-07 | 0.89 |
| XAUUSDT | 2025-12-11 | 0.96 |
| HYPEUSDT | 2025-05-30 | 1.49 |
| BTCUSDT | 2021-11-26 | 5.0（达到窗口上限） |
- 窗口配置：`config.py:668` `TF_TARGET_BARS` = 5 年目标；`config.py:696-697` `TF_WINDOW_ROWS=100000`。理论可取年数远大于非 BTC 标的实际可得年数，窗口不构成截断（BTC 取满 5 年即为佐证）。
- 完整性核对：逐标的缓存行数与「上市天数 × 每天 K 线数」逐一吻合，缓存最早 K 线即标的上市首根 K 线。样例：SNDKUSDT 1h 234 天，理论 5616 行，实有 5615；SKHYUSDT 15m 140 天，理论 13440 行，实有 13423；BTCUSDT 1h 5 年 43831 行，与窗口产能一致。

**判定**：A 类成立；B（窗口配置）排除；C（取数/缓存 bug）排除。D-156(2) 的修复前提不成立。

**结论**：无管线 bug，不放宽门槛，不改代码，不部署。

**后续可选方案**（均未执行，需另行决策；涉及 `evolve_gate` / `config` 的改动需 guard.grant）：
1. 候选准入按可得年数预筛（可得年数不足以让 DSR 具备功效的标的×tf 不进终审），省算力。
2. 资源倾斜长历史标的（BTC 5 年、HYPE 1.49 年）。
3. 等待数据自然积累。

**附注**：BTCUSDT 缓存截至 11-26，比其他标的晚约一天（未处理）。

## 120. D-157（2026-11-27）— 搜索子集按可得历史年数分档（不放宽统计门槛、不碰禁区文件）

**背景**：D-156 判定终审样本期过短属 A 类（上市时间短）。短历史标的进终审基本必败，浪费终审算力。

**VPS 缓存核对（20 个授权标的，年数按 tf 分别计算；15m 封顶 2.85 年）**
| 标的 | 首根K线 | 15m 可得 | 1h 可得 |
|---|---|---|---|
| BTC/ETH/ZEC/SOL/NEAR/XRP/BNB/DOGE | 2021-11-26/27 | 2.85 | 5.00 |
| HYPEUSDT | 2025-05-30 | 1.49 | 1.50 |
| XAUUSDT | 2025-12-11 | 0.96 | 0.96 |
| XAGUSDT | 2026-01-07 | 0.89 | 0.89 |
| CLUSDT / BZUSDT | 2026-04-01 | 0.66 | 0.66 |
| SNDKUSDT / MUUSDT | 2026-04-07 | 0.64 | 0.64 |
| SOXLUSDT | 2026-05-15 | 0.54 | 0.54 |
| SPCXUSDT | 2026-05-21 | 0.52 | 0.52 |
| SKHYNIXUSDT | 2026-06-02 | 0.49 | 0.49 |
| KORUUSDT | 2026-06-22 | 0.43 | 0.43 |
| SKHYUSDT | 2026-07-10 | 0.38 | 0.38 |

**改动**
- 新增 `agent/history_weight.py`：`available_years(sym, tf)`（缓存首根→末根，按 tf 封顶，按 mtime 缓存，读失败 fail-open 并记 WARNING）；`filter_for_cycle(cycle, syms)`：主档 ≥1.6 年每轮保留，中档 1.0–1.6 年每 2 轮，影子档 <1.0 年每 4 轮；少于 MIN_SYMBOLS=6 时按年数降序补齐；保持输入顺序；只依赖 cycle 与缓存内容。
- `agent/universe.py::select_for_cycle` 轮转后接入（惰性导入，导入失败 fail-open）。
- 配置全走 env：`SEARCH_HISTORY_WEIGHT_MODE`（默认 off，off 时原样返回）、`SEARCH_HISTORY_MAIN_YEARS/SHADOW_YEARS/SHADOW_EVERY/MID_EVERY/MIN_SYMBOLS/TF`（默认 1h）。**未改 config.py。**
- 测试：新增 `tests/test_d157_history_weight.py`（7 条）；`test_red_team_full_code_adversarial` 的第一方模块白名单登记 `history_weight`；`test_universe._Sandbox` 隔离 `SEARCH_HISTORY_WEIGHT_MODE=off`。
- relax_ladder 第 3 级（:516 `_probe_universe_capacity`）口径为 `active_symbols()` 数量与缓存存在性，不经 `select_for_cycle`，不受本改动影响；第 3 级的预算 ×2 仍作用在轮转阶段，D-157 只在其后裁剪。

**验证**：本地全量 `Ran 1838 tests`，`OK (skipped=13, expected failures=1)`；check_claims 无违规。VPS 上 `test_universe` 有 4 条失败（test_18/21/22/25），部署前的 universe.py 在生产目录同样失败、在干净 git 副本中通过 ⇒ 生产 agent.env（如 `UNIVERSE_CYCLE_BUDGET=10`）导致的既有环境差异，非 D-157 回归（未处理）。

**部署**：VPS 备份 `backups/d157/`（`pre_d157.tgz`、`agent.env.pre_d157`、`test_universe.py.pre`）；md5 四个文件本地=远端；`agent.env` 追加 `SEARCH_HISTORY_WEIGHT_MODE=on`（原文件无此项）；VPS 提交 `3cf19fd`、`6a4a991`；19:46 重启。

**线上**：cycle 18350 `in=20 keep=9`，剔除 11 个 <1.0 年标的，保留 8 个 5 年标的 + HYPE。重启时 18350 已由旧进程写入 20 标的授权侧车，新进程算出 9 标的，触发 `_write_auth_sidecar` 授权集变更保护，抛 1 次 RuntimeError；节点重试后通过（侧车 fp `ed25e0430ec5→60ee87ad4c79`）。属开关切换当轮的一次性现象。

**回滚**：VPS 上把 `agent.env` 的 `SEARCH_HISTORY_WEIGHT_MODE` 改为 off（或 `cp backups/d157/agent.env.pre_d157 agent.env`）后 `sudo systemctl restart trading-agent`；代码回滚 `tar xzf backups/d157/pre_d157.tgz` 并删除 `agent/history_weight.py`。

**基线（供对比）**：D-157 前 24h 终审 years ≤0.37 占 68/84。years 分布需更长时间观察。