def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=float(p['imbalance_k']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=sum(taker_delta[i-lb:i+1]);vol=sum(volumes[i-lb:i+1])+1e-9
        hi=max(highs[i-lb:i+1]);lo=min(lows[i-lb:i+1])
        if td>vol*k and closes[i]>=hi*0.999:out[i]=-1
        elif td<-vol*k and closes[i]<=lo*1.001:out[i]=1
    return out