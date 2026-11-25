"""D-008 出线策略交付格式：验证出线(晋升)的策略打包为 BNK 策略包。

契约：docs/STRATEGY_TEMPLATE.md（交付物格式，不是筛选条件、不是进化机制）。
- 只对 status=="validated" 的策略产出 `{id}/v1/{manifest.json, entry.py}`；
- id = `{template}_{symbol}_{tf}_p{params指纹}`（{template}_{symbol}_{tf} 命名风格
  + 参数指纹保证同家族不同参数的已验证变体不互相覆盖）；
- source="imported"；research_key = population.key_of(spec)（与 evolution/audit.json、
  population.json 的 key 同口径，保证可回溯到研究链）；
- 本模块不制造策略证据、不向因子喂分（D-005 纪律：证据只准来自样本外）——
  只把已验证策略的 OOS 指标原样抄进 manifest，纯打包输出。
"""
import logging
import os
from pathlib import Path
from string import Template

from config import D_DELIVER, D_STATE, FROZEN_TEMPLATES, VALIDATE_RULE
import params as P
import population
from state import read_json, write_json_atomic

log = logging.getLogger(__name__)

_MULTIFACTOR_DELIVERY_TEMPLATES = ("factor_combo", "factor_rank", "factor_consensus")


def _is_deliverable_template(tpl) -> bool:
    return tpl in _SIG_SOURCES or tpl in _MULTIFACTOR_DELIVERY_TEMPLATES


TEMPLATE_NAMES = {
    "sma_cross": "SMA 双均线交叉",
    "ema_cross": "EMA 双均线交叉",
    "rsi_reversion": "RSI 超卖反转",
    "bollinger_breakout": "布林带突破",
    "momentum": "动量突破",
    "liquidity_grab": "流动性扫荡反转",
    "orderflow_imbalance": "订单流失衡",
    "iceberg_detection": "冰山单吸收检测",
    "factor_combo": "多因子加权合成",
    "factor_rank": "多因子截面/时序秩合成",
    "factor_consensus": "多因子共振门控",
}

PARAM_TITLES = {
    "fast": "快线周期", "slow": "慢线周期", "tp": "止盈比例", "sl": "止损比例",
    "trail": "移动止损比例",
    "period": "RSI 周期", "oversold": "超卖阈值", "exit_level": "退出阈值",
    "n": "布林周期", "k": "布林带宽", "lookback": "回看周期", "threshold": "动量阈值",
}

# entry.py 公共指标辅助函数（与 backtest_lib 同逻辑的纯 Python 内嵌实现，
# 保证交付物零外部依赖、可在 BNK 引擎侧独立运行）
_HELPERS = '''\
def _sma(xs, n):
    out, s = [], 0.0
    for i, x in enumerate(xs):
        s += x
        if i >= n:
            s -= xs[i - n]
        out.append(s / n if i >= n - 1 else None)
    return out


def _ema(xs, n):
    k = 2.0 / (n + 1)
    out, e = [], None
    for x in xs:
        e = x if e is None else x * k + e * (1 - k)
        out.append(e)
    return out


def _rsi(xs, n):
    # D-109：本函数原先用**单根** delta 播种、第 2 根起出值，而 backtest_lib.rsi
    # 用首 n 根 delta 的均值播种、第 n 根起出值 ⇒ 两者在实测的每个 n≥3 上都不等
    # （400 根合成 bar、seed 1/7/42：n=3 约 45%、n=5 约 64%、n=14 386/386 全不等、
    #   n=21 379/379 全不等；n=2 两式退化重合）。
    # 后果：交付件会在研究侧从未评估过的 bar 上开仓（实测信号分叉 16~27/400）。
    # 现逐行转写 backtest_lib.rsi（含 inv_n 乘法顺序，保证逐位相等）。
    l_x = len(xs)
    out = [None] * l_x
    if l_x <= n or n <= 0:
        return out
    ag, al = 0.0, 0.0
    for i in range(1, n + 1):
        d = xs[i] - xs[i - 1]
        if d > 0:
            ag += d
        else:
            al -= d
    ag /= n
    al /= n
    out[n] = 100.0 - (100.0 / (1.0 + ag / max(al, 1e-12)))
    inv_n = 1.0 / n
    n1 = n - 1
    for i in range(n + 1, l_x):
        d = xs[i] - xs[i - 1]
        if d > 0:
            ag = (ag * n1 + d) * inv_n
            al = (al * n1) * inv_n
        else:
            ag = (ag * n1) * inv_n
            al = (al * n1 - d) * inv_n
        out[i] = 100.0 - (100.0 / (1.0 + ag / max(al, 1e-12)))
    return out


def _stdev(xs, n):
    out = [None] * len(xs)
    for i in range(n - 1, len(xs)):
        m = sum(xs[i - n + 1:i + 1]) / n
        out[i] = (sum((x - m) ** 2 for x in xs[i - n + 1:i + 1]) / n) ** 0.5
    return out


def _roc(xs, n):
    return [xs[i] / xs[i - n] - 1 if i >= n else None for i in range(len(xs))]

'''

# 各模板的持仓状态函数（0=空仓 1=做多 -1=空头状态），与 backtest_lib.SIGNALS 同语义：
# 状态由 0→1 触发入场，状态回到 0 触发离场；-1 为空头状态（对多头交付即离场）。
# 需要真实 OHLCV（high/low/volume）的模板走 5 参 _sig 签名，
# 与 backtest_lib._OHLCV_TEMPLATES 的 (closes, highs, lows, vols, params) 约定一致。
_OHLCV_DELIVERY_TEMPLATES = ("liquidity_grab", "iceberg_detection")

