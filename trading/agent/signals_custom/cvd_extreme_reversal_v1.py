def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['extreme_threshold']);n=len(closes);out=[0]*n
    for i in range(lb,n):
        window=cvd_norm[i-lb:i+1]
        mn=min(window);mx=max(window)
        rng=mx-mn
        if rng<0.01:continue
        cvd_pos=(cvd_norm[i]-mn)/rng
        if cvd_pos>1-thr and taker_delta[i]<0:out[i]=-1
        elif cvd_pos<thr and taker_delta[i]>0:out[i]=1
    return out