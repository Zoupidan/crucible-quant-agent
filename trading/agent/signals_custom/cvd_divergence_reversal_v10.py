def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        ph=max(highs[i-n:i]);pl=min(lows[i-n:i])
        if highs[i]>ph and cvd_norm[i]<min(cvd_norm[i-n:i]):out[i]=-1
        elif lows[i]<pl and cvd_norm[i]>max(cvd_norm[i-n:i]):out[i]=1
    return out