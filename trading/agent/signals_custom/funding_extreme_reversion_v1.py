def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    out=[0]*len(closes);fl=float(p['funding'])
    for i in range(1,len(closes)):
        if fl>0.005 and cvd_norm[i]<-0.02 and closes[i]<low[i-1]:out[i]=1
        if fl<-0.005 and cvd_norm[i]>0.02 and closes[i]>high[i-1]:out[i]=-1
    return out