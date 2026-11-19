def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);cd=int(p['cvd_window']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=highs[i]-lows[i]
        if body<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        if dn>body*wr and closes[i]>closes[i-lb]:
            if taker_delta[i]>0 and cvd_norm[i]>cvd_norm[i-cd]:out[i]=1
        elif up>body*wr and closes[i]<closes[i-lb]:
            if taker_delta[i]<0 and cvd_norm[i]<cvd_norm[i-cd]:out[i]=-1
    return out