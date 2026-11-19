def signal(closes,highs,lows,volumes,p):
    n=len(closes);lb=int(p['vol_lookback']);thr=float(p['vol_ratio']);ar=int(p['atr_lb']);out=[0]*n
    for i in range(max(lb,ar)+1,n):
        atr=0
        for j in range(i-ar,i):atr+=max(highs[j]-lows[j],abs(highs[j]-closes[j-1]),abs(lows[j]-closes[j-1]))
        atr/=ar
        rng=highs[i-lb]-lows[i-lb]
        if atr<=0 or rng<=0:continue
        vm=max(volumes[i-lb:i])/max(1e-9,min(volumes[i-lb:i]))
        if vm<thr:continue
        mid=(highs[i-lb]+lows[i-lb])/2
        if closes[i]>highs[i-lb] and closes[i]>closes[i-1] and volumes[i]>sum(volumes[i-lb:i])/lb*thr:out[i]=1
        elif closes[i]<lows[i-lb] and closes[i]<closes[i-1] and volumes[i]>sum(volumes[i-lb:i])/lb*thr:out[i]=-1
    return out