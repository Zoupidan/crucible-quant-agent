def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['taker_thr']);bf=float(p['body_frac'])
    out=[0]*len(closes)
    for i in range(n,len(closes)):
        vavg=sum(volumes[j] for j in range(i-n,i))/n
        if vavg<=0:continue
        acc=sum(taker_delta[j] for j in range(i-n,i))/n/vavg
        rng=highs[i]-lows[i]
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])
        if acc>thr and body<rng*bf:out[i]=-1
        elif acc<-thr and body<rng*bf:out[i]=1
    return out