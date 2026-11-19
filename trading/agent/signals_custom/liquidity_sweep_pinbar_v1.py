def signal(closes, highs, lows, volumes, p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        rlow=min(lows[i-lb:i]); rhigh=max(highs[i-lb:i]); body=highs[i]-lows[i]
        if body<=0: continue
        dn=min(closes[i],closes[i-1])-lows[i]; up=highs[i]-max(closes[i],closes[i-1])
        if lows[i]<rlow and closes[i]>rlow and dn>body*wr: out[i]=1
        elif highs[i]>rhigh and closes[i]<rhigh and up>body*wr: out[i]=-1
    return out