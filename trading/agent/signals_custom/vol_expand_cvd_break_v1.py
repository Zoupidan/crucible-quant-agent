def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); k = float(p['expand_mult']); thr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(2*lb, len(closes)):
        rngs = [highs[j]-lows[j] for j in range(i-2*lb, i-lb)]
        base = sum(rngs)/len(rngs)
        cur = highs[i]-lows[i]
        if base > 0 and cur > base*k:
            if cvd_norm[i] > thr: out[i] = 1
            elif cvd_norm[i] < -thr: out[i] = -1
    return out