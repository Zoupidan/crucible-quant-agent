def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1]);rng=highs[i]-lows[i]
        if body<=0 or rng<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        lowr=min(lows[i-lb:i]);highr=max(highs[i-lb:i])
        if dn>body*wr and lows[i]<=lowr*1.003 and cvd_norm[i]>-0.01:out[i]=1
        elif up>body*wr and highs[i]>=highr*0.997 and cvd_norm[i]<0.01:out[i]=-1
    return out