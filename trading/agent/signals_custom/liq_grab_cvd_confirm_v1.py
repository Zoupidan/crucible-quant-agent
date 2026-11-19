def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);ct=float(p['cvd_thr'])
    out=[0]*len(closes);vsum=0
    for i in range(len(closes)):
        vsum+=volumes[i]
        if i>=lb:vsum-=volumes[i-lb]
        if i<lb:continue
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i]);vavg=vsum/lb
        if lows[i]<ll and closes[i]>ll and volumes[i]>vavg*vm and cvd_norm[i]>ct:out[i]=1
        elif highs[i]>hh and closes[i]<hh and volumes[i]>vavg*vm and cvd_norm[i]<-ct:out[i]=-1
    return out