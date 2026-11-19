def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); thr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        lo = min(lows[i-lb:i+1]); hi = max(highs[i-lb:i+1])
        if lows[i] <= lo:
            cvd_lo = min(cvd_norm[i-lb:i+1])
            if cvd_norm[i] > cvd_lo + thr: out[i] = 1
        elif highs[i] >= hi:
            cvd_hi = max(cvd_norm[i-lb:i+1])
            if cvd_norm[i] < cvd_hi - thr: out[i] = -1
    return out