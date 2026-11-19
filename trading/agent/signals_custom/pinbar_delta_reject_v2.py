def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(1,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        body=abs(closes[i]-closes[i-1])
        dn=min(closes[i],closes[i-1])-lows[i]; up=highs[i]-max(closes[i],closes[i-1])
        if dn>body*wr and dn>rng*0.6 and taker_delta[i]>0: out[i]=1
        elif up>body*wr and up>rng*0.6 and taker_delta[i]<0: out[i]=-1
    return out