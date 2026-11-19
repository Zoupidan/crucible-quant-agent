def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); th=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        tk=sum(taker_delta[i-lb:i]); cv=sum(cvd_norm[i-lb:i])
        if tk>0 and cv>th: out[i]=1
        elif tk<0 and cv<-th: out[i]=-1
    return out