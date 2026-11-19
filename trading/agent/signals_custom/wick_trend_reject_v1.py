def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=highs[i]-lows[i]
        if body<=0:continue
        up=highs[i]-max(closes[i],closes[i-1]);dn=min(closes[i],closes[i-1])-lows[i]
        if closes[i]>closes[i-lb] and dn>body*wr:out[i]=1
        elif closes[i]<closes[i-lb] and up>body*wr:out[i]=-1
    return out