def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);ex=float(p['expand']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n+1,len(closes)):
        rng=[highs[j]-lows[j] for j in range(i-n,i)]
        avg=sum(rng)/len(rng)
        if avg>0 and (highs[i]-lows[i])>avg*ex and cvd_norm[i]>thr:out[i]=1
        elif avg>0 and (highs[i]-lows[i])>avg*ex and cvd_norm[i]<-thr:out[i]=-1
    return out