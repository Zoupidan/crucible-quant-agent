def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);dt=float(p['div_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]);idx=i-lb
        for k in range(i-lb,i):
            if highs[k]==hh:idx=k
        if highs[i]>hh and cvd_norm[i]<cvd_norm[idx]-dt:out[i]=-1
        ll=min(lows[i-lb:i]);j=i-lb
        for k in range(i-lb,i):
            if lows[k]==ll:j=k
        if lows[i]<ll and cvd_norm[i]>cvd_norm[j]+dt:out[i]=1
    return out