def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=max(closes[i-lb:i]);lo=min(closes[i-lb:i])
        if closes[i]>hi and cvd_norm[i]>ct and taker_delta[i]>0:out[i]=1
        elif closes[i]<lo and cvd_norm[i]<-ct and taker_delta[i]<0:out[i]=-1
    return out