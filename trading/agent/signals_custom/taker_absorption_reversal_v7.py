def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);k=float(p['delta_k']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        ll=min(lows[i-n:i]);hh=max(highs[i-n:i])
        td=taker_delta[i] if i<len(taker_delta) else 0
        v=volumes[i] if i<len(volumes) else 0
        if lows[i]<=ll*1.001 and td>k*v:out[i]=1
        elif highs[i]>=hh*0.999 and td<-k*v:out[i]=-1
    return out