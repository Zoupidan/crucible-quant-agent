def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        s0=max(0,i-lb)
        hi=max(highs[s0:i+1]);lo=min(lows[s0:i+1])
        dsum=sum(taker_delta[s0:i+1])
        if dsum>0 and closes[i]>=hi*0.999:out[i]=1
        elif dsum<0 and closes[i]<=lo*1.001:out[i]=-1
    return out