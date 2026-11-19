def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); vol_mult = float(p['vol_mult']); delta_thresh = float(p['delta_thresh'])
    n = len(closes); out = [0] * n
    sum_vol = 0.0; sum_delta = 0.0
    for i in range(n):
        sum_vol += volumes[i]
        sum_delta += abs(taker_delta[i])
        if i >= lb:
            sum_vol -= volumes[i-lb]
            sum_delta -= abs(taker_delta[i-lb])
        if i < lb: continue
        avg_vol = sum_vol / lb; avg_delta = sum_delta / lb
        body = abs(closes[i] - closes[i-1])
        rng = highs[i] - lows[i]
        if rng <= 0: continue
        delta_mag = abs(taker_delta[i])
        if delta_mag > avg_delta * delta_thresh and body < rng * 0.3 and volumes[i] > avg_vol * vol_mult:
            if taker_delta[i] > 0 and closes[i] < closes[i-1]: out[i] = -1
            elif taker_delta[i] < 0 and closes[i] > closes[i-1]: out[i] = 1
    return out