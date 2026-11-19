def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    fl=float(p['funding']); lb=int(p['lookback']); ext=float(p['extreme']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if fl>ext and cvd_norm[i]<-float(p['cvd_thr']):
            out[i]=1
        elif fl<-ext and cvd_norm[i]>float(p['cvd_thr']):
            out[i]=-1
    return out