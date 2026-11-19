def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['lookback']); wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(n,len(closes)):
        body=highs[i]-lows[i]
        if body<=0: continue
        dn=min(closes[i],closes[i-1])-lows[i]; up=highs[i]-max(closes[i],closes[i-1])
        if dn>body*wr and taker_delta[i]>0 and closes[i]>closes[i-n]: out[i]=1
        elif up>body*wr and taker_delta[i]<0 and closes[i]<closes[i-n]: out[i]=-1
    return out