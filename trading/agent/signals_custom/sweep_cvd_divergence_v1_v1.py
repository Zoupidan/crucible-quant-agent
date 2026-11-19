def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);wick=float(p['wick_ratio'])
    out=[0]*len(closes)
    for i in range(n,len(closes)):
        hi=max(highs[j] for j in range(i-n,i));lo=min(lows[j] for j in range(i-n,i))
        body=highs[i]-lows[i]
        if body<=0:continue
        up=highs[i]-max(closes[i],closes[i-1]);dn=min(closes[i],closes[i-1])-lows[i]
        if highs[i]>hi and up>body*wick and cvd_norm[i]<cvd_norm[i-1]:out[i]=-1
        elif lows[i]<lo and dn>body*wick and cvd_norm[i]>cvd_norm[i-1]:out[i]=1
    return out