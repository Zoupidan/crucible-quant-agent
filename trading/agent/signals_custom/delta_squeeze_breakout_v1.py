def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);sq=float(p['squeeze']);ct=float(p['cvd_th'])
    out=[0]*len(closes)
    for i in range(lb*2,len(closes)):
        rh=max(highs[i-lb:i]);rl=min(lows[i-lb:i])
        lh=max(highs[i-lb*2:i-lb]);ll=min(lows[i-lb*2:i-lb])
        if (rh-rl)>=(lh-ll)*sq:continue
        if highs[i]>rh and taker_delta[i]>0 and cvd_norm[i]>ct:out[i]=1
        elif lows[i]<rl and taker_delta[i]<0 and cvd_norm[i]<-ct:out[i]=-1
    return out