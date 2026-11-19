def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); thr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        hh = highs[i-lb]; hl = lows[i-lb]; hidx = i-lb; lidx = i-lb
        for k in range(i-lb+1, i):
            if highs[k] > hh: hh = highs[k]; hidx = k
            if lows[k] < hl: hl = lows[k]; lidx = k
        if highs[i] >= hh and cvd_norm[i] < cvd_norm[hidx] - thr: out[i] = -1
        elif lows[i] <= hl and cvd_norm[i] > cvd_norm[lidx] + thr: out[i] = 1
    return out