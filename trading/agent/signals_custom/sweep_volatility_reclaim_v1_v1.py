def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    w=p.get('w',20);out=[0]*len(closes)
    for i in range(w,len(closes)-1):
        rng=max(highs[i-w:i])-min(lows[i-w:i])
        if rng<=0:continue
        up=max(highs[i-w:i]);lo=min(lows[i-w:i])
        if highs[i]>up and closes[i]<lo+(up-lo)*p.get('ret',0.5):out[i]=1
        elif lows[i]<lo and closes[i]>lo+(up-lo)*p.get('ret',0.5):out[i]=-1
    return out