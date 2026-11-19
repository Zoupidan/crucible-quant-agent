def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); cvd_thr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        lo = min(lows[i-lb:i]); hi = max(highs[i-lb:i])
        if lows[i] < lo and closes[i] > lo and cvd_norm[i] > cvd_thr:
            out[i] = 1
        elif highs[i] > hi and closes[i] < hi and cvd_norm[i] < -cvd_thr:
            out[i] = -1
    return out