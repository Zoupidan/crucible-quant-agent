def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    fr_thr=float(p['fr_extreme']);cvd_thr=float(p['cvd_extreme']);out=[0]*len(closes)
    for i in range(1,len(closes)):
        if i>=len(cvd_norm):continue
        if abs(cvd_norm[i])>cvd_thr and closes[i]!=closes[i-1]:
            delta_p=(closes[i]-closes[i-1])/closes[i-1]
            if cvd_norm[i]>cvd_thr and delta_p<0.001 and taker_delta[i]<0:out[i]=-1
            elif cvd_norm[i]<-cvd_thr and delta_p>-0.001 and taker_delta[i]>0:out[i]=1
    return out