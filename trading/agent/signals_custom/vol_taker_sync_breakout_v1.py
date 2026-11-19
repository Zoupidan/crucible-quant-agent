def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);mult=float(p['vol_mult']);n=len(closes);out=[0]*n
    for i in range(lb,n):
        vol_ma=sum(volumes[i-lb:i])/lb
        if vol_ma<=0:continue
        vol_ratio=volumes[i]/vol_ma
        if vol_ratio<mult:continue
        if abs(taker_delta[i])>0 and cvd_norm[i]*taker_delta[i]>0:
            if taker_delta[i]>0 and closes[i]>highs[i-1]:out[i]=1
            elif taker_delta[i]<0 and closes[i]<lows[i-1]:out[i]=-1
    return out