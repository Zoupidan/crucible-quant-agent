def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vm=float(p['vol_mult']);out=[0]*len(closes)
    vs=0
    for i in range(len(closes)):
        vs+=volumes[i]
        if i>=lb: vs-=volumes[i-lb]
        if i<1: continue
        rng=highs[i]-lows[i]
        if rng<=0: continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        if dn>rng*wr and taker_delta[i]<0 and volumes[i]>vs/lb*vm: out[i]=1
        elif up>rng*wr and taker_delta[i]>0 and volumes[i]>vs/lb*vm: out[i]=-1
    return out