def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); thr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        hh = max(highs[i-lb:i]); ll = min(lows[i-lb:i])
        if highs[i] > hh and closes[i] < hh and cvd_norm[i] < -thr: out[i] = -1
        elif lows[i] < ll and closes[i] > ll and cvd_norm[i] > thr: out[i] = 1
    return out