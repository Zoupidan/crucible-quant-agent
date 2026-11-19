def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); vmult=float(p['vol_mult']); cvd_lb=int(p['cvd_lb']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        hh=max(highs[i-lb:i]); ll=min(lows[i-lb:i])
        rng=highs[i]-lows[i]; body=abs(closes[i]-closes[i-1]) if i>0 else 0
        if rng<=0: continue
        # Spring: 向下穿透低点收回区间内
        if lows[i]<ll and closes[i]>ll and closes[i]>(highs[i]+lows[i])/2:
            if volumes[i]>sum(volumes[i-lb:i])/lb*vmult and cvd_norm[i]>cvd_norm[i-cvd_lb]: out[i]=1
        # Upthrust: 向上穿透高点收回区间内
        elif highs[i]>hh and closes[i]<hh and closes[i]<(highs[i]+lows[i])/2:
            if volumes[i]>sum(volumes[i-lb:i])/lb*vmult and cvd_norm[i]<cvd_norm[i-cvd_lb]: out[i]=-1
    return out