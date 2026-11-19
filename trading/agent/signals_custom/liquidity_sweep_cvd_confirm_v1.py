def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    L = int(p['lookback']); thr = float(p['cvd_thr'])
    out = [0]*len(closes)
    for i in range(L, len(closes)):
        hi = max(highs[i-L+1:i]); lo = min(lows[i-L+1:i])
        if highs[i] > hi and closes[i] < closes[i-1] and cvd_norm[i] < -thr: out[i] = -1
        if lows[i] < lo and closes[i] > closes[i-1] and cvd_norm[i] > thr: out[i] = 1
    return out