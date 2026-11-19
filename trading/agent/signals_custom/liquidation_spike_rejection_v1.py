def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);n=len(closes);out=[0]*n
    for i in range(lb,n):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])
        if body<=0:continue
        lower=min(closes[i],closes[i-1])-lows[i]
        upper=highs[i]-max(closes[i],closes[i-1])
        is_bull_wick=lower>body*wr and lower>upper*1.5 and cvd_norm[i]>0
        is_bear_wick=upper>body*wr and upper>lower*1.5 and cvd_norm[i]<0
        if is_bull_wick and closes[i]>closes[i-lb]:out[i]=1
        elif is_bear_wick and closes[i]<closes[i-lb]:out[i]=-1
    return out