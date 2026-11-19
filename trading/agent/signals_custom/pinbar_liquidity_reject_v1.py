def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])
        up=highs[i]-max(closes[i],closes[i-1]);dn=min(closes[i],closes[i-1])-lows[i]
        if dn>(up+body)*wr and closes[i]>closes[i-lb] and cvd_norm[i]>cvd_norm[i-1] and cvd_norm[i]>-ct:out[i]=1
        elif up>(dn+body)*wr and closes[i]<closes[i-lb] and cvd_norm[i]<cvd_norm[i-1] and cvd_norm[i]<ct:out[i]=-1
    return out