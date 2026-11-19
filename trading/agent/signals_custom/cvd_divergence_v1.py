def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        lo=min(lows[i-lb:i+1]);hi=max(highs[i-lb:i+1])
        if lows[i]<=lo and cvd_norm[i]>max(cvd_norm[i-lb:i]):out[i]=1
        elif highs[i]>=hi and cvd_norm[i]<min(cvd_norm[i-lb:i]):out[i]=-1
    return out