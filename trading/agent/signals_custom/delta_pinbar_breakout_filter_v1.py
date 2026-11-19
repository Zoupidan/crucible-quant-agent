def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);cr=float(p['cvd_thresh']);n=len(closes);out=[0]*n
    for i in range(lb+5,n):
        rng=max(highs[i-lb:i+1])-min(lows[i-lb:i+1]);
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])
        rl=min(closes[i],closes[i-1])-lows[i];ul=highs[i]-max(closes[i],closes[i-1])
        hi=max(highs[i-5:i]);lo=min(lows[i-5:i])
        cvd=0.0
        for j in range(max(0,i-lb),i):cvd+=cvd_norm[j]
        if wr*body>0 and rl>body*wr and closes[i]>hi and closes[i]>closes[i-1] and cvd>cr:out[i]=1
        elif wr*body>0 and ul>body*wr and closes[i]<lo and closes[i]<closes[i-1] and cvd<-cr:out[i]=-1
    return out