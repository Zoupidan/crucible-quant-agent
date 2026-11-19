def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);k=float(p['delta_ratio']);w=int(p['win']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        s=sum(taker_delta[i-n+1:i+1]);v=sum(volumes[i-n+1:i+1])+1e-9
        hh=max(highs[i-w:i]);ll=min(lows[i-w:i])
        if closes[i]>hh and s>v*k and cvd_norm[i]>0.1:out[i]=1
        elif closes[i]<ll and s<-v*k and cvd_norm[i]<-0.1:out[i]=-1
    return out