def signal(closes,highs,lows,volumes,p):
    n=len(closes);lb=int(p['fr_lookback']);thr=float(p['fr_threshold']);out=[0]*n
    typical=[(highs[i]+lows[i]+closes[i])/3 for i in range(n)]
    for i in range(lb+1,n):
        avg_vol=sum(volumes[i-lb:i])/lb
        if avg_vol<=0:continue
        vol_spike=volumes[i]/avg_vol
        cum_ret=(closes[i]-closes[i-lb])/closes[i-lb]
        momentum=closes[i]/closes[i-lb]-1
        vol_delta=volumes[i]-avg_vol
        if momentum>thr and vol_spike>1.5 and vol_delta>0:out[i]=-1
        elif momentum<-thr and vol_spike>1.5 and vol_delta>0:out[i]=1
    return out