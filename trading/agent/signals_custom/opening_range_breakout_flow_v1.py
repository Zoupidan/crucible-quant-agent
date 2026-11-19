def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    ob=int(p['open_bars']);thr=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(ob+1,len(closes)):
        oh=max(highs[i-ob:i]);ol=min(lows[i-ob:i])
        if oh<=ol:continue
        rng=oh-ol;v=sum(volumes[i-ob:i])/ob
        if closes[i]>oh and volumes[i]>v*thr and cvd_norm[i]>0.01:out[i]=1
        elif closes[i]<ol and volumes[i]>v*thr and cvd_norm[i]<-0.01:out[i]=-1
    return out