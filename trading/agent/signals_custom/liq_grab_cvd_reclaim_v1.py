def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    N=int(p['lookback']); vm=float(p['vol_mult']); cvd_thr=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(N,len(closes)):
        ll=min(lows[i-N:i]); hh=max(highs[i-N:i]); vma=sum(volumes[i-N:i])/N
        if lows[i-1]<ll and closes[i]>ll and volumes[i]>vma*vm and cvd_norm[i]>cvd_thr:
            out[i]=1
        elif highs[i-1]>hh and closes[i]<hh and volumes[i]>vma*vm and cvd_norm[i]<-cvd_thr:
            out[i]=-1
    return out