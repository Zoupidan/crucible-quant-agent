def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['len']); ct=float(p['cvd_th'])
    out=[0]*len(closes)
    for i in range(n,len(closes)):
        m=sum(closes[i-n:i])/n
        pm=sum(closes[i-n-1:i-1])/n
        slope=m-pm
        if slope>0 and closes[i]<m and cvd_norm[i]>ct: out[i]=1
        elif slope<0 and closes[i]>m and cvd_norm[i]<-ct: out[i]=-1
    return out