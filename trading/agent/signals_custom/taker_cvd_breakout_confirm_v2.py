def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['cvd_thresh']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        hh=max(highs[i-n:i-1]);ll=min(lows[i-n:i-1])
        if highs[i]>hh and cvd_norm[i]>thr and taker_delta[i]>0:out[i]=1
        elif lows[i]<ll and cvd_norm[i]<-thr and taker_delta[i]<0:out[i]=-1
    return out