def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);out=[0]*n
    if 'funding' not in p:return out
    fr=p['funding'];th=float(p['threshold']);lb=int(p['lookback'])
    if len(fr)!=n:return out
    for i in range(lb,n):
        fr_avg=sum(fr[i-lb:i])/lb
        if fr_avg>th and cvd_norm[i]<cvd_norm[i-lb]:out[i]=-1
        elif fr_avg<-th and cvd_norm[i]>cvd_norm[i-lb]:out[i]=1
    return out