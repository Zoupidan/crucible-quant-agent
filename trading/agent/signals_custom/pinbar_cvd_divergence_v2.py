def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        up=highs[i]-max(closes[i],closes[i-1]);dn=min(closes[i],closes[i-1])-lows[i]
        if dn>rng*wr and lows[i]<min(lows[i-lb:i]) and cvd_norm[i]>min(cvd_norm[i-lb:i]):out[i]=1
        elif up>rng*wr and highs[i]>max(highs[i-lb:i]) and cvd_norm[i]<max(cvd_norm[i-lb:i]):out[i]=-1
    return out