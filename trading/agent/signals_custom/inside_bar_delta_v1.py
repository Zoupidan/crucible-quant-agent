def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    thr=float(p['delta_thr']);out=[0]*len(closes);n=len(closes)
    for i in range(2,n):
        if highs[i-1]<highs[i-2] and lows[i-1]>lows[i-2]:
            if volumes[i]<=0:continue
            dn=taker_delta[i]/volumes[i]
            if highs[i]>highs[i-1] and dn>thr:out[i]=1
            elif lows[i]<lows[i-1] and dn<-thr:out[i]=-1
    return out