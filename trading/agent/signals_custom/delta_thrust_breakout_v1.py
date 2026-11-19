def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);dthr=float(p['delta_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i])
        dr=taker_delta[i]/volumes[i] if volumes[i]>0 else 0
        if highs[i]>hh and dr>dthr and cvd_norm[i]>0:out[i]=1
        elif lows[i]<ll and dr<-dthr and cvd_norm[i]<0:out[i]=-1
    return out