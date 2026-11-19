def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); rm = float(p['range_mult']); ct = float(p['cvd_thr']); tt = float(p['taker_thr'])
    out = [0]*len(closes)
    for i in range(lb, len(closes)):
        rng = highs[i]-lows[i]; s = 0.0
        for j in range(i-lb, i): s += highs[j]-lows[j]
        avg = s/lb
        if avg <= 0: continue
        if rng > avg*rm:
            if cvd_norm[i] > ct and taker_delta[i] > tt: out[i] = 1
            elif cvd_norm[i] < -ct and taker_delta[i] < -tt: out[i] = -1
    return out