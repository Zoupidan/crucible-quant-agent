def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        ll=min(lows[i-n:i+1]);hh=max(highs[i-n:i+1])
        acc=sum(taker_delta[i-n:i+1])
        if lows[i]<=ll and taker_delta[i]>0 and acc>0:out[i]=1
        elif highs[i]>=hh and taker_delta[i]<0 and acc<0:out[i]=-1
    return out