_SIG_SOURCES = {
    "sma_cross": '''    def _sig(self, closes, params):
        fast, slow = int(params["fast"]), int(params["slow"])
        f, s = _sma(closes, fast), _sma(closes, slow)
        return [1 if f[i] is not None and s[i] is not None and f[i] > s[i] else 0
                for i in range(len(closes))]

''',
    "ema_cross": '''    def _sig(self, closes, params):
        fast, slow = int(params["fast"]), int(params["slow"])
        f, s = _ema(closes, fast), _ema(closes, slow)
        return [1 if f[i] is not None and s[i] is not None and f[i] > s[i] else 0
                for i in range(len(closes))]

''',
    "rsi_reversion": '''    def _sig(self, closes, params):
        r = _rsi(closes, int(params["period"]))
        out, pos = [0] * len(closes), 0
        for i in range(len(closes)):
            if r[i] is not None:
                if r[i] < float(params["oversold"]):
                    pos = 1
                elif r[i] > float(params["exit_level"]):
                    pos = 0
            out[i] = pos
        return out

''',
    "bollinger_breakout": '''    def _sig(self, closes, params):
        n, k = int(params["n"]), float(params["k"])
        mid, sd = _sma(closes, n), _stdev(closes, n)
        out, pos = [0] * len(closes), 0
        for i in range(len(closes)):
            if mid[i] is not None and sd[i] is not None:
                if closes[i] > mid[i] + k * sd[i]:
                    pos = 1
                elif closes[i] < mid[i]:
                    pos = 0
            out[i] = pos
        return out

''',
    "momentum": '''    def _sig(self, closes, params):
        m = _roc(closes, int(params["lookback"]))
        th = float(params["threshold"])
        return [1 if m[i] is not None and m[i] > th else 0
                for i in range(len(closes))]

''',
    "liquidity_grab": '''    def _sig(self, closes, highs, lows, volumes, params):
        # Worker G 审计修复：原交付实现 `close < rl 且 close > rl*(1+cp%)` 恒假
        # （死锁→永远空仓）。现对照研究语义重写：前窗最低/最高点为流动性池，
        # K 线下影刺穿前低（扫流动性）且收盘收复其上 confirm_pct% 确认做多，
        # 对称处理向上扫荡；扫荡bar需满足 vol_mult 放量确认（真实成交量）。
        lb = int(params.get("sweep_lookback", 20))
        cp = float(params.get("confirm_pct", 0.3)) / 100.0
        vm = float(params.get("vol_mult", 1.0))
        out = [0] * len(closes)
        pos = 0
        for i in range(lb, len(closes)):
            rl = min(lows[i - lb:i])
            rh = max(highs[i - lb:i])
            vw = volumes[i - lb:i]
            vavg = (sum(vw) / lb) if lb > 0 else 0.0
            vol_ok = vavg <= 0 or volumes[i] >= vavg * vm
            if lows[i] < rl and closes[i] >= rl * (1.0 + cp) and vol_ok:
                pos = 1
            elif highs[i] > rh and closes[i] <= rh * (1.0 - cp) and vol_ok:
                pos = -1
            out[i] = pos
        return out

''',
    "orderflow_imbalance": '''    def _sig(self, closes, params):
        lb = int(params.get("dir_lookback", 10))
        thr = float(params.get("min_dir_ratio", 0.6))
        out = [0] * len(closes)
        pos = 0
        for i in range(lb, len(closes)):
            bodies = [closes[j] - closes[j - 1] for j in range(max(1, i + 1 - lb), i + 1)]
            pos_b = sum(b for b in bodies if b > 0)
            neg_b = sum(-b for b in bodies if b < 0)
            t = pos_b + neg_b
            if t > 0 and pos_b / t >= thr:
                pos = 1
            elif t > 0 and neg_b / t >= thr:
                pos = -1
            out[i] = pos
        return out

''',
    "iceberg_detection": '''    def _sig(self, closes, highs, lows, volumes, params):
        # Worker G 审计修复：原交付实现把 closes 出现次数当作成交量喂进
        # volume-at-price 直方图（closes 冒充 volume）。现改为真实成交量
        # 分布：每个价位桶累计该价位真实成交量；全零成交量时如实无信号。
        lb = int(params.get("lookback", 30))
        nb = int(params.get("price_bins", 20))
        ar = float(params.get("absorb_ratio", 0.6))
        out = [0] * len(closes)
        pos = 0
        for i in range(lb, len(closes)):
            w = closes[i + 1 - lb:i + 1]
            wv = volumes[i + 1 - lb:i + 1]
            hi, lo = max(w), min(w)
            if hi <= lo:
                out[i] = pos
                continue
            bs = (hi - lo) / nb
            va = [0.0] * nb
            for j in range(len(w)):
                idx = min(int((w[j] - lo) / bs), nb - 1)
                va[idx] += wv[j]
            tv = sum(va)
            if tv <= 0:
                out[i] = pos
                continue
            mx = max(va)
            avg = tv / nb
            if mx > avg * ar * 2:
                mxi = va.index(mx)
                cc = sum(1 for k in range(max(0, mxi - 1), min(nb, mxi + 2)) if va[k] > avg * ar)
                if cc >= int(params.get("min_cluster", 3)):
                    lp = lo + (mxi + 0.5) * bs
                    if closes[i] > lp:
                        pos = 1
                    elif closes[i] < lp:
                        pos = -1
            out[i] = pos
        return out

''',
}

