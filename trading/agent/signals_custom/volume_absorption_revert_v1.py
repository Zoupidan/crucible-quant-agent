def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vr=float(p['vol_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vavg=sum(volumes[i-lb:i])/lb
        rng=highs[i]-lows[i];body=abs(closes[i]-closes[i-1])
        if volumes[i]>vavg*vr and rng>0 and body<rng*0.25:
            if taker_delta[i]>0:out[i]=-1
            elif taker_delta[i]<0:out[i]=1
    return out