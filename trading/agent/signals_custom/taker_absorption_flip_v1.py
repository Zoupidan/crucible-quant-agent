def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vr=float(p['vol_ratio']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        avgv=sum(volumes[i-lb:i])/len(volumes[i-lb:i])
        if volumes[i]<avgv*vr:continue
        body=abs(closes[i]-closes[i-1])/rng
        if body>0.3:continue
        if taker_delta[i-1]<0 and taker_delta[i]>0 and cvd_norm[i]>ct:out[i]=1
        elif taker_delta[i-1]>0 and taker_delta[i]<0 and cvd_norm[i]<-ct:out[i]=-1
    return out