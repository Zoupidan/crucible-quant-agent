def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['cvd_thr']);z=float(p['z']);out=[0]*len(closes)
    for i in range(2*n,len(closes)):
        s=sum(closes[i-n:i])/n
        sd=(sum((c-s)**2 for c in closes[i-n:i])/n)**0.5
        if sd<=0:continue
        s2=sum(closes[i-2*n:i-n])/n
        sd2=(sum((c-s2)**2 for c in closes[i-2*n:i-n])/n)**0.5
        if sd>=sd2:continue
        cvd=cvd_norm[i];td=taker_delta[i]
        if closes[i]>s+z*sd and cvd>thr and td>0:out[i]=1
        elif closes[i]<s-z*sd and cvd<-thr and td<0:out[i]=-1
    return out