def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    trend_len = int(p['trend_len']); pullback_len = int(p['pullback_len'])
    cvd_trend_thresh = float(p['cvd_trend_thresh']); entry_thresh = float(p['entry_thresh'])
    out = [0] * len(closes)
    cvd_sma = [0.0] * len(closes)
    for i in range(len(closes)):
        if i < trend_len: cvd_sma[i] = sum(cvd_norm[:i+1]) / (i+1)
        else: cvd_sma[i] = cvd_sma[i-1] + (cvd_norm[i] - cvd_norm[i-trend_len]) / trend_len
    for i in range(trend_len + pullback_len, len(closes)):
        cvd_trending_up = cvd_sma[i] > cvd_trend_thresh and all(cvd_norm[j] > 0 for j in range(i-pullback_len, i+1))
        cvd_trending_dn = cvd_sma[i] < -cvd_trend_thresh and all(cvd_norm[j] < 0 for j in range(i-pullback_len, i+1))
        pullback_up = cvd_trending_up and min(cvd_norm[i-pullback_len:i+1]) < entry_thresh
        pullback_dn = cvd_trending_dn and max(cvd_norm[i-pullback_len:i+1]) > -entry_thresh
        if pullback_up: out[i] = 1
        elif pullback_dn: out[i] = -1
    return out