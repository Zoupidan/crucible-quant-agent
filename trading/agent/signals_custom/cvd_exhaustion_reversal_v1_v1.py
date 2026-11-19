def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); ext_thresh = float(p['ext_thresh']); revert_thresh = float(p['revert_thresh'])
    out = [0] * len(closes)
    for i in range(lb, len(closes)):
        cvd_max = max(cvd_norm[i-lb:i]); cvd_min = min(cvd_norm[i-lb:i])
        cvd_now = cvd_norm[i]; price_chg = closes[i] - closes[i-1]
        if cvd_now > ext_thresh and cvd_now < cvd_max - revert_thresh and price_chg < 0:
            out[i] = -1
        elif cvd_now < -ext_thresh and cvd_now > cvd_min + revert_thresh and price_chg > 0:
            out[i] = 1
    return out