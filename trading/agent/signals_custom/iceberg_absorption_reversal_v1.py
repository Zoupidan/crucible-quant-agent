def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); vm = float(p['vol_mult']); rt = float(p['range_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        body = highs[i] - lows[i]
        vmean = sum(volumes[i-lb:i]) / lb
        if volumes[i] > vmean * vm and body <= closes[i] * rt:
            if taker_delta[i] > 0 and taker_delta[i-1] < 0:
                out[i] = 1
            elif taker_delta[i] < 0 and taker_delta[i-1] > 0:
                out[i] = -1
    return out