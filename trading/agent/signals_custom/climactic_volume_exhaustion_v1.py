def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vr=float(p['vol_ratio']);wl=int(p['wick_lookback']);out=[0]*len(closes)
    for i in range(max(lb,wl),len(closes)):
        avg_v=sum(volumes[max(0,i-lb):i])/max(lb,1)
        body=abs(closes[i]-(highs[i]+lows[i])/2)
        rng=highs[i]-lows[i]
        if rng<=0:continue
        if closes[i]>closes[i-1] and closes[i-1]>closes[i-2] and volumes[i]>avg_v*vr and body/rng<0.35 and (highs[i]-closes[i])/rng>0.3:out[i]=-1
        elif closes[i]<closes[i-1] and closes[i-1]<closes[i-2] and volumes[i]>avg_v*vr and body/rng<0.35 and (closes[i]-lows[i])/rng>0.3:out[i]=1
    return out