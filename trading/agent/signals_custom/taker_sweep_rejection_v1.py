def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    wr=float(p['wick_ratio']);dt=float(p['delta_thr'])
    out=[0]*len(closes)
    for i in range(1,len(closes)):
        body=max(closes[i],closes[i-1])-min(closes[i],closes[i-1])
        rng=highs[i]-lows[i]
        if rng<=0:continue
        lw=min(closes[i],closes[i-1])-lows[i]
        uw=highs[i]-max(closes[i],closes[i-1])
        if lw>body*wr and taker_delta[i]>dt*volumes[i]:out[i]=1
        elif uw>body*wr and taker_delta[i]<-dt*volumes[i]:out[i]=-1
    return out