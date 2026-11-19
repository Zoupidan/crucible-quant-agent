def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['vol_n']); wr=float(p['wick']); vm=float(p['vmult']); out=[0]*len(closes)
    for i in range(n,len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        body=abs(closes[i]-closes[i-1])
        if body/rng>1.0/wr: continue
        dn=min(closes[i],closes[i-1])-lows[i]; up=highs[i]-max(closes[i],closes[i-1])
        vavg=sum(volumes[i-n:i])/n
        if dn>rng*0.6 and taker_delta[i]>0 and volumes[i]>vavg*vm: out[i]=1
        elif up>rng*0.6 and taker_delta[i]<0 and volumes[i]>vavg*vm: out[i]=-1
    return out