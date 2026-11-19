def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n = int(p['lookback']); ct = float(p['cvd_thr'])
    out = [0]*len(closes)
    for i in range(n, len(closes)):
        hh = max(highs[i-n:i]); ll = min(lows[i-n:i])
        st = sum(taker_delta[i-n:i])
        if closes[i]>hh and st>0 and cvd_norm[i]>ct: out[i]=1
        elif closes[i]<ll and st<0 and cvd_norm[i]<-ct: out[i]=-1
    return out