def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=highs[i]-lows[i]
        if body<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        sma=sum(closes[i-lb:i+1])/(lb+1)
        if dn>body*wr and closes[i]>sma:out[i]=1
        elif up>body*wr and closes[i]<sma:out[i]=-1
    return out