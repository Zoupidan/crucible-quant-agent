def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        up=highs[i]-max(closes[i],closes[i-1]);dn=min(closes[i],closes[i-1])-lows[i]
        if dn>rng*wr and cvd_norm[i]>thr and closes[i]>closes[i-lb]:out[i]=1
        elif up>rng*wr and cvd_norm[i]<-thr and closes[i]<closes[i-lb]:out[i]=-1
    return out