def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vt=float(p['vol_mult']);ct=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vavg=sum(volumes[i-lb:i])/lb;rng=highs[i]-lows[i]+1e-9
        body=abs(closes[i]-closes[i-1])+1e-9
        if volumes[i]>vavg*vt and body/rng<0.3:
            if taker_delta[i]>0 and cvd_norm[i]>ct: out[i]=1
            elif taker_delta[i]<0 and cvd_norm[i]<-ct: out[i]=-1
    return out