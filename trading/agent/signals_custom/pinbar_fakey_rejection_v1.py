def signal(closes, highs, lows, volumes, p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        rng = highs[i]-lows[i]
        if rng<=0: continue
        up = highs[i]-max(closes[i],closes[i-1])
        dn = min(closes[i],closes[i-1])-lows[i]
        if dn > rng*wr and closes[i] > (highs[i]+lows[i])/2: out[i]=1
        elif up > rng*wr and closes[i] < (highs[i]+lows[i])/2: out[i]=-1
    return out