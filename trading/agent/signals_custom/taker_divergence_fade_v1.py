def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); kb=int(p['k']); n=len(closes); out=[0]*n
    for i in range(lb, n):
        hh=max(highs[i-lb:i]); ll=min(lows[i-lb:i])
        slope=sum(cvd_norm[j]-cvd_norm[j-1] for j in range(i-kb+1, i+1))
        if highs[i]>=hh and slope<0: out[i]=-1
        elif lows[i]<=ll and slope>0: out[i]=1
    return out