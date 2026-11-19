def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if lows[i]<min(lows[i-lb:i]) and closes[i]>lows[i-1] and cvd_norm[i]>ct:out[i]=1
        elif highs[i]>max(highs[i-lb:i]) and closes[i]<highs[i-1] and cvd_norm[i]<-ct:out[i]=-1
    return out