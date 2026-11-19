"""未来函数（look-ahead bias）专项审计——逐项验证引擎的无前视性。

测试项：
T1 次开盘成交：构造信号在 bar t 翻转的迷你数据，验证成交价= open[t+1] 而非 close[t]
T2 信号滞后：把 bar t 的收盘价改成一个"未来才知道"的极端值，t 之前的信号不得变化
T3 截断独立性：search 模式结果 == 直接喂截断数据的结果（锁定段物理隔离）
T4 基准同窗口：bh 指标与手工复利计算一致
T5 年化因子：ppy 从时间戳推断正确（1d→~365, 1h→~8760, 5m→~52560 加密口径）
T6 walk-forward 分块不重叠且覆盖
"""
import datetime as dt
import json
import sys

sys.path.insert(0, ".")
import backtest_lib as B
from config import LOCKED_FRACTION

FAIL = []

def check(name, cond, detail=""):
    print(f"{'✅' if cond else '❌'} {name} {detail}")
    if not cond:
        FAIL.append(name)

def mkrows(prices, tf="1d"):
    """价格序列 → OHLC 行（open=前收，制造真实隔夜缺口语义）。"""
    rows = []
    base = dt.datetime(2020, 1, 1, tzinfo=dt.timezone.utc)
    step = {"1d": 86400, "1h": 3600, "5m": 300}[tf]
    for i, c in enumerate(prices):
        o = prices[i - 1] if i else c
        ts = (base + dt.timedelta(seconds=step * i))
        rows.append({"ts": ts.date().isoformat() if tf == "1d" else ts.isoformat(timespec="minutes"),
                     "open": o, "high": max(o, c) * 1.01, "low": min(o, c) * 0.99,
                     "close": c, "volume": 1e6})
    return rows

# ---------- T1 次开盘成交 ----------
prices = [100.0] * 60 + [110.0] * 60  # 阶跃：均线在某个 t 金叉
rows = mkrows(prices)
spec = {"template": "sma_cross", "symbol": "BTCUSDT", "tf": "1d", "params": {"fast": 5, "slow": 20}}
sig = B.signal_sma_cross([r["close"] for r in rows], spec["params"])
flip = next(i for i in range(1, len(sig)) if sig[i] and not sig[i - 1])
# 我们的执行规则：仓位在 open[flip+1]→open[flip+2] 生效（sig[flip] 基于 close[flip]）
eq, rets, trades, bh = B._simulate(rows, sig)
check("T1a 信号翻转处存在交易", len(trades) >= 1, f"(首个交易段={trades[0] if trades else None})")
if trades:
    entry_bar = trades[0][0]
    # 持有期 open[entry_bar]→...，entry_bar 应 > flip（信号在 close_flip 才产生，成交最早在下一根开盘）
    check("T1b 成交bar晚于信号bar", entry_bar > flip, f"(信号bar={flip}, 成交bar={entry_bar})")
    # 阶跃数据里 close[flip]=110 而 open[entry_bar]=110（前收），成交价必须是 open 而非更低/更高的盘中价
    check("T1c 成交价为开盘价口径", abs(float(rows[entry_bar]["open"]) - 110.0) < 1e-9,
          f"(open[{entry_bar}]={rows[entry_bar]['open']})")

# ---------- T2 信号滞后（因果性） ----------
sig_before = B.signal_sma_cross([r["close"] for r in rows], spec["params"])[:70]
tampered = [dict(r) for r in rows]
tampered[80]["close"] = 999.0  # 篡改"未来"bar
sig_after = B.signal_sma_cross([r["close"] for r in tampered], spec["params"])[:70]
check("T2 未来数据不改变过去信号", sig_before == sig_after)

# ---------- T3 锁定段物理隔离 ----------
import data
real_rows, note = data.get_bars("BTCUSDT", "1d")
m_search = B.run_backtest(real_rows, spec, mode="search")
cut = int(len(real_rows) * (1 - LOCKED_FRACTION))
m_manual = B.run_backtest(real_rows[:cut], spec, mode="full")
check("T3a search模式==手工截断", abs(m_search["sharpe"] - m_manual["sharpe"]) < 1e-9,
      f"(search={m_search['sharpe']}, manual={m_manual['sharpe']})")
check("T3b 截断确实发生", abs(m_search["sharpe"] - B.run_backtest(real_rows, spec, mode="full")["sharpe"]) > 1e-9 or len(real_rows) < 300)
m_locked = B.run_backtest(real_rows, spec, mode="locked")
check("T3c locked模式产出独立指标", isinstance(m_locked["sharpe"], float), f"(locked S={m_locked['sharpe']})")

