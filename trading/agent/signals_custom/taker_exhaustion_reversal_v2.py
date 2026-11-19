def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);z=float(p['z']);ct=float(p['cvd_th'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        s=taker_delta[i-lb:i];m=sum(s)/lb
        v=sum((x-m)**2 for x in s)/lb;sd=v**0.5
        if sd<=0:continue
        if taker_delta[i]<m-z*sd and lows[i]>lows[i-1] and cvd_norm[i]>ct:out[i]=1
        elif taker_delta[i]>m+z*sd and highs[i]<highs[i-1] and cvd_norm[i]<-ct:out[i]=-1
    return out