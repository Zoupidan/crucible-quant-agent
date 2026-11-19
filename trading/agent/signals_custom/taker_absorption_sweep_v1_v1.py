def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); td_thresh = float(p['td_thresh']); cv_thresh = float(p['cv_thresh'])
    out = [0] * len(closes)
    vol_ma = [0.0] * len(closes)
    for i in range(len(closes)):
        if i == 0:
            vol_ma[i] = volumes[i]
        else:
            vol_ma[i] = (vol_ma[i-1] * (lb - 1) + volumes[i]) / lb
    for i in range(lb, len(closes)):
        if volumes[i] < vol_ma[i] * 1.5:
            continue
        td_abs = abs(taker_delta[i])
        cvd_abs = abs(cvd_norm[i])
        body = abs(closes[i] - closes[i-1])
        rng = highs[i] - lows[i]
        if rng <= 0:
            continue
        if td_abs > td_thresh and cvd_abs < cv_thresh and body / rng < 0.3:
            if taker_delta[i] > 0 and closes[i] > closes[i-1]:
                out[i] = 1
            elif taker_delta[i] < 0 and closes[i] < closes[i-1]:
                out[i] = -1
    return out