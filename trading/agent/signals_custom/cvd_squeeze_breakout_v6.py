def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);w=int(p['window']);m=float(p['mult']);thr=float(p['cvd_thr']);sq=float(p['squeeze'])
    out=[0]*n;sc=[0.0]*n;sqc=[0.0]*n
    for i in range(n):
        sc[i]=closes[i]+(sc[i-1] if i else 0.0);sqc[i]=closes[i]*closes[i]+(sqc[i-1] if i else 0.0)
    for i in range(w,n):
        a=i-w;sm=sc[i]-(sc[a-1] if a else 0.0);sm2=sqc[i]-(sqc[a-1] if a else 0.0)
        mean=sm/w;var=sm2/w-mean*mean
        if var<=0:continue
        sd=math.sqrt(var);band=(2*m*sd)/mean
        if band>sq:continue
        hh=max(closes[i-w:i]);ll=min(closes[i-w:i])
        if closes[i]>hh and cvd_norm[i]>thr:out[i]=1
        elif closes[i]<ll and cvd_norm[i]<-thr:out[i]=-1
    return out