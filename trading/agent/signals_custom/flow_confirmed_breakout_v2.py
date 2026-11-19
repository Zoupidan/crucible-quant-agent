def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); vm=float(p['vol_mult']); thr=float(p['cvd_thr'])
    n=len(closes); out=[0]*n
    for i in range(lb, n):
        hi=max(highs[i-lb:i]); lo=min(lows[i-lb:i]); av=sum(volumes[i-lb:i])/lb
        if highs[i]>hi and volumes[i]>av*vm and cvd_norm[i]>thr: out[i]=1
        elif lows[i]<lo and volumes[i]>av*vm and cvd_norm[i]<-thr: out[i]=-1
    return out