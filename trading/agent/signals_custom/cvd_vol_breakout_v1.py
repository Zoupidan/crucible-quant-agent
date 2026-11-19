def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vr=float(p['vol_ratio']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i]);va=sum(volumes[i-lb:i])/lb
        if closes[i]>hh and volumes[i]>va*vr and cvd_norm[i]>ct:out[i]=1
        elif closes[i]<ll and volumes[i]>va*vr and cvd_norm[i]<-ct:out[i]=-1
    return out