def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb+1, len(closes)):
        rlow=min(lows[i-lb:i])
        if lows[i-1]<rlow and closes[i]>lows[i-1] and cvd_norm[i]>cvd_norm[i-1] and taker_delta[i]>0: out[i]=1
        rhigh=max(highs[i-lb:i])
        if highs[i-1]>rhigh and closes[i]<highs[i-1] and cvd_norm[i]<cvd_norm[i-1] and taker_delta[i]<0: out[i]=-1
    return out