#!/usr/bin/env python3
"""D-121：宇宙 1d 日线数据的增量刷新（闸门 7 自愈链**缺失的那一半**）。

## 为什么必须存在（物理后果，非可选优化）

`scripts/build_universe_schedule.py` 是 `data/universe_1d/1d/*.csv` 的**纯函数消费方**，
而**全仓没有任何代码写这份数据**（2026-10-01 实测：grep `universe_1d` 只命中
`_universe_1d_probe.py` / `build_universe_schedule.py` / `universe_regen.py` / 两个测试，
无一处写模式打开）。该数据是**一次性产物**：生产 `data/universe_1d/manifest.json`
`generated_at=2026-09-18T08:35:53`，107 个 CSV 的最后 bar **全部**是 `2026-09-18`。

⇒ 后果不是「变慢」而是**物理停机**：`agent/universe_regen.py`（闸门 7）只会重跑排程
生成器，而排程覆盖范围是数据的纯函数 ⇒ 每个 cycle 重生成出**同一个末桶**
⇒ `2026-10-01T00:00Z` 物理墙一过，`universe.bucket_at` 抛 `UniverseError`
⇒ **引擎产不出任何候选**，且**自愈路径结构上不可能成功**（实测：告警 30 分钟内重发 66 次，
每轮都真跑了生成器、退出码 0、文件确实被重写、`generated_at` 在推进，末桶却纹丝不动）。

## 本脚本做什么

对**已存在的** CSV（`<data-root>/<tf>/*.csv`）逐个增量补 bar：

- **只刷新已存在的标的** —— 绝不新增/删除标的。标的池是 `onboardDate<=2021-09-18`
  的 107 只（`build_universe_schedule.py --source` 自陈），换池 = 换基准 = 换实验。
- **只取已收盘的 bar**（`bar_open + 1d <= now`）；当日未收盘的一律丢弃
  （同 `preheat_backfill.py:138` 的 P1-4 纪律）。
- **从最后一根 bar 起重取并覆盖（upsert）**：上一份产物里 `2026-09-18` 那根是
  **没收盘就落盘**的半截快照（`manifest.generated_at` 08:35Z < 该 bar 收盘 09-19T00:00Z，
  量只有邻日的 1/3），它会把该日 turnover 低估约 3 倍并污染排名。
  ⇒ 用收盘后的真值替换。**只覆盖尾部，历史行逐字保留**（不在重取范围里的日期不重写）。
- 原子落位：同目录 `.tmp` + `os.replace`（同 `build_universe_schedule.py:285`
  的口径：禁止先截断再写）。
- 单个标的失败**不牵连其余标的**；失败清单进 manifest 的 `failed`
  （D-117 口径：常态缺失只做**显式披露**，不许静默）。
- 退出码：全部成功 → 0；有失败但至少一个成功 → 0（失败已落 manifest，由调用方读）；
  **一个都没成功 → 1**（调用方据此响亮失败，不带着没刷过的数据去重排程）。

## 依赖方向

本脚本是 `agent/universe_regen.py` 的被调方，**不改** `agent/universe.py`、
**不改** `build_universe_schedule.py` 的取数口径（列名 `ts,open,high,low,close,volume,taker_buy`
与其 `load_daily` 需要的 `ts/close/volume` 三列逐字一致；`volume` = Binance kline
`[5]` 基础量、`taker_buy` = `[9]` takerBuyBase —— 2026-10-01 用 `1000SHIBUSDT`
`2026-09-17` 那行实测标定：CSV `volume=8497804124` vs 接口 base `~1e10` / quote `~3.5e7`，
量级只与 base 相符）。
"""
import argparse
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

BASE = "https://fapi.binance.com"
UA = "universe-1d-refresh/1.0"
DAY_MS = 86_400_000
HEADER_LEGACY = "ts,open,high,low,close,volume,taker_buy"
HEADER_QV = "ts,open,high,low,close,volume,taker_buy,quote_volume"
HEADER = HEADER_QV
PAGE = 1500
TF_DELTA_MS = {"1d": DAY_MS}
ALLOWED_CONTRACT_TYPES = ("PERPETUAL", "TRADIFI_PERPETUAL")
STABLECOIN_BASES = frozenset({
    "USDC", "FDUSD", "USDE", "TUSD", "USDP", "DAI", "BUSD",
    "EUR", "AEUR", "USTC", "USD1", "BFUSD", "PYUSD", "RLUSD",
})
DEFAULT_MIN_AGE_DAYS = 120
DEFAULT_START_DATE = "2021-09-17"


class RefreshError(Exception):
    """刷新失败（响亮上抛，不静默）。"""


# ------------------------------------------------------------------ 取数

