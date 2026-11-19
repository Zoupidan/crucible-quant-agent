def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);wq=float(p['width_q']);ct=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(2*n,len(closes)):
        m1=i-n;m0=i-2*n
        s=sum(closes[m0:m1])/n;sd=(sum((c-s)*(c-s) for c in closes[m0:m1])/n)**0.5
        s2=sum(closes[m1:i])/n;sd2=(sum((c-s2)*(c-s2) for c in closes[m1:i])/n)**0.5
        if sd<=0 or sd2/sd>=wq:continue
        hh=max(highs[m1:i]);ll=min(lows[m1:i])
        if highs[i]>hh and cvd_norm[i]>ct:out[i]=1
        elif lows[i]<ll and cvd_norm[i]<-ct:out[i]=-1
    return out