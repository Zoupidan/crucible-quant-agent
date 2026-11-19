def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); td_th = float(p['td_thresh']); wick_r = float(p['wick_ratio'])
    out = [0] * len(closes)
    for i in range(lb, len(closes)):
        body = abs(closes[i] - closes[i-1])
        rng = highs[i] - lows[i]
        if rng <= 0: continue
        dn = min(closes[i], closes[i-1]) - lows[i]
        up = highs[i] - max(closes[i], closes[i-1])
        td_abs = abs(taker_delta[i])
        td_avg = sum(abs(taker_delta[j]) for j in range(i-lb, i)) / lb
        if td_abs > td_avg * td_th:
            if dn > rng * wick_r and taker_delta[i] < 0:
                out[i] = 1
            elif up > rng * wick_r and taker_delta[i] > 0:
                out[i] = -1
    return out