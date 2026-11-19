def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); thr=float(p['thr']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        win=closes[i-lb:i]
        hi=max(win); lo=min(win); c0=cvd_norm[i-lb]; c1=cvd_norm[i]
        if closes[i] > hi and c1 < c0*(1-thr): out[i]=-1
        elif closes[i] < lo and c1 > c0*(1+thr): out[i]=1
    return out