def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['lookback']); thr=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(n,len(closes)):
        hh=max(closes[i-n:i]); ll=min(closes[i-n:i])
        if closes[i]>=hh and cvd_norm[i]<thr and cvd_norm[i-1]>=thr: out[i]=-1
        elif closes[i]<=ll and cvd_norm[i]>-thr and cvd_norm[i-1]<=-thr: out[i]=1
    return out