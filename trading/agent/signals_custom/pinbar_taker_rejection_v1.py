def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);kt=float(p['delta_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1]);rng=highs[i]-lows[i]
        if rng<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        if dn>rng*wr and dn>body*wr and closes[i]>closes[i-lb] and taker_delta[i]>kt:out[i]=1
        elif up>rng*wr and up>body*wr and closes[i]<closes[i-lb] and taker_delta[i]<-kt:out[i]=-1
    return out