def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=int(p['k']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=max(closes[i-k:i]);lo=min(closes[i-k:i])
        if closes[i]>hi and cvd_norm[i]<cvd_norm[i-k]:
            out[i]=-1
        elif closes[i]<lo and cvd_norm[i]>cvd_norm[i-k]:
            out[i]=1
    return out