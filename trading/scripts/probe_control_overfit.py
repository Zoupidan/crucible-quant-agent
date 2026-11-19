import sys, os, json, glob
sys.path.insert(0, "/home/ubuntu/trading/agent")
sys.path.insert(0, "/home/ubuntu/trading/agent/nodes")
os.chdir("/home/ubuntu/trading/agent")
import population as P, params, backtest_lib, data
import factor_combo
MULTIFACTOR_TEMPLATES = factor_combo.MULTIFACTOR_TEMPLATES

# 从真实历史取出若干候选，复现 control.py 的稳健性判据
cands = []
for f in sorted(glob.glob("../backtests/c*/done.json")):
    try:
        d = json.load(open(f, encoding="utf-8"))
        for r in ((d.get("results") if isinstance(d, dict) else d) or []):
            if r.get("error") or r.get("sharpe") is None:
                continue
            if r.get("template") not in MULTIFACTOR_TEMPLATES:
                continue
            cands.append(r)
    except Exception:
        pass

# 取 fitness 中高位与低位各若干，覆盖不同标度
scored = []
for r in cands:
    try:
        scored.append((P.fitness(r), r))
    except Exception:
        pass
scored.sort(key=lambda x: -x[0])
print("candidates with metrics: %d" % len(scored))

# 分层抽样：高/中/低位各 4 个
n = len(scored)
picks = []
if n >= 12:
    idx = [0, 1, 2, 3, n//4, n//4+1, n//2, n//2+1, n-4, n-3, n-2, n-1]
    picks = [scored[i] for i in sorted(set(i for i in idx if 0 <= i < n))]
else:
    picks = scored

print("抽样 %d 个候选（按 fitness 分层）\n" % len(picks))
rows = []
for base_f, r in picks:
    tf = r.get("tf", "15m")
    try:
        rr, _note = data.get_bars("BTCUSDT", tf)
    except Exception as e:
        print("  skip %s@%s: %s" % (r.get("template"), tf, e))
        continue
    if not rr:
        continue
    muts = params.mutate("factor_combo", r.get("params") or {}, n=6)
    fits = []
    errs = 0
    for m in muts:
        spec = {"template": "factor_combo", "symbol": "BTCUSDT", "tf": tf, "params": m}
        try:
            res = backtest_lib.run_backtest(rr, spec, mode="search")
            if "error" not in res and "profit_factor" in res:
                fits.append(P.fitness(res))
            else:
                errs += 1
        except Exception:
            errs += 1
    if not fits:
        print("  base_f=%.4f  → 全部邻点回测失败/无效(%d)" % (base_f, errs))
        rows.append({"base_f": base_f, "robust": None, "n_fits": 0, "errs": errs,
                     "fits": [], "verdict": "overfit(异常)"})
        continue
    base_safe = max(base_f, 1e-6)
    robust = sum(1 for f in fits if f >= 0.5 * base_safe) / len(fits)
    verdict = "pass" if robust >= 0.5 else "overfit"
    zeros = sum(1 for f in fits if f == 0.0)
    print("  base_f=%-9.5f 邻点fitness=%-42s robust=%.2f → %s%s" % (
        base_f, str([round(x, 5) for x in fits]), robust, verdict,
        "   ⚠邻点全为0" if zeros == len(fits) else ("  ⚠含%d个0" % zeros if zeros else "")))
    rows.append({"base_f": base_f, "robust": robust, "n_fits": len(fits), "errs": errs,
                 "fits": fits, "verdict": verdict, "zeros": zeros})

ok = [x for x in rows if x["robust"] is not None]
if ok:
    overfit = sum(1 for x in ok if x["verdict"] != "pass")
    allzero = sum(1 for x in ok if x.get("zeros") == x["n_fits"] and x["n_fits"] > 0)
    print()
    print("=" * 70)
    print("  实际可评估候选: %d" % len(ok))
    print("  判为 overfit:   %d  (%.0f%%)" % (overfit, 100.0 * overfit / len(ok)))
    print("  邻点 fitness 全为 0 的候选: %d  (%.0f%%)  ← 数值退化，非信号不稳健" % (
        allzero, 100.0 * allzero / len(ok)))
    print("  邻点回测失败/无效总数: %d" % sum(x.get("errs", 0) for x in ok))
