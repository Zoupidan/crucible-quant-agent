def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    L = int(p['lookback']); thr = float(p['cvd_thr']); sq = float(p['squeeze_ratio'])
    out = [0]*len(closes)
    for i in range(2*L, len(closes)):
        r1 = max(highs[i-L+1:i+1]) - min(lows[i-L+1:i+1])
        r2 = max(highs[i-2*L+1:i-L+1]) - min(lows[i-2*L+1:i-L+1])
        if r2 <= 0 or r1 > sq*r2: continue
        hi = max(highs[i-L+1:i+1]); lo = min(lows[i-L+1:i+1])
        if closes[i] > hi and cvd_norm[i] > thr: out[i] = 1
        elif closes[i] < lo and cvd_norm[i] < -thr: out[i] = -1
    return out