def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        o=closes[i-1];c=closes[i]
        dn=min(o,c)-lows[i];up=highs[i]-max(o,c)
        if dn>rng*wr and taker_delta[i]>0:out[i]=1
        elif up>rng*wr and taker_delta[i]<0:out[i]=-1
    return out