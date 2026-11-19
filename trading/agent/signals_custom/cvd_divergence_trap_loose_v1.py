def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(2,len(closes)):
        if highs[i]>highs[i-1] and closes[i]>closes[i-1] and cvd_norm[i]<cvd_norm[i-1]-thr:out[i]=-1
        elif lows[i]<lows[i-1] and closes[i]<closes[i-1] and cvd_norm[i]>cvd_norm[i-1]+thr:out[i]=1
    return out