_CLASS = Template('''\
class StrategyEntry(BaseStrategyEntry):
    """$did — $tf — research_key=$key"""

    WARM = $warm
    _SIG_USES_OHLCV = $uses_ohlcv

$sig
    def compute(self, klines_dict, current_market_price, params):
        bars = klines_dict.get($tf_str, [])
        if len(bars) < self.WARM:
            return StrategyDecision(action="HOLD", detail="insufficient bars")
        closes = [float(b["close"]) for b in bars]
        if self._SIG_USES_OHLCV:
            highs = [float(b.get("high") or b["close"]) for b in bars]
            lows = [float(b.get("low") or b["close"]) for b in bars]
            volumes = [float(b.get("volume") or 0.0) for b in bars]
            sig = self._sig(closes, highs, lows, volumes, params)
        else:
            sig = self._sig(closes, params)
        if len(sig) >= 2 and sig[-2] == 0 and sig[-1] == 1:
            cur_p = current_market_price if current_market_price > 0 else closes[-1]
            sl_pct = float(params["sl"]) if params.get("sl") else None
            tp_pct = float(params["tp"]) if params.get("tp") else None
            trail_pct = float(params["trail"]) if params.get("trail") else None
            return StrategyDecision(
                action="LONG", confidence=$conf, entry_price=round(cur_p, 2),
                sl_pct=sl_pct, tp_pct=tp_pct, trail_pct=trail_pct, order_type="market",
                detail="$detail")
        return StrategyDecision(action="HOLD", detail="no entry signal")

    def evaluate_exit(self, position, current_price, klines_dict, hold_seconds, params):
        bars = klines_dict.get($tf_str, [])
        if len(bars) < self.WARM:
            return False, ""
        closes = [float(b["close"]) for b in bars]
        if self._SIG_USES_OHLCV:
            highs = [float(b.get("high") or b["close"]) for b in bars]
            lows = [float(b.get("low") or b["close"]) for b in bars]
            volumes = [float(b.get("volume") or 0.0) for b in bars]
            sig = self._sig(closes, highs, lows, volumes, params)
        else:
            sig = self._sig(closes, params)
        # Worker G 审计修复：OHLCV 信号含 -1（空头状态）；多头持仓在信号
        # 不再为 +1 时（含 0 与 -1）都应离场。旧条件 sig[-1]==0 会把 -1
        # 状态误判为"继续持有"。
        if sig[-1] != 1:
            return True, "signal exit (long state off)"
        trail_pct = float(params["trail"]) if params.get("trail") else None
        if trail_pct and position:
            peak = max(float(position.get("entry_price", 0)) or 0, *[
                float(b["high"]) for b in bars[-$warm:]])
            if peak > 0 and current_price <= peak * (1 - trail_pct):
                return True, f"trail exit (-{trail_pct:.2%} from peak {peak})"
        return False, ""
''')


def _id_of(spec):
    """策略包 id：{template}_{symbol}_{tf}_p{params指纹}。

    同一 (template, symbol, tf) 下存在多个已验证参数变体（如 ema_cross@BTCUSDT@1h
    fast/slow/tp 不同），id 若不区分参数会互相覆盖、静默丢失交付物——因此附加
    参数的确定性短指纹保证每包唯一（id 仍是 {template}_{symbol}_{tf} 风格 +
    指纹，满足 BNK 合法目录名）；research_key 带全量 params 可回溯研究链。"""
    import hashlib
    p = spec.get("params") or {}
    fp = hashlib.md5(str(sorted(p.items())).encode("utf-8")).hexdigest()[:6]
    return f"{spec.get('template')}_{spec.get('symbol')}_{spec.get('tf')}_p{fp}".lower()


def _warmup(tpl, p):
    if tpl in _MULTIFACTOR_DELIVERY_TEMPLATES:
        try:
            z_win = int((p or {}).get("z_window") or 20)
        except (TypeError, ValueError):
            z_win = 20
        max_w = max(z_win, 40)
        for f in ((p or {}).get("factors") or []):
            fp = (f or {}).get("params") or {}
            for k in ("lookback", "slow", "period", "n", "slow_periods",
                      "sweep_lookback", "vol_spike_lookback", "dir_lookback", "window"):
                val = fp.get(k)
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    max_w = max(max_w, int(val))
        return max(60, max_w + 20)
    if tpl in ("sma_cross", "ema_cross"):
        return int(p.get("slow", 50)) + 3
    if tpl == "rsi_reversion":
        return int(p.get("period", 14)) + 5
    if tpl == "bollinger_breakout":
        return int(p.get("n", 20)) + 5
    if tpl == "momentum":
        return int(p.get("lookback", 20)) + 3
    if tpl == "liquidity_grab":
        return int(p.get("sweep_lookback", 20)) + 5
    if tpl == "orderflow_imbalance":
        return max(int(p.get("vol_spike_lookback", 20)), int(p.get("dir_lookback", 10))) + 5
    if tpl == "iceberg_detection":
        return int(p.get("lookback", 30)) + 5
    return 30


