def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);cvdm=float(p['cvd_thr']);takf=float(p['taker_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1]);rng=highs[i]-lows[i]
        if rng<=0:continue
        ret=(closes[i]-closes[i-lb])/closes[i-lb]
        if ret<-0.02 and cvd_norm[i]<-cvdm and taker_delta[i]<-takf*abs(volumes[i]) and body/rng<0.35:out[i]=1
        elif ret>0.02 and cvd_norm[i]>cvdm and taker_delta[i]>takf*abs(volumes[i]) and body/rng<0.35:out[i]=-1
    return out