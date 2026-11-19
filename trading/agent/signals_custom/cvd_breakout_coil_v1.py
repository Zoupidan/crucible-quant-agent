def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vt=float(p['vol_mult']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i]);va=sum(volumes[i-lb:i])/lb
        if highs[i]>hi and volumes[i]>va*vt and cvd_norm[i]>ct:out[i]=1
        elif lows[i]<lo and volumes[i]>va*vt and cvd_norm[i]<-ct:out[i]=-1
    return out