def _describe(spec):
    tpl, p = spec["template"], spec.get("params") or {}
    sym, tf = spec["symbol"], spec.get("tf", "4h")
    if tpl in _MULTIFACTOR_DELIVERY_TEMPLATES:
        f_items = []
        for f in (p.get("factors") or []):
            if not isinstance(f, dict):
                continue
            fn = f.get("name") or f.get("template") or "?"
            fd = int(f.get("direction", 1))
            fw = float(f.get("weight", 1.0))
            f_items.append(f"{fn}({fd:+d},w={fw:.2g})")
        f_desc = " + ".join(f_items) or "无因子"
        dm = str(p.get("direction_mode") or "dual")
        d = f"{TEMPLATE_NAMES.get(tpl, tpl)}[{f_desc}] 方向={dm}"
        if p.get("state_gate"):
            d += f" 状态门={p['state_gate']}"
        if p.get("event_gate"):
            d += f" 事件门={p['event_gate']}"
    else:
        parts = {
            "sma_cross": f"SMA 快线({p.get('fast')})上穿慢线({p.get('slow')})金叉做多、下穿死叉平仓",
            "ema_cross": f"EMA 快线({p.get('fast')})上穿慢线({p.get('slow')})金叉做多、下穿死叉平仓",
            "rsi_reversion": f"RSI({p.get('period')})跌破 {p.get('oversold')} 超卖做多、回升至 {p.get('exit_level')} 平仓",
            "bollinger_breakout": f"收盘突破布林上轨({p.get('n')}周期×{p.get('k')})做多、跌破中轨平仓",
            "momentum": f"动量({p.get('lookback')}周期)超过 {p.get('threshold')} 做多、回落平仓",
            "liquidity_grab": f"流动性扫荡({p.get('sweep_lookback')}周期)突破回踩{p.get('confirm_pct', 0.3)}%确认做多",
            "orderflow_imbalance": f"订单流失衡(尖峰{p.get('vol_spike_mult', 1.5)}倍+方向比{p.get('min_dir_ratio', 0.6)})做多",
            "iceberg_detection": f"冰山单吸收({p.get('lookback')}周期{p.get('price_bins', 20)}价位+簇{p.get('min_cluster', 3)})做多",
        }
        d = parts.get(tpl, tpl)
    ex = []
    if p.get("sl"):
        ex.append(f"止损 {float(p['sl']):.2%}")
    if p.get("tp"):
        ex.append(f"止盈 {float(p['tp']):.2%}")
    if p.get("trail"):
        ex.append(f"移动止损 {float(p['trail']):.2%}")
    if p.get("sl_atr"):
        ex.append(f"ATR止损 {float(p['sl_atr']):.2f}x")
    if p.get("tp_atr"):
        ex.append(f"ATR止盈 {float(p['tp_atr']):.2f}x")
    if p.get("trail_atr"):
        ex.append(f"ATR追踪 {float(p['trail_atr']):.2f}x")
    if p.get("breakeven_r"):
        ex.append(f"保本 {float(p['breakeven_r']):.2f}R")
    if p.get("ignore_signal_exit"):
        ex.append("忽略信号平仓")
    if p.get("max_hold_bars"):
        ex.append(f"最长持仓 {int(p['max_hold_bars'])}bar")
    if ex:
        d += "；" + "、".join(ex)
    return f"{d}（{sym} {tf}）"


def _infer_schema_type(nm, val, ints):
    if isinstance(val, bool):
        return "boolean"
    if isinstance(val, list):
        return "array"
    if isinstance(val, dict):
        return "object"
    if nm in ints or isinstance(val, int):
        return "integer"
    if isinstance(val, float):
        return "number"
    return "string"


def _param_schema(tpl, p):
    ints = {nm for nm, _, _, is_int in P.BOUNDS.get(tpl, []) if is_int}
    return {
        nm: {"type": _infer_schema_type(nm, val, ints), "default": val,
             "title": PARAM_TITLES.get(nm, nm), "scope": "editable"}
        for nm, val in sorted(p.items())
    }


def _manifest(entry):
    spec = entry.get("spec") or {}
    m = entry.get("metrics") or {}
    tpl, sym, tf = spec.get("template"), spec.get("symbol"), spec.get("tf", "4h")
    p = spec.get("params") or {}
    did = _id_of(spec)
    mdd = abs(float(m.get("max_drawdown") or 0))
    return {
        "id": did,
        "version": "v1",
        "name": f"{TEMPLATE_NAMES.get(tpl, tpl)} {sym} {tf}",
        "description": _describe(spec),
        "author": "HK Research Agent",
        "source": "imported",
        "research_key": population.key_of(spec),
        "template": tpl,
        "order_type": "market",
        "timeframes": [tf],
        "risk": {
            "max_drawdown_pct": round(mdd, 4),
            "note": f"回测最大回撤 {mdd:.1%}（验证轮 c{entry.get('cycle')}，{sym} {tf}）",
        },
        "backtest": {
            "symbol": sym,
            "timeframe": tf,
            "validation_round": f"c{entry.get('cycle')}",
            "win_rate": m.get("win_rate") or 0.0,
            "profit_factor": m.get("profit_factor") or 0.0,
            "trades_per_year": round(m.get("trades_per_year") or 0, 1),
            "avg_hold_days": m.get("avg_hold_days") or 0.0,
            "oos_sharpe": m.get("oos_sharpe") or 0.0,
            "oos_return_pct": round((m.get("oos_total_return") or 0) * 100, 1),
            "max_drawdown_pct": round(mdd, 4),
            "permutation_p": m.get("perm_p"),
            "cost_stress_negative": bool(m.get("flips_negative", False)),
        },
        "param_schema": _param_schema(tpl, p),
        "default_params": dict(p),
    }


