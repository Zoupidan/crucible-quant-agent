def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); sq=float(p['sq_thr']); cvd_thr=float(p['cvd_thr'])
    n=len(closes); out=[0]*n
    rng=[max(highs[i]-lows[i], abs(closes[i]-closes[i-1])) for i in range(n)]
    for i in range(lb,n):
        win=sorted(rng[i-lb:i]); med=win[len(win)//2]
        if med<=0:continue
        if rng[i]/med>1.0/sq and cvd_norm[i]>cvd_thr and closes[i]>closes[i-1]:out[i]=1
        elif rng[i]/med>1.0/sq and cvd_norm[i]<-cvd_thr and closes[i]<closes[i-1]:out[i]=-1
    return out