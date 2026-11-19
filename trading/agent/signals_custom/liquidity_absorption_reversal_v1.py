def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vr=float(p['vol_mult']);cvd_t=float(p['cvd_thresh'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1]);dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        ma=sum(closes[i-lb+1:i+1])/lb
        vol_avg=sum(volumes[i-lb+1:i+1])/lb
        if dn>body*wr and dn>rng*0.35 and closes[i]>closes[i-lb] and volumes[i]>vol_avg*vr and cvd_norm[i]>cvd_t:out[i]=1
        elif up>body*wr and up>rng*0.35 and closes[i]<closes[i-lb] and volumes[i]>vol_avg*vr and cvd_norm[i]<-cvd_t:out[i]=-1
    return out