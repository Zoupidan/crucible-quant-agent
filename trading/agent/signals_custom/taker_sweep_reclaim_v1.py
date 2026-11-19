def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);tf=float(p['taker_frac']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rlow=min(lows[i-lb:i]);rhigh=max(highs[i-lb:i]);tv=taker_delta[i]
        if lows[i]<rlow and closes[i]>rlow and tv>tf*volumes[i]:out[i]=1
        elif highs[i]>rhigh and closes[i]<rhigh and tv<-tf*volumes[i]:out[i]=-1
    return out