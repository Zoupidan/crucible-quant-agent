def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    ema_fast = int(p['ema_fast']); ema_slow = int(p['ema_slow']); cvd_thresh = float(p['cvd_thresh'])
    out = [0] * len(closes)
    ema_f = [0.0] * len(closes)
    ema_s = [0.0] * len(closes)
    kf = 2.0 / (ema_fast + 1)
    ks = 2.0 / (ema_slow + 1)
    for i in range(len(closes)):
        if i == 0:
            ema_f[i] = closes[i]
            ema_s[i] = closes[i]
        else:
            ema_f[i] = closes[i] * kf + ema_f[i-1] * (1 - kf)
            ema_s[i] = closes[i] * ks + ema_s[i-1] * (1 - ks)
    for i in range(ema_slow, len(closes)):
        if cvd_norm[i] == 0:
            continue
        trend_up = ema_f[i] > ema_s[i]
        trend_down = ema_f[i] < ema_s[i]
        pullback_long = trend_up and closes[i] <= ema_f[i] * 1.002 and closes[i] >= ema_s[i] * 0.998
        pullback_short = trend_down and closes[i] >= ema_f[i] * 0.998 and closes[i] <= ema_s[i] * 1.002
        if pullback_long and cvd_norm[i] > cvd_thresh and taker_delta[i] > 0:
            out[i] = 1
        elif pullback_short and cvd_norm[i] < -cvd_thresh and taker_delta[i] < 0:
            out[i] = -1
    return out