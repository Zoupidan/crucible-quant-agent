def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if lows[i]<=min(lows[i-lb:i]) and taker_delta[i]>0:out[i]=1
        elif highs[i]>=max(highs[i-lb:i]) and taker_delta[i]<0:out[i]=-1
    return out