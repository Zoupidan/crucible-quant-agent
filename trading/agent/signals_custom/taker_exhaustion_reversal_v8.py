def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);tx=float(p['taker_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if taker_delta[i]>tx and taker_delta[i]==max(taker_delta[max(0,i-lb):i+1]) and closes[i]<highs[i-1]:out[i]=-1
        elif taker_delta[i]<-tx and taker_delta[i]==min(taker_delta[max(0,i-lb):i+1]) and closes[i]>lows[i-1]:out[i]=1
    return out