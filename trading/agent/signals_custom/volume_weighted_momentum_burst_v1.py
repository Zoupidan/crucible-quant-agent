def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);amult=float(p['atr_mult']);vmult=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        tr=max(highs[i]-lows[i],abs(highs[i]-closes[i-1]),abs(lows[i]-closes[i-1]))
        atr=sum(max(highs[j]-lows[j],abs(highs[j]-closes[j-1]),abs(lows[j]-closes[j-1])) for j in range(i-lb,i))/lb
        if atr<=0:continue
        avg_vol=sum(volumes[i-lb:i])/lb
        if avg_vol<=0:continue
        vol_ratio=volumes[i]/avg_vol
        body=abs(closes[i]-closes[i-1])
        if vol_ratio>=vmult and body>=atr*amult:
            if closes[i]>closes[i-1]:out[i]=1
            elif closes[i]<closes[i-1]:out[i]=-1
    return out