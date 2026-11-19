def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        delta_ma=sum(taker_delta[i-lb:i])/lb
        if delta_ma>thr and cvd_norm[i]<cvd_norm[i-lb]:out[i]=-1
        elif delta_ma<-thr and cvd_norm[i]>cvd_norm[i-lb]:out[i]=1
    return out