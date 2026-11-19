def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ct=float(p['cvd_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(closes[i-lb:i]);ll=min(closes[i-lb:i])
        if closes[i]>hh and cvd_norm[i]>ct:out[i]=1
        elif closes[i]<ll and cvd_norm[i]<-ct:out[i]=-1
    return out