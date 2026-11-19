def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);kn=int(p['squeeze_n']);out=[0]*len(closes)
    for i in range(lb+kn,len(closes)):
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i]);rng=hh-ll
        if rng<=0:continue
        bw=(max(highs[i-kn:i])-min(lows[i-kn:i]))/rng
        avg_v=sum(volumes[max(0,i-lb):i])/max(lb,1)
        if bw<0.4 and closes[i]>hh and volumes[i]>avg_v*1.5:out[i]=1
        elif bw<0.4 and closes[i]<ll and volumes[i]>avg_v*1.5:out[i]=-1
    return out