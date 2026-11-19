def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wick_wr=float(p['wick_threshold']);cvd_filter=float(p['cvd_filter']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=highs[i]-lows[i]
        if body<=0:continue
        upper=highs[i]-max(closes[i],closes[i-1])
        lower=min(closes[i],closes[i-1])-lows[i]
        if lower>body*wick_wr and closes[i]>closes[i-1] and cvd_norm[i]>-cvd_filter:out[i]=1
        elif upper>body*wick_wr and closes[i]<closes[i-1] and cvd_norm[i]<cvd_filter:out[i]=-1
    return out