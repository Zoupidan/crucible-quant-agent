def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['cvd_accel_lb']);thr=float(p['accel_thr']);out=[0]*len(closes)
    for i in range(2*lb,len(closes)):
        cvd_now=cvd_norm[i];cvd_prev=cvd_norm[i-lb]
        d1=cvd_now-cvd_prev;cvd_prev2=cvd_norm[i-lb];d0=cvd_prev-cvd_prev2
        if d0>thr and d1>thr and closes[i]>closes[i-1] and volumes[i]>volumes[i-lb]*1.2:out[i]=1
        elif d0<-thr and d1<-thr and closes[i]<closes[i-1] and volumes[i]>volumes[i-lb]*1.2:out[i]=-1
    return out