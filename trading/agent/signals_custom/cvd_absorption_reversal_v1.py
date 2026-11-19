def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);th=float(p['div_threshold']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        mn=min(closes[i-lb:i]);mx=max(closes[i-lb:i])
        cvd_now=sum(cvd_norm[i-lb:i])/lb
        rng=highs[i]-lows[i]
        if rng<=0:continue
        body=closes[i]-closes[i-1]
        if closes[i]<=mn*1.001 and cvd_now>th:
            wickdn=min(closes[i],closes[i-1])-lows[i]
            if wickdn>rng*0.4 and body>=-rng*0.2:out[i]=1
        elif closes[i]>=mx*0.999 and cvd_now<-th:
            wickup=highs[i]-max(closes[i],closes[i-1])
            if wickup>rng*0.4 and body<=rng*0.2:out[i]=-1
    return out