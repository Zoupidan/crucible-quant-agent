def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        rng=highs[i]-lows[i]
        if rng<=0: continue
        cc=min(closes[i],closes[i-1]); oc=max(closes[i],closes[i-1])
        lw=(cc-lows[i])/rng; uw=(highs[i]-oc)/rng
        if lw>wr and cvd_norm[i]>cvd_norm[i-1] and closes[i]>closes[i-lb]: out[i]=1
        elif uw>wr and cvd_norm[i]<cvd_norm[i-1] and closes[i]<closes[i-lb]: out[i]=-1
    return out