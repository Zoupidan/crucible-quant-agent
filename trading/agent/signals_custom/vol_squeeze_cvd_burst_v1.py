def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']); m=int(p['long_win']); sz=float(p['squeeze']); ct=float(p['cvd_thr']); vm=float(p['vol_mult'])
    out=[0]*len(closes)
    for i in range(max(n,m),len(closes)):
        sr=max(highs[i-n:i])-min(lows[i-n:i]); lr=max(highs[i-m:i])-min(lows[i-m:i])
        if lr<=0: continue
        avg=sum(volumes[i-n:i])/n; hh=max(highs[i-n:i]); ll=min(lows[i-n:i])
        if sr<lr*sz and closes[i]>hh and cvd_norm[i]>ct and volumes[i]>avg*vm: out[i]=1
        elif sr<lr*sz and closes[i]<ll and cvd_norm[i]<-ct and volumes[i]>avg*vm: out[i]=-1
    return out