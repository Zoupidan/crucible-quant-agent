def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        body=highs[i]-lows[i]
        if body<=0:continue
        win_high=max(highs[i-lb:i]);up=highs[i]-max(closes[i],closes[i-1])
        if highs[i]>win_high and cvd_norm[i]<cvd_norm[i-1] and up>body*wr:out[i]=-1
        win_low=min(lows[i-lb:i]);dn=min(closes[i],closes[i-1])-lows[i]
        if lows[i]<win_low and cvd_norm[i]>cvd_norm[i-1] and dn>body*wr:out[i]=1
    return out