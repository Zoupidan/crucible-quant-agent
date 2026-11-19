def signal(closes, highs, lows, volumes, p):
    lb=int(p['lookback']); out=[0]*len(closes)
    for i in range(lb+1, len(closes)):
        hi=max(highs[i-lb:i-1]); lo=min(lows[i-lb:i-1])
        if hi-lo<=0: continue
        if highs[i-1] > hi and closes[i] < hi: out[i]=-1
        elif lows[i-1] < lo and closes[i] > lo: out[i]=1
    return out