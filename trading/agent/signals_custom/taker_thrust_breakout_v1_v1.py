def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);m=float(p['td_mult']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        hh=max(highs[i-n:i]);ll=min(lows[i-n:i]);base=abs(sum(taker_delta[i-n:i])/n)
        if highs[i]>hh and taker_delta[i]>m*base and cvd_norm[i]>0:out[i]=1
        elif lows[i]<ll and taker_delta[i]<-m*base and cvd_norm[i]<0:out[i]=-1
    return out