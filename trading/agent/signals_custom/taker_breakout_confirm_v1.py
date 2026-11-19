def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); cthr=float(p['cvd_thr']); vthr=float(p['vol_mult']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]); ll=min(lows[i-lb:i]); vma=sum(volumes[i-lb:i])/lb
        if highs[i]>hh and cvd_norm[i]>cthr and taker_delta[i]>0 and volumes[i]>vma*vthr: out[i]=1
        elif lows[i]<ll and cvd_norm[i]<-cthr and taker_delta[i]<0 and volumes[i]>vma*vthr: out[i]=-1
    return out