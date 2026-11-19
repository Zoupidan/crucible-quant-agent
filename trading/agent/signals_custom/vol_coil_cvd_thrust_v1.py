def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);th=float(p['cvd_thr']);ks=int(p['ks']);co=float(p['coil']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=[highs[j]-lows[j] for j in range(i-lb,i)]
        mr=sum(rng)/lb
        if mr<=0:continue
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i])
        compressed=all((highs[j]-lows[j])<co*mr for j in range(i-lb,i-1))
        if not compressed:continue
        if closes[i]>hi and taker_delta[i]>0 and cvd_norm[i]>th and sum(taker_delta[max(0,i-ks):i+1])>0:out[i]=1
        elif closes[i]<lo and taker_delta[i]<0 and cvd_norm[i]<-th and sum(taker_delta[max(0,i-ks):i+1])<0:out[i]=-1
    return out