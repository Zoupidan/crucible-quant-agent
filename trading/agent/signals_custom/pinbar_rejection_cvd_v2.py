def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); cvd_thr=float(p['cvd_thr'])
    n=len(closes); out=[0]*n
    for i in range(lb,n):
        body=highs[i]-lows[i]
        if body<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i]; up=highs[i]-max(closes[i],closes[i-1])
        if dn>body*wr and closes[i]>closes[i-lb] and cvd_norm[i]>cvd_thr:out[i]=1
        elif up>body*wr and closes[i]<closes[i-lb] and cvd_norm[i]<-cvd_thr:out[i]=-1
    return out