def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    out=[0]*len(closes);lb=int(p['lb']);pct=float(p['pct'])
    for i in range(lb,len(closes)):
        rng=max(highs[i-lb:i])-min(lows[i-lb:i])
        if rng>0 and (highs[i]-lows[i])/rng>pct and abs(taker_delta[i])>float(p['taker_thr']):
            if highs[i]>max(highs[i-lb:i]) and cvd_norm[i]>0:
                out[i]=1
            elif lows[i]<min(lows[i-lb:i]) and cvd_norm[i]<0:
                out[i]=-1
    return out