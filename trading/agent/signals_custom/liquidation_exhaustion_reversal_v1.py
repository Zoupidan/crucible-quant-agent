def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vm=float(p['vol_mult']);n=len(closes);out=[0]*n
    for i in range(lb+1,n):
        body=max(highs[i]-lows[i],1e-10);lower=min(closes[i],closes[i-1])-lows[i];upper=highs[i]-max(closes[i],closes[i-1])
        rng=highs[i]-lows[i];vma=sum(volumes[i-lb:i])/lb
        if lower>body*wr and volumes[i]>vma*vm and rng>0 and (closes[i]-lows[i])/rng>=0.4:out[i]=1
        elif upper>body*wr and volumes[i]>vma*vm and rng>0 and (highs[i]-closes[i])/rng>=0.4:out[i]=-1
    return out