def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        win_low=min(lows[i-lb:i]);win_high=max(highs[i-lb:i]);body=highs[i]-lows[i]
        if body<=0:continue
        if lows[i]<win_low and closes[i]>win_low and (min(closes[i],closes[i-1])-lows[i])>body*wr:out[i]=1
        elif highs[i]>win_high and closes[i]<win_high and (highs[i]-max(closes[i],closes[i-1]))>body*wr:out[i]=-1
    return out