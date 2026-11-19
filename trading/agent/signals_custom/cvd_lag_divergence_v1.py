def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lag']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if lows[i]<lows[i-lb] and cvd_norm[i]>cvd_norm[i-lb]+ct:out[i]=1
        elif highs[i]>highs[i-lb] and cvd_norm[i]<cvd_norm[i-lb]-ct:out[i]=-1
    return out