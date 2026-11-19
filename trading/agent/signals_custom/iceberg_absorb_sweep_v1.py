def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); vlb=int(p['vol_look']); out=[0]*len(closes)
    for i in range(max(lb,vlb),len(closes)):
        vmean=sum(volumes[i-vlb:i])/vlb; rng=highs[i]-lows[i]
        if rng<=0 or volumes[i]<=vmean*float(p['vol_mult']): continue
        body=abs(closes[i]-closes[i-1])
        if body/rng<float(p['body_ratio']) and lows[i]<min(lows[i-lb:i]) and taker_delta[i]>0: out[i]=1
        elif body/rng<float(p['body_ratio']) and highs[i]>max(highs[i-lb:i]) and taker_delta[i]<0: out[i]=-1
    return out