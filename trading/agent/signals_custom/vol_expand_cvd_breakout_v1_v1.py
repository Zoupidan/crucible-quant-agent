def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);mult=float(p['range_mult']);thr=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(n,len(closes)):
        avg=sum(highs[j]-lows[j] for j in range(i-n,i))/n
        if avg<=0:continue
        if highs[i]-lows[i]>avg*mult:
            cv=cvd_norm[i]
            if cv>thr and closes[i]>closes[i-1]:out[i]=1
            elif cv<-thr and closes[i]<closes[i-1]:out[i]=-1
    return out