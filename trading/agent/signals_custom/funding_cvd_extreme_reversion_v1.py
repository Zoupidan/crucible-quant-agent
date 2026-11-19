def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); fd_th = float(p['funding_thresh']); cvd_th = float(p['cvd_thresh']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        funding_proxy = (closes[i] - closes[i-1]) / closes[i-1] * 100
        if funding_proxy > fd_th and cvd_norm[i] > cvd_th: out[i] = -1
        elif funding_proxy < -fd_th and cvd_norm[i] < -cvd_th: out[i] = 1
    return out