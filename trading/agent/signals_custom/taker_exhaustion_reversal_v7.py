def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    k=int(p['bars']); wr=float(p['wick']); out=[0]*len(closes)
    for i in range(k+1,len(closes)):
        decl=True; inc=True
        for j in range(i-k+1,i+1):
            if closes[j]>=closes[j-1]: decl=False
            if closes[j]<=closes[j-1]: inc=False
        rng=highs[i]-lows[i]
        if rng<=0: continue
        lw=lows[i]-min(closes[i],closes[i-1]); uw=max(closes[i],closes[i-1])-highs[i]
        if decl and lows[i]<lows[i-1] and lw>rng*wr and taker_delta[i]>0: out[i]=1
        elif inc and highs[i]>highs[i-1] and uw>rng*wr and taker_delta[i]<0: out[i]=-1
    return out