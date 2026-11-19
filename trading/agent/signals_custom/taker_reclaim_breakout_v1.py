def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);tk=float(p['taker_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        swing=max(highs[i-lb:i]);swingl=min(lows[i-lb:i])
        if taker_delta[i]>tk and closes[i]>swing and closes[i-1]<=swing:out[i]=1
        elif taker_delta[i]<-tk and closes[i]<swingl and closes[i-1]>=swingl:out[i]=-1
    return out