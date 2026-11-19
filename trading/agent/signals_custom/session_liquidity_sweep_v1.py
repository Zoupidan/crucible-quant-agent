def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);pt=float(p['proximity']);sess=int(p['session_bars']);n=len(closes);out=[0]*n
    avg_vol=[0.0]*n
    for i in range(1,n):avg_vol[i]=avg_vol[i-1]*0.9+volumes[i]*0.1
    for i in range(max(lb,sess),n):
        if avg_vol[i]<=0:continue
        vol_ratio=volumes[i]/avg_vol[i]
        if vol_ratio<vm:continue
        hi=max(closes[i-lb:i]);lo=min(closes[i-lb:i])
        rng=hi-lo if hi>lo else 1e-10
        si=i%sess
        if si<=1 and closes[i]<lo+pt*rng and lows[i]<lo:out[i]=1
        elif si>=sess-2 and closes[i]>hi-pt*rng and highs[i]>hi:out[i]=-1
    return out