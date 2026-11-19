def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    N=int(p['N']); w=float(p['wick']); cth=float(p['cvd_thr'])
    out=[0]*len(closes); n=len(closes)
    for i in range(N+1,n):
        hh=max(highs[i-k] for k in range(1,N+1)); ll=min(lows[i-k] for k in range(1,N+1))
        rng=highs[i]-lows[i]
        if rng<=0: continue
        up=highs[i]-max(closes[i],closes[i-1]); dn=min(closes[i],closes[i-1])-lows[i]
        if lows[i]<ll and dn>rng*w and cvd_norm[i]>cth: out[i]=1
        elif highs[i]>hh and up>rng*w and cvd_norm[i]<-cth: out[i]=-1
    return out