def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    wr=float(p['wick_ratio']);lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        lw=min(closes[i],closes[i-1])-lows[i];uw=highs[i]-max(closes[i],closes[i-1])
        if lw>rng*wr/(1+wr) and closes[i]>closes[i-lb] and cvd_norm[i]>cvd_norm[i-1]:out[i]=1
        elif uw>rng*wr/(1+wr) and closes[i]<closes[i-lb] and cvd_norm[i]<cvd_norm[i-1]:out[i]=-1
    return out