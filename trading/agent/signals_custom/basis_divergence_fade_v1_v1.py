def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); dev=float(p['dev']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if highs[i]>max(highs[i-lb:i]) and cvd_norm[i]<-float(p['cvd_thr']):
            out[i]=1
        elif lows[i]<min(lows[i-lb:i]) and cvd_norm[i]>float(p['cvd_thr']):
            out[i]=-1
    return out