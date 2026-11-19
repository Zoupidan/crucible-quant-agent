def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); thr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        lo, li = lows[i-lb], i-lb
        for j in range(i-lb+1, i):
            if lows[j] < lo: lo, li = lows[j], j
        if lows[i] <= lo and cvd_norm[i] > cvd_norm[li] + thr:
            out[i] = 1
        hi, hi_i = highs[i-lb], i-lb
        for j in range(i-lb+1, i):
            if highs[j] > hi: hi, hi_i = highs[j], j
        if highs[i] >= hi and cvd_norm[i] < cvd_norm[hi_i] - thr:
            out[i] = -1
    return out