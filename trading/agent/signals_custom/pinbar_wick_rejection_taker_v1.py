def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); wr=float(p['wick_ratio'])
    out=[0]*len(closes)
    for i in range(1,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        up=highs[i]-max(closes[i],closes[i-1])
        dn=min(closes[i],closes[i-1])-lows[i]
        body=abs(closes[i]-closes[i-1])
        if dn>wr*up and body<rng*0.4 and taker_delta[i]>0: out[i]=1
        elif up>wr*dn and body<rng*0.4 and taker_delta[i]<0: out[i]=-1
    return out