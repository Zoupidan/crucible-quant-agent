def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['n']); dth=float(p['delta_th']); out=[0]*len(closes)
    for i in range(n+1, len(closes)):
        net=sum(taker_delta[i-n:i]); tot=sum(volumes[i-n:i])+1e-9
        if net/tot > -dth: continue
        if taker_delta[i] <= dth*tot/(n+1): continue
        rng=highs[i]-lows[i]
        if rng<=0: continue
        lw=(min(closes[i],closes[i-1])-lows[i])/rng
        if lw>0.5 and closes[i]>closes[i-1]: out[i]=1
    return out