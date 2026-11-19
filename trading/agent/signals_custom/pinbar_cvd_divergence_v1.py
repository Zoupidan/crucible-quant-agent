def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        bt=max(closes[i],closes[i-1]);bb=min(closes[i],closes[i-1]);rng=highs[i]-lows[i]
        if rng<=0:continue
        lw=bb-lows[i];uw=highs[i]-bt
        if lw>uw*wr and closes[i]<closes[i-lb] and cvd_norm[i]>ct:out[i]=1
        elif uw>lw*wr and closes[i]>closes[i-lb] and cvd_norm[i]<-ct:out[i]=-1
    return out