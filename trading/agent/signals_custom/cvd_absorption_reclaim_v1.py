def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);df=float(p['delta_frac']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        if dn>rng*wr and taker_delta[i]>df*volumes[i] and cvd_norm[i]>cvd_norm[i-1]:out[i]=1
        elif up>rng*wr and taker_delta[i]<-df*volumes[i] and cvd_norm[i]<cvd_norm[i-1]:out[i]=-1
    return out