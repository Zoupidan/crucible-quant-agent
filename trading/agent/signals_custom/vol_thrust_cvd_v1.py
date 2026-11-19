def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['vol_lb']);vr=float(p['vol_ratio']);cv=float(p['cvd_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg=sum(volumes[i-lb:i])/lb
        if volumes[i]>avg*vr and cvd_norm[i]>cv and closes[i]>closes[i-lb]:out[i]=1
        elif volumes[i]>avg*vr and cvd_norm[i]<-cv and closes[i]<closes[i-lb]:out[i]=-1
    return out