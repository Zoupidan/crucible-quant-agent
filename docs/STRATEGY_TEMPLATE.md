# BNK 策略包格式规范（v2.0.21）

> **HK 生产端使用约定（D-008 配套，监管人 2026-08-19）**：
> 1. 本文档是**交付物契约**，只管「验证出线」后的打包样式，**不是筛选条件、不是进化机制**——
>    它约束不了也不应约束研究/进化过程（模板竞争、养蛊、参数演化、TP/SL 从竞争长出都不变）。
> 2. 产出时机：策略通过完整验证链（OOS + 锁定集 + supervisor 终审）**晋升后**才按此打包；
>    `source` 填 `imported`；`research_key` 填 HK audit 唯一键 `{template}@{symbol}@{tf}:{params}`
>    （与 `evolution/audit.json`、`population.json` 的 `key` 一致，保证可回溯到研究链）。
> 3. 「不要妨碍后续进化」= 格式对未知字段全容忍（下方 §4 `extra="ignore"`）——
>    未来新增字段/能力直接加，无需改 BNK 引擎，也无需本文件批准。
> 4. 交付包存放：本地 `策略产出/` 下按 `{id}/v1/{manifest.json,entry.py}` 组织；目录名 = 策略 id。
>
> 以下为 BNK 侧原文契约（一字未改）。

> 面向「HK 交易研究 Agent（生产端）」与任何策略作者的接入文档。
> BNK 的引擎是**文件夹式插件地基**：策略做成一个文件夹丢进 `backend/strategies/`，服务端启动/热重扫（按钮「重新扫描」或 `POST /api/strategies/reload`）即自动发现、坏包跳过（WARNING 不阻断）、UI 自动出现可选。
> **格式不限定死**：`manifest.json` 与 `StrategyDecision` 均容忍未知字段（`extra="ignore"`，见 §4）。未来你那边新增字段、新增能力，直接加，不需要改 BNK 引擎——引擎只按需取字段、不校验全量 schema。

---

## 1. 目录结构（两处必选文件）

```text
backend/strategies/
  {id}/                    # 目录名 = 策略 id（小写下划线，如 bb_breakout）
    v1/                    # 版本号固定 v{n}（v1/v2/...，切换版本=回滚）
      manifest.json        # 必选：策略自描述（UI/引擎/校验的唯一事实源）
      entry.py             # 必选：策略逻辑（BaseStrategyEntry 子类）
```

- id 规范：`{template}_{symbol}_{tf}` 风格亦可（HK 导入命名建议），引擎无限制，只要求合法目录名。
- 一次可放多版本目录；`version` 以目录名 `v{n}` 为准。

---

## 2. manifest.json — 字段说明

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `id` | string | ✅ | 策略 id（与目录名一致） |
| `version` | string | ✅ | 固定 `"v1"` 等（目录名 `v{n}` 为准） |
| `name` | string | ✅ | 中文展示名 |
| `description` | string | 建议 | 一句话逻辑说明（UI 卡片展示） |
| `author` | string | 可选 | `"BNK"` / 研究方标识 |
| `source` | string | 建议 | `native`（手写/Pine 翻译）\| `imported`（HK 研究导入） |
| `research_key` | string | imported 必填 | HK audit 唯一键 `{template}@{symbol}@{tf}:{params}`（关联 evolution/audit.json） |
| `order_type` | string | ✅ | 策略声明的下单类型：`"market"` \| `"limit"`（市价允许，引擎做价格保护） |
| `timeframes` | string[] | ✅ | 策略运行的周期 **列表**（如 `["15m"]`、`["1h","4h"]`）；引擎**严格按此列表**逐周期取 K 线，不跨周期 fallback |
| `risk` | object | 建议 | 风控证据区：`max_drawdown_pct`（关键，驱动账户回撤熔断阈值）、`note` 说明 |
| `backtest` | object | 可选 | 回测指标块（全部可选）：`symbol`/`timeframe`/`validation_round`/`win_rate`/`profit_factor`/`trades_per_year`/`avg_hold_days`/`oos_sharpe`/`oos_return_pct`/`max_drawdown_pct`/`permutation_p`/`cost_stress_negative` |
| `param_schema` | object | ✅ | 参数声明（**字典**形式，见下），驱动 UI 动态渲染与保存校验，禁止硬编码表单 |
| `default_params` | object | ✅ | 参数默认值（= 推荐参数；策略页分隔线下展示，重置按钮退回此值） |

