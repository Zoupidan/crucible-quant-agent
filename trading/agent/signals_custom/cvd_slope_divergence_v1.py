def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ph=max(highs[j] for j in range(i-lb,i));pl=min(lows[j] for j in range(i-lb,i))
        if highs[i]>=ph and cvd_norm[i]<max(cvd_norm[j] for j in range(i-lb,i-1)):out[i]=-1
        elif lows[i]<=pl and cvd_norm[i]>min(cvd_norm[j] for j in range(i-lb,i-1)):out[i]=1
    return out