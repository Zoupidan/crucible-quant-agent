def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); band = float(p['band']); mt = int(p['min_tests']); thr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        lo = min(lows[i-lb:i+1])
        t1 = 0
        for j in range(i-lb, i+1):
            if abs(lows[j]-lo) <= lo*band: t1 += 1
        if t1 >= mt and closes[i] > lo and cvd_norm[i] > thr: out[i] = 1
        hi = max(highs[i-lb:i+1])
        t2 = 0
        for j in range(i-lb, i+1):
            if abs(highs[j]-hi) <= hi*band: t2 += 1
        if t2 >= mt and closes[i] < hi and cvd_norm[i] < -thr: out[i] = -1
    return out