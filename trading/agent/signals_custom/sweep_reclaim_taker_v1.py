def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lb']); thr=float(p['sweep_thr']); cvd_thr=float(p['cvd_thr'])
    n=len(closes); out=[0]*n
    for i in range(lb+1, n):
        hi=max(highs[i-lb:i]); lo=min(lows[i-lb:i]); rng=hi-lo
        if rng<=0: continue
        if lows[i-1]<lo-thr*rng and closes[i]>min(closes[i-lb:i]) and taker_delta[i]>0 and cvd_norm[i]>cvd_thr: out[i]=1
        elif highs[i-1]>hi+thr*rng and closes[i]<max(closes[i-lb:i]) and taker_delta[i]<0 and cvd_norm[i]<-cvd_thr: out[i]=-1
    return out