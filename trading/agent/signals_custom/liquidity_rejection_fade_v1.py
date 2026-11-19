def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=max(highs[i-lb:i])-min(lows[i-lb:i])
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])
        if body<=0:continue
        shd=0
        if closes[i]>closes[i-1]:shd=lows[i]-min(closes[i],closes[i-1])
        else:shd=max(closes[i],closes[i-1])-highs[i]
        if shd>body*wr and closes[i]>closes[i-1] and shd>rng*0.15:out[i]=1
        elif shd>body*wr and closes[i]<closes[i-1] and shd>rng*0.15:out[i]=-1
    return out