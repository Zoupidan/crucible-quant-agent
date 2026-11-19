def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['lookback']); out=[0]*len(closes); dt=0
    for i in range(len(closes)):
        if i>n: dt-=taker_delta[i-n-1]
        dt+=taker_delta[i]
        if i<n: continue
        if taker_delta[i]>0 and dt>0 and closes[i]>closes[i-n]: out[i]=1
        elif taker_delta[i]<0 and dt<0 and closes[i]<closes[i-n]: out[i]=-1
    return out