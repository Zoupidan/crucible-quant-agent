def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        lo=min(lows[i-lb:i]); hi=max(highs[i-lb:i])
        if lows[i]<lo and cvd_norm[i]>min(cvd_norm[i-lb:i-1]) and closes[i]>lows[i]+(highs[i]-lows[i])*0.5: out[i]=1
        elif highs[i]>hi and cvd_norm[i]<max(cvd_norm[i-lb:i-1]) and closes[i]<highs[i]-(highs[i]-lows[i])*0.5: out[i]=-1
    return out