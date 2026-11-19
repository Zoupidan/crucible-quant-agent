def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=float(p['range_mult']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rsum=sum(highs[j]-lows[j] for j in range(i-lb,i))/lb
        rng=highs[i]-lows[i]
        if rng>rsum*k and taker_delta[i]>0 and cvd_norm[i]>thr and closes[i]>closes[i-lb]:out[i]=1
        elif rng>rsum*k and taker_delta[i]<0 and cvd_norm[i]<-thr and closes[i]<closes[i-lb]:out[i]=-1
    return out