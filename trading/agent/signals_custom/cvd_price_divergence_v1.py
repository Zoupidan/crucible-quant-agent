def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg_vol=sum(volumes[max(0,i-lb):i])/lb if lb>0 else 1
        if volumes[i]<avg_vol*vm:continue
        ph=max(highs[i-lb:i]);pl=min(lows[i-lb:i])
        if highs[i]>=ph and cvd_norm[i]<max(cvd_norm[i-lb:i])-thr:out[i]=-1
        elif lows[i]<=pl and cvd_norm[i]>min(cvd_norm[i-lb:i])+thr:out[i]=1
    return out