def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); dv_thr = float(p['delta_thr']); cvd_thr = float(p['cvd_thr'])
    out = [0] * len(closes)
    for i in range(lb, len(closes)):
        ph = max(highs[i-lb:i]); pl = min(lows[i-lb:i])
        price_nh = highs[i] > ph; price_nl = lows[i] < pl
        cvd_now = cvd_norm[i]; cvd_prev = cvd_norm[i-1] if i>0 else 0
        delta_now = taker_delta[i]
        if price_nh and cvd_now < cvd_prev - cvd_thr and delta_now < -dv_thr:
            out[i] = -1
        elif price_nl and cvd_now > cvd_prev + cvd_thr and delta_now > dv_thr:
            out[i] = 1
    return out