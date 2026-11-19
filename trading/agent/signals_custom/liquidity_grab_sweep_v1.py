def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i])
        avgv=sum(volumes[i-lb:i])/lb
        if lows[i]<lo and closes[i]>lo and volumes[i]>avgv*vm:out[i]=1
        elif highs[i]>hi and closes[i]<hi and volumes[i]>avgv*vm:out[i]=-1
    return out