def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); dt=float(p['delta_thr'])
    out=[0]*len(closes)
    for i in range(lb, len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        c0=closes[i-1]
        dn=min(closes[i],c0)-lows[i]; up=highs[i]-max(closes[i],c0)
        if dn>rng*wr and taker_delta[i]>dt and closes[i]>closes[i-lb]: out[i]=1
        elif up>rng*wr and taker_delta[i]<-dt and closes[i]<closes[i-lb]: out[i]=-1
    return out