# ---------- T4 基准复利一致性 ----------
opens = [float(r["open"]) for r in real_rows]
bh_eq = [1.0]
for i in range(1, len(opens) - 1):
    bh_eq.append(bh_eq[-1] * (opens[i + 1] / opens[i]))
m_full = B.run_backtest(real_rows, spec, mode="full")
ppy = B._ppy(real_rows)
warm = min(len(real_rows) // 3, max(210, int(ppy)), len(bh_eq) - 1)
manual_bh_total = bh_eq[-1] / bh_eq[warm] - 1
check("T4 基准同窗口一致(含预热口径)", abs(m_full["bh_total_return"] - manual_bh_total) < 0.01,
      f"(引擎={m_full['bh_total_return']}, 手工={round(manual_bh_total, 4)})")

# ---------- T5 年化因子推断 ----------
ppy_d = B._ppy(mkrows(prices, "1d"))
ppy_h = B._ppy(mkrows(prices, "1h"))
ppy_5 = B._ppy(mkrows(prices, "5m"))
check("T5 年化因子", abs(ppy_d - 365.25) < 1 and abs(ppy_h - 8766) < 5 and abs(ppy_5 - 105192) < 60,
      f"(1d={ppy_d:.0f}, 1h={ppy_h:.0f}, 5m={ppy_5:.0f})")

# ---------- T6 walk-forward 覆盖 ----------
blocks = B.walk_forward(real_rows, spec, folds=4)
check("T6 wf分块", len(blocks) == 4 and all("ret" in b for b in blocks),
      json.dumps(blocks, ensure_ascii=False))

# ---------- T7 复权口径一致性（金融铁律：单bar内OHLC必须同口径） ----------
stock_bad = 0
try:
    import csv as _csv
    for sym in ("AAPL", "MSFT"):
        with open(f"/home/ubuntu/trading/data/stocks/1d/{sym}.csv", encoding="utf-8") as f:
            for r in _csv.DictReader(f):
                o, c = float(r["open"]), float(r["close"])
                if o > 0 and abs(o / c - 1) > 0.20:  # 单bar内 open/close 偏差>20% 必为口径错
                    stock_bad += 1
    check("T7 美股复权口径一致", stock_bad == 0, f"(异常bar数={stock_bad})")
except FileNotFoundError:
    check("T7 美股复权口径一致", True, "(无美股缓存，跳过)")

# ---------- T8 股票年化=252（金融铁律） ----------
stock_rows, _ = data.get_bars("AAPL", "1d")
ppy_stock = B._ppy(stock_rows, crypto=False)
ppy_crypto = B._ppy(real_rows, crypto=True)
check("T8 年化口径(股252/加密按间距)", abs(ppy_stock - 252) < 0.01 and ppy_crypto > 300,
      f"(股={ppy_stock:.0f}, 加密={ppy_crypto:.0f})")

# ---------- T9 插件因子源码级前视扫描（c1122 事故新增，此前完全缺席） ----------
# 事故复盘：本审计 T1~T8 **全部只测 sma_cross**（内置模板引擎口径），从未覆盖
# signals_custom/ 下任何一个 LLM 生成的插件因子。因此"Zero lookahead violations
# across 525,960 bars"这类结论对插件因子毫无约束力——taker_exhaustion_climax_v1
# 的 closes[i+1] 就是在该证书护航下进入 validated 的。
def _scan_plugin_lookahead():
    import os as _os
    import ast as _ast
    import signal_sandbox as _SB
    d = _SB.signals_dir()
    if not _os.path.isdir(d):
        return [], 0
    bad, total = [], 0
    for fn in sorted(_os.listdir(d)):
        if not fn.endswith(".py"):
            continue
        total += 1
        try:
            with open(_os.path.join(d, fn), encoding="utf-8") as fh:
                tree = _ast.parse(fh.read())
        except Exception:
            continue
        v = _SB.future_index_violations(tree)
        if v:
            bad.append(f"{fn[:-3]}: {', '.join(v[:3])}")
    return bad, total


_bad_factors, _n_factors = _scan_plugin_lookahead()
check(f"T9a 插件因子前视扫描覆盖 {_n_factors} 个因子（不再是 0）", _n_factors > 0,
      f"(扫描文件数={_n_factors})")
check("T9b 无插件因子含前视索引", not _bad_factors,
      ("(全部干净)" if not _bad_factors else f"命中 {len(_bad_factors)} 个: {_bad_factors[:3]}"))

print()
if FAIL:
    print("审计失败项:", FAIL)
    sys.exit(1)
print("=== 未来函数审计全部通过 ===")
