def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['squeeze_thr']);n=len(closes);out=[0]*n
    for i in range(lb,n):
        rng=max(highs[i-lb:i+1])-min(lows[i-lb:i+1])
        atr=(sum(max(highs[j]-lows[j],abs(highs[j]-closes[j-1]),abs(lows[j]-closes[j-1])) for j in range(i-lb,i+1)))/lb
        if atr==0:continue
        bw=rng/atr
        vol_avg=sum(volumes[i-lb:i+1])/(lb+1)
        td_sum=sum(taker_delta[i-lb:i+1])
        if bw<thr and volumes[i]>vol_avg*1.5 and td_sum>0 and cvd_norm[i]>0.01:out[i]=1
        elif bw<thr and volumes[i]>vol_avg*1.5 and td_sum<0 and cvd_norm[i]<-0.01:out[i]=-1
    return out