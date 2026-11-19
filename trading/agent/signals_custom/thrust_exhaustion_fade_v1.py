def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['vol_win']);vr=float(p['vol_ratio']);c=float(p['cvd']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        avg=sum(volumes[i-n:i])/n
        if avg<=0:continue
        rng=highs[i]-lows[i]
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])
        if volumes[i]>avg*vr and body<rng*0.3:
            if cvd_norm[i]<-c:out[i]=1
            elif cvd_norm[i]>c:out[i]=-1
    return out