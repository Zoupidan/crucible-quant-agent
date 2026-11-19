def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); vol_pct = float(p['vol_pctile']); cvd_comp = float(p['cvd_compress']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        vol_ma = sum(volumes[i-lb:i]) / lb
        cvd_rng = max(cvd_norm[i-lb:i]) - min(cvd_norm[i-lb:i])
        if volumes[i] < vol_ma * vol_pct and cvd_rng < cvd_comp:
            if taker_delta[i] > 0 and closes[i] > closes[i-1]: out[i] = 1
            elif taker_delta[i] < 0 and closes[i] < closes[i-1]: out[i] = -1
    return out