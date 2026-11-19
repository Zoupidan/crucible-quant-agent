def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['cvd_thr']);mf=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        hi=max(highs[i-n:i]);lo=min(lows[i-n:i])
        if hi<=lo:continue
        vol=sum(volumes[i-n:i])/n
        cvd=cvd_norm[i]
        if closes[i]>hi and cvd>thr and volumes[i]>vol*mf:out[i]=1
        elif closes[i]<lo and cvd<-thr and volumes[i]>vol*mf:out[i]=-1
    return out