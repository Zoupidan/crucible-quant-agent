def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);lb=int(p['lb']);thr=float(p['thr']);out=[0]*n
    for i in range(lb,n):
        if cvd_norm[i-1]<-thr and cvd_norm[i]>-thr and closes[i]>lows[i-1]:
            out[i]=1
        if cvd_norm[i-1]>thr and cvd_norm[i]<thr and closes[i]<highs[i-1]:
            out[i]=-1
    return out