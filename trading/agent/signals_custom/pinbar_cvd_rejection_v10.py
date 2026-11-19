def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);ct=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1])+1e-9
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        if dn>body*wr and up<body*0.5 and cvd_norm[i]>ct and closes[i]>closes[i-lb]: out[i]=1
        elif up>body*wr and dn<body*0.5 and cvd_norm[i]<-ct and closes[i]<closes[i-lb]: out[i]=-1
    return out