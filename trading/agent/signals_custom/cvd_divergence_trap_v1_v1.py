def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); div_thresh = float(p['div_thresh']); vol_mult = float(p['vol_mult'])
    out = [0] * len(closes)
    for i in range(lb, len(closes)):
        ph = max(highs[i-lb:i]); pl = min(lows[i-lb:i])
        cvd_now = cvd_norm[i]; cvd_prev = cvd_norm[i-lb]
        vol_now = volumes[i]; vol_avg = sum(volumes[i-lb:i]) / lb
        if highs[i] > ph and cvd_now < cvd_prev - div_thresh and vol_now > vol_avg * vol_mult:
            out[i] = -1
        elif lows[i] < pl and cvd_now > cvd_prev + div_thresh and vol_now > vol_avg * vol_mult:
            out[i] = 1
    return out