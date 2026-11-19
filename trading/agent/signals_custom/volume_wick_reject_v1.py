def signal(closes,highs,lows,volumes,p):
    n=len(closes);lb=int(p['lookback']);wr=float(p['wick_ratio']);vr=float(p['vol_ratio'])
    out=[0]*n
    for i in range(lb+1,n):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        ma_vol=sum(volumes[i-lb:i])/lb
        if dn>rng*wr and volumes[i]>ma_vol*vr:out[i]=1
        elif up>rng*wr and volumes[i]>ma_vol*vr:out[i]=-1
    return out