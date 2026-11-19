def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);mr=int(p['min_range']);out=[0]*len(closes)
    for i in range(lb+mr,len(closes)):
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i]);rng=hh-ll
        if rng<=0:continue
        mid=(hh+ll)/2
        touch_u=sum(1 for j in range(i-mr,i) if highs[j]>hh-rng*0.1)
        touch_l=sum(1 for j in range(i-mr,i) if lows[j]<ll+rng*0.1)
        avg_v=sum(volumes[max(0,i-lb):i])/max(lb,1)
        if touch_u>=2 and touch_l>=2 and closes[i]>hh and volumes[i]>avg_v*1.3:out[i]=1
        elif touch_u>=2 and touch_l>=2 and closes[i]<ll and volumes[i]>avg_v*1.3:out[i]=-1
    return out