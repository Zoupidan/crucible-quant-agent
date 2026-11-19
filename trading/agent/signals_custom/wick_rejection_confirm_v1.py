def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1]) if i>0 else 0
        rng=highs[i]-lows[i]
        if rng<=0:continue
        lower_shadow=min(closes[i],closes[i-1])-lows[i] if i>0 else closes[i]-lows[i]
        upper_shadow=highs[i]-max(closes[i],closes[i-1]) if i>0 else highs[i]-closes[i]
        if lower_shadow>rng*wr:
            if closes[i]>min(closes[i-lb:i]):out[i]=1
        elif upper_shadow>rng*wr:
            if closes[i]<max(closes[i-lb:i]):out[i]=-1
    return out