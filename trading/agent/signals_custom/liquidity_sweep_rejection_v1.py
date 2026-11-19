def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i])
        body=abs(closes[i]-(highs[i]+lows[i])/2)
        if body<=0:continue
        avg_v=sum(volumes[max(0,i-lb):i])/max(lb,1)
        if highs[i]>hh and closes[i]<(hh+ll)/2 and (highs[i]-closes[i])>body*wr and volumes[i]>avg_v*1.2:out[i]=-1
        elif lows[i]<ll and closes[i]>(hh+ll)/2 and (closes[i]-lows[i])>body*wr and volumes[i]>avg_v*1.2:out[i]=1
    return out