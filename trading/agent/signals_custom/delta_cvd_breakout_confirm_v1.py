def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n = int(p['lookback']); cvd_thr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(n, len(closes)):
        hi = max(highs[i-n:i]); lo = min(lows[i-n:i])
        if closes[i] > hi and taker_delta[i] > 0 and cvd_norm[i] > cvd_thr:
            out[i] = 1
        elif closes[i] < lo and taker_delta[i] < 0 and cvd_norm[i] < -cvd_thr:
            out[i] = -1
    return out