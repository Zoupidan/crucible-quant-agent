def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); dv_th = float(p['div_thresh']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        ph = max(highs[i-lb:i]); pl = min(lows[i-lb:i])
        cvd_now = cvd_norm[i]; cvd_prev = max(cvd_norm[i-lb:i]) if closes[i] > ph else min(cvd_norm[i-lb:i])
        if closes[i] > ph and cvd_now < cvd_prev - dv_th: out[i] = -1
        elif closes[i] < pl and cvd_now > cvd_prev + dv_th: out[i] = 1
    return out