def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); div_thresh = float(p['div_thresh']); vol_mult = float(p['vol_mult'])
    n = len(closes); out = [0]*n
    for i in range(lb, n):
        # Price new high/low
        ph = max(highs[i-lb:i]); pl = min(lows[i-lb:i])
        # CVD & taker_delta rolling
        cvd_now = cvd_norm[i]; cvd_prev = cvd_norm[i-1] if i>0 else 0
        td_now = taker_delta[i]; td_prev = taker_delta[i-1] if i>0 else 0
        # Volume confirmation
        avg_vol = sum(volumes[i-lb:i])/lb
        vol_ok = volumes[i] > avg_vol * vol_mult
        # Long: price new high but CVD & taker_delta both lower (divergence)
        if highs[i] > ph and cvd_now < cvd_prev - div_thresh and td_now < td_prev - div_thresh and vol_ok:
            out[i] = -1
        # Short: price new low but CVD & taker_delta both higher
        elif lows[i] < pl and cvd_now > cvd_prev + div_thresh and td_now > td_prev + div_thresh and vol_ok:
            out[i] = 1
    return out