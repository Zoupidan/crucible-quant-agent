def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        hh=max(highs[i-n:i-1]);ll=min(lows[i-n:i-1])
        if lows[i]<ll and closes[i]>ll and cvd_norm[i]>thr:out[i]=1
        elif highs[i]>hh and closes[i]<hh and cvd_norm[i]<-thr:out[i]=-1
    return out