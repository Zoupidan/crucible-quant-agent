def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    ema200=[0.0]*len(closes)
    for i in range(1,len(closes)):ema200[i]=ema200[i-1]*(1-2/(lb+1))+closes[i]*2/(lb+1)
    for i in range(lb,len(closes)):
        mn=min(lows[i-lb:i]);mx=max(highs[i-lb:i]);rng=mx-mn
        body=abs(closes[i]-closes[i-1])
        if body<=0:continue
        upw=highs[i]-max(closes[i],closes[i-1]);dnw=min(closes[i],closes[i-1])-lows[i]
        if dnw>body*wr and closes[i]>ema200[i] and mx-closes[i]<rng*0.3:out[i]=1
        elif upw>body*wr and closes[i]<ema200[i] and closes[i]-mn<rng*0.3:out[i]=-1
    return out