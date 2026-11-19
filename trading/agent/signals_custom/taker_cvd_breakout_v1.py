def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['window']); cthr=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(n, len(closes)):
        hi=max(highs[i-n:i]); lo=min(lows[i-n:i])
        if closes[i]>hi and cvd_norm[i]>cthr: out[i]=1
        elif closes[i]<lo and cvd_norm[i]<-cthr: out[i]=-1
    return out