### param_schema 元素格式

```json
"param_schema": {
  "<参数键>": {
    "type": "integer" | "number" | "boolean",
    "default": <与 type 一致>,
    "title": "中文参数名",
    "scope": "editable" | "fixed"    // editable=可调（保存按策略生效）；fixed=只读展示
  }
}
```

- `default_params` 必须与 `param_schema.default` 一致；引擎运行时按 `default_params` 合并用户在 UI 的覆盖值后传入 `entry.py`。
- **不在参数字典里的键不会被 UI 渲染、不会被校验**——若你希望某参数可调，必须写进 `param_schema`。

### 完整可复制范本（ema_cross，与线上运行一致）

```json
{
  "id": "ema_cross",
  "version": "v1",
  "name": "EMA 双均线交叉",
  "description": "快线（18）上穿慢线（69）金叉做多、下穿死叉做空；止盈 = 开仓价 ±0.98%，止损 1.5%。（ETHUSDT 15m）",
  "author": "BNK Quantitative",
  "source": "native",
  "research_key": "",
  "order_type": "market",
  "timeframes": ["15m"],
  "risk": {
    "max_drawdown_pct": 0.218,
    "note": "回测最大回撤 21.8%（验证轮次 c100，ETHUSDT 15m）"
  },
  "backtest": {
    "symbol": "ETHUSDT",
    "timeframe": "15m",
    "validation_round": "c100",
    "win_rate": 0.605,
    "profit_factor": 1.55,
    "trades_per_year": 788,
    "avg_hold_days": 0.5,
    "oos_sharpe": 5.12,
    "oos_return_pct": 1845.0,
    "max_drawdown_pct": 0.218,
    "permutation_p": 0.0,
    "cost_stress_negative": false
  },
  "param_schema": {
    "fast_len": {"type": "integer", "default": 18, "title": "快线周期", "scope": "editable"},
    "slow_len": {"type": "integer", "default": 69, "title": "慢线周期", "scope": "editable"},
    "tp_pct": {"type": "number", "default": 0.0098, "title": "止盈比例（0.98%）", "scope": "editable"},
    "sl_pct": {"type": "number", "default": 0.015, "title": "止损比例（1.5%）", "scope": "editable"}
  },
  "default_params": {
    "fast_len": 18,
    "slow_len": 69,
    "tp_pct": 0.0098,
    "sl_pct": 0.015
  }
}
```

---

## 3. entry.py — 策略逻辑契约

```python
from typing import Any
from backend.strategies._contract import BaseStrategyEntry, StrategyDecision

class StrategyEntry(BaseStrategyEntry):
    def compute(
        self,
        klines_dict: dict[str, list[dict[str, Any]]],
        current_market_price: float,
        params: dict[str, Any]
    ) -> StrategyDecision:
        ...
```

- **入口**：类名必须是 `StrategyEntry`（或任意 `BaseStrategyEntry` 子类，注册器自动发现）。
- **`compute` 必实现**；**`evaluate_exit` 可选**（策略级退出钩子，见 §3.1）。
- `klines_dict`：键 = `manifest.timeframes` 里的周期，值 = OHLCV dict 列表 `{"ts","open","high","low","close","volume"}`。**引擎已做收盘确认**（丢弃未收盘最后一根 bar），你拿到的都是已收盘 K 线，请按"收盘判定"写逻辑。
- `params`：`default_params` ∪ 用户覆盖值，已在引擎外合并。读取用 `int(params.get("key", default))` / `float(...)`。
- **返回 `StrategyDecision`**，字段全部可选（白名单耐受未知字段）：

