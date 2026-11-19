def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        hh=max(highs[i-n:i]);ll=min(lows[i-n:i])
        if highs[i]>hh and cvd_norm[i]>thr and cvd_norm[i]>=cvd_norm[i-1]:out[i]=1
        elif lows[i]<ll and cvd_norm[i]<-thr and cvd_norm[i]<=cvd_norm[i-1]:out[i]=-1
    return out