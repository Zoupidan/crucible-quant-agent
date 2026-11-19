def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); hi = float(p['high_thresh']); lo = float(p['low_thresh'])
    out = [0] * len(closes)
    for i in range(lb, len(closes)):
        cvd_avg = sum(cvd_norm[j] for j in range(i-lb, i)) / lb
        cvd_std = (sum((cvd_norm[j] - cvd_avg)**2 for j in range(i-lb, i)) / lb) ** 0.5
        if cvd_std < 0.05: continue
        z = (cvd_norm[i] - cvd_avg) / cvd_std
        mom = (closes[i] - closes[i-lb]) / closes[i-lb]
        if z > hi and mom > 0:
            out[i] = 1
        elif z < lo and mom < 0:
            out[i] = -1
    return out