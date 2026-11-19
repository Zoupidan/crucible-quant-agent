def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);dt=float(p['delta_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vavg=sum(volumes[max(0,i-lb):i])/lb
        if volumes[i]>vavg*vm and taker_delta[i-1]<-dt and taker_delta[i]>0:out[i]=1
        elif volumes[i]>vavg*vm and taker_delta[i-1]>dt and taker_delta[i]<0:out[i]=-1
    return out