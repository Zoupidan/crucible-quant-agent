def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['lookback']); thr=float(p['div_thresh']); out=[0]*len(closes)
    for i in range(n, len(closes)):
        hh=max(highs[i-n:i]); idx=i-n
        for j in range(i-n,i):
            if highs[j]>=hh: hh=highs[j]; idx=j
        if highs[i]>=hh and cvd_norm[i]<cvd_norm[idx]-thr: out[i]=-1
        ll=min(lows[i-n:i]); jdx=i-n
        for j in range(i-n,i):
            if lows[j]<=ll: ll=lows[j]; jdx=j
        if lows[i]<=ll and cvd_norm[i]>cvd_norm[jdx]+thr: out[i]=1
    return out