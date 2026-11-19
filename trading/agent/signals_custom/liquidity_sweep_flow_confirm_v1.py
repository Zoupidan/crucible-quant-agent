def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);lb=int(p['lookback']);vm=float(p['vol_mult'])
    out=[0]*n
    for i in range(lb+1,n):
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i])
        ma_vol=sum(volumes[i-lb:i])/lb
        if lows[i]<lo and closes[i]>lo and cvd_norm[i]>0 and volumes[i]>ma_vol*vm:out[i]=1
        elif highs[i]>hi and closes[i]<hi and cvd_norm[i]<0 and volumes[i]>ma_vol*vm:out[i]=-1
    return out