def signal(closes, highs, lows, volumes, p):
    vl=int(p['vol_lookback']); mult=float(p['vol_mult']); wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(vl, len(closes)):
        vavg=sum(volumes[i-vl:i])/vl
        if volumes[i] <= vavg*mult: continue
        body=highs[i]-lows[i]
        if body<=0: continue
        dn=min(closes[i], closes[i-1])-lows[i]; up=highs[i]-max(closes[i], closes[i-1])
        if dn>body*wr: out[i]=1
        elif up>body*wr: out[i]=-1
    return out