def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['lookback']); out=[0]*len(closes)
    for i in range(n,len(closes)):
        lo=min(lows[i-n:i]); hi=max(highs[i-n:i])
        if lows[i]<=lo and cvd_norm[i]>cvd_norm[i-n//2] and taker_delta[i]>0: out[i]=1
        elif highs[i]>=hi and cvd_norm[i]<cvd_norm[i-n//2] and taker_delta[i]<0: out[i]=-1
    return out