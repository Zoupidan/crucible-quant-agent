def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    k=int(p['bars']);thr=float(p['taker_thr']);out=[0]*len(closes)
    for i in range(k,len(closes)):
        buy=True;sell=True
        for j in range(i-k,i):
            if taker_delta[j]<=thr:buy=False
            if taker_delta[j]>=-thr:sell=False
        if buy and closes[i]<=closes[i-1]:out[i]=-1
        elif sell and closes[i]>=closes[i-1]:out[i]=1
    return out