| 字段 | 类型 | 说明 |
|---|---|---|
| `action` | `"LONG"` / `"SHORT"` / `"HOLD"` | 唯一会触发开仓的两个值 |
| `confidence` | float | 置信度（供日志/复盘） |
| `entry_price` | float | 建议入场价（限价单用） |
| `sl_pct` / `tp_pct` | float \| None | 止损/止盈比例（如 0.015 = 1.5%）；`tp_pct=None` 表示无传统止盈（趋势策略用退出钩子） |
| `sl_price` / `tp_price` | float \| None | 绝对价（可选，与 pct 二选一或都用） |
| `order_type` | `"market"` \| `"limit"` \| None | 覆盖 manifest 的下单类型（一般不用） |
| `detail` | string | 触发原因（进日志与复盘快照，务必写清楚，如 "EMA Golden Cross: Fast(...) crossed above Slow(...)"） |

### 3.1 可选：策略级退出钩子 evaluate_exit

```python
def evaluate_exit(self, position, current_price, klines_dict, hold_seconds, params) -> tuple[bool, str]:
    # 返回 (是否平仓, 平仓原因)；False,"" 表示不退出
    # position: 当前持仓 dict（含 direction/quantity/entry_price/sl/tp/opened_at 等）
```

引擎每 30s 轮询所有持仓调用它；返回 True 时走统一平仓（市价+结算+清保护单）。适合时间止损、趋势反转离场等策略级逻辑（ema_v52 即用此做 48h 时间止损 + EMA 反转）。

### 完整可复制范本（ema_cross，与线上运行一致）

```python
"""策略入口示例：EMA 双均线交叉（引擎会自动发现本文件）。"""
from typing import Any
from backend.strategies._contract import BaseStrategyEntry, StrategyDecision
from backend.technical_indicators import calculate_ema


class StrategyEntry(BaseStrategyEntry):
    def compute(self, klines_dict, current_market_price, params) -> StrategyDecision:
        bars = klines_dict.get("15m", [])          # 该周期已收盘 K 线
        if not bars:
            return StrategyDecision(action="HOLD", detail="Missing 15m klines")

        fast_len = int(params.get("fast_len", 18))
        slow_len = int(params.get("slow_len", 69))
        tp_pct = float(params.get("tp_pct", 0.0098))
        sl_pct = float(params.get("sl_pct", 0.015))

        if len(bars) < slow_len + 5:
            return StrategyDecision(action="HOLD", detail="Insufficient bars")

        closes = [b["close"] for b in bars]
        ema_fast = calculate_ema(closes, fast_len)
        ema_slow = calculate_ema(closes, slow_len)
        if not ema_fast or not ema_slow:
            return StrategyDecision(action="HOLD", detail="EMA calc error")

        cur_p = current_market_price if current_market_price > 0 else closes[-1]

        # 金叉：Fast 上穿 Slow（收盘确认后由引擎喂入，信号稳定）
        if ema_fast[-2] <= ema_slow[-2] and ema_fast[-1] > ema_slow[-1]:
            return StrategyDecision(
                action="LONG", confidence=0.86, entry_price=round(cur_p, 2),
                sl_pct=sl_pct, tp_pct=tp_pct, order_type="market",
                detail=f"EMA Golden Cross: Fast({ema_fast[-1]:.2f}) crossed above Slow({ema_slow[-1]:.2f})"
            )
        # 死叉：Fast 下穿 Slow → SHORT
        if ema_fast[-2] >= ema_slow[-2] and ema_fast[-1] < ema_slow[-1]:
            return StrategyDecision(
                action="SHORT", confidence=0.86, entry_price=round(cur_p, 2),
                sl_pct=sl_pct, tp_pct=tp_pct, order_type="market",
                detail=f"EMA Death Cross: Fast({ema_fast[-1]:.2f}) crossed below Slow({ema_slow[-1]:.2f})"
            )
        return StrategyDecision(action="HOLD", detail="No cross event")
```

