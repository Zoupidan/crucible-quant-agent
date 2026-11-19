def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); dt=float(p['div_thresh']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        hh=max(highs[i-lb:i]); ll=min(lows[i-lb:i])
        if highs[i]>hh and cvd_norm[i]<cvd_norm[i-lb]-dt: out[i]=-1
        elif lows[i]<ll and cvd_norm[i]>cvd_norm[i-lb]+dt: out[i]=1
    return out