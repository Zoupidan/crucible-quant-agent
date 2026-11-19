def signal(closes,highs,lows,volumes,p):
    n=len(closes);lb=int(p['lookback']);wr=float(p['wick_ratio']);vr=float(p['vol_confirm']);out=[0]*n
    for i in range(lb+1,n):
        body=highs[i]-lows[i]
        if body<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        avg_v=sum(volumes[max(0,i-lb):i])/lb
        if dn>body*wr and closes[i]>closes[i-1] and closes[i]>(highs[i]+lows[i])/2 and volumes[i]>avg_v*vr:out[i]=1
        elif up>body*wr and closes[i]<closes[i-1] and closes[i]<(highs[i]+lows[i])/2 and volumes[i]>avg_v*vr:out[i]=-1
    return out