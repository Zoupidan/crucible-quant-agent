def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    wr=float(p['wick']); td=float(p['td_thr']); out=[0]*len(closes)
    for i in range(1,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        lw=lows[i]-min(closes[i],closes[i-1]); uw=max(closes[i],closes[i-1])-highs[i]
        tdr=taker_delta[i]/volumes[i] if volumes[i]>0 else 0
        if lw>rng*wr and tdr>td: out[i]=1
        elif uw>rng*wr and tdr<-td: out[i]=-1
    return out