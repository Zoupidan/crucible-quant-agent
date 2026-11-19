def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);wd=int(p['wd']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vol_avg=sum(volumes[i-lb:i+1])/lb
        if volumes[i]>vol_avg*wd:
            tpos=sum(taker_delta[i-lb:i+1])
            if tpos>0 and cvd_norm[i]>0.005:out[i]=1
            elif tpos<0 and cvd_norm[i]<0:out[i]=-1
    return out