def _get_json(url, retries=6, opener=None):
    """公共 GET JSON，带 418 立即中止 / 429 指数退避。"""
    opener = opener or urllib.request.urlopen
    delay = 2.0
    last = None
    for _ in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with opener(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 418:
                raise RefreshError("HTTP 418 (IP 封禁) %s —— 立即中止" % url) from e
            if e.code == 429:
                time.sleep(delay)
                delay *= 2
                continue
            raise RefreshError("HTTP %s %s" % (e.code, url)) from e
        except (urllib.error.URLError, ValueError, TimeoutError, OSError) as e:
            time.sleep(delay)
            delay *= 2
            last = e
    raise RefreshError("GET 连续失败 %s (%s)" % (url, last))


def fetch_exchange_info(retries=6, base=BASE, opener=None):
    """查询 Binance fapi exchangeInfo。"""
    url = "%s/fapi/v1/exchangeInfo" % base
    return _get_json(url, retries=retries, opener=opener)


def eligible_symbols(now_ms, min_age_days=DEFAULT_MIN_AGE_DAYS, opener=None,
                     base=BASE, info=None):
    """返回符合准入条件的活合约 {symbol: onboard_ms}：
    - status == 'TRADING'
    - contractType in ('PERPETUAL', 'TRADIFI_PERPETUAL')
    - quoteAsset == 'USDT'
    - baseAsset 非稳定币
    - (now_ms - onboardDate) >= min_age_days * DAY_MS
    """
    if info is None:
        info = fetch_exchange_info(base=base, opener=opener)
    min_age_ms = int(min_age_days) * DAY_MS
    out = {}
    for s in info.get("symbols") or []:
        if s.get("status") != "TRADING":
            continue
        if s.get("contractType") not in ALLOWED_CONTRACT_TYPES:
            continue
        if s.get("quoteAsset") != "USDT":
            continue
        if (s.get("baseAsset") or "").upper() in STABLECOIN_BASES:
            continue
        ob = int(s.get("onboardDate") or 0)
        if not ob or (int(now_ms) - ob) < min_age_ms:
            continue
        sym = s.get("symbol")
        if sym:
            out[sym] = ob
    return dict(sorted(out.items()))


def get_klines(sym, start_ms, now_ms, page=PAGE, retries=6, base=BASE, opener=None):
    """取一个标的的日线 bar。**只返回已收盘的**。

    退避口径同 `scripts/preheat_backfill.py:83`（429 指数退避 / 418 立即中止）。
    """
    out = []
    cur = int(start_ms)
    opener = opener or urllib.request.urlopen
    while True:
        url = "%s/fapi/v1/klines?symbol=%s&interval=1d&startTime=%d&limit=%d" % (
            base, urllib.parse.quote_plus(sym), cur, page)
        delay = 2.0
        kl = None
        for _ in range(retries):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with opener(req, timeout=25) as r:
                    kl = json.loads(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                if e.code == 418:
                    raise RefreshError("HTTP 418 (IP 封禁) %s —— 立即中止" % sym) from e
                if e.code == 429:
                    time.sleep(delay)
                    delay *= 2
                    continue
                raise RefreshError("HTTP %s %s" % (e.code, sym)) from e
            except (urllib.error.URLError, ValueError, TimeoutError, OSError) as e:
                time.sleep(delay)
                delay *= 2
                last = e
        if kl is None:
            raise RefreshError("klines 连续失败 %s（起始 %d）" % (sym, start_ms))
        if not kl:
            break
        for b in kl:
            # P1-4：未收盘 bar 一律丢弃。bar 升序 ⇒ 命中即可停。
            if int(b[0]) + DAY_MS > now_ms:
                break
            out.append(b)
        if len(kl) < page:
            break
        nxt = int(kl[-1][0]) + 1
        if nxt <= cur:
            break
        cur = nxt
    return out


# ------------------------------------------------------------------ CSV

def _read_rows_with_header(path):
    """读现有 CSV → ({date: 原始行}, first_date, last_date, header)。逐字保留历史行。"""
    rows = {}
    with open(path, encoding="utf-8") as f:
        head = f.readline().strip()
        if head not in (HEADER_LEGACY, HEADER_QV):
            raise RefreshError("%s 表头不是 %r/%r（读到 %r）" % (
                path, HEADER_LEGACY, HEADER_QV, head))
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows[line.split(",", 1)[0]] = line
    if not rows:
        raise RefreshError("%s 无数据行" % path)
    return rows, min(rows), max(rows), head


def read_rows(path):
    """读现有 CSV → ({date: 原始行}, first_date, last_date)。逐字保留历史行。"""
    rows, first, last, _ = _read_rows_with_header(path)
    return rows, first, last


def bar_line(b, include_quote_volume=True):
    """一根 bar → CSV 行（volume=[5] 基础量, taker_buy=[9], quote_volume=[7]）。"""
    d = datetime.fromtimestamp(int(b[0]) / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d")
    if include_quote_volume:
        return "%s,%s,%s,%s,%s,%s,%s,%s" % (d, b[1], b[2], b[3], b[4], b[5], b[9], b[7])
    return "%s,%s,%s,%s,%s,%s,%s" % (d, b[1], b[2], b[3], b[4], b[5], b[9])


def write_rows(path, rows, header=HEADER_LEGACY):
    """原子落位：同目录 tmp + os.replace。禁止先截断再写。"""
    d = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".u1d.", suffix=".csv.tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(header + "\n")
            for day in sorted(rows):
                f.write(rows[day] + "\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _epoch(datestr):
    return int(datetime.strptime(datestr, "%Y-%m-%d")
               .replace(tzinfo=timezone.utc).timestamp() * 1000)


def refresh_symbol(path, now_ms, sleep_s=0.0, opener=None, base=BASE):
    """刷新一个标的。返回摘要 dict（**不吞异常**：失败由调用方登记进 failed**）。"""
    rows, first, last, header = _read_rows_with_header(path)
    has_qv = (header == HEADER_QV)
    # ★从最后一根 bar 起**含**重取（upsert）：替换掉历史上没收盘就落盘的半截快照。
    bars = get_klines(os.path.basename(path)[:-4], _epoch(last), now_ms,
                      opener=opener, base=base)
    if sleep_s:
        time.sleep(sleep_s)
    replaced = appended = 0
    for b in bars:
        line = bar_line(b, include_quote_volume=has_qv)
        day = line.split(",", 1)[0]
        if day in rows:
            if rows[day] != line:
                replaced += 1
        else:
            appended += 1
        rows[day] = line
    if bars:
        write_rows(path, rows, header=header)
    return {"symbol": os.path.basename(path)[:-4], "first": min(rows),
            "last": max(rows), "bars": len(rows), "replaced": replaced,
            "appended": appended, "fetched": len(bars)}


def backfill_symbol(data_root, tf, sym, onboard_ms, now_ms,
                    start_date=DEFAULT_START_DATE, sleep_s=0.0,
                    opener=None, base=BASE):
    """从头回填一个新准入标的，写出含 quote_volume 的 8 列 CSV。"""
    start_ms = max(_epoch(start_date), int(onboard_ms or 0))
    bars = get_klines(sym, start_ms, now_ms, opener=opener, base=base)
    if sleep_s:
        time.sleep(sleep_s)
    if not bars:
        raise RefreshError("回填 %s 无已收盘日线" % sym)
    rows = {}
    for b in bars:
        line = bar_line(b, include_quote_volume=True)
        day = line.split(",", 1)[0]
        rows[day] = line
    out_dir = os.path.join(data_root, tf)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, sym + ".csv")
    write_rows(path, rows, header=HEADER_QV)
    return {"symbol": sym, "first": min(rows), "last": max(rows),
            "bars": len(rows), "replaced": 0, "appended": len(rows),
            "fetched": len(bars), "backfilled": True}


# ------------------------------------------------------------------ 主流程

def discover(data_root, tf, allow_empty=False):
    d = os.path.join(data_root, tf)
    if not os.path.isdir(d):
        if allow_empty:
            os.makedirs(d, exist_ok=True)
            return d, []
        raise RefreshError("数据目录不存在: %s" % d)
    names = sorted(n for n in os.listdir(d) if n.lower().endswith(".csv"))
    if not names and not allow_empty:
        raise RefreshError("%s 下没有 CSV" % d)
    return d, names


def refresh_all(data_root, tf, now_ms, sleep_s=0.0, opener=None, base=BASE,
                on_symbol=None, expand=False, min_age_days=DEFAULT_MIN_AGE_DAYS,
                start_date=DEFAULT_START_DATE):
    """刷新全部标的。expand=True 时动态查询 exchangeInfo 并回填新准入标的。
    返回 (ok 摘要 list, failed 摘要 list)。**不抛**（逐标的隔离）。
    """
    d, names = discover(data_root, tf, allow_empty=expand)
    ok, failed = [], []
    aborted_418 = False

    eligible_map = {}
    if expand:
        try:
            eligible_map = eligible_symbols(
                now_ms, min_age_days=min_age_days, opener=opener, base=base)
        except Exception as exc:                       # noqa: BLE001
            failed.append({"symbol": "__exchangeInfo__", "error": "%s: %s"
                           % (type(exc).__name__, exc)})
            if "418" in str(exc):
                return ok, failed

    existing_syms = set()
    for name in names:
        sym = name[:-4]
        existing_syms.add(sym)
        try:
            info = refresh_symbol(os.path.join(d, name), now_ms,
                                  sleep_s=sleep_s, opener=opener, base=base)
            ok.append(info)
            if on_symbol:
                on_symbol(info)
        except Exception as exc:                       # noqa: BLE001 —— 逐标的隔离
            failed.append({"symbol": sym, "error": "%s: %s"
                           % (type(exc).__name__, exc)})
            if "418" in str(exc):
                aborted_418 = True
                break

    if expand and not aborted_418:
        for sym, ob in sorted(eligible_map.items()):
            if sym in existing_syms:
                continue
            try:
                info = backfill_symbol(
                    data_root, tf, sym, ob, now_ms,
                    start_date=start_date, sleep_s=sleep_s,
                    opener=opener, base=base)
                ok.append(info)
                if on_symbol:
                    on_symbol(info)
            except Exception as exc:                   # noqa: BLE001 —— 逐标的隔离
                failed.append({"symbol": sym, "error": "%s: %s"
                               % (type(exc).__name__, exc)})
                if "418" in str(exc):
                    break
    return ok, failed


def update_manifest(data_root, ok, failed, now_iso):
    """把刷新结果写进 manifest（**显式披露**，D-117 口径：[] 必须读得出「没有」）。"""
    path = os.path.join(data_root, "manifest.json")
    man = {}
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as f:
                man = json.load(f)
        except ValueError as exc:
            man = {"_read_error": "旧 manifest 读不了: %s" % exc}
    man["generated_at"] = now_iso
    man["refreshed_at"] = now_iso
    man["ok"] = len(ok)
    man["failed"] = failed
    syms = man.get("symbols")
    if not isinstance(syms, dict):
        syms = {}
    for info in ok:
        e = syms.setdefault(info["symbol"], {})
        e.update({"bars": info["bars"], "first": info["first"], "last": info["last"]})
    man["symbols"] = syms
    d = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".manifest.", suffix=".json.tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(man, f, ensure_ascii=False, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="D-121 universe 1d incremental refresh")
    ap.add_argument("--data-root", default=os.path.normpath(
        os.path.join(here, "..", "data", "universe_1d")))
    ap.add_argument("--tf", default="1d", choices=sorted(TF_DELTA_MS))
    ap.add_argument("--sleep", type=float, default=0.2, help="每标的之间的间隔秒")
    ap.add_argument("--min-age-days", type=int, default=DEFAULT_MIN_AGE_DAYS,
                    help="动态扩池最小上市天数（默认 120）")
    ap.add_argument("--start", default=DEFAULT_START_DATE,
                    help="新标的回填起始日 YYYY-MM-DD UTC（默认 2021-09-17）")
    ap.add_argument("--no-expand", action="store_true",
                    help="仅刷新磁盘现有 CSV，不做动态扩池")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    now_ms = int(time.time() * 1000)
    now_iso = datetime.fromtimestamp(now_ms / 1000.0, tz=timezone.utc).isoformat()
    ok, failed = refresh_all(
        args.data_root, args.tf, now_ms, sleep_s=args.sleep,
        expand=not args.no_expand, min_age_days=args.min_age_days,
        start_date=args.start)
    mpath = update_manifest(args.data_root, ok, failed, now_iso)

    if not args.quiet:
        backfilled = sum(1 for i in ok if i.get("backfilled"))
        print("=" * 88)
        print("D-121 universe 1d refresh")
        print("  data-root : %s   tf=%s  expand=%s (min_age_days=%d)"
              % (args.data_root, args.tf, not args.no_expand, args.min_age_days))
        print("  成功/失败 : %d / %d (新增回填 %d)   manifest: %s"
              % (len(ok), len(failed), backfilled, mpath))
        if ok:
            print("  末 bar 分布: %s"
                  % ", ".join("%s=%d" % (k, v) for k, v in sorted(
                      _last_hist(ok).items())))
            print("  追加/覆盖  : 追加 %d 根、覆盖 %d 根（覆盖=替换历史上没收盘的半截快照）"
                  % (sum(i["appended"] for i in ok),
                     sum(i["replaced"] for i in ok)))
        for info in failed[:10]:
            print("  ✗ %s: %s" % (info["symbol"], info["error"]))
        if len(failed) > 10:
            print("  … 另有 %d 个失败（完整清单见 manifest.failed）" % (len(failed) - 10))
    return 1 if not ok else 0


def _last_hist(ok):
    h = {}
    for i in ok:
        h[i["last"]] = h.get(i["last"], 0) + 1
    return h


if __name__ == "__main__":
    sys.exit(main())
