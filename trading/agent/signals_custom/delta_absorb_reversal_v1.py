def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ll=min(lows[i-lb:i]);hh=max(highs[i-lb:i])
        if lows[i]<=ll*1.001 and taker_delta[i]>0 and cvd_norm[i]>cvd_norm[i-1]:out[i]=1
        elif highs[i]>=hh*0.999 and taker_delta[i]<0 and cvd_norm[i]<cvd_norm[i-1]:out[i]=-1
    return out