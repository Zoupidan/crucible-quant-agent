def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    w=int(p['window']);ct=float(p['cvd_thr'])
    n=len(closes);out=[0]*n
    for i in range(w,n):
        hi=max(highs[i-w:i]);lo=min(lows[i-w:i])
        if lows[i]<lo and closes[i]>lo and cvd_norm[i]>ct:out[i]=1
        elif highs[i]>hi and closes[i]<hi and cvd_norm[i]<-ct:out[i]=-1
    return out