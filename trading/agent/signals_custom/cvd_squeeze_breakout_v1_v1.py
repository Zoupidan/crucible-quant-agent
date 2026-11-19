def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    bb_len = int(p['bb_len']); bb_mult = float(p['bb_mult']); cvd_thresh = float(p['cvd_thresh'])
    out = [0] * len(closes)
    for i in range(bb_len, len(closes)):
        src = closes[i-bb_len:i]
        ma = sum(src) / bb_len
        std = (sum((x - ma) ** 2 for x in src) / bb_len) ** 0.5
        upper = ma + bb_mult * std; lower = ma - bb_mult * std
        width = (upper - lower) / ma
        cvd_now = cvd_norm[i]; cvd_avg = sum(cvd_norm[i-bb_len:i]) / bb_len
        if width < float(p['width_pctl']) and volumes[i] > sum(volumes[i-bb_len:i]) / bb_len * 1.3:
            if closes[i] > upper and cvd_now > cvd_avg + cvd_thresh:
                out[i] = 1
            elif closes[i] < lower and cvd_now < cvd_avg - cvd_thresh:
                out[i] = -1
    return out