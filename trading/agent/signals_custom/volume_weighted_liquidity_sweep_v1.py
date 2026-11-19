def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ph=max(highs[i-lb:i]);pl=min(lows[i-lb:i])
        body=highs[i]-lows[i]
        if body<=0:continue
        avg_vol=sum(volumes[max(0,i-lb):i])/lb if lb>0 else 1
        if volumes[i]<avg_vol*vm:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        if lows[i]<pl and dn>body*wr and closes[i]>pl:out[i]=1
        elif highs[i]>ph and up>body*wr and closes[i]<ph:out[i]=-1
    return out