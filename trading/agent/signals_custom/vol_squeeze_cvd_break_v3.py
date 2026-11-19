def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); out = [0]*len(closes)
    for i in range(2*lb, len(closes)):
        rng_now = max(highs[i-lb:i+1]) - min(lows[i-lb:i+1])
        rng_pre = max(highs[i-2*lb:i-lb]) - min(lows[i-2*lb:i-lb])
        if rng_now < rng_pre*float(p['squeeze_ratio']):
            if cvd_norm[i] > float(p['cvd_thr']): out[i] = 1
            elif cvd_norm[i] < -float(p['cvd_thr']): out[i] = -1
    return out