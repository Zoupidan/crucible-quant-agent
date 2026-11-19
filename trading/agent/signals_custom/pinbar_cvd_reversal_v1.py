def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        lw=(min(closes[i],closes[i-1])-lows[i])/rng
        uw=(highs[i]-max(closes[i],closes[i-1]))/rng
        cvd=cvd_norm[i];pc=cvd_norm[i-1]
        if lw>wr and closes[i]>closes[i-n] and cvd>pc and taker_delta[i]>0:out[i]=1
        elif uw>wr and closes[i]<closes[i-n] and cvd<pc and taker_delta[i]<0:out[i]=-1
    return out