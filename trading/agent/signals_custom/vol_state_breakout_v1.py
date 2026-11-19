def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['vol_percentile']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        tr=max(highs[i]-lows[i],abs(highs[i]-closes[i-1]),abs(lows[i]-closes[i-1]))
        atr=0
        for j in range(i-lb,i):
            atr+=max(highs[j]-lows[j],abs(highs[j]-closes[j-1]),abs(lows[j]-closes[j-1]))
        atr/=lb
        if atr==0:continue
        avg_vol=sum(volumes[i-lb:i])/lb
        if tr>atr*thr and volumes[i]>avg_vol:
            if closes[i]>closes[i-1]:out[i]=1
            elif closes[i]<closes[i-1]:out[i]=-1
    return out