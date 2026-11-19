def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    bb_lb = int(p['bb_lb']); squeeze_pct = float(p['squeeze_pct']); cvd_thresh = float(p['cvd_thresh'])
    n = len(closes); out = [0] * n
    sum_c = 0.0; sum_c2 = 0.0
    for i in range(n):
        sum_c += closes[i]; sum_c2 += closes[i] * closes[i]
        if i >= bb_lb:
            sum_c -= closes[i-bb_lb]; sum_c2 -= closes[i-bb_lb] * closes[i-bb_lb]
        if i < bb_lb: continue
        mean = sum_c / bb_lb; std = (sum_c2 / bb_lb - mean * mean) ** 0.5
        if std <= 0: continue
        bw = 4 * std / mean
        if bw < squeeze_pct:
            cvd_chg = cvd_norm[i] - cvd_norm[i-1] if i > 0 else 0
            if closes[i] > mean + 2 * std and cvd_chg > cvd_thresh and taker_delta[i] > 0:
                out[i] = 1
            elif closes[i] < mean - 2 * std and cvd_chg < -cvd_thresh and taker_delta[i] < 0:
                out[i] = -1
    return out