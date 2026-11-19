def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    N=int(p['lookback']); cvd_thr=float(p['cvd_thr']); vm=float(p['vol_mult'])
    out=[0]*len(closes)
    for i in range(N,len(closes)):
        hh=max(highs[i-N:i]); ll=min(lows[i-N:i]); vma=sum(volumes[i-N:i])/N
        if highs[i]>hh and closes[i]>hh and volumes[i]>vma*vm and cvd_norm[i]>cvd_thr:
            out[i]=1
        elif lows[i]<ll and closes[i]<ll and volumes[i]>vma*vm and cvd_norm[i]<-cvd_thr:
            out[i]=-1
    return out