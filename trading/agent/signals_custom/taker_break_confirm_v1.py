def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);tk=float(p['taker_frac']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        hh=max(highs[i-lb:i-1]);ll=min(lows[i-lb:i-1])
        tf=taker_delta[i]/volumes[i] if volumes[i]>0 else 0
        if highs[i]>hh and tf>tk and cvd_norm[i]>ct:out[i]=1
        elif lows[i]<ll and tf<-tk and cvd_norm[i]<-ct:out[i]=-1
    return out