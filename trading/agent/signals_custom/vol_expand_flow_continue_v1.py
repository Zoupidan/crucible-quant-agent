def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['window']);k=int(p['flow']);mult=float(p['expand_mult']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        rng=highs[i]-lows[i];avg=sum(highs[j]-lows[j] for j in range(i-n,i))/n
        if rng<=avg*mult:continue
        flow=sum(cvd_norm[max(0,i-k):i+1])
        if closes[i]>closes[i-1] and flow>thr:out[i]=1
        elif closes[i]<closes[i-1] and flow<-thr:out[i]=-1
    return out