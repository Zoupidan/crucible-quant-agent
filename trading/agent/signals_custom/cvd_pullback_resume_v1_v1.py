def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); thr=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(lb+2,len(closes)):
        up = closes[i] > closes[i-lb]
        dip = closes[i-1] < closes[i-2] and closes[i] > closes[i-1]
        if up and dip and cvd_norm[i] > thr: out[i]=1
        elif not up and closes[i-1] > closes[i-2] and closes[i] < closes[i-1] and cvd_norm[i] < -thr: out[i]=-1
    return out