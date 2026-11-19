def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=float(p['delta_ratio']);out=[0]*len(closes);run=0
    for i in range(len(closes)):
        run+=volumes[i]
        if i>=lb:run-=volumes[i-lb]
        if i<lb:continue
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i]);vavg=run/lb;d=taker_delta[i]
        if highs[i]>hi and d>k*vavg:out[i]=1
        elif lows[i]<lo and d<-k*vavg:out[i]=-1
    return out