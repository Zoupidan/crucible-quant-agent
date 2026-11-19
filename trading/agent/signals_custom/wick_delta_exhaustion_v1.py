def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); wr = float(p['wick_ratio']); delta_thr = float(p['delta_thr'])
    out = [0] * len(closes)
    for i in range(lb, len(closes)):
        rng = highs[i] - lows[i]
        if rng <= 0:
            continue
        upper_wick = highs[i] - max(closes[i], closes[i-1] if i>0 else closes[i])
        lower_wick = min(closes[i], closes[i-1] if i>0 else closes[i]) - lows[i]
        body = abs(closes[i] - (closes[i-1] if i>0 else closes[i]))
        d = taker_delta[i]
        if lower_wick > body * wr and d < -delta_thr and cvd_norm[i] < -0.1:
            out[i] = 1
        elif upper_wick > body * wr and d > delta_thr and cvd_norm[i] > 0.1:
            out[i] = -1
    return out