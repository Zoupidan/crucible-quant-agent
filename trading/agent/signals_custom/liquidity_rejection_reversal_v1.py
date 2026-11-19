def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);wt=float(p['wait_bars']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])
        if body<=0:body=rng*0.01
        lower=min(closes[i],closes[i-1])-lows[i];upper=highs[i]-max(closes[i],closes[i-1])
        prev_high=max(highs[i-lb:i]);prev_low=min(lows[i-lb:i])
        if lower>rng*wr and closes[i]>closes[i-1]:
            for j in range(i+1,min(i+int(wt)+1,len(closes))):
                if lows[j]>lows[i]:out[j]=1;break
        elif upper>rng*wr and closes[i]<closes[i-1]:
            for j in range(i+1,min(i+int(wt)+1,len(closes))):
                if highs[j]<highs[i]:out[j]=-1;break
    return out