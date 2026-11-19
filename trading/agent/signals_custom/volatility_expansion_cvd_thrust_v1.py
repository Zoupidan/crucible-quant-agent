def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);rm=float(p['range_mult']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    rng=[max(highs[i],closes[i-1])-min(lows[i],closes[i-1]) for i in range(len(closes))]
    s=sum(rng[:lb])
    for i in range(lb,len(closes)):
        if rng[i]>s/lb*rm and cvd_norm[i]>ct and closes[i]>closes[i-1]:out[i]=1
        elif rng[i]>s/lb*rm and cvd_norm[i]<-ct and closes[i]<closes[i-1]:out[i]=-1
        s+=rng[i]-rng[i-lb]
    return out