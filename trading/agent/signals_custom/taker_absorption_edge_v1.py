def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); vol_mult = float(p['vol_mult']); delta_thr = float(p['delta_thr'])
    out = [0] * len(closes)
    for i in range(lb, len(closes)):
        avg_vol = sum(volumes[i-lb:i]) / lb
        if volumes[i] < avg_vol * vol_mult:
            continue
        body = abs(closes[i] - closes[i-1]) if i>0 else 0
        rng = highs[i] - lows[i]
        if rng <= 0 or body / rng > 0.5:
            continue
        d = taker_delta[i]
        if d > delta_thr and closes[i] < closes[i-1]:
            out[i] = 1
        elif d < -delta_thr and closes[i] > closes[i-1]:
            out[i] = -1
    return out