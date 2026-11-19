def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    mg=float(p['mg']);g=float(p['gate']);out=[0]*len(closes)
    for i in range(2,len(closes)):
        d=taker_delta[i]/max(volumes[i],1e-9)
        if d>mg and cvd_norm[i]>cvd_norm[i-1] and cvd_norm[i]>g and closes[i]>closes[i-1]:out[i]=1
        elif d<-mg and cvd_norm[i]<cvd_norm[i-1] and cvd_norm[i]<-g and closes[i]<closes[i-1]:out[i]=-1
    return out