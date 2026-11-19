def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lb']); wr=float(p['wick_ratio']); cvd_thr=float(p['cvd_thr'])
    n=len(closes); out=[0]*n
    for i in range(lb, n):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        dn=min(closes[i],closes[i-1])-lows[i]; up=highs[i]-max(closes[i],closes[i-1])
        td=taker_delta[i]
        if dn>rng*wr and closes[i]>closes[i-lb] and td>0 and cvd_norm[i]>cvd_thr: out[i]=1
        elif up>rng*wr and closes[i]<closes[i-lb] and td<0 and cvd_norm[i]<-cvd_thr: out[i]=-1
    return out