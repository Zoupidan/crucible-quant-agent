def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    th=float(p['net_frac']); out=[0]*len(closes)
    for i in range(1, len(closes)):
        v=volumes[i]
        if v<=0: continue
        f=taker_delta[i]/v
        if closes[i] < closes[i-1] and f > th: out[i]=1
        elif closes[i] > closes[i-1] and f < -th: out[i]=-1
    return out