def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['bb_lookback']);n=len(closes);out=[0]*n;co=int(p['cooldown']);ti=0
    m=int(p['atr_ma_len']);cv=int(p['cvd_win'])
    atr=[0.0]*n
    for i in range(1,n):tr=max(highs[i]-lows[i],abs(highs[i]-closes[i-1]),abs(lows[i]-closes[i-1]));atr[i]=(atr[i-1]*(m-1)+tr)/m
    cs=0.0
    for i in range(n):
        h=max(highs[i-lb:i]) if i>=lb else max(highs[:i+1]);lo=min(lows[i-lb:i]) if i>=lb else min(lows[:i+1])
        rng=h-lo;am=max(atr[i],1e-9);sq=rng/am;cs+=taker_delta[i]
        if i>=cv:cs-=taker_delta[i-cv]
        cr=cs/(cv+1)
        if i>=lb and sq<0.6 and cr>0 and closes[i]>closes[i-1] and i-ti>=co:out[i]=1;ti=i
        elif i>=lb and sq<0.6 and cr<0 and closes[i]<closes[i-1] and i-ti>=co:out[i]=-1;ti=i
    return out