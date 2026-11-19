def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); wr = float(p['wick_ratio']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        rng = highs[i]-lows[i]
        if rng <= 0: continue
        mid = (highs[i]+lows[i])/2
        lo_wick = min(closes[i],closes[i-1]) - lows[i]
        hi_wick = highs[i] - max(closes[i],closes[i-1])
        if lo_wick > rng*wr and closes[i] > mid and taker_delta[i] > 0 and cvd_norm[i] > cvd_norm[i-1]:
            out[i] = 1
        elif hi_wick > rng*wr and closes[i] < mid and taker_delta[i] < 0 and cvd_norm[i] < cvd_norm[i-1]:
            out[i] = -1
    return out