def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vr=float(p['vol_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        vma=sum(volumes[i-lb:i])/lb
        if dn>rng*wr and volumes[i]>vma*vr and closes[i]>closes[i-1]:out[i]=1
        if up>rng*wr and volumes[i]>vma*vr and closes[i]<closes[i-1]:out[i]=-1
    return out