def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);k=int(p['absorb_bars']);vm=float(p['vol_mult'])
    out=[0]*len(closes)
    for i in range(n+k,len(closes)):
        vavg=sum(volumes[j] for j in range(i-n,i))/n
        if vavg<=0:continue
        ok=True
        for j in range(i-k,i):
            if volumes[j]<=vavg*vm:ok=False;break
            if abs(closes[j]-closes[j-1])>=(highs[j]-lows[j])*0.3:ok=False;break
        if ok and closes[i]>highs[i-1]:out[i]=1
        elif ok and closes[i]<lows[i-1]:out[i]=-1
    return out