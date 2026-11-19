def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['window']);th=float(p['squeeze']);c=float(p['cvd']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        m=sum(closes[i-n:i])/n
        sd=(sum((x-m)**2 for x in closes[i-n:i])/n)**0.5
        if sd<=0:continue
        up=m+2*sd;lo=m-2*sd;bw=(up-lo)/m
        if bw<th and closes[i]>up and cvd_norm[i]>c:out[i]=1
        elif bw<th and closes[i]<lo and cvd_norm[i]<-c:out[i]=-1
    return out