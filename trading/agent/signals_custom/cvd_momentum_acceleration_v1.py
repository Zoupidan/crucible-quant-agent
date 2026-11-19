def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ac=float(p['accel_thresh']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb+5,len(closes)):
        cvd_avg=sum(cvd_norm[i-lb:i])/lb
        cvd_accel=cvd_norm[i]-cvd_avg
        price_mom=closes[i]-closes[i-5]
        vol_avg=sum(volumes[i-lb:i])/lb
        if cvd_accel>ac and price_mom>0 and volumes[i]>vol_avg*vm:out[i]=1
        elif cvd_accel<-ac and price_mom<0 and volumes[i]>vol_avg*vm:out[i]=-1
    return out