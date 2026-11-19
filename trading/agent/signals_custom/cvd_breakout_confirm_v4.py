def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);cv=float(p['cvd_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if closes[i]>max(highs[i-lb:i]) and cvd_norm[i]>cv:out[i]=1
        elif closes[i]<min(lows[i-lb:i]) and cvd_norm[i]<-cv:out[i]=-1
    return out