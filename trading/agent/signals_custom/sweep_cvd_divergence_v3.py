def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ll=min(lows[i-lb:i]);hh=max(highs[i-lb:i])
        if lows[i]<ll and cvd_norm[i]>min(cvd_norm[i-lb:i]):out[i]=1
        elif highs[i]>hh and cvd_norm[i]<max(cvd_norm[i-lb:i]):out[i]=-1
    return out