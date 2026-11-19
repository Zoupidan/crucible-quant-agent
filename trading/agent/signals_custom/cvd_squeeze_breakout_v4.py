def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); rt=float(p['range_thr']); ct=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        s=0.0
        for k in range(i-lb,i): s+=highs[k]-lows[k]
        avg=s/lb
        hi=max(highs[i-lb:i]); lo=min(lows[i-lb:i])
        if avg<rt*(hi-lo+1e-9) and closes[i]>hi and cvd_norm[i]>ct: out[i]=1
        elif avg<rt*(hi-lo+1e-9) and closes[i]<lo and cvd_norm[i]<-ct: out[i]=-1
    return out