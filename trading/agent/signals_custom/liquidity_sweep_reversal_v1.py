def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);mult=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=max(highs[i-lb:i+1])-min(lows[i-lb:i+1])
        if rng>0 and (lows[i]-min(lows[i-lb:i]))>rng*float(p['sweep_ratio']) and volumes[i]>volumes[i-1]*mult:
            out[i]=1
        elif rng>0 and (max(highs[i-lb:i+1])-highs[i])>rng*float(p['sweep_ratio']) and volumes[i]>volumes[i-1]*mult:
            out[i]=-1
    return out