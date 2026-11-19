def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        pmin=min(closes[i-n:i]);pmax=max(closes[i-n:i])
        cmin=min(cvd_norm[i-n:i]);cmax=max(cvd_norm[i-n:i])
        if closes[i]<pmin and cvd_norm[i]>cmin:out[i]=1
        elif closes[i]>pmax and cvd_norm[i]<cmax:out[i]=-1
    return out