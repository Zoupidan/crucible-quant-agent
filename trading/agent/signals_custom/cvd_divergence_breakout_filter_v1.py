def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); div_th = float(p['div_thresh']); conf = int(p['confirm_bars'])
    out = [0] * len(closes)
    for i in range(lb + conf, len(closes)):
        ph = max(highs[i-lb:i]); pl = min(lows[i-lb:i])
        cvd_now = cvd_norm[i]; cvd_prev = cvd_norm[i-conf]
        if closes[i] > ph and cvd_now < cvd_prev - div_th:
            out[i] = -1
        elif closes[i] < pl and cvd_now > cvd_prev + div_th:
            out[i] = 1
    return out