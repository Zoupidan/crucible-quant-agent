def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); ext = float(p['extreme_threshold']); rev = float(p['reversion_strength']); out = [0] * len(closes)
    for i in range(lb, len(closes)):
        cvd_now = cvd_norm[i]; cvd_prev = cvd_norm[i-1]
        price_up = closes[i] > closes[i-lb]; price_down = closes[i] < closes[i-lb]
        cvd_extreme_long = cvd_now > ext and cvd_prev > ext
        cvd_extreme_short = cvd_now < -ext and cvd_prev < -ext
        momentum_fade = abs(taker_delta[i]) < abs(taker_delta[i-1]) * rev
        if price_up and cvd_extreme_short and momentum_fade: out[i] = 1
        elif price_down and cvd_extreme_long and momentum_fade: out[i] = -1
    return out