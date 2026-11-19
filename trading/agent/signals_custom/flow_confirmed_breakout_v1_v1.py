def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); ct=float(p['cvd_thresh']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[j] for j in range(i-lb,i)); ll=min(lows[j] for j in range(i-lb,i))
        if highs[i]>hh and taker_delta[i]>0 and cvd_norm[i]>ct: out[i]=1
        elif lows[i]<ll and taker_delta[i]<0 and cvd_norm[i]<-ct: out[i]=-1
    return out