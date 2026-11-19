def signal(closes, highs, lows, volumes, p):
    n=int(p['swing']); wr=float(p['wick_ratio'])
    out=[0]*len(closes)
    for i in range(n, len(closes)):
        lo=min(lows[i-n:i]); hi=max(highs[i-n:i])
        body=highs[i]-lows[i]
        if body<=0: continue
        if lows[i]<lo and (min(closes[i],closes[i-1])-lows[i])>body*wr and closes[i]>lo: out[i]=1
        elif highs[i]>hi and (highs[i]-max(closes[i],closes[i-1]))>body*wr and closes[i]<hi: out[i]=-1
    return out