def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); thr=float(p['delta_thr'])
    n=len(closes); out=[0]*n; sd=0.0; sv=0.0
    for i in range(n):
        sd+=taker_delta[i]; sv+=volumes[i]
        if i>=lb:
            sd-=taker_delta[i-lb]; sv-=volumes[i-lb]
            hh=max(highs[j] for j in range(i-lb,i+1))
            ll=min(lows[j] for j in range(i-lb,i+1))
            if sd/max(1.0,sv)>thr and closes[i]>hh: out[i]=1
            elif sd/max(1.0,sv)<-thr and closes[i]<ll: out[i]=-1
    return out