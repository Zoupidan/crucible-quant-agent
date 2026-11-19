def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lb']); mult=float(p['vol_mult']); cvd_thr=float(p['cvd_thr'])
    n=len(closes); out=[0]*n
    for i in range(lb, n):
        avg_rng=sum(highs[j]-lows[j] for j in range(i-lb+1,i+1))/lb
        rng=highs[i]-lows[i]
        if avg_rng<=0: continue
        td=taker_delta[i]
        if rng>mult*avg_rng and closes[i]>closes[i-1] and td>0 and cvd_norm[i]>cvd_thr: out[i]=1
        elif rng>mult*avg_rng and closes[i]<closes[i-1] and td<0 and cvd_norm[i]<-cvd_thr: out[i]=-1
    return out