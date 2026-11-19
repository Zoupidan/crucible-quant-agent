def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);th=float(p['cvd_thresh'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        s=sum(cvd_norm[j] for j in range(i-lb+1,i+1))
        if s>th and closes[i]>closes[i-lb]:out[i]=1
        elif s<-th and closes[i]<closes[i-lb]:out[i]=-1
    return out