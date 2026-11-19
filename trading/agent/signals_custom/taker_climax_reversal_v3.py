def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);tr=float(p['taker_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0 or volumes[i]<=0:continue
        up=highs[i]-max(closes[i],closes[i-1]);dn=min(closes[i],closes[i-1])-lows[i]
        tratio=taker_delta[i]/volumes[i]
        if dn>rng*wr and tratio>tr:out[i]=1
        elif up>rng*wr and tratio<-tr:out[i]=-1
    return out