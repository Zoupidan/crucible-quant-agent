def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vr=float(p['vol_ratio']);af=float(p['absorb_frac']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vavg=sum(volumes[i-lb:i])/lb;rng=highs[i]-lows[i]
        if rng<=0:continue
        body=abs(closes[i]-closes[i-1])
        if volumes[i]<=vavg*vr or body>=rng*af:continue
        if closes[i]<=lows[i]+rng*0.35:out[i]=1
        elif closes[i]>=highs[i]-rng*0.35:out[i]=-1
    return out