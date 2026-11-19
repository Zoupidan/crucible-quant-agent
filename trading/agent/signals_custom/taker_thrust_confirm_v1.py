def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); k = float(p['thrust']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        avg = sum(taker_delta[i-lb:i])/lb
        if taker_delta[i] > avg + abs(avg)*k and highs[i] > max(highs[i-lb:i-1]) and cvd_norm[i] > 0.02: out[i] = 1
        elif taker_delta[i] < avg - abs(avg)*k and lows[i] < min(lows[i-lb:i-1]) and cvd_norm[i] < -0.02: out[i] = -1
    return out