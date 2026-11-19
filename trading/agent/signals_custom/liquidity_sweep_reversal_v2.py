def signal(closes, highs, lows, volumes, p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]); ll=min(lows[i-lb:i]); body=highs[i]-lows[i]
        if body<=0: continue
        up=highs[i]-max(closes[i],closes[i-1]); dn=min(closes[i],closes[i-1])-lows[i]
        if highs[i]>hh and closes[i]<hh and dn>body*wr: out[i]=-1
        elif lows[i]<ll and closes[i]>ll and up>body*wr: out[i]=1
    return out