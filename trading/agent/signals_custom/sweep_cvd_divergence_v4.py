def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        pll = min(lows[i-lb:i]); pcvd = min(cvd_norm[i-lb:i])
        if lows[i] < pll and cvd_norm[i] > pcvd:
            out[i] = 1
        elif highs[i] > max(highs[i-lb:i]) and cvd_norm[i] < max(cvd_norm[i-lb:i]):
            out[i] = -1
    return out