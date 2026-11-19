"""行情数据预取工具：首次全量拉取（5年+多周期）+ 增量刷新。

用法:
  python3 prefetch.py            # 全部标的×全部周期（增量，已缓存只补新）+资金费率+主流标的跨所基差
  python3 prefetch.py --tf 1h 4h # 只刷指定周期
  python3 prefetch.py --status   # 查看缓存现状

注意（D-015）：加密只走 Binance USDT-M 永续(fapi)，缓存目录 crypto_perp/；
首次拉取约 2~5 分钟/标的·周期（1000根/页），之后增量很快。
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import CRYPTO, CRYPTO_TFS, D_DATA, STOCKS, TF_TARGET_BARS  # noqa: E402
import data  # noqa: E402

# 跨所基差只对两所都有深度的大标的有意义
BASIS_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]

def status():
    for kind, symbols, tfs in (("crypto_perp", CRYPTO, CRYPTO_TFS + []),
                               ("stocks", STOCKS, ["1d"])):
        for sym in symbols:
            for tf in tfs:
                p = data._cache_path(kind, tf, sym)
                rows = data._load_cache(p)
                span = ""
                if rows:
                    span = f"{rows[0]['ts'][:10]} ~ {rows[-1]['ts'][:16]}"
                need = data._target_for(kind, tf)
                mark = "✅" if len(rows) >= need * 0.9 else ("◐" if len(rows) > 500 else "✗")
                print(f"{mark} {sym:9} {tf:3} {len(rows):7}/{need:<7} {span}")
    for sym in CRYPTO:
        fr = data._load_cache(data.funding_path(sym))
        n = len(fr)
        mark = "✅" if n > 2000 else ("◐" if n > 0 else "✗")
        print(f"{mark} funding {sym:9} {n:7}条")
    for sym in BASIS_SYMBOLS:
        br = data._load_cache(data.basis_path(sym, "4h"))
        n = len(br)
        mark = "✅" if n > 3000 else ("◐" if n > 0 else "✗")
        print(f"{mark} basis4h {sym:9} {n:7}点")
    for sym in CRYPTO:
        sr = data._load_cache(data.spot_path("1h", sym))
        br = data._load_cache(D_DATA / "basis_spot" / "1h" / f"{sym}.csv")
        mark = "✅" if len(sr) > 500 and len(br) > 500 else ("◐" if sr or br else "✗")
        print(f"{mark} 价差1h {sym:9} spot={len(sr):6} basis={len(br):6}")

def flow_fast(tfs=None):
    """P3：只增量拉取 funding + flow 五类，不重拉 K线/基差/价差。"""
    t0 = time.time()
    for i, sym in enumerate(CRYPTO, 1):
        try:
            fr = data.get_funding(sym)
            print(f"[资金费率 {i}/{len(CRYPTO)}] {sym}: {len(fr)}条 (累计{time.time()-t0:.0f}s)", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"[资金费率] {sym}: FAIL {type(e).__name__}: {e}", flush=True)
    for i, sym in enumerate(CRYPTO, 1):
        for kind in data.FLOW_SERIES:
            for tf in (tfs or CRYPTO_TFS):
                try:
                    rows = data.get_flow_series(sym, kind, tf=tf, max_pages=6)
                    print(f"[flow {i}/{len(CRYPTO)}] {sym} {kind}@{tf}: {len(rows)}条 "
                          f"(累计{time.time()-t0:.0f}s)", flush=True)
                except Exception as e:  # noqa: BLE001
                    print(f"[flow] {sym} {kind}@{tf}: FAIL {type(e).__name__}: {e}", flush=True)
    print("PREFETCH_DONE")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tf", nargs="*", default=None)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--flow-fast", action="store_true", help="只增量拉取 flow 五类 + funding，不拉K线/基差/价差")
    args = ap.parse_args()
    if args.status:
        status()
        return
    tfs = args.tf
    if args.flow_fast:
        flow_fast(tfs)
        return
    jobs = []
    for sym in CRYPTO:
        for tf in (tfs or CRYPTO_TFS):
            jobs.append((sym, tf))
    for sym in STOCKS:
        if not tfs or "1d" in tfs:
            jobs.append((sym, "1d"))
    t0 = time.time()
    for i, (sym, tf) in enumerate(jobs, 1):
        rows, note = data.get_bars(sym, tf)
        print(f"[{i}/{len(jobs)}] {sym}@{tf}: {len(rows)}根 {note} (累计{time.time()-t0:.0f}s)", flush=True)
    for i, sym in enumerate(CRYPTO, 1):
        try:
            fr = data.get_funding(sym)
            print(f"[资金费率 {i}/{len(CRYPTO)}] {sym}: {len(fr)}条 (累计{time.time()-t0:.0f}s)", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"[资金费率] {sym}: FAIL {type(e).__name__}: {e}", flush=True)
    for sym in BASIS_SYMBOLS:
        try:
            br, note = data.get_cross_basis(sym, "4h")
            print(f"[跨所基差] {sym}@4h: {note} (累计{time.time()-t0:.0f}s)", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"[跨所基差] {sym}: FAIL {type(e).__name__}: {e}", flush=True)
    for i, sym in enumerate(CRYPTO, 1):
        for kind in data.FLOW_SERIES:
            for tf in (tfs or CRYPTO_TFS):
                try:
                    rows = data.get_flow_series(sym, kind, tf=tf, max_pages=6)
                    print(f"[flow {i}/{len(CRYPTO)}] {sym} {kind}@{tf}: {len(rows)}条 "
                          f"(累计{time.time()-t0:.0f}s)", flush=True)
                except Exception as e:  # noqa: BLE001
                    print(f"[flow] {sym} {kind}@{tf}: FAIL {type(e).__name__}: {e}", flush=True)
    # D-022：现货-合约价差原料（现货不认价研究，进化层评判）
    for i, sym in enumerate(CRYPTO, 1):
        for tf in (tfs or CRYPTO_TFS):
            try:
                rows = data.get_spot_bars(sym, tf=tf)
                br, note = data.get_spot_perp_basis(sym, tf)
                print(f"[价差 {i}/{len(CRYPTO)}] {sym}@{tf}: spot{len(rows)}根 {note} "
                      f"(累计{time.time()-t0:.0f}s)", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"[价差] {sym} {sym}@{tf}: FAIL {type(e).__name__}: {e}", flush=True)
    print("PREFETCH_DONE")

if __name__ == "__main__":
    main()
