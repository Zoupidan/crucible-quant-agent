def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-(closes[i-1] if i>0 else closes[i]))
        hl=highs[i]-lows[i]
        if hl<=0:continue
        lower=min(closes[i],closes[i-1] if i>0 else closes[i])-lows[i]
        upper=highs[i]-max(closes[i],closes[i-1] if i>0 else closes[i])
        if lower>hl*wr and cvd_norm[i]>0.01 and closes[i]>closes[i-lb]:out[i]=1
        elif upper>hl*wr and cvd_norm[i]<-0.01 and closes[i]<closes[i-lb]:out[i]=-1
    return out