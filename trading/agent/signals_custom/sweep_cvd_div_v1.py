def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        if lows[i] <= min(lows[i-lb:i]) and cvd_norm[i] > min(cvd_norm[i-lb:i]) and taker_delta[i] > 0:
            out[i]=1
        if highs[i] >= max(highs[i-lb:i]) and cvd_norm[i] < max(cvd_norm[i-lb:i]) and taker_delta[i] < 0:
            out[i]=-1
    return out