def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);out=[0]*len(closes)
    for i in range(2*n,len(closes)):
        ph=max(closes[i-n:i-1]);pl=min(closes[i-n:i-1])
        cph=max(cvd_norm[i-n:i-1]);cpl=min(cvd_norm[i-n:i-1])
        if closes[i]>ph and cvd_norm[i]<cph:out[i]=-1
        elif closes[i]<pl and cvd_norm[i]>cpl:out[i]=1
    return out