_MULTIFACTOR_CLASS = Template('''\
_FALLBACK_AGENT_DIR = $agent_dir
_TF_SEC_MAP = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600, "4h": 14400, "1d": 86400}


def _load_factor_combo():
    try:
        import factor_combo as fc
        return fc
    except ImportError:
        candidates = []
        if _FALLBACK_AGENT_DIR:
            candidates.append(Path(_FALLBACK_AGENT_DIR))
        if "__file__" in globals():
            here = Path(__file__).resolve()
            for parent in here.parents:
                candidates.append(parent / "agent")
                candidates.append(parent / "trading" / "agent")
        for cand in candidates:
            if (cand / "factor_combo.py").is_file() and str(cand) not in sys.path:
                sys.path.insert(0, str(cand))
        import factor_combo as fc
        return fc


def _load_backtest_lib():
    _load_factor_combo()  # 复用同一 sys.path 回退逻辑
    import backtest_lib as bl
    return bl


def _causal_rel_atr(bars, period=14):
    if not bars or len(bars) < 2:
        return None
    trs = []
    start = max(1, len(bars) - period)
    for idx in range(start, len(bars)):
        h = float(bars[idx].get("high") or bars[idx]["close"])
        lo = float(bars[idx].get("low") or bars[idx]["close"])
        pc = float(bars[idx - 1]["close"])
        trs.append(max(h - lo, abs(h - pc), abs(lo - pc)))
    c_last = float(bars[-1]["close"])
    if not trs or c_last <= 0:
        return None
    return (sum(trs) / len(trs)) / c_last


class StrategyEntry(BaseStrategyEntry):
    """$did — $tf — research_key=$key"""

    VERSION = "v1"
    NAME = $name_repr
    RESEARCH_KEY = $key_repr
    WARM = $warm
    TEMPLATE = $tpl_repr
    SYMBOL = $sym_repr
    TF = $tf_str
    DEFAULT_PARAMS = $default_params_repr
    _SIG_USES_OHLCV = True

    def _sig(self, closes, rows=None, params=None):
        fc = _load_factor_combo()
        exec_params = dict(self.DEFAULT_PARAMS if params is None else params)
        exec_params["direction_mode"] = "long"
        # D-146: 与 run_backtest 同构——多因子族默认纯净脉冲 + 撮合层持仓
        if str(exec_params.get("signal_mode") or "hold").strip().lower() != "pulse":
            exec_params["_signal_mode"] = "pulse"
        return fc.compute_signals(rows, closes, exec_params, family=self.TEMPLATE)

    def _risk(self, bars, entry_px, exec_params):
        """D-146: 与 backtest_lib._simulate 同构的单笔出场几何与杠杆。"""
        bl = _load_backtest_lib()
        highs = [float(b.get("high") or b["close"]) for b in bars]
        lows = [float(b.get("low") or b["close"]) for b in bars]
        closes = [float(b["close"]) for b in bars]
        atr_val = bl._compute_atr14(highs, lows, closes)[-1] if bars else 0.0
        rel_atr = min(max(atr_val / entry_px, 0.002), 0.15) if (entry_px > 0 and atr_val > 0) else 0.0

        def _pick(fixed, atr_k):
            base = float(exec_params.get(fixed) or exec_params.get(fixed + "_pct") or 0.0) or None
            k = float(exec_params.get(atr_k) or 0.0)
            return round(k * rel_atr, 6) if (k > 0 and rel_atr > 0) else base

        sl_pct, tp_pct, trail_pct = _pick("sl", "sl_atr"), _pick("tp", "tp_atr"), _pick("trail", "trail_atr")
        tr = float(exec_params.get("target_risk_pct") or 0.025)
        mx = float(exec_params.get("max_leverage") or 100.0)
        mn = float(exec_params.get("min_leverage") or 0.10)
        lev = min(mx, max(mn, tr / max(sl_pct, 1e-6))) if sl_pct else 1.0
        return sl_pct, tp_pct, trail_pct, round(lev, 6)

    def simulate(self, bars, params=None, **kw):
        """D-146: 逐笔复现——直接调用引擎 backtest_lib.run_backtest(mode='full')，返回 trades_detail。"""
        bl = _load_backtest_lib()
        p = dict(self.DEFAULT_PARAMS)
        if params:
            p.update(params)
        p["direction_mode"] = "long"
        spec = {"template": self.TEMPLATE, "symbol": self.SYMBOL, "tf": self.TF, "params": p}
        res = bl.run_backtest(bars, spec, mode="full", **kw)
        return list(res.get("trades_detail") or [])

    def compute(self, klines_dict, current_market_price, params):
        bars = klines_dict.get(self.TF, [])
        if len(bars) < self.WARM:
            return StrategyDecision(action="HOLD", detail="insufficient bars")
        closes = [float(b["close"]) for b in bars]
        exec_params = dict(self.DEFAULT_PARAMS)
        if params:
            exec_params.update(params)
        exec_params.setdefault("_symbol", self.SYMBOL)
        exec_params.setdefault("_tf", self.TF)
        sig = self._sig(closes, bars, exec_params)
        if len(sig) >= 2 and sig[-2] != 1 and sig[-1] == 1:
            cur_p = current_market_price if current_market_price > 0 else closes[-1]
            sl_pct, tp_pct, trail_pct, lev = self._risk(bars, cur_p, exec_params)
            return StrategyDecision(
                action="LONG", confidence=$conf, entry_price=round(cur_p, 2),
                sl_pct=sl_pct, tp_pct=tp_pct, trail_pct=trail_pct, leverage=lev,
                order_type="market",
                detail=$detail_repr)
        return StrategyDecision(action="HOLD", detail="no entry signal")

    def evaluate_exit(self, position, current_price, klines_dict, hold_seconds, params):
        bars = klines_dict.get(self.TF, [])
        if len(bars) < self.WARM:
            return False, ""
        exec_params = dict(self.DEFAULT_PARAMS)
        if params:
            exec_params.update(params)
        exec_params.setdefault("_symbol", self.SYMBOL)
        exec_params.setdefault("_tf", self.TF)
        max_hold_bars = int(exec_params.get("max_hold_bars") or 0)
        if max_hold_bars > 0 and hold_seconds is not None:
            tf_s = _TF_SEC_MAP.get(self.TF, 3600)
            if float(hold_seconds) >= max_hold_bars * tf_s:
                return True, f"max_hold_bars exit ({max_hold_bars})"
        closes = [float(b["close"]) for b in bars]
        # D-146: breakeven_r（与 _simulate 同构：持仓期内此前 bar 的最大有利幅度
        # ≥ breakeven_r × 单笔风险距离后，止损线上移至 entry×1.0005）
        be_r = float(exec_params.get("breakeven_r") or 0.0)
        if be_r > 0 and position and hold_seconds is not None:
            entry_px = float(position.get("entry_price") or 0.0)
            sl_pct = position.get("sl_pct")
            if sl_pct is None and entry_px > 0:
                sl_pct = self._risk(bars[:-1] or bars, entry_px, exec_params)[0]
            tf_s = _TF_SEC_MAP.get(self.TF, 3600)
            held = int(float(hold_seconds) // tf_s)
            prior = bars[-held:-1] if held >= 2 else []
            if entry_px > 0 and sl_pct and prior:
                peak = max(float(b.get("high") or b["close"]) for b in prior)
                if peak - entry_px >= be_r * float(sl_pct) * entry_px and current_price <= entry_px * 1.0005:
                    return True, f"breakeven exit ({be_r}R armed)"
        sig = self._sig(closes, bars, exec_params)
        _hold = str(exec_params.get("signal_mode") or "hold").strip().lower() != "pulse"
        # 引擎 hold_mode：仅明确反向脉冲才信号出场；pulse 模式：状态离开即出场
        _sig_off = (sig[-1] == -1) if _hold else (sig[-1] != 1)
        if not int(exec_params.get("ignore_signal_exit") or 0) and _sig_off:
            return True, "signal exit (long state off)"
        rel_atr = _causal_rel_atr(bars)
        trail_pct = float(exec_params["trail"]) if exec_params.get("trail") else (
            round(float(exec_params["trail_atr"]) * rel_atr, 6)
            if exec_params.get("trail_atr") and rel_atr else None
        )
        if trail_pct and position:
            peak = max(float(position.get("entry_price", 0)) or 0, *[
                float(b.get("high") or b["close"]) for b in bars[-self.WARM:]])
            if peak > 0 and current_price <= peak * (1 - trail_pct):
                return True, f"trail exit (-{trail_pct:.2%} from peak {peak})"
        return False, ""
''')


