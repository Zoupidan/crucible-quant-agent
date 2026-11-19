def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);thr=float(p['squeeze_threshold']);out=[0]*len(closes)
    for i in range(lb*2,len(closes)):
        h1=max(highs[i-lb:i]);l1=min(lows[i-lb:i])
        h2=max(highs[i-lb*2:i-lb]);l2=min(lows[i-lb*2:i-lb])
        rng1=h1-l1 if h1>l1 else 1e-10
        rng2=h2-l2 if h2>l2 else 1e-10
        ratio=rng1/rng2
        vol_avg=sum(volumes[i-lb:i])/lb
        if vol_avg<=0:continue
        vol_ratio=volumes[i]/vol_avg
        if ratio<thr and vol_ratio>1.5 and closes[i]>closes[i-1]:out[i]=1
        elif ratio<thr and vol_ratio>1.5 and closes[i]<closes[i-1]:out[i]=-1
    return out