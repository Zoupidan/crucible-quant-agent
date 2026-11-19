def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        m=-1.0; mi=-1
        for j in range(i-lb, i):
            if closes[j] > m: m=closes[j]; mi=j
        if closes[i] > m and cvd_norm[i] < cvd_norm[mi]-ct: out[i]=-1
        mn=1e18; mni=-1
        for j in range(i-lb, i):
            if lows[j] < mn: mn=lows[j]; mni=j
        if lows[i] < mn and cvd_norm[i] > cvd_norm[mni]+ct: out[i]=1
    return out