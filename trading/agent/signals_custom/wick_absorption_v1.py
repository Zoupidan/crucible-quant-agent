def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        full_range=highs[i]-lows[i]
        if full_range<=0:continue
        lower_wick=min(closes[i],closes[i-1])-lows[i]
        upper_wick=highs[i]-max(closes[i],closes[i-1])
        lower_ratio=lower_wick/full_range
        upper_ratio=upper_wick/full_range
        trend_up=closes[i]>min(closes[i-lb:i+1])
        trend_dn=closes[i]<max(closes[i-lb:i+1])
        if lower_ratio>wr and trend_up and closes[i]>closes[i-1]:out[i]=1
        elif upper_ratio>wr and trend_dn and closes[i]<closes[i-1]:out[i]=-1
    return out