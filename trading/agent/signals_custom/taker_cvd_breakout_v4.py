def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); vm=float(p['vol_mult']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    n=len(closes)
    for i in range(lb,n):
        hh=max(highs[i-lb:i]); ll=min(lows[i-lb:i]); va=sum(volumes[i-lb:i])/lb
        if volumes[i]>va*vm and highs[i]>hh and cvd_norm[i]>ct: out[i]=1
        elif volumes[i]>va*vm and lows[i]<ll and cvd_norm[i]<-ct: out[i]=-1
    return out