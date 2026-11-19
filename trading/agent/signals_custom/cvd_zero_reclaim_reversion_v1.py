def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    out=[0]*len(closes);thr=float(p['cvd_thr'])
    for i in range(1,len(closes)):
        if cvd_norm[i-1]<-thr and cvd_norm[i]>=0 and taker_delta[i]>0:out[i]=1
        elif cvd_norm[i-1]>thr and cvd_norm[i]<=0 and taker_delta[i]<0:out[i]=-1
    return out