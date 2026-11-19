def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vr=float(p['vol_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vavg=sum(volumes[i-lb:i])/lb
        if volumes[i]>vavg*vr:
            rng=highs[i]-lows[i];prng=highs[i-1]-lows[i-1]
            if rng<prng*0.5:
                if taker_delta[i]<0 and closes[i]>closes[i-1]:out[i]=1
                elif taker_delta[i]>0 and closes[i]<closes[i-1]:out[i]=-1
    return out