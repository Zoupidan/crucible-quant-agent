def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['absorb_thr']);n=len(closes);out=[0]*n
    for i in range(lb,n):
        tw=taker_delta[i];td_std=(sum(abs(taker_delta[j]) for j in range(i-lb,i))+1e-9)/lb
        if abs(tw)<thr*td_std:continue
        body=closes[i]-closes[i-1];wl=highs[i]-lows[i]
        if wl<=0:continue
        if tw>thr*td_std and body<0 and cvd_norm[i]>0.15:out[i]=1
        elif tw<-thr*td_std and body>0 and cvd_norm[i]<-0.15:out[i]=-1
    return out