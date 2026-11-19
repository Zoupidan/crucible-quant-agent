def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1])
        if body<=0:body=highs[i]-lows[i]
        if body<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        mid=sum(closes[i-lb+1:i+1])/lb
        if dn>body*wr and closes[i]>mid:out[i]=1
        elif up>body*wr and closes[i]<mid:out[i]=-1
    return out