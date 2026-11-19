def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']); vr=float(p['vol_mult']); ct=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(n,len(closes)):
        lo=min(lows[i-n:i]); hi=max(highs[i-n:i]); avg=sum(volumes[i-n:i])/n
        if lows[i]<lo and closes[i]>lo and cvd_norm[i]>ct and volumes[i]>avg*vr: out[i]=1
        elif highs[i]>hi and closes[i]<hi and cvd_norm[i]<-ct and volumes[i]>avg*vr: out[i]=-1
    return out