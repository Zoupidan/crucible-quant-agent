def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);kt=float(p['delta_thr']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if closes[i]<min(closes[i-lb:i-1]) and taker_delta[i]>kt and cvd_norm[i]>cvd_norm[i-1] and cvd_norm[i-1]<-ct:out[i]=1
        elif closes[i]>max(closes[i-lb:i-1]) and taker_delta[i]<-kt and cvd_norm[i]<cvd_norm[i-1] and cvd_norm[i-1]>ct:out[i]=-1
    return out