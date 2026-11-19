def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);sw=float(p['sweep']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        lo_min=min(lows[i-lb:i]);cvd_lo=min(cvd_norm[i-lb:i])
        hi_max=max(highs[i-lb:i]);cvd_hi=max(cvd_norm[i-lb:i])
        if lows[i]<lo_min*(1-sw) and cvd_norm[i]>cvd_lo:out[i]=1
        elif highs[i]>hi_max*(1+sw) and cvd_norm[i]<cvd_hi:out[i]=-1
    return out