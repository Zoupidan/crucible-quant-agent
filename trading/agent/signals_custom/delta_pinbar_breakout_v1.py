def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);ct=float(p['cvd_thr']);dt=float(p['delta_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=highs[i]-lows[i]
        if body<=0:continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        if dn>body*wr and taker_delta[i]>dt and cvd_norm[i]>ct and closes[i]>closes[i-lb]:out[i]=1
        elif up>body*wr and taker_delta[i]<-dt and cvd_norm[i]<-ct and closes[i]<closes[i-lb]:out[i]=-1
    return out