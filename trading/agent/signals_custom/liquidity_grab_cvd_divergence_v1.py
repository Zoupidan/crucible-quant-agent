def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        lo=min(lows[i-lb:i]);hi=max(highs[i-lb:i])
        cvd_lo=min(cvd_norm[i-lb:i]);cvd_hi=max(cvd_norm[i-lb:i])
        if lows[i]<lo and closes[i]>closes[i-1] and cvd_norm[i]>cvd_lo:out[i]=1
        elif highs[i]>hi and closes[i]<closes[i-1] and cvd_norm[i]<cvd_hi:out[i]=-1
    return out