def _collect_multifactor_snapshot(spec):
    """收集多因子策略的因子元数据与自定义信号源码快照（写进 factors_snapshot.json）。"""
    p = (spec or {}).get("params") or {}
    raw_factors = p.get("factors") or []
    import factor_combo
    try:
        import backtest_lib
        builtin_signals = set(backtest_lib.SIGNALS.keys())
    except Exception:  # noqa: BLE001
        builtin_signals = set()
    try:
        import signal_sandbox
        reg = signal_sandbox.load_registry() or {}
        sig_dir = signal_sandbox.signals_dir()
    except Exception:  # noqa: BLE001
        reg = {}
        sig_dir = None

    items = []
    for f in raw_factors:
        if not isinstance(f, dict):
            continue
        raw_name = str(f.get("name") or f.get("template") or "").strip()
        resolved = factor_combo.resolve_factor_name(raw_name) or raw_name
        entry_meta = reg.get(resolved) or reg.get(raw_name) or {}
        if resolved in factor_combo._BUILTIN_FACTORS or resolved in builtin_signals:
            kind = "builtin"
            file_name = None
            source_code = None
            fn = factor_combo._load_factor_function(resolved)
            sig_args = getattr(getattr(fn, "__code__", None), "co_argcount", None)
        elif entry_meta:
            kind = "custom"
            file_name = entry_meta.get("file")
            sig_args = entry_meta.get("sig_args")
            source_code = None
            if file_name and sig_dir:
                fpath = os.path.join(str(sig_dir), str(file_name))
                try:
                    with open(fpath, encoding="utf-8") as fh:
                        source_code = fh.read()
                except OSError:
                    source_code = None
        else:
            kind = "unknown"
            file_name = None
            source_code = None
            sig_args = None
        items.append({
            "name": raw_name,
            "resolved_name": resolved,
            "kind": kind,
            "weight": f.get("weight", 1.0),
            "direction": f.get("direction", 1),
            "params": dict(f.get("params") or {}),
            "file": file_name,
            "sig_args": sig_args,
            "source_code": source_code,
        })
    return {
        "template": spec.get("template"),
        "symbol": spec.get("symbol"),
        "tf": spec.get("tf"),
        "factors": items,
    }


