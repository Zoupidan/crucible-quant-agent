# AGENTS.md — 工程与协作纪律（v5.1）

> 宪法唯一权威：[`trading/DECISIONS.md`](file:///d:/Box/HK-交易Agent交接/trading/DECISIONS.md) ｜ 代码地图：[`CODEMAP.md`](file:///d:/Box/HK-交易Agent交接/CODEMAP.md)
> 审计与变更台账：[`docs/claims_ledger.md`](file:///d:/Box/HK-交易Agent交接/docs/claims_ledger.md) · [`docs/bug_fix_log.md`](file:///d:/Box/HK-交易Agent交接/docs/bug_fix_log.md)

---

## 0. 运行边界与真机查法

| 项 | 现状与硬边界 |
|---|---|
| **唯一运行态** | JP-Osaka VPS（`66.245.221.184:49222`），代码路径 `/home/ubuntu/trading`，服务 `trading-agent.service`（systemd）。旧香港云 `101.32.184.127` 与本地 WSL 均已下线注销。 |
| **本地仓库** | `D:\Box\HK-交易Agent交接` = 开发/测试镜像与 GitHub 同步源；`main` 为干净无历史泄漏的私有仓库主干。 |
| **两项不可逾越底线** | ① **纯研究引擎**——不托管资金、不直连交易所下单；② **21 个禁区文件**对线上 `self_improve` 绝对只读。 |
| **运行态现查原则** | 禁止凭记忆或旧文档写死 `cycle` / `validated_count` / `population` / 服务状态；静态推论一律标明「待验证」。 |

```bash
# 查看 VPS 服务、当前 HEAD、cycle 与 validated_count（不改线上状态）
ssh -i "<key.pem>" -p 49222 ubuntu@66.245.221.184 \
  "systemctl status trading-agent --no-pager; cd ~/trading && git log --oneline -1 && python3 -c \"import json;s=json.load(open('state/state.json'));print(s['cycle'],s['validated_count'],len(s.get('summaries') or []))\""

# 查看实时生效环境变量（禁止用 import config 推断 env 值）
ssh -i "<key.pem>" -p 49222 ubuntu@66.245.221.184 \
  "systemctl show trading-agent -p Environment --no-pager"
```

---

## 1. 工作闭环与四关核验

1. **全权代理授权（2026-09-28 起）**：验收方已授权工程决策、修复、重构、测试与部署均**先做后报**；但**动禁区必须走 `guard.grant()`**、**严禁明文入库凭据**、**先备份再改大面**。
2. **先查 `CODEMAP.md` 再动手**：新增任何模块/脚本前，先检视 [`CODEMAP.md`](file:///d:/Box/HK-交易Agent交接/CODEMAP.md) 与 `trading/agent/` 既有实现；能扩展已有模块解决的，绝不重复造轮子（避免出现多真源）。
3. **标准实施闭环**：
   - 先读码/查真机，锁定现象、根因与消费方；
   - 实施修改（遵循纯标准库、fail-closed 与显式降级原则）；
   - 按改动面分层验证：小改动/单模块/独立新功能只跑定向单测 + `py_compile` + 密钥扫描，不再无差别跑全量；仅在动禁区/核心门禁或跨模块大改时跑全量测试；
   - 重要结论追加入 `docs/claims_ledger.md`（**结论审计轨迹**，只增不改 + SHA1 哈希链）并跑 `py -3.11 scripts/check_claims.py`（须退出码 0）；重要修复记录进 `docs/bug_fix_log.md`（含回滚点与风险）。

> **`事实` 类结论必须通过以下四关**（`check_claims.py` 负责校验字段完整性与锚点指纹，不替代人工判断）：
>
> | 关 | 核心核验问题 |
> |---|---|
> | ① **消费方** | 声称「影响面为 X」前，是否 grep 确认了谁真正读取它？ |
> | ② **普查** | 声称「唯一/首次/全部」前，是否做过全仓普查而非单点外推？ |
> | ③ **数据有效性** | 数据为空或异常时，是否确认生产者已运行且探针未污染目标？ |
> | ④ **测试即规格** | 引用测试断言当契约时，被测键名、参数与签名是否与真实代码一致？ |

---

## 2. 禁区（21 文件）与 D-006 双锚

`config.FORBIDDEN_FILES`（共 21 个文件）是**线上自进化层 (`self_improve`) 的自治边界**，防止无人值守改码破坏门禁或信任根：

- **执行面/LLM 信任根**：`ocexec.py`、`ocserver.py`、`llm.py`
- **配置与种群/演化核心**：`config.py`、`population.py`、`nodes/evolve.py`、`evolve_gate.py`、`evolve_pop.py`、`evolve_review.py`、`evolve_inplace.py`、`backtest_lib.py`、`worker_pipeline.py`
- **治理/报告/评估仪器**：`council.py`、`daily_report.py`、`deliver.py`、`ceo_controls.py`、`instrument_registry.py`、`canary.py`、`audit_lookahead.py`、`positive_control.py`、`independent_eval.py`

**人工合法修改禁区的三步纪律**：
1. **建回滚点**：修改前先打 git tag / 备份原文件。
2. **双锚同步**（`D-006` 覆盖的 13 个核心文件，见 [`trading/tests/test_knowledge.py`](file:///d:/Box/HK-交易Agent交接/trading/tests/test_knowledge.py)）：改动后必须**同时**更新 `expected_hashes`（文件盘上 MD5）与 `expected_paths` 对应的 Git 提交（只改一处或未提交都会红）。
3. **上线授信**：部署到 VPS 后执行授权（授权绑定修改后 MD5，默认 24h 有效，须在「部署之后、提交/重启之前」执行）：
   ```bash
   cd /home/ubuntu/trading && python3 -c "import sys;sys.path.insert(0,'agent');import guard;guard.grant(['<file.py>'],'operator','<理由>','<D-xxx>')"
   ```

---

## 3. 核心工程铁律（v5.1）

1. **纯标准库 & 零密钥**：`trading/agent/` 禁止引入任何第三方依赖；任何凭据/私钥（`agent.env*`、`*.pem`）严禁入库（`tests/test_no_tracked_secrets.py` + `scripts/secret_scan.py` 强制）。
2. **观测与窗口单一真源**：
   - 样本窗口只用 `config.window_rows(tf)`（`5m=105,120`，`15m/1h/4h/1d=100,000`）；短样本显式披露、不静音假绿。
   - 运行统计/成本/治理观测口径统一委托 [`trading/agent/stats.py`](file:///d:/Box/HK-交易Agent交接/trading/agent/stats.py)（`tests/test_stats_contract.py` 强制）。
3. **数据、成本与防过拟合不变量**：
   - 标的池由 `universe.py` 管理；周期 `CRYPTO_TFS = ["5m", "15m", "1h", "4h"]`；Binance USDT-M 永续单一主源。
   - 成交取 `t+1` 开盘价；常规回测扣 **1.6 bps/边** + 分周期滑点 `SLIPPAGE_BPS_BY_TF`；高频候选必须过 `backtest_lib.cost_sensitivity`；锁定集末 15%（`backtest_lib.py:35`）物理隔离，搜索阶段永不可见。
   - 终审与底线：D-138 周频次基线 **≥ 52 笔/年**，并执行 `objective_floor.py`（F1 盈亏比 ≥ 1.50 / F2 年换手 ≥ 52 / F3 周内持仓 ≤ 7 天）+ DSR / 置换 / WF / CPCV。
4. **LLM 调用、推理档与降级可见性**：
   - 推理强度按 `config.ROLE_REASONING_EFFORT` 配置；`mimo`/旗舰模型 **3000 token 预算地板**不可拆；重试先降 `reasoning_effort=low`、不盲目拉大预算导致超时；KV 缓存前缀保持稳定静态。
   - 禁止静默吞错返空（`except: pass` / 伪造通过）；`extract_json` 严禁返回对象碎片；降级必须写明来源与 `fail_reason` 并 `log.warning`。
5. **写入边界与换行符**：
   - `state/state.json` 仅由主进程原子写；外部任务指令统一走 `strategies/user_tasks.json`（读完即删）。
   - `trading/**` 与文档严格使用 **LF（`\n`）**；在 Windows 下禁止使用 PowerShell `Add-Content` / `Set-Content` 写代码或长文档（会写入 CRLF）。

---

## 4. 测试、部署与仓库规范

- **本地测试（分层执行，必须在 `trading/` 目录内执行）**：
  - **常规小改/单模块/独立新功能**（只跑定向单测 + `py_compile` + `secret_scan.py`，不无差别跑全量）：
    ```bash
    cd trading && py -3.11 -m unittest tests/test_<target>.py -q
    ```
  - **仅当改动禁区/核心门禁/跨模块公共契约时**跑全量兜底：
    ```bash
    cd trading && py -3.11 -m unittest discover -s tests -q
    ```
- **跨端同步（Windows → VPS）**：VPS 使用独立 git 基线 `/home/ubuntu/trading`，**禁止**使用已废除的 `sync_pull_prod.py`，也不要把含敏感历史的分支推到公共远端。文件分发用 `scp` 时**必须按目标目录分别拷贝**（`scp` 传多文件参数会把父路径拍平，加 `-r` 也救不了），落地后逐文件对比 SHA1。
- **标准上线顺序**：双端 `py_compile` → 测试通过 → 部署到 VPS → 若改禁区则 `guard.grant()` → 提交 → 重启服务（如需）。
- **GitHub 私有仓库**：远端 `origin` 指向 `Zoupidan/crucible-quant-agent`（private），仅推送清洗后的干净 `main` 分支，不包含历史凭据对象或本地离线归档。

---

## 5. 当前状态与待跟进项

| # | 项 | 当前状态 |
|---|---|---|
| 1 | **VPS 主循环状态** | 运行中：2026-11-26 实测 `trading-agent` / `trading-tg-ceo` / `trading-alt-data.timer` 三服务 active，09:22 实测 cycle 18084、validated 0、无 Traceback。已合入至 D-153（本地 `c3c9d1f`，VPS `7106d8f`）；D-152 本地 `ef915c3`，VPS `a16a728`；D-151 本地 `d38164a`，VPS `623c895`（D-151 去重后假设台账 archived 14 / proposed 5 / testing 2）；D-150 本地 `2120480`/`46ee8b8`，VPS `0538684`；D-149a `727f473`；D-149b 本地 `9c0a4ec`+`21cb18c`，VPS `f061fe6`。 |
| 1b | **D-149 写因子通道与簇级证据** | `self_improve` 新增 `probe_cli()` 与沙箱 `write_signal`；`pooled_evidence.py` 作为 DSR/置换之外的额外晋升路径接入 `_final_gate`（日志 `[POOLED-D149]`）。06:32 起每轮 2 条定向假设 spec，09:22 假设台账 archived 14 / proposed 6 / falsified 2 / testing 2。未闭合：`opencode_go` 下其他节点仍先试 CLI；沙箱内建函数少；高相关簇等权合并功效近 0；canary/positive_control 新路径未逐条断言；重跑成员耗算力。 |
| 2 | **`validated_count = 0` 与 D-147 观察** | validated=0；D-147 修正 DSR 口径（N=2500/簇 1246、V=2.537、SR0=5.59，旧口径 SR0=7.04），SR<3 仍过不了 DSR（功效限制）；deliver 逐笔一致、假设↔因子绑定、组合 OOS 收益已接入。待观察线上 30–50 轮 `[DSR-D147]` 行、假设状态流转与 validated 是否离开 0（见 `docs/HANDOFF_D148_20261126.md`）。 |
| 2b | **D-148 测试外发事故** | 测试上下文中 `notify` 外发恒为 0（含 `high=True`）；relax_ladder 仍处 level 5/6 终态标记（`was_terminal` 防重复通知）；D-150 已撤销董事会 `LADDER_5` 批准（`board_request.revoke`，线上 `is_approved(LADDER_5)=False`），关闭 p99 快照 DSR 旁路；是否 unlock 阶梯待线上数据。 |
| 3 | **LLM 缓存与 Super-agent CEO–Worker 闭环** | KV 前缀缓存优化、短摘要短路、`self_improve` 跨轮历史上下文、Router 准入分流与 `ticket_store` 重试封顶已落地并离线全绿，待线上实跑观测节省比例。 |
| 4 | **压力费差值（Q010 未闭合）** | `cost_sensitivity` `fee_mult=2.5`（4 bps）与真实 taker（5 bps）差 1 bps/边；属禁区常数，改动需独立评估基线迁移。 |
| 5 | **本地旧历史凭据处置** | 本机旧分支历史曾含过期 `.pem` / `agent.env` 记录（已随 `main` orphan 分支从 GitHub 彻底剥离）；仍建议定期核查线上与三方 API Key 轮换状态。 |

最后更新：2026-11-26（D-153）
