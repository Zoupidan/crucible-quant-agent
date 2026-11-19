def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=float(p['cap_k']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg=sum(taker_delta[i-lb:i])/lb
        if taker_delta[i]<-abs(avg)*k and lows[i]<=min(lows[i-lb:i-1]) and cvd_norm[i]>-float(p['cvd_floor']):out[i]=1
        if taker_delta[i]>abs(avg)*k and highs[i]>=max(highs[i-lb:i-1]) and cvd_norm[i]<float(p['cvd_floor']):out[i]=-1
    return out