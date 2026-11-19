def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']); vr=float(p['vol_ratio'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        s=sum(volumes[i-lb:i]); avg=s/lb
        rng=highs[i]-lows[i]
        if rng<=0: continue
        if volumes[i]>vr*avg and (closes[i]-lows[i])/rng<0.3: out[i]=1
        elif volumes[i]>vr*avg and (highs[i]-closes[i])/rng<0.3: out[i]=-1
    return out