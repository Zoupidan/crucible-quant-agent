"""D-157：按"可得历史年数"对每轮搜索子集做分档（不放宽任何统计门槛）。

背景（D-156）：终审样本期过短的根因是标的上市时间短（A 类），无管线 bug。
短历史标的进终审几乎必然因 years 不足落败，白耗终审算力。本模块在
`universe.select_for_cycle` 轮转之后，按可得年数决定本轮保留哪些标的：

  · 主档   years >= MAIN_YEARS(1.6)          每轮保留
  · 中档   SHADOW_YEARS(1.0) <= years < 1.6  每 MID_EVERY(2) 轮保留一次
  · 影子档 years < SHADOW_YEARS               每 SHADOW_EVERY(4) 轮保留一次
  · 下限   结果少于 MIN_SYMBOLS(6) 时，从被剔除者中按年数降序补齐

不变量：
  · SEARCH_HISTORY_WEIGHT_MODE 默认 off；off 时原样返回输入列表（逐字节不变）。
  · 确定性：同一 (cycle, syms, 缓存首根) 给同一结果，不依赖时钟以外的状态；
    "年数"以缓存首根到缓存末根计算，不读当前时间 ⇒ 只依赖 cycle 与缓存内容。
  · 读缓存失败 fail-open：该标的视为主档保留，并记 WARNING。
  · 保持输入顺序（首项仍是本轮首选，除非被剔除）。
配置一律 env + 默认值，不改 config.py。
"""
import datetime as _dt
import logging
import os

log = logging.getLogger(__name__)

TF_CAP_YEARS = {"15m": 2.85}  # 15m 窗口上限 100000 行 ≈ 2.85 年（config.py:696）
_DEFAULT_CAP = 5.0            # 1h/4h：TF_TARGET_BARS = 5 年（config.py:668）

_cache = {}  # (symbol, tf) -> (mtime, years)


def _env_float(name, default):
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return float(default)


def _env_int(name, default):
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return int(default)


def mode():
    return (os.environ.get("SEARCH_HISTORY_WEIGHT_MODE", "off") or "off").strip().lower()


def params():
    return {
        "main_years": _env_float("SEARCH_HISTORY_MAIN_YEARS", 1.6),
        "shadow_years": _env_float("SEARCH_HISTORY_SHADOW_YEARS", 1.0),
        "shadow_every": max(1, _env_int("SEARCH_HISTORY_SHADOW_EVERY", 4)),
        "mid_every": max(1, _env_int("SEARCH_HISTORY_MID_EVERY", 2)),
        "min_symbols": max(1, _env_int("SEARCH_HISTORY_MIN_SYMBOLS", 6)),
        "tf": os.environ.get("SEARCH_HISTORY_TF", "1h") or "1h",
    }


def _path(symbol, tf):
    try:
        import data as _data
        return str(_data._cache_path("crypto_perp", tf, symbol))
    except Exception:  # noqa: BLE001
        home = os.environ.get("TRADING_HOME") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(home, "data", "crypto_perp", tf, "%s.csv" % symbol)


def _parse_ts(s):
    t = _dt.datetime.fromisoformat(s.strip())
    if t.tzinfo is None:
        t = t.replace(tzinfo=_dt.timezone.utc)
    return t


def _read_span_years(path):
    with open(path, "rb") as f:
        f.readline()  # header
        first = f.readline().decode("utf-8").split(",")[0]
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - 4096))
        tail = [ln for ln in f.read().decode("utf-8", "ignore").splitlines() if ln.strip()]
    last = tail[-1].split(",")[0]
    return (_parse_ts(last) - _parse_ts(first)).total_seconds() / 86400.0 / 365.25


def available_years(symbol, tf):
    """symbol 在 tf 上的可得年数（按 tf 分别计算，并按窗口上限封顶）。

    按文件 mtime 缓存；读失败返回 None（调用方 fail-open）。"""
    p = _path(symbol, tf)
    try:
        mt = os.path.getmtime(p)
        hit = _cache.get((symbol, tf))
        if hit and hit[0] == mt:
            return hit[1]
        y = max(0.0, _read_span_years(p))
        y = min(y, TF_CAP_YEARS.get(tf, _DEFAULT_CAP))
        _cache[(symbol, tf)] = (mt, y)
        return y
    except Exception as e:  # noqa: BLE001
        log.warning("[D-157] available_years fail-open sym=%s tf=%s err=%s", symbol, tf, type(e).__name__)
        return None


def tier(years, p=None):
    p = p or params()
    if years is None or years >= p["main_years"]:
        return "main"
    if years >= p["shadow_years"]:
        return "mid"
    return "shadow"


def filter_for_cycle(cycle, syms, years_fn=None):
    """对轮转后的子集按年数分档。off 时原样返回。"""
    syms = list(syms)
    if mode() != "on" or not syms:
        return syms
    p = params()
    fn = years_fn or (lambda s: available_years(s, p["tf"]))
    c = int(cycle)
    yrs = {s: fn(s) for s in syms}
    keep, dropped = [], []
    for s in syms:
        t = tier(yrs[s], p)
        ok = (t == "main" or (t == "mid" and c % p["mid_every"] == 0)
              or (t == "shadow" and c % p["shadow_every"] == 0))
        (keep if ok else dropped).append(s)
    need = min(p["min_symbols"], len(syms)) - len(keep)
    if need > 0:
        order = sorted(dropped, key=lambda s: (-(yrs[s] if yrs[s] is not None else 1e9), syms.index(s)))
        add = set(order[:need])
        keep = [s for s in syms if s in keep or s in add]
        dropped = [s for s in dropped if s not in add]
    log.info("[D-157] cycle=%s in=%d keep=%d dropped=%s", c, len(syms), len(keep),
             ",".join("%s(%.2f)" % (s, yrs[s] or 0.0) for s in dropped) or "-")
    return keep
