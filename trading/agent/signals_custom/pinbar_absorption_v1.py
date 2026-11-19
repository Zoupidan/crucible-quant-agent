def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    wr = float(p['wick_ratio']); lb = int(p['lookback']); ct = float(p['cvd_thr'])
    out = [0]*len(closes)
    for i in range(lb, len(closes)):
        rng = highs[i]-lows[i]; body = abs(closes[i]-closes[i-1])
        if rng <= 0 or body <= 0: continue
        dn = min(closes[i],closes[i-1])-lows[i]; up = highs[i]-max(closes[i],closes[i-1])
        if dn > body*wr and taker_delta[i] < 0 and closes[i] > closes[i-lb] and cvd_norm[i] > -ct: out[i] = 1
        elif up > body*wr and taker_delta[i] > 0 and closes[i] < closes[i-lb] and cvd_norm[i] < ct: out[i] = -1
    return out