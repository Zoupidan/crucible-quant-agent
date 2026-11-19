def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i])
        body=abs(closes[i]-closes[i-1])
        if body<=0:body=0.0001
        upper=highs[i]-max(closes[i],closes[i-1])
        lower=min(closes[i],closes[i-1])-lows[i]
        if lower>body*wr and closes[i]>ll and cvd_norm[i]>-0.02:out[i]=1
        elif upper>body*wr and closes[i]<hh and cvd_norm[i]<0.02:out[i]=-1
    return out