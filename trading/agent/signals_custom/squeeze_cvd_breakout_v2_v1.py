def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['squeeze_n']); thr=float(p['thr']); out=[0]*len(closes)
    for i in range(2*n,len(closes)):
        m1=sum(closes[i-n:i+1])/n
        sd1=(sum((c-m1)**2 for c in closes[i-n:i+1])/n)**0.5
        m2=sum(closes[i-2*n:i+1])/(2*n)
        sd2=(sum((c-m2)**2 for c in closes[i-2*n:i+1])/(2*n))**0.5
        if sd1<sd2*0.6:
            if closes[i]>m1 and cvd_norm[i]>thr: out[i]=1
            elif closes[i]<m1 and cvd_norm[i]<-thr: out[i]=-1
    return out