def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    out=[0]*len(closes);lb=int(p['lb'])
    for i in range(lb,len(closes)):
        if cvd_norm[i]>float(p['cvd_thr']) and taker_delta[i]>0 and highs[i]>max(highs[i-lb:i]) and lows[i]<min(lows[i-lb:i]):
            out[i]=1
        if cvd_norm[i]<-float(p['cvd_thr']) and taker_delta[i]<0 and lows[i]<min(lows[i-lb:i]) and highs[i]>max(highs[i-lb:i]):
            out[i]=-1
    return out