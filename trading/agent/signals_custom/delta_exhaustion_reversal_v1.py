def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);lb=int(p['lookback']);thr=float(p['exh_thr'])
    out=[0]*n
    for i in range(lb,n):
        w_closes=closes[i-lb:i];w_lows=lows[i-lb:i];w_highs=highs[i-lb:i]
        if taker_delta[i]<-thr and cvd_norm[i]<0 and closes[i]<=min(w_lows)*1.002:out[i]=1
        elif taker_delta[i]>thr and cvd_norm[i]>0 and closes[i]>=max(w_highs)*0.998:out[i]=-1
    return out