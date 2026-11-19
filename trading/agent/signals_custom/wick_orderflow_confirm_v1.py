def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1])
        if body==0:continue
        lower=min(closes[i],closes[i-1])-lows[i]
        upper=highs[i]-max(closes[i],closes[i-1])
        if lower>body*wr and cvd_norm[i]>0.02:out[i]=1
        elif upper>body*wr and cvd_norm[i]<-0.02:out[i]=-1
    return out