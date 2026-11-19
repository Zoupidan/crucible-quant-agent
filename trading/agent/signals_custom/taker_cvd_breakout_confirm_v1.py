def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback'])
    thr = float(p['threshold'])
    out = [0] * len(closes)
    for i in range(lb, len(closes)):
        if closes[i] > max(closes[i-lb:i]) and cvd_norm[i] > thr:
            out[i] = 1
        elif closes[i] < min(closes[i-lb:i]) and cvd_norm[i] < -thr:
            out[i] = -1
    return out