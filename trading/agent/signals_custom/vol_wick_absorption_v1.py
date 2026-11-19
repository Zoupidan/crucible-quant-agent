def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vavg=sum(volumes[i-lb:i])/lb;rng=highs[i]-lows[i]
        if rng<=0 or vavg<=0:continue
        up=highs[i]-max(closes[i],closes[i-1]);dn=min(closes[i],closes[i-1])-lows[i]
        if volumes[i]>vavg*vm:
            if dn>rng*wr:out[i]=1
            elif up>rng*wr:out[i]=-1
    return out