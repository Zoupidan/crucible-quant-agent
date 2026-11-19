def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);thr=float(p['imb_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avgv=sum(volumes[i-lb:i])/lb
        if volumes[i]<=avgv*vm:continue
        imb=taker_delta[i]/max(volumes[i],1)
        if imb>thr:out[i]=1
        elif imb<-thr:out[i]=-1
    return out