def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-lows[i])
        if body<=0:body=0.001
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        dn_ratio=dn/body;up_ratio=up/body
        if dn_ratio>=wr and closes[i]>min(closes[i-lb:i]):out[i]=1
        elif up_ratio>=wr and closes[i]<max(closes[i-lb:i]):out[i]=-1
    return out