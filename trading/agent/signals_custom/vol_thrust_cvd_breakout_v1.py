def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); vm = float(p['vol_mult']); cthr = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        vol_avg = sum(volumes[i-lb:i])/lb
        if volumes[i] > vol_avg*vm:
            if highs[i] > max(highs[i-lb:i]) and cvd_norm[i] > cthr: out[i] = 1
            elif lows[i] < min(lows[i-lb:i]) and cvd_norm[i] < -cthr: out[i] = -1
    return out