def _entry_py_multifactor(entry):
    spec = entry.get("spec") or {}
    tpl = spec.get("template")
    sym = spec.get("symbol", "")
    tf = spec.get("tf", "4h")
    p = spec.get("params") or {}
    key = population.key_of(spec)
    did = _id_of(spec)
    m = entry.get("metrics") or {}
    oos_s = m.get("oos_sharpe") or 0
    conf = round(min(0.95, max(0.0, 0.5 + float(oos_s) / 20)), 2)
    name = f"{TEMPLATE_NAMES.get(tpl, tpl)} {sym} {tf}"
    detail = f"{TEMPLATE_NAMES.get(tpl, tpl)} 信号触发 LONG（{sym} {tf}）"
    header = (f'"""{did} 策略入口（HK 研究导入，research_key={key}）。\n'
              f"BNK 引擎自动发现：backend/strategies/{did}/v1/entry.py。\"\"\"\n"
              "from pathlib import Path\n"
              "import sys\n"
              "from typing import Any\n"
              "from backend.strategies._contract import BaseStrategyEntry, StrategyDecision\n\n")
    agent_dir = repr(str(Path(__file__).resolve().parent))
    return header + _MULTIFACTOR_CLASS.substitute(
        agent_dir=agent_dir,
        did=did,
        tf=tf,
        key=key,
        name_repr=repr(name),
        key_repr=repr(key),
        warm=_warmup(tpl, p),
        tpl_repr=repr(tpl),
        sym_repr=repr(sym),
        tf_str=repr(tf),
        default_params_repr=repr(dict(p)),
        conf=conf,
        detail_repr=repr(detail),
    )


def _entry_py(entry):
    spec = entry.get("spec") or {}
    tpl, tf = spec.get("template"), spec.get("tf", "4h")
    if tpl in _MULTIFACTOR_DELIVERY_TEMPLATES:
        return _entry_py_multifactor(entry)
    p = spec.get("params") or {}
    key = population.key_of(spec)
    did = _id_of(spec)
    m = entry.get("metrics") or {}
    oos_s = m.get("oos_sharpe") or 0
    # Worker G 审计修复：移除 max(0.5, ...) 人造置信度下限——置信度必须由
    # 真实 OOS 指标线性推导（0.5 + oos_sharpe/20，域限 [0, 0.95]）。
    # OOS Sharpe ≤ 0 的策略不得伪装 0.5 置信度；推导值如实反映研究记录。
    conf = round(min(0.95, max(0.0, 0.5 + float(oos_s) / 20)), 2)
    detail = f"{TEMPLATE_NAMES.get(tpl, tpl)} 信号触发 LONG（{spec.get('symbol')} {tf}）"
    header = (f'"""{did} 策略入口（HK 研究导入，research_key={key}）。\n'
              f"BNK 引擎自动发现：backend/strategies/{did}/v1/entry.py。\"\"\"\n"
              "from typing import Any\n"
              "from backend.strategies._contract import BaseStrategyEntry, StrategyDecision\n\n")
    return (header + _HELPERS +
            _CLASS.substitute(did=did, tf=tf, key=key, warm=_warmup(tpl, p),
                              sig=_SIG_SOURCES[tpl], tf_str=repr(tf), conf=conf,
                              uses_ohlcv=tpl in _OHLCV_DELIVERY_TEMPLATES,
                              detail=detail))


def _dead_family_reason(spec):
    """拒绝为已宣告失效的家族打包（D-019/D-020 冻结 + runtime 熔断）。

    2026-09-12 地基审计 F-A：`_SIG_SOURCES` 的 8 个键里 4 个属 FROZEN_TEMPLATES、
    2 个已被 template_breaker 熔断 —— 白名单与现行宪法完全错配。本函数给出
    **规则**层面的拦截（而不是删数据），使未来即便白名单被放宽，死家族也不会
    重新流入交付库。返回 None 表示通过。
    """
    tpl = str(spec.get("template") or "")
    if tpl in FROZEN_TEMPLATES:
        return f"模板 {tpl!r} 属 FROZEN_TEMPLATES（确定性失效死家族），禁止交付"
    try:
        import template_breaker
        if template_breaker.is_banned(tpl):
            return f"模板 {tpl!r} 已被运行时熔断（template_breaker），禁止交付"
        bad = [str((f or {}).get("name") or "")
               for f in ((spec.get("params") or {}).get("factors") or [])
               if str((f or {}).get("name") or "") and template_breaker.is_banned(
                   str((f or {}).get("name") or ""))]
    except Exception:  # noqa: BLE001 —— 熔断表不可用时不做额外拒绝，交由调用方
        bad = []
    if bad:
        return f"组合含已熔断因子 {bad[:3]}，禁止交付"
    return None


def _locked_verdicts(state=None):
    """读取锁定集终判记账（state.locked_tested）。state 为 None 时读运行态。"""
    if state is None:
        try:
            state = read_json(D_STATE / "state.json", {}) or {}
        except Exception:  # noqa: BLE001 —— 状态不可读时不放行（fail-closed）
            state = {}
    return state.get("locked_tested") or {}


