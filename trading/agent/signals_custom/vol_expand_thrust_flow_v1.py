def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);vm=float(p['vol_mult']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(2*n,len(closes)):
        rn=max(highs[i-n:i+1])-min(lows[i-n:i+1])
        rp=max(highs[i-2*n:i-n+1])-min(lows[i-2*n:i-n+1])
        vavg=sum(volumes[i-n:i+1])/n
        if rp>0 and rn>rp and volumes[i]>vavg*vm:
            if taker_delta[i]>0 and cvd_norm[i]>thr: out[i]=1
            elif taker_delta[i]<0 and cvd_norm[i]<-thr: out[i]=-1
    return out