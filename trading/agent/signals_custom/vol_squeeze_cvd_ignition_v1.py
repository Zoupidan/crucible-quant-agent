def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); sq = float(p['squeeze']); thr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        w_h = max(highs[i-lb:i]); w_l = min(lows[i-lb:i]); rng = w_h - w_l
        cur = highs[i] - lows[i]
        if cur < rng*sq and cvd_norm[i] > thr: out[i] = 1
        elif cur < rng*sq and cvd_norm[i] < -thr: out[i] = -1
    return out