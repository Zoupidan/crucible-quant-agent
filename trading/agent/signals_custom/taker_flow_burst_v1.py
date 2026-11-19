def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vr=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i]);va=sum(volumes[i-lb:i])/lb
        if highs[i]>hh and taker_delta[i]>0 and volumes[i]>va*vr and cvd_norm[i]>0:out[i]=1
        elif lows[i]<ll and taker_delta[i]<0 and volumes[i]>va*vr and cvd_norm[i]<0:out[i]=-1
    return out