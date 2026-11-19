def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); vol_mult = float(p['volume_mult']); delta_thresh = float(p['delta_threshold']); out = [0] * len(closes)
    for i in range(lb, len(closes)):
        vol_avg = sum(volumes[i-lb:i]) / lb
        td_abs = abs(taker_delta[i])
        price_break_up = closes[i] > max(highs[i-lb:i])
        price_break_dn = closes[i] < min(lows[i-lb:i])
        vol_surge = volumes[i] > vol_avg * vol_mult
        delta_surge_long = taker_delta[i] > td_abs * delta_thresh
        delta_surge_short = taker_delta[i] < -td_abs * delta_thresh
        if price_break_up and vol_surge and delta_surge_long: out[i] = 1
        elif price_break_dn and vol_surge and delta_surge_short: out[i] = -1
    return out