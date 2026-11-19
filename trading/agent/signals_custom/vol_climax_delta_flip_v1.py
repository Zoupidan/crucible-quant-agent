def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        avg=sum(volumes[i-lb:i])/lb
        if avg<=0:continue
        if volumes[i]>avg*vm:
            if taker_delta[i-1]>0 and taker_delta[i]<0:out[i]=-1
            elif taker_delta[i-1]<0 and taker_delta[i]>0:out[i]=1
    return out