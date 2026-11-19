def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);lb=int(p['sw']);out=[0]*n;thr=float(p['t']);ms=int(p['mm'])
    for i in range(lb,n):
        if taker_delta[i-1]>0 and taker_delta[i]<-thr*abs(taker_delta[i-1]):
            out[i]=-1
        elif taker_delta[i-1]<0 and taker_delta[i]>thr*abs(taker_delta[i-1]):
            out[i]=1
    return out