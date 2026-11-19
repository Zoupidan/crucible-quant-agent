def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); vm=float(p['vol_mult']); tb=int(p['tol_bars']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        va=sum(volumes[i-lb:i])/lb
        if volumes[i]<va*vm: continue
        hh=max(highs[i-tb:i]); ll=min(lows[i-tb:i])
        if hh<=0 or ll<=0: continue
        body=highs[i]-lows[i]
        rng=hh-ll
        if rng<=0: continue
        if abs(closes[i]-hh)/hh<0.005 and body/rng<0.3: out[i]=-1
        elif abs(closes[i]-ll)/ll<0.005 and body/rng<0.3: out[i]=1
    return out