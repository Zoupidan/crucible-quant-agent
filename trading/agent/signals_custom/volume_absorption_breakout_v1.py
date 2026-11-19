def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    L = int(p['lookback']); mul = float(p['vol_mul']); thr = float(p['cvd_thr'])
    out = [0]*len(closes)
    for i in range(L, len(closes)):
        vavg = sum(volumes[i-L+1:i+1])/L
        if vavg <= 0 or volumes[i] < mul*vavg: continue
        rng = highs[i]-lows[i]
        if rng <= 0 or abs(closes[i]-closes[i-1]) > 0.5*rng: continue
        mid = (highs[i]+lows[i])/2
        if cvd_norm[i] > thr and closes[i] >= mid: out[i] = 1
        elif cvd_norm[i] < -thr and closes[i] <= mid: out[i] = -1
    return out