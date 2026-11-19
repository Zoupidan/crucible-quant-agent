def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['vol_lb']);th=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vavg=sum(volumes[i-lb:i])/lb
        if vavg<=0:continue
        if volumes[i]>vavg*th:
            if taker_delta[i]>0 and closes[i]>closes[i-1] and cvd_norm[i]>0:out[i]=1
            elif taker_delta[i]<0 and closes[i]<closes[i-1] and cvd_norm[i]<0:out[i]=-1
    return out