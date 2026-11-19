def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);th=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i])
        if highs[i]>hi and cvd_norm[i]<=max(cvd_norm[i-lb:i]):
            if closes[i]<max(closes[i-lb:i-1]) and taker_delta[i]<0:out[i]=-1
        elif lows[i]<lo and cvd_norm[i]>=min(cvd_norm[i-lb:i]):
            if closes[i]>min(closes[i-lb:i-1]) and taker_delta[i]>0:out[i]=1
    return out