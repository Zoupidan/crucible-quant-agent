def signal(closes,highs,lows,volumes,p):
    lookback=int(p['lookback']);wick_ratio=float(p['wick_ratio']);vol_spike=float(p['vol_spike']);out=[0]*len(closes)
    for i in range(lookback,len(closes)):
        body=highs[i]-lows[i]
        if body<=0:continue
        lower_shadow=min(closes[i],closes[i-1])-lows[i]
        upper_shadow=highs[i]-max(closes[i],closes[i-1])
        avg_vol=sum(volumes[i-lookback:i])/lookback
        if lower_shadow>body*wick_ratio and volumes[i]>avg_vol*vol_spike and closes[i]>closes[i-1]:out[i]=1
        elif upper_shadow>body*wick_ratio and volumes[i]>avg_vol*vol_spike and closes[i]<closes[i-1]:out[i]=-1
    return out