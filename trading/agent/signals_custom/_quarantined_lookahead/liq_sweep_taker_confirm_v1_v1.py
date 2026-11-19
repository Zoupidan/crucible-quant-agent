def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    sw=int(p['sw']);th=float(p['th']);out=[0]*len(closes)
    for i in range(sw,len(closes)-1):
        liq=max(highs[i-sw:i+1])
        if highs[i]>liq and highs[i]-liq>th*(highs[i]-lows[i]):
            if taker_delta[i+1]<-abs(sum(taker_delta[i-sw:i+1])/sw):out[i+1]=-1
        lif=min(lows[i-sw:i+1])
        if lows[i]<lif and lif-lows[i]>th*(highs[i]-lows[i]):
            if taker_delta[i+1]>abs(sum(taker_delta[i-sw:i+1])/sw):out[i+1]=1
    return out