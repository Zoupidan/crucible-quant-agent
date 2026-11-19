def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['delta_thr']);out=[0]*len(closes);n=len(closes)
    for i in range(lb,n):
        lo_min=min(lows[i-lb:i]);hi_max=max(highs[i-lb:i])
        if volumes[i]<=0:continue
        dn=taker_delta[i]/volumes[i]
        if lows[i]<lo_min and closes[i]>closes[i-1] and dn>thr:out[i]=1
        elif highs[i]>hi_max and closes[i]<closes[i-1] and dn<-thr:out[i]=-1
    return out