def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);mult=float(p['range_mult']);th=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg=sum(highs[j]-lows[j] for j in range(i-lb,i))/lb
        cur=highs[i]-lows[i]
        if avg<=0 or cur<=avg*mult:continue
        if cvd_norm[i]>th and closes[i]>closes[i-1]:out[i]=1
        elif cvd_norm[i]<-th and closes[i]<closes[i-1]:out[i]=-1
    return out