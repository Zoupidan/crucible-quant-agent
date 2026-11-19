def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vr=float(p['vol_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vavg=sum(volumes[i-lb:i])/lb
        if volumes[i]<vavg*vr:continue
        rng=highs[i]-lows[i]
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])/rng
        if body<0.35 and taker_delta[i]>0 and closes[i]>closes[i-1]:out[i]=1
        elif body<0.35 and taker_delta[i]<0 and closes[i]<closes[i-1]:out[i]=-1
    return out