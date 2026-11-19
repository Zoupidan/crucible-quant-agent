def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);th=float(p['threshold']);n=len(closes);out=[0]*n
    for i in range(lb,n):
        rngs=[highs[j]-lows[j] for j in range(i-lb,i)]
        avg_range=sum(rngs)/lb
        cur_range=highs[i]-lows[i]
        if avg_range<=0:continue
        squeeze=cur_range<avg_range*th
        if i>0 and out[i-1]==0:
            if squeeze and closes[i]>highs[i-1]:out[i]=1
            elif squeeze and closes[i]<lows[i-1]:out[i]=-1
        elif i>0 and out[i-1]!=0:
            if closes[i]>closes[i-1]:out[i]=0
    return out