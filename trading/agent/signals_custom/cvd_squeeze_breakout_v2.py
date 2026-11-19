def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['win']); k=float(p['squeeze']); thr=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(n,len(closes)):
        h=max(highs[i-n:i]); l=min(lows[i-n:i]); rng=h-l
        if rng<=0: continue
        if (highs[i]-lows[i])/rng<k and closes[i]>h and cvd_norm[i]>thr: out[i]=1
        elif (highs[i]-lows[i])/rng<k and closes[i]<l and cvd_norm[i]<-thr: out[i]=-1
    return out