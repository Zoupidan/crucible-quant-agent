def signal(closes,highs,lows,volumes,p):
    n=len(closes);lb=int(p['lookback']);wr=float(p['wick_ratio']);cr=float(p['confirm_ratio']);out=[0]*n
    for i in range(lb+1,n):
        body=highs[i]-lows[i]
        if body<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        avg_v=sum(volumes[max(0,i-lb):i])/lb if lb>0 else volumes[i-1]
        if dn>body*wr and closes[i]>closes[i-1] and volumes[i]>avg_v*cr:out[i]=1
        elif up>body*wr and closes[i]<closes[i-1] and volumes[i]>avg_v*cr:out[i]=-1
    return out