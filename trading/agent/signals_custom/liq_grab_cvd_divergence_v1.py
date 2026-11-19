def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        ph=max(highs[i-lb:i]); pl=min(lows[i-lb:i])
        if highs[i]>ph and closes[i]<ph and cvd_norm[i]<cvd_norm[i-1]:
            out[i]=-1
        elif lows[i]<pl and closes[i]>pl and cvd_norm[i]>cvd_norm[i-1]:
            out[i]=1
    return out