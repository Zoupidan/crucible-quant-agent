def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]); ll=min(lows[i-lb:i])
        if closes[i]>hh and taker_delta[i]>0: out[i]=1
        elif closes[i]<ll and taker_delta[i]<0: out[i]=-1
    return out