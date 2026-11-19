def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        lo=min(lows[i-lb:i-1]);hi=max(highs[i-lb:i-1]);va=sum(volumes[i-lb:i])/lb
        if lows[i]<lo and closes[i]>lo and volumes[i]>va*vm and cvd_norm[i]>cvd_norm[i-1]:out[i]=1
        elif highs[i]>hi and closes[i]<hi and volumes[i]>va*vm and cvd_norm[i]<cvd_norm[i-1]:out[i]=-1
    return out