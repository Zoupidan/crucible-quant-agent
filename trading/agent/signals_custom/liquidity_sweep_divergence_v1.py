def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); gap=float(p['cvd_gap']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        pl=min(lows[i-lb:i]); pc=min(cvd_norm[i-lb:i])
        if lows[i]<pl and cvd_norm[i]>pc+gap: out[i]=1
        ph=max(highs[i-lb:i]); pch=max(cvd_norm[i-lb:i])
        if highs[i]>ph and cvd_norm[i]<pch-gap: out[i]=-1
    return out