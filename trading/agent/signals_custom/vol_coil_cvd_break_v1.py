def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['window']);thr=float(p['cvd_thr']);cr=float(p['coil_ratio']);out=[0]*len(closes)
    for i in range(2*n,len(closes)):
        a=closes[i-2*n:i-n];b=closes[i-n:i]
        ma=sum(a)/len(a);mb=sum(b)/len(b)
        sa=(sum((x-ma)**2 for x in a)/len(a))**0.5
        sb=(sum((x-mb)**2 for x in b)/len(b))**0.5
        if sa>0 and sb<sa*cr:
            if closes[i]>max(highs[i-n:i]) and cvd_norm[i]>thr:out[i]=1
            elif closes[i]<min(lows[i-n:i]) and cvd_norm[i]<-thr:out[i]=-1
    return out