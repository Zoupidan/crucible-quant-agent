def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);t=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        hh=max(highs[i-n:i]);ll=min(lows[i-n:i]);c=cvd_norm[i]
        if closes[i]>hh and c>t:out[i]=1
        elif closes[i]<ll and c<-t:out[i]=-1
    return out