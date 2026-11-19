def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);pt=float(p['proximity']);n=len(closes);out=[0]*n
    avg_vol=[0.0]*n
    for i in range(1,n):avg_vol[i]=avg_vol[i-1]*0.9+volumes[i]*0.1
    for i in range(lb,n):
        if avg_vol[i]<=0:continue
        vol_ratio=volumes[i]/avg_vol[i]
        if vol_ratio<vm:continue
        ma=sum(closes[i-lb:i])/lb
        rng=highs[i]-lows[i] if highs[i]>lows[i] else 1e-10
        dist=(closes[i]-ma)/rng
        if abs(dist)<pt:
            wick_up=highs[i]-max(closes[i],closes[i-1])
            wick_dn=min(closes[i],closes[i-1])-lows[i]
            if dist<0 and wick_up>0.5*rng and closes[i]>ma:out[i]=1
            elif dist>0 and wick_dn>0.5*rng and closes[i]<ma:out[i]=-1
    return out