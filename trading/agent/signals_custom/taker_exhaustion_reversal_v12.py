def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);sm=float(p['spike_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg=sum(taker_delta[i-lb:i])/lb
        if avg==0:continue
        cur=taker_delta[i];rng=highs[i]-lows[i]
        if rng<=0:continue
        wu=highs[i]-max(closes[i],closes[i-1]);wd=min(closes[i],closes[i-1])-lows[i]
        if cur>abs(avg)*sm and wu>rng*0.6:out[i]=-1
        elif cur<-abs(avg)*sm and wd>rng*0.6:out[i]=1
    return out