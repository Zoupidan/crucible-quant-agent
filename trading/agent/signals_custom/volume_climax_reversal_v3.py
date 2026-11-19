def signal(closes, highs, lows, volumes, p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if volumes[i]<=0:continue
        vavg=sum(volumes[i-lb:i])/lb
        cr=highs[i]-lows[i]
        if cr<=0:continue
        up=(closes[i]-lows[i])/cr;dn=(highs[i]-closes[i])/cr
        if lows[i]<min(lows[i-lb:i]) and volumes[i]>vavg*vm and up>0.6:out[i]=1
        elif highs[i]>max(highs[i-lb:i]) and volumes[i]>vavg*vm and dn>0.6:out[i]=-1
    return out