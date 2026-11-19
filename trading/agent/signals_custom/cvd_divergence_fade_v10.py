def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        cmin=min(lows[i-lb:i+1]);cvmin=min(cvd_norm[i-lb:i+1])
        cmax=max(highs[i-lb:i+1]);cvmax=max(cvd_norm[i-lb:i+1])
        if lows[i]<=cmin and cvd_norm[i]>cvmin:out[i]=1
        elif highs[i]>=cmax and cvd_norm[i]<cvmax:out[i]=-1
    return out