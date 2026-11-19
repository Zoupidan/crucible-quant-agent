def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        hh=max(highs[i-n:i]);ll=min(lows[i-n:i])
        cvd=cvd_norm[i];td=taker_delta[i]
        if closes[i]>hh and cvd>thr and td>0:out[i]=1
        elif closes[i]<ll and cvd<-thr and td<0:out[i]=-1
    return out