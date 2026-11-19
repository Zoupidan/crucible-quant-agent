def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n = int(p['lookback']); dt = float(p['div_thr']); out = [0]*len(closes)
    for i in range(n, len(closes)):
        win = closes[i-n:i]
        pk = win.index(max(win)); pk_idx = i-n+pk
        if closes[i] > closes[pk_idx] and cvd_norm[i] < cvd_norm[pk_idx]-dt:
            out[i] = -1
        pk2 = win.index(min(win)); pk2_idx = i-n+pk2
        if closes[i] < closes[pk2_idx] and cvd_norm[i] > cvd_norm[pk2_idx]+dt:
            out[i] = 1
    return out