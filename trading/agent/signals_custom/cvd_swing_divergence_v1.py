def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_threshold']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        h1=max(highs[i-lb:i]);h0=max(highs[i-lb+1:i+1])
        l1=min(lows[i-lb:i]);l0=min(lows[i-lb+1:i+1])
        if h0>h1 and cvd_norm[i]<-thr:out[i]=-1
        elif l0<l1 and cvd_norm[i]>thr:out[i]=1
    return out