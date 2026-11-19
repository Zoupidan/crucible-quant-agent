def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); div_thresh = float(p['div_thresh']); ema_len = int(p['ema_len'])
    out = [0] * len(closes)
    ema = [0.0] * len(closes)
    k = 2.0 / (ema_len + 1)
    for i in range(len(closes)):
        if i == 0:
            ema[i] = closes[i]
        else:
            ema[i] = closes[i] * k + ema[i-1] * (1 - k)
    for i in range(lb, len(closes)):
        if cvd_norm[i] == 0:
            continue
        price_hh = max(highs[i-lb:i+1])
        price_ll = min(lows[i-lb:i+1])
        cvd_hh = max(cvd_norm[i-lb:i+1])
        cvd_ll = min(cvd_norm[i-lb:i+1])
        if highs[i] >= price_hh and cvd_norm[i] <= cvd_hh - div_thresh and closes[i] < ema[i]:
            out[i] = -1
        elif lows[i] <= price_ll and cvd_norm[i] >= cvd_ll + div_thresh and closes[i] > ema[i]:
            out[i] = 1
    return out