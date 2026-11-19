def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); div_thresh = float(p['div_thresh']); ema_len = int(p['ema_len'])
    out = [0] * len(closes)
    ema = [0.0] * len(closes)
    k = 2.0 / (ema_len + 1)
    for i in range(len(closes)):
        ema[i] = closes[i] * k + (ema[i-1] * (1-k) if i else closes[i])
    for i in range(lb, len(closes)):
        price_hh = max(highs[i-lb:i+1])
        price_ll = min(lows[i-lb:i+1])
        cvd_max = max(cvd_norm[i-lb:i+1])
        cvd_min = min(cvd_norm[i-lb:i+1])
        bear_div = highs[i] >= price_hh and cvd_norm[i] < cvd_max - div_thresh and closes[i] < ema[i]
        bull_div = lows[i] <= price_ll and cvd_norm[i] > cvd_min + div_thresh and closes[i] > ema[i]
        if bear_div: out[i] = -1
        elif bull_div: out[i] = 1
    return out