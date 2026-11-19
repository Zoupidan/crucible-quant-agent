def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['momentum_n']);vr=float(p['vol_ratio']);dt=float(p['delta_thr']);th=float(p['thrust'])
    out=[0]*len(closes)
    for i in range(n+1,len(closes)):
        vavg=sum(volumes[i-n:i])/n
        if volumes[i]<vr*vavg:continue
        base=closes[i-n]
        if base<=0:continue
        chg=(closes[i]-base)/base
        if taker_delta[i]>dt*volumes[i] and chg>th:out[i]=1
        elif taker_delta[i]<-dt*volumes[i] and chg<-th:out[i]=-1
    return out