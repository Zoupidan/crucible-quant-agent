def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); vm = float(p['vol_mult']); dt = float(p['delta_thr']); ct = float(p['cvd_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        vmean = sum(volumes[i-lb:i]) / lb
        if volumes[i] > vmean * vm:
            if taker_delta[i] > dt * vmean and cvd_norm[i] > ct:
                out[i] = 1
            elif taker_delta[i] < -dt * vmean and cvd_norm[i] < -ct:
                out[i] = -1
    return out