def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n = int(p['lookback'])
    out = [0]*len(closes)
    for i in range(n, len(closes)):
        bi=i-n
        for j in range(i-n,i):
            if highs[j]>highs[bi]: bi=j
        if highs[i]>highs[bi] and cvd_norm[i]<cvd_norm[bi]: out[i]=-1
        bj=i-n
        for j in range(i-n,i):
            if lows[j]<lows[bj]: bj=j
        if lows[i]<lows[bj] and cvd_norm[i]>cvd_norm[bj]: out[i]=1
    return out