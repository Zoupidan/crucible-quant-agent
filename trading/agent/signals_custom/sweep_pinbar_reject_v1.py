def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=highs[i]-lows[i]
        if body<=0:continue
        ll=min(lows[i-lb:i]);hh=max(highs[i-lb:i])
        sd=lows[i]<ll and closes[i]>ll;su=highs[i]>hh and closes[i]<hh
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        if sd and dn>body*wr:out[i]=1
        elif su and up>body*wr:out[i]=-1
    return out