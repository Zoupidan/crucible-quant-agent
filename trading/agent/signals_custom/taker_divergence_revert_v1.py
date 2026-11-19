def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); thr=float(p['thr']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        ph=highs[i]; pl=lows[i]; pi=i; li=i
        for j in range(i-lb, i):
            if highs[j]>ph: ph=highs[j]; pi=j
            if lows[j]<pl: pl=lows[j]; li=j
        if highs[i]>ph and cvd_norm[i]<cvd_norm[pi]-thr: out[i]=-1
        elif lows[i]<pl and cvd_norm[i]>cvd_norm[li]+thr: out[i]=1
    return out