def _gate_stamp_reason(entry, key, state=None):
    """★ 交付前置硬门：该条目必须持有**锁定集终判通过**的记账。

    ## 为什么必须有这一道（2026-09-12 地基审计 F-B）

    `nodes/evolve.py::_inplace_versioning`（每 20 世代触发）会**原地改写**一条
    validated 条目的 spec / key / metrics，然后直接调用 `deliver.package(e)`，
    **全程不经过 `_final_gate`、锁定集一次性规则、近邻去重与 supervisor 验收**。
    即：在位版本升级原本可以完全绕过 30 道统计门禁把策略送进交付库。

    该旁路目前因为 `package()` 不支持 `factor_combo` 而"哑火"，但这两处缺陷
    **互相掩盖**——一旦放开交付支持，旁路立即变成活的。把校验放在**出口**，
    而非上游某个调用点，可以让任何调用方（含禁区文件内的调用）都无法绕过。

    ## 如何区分"通过"与"失败"

    `locked_tested[key]` 在通过路径（`evolve.py:1739`）与失败路径
    （`evolve.py:678`）写入的是**同形状**的 dict，故不能靠形状区分。
    但终审判定式是确定的：
        pass ⇔ locked_sharpe >= VALIDATE_RULE["locked_sharpe"]
              且 locked_return >  VALIDATE_RULE["locked_return"]
    故对记录值复算该判据即可反推。满足判据的记录**只可能**来自通过路径。

    `_inplace_versioning` 会把 key 改成新值，而新 key 没有任何锁定集记账
    ⇒ 被本门拦截（fail-closed，符合 D-004 诚实失败纪律）。

    返回 None 表示通过，否则返回人可读的拒绝原因。
    """
    v = _locked_verdicts(state).get(key)
    if not isinstance(v, dict):
        return ("缺少锁定集终判记账（state.locked_tested 无此 key）——"
                "只有经 _final_gate 全门禁 + supervisor 验收后写入的条目才可交付；"
                "在位版本升级等旁路路径必须重新走终审")
    try:
        ls = float(v.get("locked_sharpe"))
        lr = float(v.get("locked_return"))
    except (TypeError, ValueError):
        return f"锁定集记账格式异常，拒绝交付：{v!r}"
    thr_s = float(VALIDATE_RULE.get("locked_sharpe", 0.0))
    thr_r = float(VALIDATE_RULE.get("locked_return", 0.0))
    if ls < thr_s or lr <= thr_r:
        return (f"锁定集终判未过(S={ls},r={lr:+.1%}，门限 S>={thr_s},r>{thr_r:+.1%})"
                "——该 key 已被记账为锁定集失败，不得交付")
    return None


def package(entry, state=None):
    """为一条已验证策略产出 {id}/v1/{manifest.json, entry.py}。非 validated 跳过。

    validation_round 取 entry 自身的 cycle（= 真实终审晋升轮），
    回填打包不得用当前轮覆盖——否则旧策略的交付包会谎报验证轮。

    2026-09-12 起新增两道**出口硬门**（任一不过即拒绝，且**写明原因**）：
      1. 家族健康：模板/因子不得属 FROZEN_TEMPLATES 或运行时熔断名单；
      2. 门禁凭据：该 key 必须持有锁定集终判通过的记账（堵死 `_inplace_versioning`
         这类绕过终审链的在位升级旁路）。
    旧实现在上述情形下**静默 `return None`**，导致"为什么一直没有产出"不可观测
    —— 本轮同时改为 `log.warning` 显式记录。
    """
    spec = entry.get("spec") or {}
    if entry.get("status") != "validated":
        return None
    tpl = spec.get("template")
    if not _is_deliverable_template(tpl):
        log.warning(
            "deliver.package 拒绝 [%s]：模板 %r 不在交付白名单 %s。",
            population.key_of(spec), tpl,
            sorted(set(_SIG_SOURCES) | set(_MULTIFACTOR_DELIVERY_TEMPLATES)))
        return None
    why = _dead_family_reason(spec)
    if why:
        log.warning("deliver.package 拒绝 [%s]：%s", population.key_of(spec), why)
        return None
    if tpl in _MULTIFACTOR_DELIVERY_TEMPLATES:
        factors = (spec.get("params") or {}).get("factors") or []
        if not factors:
            log.warning("deliver.package 拒绝 [%s]：多因子模板缺少 factors 列表", population.key_of(spec))
            return None
        import factor_combo
        ok_factors, unknown_factors = factor_combo.validate_factor_specs(factors)
        if not ok_factors:
            log.warning(
                "deliver.package 拒绝 [%s]：组合含未注册/不可解析因子 %s",
                population.key_of(spec), unknown_factors[:5])
            return None
    why = _gate_stamp_reason(entry, population.key_of(spec), state)
    if why:
        log.warning("deliver.package 拒绝 [%s]：%s", population.key_of(spec), why)
        return None
    outdir = D_DELIVER / _id_of(spec) / "v1"
    outdir.mkdir(parents=True, exist_ok=True)
    write_json_atomic(outdir / "manifest.json", _manifest(entry))
    with open(outdir / "entry.py", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_entry_py(entry))
    if tpl in _MULTIFACTOR_DELIVERY_TEMPLATES:
        write_json_atomic(outdir / "factors_snapshot.json", _collect_multifactor_snapshot(spec))
    return outdir


def backfill(pop, state=None):
    """为所有已验证但缺包的策略补产出。返回 (新打包 key 列表, 失败 [(key, why)])。

    2026-09-12 修复：旧实现调用 `package(e)` 后**无条件**把 key 记入 `done`，
    即使 package 因任何原因返回 None（= 根本没写出任何文件）也谎报成功。
    现改为只有真正拿到 outdir 才计入 done。
    """
    done, failed = [], []
    for e in pop:
        if e.get("status") != "validated":
            continue
        spec = e.get("spec") or {}
        if not spec or not _is_deliverable_template(spec.get("template")):
            continue
        if (D_DELIVER / _id_of(spec) / "v1" / "manifest.json").exists():
            continue
        try:
            outdir = package(e, state=state)
        except Exception as ex:  # noqa: BLE001 —— 单个打包失败不阻塞主流程
            failed.append((e.get("key"), f"{type(ex).__name__}: {ex}"))
            continue
        if outdir is None:
            failed.append((e.get("key"), "package 拒绝（见 deliver 日志的确切原因）"))
        else:
            done.append(e["key"])
    return done, failed