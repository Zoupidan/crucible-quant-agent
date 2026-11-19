def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    W=int(p['window']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(W+1,len(closes)):
        hi=max(highs[i-W:i]);lo=min(lows[i-W:i])
        if highs[i]>hi and closes[i]<hi and cvd_norm[i]<-thr:out[i]=-1
        elif lows[i]<lo and closes[i]>lo and cvd_norm[i]>thr:out[i]=1
    return out