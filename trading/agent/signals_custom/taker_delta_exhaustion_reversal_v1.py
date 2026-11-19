def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if highs[i]>max(highs[i-lb:i]) and taker_delta[i]<0 and taker_delta[i-1]<0:out[i]=-1
        elif lows[i]<min(lows[i-lb:i]) and taker_delta[i]>0 and taker_delta[i-1]>0:out[i]=1
    return out