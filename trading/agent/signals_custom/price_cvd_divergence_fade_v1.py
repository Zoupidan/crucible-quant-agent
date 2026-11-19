def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]); hidx=i-lb
        for j in range(i-lb,i):
            if highs[j]==hh: hidx=j
        if highs[i]>hh and closes[i]<closes[hidx] and cvd_norm[i]<cvd_norm[hidx]: out[i]=-1
        ll=min(lows[i-lb:i]); lidx=i-lb
        for j in range(i-lb,i):
            if lows[j]==ll: lidx=j
        if lows[i]<ll and closes[i]>closes[lidx] and cvd_norm[i]>cvd_norm[lidx]: out[i]=1
    return out