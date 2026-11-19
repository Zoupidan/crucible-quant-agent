def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        mx=max(highs[i-lb:i]);mn=min(lows[i-lb:i])
        vol_avg=sum(volumes[i-lb:i])/lb
        if volumes[i]>vol_avg*1.8:
            if highs[i]>=mx and taker_delta[i]<-abs(cvd_norm[i])*thr*10 and cvd_norm[i]<0:out[i]=1
            elif lows[i]<=mn and taker_delta[i]>abs(cvd_norm[i])*thr*10 and cvd_norm[i]>0:out[i]=-1
    return out