def signal(closes, highs, lows, volumes, p):
    lb=int(p['lookback']); wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        lo=min(lows[i-lb:i]); body=highs[i]-lows[i]
        if body<=0: continue
        swept = lows[i] < lo
        dn = min(closes[i], closes[i-1]) - lows[i]
        up = highs[i] - max(closes[i], closes[i-1])
        if swept and dn > body*wr and closes[i] > lo:
            out[i]=1
        elif highs[i] > max(highs[i-lb:i]) and up > body*wr and closes[i] < max(highs[i-lb:i]):
            out[i]=-1
    return out