def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); thr=float(p['thr']); ct=float(p['cvd_thr']); n=len(closes); out=[0]*n
    for i in range(lb, n):
        r=closes[i]/closes[i-lb]-1.0
        if r>thr and cvd_norm[i]>ct: out[i]=1
        elif r<-thr and cvd_norm[i]<-ct: out[i]=-1
    return out