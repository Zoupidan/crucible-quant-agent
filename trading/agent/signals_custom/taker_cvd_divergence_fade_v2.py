def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['n']); cth=float(p['cvd_th']); out=[0]*len(closes)
    for i in range(n+1, len(closes)):
        hh=max(highs[i-n:i-1])
        if highs[i] <= hh: continue
        pc=max(cvd_norm[i-n:i-1])
        if cvd_norm[i] >= pc - cth: continue
        out[i]=-1
    return out