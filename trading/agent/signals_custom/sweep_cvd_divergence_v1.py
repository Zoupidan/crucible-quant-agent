def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ll=lows[i-lb]; li=i-lb
        for j in range(i-lb+1,i):
            if lows[j]<ll: ll=lows[j]; li=j
        hh=highs[i-lb]; hi=i-lb
        for j in range(i-lb+1,i):
            if highs[j]>hh: hh=highs[j]; hi=j
        if lows[i]<ll and cvd_norm[i]>cvd_norm[li] and closes[i]>lows[i]: out[i]=1
        if highs[i]>hh and cvd_norm[i]<cvd_norm[hi] and closes[i]<highs[i]: out[i]=-1
    return out