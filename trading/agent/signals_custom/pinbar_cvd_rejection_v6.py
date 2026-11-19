def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    n=len(closes)
    for i in range(lb,n):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        c=closes[i]; o=closes[i-1]; body=abs(c-o)
        up=highs[i]-max(c,o); dn=min(c,o)-lows[i]
        if dn>body and dn>rng*wr and c>closes[i-lb] and cvd_norm[i]>ct: out[i]=1
        elif up>body and up>rng*wr and c<closes[i-lb] and cvd_norm[i]<-ct: out[i]=-1
    return out