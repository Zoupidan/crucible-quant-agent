def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); wick_ratio = float(p['wick_ratio']); delta_confirm = float(p['delta_confirm'])
    n = len(closes); out = [0] * n
    for i in range(lb, n):
        rng = highs[i] - lows[i]
        if rng <= 0: continue
        upper_wick = highs[i] - max(closes[i], closes[i-1] if i>0 else closes[i])
        lower_wick = min(closes[i], closes[i-1] if i>0 else closes[i]) - lows[i]
        body = abs(closes[i] - (closes[i-1] if i>0 else closes[i]))
        if body == 0: body = 1e-9
        if lower_wick > body * wick_ratio and taker_delta[i] > 0 and cvd_norm[i] > cvd_norm[i-1] + delta_confirm:
            out[i] = 1
        elif upper_wick > body * wick_ratio and taker_delta[i] < 0 and cvd_norm[i] < cvd_norm[i-1] - delta_confirm:
            out[i] = -1
    return out