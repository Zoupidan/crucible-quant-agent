def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1])
        if body<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        rng=max(hi-l for hi,l in zip(highs[i-lb:i],lows[i-lb:i]))
        if dn>body*wr and closes[i]>sum(closes[i-lb:i])/lb and (closes[i]-lows[i])>rng*0.05:out[i]=1
        elif up>body*wr and closes[i]<sum(closes[i-lb:i])/lb and (highs[i]-closes[i])>rng*0.05:out[i]=-1
    return out