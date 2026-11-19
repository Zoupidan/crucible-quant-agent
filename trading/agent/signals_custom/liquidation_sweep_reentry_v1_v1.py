def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['n']);vr=float(p['vr'])
    out=[0]*len(closes)
    for i in range(n,len(closes)):
        lc=min(closes[i-n:i]);hc=max(closes[i-n:i])
        rng=hc-lc
        if rng<=0:continue
        if lows[i]<lc and sum(taker_delta[i-n:i+1])<-sum(abs(x) for x in taker_delta[i-n:i+1])*vr:
            out[i]=1
        elif highs[i]>hc and sum(taker_delta[i-n:i+1])>sum(abs(x) for x in taker_delta[i-n:i+1])*vr:
            out[i]=-1
    return out