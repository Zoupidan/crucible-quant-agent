def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=abs(closes[i]-closes[i-1]);rng=highs[i]-lows[i]
        if body<1e-9 or rng<1e-9: continue
        dn=min(closes[i],closes[i-1])-lows[i];up=highs[i]-max(closes[i],closes[i-1])
        vol_avg=sum(volumes[i-lb:i])/lb
        if vol_avg<1e-9: continue
        vol_ratio=volumes[i]/vol_avg
        if dn>rng*wr and vol_ratio>vm and closes[i]>closes[i-lb]:
            out[i]=1
        elif up>rng*wr and vol_ratio>vm and closes[i]<closes[i-lb]:
            out[i]=-1
    return out