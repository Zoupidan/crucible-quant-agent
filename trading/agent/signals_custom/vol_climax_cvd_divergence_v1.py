def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    w=int(p['vol_window']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(w,len(closes)):
        vavg=sum(volumes[i-w:i])/w
        if volumes[i]>vavg*vm:
            hh=max(closes[i-w:i]);ll=min(closes[i-w:i])
            if closes[i]>=hh and cvd_norm[i]<max(cvd_norm[i-w:i]):out[i]=-1
            elif closes[i]<=ll and cvd_norm[i]>min(cvd_norm[i-w:i]):out[i]=1
    return out