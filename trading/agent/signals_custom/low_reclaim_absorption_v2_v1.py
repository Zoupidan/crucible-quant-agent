def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        lo=min(lows[i-lb:i]);hi=max(highs[i-lb:i])
        td=taker_delta[i]
        if lows[i]<=lo and td>0 and closes[i]>lows[i]:out[i]=1
        elif highs[i]>=hi and td<0 and closes[i]<highs[i]:out[i]=-1
    return out