参考第二个实现：`bb_breakout`（布林带突破，5m）——取值自 `backend/strategies/bb_breakout/v1/entry.py`，条件为 `close` 上穿/下破布林上下轨。

---

## 4. 引擎侧约束（写策略必须遵守，违规不影响加载但不会按预期跑）

1. **纯计算、只读**：`compute` 里禁止调交易所、禁止写 settings/数据库、禁止发网络请求——你只根据 `klines_dict`/`current_market_price`/`params` 算决策。所有副作用由引擎统一做。
2. **零 LLM / 零 AI 决策**：策略逻辑不允许任何 AI/LLM 调用（决策链路零 LLM 是红线）。
3. **零 SMC/评分引擎**：不允许任何 `smc/rule_score/price_structure` 字段或模型。
4. **下单大小不由策略决定**：仓位占比（`position_margin_pct`）、杠杆、总敞口、回撤熔断全是**站点级/风控页**配置；策略只输出方向与比例（sl/tp），不输出数量。
5. **`order_type` 只声明不撮合**：市价单引擎负责价格保护（滑点上限+穿价兜底）；TP/SL 保护单（S24）与开仓类型无关，引擎统一以条件单处理。
6. **异常隔离**：`compute` 抛异常 → 记录 WARNING、跳过本 tick，不会拖垮引擎；但**请自己先判好数据完整性**（缺 K 线/长度不足返回 HOLD + detail），不要靠抛异常表达"无信号"。
7. **信号纪律**：交叉/突破类信号遵循"收盘确认"（引擎已喂收盘 K 线）；返回 `HOLD` 永远比乱开仓安全。

---

## 5. 与 HK 研究产物的衔接（生产端如何交付）

- **推荐交付物**：把"验证出线"的策略按本范本写出 `manifest.json + entry.py`，作为一整个 `strategies/{id}/v1/` 文件夹交付（压缩包或放进仓库对应目录）。
- **`source`**：`imported`；**`research_key`**：填 HK `evolution/audit.json` 的 `key`（`{template}@{symbol}@{tf}:{params}`），保证可回溯到研究链。
- **导入不自动上线**：BNK 导入后只出现在策略列表（UI「策略」页可选），不会擅自切走当前激活策略；切过去由用户操作。
- **多周期/多品种**：一个策略包内 `timeframes` 可列多个周期；若要同模板跑多个品种，建议按 `_imported_{template}_{symbol}_{tf}/` 拆成独立包（HK 规范见 `D:\Box\HK-交易Agent交接\docs\OUTPUT_SCHEMA.md`，`strategies/c0XX.json` 每元素=一个候选）。
- **容忍新字段**：引擎对 manifest 与 decision 一律 `extra="ignore"` ——HK 侧若带来新字段（如 `atr_sl_multiplier`、`trading_hours`、`regime_filter`），直接写；只要引擎需要的键（`timeframes`/`order_type`/`param_schema` 等）在，其余照单全收。引擎不需要的字段你也想被处理？那就需要 BNK 侧加逻辑——届时把新字段语义说明带上，我们来接线。

---

## 6. 快速验收（丢包前自查清单）

- [ ] 目录 `<id>/v{n}/`，含 `manifest.json` + `entry.py`
- [ ] `manifest.json` 里 `id` 与目录名一致；`timeframes` 与 `order_type` 已填；`param_schema.default` 与 `default_params` 一致
- [ ] `entry.py` 类名 `StrategyEntry`，`compute` 签名一致，所有分支都返回 `StrategyDecision`
- [ ] 用 `PyCharm/终端` 在仓库根跑一遍注册器自查：`py -c "from backend.strategies._registry import discover_strategies; print(discover_strategies().keys())"`（Windows 用 `py`；若打不开可跳过，部署后日志页会显示 `Loaded strategy <id>/v1`）
- [ ] 后台（或前端「日志」页）确认出现 `Loaded strategy <新id>`，UI 策略页出现该卡片
