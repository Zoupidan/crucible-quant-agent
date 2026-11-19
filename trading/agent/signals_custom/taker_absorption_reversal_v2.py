def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); abs_thresh = float(p['abs_thresh']); vol_mult = float(p['vol_mult'])
    out = [0] * len(closes)
    avg_vol = [0.0] * len(closes)
    for i in range(len(closes)):
        if i < lb: avg_vol[i] = sum(volumes[:i+1]) / (i+1)
        else: avg_vol[i] = avg_vol[i-1] + (volumes[i] - volumes[i-lb]) / lb
    for i in range(lb, len(closes)):
        body = abs(closes[i] - closes[i-1])
        rng = highs[i] - lows[i]
        if rng <= 0: continue
        taker_net = taker_delta[i]
        vol_surge = volumes[i] > avg_vol[i] * vol_mult
        bull_abs = taker_net < -abs_thresh * volumes[i] and closes[i] > closes[i-1] and lows[i] < lows[i-1]
        bear_abs = taker_net > abs_thresh * volumes[i] and closes[i] < closes[i-1] and highs[i] > highs[i-1]
        if bull_abs and vol_surge: out[i] = 1
        elif bear_abs and vol_surge: out[i] = -1
    return out