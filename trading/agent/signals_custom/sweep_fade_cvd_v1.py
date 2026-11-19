def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i])
        sweep_up=highs[i-1]>hh and closes[i]<hh
        sweep_dn=lows[i-1]<ll and closes[i]>ll
        cvd=cvd_norm[i]
        if sweep_up and cvd<-ct and closes[i]<closes[i-lb]:out[i]=-1
        elif sweep_dn and cvd>ct and closes[i]>closes[i-lb]:out[i]=1
    return out